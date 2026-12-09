"""RuleMetadata (P0-1 evidence chain) contract tests.

Invariants under test:
- status→severity caps: UNVERIFIED may only be info/low; CONSERVATIVE_ASSUMPTION
  at most medium; VERIFIED/NOT_APPLICABLE uncapped;
- VERIFIED / CONSERVATIVE_ASSUMPTION require an official http(s) source_url
  (and a verification date);
- empty applicable_versions (unknown range) requires a notes explanation;
- Python model and JSON Schema agree on positive and negative cases;
- ScanResult carries optional rule_metadata and round-trips.
"""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from agentsentry.models import (
    Finding,
    ModelValidationError,
    RuleMetadata,
    ScanResult,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"
META_SCHEMA = json.loads((SCHEMA_DIR / "rule-metadata.schema.json").read_text("utf-8"))
RESULT_SCHEMA = json.loads((SCHEMA_DIR / "result.schema.json").read_text("utf-8"))


def _verified_meta() -> dict:
    return {
        "rule_id": "CLAUDE_BYPASS_PERMISSIONS_MODE",
        "verification_status": "VERIFIED",
        "severity": "high",
        "severity_rationale": "免审批模式使任意工具调用不经确认执行",
        "source_url": "https://code.claude.com/docs/en/permissions",
        "verified_at": "2026-12-09",
        "applicable_tools": ["claude_code"],
        "applicable_versions": [],
        "notes": "版本范围未核实，U1/U4 复验时补充",
    }


class TestPositive:
    def test_verified_meta_passes_schema_and_model(self, schema_resolver):
        jsonschema.validate(_verified_meta(), META_SCHEMA, resolver=schema_resolver)
        RuleMetadata.from_dict(_verified_meta())

    def test_not_applicable_secret_rule_without_source(self, schema_resolver):
        meta = RuleMetadata(
            rule_id="SECRETS_GITHUB_TOKEN",
            verification_status="NOT_APPLICABLE",
            severity="high",
            severity_rationale="仓库凭据，格式规则不依赖客户端语义",
            applicable_tools=["*"],
            applicable_versions=["unknown"],
        )
        jsonschema.validate(meta.to_dict(), META_SCHEMA, resolver=schema_resolver)

    def test_unverified_low_is_allowed(self, schema_resolver):
        meta = RuleMetadata(
            rule_id="SOME_FUTURE_HINT",
            verification_status="UNVERIFIED",
            severity="low",
            severity_rationale="语义未核实，仅低置信提示",
            applicable_tools=["*"],
            applicable_versions=["unknown"],
        )
        jsonschema.validate(meta.to_dict(), META_SCHEMA, resolver=schema_resolver)

    def test_scanresult_roundtrip_with_metadata(self, schema_resolver):
        meta = RuleMetadata.from_dict(_verified_meta())
        finding = Finding(
            rule_id="CLAUDE_BYPASS_PERMISSIONS_MODE",
            category="ai_config",
            tool="claude_code",
            severity="high",
            message="启用免审批模式",
            path=".claude/settings.json",
            remediation="改用 default 模式",
            fingerprint="ab" * 16,
        )
        result = ScanResult(findings=(finding,), rule_metadata=(meta,), scanned_files=1)
        data = result.to_dict()
        jsonschema.validate(data, RESULT_SCHEMA, resolver=schema_resolver)
        restored = ScanResult.from_dict(data)
        assert restored.rule_metadata[0].rule_id == "CLAUDE_BYPASS_PERMISSIONS_MODE"

    def test_scanresult_without_metadata_still_valid(self, schema_resolver):
        data = ScanResult().to_dict()
        jsonschema.validate(data, RESULT_SCHEMA, resolver=schema_resolver)


class TestStatusSeverityCaps:
    @pytest.mark.parametrize("severity", ["high", "critical"])
    def test_unverified_high_or_critical_rejected_by_model(self, severity):
        with pytest.raises(ModelValidationError, match="caps severity"):
            RuleMetadata(
                rule_id="SOME_FUTURE_HINT",
                verification_status="UNVERIFIED",
                severity=severity,
                severity_rationale="测试",
                applicable_versions=["unknown"],
            )

    @pytest.mark.parametrize("severity", ["high", "critical"])
    def test_unverified_high_or_critical_rejected_by_schema(self, severity, schema_resolver):
        data = {
            "rule_id": "SOME_FUTURE_HINT",
            "verification_status": "UNVERIFIED",
            "severity": severity,
            "severity_rationale": "测试",
            "source_url": "",
            "verified_at": "unknown",
            "applicable_tools": ["*"],
            "applicable_versions": ["unknown"],
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(data, META_SCHEMA, resolver=schema_resolver)

    def test_conservative_assumption_high_rejected(self):
        with pytest.raises(ModelValidationError, match="caps severity"):
            RuleMetadata(
                rule_id="SOME_CONSERVATIVE",
                verification_status="CONSERVATIVE_ASSUMPTION",
                severity="high",
                severity_rationale="测试",
                source_url="https://example.com/docs",
                verified_at="2026-12-09",
                applicable_versions=["unknown"],
            )

    def test_conservative_assumption_medium_allowed(self):
        RuleMetadata(
            rule_id="SOME_CONSERVATIVE",
            verification_status="CONSERVATIVE_ASSUMPTION",
            severity="medium",
            severity_rationale="基于官方安全原则的保守提示",
            source_url="https://modelcontextprotocol.io/specification/2025-06-18",
            verified_at="2026-12-09",
            applicable_versions=["unknown"],
        )

    def test_verified_critical_allowed(self):
        RuleMetadata(
            rule_id="CODEX_SANDBOX_FULL_ACCESS",
            verification_status="VERIFIED",
            severity="critical",
            severity_rationale="官方明示为最高自主权排除项",
            source_url="https://openai.com/zh-Hant/index/running-codex-safely",
            verified_at="2026-12-09",
            applicable_versions=["unknown"],
        )


class TestEvidenceRequirements:
    def test_verified_without_source_url_rejected(self, schema_resolver):
        data = _verified_meta()
        data["source_url"] = ""
        with pytest.raises(ModelValidationError, match="official http\\(s\\) source_url"):
            RuleMetadata.from_dict(data)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(data, META_SCHEMA, resolver=schema_resolver)

    def test_verified_without_date_rejected(self):
        data = _verified_meta()
        data["verified_at"] = "unknown"
        with pytest.raises(ModelValidationError, match="verification date"):
            RuleMetadata.from_dict(data)

    def test_conservative_without_source_rejected(self):
        with pytest.raises(ModelValidationError, match="source_url"):
            RuleMetadata(
                rule_id="SOME_CONSERVATIVE",
                verification_status="CONSERVATIVE_ASSUMPTION",
                severity="medium",
                severity_rationale="测试",
                applicable_versions=["unknown"],
            )

    def test_empty_versions_without_notes_rejected(self):
        meta = _verified_meta()
        meta.pop("notes")
        with pytest.raises(ModelValidationError, match="notes"):
            RuleMetadata.from_dict(meta)

    def test_unknown_rule_metadata_field_rejected(self):
        data = _verified_meta()
        data["invented"] = True
        with pytest.raises(ModelValidationError, match="unknown RuleMetadata fields"):
            RuleMetadata.from_dict(data)
