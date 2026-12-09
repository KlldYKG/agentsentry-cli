"""Baseline file handling (stage 03).

Baseline format (frozen):
  {"schema_version": "1.0", "entries": [{"fingerprint", "rule_id", "path"}]}
- entries sorted by fingerprint for deterministic files;
- contains no raw secret material (fingerprints are hashes);
- corrupted or incompatible baselines raise BaselineError -> exit code 2;
- suppression matches fingerprint exactly; new findings always show and
  vanished old findings never produce errors.
"""

from __future__ import annotations

import json
from pathlib import Path

from agentsentry.models import Finding

BASELINE_SCHEMA_VERSION = "1.0"


class BaselineError(ValueError):
    """Corrupt or incompatible baseline -> exit code 2."""


def load_baseline(path: Path) -> frozenset[str]:
    try:
        data = json.loads(path.read_text("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
        raise BaselineError(f"cannot read baseline {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise BaselineError("baseline must be a JSON object")
    if data.get("schema_version") != BASELINE_SCHEMA_VERSION:
        raise BaselineError(
            f"baseline schema_version must be {BASELINE_SCHEMA_VERSION!r}, "
            f"got {data.get('schema_version')!r}"
        )
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise BaselineError("baseline entries must be a list")
    fingerprints = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("fingerprint"), str):
            raise BaselineError("baseline entries must be objects with a fingerprint string")
        fingerprints.add(entry["fingerprint"])
    return frozenset(fingerprints)


def write_baseline(path: Path, findings: tuple[Finding, ...] | list[Finding]) -> None:
    entries = sorted(
        ({"fingerprint": f.fingerprint, "rule_id": f.rule_id, "path": f.path} for f in findings),
        key=lambda e: e["fingerprint"],
    )
    doc = {"schema_version": BASELINE_SCHEMA_VERSION, "entries": entries}
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
