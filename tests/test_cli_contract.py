"""CLI contract tests (updated for the stage-03 real engine).

Frozen invariants:
- ``agentsentry-cli --help`` exits 0;
- ``scan`` on a non-existent path exits 2; on a real (empty) directory exits 0;
- ``--format sarif`` still exits 2 honestly until stage 06;
- unknown flags/commands exit 2 (argparse usage error);
- ``explain`` exits 2 without fabricated explanations until stages 04/05;
- JSON scan output conforms to schemas/result.schema.json.
All tests run under pytest-socket (--disable-socket in pyproject addopts).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agentsentry.cli import EXIT_ERROR, EXIT_OK, main
from conftest import schema_validate

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestHelp:
    def test_help_exits_zero(self, capsys):
        with pytest.raises(SystemExit) as excinfo:
            main(["--help"])
        assert excinfo.value.code == 0
        out = capsys.readouterr().out
        assert "scan" in out
        assert "agentsentry-cli" in out

    def test_scan_help_exits_zero(self, capsys):
        with pytest.raises(SystemExit) as excinfo:
            main(["scan", "--help"])
        assert excinfo.value.code == 0
        out = capsys.readouterr().out
        for flag in (
            "--format",
            "--output",
            "--baseline",
            "--update-baseline",
            "--fail-on",
            "--max-file-bytes",
        ):
            assert flag in out

    def test_version_exits_zero(self, capsys):
        with pytest.raises(SystemExit) as excinfo:
            main(["--version"])
        assert excinfo.value.code == 0
        assert "agentsentry-cli" in capsys.readouterr().out

    def test_version_matches_installed_metadata(self, capsys):
        # ISSUE-R01 regression: the v0.2.0 wheel self-reported 0.1.0 because
        # the version string was hardcoded. --version, agentsentry.__version__
        # and the scan-result engine_version must all equal the installed
        # distribution metadata.
        from importlib.metadata import version as dist_version

        import agentsentry
        from agentsentry._version import get_version

        expected = dist_version("agentsentry-cli")
        assert agentsentry.__version__ == expected
        assert get_version() == expected
        with pytest.raises(SystemExit):
            main(["--version"])
        assert capsys.readouterr().out.strip() == f"agentsentry-cli {expected}"


class TestScanContract:
    def test_scan_nonexistent_dir_exits_2(self, capsys, tmp_path):
        assert main(["scan", str(tmp_path / "does-not-exist")]) == EXIT_ERROR
        assert "not a directory" in capsys.readouterr().err

    def test_scan_empty_dir_exits_0(self, tmp_path):
        assert main(["scan", str(tmp_path)]) == 0

    def test_scan_sarif_validates_against_official_schema(self, tmp_path, capsys):
        """阶段 06 起 SARIF 报告器已实现：输出必须通过官方 OASIS schema 校验。"""
        from conftest import schema_validate

        scan_dir = tmp_path / "empty"
        scan_dir.mkdir()
        out = tmp_path / "out.sarif"
        assert main(["scan", str(scan_dir), "--format", "sarif", "--output", str(out)]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        sarif_schema = json.loads(
            (REPO_ROOT / "schemas" / "vendor" / "sarif-schema-2.1.0.json").read_text("utf-8")
        )
        schema_validate(payload, sarif_schema)

    def test_unknown_flag_is_usage_error(self):
        with pytest.raises(SystemExit) as excinfo:
            main(["scan", "--definitely-not-a-flag"])
        assert excinfo.value.code == EXIT_ERROR

    def test_unknown_command_is_usage_error(self):
        with pytest.raises(SystemExit) as excinfo:
            main(["audit"])
        assert excinfo.value.code == EXIT_ERROR

    def test_fail_on_choices_validated(self):
        with pytest.raises(SystemExit):
            main(["scan", "--fail-on", "ultra"])

    def test_max_file_bytes_default_is_1048576(self, capsys):
        with pytest.raises(SystemExit) as excinfo:
            main(["scan", "--help"])
        assert excinfo.value.code == 0
        assert "1048576" in capsys.readouterr().out

    def test_json_output_validates_against_result_schema(self, tmp_path):
        scan_dir = tmp_path / "empty"
        scan_dir.mkdir()
        out = tmp_path / "out.json"
        assert main(["scan", str(scan_dir), "--format", "json", "--output", str(out)]) == 0
        payload = json.loads(out.read_text(encoding="utf-8"))
        result_schema = json.loads((REPO_ROOT / "schemas" / "result.schema.json").read_text("utf-8"))
        schema_validate(payload, result_schema)


class TestExplain:
    def test_explain_registered_rule_prints_evidence(self, capsys):
        assert main(["explain", "CLAUDE_BYPASS_PERMISSIONS_MODE"]) == EXIT_OK
        out = capsys.readouterr().out
        assert "CLAUDE_BYPASS_PERMISSIONS_MODE" in out
        assert "VERIFIED" in out
        assert "https://code.claude.com/docs/en/permissions" in out
        assert "positive:" in out  # 语料驱动的正负样本边界

    def test_explain_unknown_rule_exits_2_without_fabrication(self, capsys):
        assert main(["explain", "DOES_NOT_EXIST"]) == EXIT_ERROR
        err = capsys.readouterr().err
        assert "no explanation is fabricated" in err
        assert "DOES_NOT_EXIST" in err
        # 不得输出虚构解释：stdout 必须为空
        assert capsys.readouterr().out == ""

    def test_explain_requires_rule_id(self):
        with pytest.raises(SystemExit) as excinfo:
            main(["explain"])
        assert excinfo.value.code == EXIT_ERROR


class TestNoNetwork:
    def test_scan_runs_without_sockets(self, tmp_path):
        # pyproject addopts 已全局 --disable-socket；本测试若意外联网会失败
        assert main(["scan", str(tmp_path)]) == 0
