"""Shared fixtures: offline JSON Schema resolution (referencing API, stage 06).

All schemas declare synthetic $id URLs (agentsentry.invalid); a naive
resolver would try to fetch them over the network. pytest-socket blocks
that (and must keep blocking it), so every $id is resolved from the local
schemas/ directory via a referencing.Registry (the modern jsonschema API —
replaces the deprecated RefResolver per phase-01 D3 / phase-05 M3).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from referencing import Registry, Resource

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"


def _build_registry() -> Registry:
    registry: Registry = Registry()
    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        doc = json.loads(path.read_text("utf-8"))
        resource = Resource.from_contents(doc)
        if doc.get("$id"):
            registry = registry.with_resource(doc["$id"], resource)
        registry = registry.with_resource(
            SCHEMA_DIR.as_uri() + "/" + path.name, resource
        )
    vendor = SCHEMA_DIR / "vendor"
    for path in sorted(vendor.glob("*.json")):
        doc = json.loads(path.read_text("utf-8"))
        resource = Resource.from_contents(doc)
        if doc.get("$id"):
            registry = registry.with_resource(doc["$id"], resource)
        registry = registry.with_resource(
            "https://docs.oasis-open.org/sarif/sarif/v2.1.0/cos02/schemas/"
            + path.name,
            resource,
        )
    return registry


def schema_validate(instance: Any, schema: dict) -> None:
    """Validate offline against the local registry; raise on any error."""
    cls = jsonschema.validators.validator_for(schema)
    cls.check_schema(schema)
    validator = cls(schema, registry=_build_registry())
    error = jsonschema.exceptions.best_match(validator.iter_errors(instance))
    if error is not None:
        raise error


@pytest.fixture
def schema_validator() -> Any:
    """Backwards-compatible fixture: exposes the offline validate function."""
    return schema_validate
