"""CI-blocking policy tests (P0-1, agentsentry/failon.py).

Frozen invariants:
- UNVERIFIED findings NEVER block, regardless of fail-on (even 'none');
- CONSERVATIVE_ASSUMPTION findings do not block by default;
- VERIFIED / NOT_APPLICABLE findings block per fail-on threshold;
- findings whose rule_id is absent from the registry are a contract
  violation (exit path must be an error, never silently clean).
"""

from __future__ import annotations

import pytest

from agentsentry.failon import evaluate_exit_code, is_blocking
from agentsentry.models import Finding

STATUS_BY_RULE = {
    "VERIFIED_HIGH": "VERIFIED",
    "VERIFIED_LOW": "VERIFIED",
    "NOT_APPL_CRIT": "NOT_APPLICABLE",
    "CONSERV_HIGH": "CONSERVATIVE_ASSUMPTION",
    "UNVERIFIED_CRIT": "UNVERIFIED",
    "UNVERIFIED_LOW": "UNVERIFIED",
}


def _finding(rule_id: str, severity: str) -> Finding:
    return Finding(
        rule_id=rule_id,
        category="ai_config" if rule_id.startswith(("VERIFIED_", "CONSERV_", "UNVER_")) else "secret",
        tool="generic",
        severity=severity,
        message="test finding",
        path="cfg/file.json",
        remediation="fix it",
        fingerprint=rule_id.lower()[:16].ljust(16, "0"),
    )


class TestIsBlocking:
    @pytest.mark.parametrize("fail_on", ["none", "low", "medium", "high", "critical"])
    def test_unverified_never_blocks(self, fail_on):
        assert is_blocking("critical", "UNVERIFIED", fail_on) is False
        assert is_blocking("low", "UNVERIFIED", fail_on) is False

    @pytest.mark.parametrize("fail_on", ["none", "low", "medium", "high", "critical"])
    def test_conservative_assumption_never_blocks_by_default(self, fail_on):
        assert is_blocking("high", "CONSERVATIVE_ASSUMPTION", fail_on) is False

    def test_verified_blocks_per_threshold(self):
        assert is_blocking("high", "VERIFIED", "high") is True
        assert is_blocking("critical", "VERIFIED", "high") is True
        assert is_blocking("medium", "VERIFIED", "high") is False
        assert is_blocking("low", "VERIFIED", "low") is True
        assert is_blocking("info", "VERIFIED", "none") is True

    def test_not_applicable_blocks_per_threshold(self):
        assert is_blocking("critical", "NOT_APPLICABLE", "critical") is True
        assert is_blocking("high", "NOT_APPLICABLE", "critical") is False

    def test_invalid_inputs_raise(self):
        for bad in ("BLOCKER", ""):
            with pytest.raises(ValueError, match="unknown severity"):
                is_blocking(bad, "VERIFIED", "high")
        with pytest.raises(ValueError, match="unknown verification_status"):
            is_blocking("high", "PROBABLY_FINE", "high")
        with pytest.raises(ValueError, match="unknown fail_on"):
            is_blocking("high", "VERIFIED", "ultra")


class TestEvaluateExitCode:
    def test_unverified_critical_with_fail_on_none_exits_zero(self):
        findings = (_finding("UNVERIFIED_CRIT", "critical"),)
        assert evaluate_exit_code(findings, "none", STATUS_BY_RULE) == 0

    def test_conservative_high_with_fail_on_high_exits_zero(self):
        findings = (_finding("CONSERV_HIGH", "high"),)
        assert evaluate_exit_code(findings, "high", STATUS_BY_RULE) == 0

    def test_verified_high_with_fail_on_high_exits_one(self):
        findings = (_finding("VERIFIED_HIGH", "high"),)
        assert evaluate_exit_code(findings, "high", STATUS_BY_RULE) == 1

    def test_verified_low_with_fail_on_high_exits_zero(self):
        findings = (_finding("VERIFIED_LOW", "low"),)
        assert evaluate_exit_code(findings, "high", STATUS_BY_RULE) == 0

    def test_not_applicable_critical_with_fail_on_critical_exits_one(self):
        findings = (_finding("NOT_APPL_CRIT", "critical"),)
        assert evaluate_exit_code(findings, "critical", STATUS_BY_RULE) == 1

    def test_engine_error_overrides_to_two(self):
        findings = (_finding("VERIFIED_HIGH", "high"),)
        assert evaluate_exit_code(findings, "high", STATUS_BY_RULE, engine_error=True) == 2

    def test_unregistered_rule_id_is_contract_error(self):
        findings = (_finding("GHOST_RULE", "low"),)
        with pytest.raises(ValueError, match="no registered verification_status"):
            evaluate_exit_code(findings, "high", STATUS_BY_RULE)

    def test_empty_findings_exits_zero(self):
        assert evaluate_exit_code((), "critical", STATUS_BY_RULE) == 0
