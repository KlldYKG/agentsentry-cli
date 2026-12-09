"""SARIF 2.1.0 reporter (stage 06).

Standard-compliance rules:
- the document validates against the official OASIS schema (vendored at
  schemas/vendor/sarif-schema-2.1.0.json, downloaded from
  https://docs.oasis-open.org/sarif/sarif/v2.1.0/cos02/, SHA-256 recorded
  in acceptance/phase-06.md);
- ALL extension metadata goes into ``properties`` property bags — standard
  fields are never bent (P0-1);
- level mapping: critical/high -> error, medium -> warning, low/info -> note;
- the engine fingerprint is exposed as a named fingerprint so baselines stay
  linkable (agentsentryFingerprint/v1);
- suppression (baseline / ignore rules) is applied by the engine before
  rendering, so SARIF results == JSON findings == terminal findings.
"""

from __future__ import annotations

from typing import Any

_SARIF_SCHEMA = (
    "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cos02/schemas/"
    "sarif-schema-2.1.0.json"
)

_LEVEL_MAP = {"critical": "error", "high": "error", "medium": "warning",
              "low": "note", "info": "note"}


def render_sarif(result_dict: dict[str, Any], rule_metadata, scanner_version: str) -> dict[str, Any]:
    finding_rule_ids = {f["rule_id"] for f in result_dict["findings"]}
    rules = []
    for meta in rule_metadata:
        if meta.rule_id not in finding_rule_ids:
            continue
        rule: dict[str, Any] = {
            "id": meta.rule_id,
            "defaultConfiguration": {"level": _LEVEL_MAP[meta.severity]},
            "properties": {
                "verificationStatus": meta.verification_status,
                "severityRationale": meta.severity_rationale,
                "applicableTools": list(meta.applicable_tools),
            },
        }
        if meta.source_url.startswith("http"):
            rule["helpUri"] = meta.source_url
        rules.append(rule)

    results = []
    for finding in result_dict["findings"]:
        result: dict[str, Any] = {
            "ruleId": finding["rule_id"],
            "level": _LEVEL_MAP[finding["severity"]],
            "message": {"text": finding["message"]},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": finding["path"]},
                        "region": {
                            "startLine": finding["line"],
                            "startColumn": finding["column"],
                        },
                    }
                }
            ],
            "fingerprints": {
                "agentsentryFingerprint/v1": finding["fingerprint"]
            },
            "properties": {
                "category": finding["category"],
                "severity": finding["severity"],
                "remediation": finding["remediation"],
                "evidence": finding["evidence"],
            },
        }
        results.append(result)

    return {
        "$schema": _SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "agentsentry-cli",
                        "version": scanner_version,
                        "semanticVersion": scanner_version,
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }
