"""Terminal reporter (stage 06): human-readable, redacted, deterministic."""

from __future__ import annotations

import sys
from typing import Any

_SEVERITY_ORDER = ("critical", "high", "medium", "low", "info")
_LABELS = {
    "critical": "CRITICAL",
    "high": "HIGH",
    "medium": "MEDIUM",
    "low": "LOW",
    "info": "INFO",
}


def render_terminal(result_dict: dict[str, Any], root: str,
                    scanner_version: str, file=None) -> None:
    out = file if file is not None else sys.stdout
    findings = result_dict["findings"]
    metrics = result_dict["metrics"]
    print("AgentSentry scan report", file=out)
    print(f"  scanner: agentsentry-cli {scanner_version} (offline, report-only)", file=out)
    print(f"  root: {root}", file=out)
    print(
        f"  scanned: {result_dict['scanned_files']} files "
        f"(skipped: {result_dict['skipped_files']})",
        file=out,
    )
    suppressed = metrics.get("baseline_suppressed", 0)
    print(f"  findings: {len(findings)}", file=out)
    if suppressed:
        print(f"  baseline-suppressed: {suppressed}", file=out)
    suppressed_rules = metrics.get("suppressed_by_ignore_rules")
    if suppressed_rules:
        print(f"  ignore-rule suppressions: {suppressed_rules}", file=out)

    by_severity: dict[str, list] = {s: [] for s in _SEVERITY_ORDER}
    for finding in findings:
        by_severity.setdefault(finding["severity"], []).append(finding)
    for severity in _SEVERITY_ORDER:
        group = by_severity.get(severity, [])
        if not group:
            continue
        print(f"\n{_LABELS[severity]} ({len(group)})", file=out)
        for finding in group:
            print(
                f"  [{finding['rule_id']}] {finding['path']}:{finding['line']}:"
                f"{finding['column']}  {finding['message']}",
                file=out,
            )
            print(f"    fix: {finding['remediation']}", file=out)

    warnings = result_dict["warnings"]
    if warnings:
        print(f"\nwarnings ({len(warnings)})", file=out)
        for warning in warnings:
            print(f"  - {warning}", file=out)

    if not findings:
        print("\nno findings at or above the reporting threshold", file=out)
    print(
        "\nnote: findings are candidates for manual review, not confirmed "
        "incidents; evidence is always <redacted>",
        file=out,
    )
