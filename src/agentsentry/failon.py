"""CI-blocking policy for findings, frozen at stage 01 (P0-1).

Rules (see docs/differentiation.md §2 and docs/contracts.md §5):
- UNVERIFIED findings NEVER trigger a threshold failure, regardless of
  the user's --fail-on setting;
- CONSERVATIVE_ASSUMPTION findings do NOT block by default (conservative
  default); an explicit opt-in switch is contracted for stage 03;
- VERIFIED / NOT_APPLICABLE findings participate in the fail-on threshold
  normally.

This module is pure logic so it can be unit-tested before the engine exists.
"""

from __future__ import annotations

from typing import Mapping

from agentsentry.models import VERIFICATION_STATUSES, Finding

SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
FAIL_ON_RANK = {"none": -1, "low": 1, "medium": 2, "high": 3, "critical": 4}
FAIL_ON_LEVELS = tuple(FAIL_ON_RANK)


def is_blocking(severity: str, verification_status: str, fail_on: str) -> bool:
    """Decide whether a single finding blocks CI under the given threshold."""
    if verification_status not in VERIFICATION_STATUSES:
        raise ValueError(f"unknown verification_status: {verification_status!r}")
    if fail_on not in FAIL_ON_RANK:
        raise ValueError(f"unknown fail_on level: {fail_on!r}")
    if severity not in SEVERITY_RANK:
        raise ValueError(f"unknown severity: {severity!r}")
    if verification_status == "UNVERIFIED":
        return False
    if verification_status == "CONSERVATIVE_ASSUMPTION":
        return False  # 默认保守；显式 opt-in 在阶段 03 契约化
    if fail_on == "none":
        return True
    return SEVERITY_RANK[severity] >= FAIL_ON_RANK[fail_on]


def evaluate_exit_code(
    findings: tuple[Finding, ...] | list[Finding],
    fail_on: str,
    status_by_rule: Mapping[str, str],
    engine_error: bool = False,
) -> int:
    """Map findings + fail-on threshold + rule evidence statuses to an exit code.

    Returns 0 (clean), 1 (threshold reached), or 2 (runtime/config error).
    Every finding's rule_id must exist in status_by_rule; a missing entry is a
    contract violation (the registry is authoritative), not silently blocking
    or silently clean.
    """
    if engine_error:
        return 2
    for finding in findings:
        rule_id = finding.rule_id
        if rule_id not in status_by_rule:
            raise ValueError(
                f"finding rule_id {rule_id!r} has no registered verification_status; "
                "the rule registry is authoritative"
            )
        if is_blocking(finding.severity, status_by_rule[rule_id], fail_on):
            return 1
    return 0
