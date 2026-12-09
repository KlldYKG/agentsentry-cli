"""RuleMetadata rows for reports (P0-1 evidence chain, schema-valid).

Combines the authoritative registry (severity / status / tool) with each
detector module's evidence table (official source_url + verified_at).
``severity_rationale`` is expressed as an explicit pointer into
docs/rule-plan.md where the full prose rationale lives — duplicating 53
prose entries into code would create drift risk; the pointer is honest and
the plan is version-controlled alongside the code.
"""

from __future__ import annotations

from agentsentry.detectors.aiconfig import evidence_table as aiconfig_evidence
from agentsentry.detectors.secrets import evidence_table as secrets_evidence
from agentsentry.models import RuleMetadata

_PLAN_SECTION = {
    "SECRETS_": "docs/rule-plan.md §1（密钥规则）",
    "CLAUDE_": "docs/rule-plan.md §2（Claude Code）",
    "CODEX_": "docs/rule-plan.md §3（Codex）",
    "CURSOR_": "docs/rule-plan.md §4（Cursor）",
    "MCP_": "docs/rule-plan.md §5（通用 MCP）",
}

_VERSIONS_NOTE = (
    "官方文档未声明字段级最低版本；适用版本范围留待发布日以官方文档复核，不猜测"
)


def _plan_pointer(rule_id: str) -> str:
    for prefix, section in _PLAN_SECTION.items():
        if rule_id.startswith(prefix):
            return section
    return "docs/rule-plan.md"


def evidence_rows() -> dict[str, dict]:
    rows: dict[str, dict] = {}
    for row in (*secrets_evidence(), *aiconfig_evidence()):
        rows[row["rule_id"]] = row
    return rows


def build_rule_metadata(specs) -> tuple[RuleMetadata, ...]:
    """Build validated RuleMetadata rows from registry DetectorSpecs."""
    rows = evidence_rows()
    meta: list[RuleMetadata] = []
    for spec in sorted(specs, key=lambda s: s.rule_id):
        evidence = rows.get(spec.rule_id, {})
        applicable_tools = (
            ("*",) if spec.tool == "generic" else (spec.tool,)
        )
        meta.append(
            RuleMetadata(
                rule_id=spec.rule_id,
                verification_status=spec.verification_status,
                severity=spec.severity,
                severity_rationale=(
                    f"完整理由见 {_plan_pointer(spec.rule_id)} "
                    "对应表格行的 severity_rationale 列"
                ),
                source_url=evidence.get(
                    "source_url", "docs/rule-plan.md（无单一官方来源的受限规则）"
                ),
                verified_at=evidence.get("verified_at", "unknown"),
                applicable_tools=applicable_tools,
                applicable_versions=(),
                notes=_VERSIONS_NOTE,
            )
        )
    return tuple(meta)
