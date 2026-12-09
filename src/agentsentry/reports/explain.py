"""explain (P0-1, stage 06): traceable per-rule explanation.

Sources, all version-controlled:
- the authoritative registry (severity / status / tool / category);
- detector modules' evidence tables (official source_url + verified_at);
- the public synthetic corpus (positive/negative case descriptions as the
  rule's sample plan and negative-sample boundaries) — when the corpus is
  not present (e.g. installed wheel), those sections are omitted honestly.

Unknown rule_id -> stderr message + exit 2; never fabricate an explanation.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

from agentsentry.reports.metadata import evidence_rows

_CORPORA_DIRNAME = "corpora"
_TOOL_OF_PREFIX = {
    "SECRETS_": "generic",
    "CLAUDE_": "claude_code",
    "CODEX_": "codex",
    "CURSOR_": "cursor",
    "MCP_": "mcp",
}

_PLAN_SECTION = {
    "SECRETS_": "docs/rule-plan.md §1",
    "CLAUDE_": "docs/rule-plan.md §2",
    "CODEX_": "docs/rule-plan.md §3",
    "CURSOR_": "docs/rule-plan.md §4",
    "MCP_": "docs/rule-plan.md §5",
}


def _plan_pointer(rule_id: str) -> str:
    for prefix, section in _PLAN_SECTION.items():
        if rule_id.startswith(prefix):
            return section
    return "docs/rule-plan.md"


def _corpus_tool(rule_id: str) -> str:
    for prefix, tool in _TOOL_OF_PREFIX.items():
        if rule_id.startswith(prefix):
            return tool
    return "generic"


def _corpus_sections(rule_id: str) -> tuple[list[str], list[str], list[str]]:
    """Return (positive descriptions, negative boundaries, sample paths)."""

    repo_root = Path(__file__).resolve().parents[3]
    tool = _corpus_tool(rule_id)
    positives: list[str] = []
    negatives: list[str] = []
    paths: list[str] = []
    for kind, bucket in (("positive", positives), ("negative", negatives)):
        base = repo_root / _CORPORA_DIRNAME / kind / tool
        if not base.is_dir():
            return [], [], []
        for case_dir in sorted(base.glob(f"{rule_id}*")):
            expected = case_dir / "expected.yaml"
            if not expected.is_file():
                continue
            try:
                data = yaml.safe_load(expected.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            description = data.get("description") or ""
            if description:
                rel = case_dir.relative_to(repo_root).as_posix()
                bucket.append(f"{description}  [{rel}]")
                paths.append(rel)
    return positives, negatives, paths


def render_explain(spec, rule_id: str, file=None) -> None:
    out = file if file is not None else sys.stdout
    evidence = evidence_rows().get(rule_id, {})

    print(f"{rule_id}", file=out)
    print(f"  category: {spec.category}   tool: {spec.tool}", file=out)
    print(f"  severity: {spec.severity}", file=out)
    print(f"  evidence status: {spec.verification_status}", file=out)
    if evidence.get("source_url"):
        label = "official source"
        if not evidence["source_url"].startswith("http"):
            label = "design source (no single official URL)"
        print(f"  {label}: {evidence['source_url']}", file=out)
    if evidence.get("verified_at"):
        print(f"  verified at: {evidence['verified_at']}", file=out)
    print(
        "  applicable versions: unknown (官方未声明字段级最低版本，"
        "范围见 docs/rule-plan.md 注记)",
        file=out,
    )
    print(f"  severity rationale: {_plan_pointer(rule_id)} 对应行", file=out)
    print(
        "  CI blocking: "
        + (
            "永不阻断（UNVERIFIED 不得作为 CI 失败依据）"
            if spec.verification_status == "UNVERIFIED"
            else "默认不阻断（CONSERVATIVE_ASSUMPTION，保守提示）"
            if spec.verification_status == "CONSERVATIVE_ASSUMPTION"
            else "按 --fail-on 阈值参与阻断"
        ),
        file=out,
    )

    positives, negatives, _paths = _corpus_sections(rule_id)
    if positives or negatives:
        print(f"\n  corpus evidence ({_TOOL_OF_PREFIX.get(rule_id, 'generic')}):", file=out)
        for item in positives:
            print(f"    positive: {item}", file=out)
        for item in negatives:
            print(f"    negative boundary: {item}", file=out)
    else:
        print(
            "\n  corpus evidence: not available in this installation "
            "(corpora/ not found); see docs/rule-plan.md",
            file=out,
        )

    print(f"\n  rule plan: {_plan_pointer(rule_id)}", file=out)


def cmd_explain(args) -> int:
    from agentsentry.engine.registry import default_registry

    spec = default_registry.get(args.rule_id)
    if spec is None:
        registered = ", ".join(sorted(default_registry.rule_ids()))
        print(
            f"agentsentry-cli: unknown rule {args.rule_id!r}; "
            f"no explanation is fabricated. registered rules:\n{registered}",
            file=sys.stderr,
        )
        return 2
    render_explain(spec, args.rule_id)
    return 0
