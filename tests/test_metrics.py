"""Corpus metrics tool tests (stage 02).

Covers the five mandated scenarios plus coverage/gate behaviour:
1. all required hits -> detection rate 1.0, exit 0;
2. missed required   -> false_negatives listed, rate drops;
3. negative false positive -> per-rule FP counted, case flagged;
4. allowed incidental findings in negatives -> NOT false positives;
5. duplicate findings (same fingerprint) -> counted once, never inflating.

Plus: missing-sample alarm (exit 1), corpus schema violation (exit 2),
coverage markdown generation, and consistency of rules/rule-ids.json with
docs/rule-plan.md.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
METRICS_PATH = REPO_ROOT / "scripts" / "corpus_metrics.py"

_spec = importlib.util.spec_from_file_location("corpus_metrics", METRICS_PATH)
corpus_metrics = importlib.util.module_from_spec(_spec)
sys.modules["corpus_metrics"] = corpus_metrics
_spec.loader.exec_module(corpus_metrics)


def _finding(rule_id: str, path: str, fingerprint: str | None = None) -> dict:
    return {
        "rule_id": rule_id,
        "path": path,
        "line": 1,
        "column": 1,
        "evidence": "<redacted>",
        "fingerprint": fingerprint or f"{rule_id}|{path}",
    }


def _make_corpus(tmp_path: Path, cases: list[dict]) -> Path:
    for c in cases:
        case_dir = tmp_path / c["dir"]
        case_dir.mkdir(parents=True, exist_ok=True)
        for name, content in c.get("files", {}).items():
            (case_dir / name).write_text(content, encoding="utf-8")
        import yaml

        expected = {k: v for k, v in c.items() if k not in ("dir", "files")}
        (case_dir / "expected.yaml").write_text(
            yaml.safe_dump(expected, sort_keys=False, allow_unicode=True), encoding="utf-8"
        )
    return tmp_path


RULES = [
    {"rule_id": "RULE_A", "category": "secret", "tool": "generic", "severity": "high", "verification_status": "NOT_APPLICABLE"},
    {"rule_id": "RULE_B", "category": "ai_config", "tool": "cursor", "severity": "high", "verification_status": "VERIFIED"},
    {"rule_id": "RULE_C", "category": "ai_config", "tool": "mcp", "severity": "low", "verification_status": "UNVERIFIED"},
]


def _rules_file(tmp_path: Path) -> Path:
    p = tmp_path / "rule-ids.json"
    p.write_text(json.dumps(RULES), encoding="utf-8")
    return p


BASE_CORPUS = [
    dict(dir="positive/generic/RULE_A", case_id="a_pos", kind="positive",
         required=[{"rule_id": "RULE_A", "path": "s.env"}], files={"s.env": "x\n"}),
    dict(dir="negative/generic/RULE_A", case_id="a_neg", kind="negative", target_rule_id="RULE_A",
         files={"s.env": "y\n"}),
]


class TestFiveScenarios:
    def _run(self, tmp_path, corpus, findings):
        corpora = _make_corpus(tmp_path, corpus)
        rules = _rules_file(tmp_path)
        cases, errors = corpus_metrics.load_cases(corpora, corpus_metrics.load_schema())
        assert errors == []
        return corpus_metrics.compute_report(
            cases, corpus_metrics.load_rules(rules), findings, "v", "s", "cmd"
        )

    def test_1_all_hits(self, tmp_path):
        report = self._run(tmp_path, BASE_CORPUS, [_finding("RULE_A", "positive/generic/RULE_A/s.env")])
        assert report["totals"]["detection_rate"] == 1.0
        assert report["totals"]["negative_false_positive_rate"] == 0.0
        assert report["false_negatives"] == []

    def test_2_missed_required(self, tmp_path):
        report = self._run(tmp_path, BASE_CORPUS, [])
        assert report["totals"]["detection_rate"] == 0.0
        assert len(report["false_negatives"]) == 1
        assert "RULE_A" in report["false_negatives"][0]

    def test_3_negative_false_positive(self, tmp_path):
        findings = [
            _finding("RULE_A", "positive/generic/RULE_A/s.env"),
            _finding("RULE_B", "negative/generic/RULE_A/s.env"),
        ]
        report = self._run(tmp_path, BASE_CORPUS, findings)
        assert report["totals"]["false_positive_cases"] == 1
        assert report["totals"]["negative_false_positive_rate"] == 1.0
        rule_b_row = next(r for r in report["per_rule"] if r["rule_id"] == "RULE_B")
        assert rule_b_row["false_positives"] == 1
        assert any("RULE_B" in fp for fp in report["false_positives"])

    def test_4_allowed_incidental_not_fp(self, tmp_path):
        corpus = [
            dict(dir="positive/generic/RULE_A", case_id="a_pos", kind="positive",
                 required=[{"rule_id": "RULE_A", "path": "s.env"}], files={"s.env": "x\n"}),
            dict(dir="negative/generic/RULE_A", case_id="a_neg", kind="negative", target_rule_id="RULE_A",
                 allowed=[{"rule_id": "RULE_B", "path": "s.env"}], files={"s.env": "y\n"}),
        ]
        findings = [
            _finding("RULE_A", "positive/generic/RULE_A/s.env"),
            _finding("RULE_B", "negative/generic/RULE_A/s.env"),
        ]
        report = self._run(tmp_path, corpus, findings)
        assert report["totals"]["false_positive_cases"] == 0
        assert report["totals"]["negative_false_positive_rate"] == 0.0

    def test_5_duplicates_do_not_inflate(self, tmp_path):
        fp = "same-fingerprint"
        findings = [
            _finding("RULE_A", "positive/generic/RULE_A/s.env", fingerprint=fp),
            _finding("RULE_A", "positive/generic/RULE_A/s.env", fingerprint=fp),
            _finding("RULE_A", "positive/generic/RULE_A/s.env", fingerprint=fp),
        ]
        report = self._run(tmp_path, BASE_CORPUS, findings)
        assert report["totals"]["required_total"] == 1
        assert report["totals"]["hit"] == 1
        assert report["totals"]["detection_rate"] == 1.0
        assert report["per_rule"][0]["hit"] == 1


class TestCoverageAndGates:
    def test_missing_samples_alarm(self, tmp_path):
        corpus = [dict(dir="positive/generic/RULE_A", case_id="a_pos", kind="positive",
                       required=[{"rule_id": "RULE_A", "path": "s.env"}], files={"s.env": "x\n"})]
        _make_corpus(tmp_path, corpus)
        rules = _rules_file(tmp_path)
        rc = corpus_metrics.main([
            "--corpora", str(tmp_path), "--rules", str(rules),
            "--corpus-version", "v", "--scanner-version", "s",
        ])
        assert rc == corpus_metrics.EXIT_QUALITY

    def test_bad_expected_yaml_is_error(self, tmp_path):
        corpus = [dict(dir="positive/generic/RULE_A", case_id="", kind="positive",
                       required=[{"rule_id": "RULE_A", "path": "s.env"}], files={"s.env": "x\n"})]
        _make_corpus(tmp_path, corpus)  # empty case_id violates schema
        rules = _rules_file(tmp_path)
        rc = corpus_metrics.main([
            "--corpora", str(tmp_path), "--rules", str(rules),
        ])
        assert rc == corpus_metrics.EXIT_ERROR

    def test_negative_only_case_counts_as_negative_coverage(self, tmp_path):
        corpus = [dict(dir="negative/generic/RULE_A", case_id="a_neg", kind="negative",
                       target_rule_id="RULE_A", files={"s.env": "y\n"})]
        _make_corpus(tmp_path, corpus)
        rules = _rules_file(tmp_path)
        rc = corpus_metrics.main([
            "--corpora", str(tmp_path), "--rules", str(rules),
            "--coverage-md", str(tmp_path / "cov.md"),
        ])
        assert rc == corpus_metrics.EXIT_QUALITY  # positive missing
        md = (tmp_path / "cov.md").read_text(encoding="utf-8")
        assert "negative/generic/RULE_A" in md

    def test_enforce_redlines(self, tmp_path):
        findings = []  # nothing detected -> detection 0.0
        corpora = _make_corpus(tmp_path, BASE_CORPUS)
        rules = _rules_file(tmp_path)
        results = tmp_path / "results.json"
        results.write_text(json.dumps({"findings": findings}), encoding="utf-8")
        rc = corpus_metrics.main([
            "--corpora", str(corpora), "--rules", str(rules),
            "--scan-result", str(results), "--enforce",
        ])
        assert rc == corpus_metrics.EXIT_QUALITY


class TestRealCorpusConsistency:
    """The real corpora/ and rules/rule-ids.json must stay consistent."""

    def test_all_expected_yaml_validate(self):
        schema = corpus_metrics.load_schema()
        cases, errors = corpus_metrics.load_cases(REPO_ROOT / "corpora", schema)
        assert errors == []
        assert len(cases) >= 102

    def test_real_corpus_has_no_missing_samples(self):
        rules = corpus_metrics.load_rules(REPO_ROOT / "rules" / "rule-ids.json")
        cases, _ = corpus_metrics.load_cases(REPO_ROOT / "corpora", corpus_metrics.load_schema())
        report = corpus_metrics.compute_report(cases, rules, None, "v", "s", "cmd")
        assert report["missing_samples"] == []
        assert report["unknown_rules_in_corpus"] == []

    def test_rule_ids_json_counts(self):
        rules = corpus_metrics.load_rules(REPO_ROOT / "rules" / "rule-ids.json")
        assert len(rules) == 52  # 24 specific + entropy fallback (stage 04)
        secrets = [r for r in rules.values() if r["category"] == "secret"]
        assert len(secrets) == 25
        per_tool = {t: sum(1 for r in rules.values() if r["tool"] == t and r["category"] == "ai_config")
                    for t in ("claude_code", "codex", "cursor", "mcp")}
        assert per_tool == {"claude_code": 7, "codex": 7, "cursor": 6, "mcp": 7}

    def test_every_rule_id_documented_in_rule_plan(self):
        rules = corpus_metrics.load_rules(REPO_ROOT / "rules" / "rule-ids.json")
        plan_text = (REPO_ROOT / "docs" / "rule-plan.md").read_text(encoding="utf-8")
        missing = [rid for rid in rules if rid not in plan_text]
        assert missing == []

    def test_no_real_looking_aws_credentials(self):
        """Spot check: canonical AWS doc examples are fictional; no 40-char random secrets."""
        text = (REPO_ROOT / "corpora" / "positive" / "generic" / "SECRETS_AWS_SECRET_ACCESS_KEY" / "aws.env").read_text(encoding="utf-8")
        assert "EXAMPLEKEY" in text
