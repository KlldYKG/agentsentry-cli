"""Detector registry (internal, stage 03).

v0.1 keeps a module-level default registry populated at import time by the
detector packages in later stages. No dynamic third-party loading (stage 00
decision); detectors are pure functions over FileContext.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from agentsentry.engine.scanner import FileContext


@dataclass(frozen=True)
class DetectorSpec:
    """Registration unit for one rule.

    ``detect`` must be deterministic (same input -> same output) and must
    never touch the network, execute audited commands, or read outside the
    scan root. Exception (stage 05, cross-file rules): a detector may perform
    additional read-only file access *within* the scan root (e.g. nearest
    .gitignore walk-up, sibling .env existence) — still offline, still
    read-only, still no Git history. Returned Findings may have empty
    fingerprints — the scanner computes them per docs/contracts.md §4.
    """

    rule_id: str
    category: str
    tool: str
    severity: str
    verification_status: str
    detect: Callable[[FileContext], list]


class Registry:
    def __init__(self) -> None:
        self._specs: list[DetectorSpec] = []
        self._by_rule: dict[str, DetectorSpec] = {}

    def register(self, spec: DetectorSpec) -> None:
        if spec.rule_id in self._by_rule:
            raise ValueError(f"rule already registered: {spec.rule_id}")
        if spec.verification_status not in (
            "VERIFIED",
            "CONSERVATIVE_ASSUMPTION",
            "UNVERIFIED",
            "NOT_APPLICABLE",
        ):
            raise ValueError(f"invalid verification_status: {spec.verification_status!r}")
        self._specs.append(spec)
        self._by_rule[spec.rule_id] = spec

    def clear(self) -> None:
        """Test helper: remove all registrations."""
        self._specs.clear()
        self._by_rule.clear()

    def unregister(self, rule_id: str) -> None:
        """Remove exactly one rule (preferred over clear() in fixtures:
        clear() would also drop the production rules registered at import
        time)."""
        spec = self._by_rule.pop(rule_id, None)
        if spec is not None:
            self._specs.remove(spec)

    def detectors(self) -> tuple[DetectorSpec, ...]:
        return tuple(self._specs)

    def get(self, rule_id: str) -> DetectorSpec | None:
        """Return the spec for rule_id, or None when unregistered."""
        return self._by_rule.get(rule_id)

    def status_by_rule(self) -> dict[str, str]:
        return {spec.rule_id: spec.verification_status for spec in self._specs}

    def rule_ids(self) -> tuple[str, ...]:
        return tuple(self._by_rule)


default_registry = Registry()
