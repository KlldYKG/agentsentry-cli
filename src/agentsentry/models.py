"""Finding / ScanResult data models frozen at stage 01.

Contract sources: docs/contracts.md, schemas/finding.schema.json,
schemas/result.schema.json. Any change here must update all three plus every
affected test (see stage 01 acceptance report).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = "1.0"
REDACTED = "<redacted>"
SEVERITY_LEVELS = ("critical", "high", "medium", "low", "info")
CATEGORIES = ("secret", "ai_config")
TOOLS = ("claude_code", "codex", "cursor", "mcp", "generic")
VERIFICATION_STATUSES = (
    "VERIFIED",
    "CONSERVATIVE_ASSUMPTION",
    "UNVERIFIED",
    "NOT_APPLICABLE",
)

# P0-1 上限矩阵：证据状态约束规则的最高可用严重度（None = 不限）
# 语义秩与 agentsentry.failon.SEVERITY_RANK 一致：info=0 < ... < critical=4
_SEVERITY_RANK = {name: rank for rank, name in enumerate(reversed(SEVERITY_LEVELS))}
STATUS_SEVERITY_CAP: dict[str, str | None] = {
    "VERIFIED": None,
    "CONSERVATIVE_ASSUMPTION": "medium",
    "UNVERIFIED": "low",
    "NOT_APPLICABLE": None,
}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_RULE_ID_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
_DRIVE_RE = re.compile(r"^[A-Za-z]:")


class ModelValidationError(ValueError):
    """Raised when a Finding/ScanResult violates the frozen schema contract."""


def _validate_relative_posix_path(path: str) -> None:
    if not path:
        raise ModelValidationError("path must be a non-empty relative POSIX path")
    if path.startswith("/"):
        raise ModelValidationError(f"path must be relative, got absolute: {path!r}")
    if "\\" in path:
        raise ModelValidationError(
            f"path must use POSIX separators, got backslash: {path!r}"
        )
    if _DRIVE_RE.match(path):
        raise ModelValidationError(f"path must not contain a drive letter: {path!r}")
    parts = path.split("/")
    if any(part == ".." for part in parts):
        raise ModelValidationError(f"path must not contain '..' segments: {path!r}")
    if any(part == "" for part in parts[:-1]):
        raise ModelValidationError(f"path must not contain empty segments: {path!r}")


@dataclass(frozen=True)
class Finding:
    """One detected issue. Evidence is redacted by default and must never
    carry raw secret material.

    fingerprint: detectors may leave it empty; the engine computes it from
    rule_id + relative path + normalized location (contracts.md §4) before
    any report is produced. The JSON Schema still requires a non-empty
    fingerprint in final reports, enforced by cross-validation tests.
    """

    rule_id: str
    category: str
    severity: str
    message: str
    path: str
    remediation: str
    fingerprint: str = ""
    tool: str = "generic"
    line: int = 1
    column: int = 1
    evidence: str = REDACTED
    references: tuple[str, ...] = ()
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if self.schema_version != SCHEMA_VERSION:
            raise ModelValidationError(
                f"schema_version must be {SCHEMA_VERSION!r}, got {self.schema_version!r}"
            )
        if not _RULE_ID_RE.match(self.rule_id):
            raise ModelValidationError(
                f"rule_id must match ^[A-Z][A-Z0-9_]*$, got {self.rule_id!r}"
            )
        if self.category not in CATEGORIES:
            raise ModelValidationError(
                f"category must be one of {CATEGORIES}, got {self.category!r}"
            )
        if self.tool not in TOOLS:
            raise ModelValidationError(f"tool must be one of {TOOLS}, got {self.tool!r}")
        if self.severity not in SEVERITY_LEVELS:
            raise ModelValidationError(
                f"severity must be one of {SEVERITY_LEVELS}, got {self.severity!r}"
            )
        if not self.message:
            raise ModelValidationError("message must be a non-empty string")
        _validate_relative_posix_path(self.path)
        if not isinstance(self.line, int) or self.line < 1:
            raise ModelValidationError(f"line must be an integer >= 1, got {self.line!r}")
        if not isinstance(self.column, int) or self.column < 1:
            raise ModelValidationError(
                f"column must be an integer >= 1, got {self.column!r}"
            )
        if not self.evidence:
            raise ModelValidationError("evidence must be a non-empty string")
        if not self.remediation:
            raise ModelValidationError("remediation must be a non-empty string")
        # fingerprint may be empty pre-engine (filled by scanner per contracts
        # §4); the result schema enforces non-empty fingerprints in reports.
        for ref in self.references:
            if not (ref.startswith("http://") or ref.startswith("https://")):
                raise ModelValidationError(
                    f"references entries must be http(s) URLs, got {ref!r}"
                )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "rule_id": self.rule_id,
            "category": self.category,
            "tool": self.tool,
            "severity": self.severity,
            "message": self.message,
            "path": self.path,
            "line": self.line,
            "column": self.column,
            "evidence": self.evidence,
            "remediation": self.remediation,
            "fingerprint": self.fingerprint,
            "references": list(self.references),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Finding":
        known = {
            "schema_version",
            "rule_id",
            "category",
            "tool",
            "severity",
            "message",
            "path",
            "line",
            "column",
            "evidence",
            "remediation",
            "fingerprint",
            "references",
        }
        unknown = set(data) - known
        if unknown:
            raise ModelValidationError(f"unknown Finding fields: {sorted(unknown)}")
        missing = known - set(data)
        if missing:
            raise ModelValidationError(f"missing Finding fields: {sorted(missing)}")
        return cls(
            schema_version=data["schema_version"],
            rule_id=data["rule_id"],
            category=data["category"],
            tool=data["tool"],
            severity=data["severity"],
            message=data["message"],
            path=data["path"],
            line=data["line"],
            column=data["column"],
            evidence=data["evidence"],
            remediation=data["remediation"],
            fingerprint=data["fingerprint"],
            references=tuple(data["references"]),
        )


@dataclass(frozen=True)
class RuleMetadata:
    """Versioned evidence metadata for one detector rule (P0-1).

    Severity and evidence status are decoupled but bounded: UNVERIFIED rules
    may only be info/low and CONSERVATIVE_ASSUMPTION at most medium, enforced
    here and in schemas/rule-metadata.schema.json.
    """

    rule_id: str
    verification_status: str
    severity: str
    severity_rationale: str
    source_url: str = ""
    verified_at: str = "unknown"
    applicable_tools: tuple[str, ...] = ("*",)
    applicable_versions: tuple[str, ...] = ()
    notes: str = ""

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if not _RULE_ID_RE.match(self.rule_id):
            raise ModelValidationError(
                f"rule_id must match ^[A-Z][A-Z0-9_]*$, got {self.rule_id!r}"
            )
        if self.verification_status not in VERIFICATION_STATUSES:
            raise ModelValidationError(
                f"verification_status must be one of {VERIFICATION_STATUSES}, "
                f"got {self.verification_status!r}"
            )
        if self.severity not in SEVERITY_LEVELS:
            raise ModelValidationError(
                f"severity must be one of {SEVERITY_LEVELS}, got {self.severity!r}"
            )
        cap = STATUS_SEVERITY_CAP[self.verification_status]
        if cap is not None and _SEVERITY_RANK[self.severity] > _SEVERITY_RANK[cap]:
            raise ModelValidationError(
                f"rule {self.rule_id}: verification_status {self.verification_status} "
                f"caps severity at {cap}, got {self.severity!r}"
            )
        if not self.severity_rationale:
            raise ModelValidationError(
                f"rule {self.rule_id}: severity_rationale is required and must be "
                "independent from evidence status"
            )
        if self.verification_status in ("VERIFIED", "CONSERVATIVE_ASSUMPTION"):
            if not (self.source_url.startswith("http://") or self.source_url.startswith("https://")):
                raise ModelValidationError(
                    f"rule {self.rule_id}: {self.verification_status} requires an "
                    "official http(s) source_url"
                )
            if self.verified_at == "unknown":
                raise ModelValidationError(
                    f"rule {self.rule_id}: {self.verification_status} requires a "
                    "verification date"
                )
        elif self.verified_at != "unknown" and not _DATE_RE.match(self.verified_at):
            raise ModelValidationError(
                f"rule {self.rule_id}: verified_at must be YYYY-MM-DD or 'unknown', "
                f"got {self.verified_at!r}"
            )
        for tool in self.applicable_tools:
            if tool != "*" and tool not in TOOLS:
                raise ModelValidationError(
                    f"rule {self.rule_id}: applicable_tools entries must be one of "
                    f"{TOOLS} or '*', got {tool!r}"
                )
        if not self.applicable_versions and not self.notes:
            raise ModelValidationError(
                f"rule {self.rule_id}: empty applicable_versions (unknown range) "
                "requires a notes explanation; do not guess version ranges"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "verification_status": self.verification_status,
            "severity": self.severity,
            "severity_rationale": self.severity_rationale,
            "source_url": self.source_url,
            "verified_at": self.verified_at,
            "applicable_tools": list(self.applicable_tools),
            "applicable_versions": list(self.applicable_versions),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RuleMetadata":
        known = {
            "rule_id",
            "verification_status",
            "severity",
            "severity_rationale",
            "source_url",
            "verified_at",
            "applicable_tools",
            "applicable_versions",
            "notes",
        }
        unknown = set(data) - known
        if unknown:
            raise ModelValidationError(f"unknown RuleMetadata fields: {sorted(unknown)}")
        missing = known - set(data)
        if missing:
            raise ModelValidationError(f"missing RuleMetadata fields: {sorted(missing)}")
        return cls(
            rule_id=data["rule_id"],
            verification_status=data["verification_status"],
            severity=data["severity"],
            severity_rationale=data["severity_rationale"],
            source_url=data["source_url"],
            verified_at=data["verified_at"],
            applicable_tools=tuple(data["applicable_tools"]),
            applicable_versions=tuple(data["applicable_versions"]),
            notes=data.get("notes", ""),
        )


@dataclass(frozen=True)
class ScanResult:
    """Aggregate output of one scan run."""

    findings: tuple[Finding, ...] = ()
    warnings: tuple[str, ...] = ()
    metrics: dict[str, Any] = field(default_factory=dict)
    scanned_files: int = 0
    skipped_files: int = 0
    rule_metadata: tuple[RuleMetadata, ...] = ()
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if self.schema_version != SCHEMA_VERSION:
            raise ModelValidationError(
                f"schema_version must be {SCHEMA_VERSION!r}, got {self.schema_version!r}"
            )
        for finding in self.findings:
            if not isinstance(finding, Finding):
                raise ModelValidationError(
                    "findings entries must be Finding instances, got "
                    f"{type(finding).__name__}"
                )
        for meta in self.rule_metadata:
            if not isinstance(meta, RuleMetadata):
                raise ModelValidationError(
                    "rule_metadata entries must be RuleMetadata instances, got "
                    f"{type(meta).__name__}"
                )
        if not isinstance(self.scanned_files, int) or self.scanned_files < 0:
            raise ModelValidationError(
                f"scanned_files must be an integer >= 0, got {self.scanned_files!r}"
            )
        if not isinstance(self.skipped_files, int) or self.skipped_files < 0:
            raise ModelValidationError(
                f"skipped_files must be an integer >= 0, got {self.skipped_files!r}"
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "findings": [f.to_dict() for f in self.findings],
            "warnings": list(self.warnings),
            "metrics": dict(self.metrics),
            "scanned_files": self.scanned_files,
            "skipped_files": self.skipped_files,
            "rule_metadata": [m.to_dict() for m in self.rule_metadata],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScanResult":
        known = {
            "schema_version",
            "findings",
            "warnings",
            "metrics",
            "scanned_files",
            "skipped_files",
            "rule_metadata",
        }
        unknown = set(data) - known
        if unknown:
            raise ModelValidationError(f"unknown ScanResult fields: {sorted(unknown)}")
        missing = known - set(data) - {"rule_metadata"}  # rule_metadata 可选（P0-1）
        if missing:
            raise ModelValidationError(f"missing ScanResult fields: {sorted(missing)}")
        return cls(
            schema_version=data["schema_version"],
            findings=tuple(Finding.from_dict(f) for f in data["findings"]),
            warnings=tuple(data["warnings"]),
            metrics=dict(data["metrics"]),
            scanned_files=data["scanned_files"],
            skipped_files=data["skipped_files"],
            rule_metadata=tuple(RuleMetadata.from_dict(m) for m in data.get("rule_metadata", ())),
        )
