"""AgentSentry: local security auditor for AI coding tool configs and suspected secrets.

Import package name is ``agentsentry`` (Q5 decision); the CLI command is
``agentsentry-cli`` (Q2 decision). Report-only: never modifies scanned projects.
"""

from agentsentry.models import (
    REDACTED,
    SCHEMA_VERSION,
    SEVERITY_LEVELS,
    Finding,
    ModelValidationError,
    ScanResult,
)

__all__ = [
    "REDACTED",
    "SCHEMA_VERSION",
    "SEVERITY_LEVELS",
    "Finding",
    "ModelValidationError",
    "ScanResult",
]
__version__ = "0.1.0.dev0"
