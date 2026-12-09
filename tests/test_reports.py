"""Stage 06 tests: reporter consistency (contracts.md §6).

Invariants:
- terminal / JSON / SARIF represent the SAME findings set;
- SARIF validates against the official OASIS 2.1.0 schema (vendored);
- SARIF extension metadata lives in properties, standard fields untouched;
- JSON rule_metadata validates against schemas/rule-metadata.schema.json;
- --output keeps stdout clean (contract §6);
- no report ever renders raw matched secret values.
"""

from __future__ import annotations

import json
from pathlib import Path

from agentsentry.cli import main
from conftest import schema_validate

REPO_ROOT = Path(__file__).resolve().parents[1]

SARIF_SCHEMA = json.loads(
    (REPO_ROOT / "schemas" / "vendor" / "sarif-schema-2.1.0.json").read_text("utf-8")
)
RESULT_SCHEMA = json.loads(
    (REPO_ROOT / "schemas" / "result.schema.json").read_text("utf-8")
)
META_SCHEMA = json.loads(
    (REPO_ROOT / "schemas" / "rule-metadata.schema.json").read_text("utf-8")
)


def _make_project(tmp_path: Path) -> Path:
    project = tmp_path / "proj"
    (project / ".claude").mkdir(parents=True)
    (project / ".env").write_text(
        "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n",  # 官方文档规范示例，明确无效
        encoding="utf-8",
    )
    (project / ".claude" / "settings.json").write_text(
        '{\n  "permissions": {"defaultMode": "bypassPermissions"}\n}\n',
        encoding="utf-8",
    )
    return project


def _triples(findings: list[dict]) -> set[tuple]:
    return {(f["rule_id"], f["path"], f["line"], f["column"], f["severity"])
            for f in findings}


class TestConsistency:
    def test_three_formats_represent_same_findings(self, tmp_path, capsys):
        project = _make_project(tmp_path)
        outs = {}
        for fmt in ("json", "sarif"):
            out = tmp_path / f"out.{fmt}"
            assert main(["scan", str(project), "--format", fmt, "--output", str(out), "--fail-on", "critical"]) == 0
            outs[fmt] = json.loads(out.read_text(encoding="utf-8"))
        # terminal 到文件
        term_out = tmp_path / "out.txt"
        assert main(["scan", str(project), "--output", str(term_out), "--fail-on", "critical"]) == 0
        terminal_text = term_out.read_text(encoding="utf-8")

        json_triples = _triples(outs["json"]["findings"])
        # AWS key + bypass mode + ENV_READABLE（.env 存在且 settings 无 deny——
        # 跨文件规则端到端生效的实证）
        assert len(json_triples) == 3
        assert ("CLAUDE_ENV_READABLE", ".claude/settings.json", 1, 1, "low") in json_triples

        sarif_results = outs["sarif"]["runs"][0]["results"]
        sarif_triples = {
            (
                r["ruleId"],
                r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
                r["locations"][0]["physicalLocation"]["region"]["startLine"],
                r["locations"][0]["physicalLocation"]["region"]["startColumn"],
                {"error": "high", "warning": "medium", "note": "low"}[r["level"]],
            )
            for r in sarif_results
        }
        assert sarif_triples == json_triples

        for rule_id, path, line, col, _sev in json_triples:
            assert f"[{rule_id}] {path}:{line}:{col}" in terminal_text

    def test_sarif_validates_against_official_schema(self, tmp_path):
        project = _make_project(tmp_path)
        out = tmp_path / "out.sarif"
        assert main(["scan", str(project), "--format", "sarif", "--output", str(out), "--fail-on", "critical"]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        schema_validate(payload, SARIF_SCHEMA)
        run = payload["runs"][0]
        assert run["tool"]["driver"]["name"] == "agentsentry-cli"
        assert payload["version"] == "2.1.0"

    def test_sarif_properties_carry_evidence_chain(self, tmp_path):
        project = _make_project(tmp_path)
        out = tmp_path / "out.sarif"
        assert main(["scan", str(project), "--format", "sarif", "--output", str(out), "--fail-on", "critical"]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        run = payload["runs"][0]
        rules = {r["id"]: r for r in run["tool"]["driver"]["rules"]}
        aws = rules["SECRETS_AWS_ACCESS_KEY_ID"]
        assert aws["properties"]["verificationStatus"] == "NOT_APPLICABLE"
        assert aws["helpUri"].startswith("https://docs.aws.amazon.com/")
        # level 映射：high -> error；fingerprint 可回链基线
        results = {r["ruleId"]: r for r in run["results"]}
        assert results["SECRETS_AWS_ACCESS_KEY_ID"]["level"] == "error"
        assert "agentsentryFingerprint/v1" in results["SECRETS_AWS_ACCESS_KEY_ID"]["fingerprints"]

    def test_json_rule_metadata_validates_and_covers_all_rules(self, tmp_path):
        project = _make_project(tmp_path)
        out = tmp_path / "out.json"
        assert main(["scan", str(project), "--format", "json", "--output", str(out), "--fail-on", "critical"]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        schema_validate(payload, RESULT_SCHEMA)
        meta = payload["rule_metadata"]
        assert len(meta) >= 53
        for row in meta:
            schema_validate(row, META_SCHEMA)
        statuses = {row["rule_id"]: row for row in meta}
        assert statuses["SECRETS_AWS_ACCESS_KEY_ID"]["verification_status"] == "NOT_APPLICABLE"
        assert statuses["CLAUDE_BYPASS_PERMISSIONS_MODE"]["verification_status"] == "VERIFIED"
        assert statuses["CLAUDE_BYPASS_PERMISSIONS_MODE"]["source_url"].startswith("https://")

    def test_output_keeps_stdout_clean(self, tmp_path, capsys):
        project = _make_project(tmp_path)
        for fmt in ("terminal", "json", "sarif"):
            out = tmp_path / f"clean.{fmt}"
            assert main(["scan", str(project), "--format", fmt, "--output", str(out), "--fail-on", "critical"]) == 0
            captured = capsys.readouterr()
            assert captured.out == ""

    def test_terminal_never_renders_secret_values(self, tmp_path, capsys):
        project = _make_project(tmp_path)
        assert main(["scan", str(project), "--format", "terminal", "--fail-on", "critical"]) == 0
        out = capsys.readouterr().out
        assert "AKIAIOSFODNN7EXAMPLE" not in out
        assert "<redacted>" in out

    def test_json_and_sarif_never_renders_secret_values(self, tmp_path):
        project = _make_project(tmp_path)
        for fmt in ("json", "sarif"):
            out = tmp_path / f"secret-check.{fmt}"
            assert main(["scan", str(project), "--format", fmt, "--output", str(out), "--fail-on", "critical"]) == 0
            assert "AKIAIOSFODNN7EXAMPLE" not in out.read_text(encoding="utf-8")

    def test_deterministic_sarif(self, tmp_path):
        project = _make_project(tmp_path)
        first = tmp_path / "a.sarif"
        second = tmp_path / "b.sarif"
        assert main(["scan", str(project), "--format", "sarif", "--output", str(first), "--fail-on", "critical"]) == 0
        assert main(["scan", str(project), "--format", "sarif", "--output", str(second), "--fail-on", "critical"]) == 0
        assert first.read_text(encoding="utf-8") == second.read_text(encoding="utf-8")
