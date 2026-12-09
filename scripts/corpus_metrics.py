#!/usr/bin/env python
"""Corpus metrics and coverage tool (stage 02, per docs/corpus-contract.md).

Usage:
  python scripts/corpus_metrics.py [--corpora corpora] [--rules rules/rule-ids.json]
                                   [--scan-result results.json] [--output metrics.json]
                                   [--coverage-md docs/corpus-coverage.md]
                                   [--corpus-version V] [--scanner-version V] [--enforce]

Modes:
- without --scan-result: corpus validation + per-rule coverage/missing-sample
  check only (no fabricated detection numbers);
- with --scan-result (a ScanResult JSON whose paths are relative to the
  corpora root): full per-rule detection / false-positive metrics.

Exit codes:
  0 = checks passed
  1 = quality gate failed (missing samples, or --enforce and redlines unmet)
  2 = corpus/schema/argument errors

Duplicates are removed by fingerprint before any counting (duplicate
findings must never inflate hit counts).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import jsonschema
import yaml

EXIT_OK = 0
EXIT_QUALITY = 1
EXIT_ERROR = 2

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "schemas" / "corpus-expected.schema.json"

REDLINE_DETECTION = 0.90
REDLINE_FP_RATE = 0.05
AI_TOOLS = ("claude_code", "codex", "cursor", "mcp")


@dataclass
class Case:
    case_id: str
    kind: str
    dir_rel: str  # posix path relative to corpora root
    description: str
    target_rule_id: str | None
    required: list[dict[str, str]] = field(default_factory=list)
    allowed: list[dict[str, str]] = field(default_factory=list)
    forbidden: list[str] | None = None  # None = all rules


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text("utf-8"))


def load_cases(corpora_root: Path, schema: dict) -> tuple[list[Case], list[str]]:
    """Walk corpora root for expected.yaml files; validate each against the schema."""
    cases: list[Case] = []
    errors: list[str] = []
    for expected_path in sorted(corpora_root.rglob("expected.yaml")):
        dir_rel = expected_path.parent.relative_to(corpora_root).as_posix()
        try:
            data = yaml.safe_load(expected_path.read_text("utf-8"))
            jsonschema.validate(data, schema)
        except (yaml.YAMLError, jsonschema.ValidationError) as exc:
            errors.append(f"{dir_rel}/expected.yaml: {exc}")
            continue
        cases.append(
            Case(
                case_id=data["case_id"],
                kind=data["kind"],
                dir_rel=dir_rel,
                description=data.get("description", ""),
                target_rule_id=data.get("target_rule_id"),
                required=list(data.get("required", [])),
                allowed=list(data.get("allowed", [])),
                forbidden=list(data["forbidden"]) if "forbidden" in data else None,
            )
        )
    return cases, errors


def load_rules(rules_path: Path) -> dict[str, dict[str, Any]]:
    payload = json.loads(rules_path.read_text("utf-8"))
    return {entry["rule_id"]: entry for entry in payload}


def dedupe(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique = []
    for f in findings:
        key = f.get("fingerprint") or f"{f.get('rule_id')}|{f.get('path')}|{f.get('line')}|{f.get('column')}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(f)
    return unique


def findings_by_case(corpora_root: Path, cases: list[Case], findings: list[dict[str, Any]]) -> dict[str, list[dict]]:
    """Map findings to the case whose directory is a path prefix of the finding."""
    buckets: dict[str, list[dict]] = {c.dir_rel: [] for c in cases}
    for f in findings:
        path = f.get("path", "").replace("\\", "/")
        matched = None
        for c in cases:
            prefix = c.dir_rel + "/"
            if path.startswith(prefix):
                if matched is None or len(c.dir_rel) > len(matched.dir_rel):
                    matched = c
        if matched is not None:
            bucket = dict(f)
            bucket["_case_rel"] = path[len(matched.dir_rel) + 1:]
            buckets[matched.dir_rel].append(bucket)
        # findings outside any case dir are ignored (scan may cover extra files)
    return buckets


def compute_report(
    cases: list[Case],
    rules: dict[str, dict[str, Any]],
    findings: list[dict[str, Any]] | None,
    corpus_version: str,
    scanner_version: str,
    command: str,
) -> dict[str, Any]:
    all_rule_ids = set(rules)
    rule_ids = sorted(all_rule_ids)

    # ---- coverage / missing samples ----
    pos_rules: set[str] = set()
    neg_rules: set[str] = set()
    for c in cases:
        if c.kind == "positive":
            pos_rules.update(item["rule_id"] for item in c.required)
        else:
            neg_rules.add(c.target_rule_id or _rule_from_dirname(c.dir_rel))
    missing = sorted(
        r for r in rule_ids if r not in pos_rules or r not in neg_rules
    )
    unknown = sorted(
        {item["rule_id"] for c in cases for item in c.required if item["rule_id"] not in all_rule_ids}
    )

    per_rule = []
    for rid in rule_ids:
        pos_paths = [c.dir_rel for c in cases if c.kind == "positive" and any(i["rule_id"] == rid for i in c.required)]
        neg_paths = [
            c.dir_rel for c in cases if c.kind == "negative" and (c.target_rule_id or _rule_from_dirname(c.dir_rel)) == rid
        ]
        per_rule.append(
            {
                "rule_id": rid,
                "verification_status": rules[rid]["verification_status"],
                "category": rules[rid]["category"],
                "tool": rules[rid]["tool"],
                "missing_samples": [s for s, present in (("positive", not pos_paths), ("negative", not neg_paths)) if present],
                "sample_paths": {"positive": pos_paths, "negative": neg_paths},
            }
        )

    report: dict[str, Any] = {
        "corpus_version": corpus_version,
        "scanner_version": scanner_version,
        "command": command,
        "corpus_stats": {
            "positive_cases": sum(1 for c in cases if c.kind == "positive"),
            "negative_cases": sum(1 for c in cases if c.kind == "negative"),
            "rules_total": len(rule_ids),
        },
        "missing_samples": missing,
        "unknown_rules_in_corpus": unknown,
        "per_rule": per_rule,
    }

    # ---- detection metrics (only when scan results are provided) ----
    if findings is None:
        report["totals"] = None
        return report

    unique = dedupe(findings)
    buckets = findings_by_case(cases, [c for c in cases], unique)

    required_total = 0
    hits = 0
    false_negatives: list[str] = []
    false_positives: list[str] = []
    fp_cases = 0
    negative_total = 0
    rule_stats: dict[str, dict[str, int]] = {
        rid: {"required_total": 0, "hit": 0, "false_positives": 0} for rid in rule_ids
    }

    for c in cases:
        case_findings = buckets.get(c.dir_rel, [])
        if c.kind == "positive":
            for req in c.required:
                required_total += 1
                rule_stats.setdefault(req["rule_id"], {"required_total": 0, "hit": 0, "false_positives": 0})
                rule_stats[req["rule_id"]]["required_total"] += 1
                hit = any(
                    f.get("rule_id") == req["rule_id"] and f["_case_rel"] == req["path"]
                    for f in case_findings
                )
                if hit:
                    hits += 1
                    rule_stats[req["rule_id"]]["hit"] += 1
                else:
                    false_negatives.append(f"{c.dir_rel}: required {req['rule_id']} @ {req['path']} not found")
        else:
            negative_total += 1
            allowed_keys = {(a["rule_id"], a["path"]) for a in c.allowed}
            effective_forbidden = set(c.forbidden) if c.forbidden is not None else all_rule_ids
            case_has_fp = False
            for f in case_findings:
                if f.get("rule_id") in effective_forbidden and (f.get("rule_id"), f["_case_rel"]) not in allowed_keys:
                    case_has_fp = True
                    rule_stats.setdefault(f["rule_id"], {"required_total": 0, "hit": 0, "false_positives": 0})
                    rule_stats[f["rule_id"]]["false_positives"] += 1
                    false_positives.append(f"{c.dir_rel}: unexpected {f['rule_id']} @ {f['_case_rel']}")
            if case_has_fp:
                fp_cases += 1

    detection_rate = hits / required_total if required_total else None
    fp_rate = fp_cases / negative_total if negative_total else None

    ai_tool_rates = {}
    for tool in AI_TOOLS:
        tool_rules = [rid for rid in rule_ids if rules[rid]["tool"] == tool]
        req = sum(rule_stats[rid]["required_total"] for rid in tool_rules)
        h = sum(rule_stats[rid]["hit"] for rid in tool_rules)
        ai_tool_rates[tool] = {"required_total": req, "hit": h, "detection_rate": (h / req) if req else None}

    report["per_rule"] = [
        {**row, **rule_stats.get(row["rule_id"], {})} for row in report["per_rule"]
    ]
    report["totals"] = {
        "required_total": required_total,
        "hit": hits,
        "detection_rate": detection_rate,
        "negative_cases": negative_total,
        "false_positive_cases": fp_cases,
        "negative_false_positive_rate": fp_rate,
        "ai_tool_detection": ai_tool_rates,
        "redlines": {
            "detection_rate_ge_0.90": detection_rate is not None and detection_rate >= REDLINE_DETECTION,
            "negative_fp_rate_le_0.05": fp_rate is not None and fp_rate <= REDLINE_FP_RATE,
            "ai_tools_100pct": all(
                v["detection_rate"] == 1.0 for v in ai_tool_rates.values() if v["required_total"] > 0
            ),
        },
    }
    report["false_negatives"] = false_negatives
    report["false_positives"] = false_positives
    return report


def _rule_from_dirname(dir_rel: str) -> str:
    return Path(dir_rel).name


def write_coverage_md(report: dict[str, Any], out_path: Path) -> None:
    lines = [
        "# corpus-coverage.md — 逐规则正负样本覆盖（阶段 02 生成）",
        "",
        f"- corpus_version: `{report['corpus_version']}`",
        f"- 生成命令: `{report['command']}`",
        "",
        "> 本文件由 scripts/corpus_metrics.py --coverage-md 生成，不得手改；缺样本规则见 missing_samples。",
        "",
        "| rule_id | tool | category | verification_status | 正样本 | 负样本 | 缺失 |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["per_rule"]:
        pos = ", ".join(f"`{p}`" for p in row["sample_paths"]["positive"]) or "—"
        neg = ", ".join(f"`{p}`" for p in row["sample_paths"]["negative"]) or "—"
        missing = ", ".join(row["missing_samples"]) or "—"
        lines.append(
            f"| {row['rule_id']} | {row['tool']} | {row['category']} | {row['verification_status']} | {pos} | {neg} | {missing} |"
        )
    lines.append("")
    if report["missing_samples"]:
        lines.append(f"**缺样本报警**：{', '.join(report['missing_samples'])}")
    else:
        lines.append("**缺样本报警**：无——全部规则均有 ≥1 正样本与 ≥1 负样本。")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AgentSentry corpus metrics (stage 02)")
    parser.add_argument("--corpora", default="corpora")
    parser.add_argument("--rules", default="rules/rule-ids.json")
    parser.add_argument("--scan-result")
    parser.add_argument("--output")
    parser.add_argument("--coverage-md")
    parser.add_argument("--corpus-version", default="0")
    parser.add_argument("--scanner-version", default="0.1.0.dev0")
    parser.add_argument("--enforce", action="store_true", help="exit 1 when redlines are unmet")
    parser.add_argument(
        "--category",
        choices=["secret", "ai_config"],
        help="restrict rules and cases to one category (e.g. stage-04 secret metrics)",
    )
    args = parser.parse_args(argv)

    corpora_root = Path(args.corpora)
    if not corpora_root.is_dir():
        print(f"corpora root not found: {corpora_root}", file=sys.stderr)
        return EXIT_ERROR
    rules_path = Path(args.rules)
    if not rules_path.is_file():
        print(f"rules file not found: {rules_path}", file=sys.stderr)
        return EXIT_ERROR

    schema = load_schema()
    cases, errors = load_cases(corpora_root, schema)
    if errors:
        for e in errors:
            print(f"corpus error: {e}", file=sys.stderr)
        return EXIT_ERROR

    rules = load_rules(rules_path)
    if args.category:
        rules = {rid: meta for rid, meta in rules.items() if meta["category"] == args.category}
        cases = [
            c for c in cases
            if (c.kind == "positive" and any(r["rule_id"] in rules for r in c.required))
            or (c.kind == "negative" and (c.target_rule_id or _rule_from_dirname(c.dir_rel)) in rules)
        ]
    command = " ".join(["corpus_metrics.py"] + (argv if argv is not None else sys.argv[1:]))
    findings = None
    if args.scan_result:
        result_doc = json.loads(Path(args.scan_result).read_text("utf-8"))
        findings = result_doc.get("findings", [])

    report = compute_report(
        cases, rules, findings, args.corpus_version, args.scanner_version, command
    )

    if args.output:
        Path(args.output).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    if args.coverage_md:
        write_coverage_md(report, Path(args.coverage_md))

    if report.get("unknown_rules_in_corpus"):
        print(
            f"corpus error: unknown rule ids in corpus: {report['unknown_rules_in_corpus']}",
            file=sys.stderr,
        )
        return EXIT_ERROR
    if report["missing_samples"]:
        print(
            f"missing samples for rules: {', '.join(report['missing_samples'])}",
            file=sys.stderr,
        )
        return EXIT_QUALITY

    totals = report.get("totals")
    if args.enforce and totals:
        failed = [k for k, v in totals["redlines"].items() if not v]
        if failed:
            print(f"redlines unmet: {', '.join(failed)}", file=sys.stderr)
            return EXIT_QUALITY
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
