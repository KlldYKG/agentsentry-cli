"""Shared fixtures: offline JSON Schema resolution.

All schemas declare synthetic $id URLs (agentsentry.invalid); a naive
RefResolver would try to fetch them over the network. pytest-socket blocks
that (and must keep blocking it), so tests resolve every $id from the local
schemas/ directory instead.
"""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"


@pytest.fixture
def schema_resolver() -> jsonschema.RefResolver:
    store: dict[str, dict] = {}
    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        doc = json.loads(path.read_text("utf-8"))
        declared_id = doc.get("$id")
        if declared_id:
            store[declared_id] = doc
        store[SCHEMA_DIR.as_uri() + "/" + path.name] = doc
    return jsonschema.RefResolver(base_uri=SCHEMA_DIR.as_uri() + "/", referrer=None, store=store)
