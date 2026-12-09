"""Report generators (stage 06): terminal / JSON / SARIF 2.1.0 + explain.

Guarantees (docs/contracts.md §6):
- all three formats represent the SAME findings set (consistency tests);
- SARIF extension metadata lives in ``properties`` only — SARIF 2.1.0
  standard fields are never bent;
- evidence is never rendered: every report shows ``<redacted>``-safe text
  only (messages/remediations/fingerprints, no matched secret values);
- deterministic output for the same scan result.
"""

from agentsentry.reports.metadata import build_rule_metadata
from agentsentry.reports.sarif import render_sarif
from agentsentry.reports.terminal import render_terminal

__all__ = ["build_rule_metadata", "render_sarif", "render_terminal"]
