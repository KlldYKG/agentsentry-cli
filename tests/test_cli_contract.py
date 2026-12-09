"""CLI contract tests (stage 01 skeleton).

Frozen invariants:
- ``agentsentry-cli --help`` exits 0;
- ``scan`` before the engine exists exits 2 with an explicit not-implemented
  message and never exit 0 (a missing engine must not masquerade as "safe");
- unknown flags/commands exit 2 (argparse usage error).
All tests run under pytest-socket (--disable-socket in pyproject addopts).
"""

from __future__ import annotations

import pytest

from agentsentry.cli import EXIT_ERROR, main

UNKNOWN_FLAG_MESSAGE = "扫描引擎尚未实现"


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


class TestExplainSkeleton:
    def test_explain_exits_2_without_registry(self, capsys):
        assert main(["explain", "CLAUDE_BYPASS_PERMISSIONS_MODE"]) == EXIT_ERROR
        err = capsys.readouterr().err
        assert "尚未实现" in err
        assert "CLAUDE_BYPASS_PERMISSIONS_MODE" in err
        # 不得输出虚构解释：stdout 必须为空
        assert capsys.readouterr().out == ""

    def test_explain_any_rule_id_exits_2(self, capsys):
        assert main(["explain", "DOES_NOT_EXIST"]) == EXIT_ERROR
        assert "尚未实现" in capsys.readouterr().err

    def test_explain_requires_rule_id(self):
        with pytest.raises(SystemExit) as excinfo:
            main(["explain"])
        assert excinfo.value.code == EXIT_ERROR


class TestScanSkeleton:
    def test_scan_exits_2_with_not_implemented(self, capsys):
        assert main(["scan", "some/dir"]) == EXIT_ERROR
        err = capsys.readouterr().err
        assert UNKNOWN_FLAG_MESSAGE in err
        # 退出码 2 必须明确"不代表安全"
        assert "不代表扫描结果安全" in err

    def test_scan_default_path_exits_2(self, capsys):
        assert main(["scan"]) == EXIT_ERROR
        assert UNKNOWN_FLAG_MESSAGE in capsys.readouterr().err

    @pytest.mark.parametrize("fmt", ["terminal", "json"])
    def test_scan_implemented_formats_still_exit_2(self, fmt, capsys):
        assert main(["scan", "--format", fmt]) == EXIT_ERROR

    def test_scan_sarif_exits_2(self, capsys):
        assert main(["scan", "--format", "sarif"]) == EXIT_ERROR
        assert "尚未实现" in capsys.readouterr().err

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
        # 通过 --help 输出核对默认值，保证契约文档与实现一致
        with pytest.raises(SystemExit) as excinfo:
            main(["scan", "--help"])
        assert excinfo.value.code == 0
        assert "1048576" in capsys.readouterr().out


class TestNoNetwork:
    def test_scan_runs_without_sockets(self):
        # pyproject addopts 已全局 --disable-socket；本测试若意外联网会失败
        assert main(["scan", "."]) == EXIT_ERROR
