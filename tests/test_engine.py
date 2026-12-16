"""Engine tests (stage 03): traversal, isolation, determinism, ignore/baseline.

Temp detectors are registered into a fresh Registry per test (never the
default registry) so detector state cannot leak between tests.
All tests run offline via pytest-socket (global --disable-socket).
"""

from __future__ import annotations

import time

import pytest

from agentsentry.engine.config import ConfigError, load_config
from agentsentry.engine.registry import DetectorSpec, Registry
from agentsentry.engine.scanner import scan
from agentsentry.engine.traversal import is_ai_config_path, load_gitignore
from agentsentry.models import Finding


def _spec(rule_id="RULE_A", severity="high", status="VERIFIED", detect=None):
    def _detect(ctx):
        return detect(ctx) if detect else []

    return DetectorSpec(
        rule_id=rule_id,
        category="ai_config",
        tool="generic",
        severity=severity,
        verification_status=status,
        detect=_detect,
    )


def _finding(rule_id, rel_path, line=1, column=1, message="hit"):
    return Finding(
        rule_id=rule_id,
        category="ai_config",
        severity="high",
        message=message,
        path=rel_path,
        remediation="fix",
        line=line,
        column=column,
    )


@pytest.fixture
def make_registry():
    registries = []

    def _make(*specs):
        reg = Registry()
        for spec in specs:
            reg.register(spec)
        registries.append(reg)
        return reg

    yield _make
    for reg in registries:
        reg.clear()


class TestTraversal:
    def test_engine_version_matches_installed_metadata(self, tmp_path, make_registry):
        # ISSUE-R01 regression: engine_version must come from the installed
        # distribution metadata, not a hardcoded string.
        from importlib.metadata import version as dist_version

        result = scan(tmp_path, make_registry())
        assert result.metrics["engine_version"] == dist_version("agentsentry-cli")

    def test_empty_dir(self, tmp_path, make_registry):
        result = scan(tmp_path, make_registry())
        assert result.scanned_files == 0
        assert result.findings == ()

    def test_git_dir_skipped(self, tmp_path, make_registry):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "HEAD").write_text("ref", encoding="utf-8")
        (tmp_path / "real.txt").write_text("hello", encoding="utf-8")
        reg = make_registry(
            _spec(detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)])
        )
        result = scan(tmp_path, reg)
        assert result.metrics["git_dir_skipped"] >= 1
        assert [f.path for f in result.findings] == ["real.txt"]

    def test_gitignore_excludes_but_ai_paths_kept(self, tmp_path, make_registry):
        (tmp_path / ".gitignore").write_text("build/\n*.env\n", encoding="utf-8")
        (tmp_path / "build").mkdir()
        (tmp_path / "build" / "x.txt").write_text("x", encoding="utf-8")
        (tmp_path / ".env").write_text("KEY=value\n", encoding="utf-8")
        (tmp_path / "notes.txt").write_text("n", encoding="utf-8")
        reg = make_registry(_spec(detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)]))
        result = scan(tmp_path, reg, gitignore=load_gitignore(tmp_path))
        paths = [f.path for f in result.findings]
        assert ".env" in paths  # AI path kept despite gitignore
        assert "notes.txt" in paths
        assert all(not p.startswith("build/") for p in paths)
        assert result.metrics["gitignored_skipped"] >= 1  # build/x.txt

    def test_chinese_path_normalized(self, tmp_path, make_registry):
        target = tmp_path / "配置目录" / "设置.json"
        target.parent.mkdir(parents=True)
        target.write_text("{}", encoding="utf-8")
        reg = make_registry(_spec(detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)]))
        result = scan(tmp_path, reg)
        assert [f.path for f in result.findings] == ["配置目录/设置.json"]
        assert "\\" not in result.findings[0].path

    def test_binary_file_skipped_with_warning(self, tmp_path, make_registry):
        (tmp_path / "blob.bin").write_bytes(b"abc\x00def")
        (tmp_path / "text.txt").write_text("ok", encoding="utf-8")
        reg = make_registry(_spec(detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)]))
        result = scan(tmp_path, reg)
        assert [f.path for f in result.findings] == ["text.txt"]
        assert any("binary" in w for w in result.warnings)
        assert result.skipped_files >= 1

    def test_invalid_utf8_tolerated(self, tmp_path, make_registry):
        (tmp_path / "broken.txt").write_bytes(b"name=\xff\xfe value\n")
        reg = make_registry(_spec(detect=lambda ctx: []))
        result = scan(tmp_path, reg)
        assert result.scanned_files == 1
        assert any("non-utf8" in w for w in result.warnings)

    def test_oversized_file_skipped(self, tmp_path, make_registry):
        (tmp_path / "big.txt").write_text("x" * 1000, encoding="utf-8")
        (tmp_path / "small.txt").write_text("ok", encoding="utf-8")
        reg = make_registry(_spec(detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)]))
        result = scan(tmp_path, reg, max_file_bytes=100)
        assert [f.path for f in result.findings] == ["small.txt"]
        assert any("oversized" in w for w in result.warnings)

    def test_symlink_file_skipped(self, tmp_path, make_registry):
        real = tmp_path / "real.txt"
        real.write_text("real", encoding="utf-8")
        try:
            link = tmp_path / "link.txt"
            link.symlink_to(real)
        except OSError:
            pytest.skip("symlink not supported in this environment")
        reg = make_registry(_spec(detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)]))
        result = scan(tmp_path, reg)
        assert [f.path for f in result.findings] == ["real.txt"]
        assert any("symlink" in w for w in result.warnings)

    def test_symlink_dir_loop_no_hang(self, tmp_path, make_registry):
        inner = tmp_path / "inner"
        inner.mkdir()
        try:
            (inner / "loop").symlink_to(tmp_path)
        except OSError:
            pytest.skip("symlink not supported in this environment")
        started = time.perf_counter()
        scan(tmp_path, make_registry())
        assert time.perf_counter() - started < 10

    def test_is_ai_config_path_keep_list(self):
        assert is_ai_config_path(".claude/settings.json")
        assert is_ai_config_path("project/.cursor/mcp.json")
        assert is_ai_config_path(".codex/config.toml")
        assert is_ai_config_path(".mcp.json")
        assert is_ai_config_path("src/.env.local")
        assert not is_ai_config_path("src/app.py")
        assert not is_ai_config_path("docs/mcp-notes.md")


