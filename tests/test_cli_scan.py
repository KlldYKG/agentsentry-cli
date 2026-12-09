"""CLI scan + baseline end-to-end tests (stage 03).

Baseline semantics under test:
- --update-baseline writes current findings (fingerprints only, no secrets);
- next scan suppresses exactly those fingerprints; exit code becomes 0;
- new findings still appear (exit 1 under fail-on);
- vanished old findings never produce errors;
- corrupted/incompatible baseline -> exit 2;
- UNVERIFIED findings never trigger exit 1 regardless of fail-on.
"""

from __future__ import annotations

import json

import pytest

from agentsentry.cli import EXIT_ERROR, main
from agentsentry.engine.registry import DetectorSpec, default_registry
from agentsentry.models import Finding

SECRET = "fictionalTokenValueForBaselineTests012345"


@pytest.fixture
def token_detector():
    """Registers a secret rule into the default registry for the test, then clears."""

    def detect(ctx):
        return [
            Finding(
                rule_id="RULE_TOKEN",
                category="secret",
                severity="high",
                message="token assignment",
                path=ctx.rel_path,
                remediation="rotate",
                line=i,
            )
            for i, line in enumerate(ctx.text.splitlines(), start=1)
            if "TOKEN=" in line and "${" not in line
        ]

    default_registry.register(
        DetectorSpec(
            rule_id="RULE_TOKEN",
            category="secret",
            tool="generic",
            severity="high",
            verification_status="NOT_APPLICABLE",
            detect=detect,
        )
    )
    yield
    # 只注销本测试注册的规则，保留导入时注册的正式检测器
    default_registry.unregister("RULE_TOKEN")


@pytest.mark.usefixtures("token_detector")
class TestBaselineFlow:
    def test_baseline_full_flow(self, tmp_path):
        project = tmp_path / "proj"
        project.mkdir()
        (project / "old.env").write_text(f"OLD_TOKEN={SECRET}\n", encoding="utf-8")
        baseline = tmp_path / "baseline.json"

        # 1) first scan finds the issue -> exit 1
        assert main(["scan", str(project), "--fail-on", "medium"]) == 1

        # 2) update baseline -> suppressed -> exit 0; baseline contains no secret.
        #    真实熵兜底规则也会对该 42 位混合值触发（正确行为），故 entries == 2
        assert main(["scan", str(project), "--baseline", str(baseline), "--update-baseline"]) == 0
        content = baseline.read_text(encoding="utf-8")
        assert SECRET not in content
        doc = json.loads(content)
        assert doc["schema_version"] == "1.0"
        assert len(doc["entries"]) == 2

        # 3) rescan with baseline -> suppressed -> exit 0
        assert main(["scan", str(project), "--baseline", str(baseline)]) == 0

        # 4) new finding appears (exit 1); old one stays suppressed
        (project / "new.env").write_text("NEW_TOKEN=newfictional0123456789\n", encoding="utf-8")
        assert main(["scan", str(project), "--baseline", str(baseline), "--fail-on", "medium"]) == 1

        # 5) old finding vanishes -> no error: delete old.env AND new.env,
        #    scan -> zero findings -> exit 0 even with fail-on none
        (project / "old.env").unlink()
        (project / "new.env").unlink()
        assert main(["scan", str(project), "--baseline", str(baseline), "--fail-on", "none"]) == 0

    def test_corrupt_baseline_exit_2(self, tmp_path):
        project = tmp_path / "proj"
        project.mkdir()
        baseline = tmp_path / "baseline.json"
        baseline.write_text("{not json", encoding="utf-8")
        assert main(["scan", str(project), "--baseline", str(baseline)]) == EXIT_ERROR

    def test_incompatible_baseline_exit_2(self, tmp_path):
        project = tmp_path / "proj"
        project.mkdir()
        baseline = tmp_path / "baseline.json"
        baseline.write_text(json.dumps({"schema_version": "9.9", "entries": []}), encoding="utf-8")
        assert main(["scan", str(project), "--baseline", str(baseline)]) == EXIT_ERROR

    def test_update_requires_baseline_flag(self, tmp_path):
        project = tmp_path / "proj"
        project.mkdir()
        assert main(["scan", str(project), "--update-baseline"]) == EXIT_ERROR

    def test_baseline_suppresses_only_same_fingerprint(self, tmp_path):
        project = tmp_path / "proj"
        project.mkdir()
        (project / "a.env").write_text(f"A_TOKEN={SECRET}\n", encoding="utf-8")
        baseline = tmp_path / "baseline.json"
        assert main(["scan", str(project), "--baseline", str(baseline), "--update-baseline"]) == 0
        # different file, same rule -> different fingerprint -> still reported
        (project / "b.env").write_text("B_TOKEN=otherfictional0123456789\n", encoding="utf-8")
        assert main(["scan", str(project), "--baseline", str(baseline), "--fail-on", "medium"]) == 1


