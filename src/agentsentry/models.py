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
    carry raw secret material. Fingerprint is built from rule_id + relative
    path + normalized location only."""

    rule_id: str
    category: str
    severity: str
    message: str
    path: str
    remediation: str
    fingerprint: str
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
        if not self.fingerprint:
            raise ModelValidationError("fingerprint must be a non-empty string")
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
class ScanResult:
    """Aggregate output of one scan run."""

    findings: tuple[Finding, ...] = ()
    warnings: tuple[str, ...] = ()
    metrics: dict[str, Any] = field(default_factory=dict)
    scanned_files: int = 0
    skipped_files: int = 0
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
        }
        unknown = set(data) - known
        if unknown:
            raise ModelValidationError(f"unknown ScanResult fields: {sorted(unknown)}")
        missing = known - set(data)
        if missing:
            raise ModelValidationError(f"missing ScanResult fields: {sorted(missing)}")
        return cls(
            schema_version=data["schema_version"],
            findings=tuple(Finding.from_dict(f) for f in data["findings"]),
            warnings=tuple(data["warnings"]),
            metrics=dict(data["metrics"]),
            scanned_files=data["scanned_files"],
            skipped_files=data["skipped_files"],
        )