class TestDetectorIsolation:
    def test_detector_exception_isolated(self, tmp_path, make_registry):
        (tmp_path / "a.txt").write_text("a", encoding="utf-8")

        def boom(ctx):
            raise RuntimeError("boom")

        reg = make_registry(
            _spec("RULE_BAD", detect=boom),
            _spec("RULE_OK", detect=lambda ctx: [_finding("RULE_OK", ctx.rel_path)]),
        )
        result = scan(tmp_path, reg)
        assert [f.rule_id for f in result.findings] == ["RULE_OK"]
        assert any("detector error" in w and "RULE_BAD" in w for w in result.warnings)

    def test_detector_timeout_isolated(self, tmp_path, make_registry):
        (tmp_path / "a.txt").write_text("a", encoding="utf-8")

        def slow(ctx):
            time.sleep(1.0)
            return []

        reg = make_registry(_spec("RULE_SLOW", detect=slow))
        started = time.perf_counter()
        result = scan(tmp_path, reg, file_timeout=0.2)
        elapsed = time.perf_counter() - started
        assert elapsed < 1.0  # scan did not wait for the hung detector
        assert any("timed out" in w and "RULE_SLOW" in w for w in result.warnings)
        assert result.findings == ()


class TestNormalization:
    def test_engine_computes_fingerprints_and_sorts(self, tmp_path, make_registry):
        for name in ("b.txt", "a.txt"):
            (tmp_path / name).write_text("content", encoding="utf-8")
        reg = make_registry(
            _spec("RULE_B", detect=lambda ctx: [_finding("RULE_B", ctx.rel_path, line=2)]),
            _spec("RULE_A", detect=lambda ctx: [_finding("RULE_A", ctx.rel_path, line=1)]),
        )
        result = scan(tmp_path, reg)
        assert [f.path for f in result.findings] == ["a.txt", "a.txt", "b.txt", "b.txt"]
        assert [f.rule_id for f in result.findings] == ["RULE_A", "RULE_B", "RULE_A", "RULE_B"]
        for f in result.findings:
            assert len(f.fingerprint) == 32

    def test_fingerprint_stable_no_secret_and_occurrence_distinct(self, tmp_path, make_registry):
        (tmp_path / "s.env").write_text("SECRET=fictionalTokenValue123", encoding="utf-8")

        def detect(ctx):
            return [
                _finding("RULE_A", ctx.rel_path, line=1, column=1),
                _finding("RULE_A", ctx.rel_path, line=1, column=1),
            ]

        reg = make_registry(_spec(detect=detect))
        first = scan(tmp_path, reg)
        second = scan(tmp_path, reg)
        fps_first = [f.fingerprint for f in first.findings]
        assert fps_first[0] != fps_first[1]  # occurrence index distinguishes
        assert fps_first == [f.fingerprint for f in second.findings]  # deterministic
        assert "fictionalTokenValue123" not in "".join(fps_first)
        d1, d2 = first.to_dict(), second.to_dict()
        d1["metrics"].pop("duration_ms"), d2["metrics"].pop("duration_ms")
        assert d1 == d2

    def test_ignore_rules_auditable(self, tmp_path, make_registry):
        (tmp_path / "a.txt").write_text("a", encoding="utf-8")
        reg = make_registry(
            _spec("RULE_A", detect=lambda ctx: [_finding("RULE_A", ctx.rel_path)]),
            _spec("RULE_B", detect=lambda ctx: [_finding("RULE_B", ctx.rel_path)]),
        )
        result = scan(tmp_path, reg, ignore_rules=["RULE_A"])
        assert [f.rule_id for f in result.findings] == ["RULE_B"]
        assert result.metrics["suppressed_by_ignore_rules"] == {"RULE_A": 1}


class TestConfig:
    def test_valid_config_applied(self, tmp_path):
        (tmp_path / ".agentsentry.toml").write_text(
            'ignore_rules = ["RULE_X"]\nignore_paths = ["vault/**"]\nmax_file_bytes = 2048\n',
            encoding="utf-8",
        )
        cfg = load_config(tmp_path)
        assert cfg.ignore_rules == ("RULE_X",)
        assert cfg.max_file_bytes == 2048
        assert cfg.ignore_paths_spec().match_file("vault/secret.txt")

    def test_missing_config_defaults(self, tmp_path):
        cfg = load_config(tmp_path)
        assert cfg.ignore_rules == ()
        assert cfg.max_file_bytes == 1048576

    def test_malformed_toml_rejected(self, tmp_path):
        (tmp_path / ".agentsentry.toml").write_text("ignore_rules = [", encoding="utf-8")
        with pytest.raises(ConfigError):
            load_config(tmp_path)

    def test_unknown_key_rejected(self, tmp_path):
        (tmp_path / ".agentsentry.toml").write_text("magic = true", encoding="utf-8")
        with pytest.raises(ConfigError, match="unknown config keys"):
            load_config(tmp_path)

    def test_bad_types_rejected(self, tmp_path):
        (tmp_path / ".agentsentry.toml").write_text("max_file_bytes = -5", encoding="utf-8")
        with pytest.raises(ConfigError):
            load_config(tmp_path)