class TestScanCliDetails:
    def test_list_rules_lists_registered(self, capsys):
        # 阶段 05 起默认注册表含 53 条规则（25 密钥 + 28 AI 配置）
        assert main(["scan", "--list-rules"]) == 0
        out = capsys.readouterr().out
        lines = [item for item in out.splitlines() if item.strip()]
        assert len(lines) == 53
        assert all("\t" in item for item in lines)  # rule_id\tseverity\tstatus\ttool

    def test_ignore_config_error_exit_2(self, tmp_path):
        (tmp_path / ".agentsentry.toml").write_text("bad_key = 1", encoding="utf-8")
        assert main(["scan", str(tmp_path)]) == EXIT_ERROR

    def test_repeat_run_deterministic_json(self, tmp_path, token_detector):
        project = tmp_path / "proj"
        project.mkdir()
        (project / "a.env").write_text(f"A_TOKEN={SECRET}\n", encoding="utf-8")
        out1, out2 = tmp_path / "r1.json", tmp_path / "r2.json"
        assert main(["scan", str(project), "--format", "json", "--output", str(out1)]) == 1
        assert main(["scan", str(project), "--format", "json", "--output", str(out2)]) == 1
        d1 = json.loads(out1.read_text(encoding="utf-8"))
        d2 = json.loads(out2.read_text(encoding="utf-8"))
        d1["metrics"].pop("duration_ms")
        d2["metrics"].pop("duration_ms")
        assert d1 == d2

    def test_fail_on_unverified_never_blocks_cli(self, tmp_path):
        project = tmp_path / "proj"
        project.mkdir()
        (project / "a.env").write_text(f"A_TOKEN={SECRET}\n", encoding="utf-8")
        default_registry.register(
            DetectorSpec(
                rule_id="RULE_UNVERIFIED",
                category="secret",
                tool="generic",
                # UNVERIFIED 规则的合法严重度上限为 low（上限矩阵强制）；
                # 该测试验证的是"UNVERIFIED 发现永不阻断 CI"
                severity="low",
                verification_status="UNVERIFIED",
                detect=lambda ctx: [
                    Finding(
                        rule_id="RULE_UNVERIFIED",
                        category="secret",
                        severity="low",
                        message="token assignment",
                        path=ctx.rel_path,
                        remediation="rotate",
                        line=1,
                    )
                ],
            )
        )
        try:
            assert main(["scan", str(project), "--fail-on", "none"]) == 0
        finally:
            default_registry.unregister("RULE_UNVERIFIED")

    def test_registry_rejects_unverified_critical_metadata(self, tmp_path):
        """UNVERIFIED + critical 的规格在报告元数据构造时必须被拒绝（上限矩阵）。"""
        from agentsentry.reports.metadata import build_rule_metadata

        default_registry.register(
            DetectorSpec(
                rule_id="RULE_UNVERIFIED_CRIT",
                category="secret",
                tool="generic",
                severity="critical",
                verification_status="UNVERIFIED",
                detect=lambda ctx: [],
            )
        )
        try:
            with pytest.raises(Exception) as excinfo:
                build_rule_metadata(default_registry.detectors())
            assert "caps severity at" in str(excinfo.value)
        finally:
            default_registry.unregister("RULE_UNVERIFIED_CRIT")
