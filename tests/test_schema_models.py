"""Cross-validation tests: Python models <-> JSON Schemas (stage 01 contract freeze)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from agentsentry.models import REDACTED, Finding, ModelValidationError, ScanResult

REPO_ROOT = Path(__file__).resolve().parents[1]
FINDING_SCHEMA = json.loads((REPO_ROOT / "schemas" / "finding.schema.json").read_text("utf-8"))
RESULT_SCHEMA = json.loads((REPO_ROOT / "schemas" / "result.schema.json").read_text("utf-8"))

SCHEMA_DIR = REPO_ROOT / "schemas"

# 让 $ref 解析在 schemas/ 目录内进行
_FINDER = jsonschema.RefResolver(base_uri=SCHEMA_DIR.as_uri(), referrer=FINDING_SCHEMA)


def _valid_finding_dict() -> dict:
    return {
        "schema_version": "1.0",
        "rule_id": "SECRETS_GITHUB_TOKEN",
        "category": "secret",
        "tool": "generic",
        "severity": "high",
        "message": "检测到疑似访问令牌",
        "path": "relative/path.env",
        "line": 3,
        "column": 1,
        "evidence": REDACTED,
        "remediation": "撤销并轮换该密钥，改用环境变量或密钥管理器",
        "fingerprint": "a1b2c3d4e5f6a7b8a1b2c3d4e5f6a7b8",
        "references": ["https://docs.github.com/code-security/secret-scanning"],
    }


class TestFindingPositive:
    def test_valid_dict_passes_jsonschema(self):
        jsonschema.validate(_valid_finding_dict(), FINDING_SCHEMA)

    def test_valid_dict_roundtrips_through_model(self):
        finding = Finding.from_dict(_valid_finding_dict())
        jsonschema.validate(finding.to_dict(), FINDING_SCHEMA)
        assert finding.evidence == REDACTED

    def test_model_instance_validates_against_schema(self):
        finding = Finding(
            rule_id="CLAUDE_OVERBROAD_BASH_ALLOW",
            category="ai_config",
            tool="claude_code",
            severity="high",
            message="permissions.allow 包含全量 Bash 通配",
            path=".claude/settings.json",
            line=5,
            column=9,
            remediation="收窄允许的命令模式",
            fingerprint="0123456789abcdef0123456789abcdef",
        )
        jsonschema.validate(finding.to_dict(), FINDING_SCHEMA)

    def test_evidence_defaults_to_redacted(self):
        finding = Finding(
            rule_id="MCP_PLAINTEXT_URL",
            category="ai_config",
            tool="mcp",
            severity="medium",
            message="url 为明文 http",
            path="configs/mcp.json",
            remediation="改用 https",
            fingerprint="f" * 32,
        )
        assert finding.evidence == REDACTED


class TestFindingNegative:
    @pytest.mark.parametrize(
        "mutation",
        [
            lambda d: d.update(severity="blocker"),
            lambda d: d.update(line=0),
            lambda d: d.update(column=-1),
            lambda d: d.update(path="/absolute/path.env"),
            lambda d: d.update(path="C:\\Users\\proj\\.env"),
            lambda d: d.update(path="a/../b.env"),
            lambda d: d.update(rule_id="lowercase_rule"),
            lambda d: d.update(category="random"),
            lambda d: d.update(tool="gemini"),
            lambda d: d.update(schema_version="2.0"),
            lambda d: d.update(references=["ftp://example.com"]),
            lambda d: d.pop("fingerprint"),
            lambda d: d.update(message=""),
        ],
    )
    def test_invalid_dict_rejected_by_schema_and_model(self, mutation):
        data = _valid_finding_dict()
        mutation(data)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(data, FINDING_SCHEMA)
        with pytest.raises(ModelValidationError):
            Finding.from_dict(data)

    def test_unknown_field_rejected_by_model(self):
        data = _valid_finding_dict()
        data["extra_field"] = "x"
        with pytest.raises(ModelValidationError, match="unknown Finding fields"):
            Finding.from_dict(data)


class TestScanResult:
    def test_valid_result_passes_schema_and_roundtrips(self):
        finding = Finding.from_dict(_valid_finding_dict())
        result = ScanResult(
            findings=(finding,),
            warnings=("skipped binary file: blob.bin",),
            metrics={"duration_ms": 12, "tools_run": 1},
            scanned_files=10,
            skipped_files=2,
        )
        data = result.to_dict()
        jsonschema.validate(data, RESULT_SCHEMA, resolver=_FINDER)
        restored = ScanResult.from_dict(data)
        assert restored.scanned_files == 10
        assert restored.findings[0].rule_id == "SECRETS_GITHUB_TOKEN"

    def test_empty_result_is_valid(self):
        result = ScanResult()
        jsonschema.validate(result.to_dict(), RESULT_SCHEMA, resolver=_FINDER)

    @pytest.mark.parametrize(
        "mutation",
        [
            lambda d: d.update(scanned_files=-1),
            lambda d: d.update(skipped_files=-1),
            lambda d: d.update(schema_version="9.9"),
            lambda d: d.pop("metrics"),
            lambda d: d.update(findings=[{"not": "a finding"}]),
        ],
    )
    def test_invalid_result_rejected(self, mutation):
        data = ScanResult(
            findings=(Finding.from_dict(_valid_finding_dict()),)
        ).to_dict()
        mutation(data)
        with pytest.raises((jsonschema.ValidationError, ModelValidationError)):
            jsonschema.validate(data, RESULT_SCHEMA, resolver=_FINDER)
            ScanResult.from_dict(data)

    def test_result_rejects_non_finding_entries(self):
        with pytest.raises(ModelValidationError, match="Finding instances"):
            ScanResult(findings=("oops",))  # type: ignore[list-item]
