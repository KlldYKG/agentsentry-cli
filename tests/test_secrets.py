"""Secret detector tests (stage 04).

Table-driven per-rule positive/negative checks (all 25 rules), plus
redaction guarantees, scope restrictions, and catastrophic-regex
performance guard. Runs fully offline (pytest-socket).
"""

from __future__ import annotations

import time

import pytest

from agentsentry.detectors.secrets import _in_generic_scope
from agentsentry.engine.registry import default_registry
from agentsentry.engine.scanner import FileContext

REPO_ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]

SPECS = {s.rule_id: s for s in default_registry.detectors()}


def _ctx(rel_path: str, text: str) -> FileContext:
    return FileContext(rel_path=rel_path, text=text, size_bytes=len(text.encode("utf-8")), root="/tmp")


def _run(rule_id: str, rel_path: str, text: str):
    spec = SPECS[rule_id]
    return list(spec.detect(_ctx(rel_path, text)))


# (rule_id, positive line, negative lines, filename)
RULE_SAMPLES = [
    ("SECRETS_AWS_ACCESS_KEY_ID", "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE",
     ["AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}", "# IDs start with AKIA",
      "AWS_ACCESS_KEY_ID_PLACEHOLDER=<your-access-key-id>"], "aws.env"),
    ("SECRETS_AWS_SECRET_ACCESS_KEY", "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
     ["AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}", "# secret access keys are 40 chars"], "aws.env"),
    ("SECRETS_GITHUB_TOKEN", "GITHUB_TOKEN=ghp_" + "a1b2c3d4" * 4 + "01ab",
     ["GITHUB_TOKEN=${GITHUB_TOKEN}", "# classic PATs use the ghp_ prefix",
      "GITHUB_TOKEN_EXAMPLE=ghp_SHORT"], "github.env"),
    ("SECRETS_GITLAB_PAT", "GITLAB_TOKEN=glpat-0123456789ABCDEFfake",
     ["GITLAB_TOKEN=${GITLAB_TOKEN}", "# glpat- prefix denotes tokens"], "gitlab.env"),
    ("SECRETS_SLACK_BOT_TOKEN", "SLACK_BOT_TOKEN=xoxb-123456789-123456789-abcdefghijklmnopqrstuvwx",
     ["SLACK_BOT_TOKEN=${SLACK_BOT_TOKEN}", "# xoxb- prefix denotes bot tokens"], "slack.env"),
    ("SECRETS_SLACK_APP_TOKEN", "SLACK_APP_TOKEN=xapp-1-A00000000-1111111111-abcdefghijklmnopqrstuvwx",
     ["SLACK_APP_TOKEN=${SLACK_APP_TOKEN}"], "slack.env"),
    ("SECRETS_OPENAI_API_KEY", "OPENAI_API_KEY=sk-proj-" + "a1b2c3d4" * 6,
     ["OPENAI_API_KEY=${OPENAI_API_KEY}", "OPENAI_API_KEY=sk-EXAMPLE"], "openai.env"),
    ("SECRETS_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY=sk-ant-api03-" + "a1b2c3d4" * 5 + "ab",
     ["ANTHROPIC_API_KEY=sk-ant-EXAMPLE", "ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}"], "anthropic.env"),
    ("SECRETS_GOOGLE_API_KEY", "GOOGLE_API_KEY=AIza" + "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r",
     ["GOOGLE_API_KEY=${GOOGLE_API_KEY}", "# AIza prefix denotes Google keys"], "google.env"),
    ("SECRETS_HUGGINGFACE_TOKEN", "HF_TOKEN=hf_" + "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6ef",
     ["HF_TOKEN=${HF_TOKEN}", "# hf_ prefix denotes tokens"], "hf.env"),
    ("SECRETS_OPENROUTER_API_KEY", "OPENROUTER_API_KEY=sk-or-v1-" + "a1b2c3d4" * 8,
     ["OPENROUTER_API_KEY=${OPENROUTER_API_KEY}"], "openrouter.env"),
    ("SECRETS_STRIPE_SECRET_KEY", "STRIPE_API_KEY=sk_test_" + "a1b2c3d4e5f6a7b8c9d0e1f2",
     ["STRIPE_API_KEY=sk_test_EXAMPLE", "# sk_live_ keys can charge money",
      "STRIPE_API_KEY=${STRIPE_API_KEY}"], "stripe.env"),
    ("SECRETS_SENDGRID_API_KEY", "SENDGRID_API_KEY=SG.0123456789abcdefghijkl.0123456789abcdefghijklmnopqrstuvwxyz0123456",
     ["SENDGRID_API_KEY=${SENDGRID_API_KEY}", "# SG. prefix denotes API keys"], "sendgrid.env"),
    ("SECRETS_TWILIO_API_KEY", "TWILIO_API_KEY=SK0123456789abcdef0123456789abcdef",
     ["The operator code SK0123456789abcdef0123456789abcdef appears in a runbook."], "twilio.env"),
    ("SECRETS_NPM_TOKEN", "NPM_TOKEN=npm_" + "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6ef01",
     ["//registry.npmjs.org/:_authToken=${NPM_TOKEN}", "# npm_ prefix denotes tokens"], "npm.env"),
    ("SECRETS_PYPI_TOKEN", "PYPI_TOKEN=pypi-AgEIcHlwaS5vcmcEXAMPLE" + "a1b2c3d4" * 5,
     ["PYPI_TOKEN=${PYPI_TOKEN}", "# pypi- prefix denotes upload tokens"], "pypi.env"),
    ("SECRETS_MONGODB_SRV_URI", "MONGODB_URI=mongodb+srv://dbuser:fictionalPassword123@cluster0.example.mongodb.net/appdb",
     ["MONGODB_URI=mongodb+srv://cluster0.example.mongodb.net/appdb",
      "MONGODB_URI=${MONGODB_URI}"], "db.env"),
    ("SECRETS_POSTGRES_URI", "DATABASE_URL=postgres://appuser:fakeDbPassword@db.internal.example:5432/appdb",
     ["DATABASE_URL=postgres://db.internal.example:5432/appdb"], "db.env"),
    ("SECRETS_MYSQL_URI", "MYSQL_URI=mysql://root:fakeRootPassword@10.0.0.5:3306/appdb",
     ["MYSQL_URI=mysql://10.0.0.5:3306/appdb"], "db.env"),
    ("SECRETS_PRIVATE_KEY_BLOCK", "-----BEGIN PRIVATE KEY-----",
     ["-----BEGIN PUBLIC KEY-----", "# never commit your BEGIN PRIVATE KEY block"], "key.pem"),
    ("SECRETS_JWT", "AUTH_JWT=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmaWN0aW9uYWwifQ." + "a1b2c3d4" * 8,
     ["# JWTs have three dot-separated segments",
      "AUTH_JWT=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmaWN0aW9uYWwifQ"], "auth.env"),
    ("SECRETS_GENERIC_API_KEY", "API_KEY=0123456789abcdef0123456789abcdef",
     ["API_KEY=${API_KEY}", "API_KEY=<your-api-key>", "API_KEY=",
      "# the api_key value is configured in the dashboard"], "settings.env"),
    ("SECRETS_GENERIC_TOKEN", "AUTH_TOKEN=fictionalToken0123456789abcdef",
     ["AUTH_TOKEN=${AUTH_TOKEN}", "AUTH_TOKEN=<required>",
      "GITHUB_TOKEN_EXAMPLE=ghp_SHORT"], "settings.env"),
    ("SECRETS_GENERIC_PASSWORD", "DB_PASSWORD=fictionalPassword0123456789",
     ["DB_PASSWORD=${DB_PASSWORD}", "DB_PASSWORD=<required>", "DB_PASSWORD="], "db.env"),
    ("SECRETS_HIGH_ENTROPY_ASSIGNMENT", "SIGNING_SECRET=j9Xk2LpQw8ZrT5vBn7Ym4Cd6Fg1Hs3Aa",
     ["SIGNING_SECRET=${SIGNING_SECRET}", "SIGNING_SECRET=abcdefghijklmnop",
      "SECRET_PLACEHOLDER=<your-secret>", "SESSION_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "HASH_EXAMPLE=" + "a1b2c3d4" * 8], "settings.env"),
]


class TestPerRulePositivesAndNegatives:
    @pytest.mark.parametrize("rule_id,pos_line,neg_lines,filename", RULE_SAMPLES)
    def test_positive_detected(self, rule_id, pos_line, neg_lines, filename):
        findings = _run(rule_id, filename, pos_line + "\n")
        assert len(findings) == 1, f"{rule_id} must fire exactly once on its positive sample"
        f = findings[0]
        assert f.rule_id == rule_id
        assert f.category == "secret"
        assert f.evidence == "<redacted>"
        assert pos_line not in f.message  # raw value never leaks into message

    @pytest.mark.parametrize("rule_id,pos_line,neg_lines,filename", RULE_SAMPLES)
    def test_negatives_not_detected(self, rule_id, pos_line, neg_lines, filename):
        text = "\n".join(neg_lines) + "\n"
        findings = _run(rule_id, filename, text)
        assert findings == [], f"{rule_id} fired on negative lines: {[f.line for f in findings]}"


class TestGuarantees:
    def test_registry_has_at_least_20_secret_rules(self):
        assert len(SPECS) >= 20

    def test_evidence_redacted_everywhere(self, tmp_path):
        (tmp_path / "x.env").write_text(
            "GITHUB_TOKEN=ghp_" + "a1b2c3d4" * 4 + "01ab\nAPI_KEY=0123456789abcdef0123456789abcdef\n",
            encoding="utf-8",
        )
        from agentsentry.engine.scanner import scan

        result = scan(tmp_path, default_registry)
        assert len(result.findings) >= 2
        for f in result.findings:
            assert f.evidence == "<redacted>"
            assert "ghp_" not in f.message
            assert "ghp_" not in json_of_warnings(result.warnings)

    def test_private_key_reports_header_only(self, tmp_path):
        body = "-----BEGIN PRIVATE KEY-----\n" + "MIIfake" * 40 + "\n-----END PRIVATE KEY-----\n"
        findings = _run("SECRETS_PRIVATE_KEY_BLOCK", "key.pem", body)
        assert len(findings) == 1
        assert findings[0].line == 1  # header line only
        assert "MIIfake" not in findings[0].message
        assert findings[0].evidence == "<redacted>"

    def test_generic_scope_restriction(self):
        assert _in_generic_scope(".env")
        assert _in_generic_scope("config/.env.local")
        assert _in_generic_scope(".claude/settings.json")
        assert _in_generic_scope("docs/PROMPT.md")
        assert not _in_generic_scope("src/app.py")
        assert not _in_generic_scope("key.pem")

    def test_generic_rules_do_not_fire_outside_scope(self):
        # api_key assignment inside a Python file: out of scope for v0.1
        findings = _run("SECRETS_GENERIC_API_KEY", "src/app.py", "API_KEY=0123456789abcdef0123456789abcdef\n")
        assert findings == []

    def test_long_input_performance(self):
        line = "GITHUB_TOKEN=ghp_" + "a1b2c3d4" * 4 + "01ab\n"
        filler = "# " + "x" * 120 + "\n"
        text = filler * 4000 + line * 50  # ~560KB with 50 real tokens
        started = time.perf_counter()
        findings = _run("SECRETS_GITHUB_TOKEN", "bulk.env", text)
        elapsed = time.perf_counter() - started
        assert len(findings) == 50
        assert elapsed < 5.0, f"regex on long input took {elapsed:.2f}s — possible catastrophic backtracking"

    def test_evidence_table_covers_all_rules(self):
        from agentsentry.detectors.secrets import RULES_REVISED_2026_12_14, evidence_table

        rows = {r["rule_id"]: r for r in evidence_table()}
        secret_ids = {rid for rid in SPECS if rid.startswith("SECRETS_")}
        assert set(rows) == secret_ids  # 阶段 05 起注册表另含 AI 规则，不属于本表
        for rid, row in rows.items():
            assert row["source_url"]
            if rid in RULES_REVISED_2026_12_14:
                assert row["verified_at"] == "2026-12-14"
                assert row["version"] == "2"
            else:
                assert row["verified_at"] == "2026-12-09"
                assert row["version"] == "1"


class TestRoadmapV02:
    """RM-1..RM-3 regression tests (docs/roadmap-v0.2.md)."""

    def test_rm1_ghs_ghu_covered_by_existing_rule(self):
        # RM-1 前提勘误：现有 SECRETS_GITHUB_TOKEN 规则已覆盖 ghs_/ghu_/gho_
        # （36 位字母数字）；样本把覆盖固化为回归防线。
        body = "0123456789abcdefghijklmnopqrstuvwxyz"  # exactly 36 alnum
        for prefix in ("ghs_", "ghu_", "gho_", "ghp_"):
            findings = _run("SECRETS_GITHUB_TOKEN", "github.env", f"ACTIONS_TOKEN={prefix}{body}\n")
            assert len(findings) == 1, prefix
            assert findings[0].line == 1

    def test_rm1_short_ghs_not_flagged(self):
        assert _run("SECRETS_GITHUB_TOKEN", "github.env", "GITHUB_TOKEN=ghs_SHORT\n") == []

    def test_rm2_asia_prefix(self):
        findings = _run("SECRETS_AWS_ACCESS_KEY_ID", "aws.env",
                        "AWS_ACCESS_KEY_ID=ASIAIOSFODNN7EXAMPLE\n")
        assert len(findings) == 1
        assert findings[0].column == 19  # value starts after "AWS_ACCESS_KEY_ID=" (18 chars)
        # AKIA 判定不变（无回归）
        assert len(_run("SECRETS_AWS_ACCESS_KEY_ID", "aws.env",
                        "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n")) == 1
        # 长度错误不触发
        assert _run("SECRETS_AWS_ACCESS_KEY_ID", "aws.env",
                    "AWS_ACCESS_KEY_ID=ASIAIOSFODNN7EXAMPL\n") == []

    def test_rm3_username_only_uris(self):
        for rule, line in (
            ("SECRETS_POSTGRES_URI", "DATABASE_URL=postgres://dbadmin@db.internal.example:5432/appdb"),
            ("SECRETS_MYSQL_URI", "MYSQL_URI=mysql://dbadmin@10.0.0.5:3306/appdb"),
            ("SECRETS_MONGODB_SRV_URI", "MONGODB_URI=mongodb+srv://dbuser@cluster0.example.mongodb.net/appdb"),
        ):
            assert len(_run(rule, "db.env", line + "\n")) == 1, rule
        # user:pass@host 形态不变（含 @ 的密码本就完整匹配——RM-3 前提勘误）
        assert len(_run("SECRETS_POSTGRES_URI", "db.env",
                        "DATABASE_URL=postgres://user:p@ss@host/db\n")) == 1
        # 无凭据连接串不触发
        assert _run("SECRETS_POSTGRES_URI", "db.env",
                    "DATABASE_URL=postgres://db.internal.example:5432/appdb\n") == []


def json_of_warnings(warnings):
    import json

    return json.dumps(list(warnings), ensure_ascii=False)
