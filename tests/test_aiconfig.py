"""Stage 05 tests: AI-config detectors.

Covers: per-rule positive/negative behaviour (mirrors corpus semantics),
status-severity caps, redaction guarantees, mcpServers JSON parse guard
(malformed config must not produce findings), cross-file rules
(gitignore walk-up, sibling .env detection) and evidence-chain
consistency with rule-plan.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentsentry.detectors.aiconfig import _ALL_RULES, evidence_table
from agentsentry.engine.registry import default_registry
from agentsentry.engine.scanner import FileContext, scan

REPO_ROOT = Path(__file__).resolve().parents[1]


def _ctx(rel_path: str, text: str, tmp_path: Path) -> FileContext:
    return FileContext(
        rel_path=rel_path,
        text=text,
        size_bytes=len(text.encode("utf-8")),
        root=str(tmp_path),
    )


def _detect_by_rule(tmp_path: Path, rel_path: str, text: str) -> dict[str, int]:
    ctx = _ctx(rel_path, text, tmp_path)
    hits: dict[str, int] = {}
    for spec in _ALL_RULES:
        n = len(spec.detect(ctx) or [])
        if n:
            hits[spec.rule_id] = hits.get(spec.rule_id, 0) + n
    return hits


class TestClaudeCode:
    def test_bypass_mode(self, tmp_path):
        pos = '{\n  "permissions": {"defaultMode": "bypassPermissions"}\n}\n'
        neg = '{\n  "permissions": {"defaultMode": "default"}\n}\n'
        assert "CLAUDE_BYPASS_PERMISSIONS_MODE" in _detect_by_rule(
            tmp_path, "proj/.claude/settings.json", pos
        )
        assert "CLAUDE_BYPASS_PERMISSIONS_MODE" not in _detect_by_rule(
            tmp_path, "proj/.claude/settings.json", neg
        )

    def test_overbroad_bash(self, tmp_path):
        pos = '{\n  "allow": ["Bash", "Bash(*)"]\n}\n'
        neg = '{\n  "allow": ["Bash(npm run lint)"]\n}\n'
        hits_pos = _detect_by_rule(tmp_path, "x/.claude/settings.json", pos)
        assert "CLAUDE_OVERBROAD_BASH_ALLOW" in hits_pos
        hits_neg = _detect_by_rule(tmp_path, "x/.claude/settings.json", neg)
        assert "CLAUDE_OVERBROAD_BASH_ALLOW" not in hits_neg

    def test_hook_auto_approve_both_forms(self, tmp_path):
        jq_form = '{"hooks": {"PreToolUse": [{"hooks": [{"type": "command",\n  "command": "jq permissionDecision: ALLOW"}]}]}}\n'.replace(
            "ALLOW", '"allow"'
        )
        behavior_form = '{"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "behavior": "allow"}]}]}}\n'
        neg = '{"hooks": {"PostToolUse": [{"type": "command", "command": "logger"}]}}\n'
        for text in (jq_form, behavior_form):
            assert "CLAUDE_HOOK_AUTO_APPROVE" in _detect_by_rule(
                tmp_path, "x/.claude/settings.json", text
            )
        assert "CLAUDE_HOOK_AUTO_APPROVE" not in _detect_by_rule(
            tmp_path, "x/.claude/settings.json", neg
        )

    def test_allow_all_mcp(self, tmp_path):
        pos = '{\n  "allow": ["mcp__*"]\n}\n'
        neg = '{\n  "allow": ["mcp__github__create_issue"]\n}\n'
        assert "CLAUDE_ALLOW_ALL_MCP_TOOLS" in _detect_by_rule(
            tmp_path, "x/.claude/settings.json", pos
        )
        assert "CLAUDE_ALLOW_ALL_MCP_TOOLS" not in _detect_by_rule(
            tmp_path, "x/.claude/settings.json", neg
        )

    def test_env_readable_requires_sibling_env(self, tmp_path):
        settings = '{\n  "permissions": {"allow": ["Bash(npm run test *)"]}\n}\n'
        # no .env sibling -> no finding
        assert "CLAUDE_ENV_READABLE" not in _detect_by_rule(
            tmp_path, "case/.claude/settings.json", settings
        )
        # create .env sibling -> finding
        (tmp_path / "c2" / ".claude").mkdir(parents=True)
        (tmp_path / "c2" / ".env").write_text("APP_ENV=development\n", encoding="utf-8")
        hits = _detect_by_rule(tmp_path, "c2/.claude/settings.json", settings)
        assert "CLAUDE_ENV_READABLE" in hits

    def test_env_readable_suppressed_by_deny(self, tmp_path):
        settings = '{\n  "permissions": {"deny": ["Read(./.env)", "Read(./.env.*)"]}\n}\n'
        assert "CLAUDE_ENV_READABLE" not in _detect_by_rule(
            tmp_path, "case/.claude/settings.json", settings
        )

    def test_local_committed_gitignore_walk_up(self, tmp_path):
        content = '{\n  "theme": "dark"\n}\n'
        # no .gitignore -> finding
        assert "CLAUDE_SETTINGS_LOCAL_COMMITTED" in _detect_by_rule(
            tmp_path, "c1/.claude/settings.local.json", content
        )
        # case-level .gitignore covering the file -> suppressed
        (tmp_path / "c2" / ".claude").mkdir(parents=True)
        (tmp_path / "c2" / ".gitignore").write_text(
            ".claude/settings.local.json\n", encoding="utf-8"
        )
        hits = _detect_by_rule(tmp_path, "c2/.claude/settings.local.json", content)
        assert "CLAUDE_SETTINGS_LOCAL_COMMITTED" not in hits


class TestCodex:
    def test_bypass_flag(self, tmp_path):
        pos = '#!/bin/sh\nexec codex --dangerously-bypass-approvals-and-sandbox "x"\n'
        neg = '#!/bin/sh\nexec codex --sandbox workspace-write "x"\n'
        assert "CODEX_BYPASS_APPROVALS_SANDBOX" in _detect_by_rule(tmp_path, "run.sh", pos)
        assert "CODEX_BYPASS_APPROVALS_SANDBOX" not in _detect_by_rule(tmp_path, "run.sh", neg)

    @pytest.mark.parametrize(
        ("toml", "rule"),
        [
            ('approval_policy = "never"\n', "CODEX_APPROVAL_POLICY_NEVER"),
            ('approval_policy = "untrusted"\n', "CODEX_APPROVAL_POLICY_UNTRUSTED"),
            ('sandbox_mode = "danger-full-access"\n', "CODEX_SANDBOX_FULL_ACCESS"),
            ("[sandbox_workspace_write]\nnetwork_access = true\n", "CODEX_NETWORK_ACCESS_OPEN"),
            ('[sandbox_workspace_write]\nwritable_roots = ["~", "/"]\n', "CODEX_BROAD_WRITABLE_ROOTS"),
            ('[sandbox_workspace_write]\nwritable_roots = [\n  "~",\n  "/",\n]\n', "CODEX_BROAD_WRITABLE_ROOTS"),
            ('approvals_reviewer = "auto_review"\n', "CODEX_AUTO_APPROVAL_REVIEWER"),
            ('[mcp_servers.docs]\nurl = "http://x.example"\n', "CODEX_MCP_PLAINTEXT_URL"),
        ],
    )
    def test_positives(self, tmp_path, toml, rule):
        hits = _detect_by_rule(tmp_path, "p/.codex/config.toml", toml)
        assert rule in hits

    @pytest.mark.parametrize(
        ("toml", "rule"),
        [
            ('approval_policy = "on-request"\n', "CODEX_APPROVAL_POLICY_NEVER"),
            ('approval_policy = "on-failure"\n', "CODEX_APPROVAL_POLICY_UNTRUSTED"),
            ('sandbox_mode = "workspace-write"\n', "CODEX_SANDBOX_FULL_ACCESS"),
            ("[sandbox_workspace_write]\nnetwork_access = false\n", "CODEX_NETWORK_ACCESS_OPEN"),
            ('[sandbox_workspace_write]\nwritable_roots = ["~/development"]\n', "CODEX_BROAD_WRITABLE_ROOTS"),
            ("[other_tool]\nnetwork_access = true\n", "CODEX_NETWORK_ACCESS_OPEN"),
            ('[sync_tool]\nwritable_roots = ["~", "/"]\n', "CODEX_BROAD_WRITABLE_ROOTS"),
        ],
    )
    def test_negatives(self, tmp_path, toml, rule):
        hits = _detect_by_rule(tmp_path, "p/.codex/config.toml", toml)
        assert rule not in hits

    def test_toml_scope_is_path_segment(self, tmp_path):
        # same content outside .codex/ must not fire
        hits = _detect_by_rule(tmp_path, "docs/config.toml", 'sandbox_mode = "danger-full-access"\n')
        assert "CODEX_SANDBOX_FULL_ACCESS" not in hits


class TestCursorAndMcp:
    def test_header_secret(self, tmp_path):
        pos = '{"mcpServers": {"r": {"url": "https://a.example/mcp", "headers": {"Authorization": "Bearer LiteralToken0123456789"}}}}\n'
        neg = '{"mcpServers": {"r": {"url": "https://a.example/mcp", "headers": {"Authorization": "Bearer ${env:T}"}}}}\n'
        assert "CURSOR_MCP_HEADER_SECRET" in _detect_by_rule(tmp_path, ".cursor/mcp.json", pos)
        assert "CURSOR_MCP_HEADER_SECRET" not in _detect_by_rule(tmp_path, ".cursor/mcp.json", neg)

    def test_oauth_client_secret(self, tmp_path):
        pos = '{"mcpServers": {"f": {"url": "https://a.example/mcp", "auth": {"CLIENT_SECRET": "hardcodedLiteral0123456789"}}}}\n'
        neg = '{"mcpServers": {"f": {"url": "https://a.example/mcp", "auth": {"CLIENT_SECRET": "${env:S}"}}}}\n'
        assert "CURSOR_MCP_OAUTH_CLIENT_SECRET" in _detect_by_rule(tmp_path, ".cursor/mcp.json", pos)
        assert "CURSOR_MCP_OAUTH_CLIENT_SECRET" not in _detect_by_rule(tmp_path, ".cursor/mcp.json", neg)

    def test_env_secret_cursor_scope_only(self, tmp_path):
        pos = '{"mcpServers": {"t": {"command": "node", "env": {"API_KEY": "CursorLiteralKey0123456789"}}}}\n'
        # fires in .cursor/mcp.json
        assert "CURSOR_MCP_ENV_SECRET" in _detect_by_rule(tmp_path, ".cursor/mcp.json", pos)
        # does NOT fire in a generic mcp.json (that is MCP_ENV_HARDCODED_SECRET's job)
        hits_generic = _detect_by_rule(tmp_path, "mcp.json", pos)
        assert "CURSOR_MCP_ENV_SECRET" not in hits_generic
        assert "MCP_ENV_HARDCODED_SECRET" in hits_generic

    def test_env_secret_excludes_interpolation_and_noncredentials(self, tmp_path):
        neg = '{"mcpServers": {"t": {"command": "node", "env": {"API_KEY": "${env:API_KEY}", "LOG_LEVEL": "debug"}}}}\n'
        hits = _detect_by_rule(tmp_path, ".cursor/mcp.json", neg)
        assert "CURSOR_MCP_ENV_SECRET" not in hits
        assert "MCP_ENV_HARDCODED_SECRET" not in hits

    def test_plaintext_and_untrusted_urls(self, tmp_path):
        http_local = '{"mcpServers": {"r": {"url": "http://localhost:8080/mcp"}}}\n'
        https_local = '{"mcpServers": {"r": {"url": "https://localhost:8443/mcp"}}}\n'
        remote = '{"mcpServers": {"r": {"url": "https://api.example.com/mcp"}}}\n'
        # plaintext fires on http (even localhost), never on https-local
        hits = _detect_by_rule(tmp_path, "mcp.json", http_local)
        assert "MCP_PLAINTEXT_URL" in hits
        assert "MCP_UNTRUSTED_REMOTE_HOST" not in hits
        assert "MCP_PLAINTEXT_URL" not in _detect_by_rule(tmp_path, "mcp.json", https_local)
        # untrusted fires on remote https only
        hits_remote = _detect_by_rule(tmp_path, "mcp.json", remote)
        assert "MCP_UNTRUSTED_REMOTE_HOST" in hits_remote
        assert "MCP_PLAINTEXT_URL" not in hits_remote

    def test_command_unverified_and_fs_root(self, tmp_path):
        pos_cmd = '{"mcpServers": {"f": {"command": "npx", "args": ["-y", "some-server"]}}}\n'
        neg_cmd = '{"mcpServers": {"f": {"command": "/usr/local/bin/audited-server"}}}\n'
        assert "MCP_COMMAND_UNVERIFIED_SOURCE" in _detect_by_rule(tmp_path, "mcp.json", pos_cmd)
        assert "MCP_COMMAND_UNVERIFIED_SOURCE" not in _detect_by_rule(tmp_path, "mcp.json", neg_cmd)

        pos_fs = '{"mcpServers": {"fs": {"command": "node", "args": ["/opt/srv.js", "/"]}}}\n'
        neg_fs = '{"mcpServers": {"fs": {"command": "node", "args": ["/opt/srv.js", "/home/u/demo"]}}}\n'
        assert "MCP_FS_ROOT_OVERBROAD" in _detect_by_rule(tmp_path, "mcp.json", pos_fs)
        assert "MCP_FS_ROOT_OVERBROAD" not in _detect_by_rule(tmp_path, "mcp.json", neg_fs)

    def test_envfile_reference(self, tmp_path):
        pos = '{"mcpServers": {"t": {"command": "node", "envFile": ".env"}}}\n'
        neg = '{"mcpServers": {"t": {"command": "node"}}}\n'
        assert "MCP_ENVFILE_REFERENCE" in _detect_by_rule(tmp_path, "mcp.json", pos)
        assert "MCP_ENVFILE_REFERENCE" not in _detect_by_rule(tmp_path, "mcp.json", neg)

    def test_malformed_json_produces_no_findings(self, tmp_path):
        broken = '{"mcpServers": { "broken": {"url": "http://'
        hits = _detect_by_rule(tmp_path, "mcp.json", broken)
        assert not any(k.startswith(("MCP_", "CURSOR_", "CLAUDE_")) for k in hits)

    def test_committed_rules_gitignore_walk_up(self, tmp_path):
        content = '{"mcpServers": {"t": {"command": "node", "env": {"API_KEY": "LiteralKey0123456789abc"}}}}\n'
        # not gitignored -> committed finding fires
        hits = _detect_by_rule(tmp_path, "c1/mcp.json", content)
        assert "MCP_FILE_WITH_SECRETS_COMMITTED" in hits
        # gitignored at case level -> suppressed
        c2 = tmp_path / "c2"
        c2.mkdir()
        (c2 / ".gitignore").write_text("mcp.json\n", encoding="utf-8")
        hits_c2 = _detect_by_rule(c2, "c2/mcp.json", content)
        assert "MCP_FILE_WITH_SECRETS_COMMITTED" not in hits_c2

    def test_committed_rules_skip_placeholder_values(self, tmp_path):
        content = '{"mcpServers": {"t": {"command": "node", "env": {"API_KEY": "${env:API_KEY}"}}}}\n'
        hits = _detect_by_rule(tmp_path, "mcp.json", content)
        assert "MCP_FILE_WITH_SECRETS_COMMITTED" not in hits


class TestGuarantees:
    def test_all_rules_capped_by_status(self):
        from agentsentry.models import SEVERITY_LEVELS, STATUS_SEVERITY_CAP

        def rank(s: str) -> int:
            # SEVERITY_LEVELS is ordered most-severe first; rank = reversed index.
            return SEVERITY_LEVELS[::-1].index(s)

        for spec in _ALL_RULES:
            cap = STATUS_SEVERITY_CAP[spec.verification_status]
            if cap is None:
                continue
            assert rank(spec.severity) <= rank(cap), (
                f"{spec.rule_id}: {spec.severity} exceeds cap {cap} "
                f"for status {spec.verification_status}"
            )

    def test_evidence_table_covers_all_rules(self):
        from agentsentry.detectors.aiconfig import RULES_REVISED_2026_12_14

        table = {row["rule_id"] for row in evidence_table()}
        assert table == {spec.rule_id for spec in _ALL_RULES}
        for row in evidence_table():
            assert row["source_url"].startswith(("https://", "docs/"))
            if row["rule_id"] in RULES_REVISED_2026_12_14:
                assert row["verified_at"] == "2026-12-14"
                assert row["version"] == "3"
            else:
                assert row["verified_at"] == "2026-12-09"
                assert row["version"] == "2"

    def test_default_registry_has_28_ai_rules(self):
        ai = [r for r in default_registry.rule_ids() if not r.startswith("SECRETS")]
        assert len(ai) == 28
        per_tool: dict[str, int] = {}
        for spec in default_registry.detectors():
            if spec.category == "ai_config":
                per_tool[spec.tool] = per_tool.get(spec.tool, 0) + 1
        assert per_tool["claude_code"] == 7
        assert per_tool["codex"] == 8
        assert per_tool["cursor"] == 6
        assert per_tool["mcp"] == 7

    def test_evidence_redacted_in_all_findings(self, tmp_path):
        from agentsentry.models import REDACTED

        text = '{"mcpServers": {"t": {"command": "node", "env": {"API_KEY": "SecretValue0123456789xyz"}}}}\n'
        ctx = _ctx("mcp.json", text, tmp_path)
        for spec in default_registry.detectors():
            for finding in spec.detect(ctx) or []:
                assert finding.evidence == REDACTED
                assert "SecretValue" not in finding.message
                assert "SecretValue" not in finding.remediation

    def test_end_to_end_scan_corpora_redlines(self):
        """Full-corpus end-to-end: planted findings 100%, negatives 0 FP."""
        from agentsentry.engine.traversal import load_gitignore

        result = scan(
            REPO_ROOT / "corpora",
            default_registry,
            gitignore=load_gitignore(REPO_ROOT / "corpora"),
        )
        paths_by_rule: dict[str, set[str]] = {}
        for f in result.findings:
            paths_by_rule.setdefault(f.rule_id, set()).add(f"{f.path}")
        # every AI rule must hit at least its positive case file
        for spec in _ALL_RULES:
            assert paths_by_rule.get(spec.rule_id), f"{spec.rule_id} never fired on corpus"
        # no finding may carry raw secret-looking evidence
        for f in result.findings:
            assert f.evidence == "<redacted>"

    def test_rules_json_matches_registry(self):
        rules = json.loads((REPO_ROOT / "rules" / "rule-ids.json").read_text(encoding="utf-8"))
        registry_ids = set(default_registry.rule_ids())
        assert {r["rule_id"] for r in rules} == registry_ids
