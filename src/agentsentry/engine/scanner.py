"""Scan engine core (stage 03): read files, run detectors, normalize findings.

Guarantees (docs/contracts.md §10):
- UTF-8 tolerant reads (invalid bytes -> replacement chars + warning);
- oversized / binary / unreadable files skipped with warnings, never abort;
- detector exceptions isolated as warnings (the file is NOT counted as
  "clean" — isolation is visible in warnings);
- per-detector timeout via worker threads; a hung detector's thread is
  abandoned without blocking scan completion (documented limitation);
- findings sorted by (path, rule_id, fingerprint); fingerprints computed by
  the engine per §4 (rule_id | path | normalized location, no secret values);
- deterministic across repeated runs.
"""

from __future__ import annotations

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeoutError
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from agentsentry._version import get_version
from agentsentry.cli_defaults import DEFAULT_MAX_FILE_BYTES
from agentsentry.engine.traversal import WalkResult, iter_files
from agentsentry.models import Finding, ScanResult

if TYPE_CHECKING:  # pragma: no cover - type hints only, avoids import cycle
    from agentsentry.engine.registry import Registry

DETECTOR_TIMEOUT_SECONDS = 10.0
_BINARY_SNIFF_BYTES = 8192


@dataclass(frozen=True)
class FileContext:
    """Read-only view of one scanned file handed to detectors."""

    rel_path: str  # POSIX-style, relative to scan root
    text: str  # UTF-8 tolerant decode
    size_bytes: int
    root: str  # scan root as absolute string (informational)


def compute_fingerprint(rule_id: str, path: str, line: int, column: int, occurrence: int) -> str:
    location = f"L{line}:C{column}" + (f"#{occurrence}" if occurrence else "")
    digest = hashlib.sha256(f"{rule_id}|{path}|{location}".encode("utf-8")).hexdigest()
    return digest[:32]


def scan(
    root: Path,
    registry: Registry,
    *,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    ignore_rules: tuple[str, ...] | list[str] = (),
    ignore_paths=None,  # pathspec.GitIgnoreSpec | None
    gitignore=None,  # pathspec.GitIgnoreSpec | None
    file_timeout: float = DETECTOR_TIMEOUT_SECONDS,
) -> ScanResult:
    """Run a full scan and return a deterministic ScanResult."""
    started = time.perf_counter()
    root = Path(root).resolve()
    walk: WalkResult = iter_files(root, gitignore, ignore_paths)
    warnings: list[str] = list(walk.warnings)
    findings: list[Finding] = []
    suppressed_by_ignore_rules: dict[str, int] = {}
    scanned = 0

    detectors = registry.detectors()
    executor = ThreadPoolExecutor(max_workers=4) if detectors else None
    try:
        for file_path in walk.files:
            try:
                size = file_path.stat().st_size
            except OSError as exc:
                warnings.append(f"unreadable stat: {_rel(root, file_path)} ({exc.__class__.__name__})")
                continue
            if size > max_file_bytes:
                warnings.append(
                    f"skipped oversized file: {_rel(root, file_path)} ({size} > {max_file_bytes} bytes)"
                )
                continue
            try:
                raw = file_path.read_bytes()
            except OSError as exc:
                warnings.append(f"unreadable file: {_rel(root, file_path)} ({exc.__class__.__name__})")
                continue
            if b"\x00" in raw[:_BINARY_SNIFF_BYTES]:
                warnings.append(f"skipped binary file: {_rel(root, file_path)}")
                continue
            text = raw.decode("utf-8", errors="replace")
            if b"\xef\xbf\xbd" not in raw and "\ufffd" in text:
                warnings.append(f"non-utf8 bytes replaced: {_rel(root, file_path)}")
            scanned += 1
            if not detectors:
                continue

            ctx = FileContext(
                rel_path=_rel(root, file_path),
                text=text,
                size_bytes=size,
                root=str(root),
            )
            for spec in detectors:
                outcome = _run_detector(executor, spec, ctx, file_timeout)
                if isinstance(outcome, str):
                    warnings.append(outcome)
                    continue
                for finding in outcome:
                    findings.append(finding)
    finally:
        if executor is not None:
            # Do not wait for abandoned (timed-out) threads; shutdown without join.
            executor.shutdown(wait=False)

    # Normalize: ignore_rules, engine-computed fingerprints, stable order.
    kept: list[Finding] = []
    occurrence_seen: dict[tuple[str, str, int, int], int] = {}
    for f in findings:
        if f.rule_id in ignore_rules:
            suppressed_by_ignore_rules[f.rule_id] = suppressed_by_ignore_rules.get(f.rule_id, 0) + 1
            continue
        key = (f.rule_id, f.path, f.line, f.column)
        occurrence = occurrence_seen.get(key, 0)
        occurrence_seen[key] = occurrence + 1
        fp = compute_fingerprint(f.rule_id, f.path, f.line, f.column, occurrence)
        kept.append(_replace_fingerprint(f, fp))

    kept.sort(key=lambda f: (f.path, f.rule_id, f.fingerprint))
    duration_ms = int((time.perf_counter() - started) * 1000)

    metrics = {
        "duration_ms": duration_ms,
        "gitignored_skipped": walk.skipped.get("gitignored", 0),
        "git_dir_skipped": walk.skipped.get("git_dir", 0),
        "symlink_skipped": walk.skipped.get("symlink_file", 0) + walk.skipped.get("symlink_dir", 0),
        "suppressed_by_ignore_rules": suppressed_by_ignore_rules,
        "detectors_run": len(detectors),
        "engine_version": get_version(),
    }
    return ScanResult(
        findings=tuple(kept),
        warnings=tuple(warnings),
        metrics=metrics,
        scanned_files=scanned,
        skipped_files=(len(walk.files) - scanned),
    )


def _rel(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def _replace_fingerprint(finding: Finding, fingerprint: str) -> Finding:
    return Finding(
        rule_id=finding.rule_id,
        category=finding.category,
        severity=finding.severity,
        message=finding.message,
        path=finding.path,
        remediation=finding.remediation,
        fingerprint=fingerprint,
        tool=finding.tool,
        line=finding.line,
        column=finding.column,
        evidence=finding.evidence,
        references=finding.references,
        schema_version=finding.schema_version,
    )


def _run_detector(executor: ThreadPoolExecutor | None, spec, ctx: FileContext, timeout: float):
    """Run one detector with exception isolation and timeout.

    Returns a list of Findings on success, or a warning string on
    isolation/timeout (the caller appends it to scan warnings).
    """
    if executor is None:  # pragma: no cover - only when registry empty
        return []
    future = executor.submit(_safe_detect, spec, ctx)
    try:
        return future.result(timeout=timeout)
    except FuturesTimeoutError:
        return (
            f"detector timed out: {spec.rule_id} on {ctx.rel_path} "
            f"(>{timeout:.1f}s, thread abandoned; file not counted as clean)"
        )
    except Exception as exc:  # noqa: BLE001 - isolation boundary
        return f"detector error: {spec.rule_id} on {ctx.rel_path} ({exc.__class__.__name__})"


def _safe_detect(spec, ctx: FileContext):
    try:
        return list(spec.detect(ctx) or [])
    except Exception as exc:  # noqa: BLE001 - isolation boundary
        return f"detector error: {spec.rule_id} on {ctx.rel_path} ({exc.__class__.__name__})"
