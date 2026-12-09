"""AgentSentry: local security auditor for AI coding tool configs and suspected secrets.

Import package name is ``agentsentry`` (Q5 decision); the CLI command is
``agentsentry-cli`` (Q2 decision). Report-only: never modifies scanned projects.
"""

from agentsentry.models import (
    REDACTED,
    SCHEMA_VERSION,
    SEVERITY_LEVELS,
    STATUS_SEVERITY_CAP,
    VERIFICATION_STATUSES,
    Finding,
    ModelValidationError,
    RuleMetadata,
    ScanResult,
)

__all__ = [
    "REDACTED",
    "SCHEMA_VERSION",
    "SEVERITY_LEVELS",
    "STATUS_SEVERITY_CAP",
    "VERIFICATION_STATUSES",
    "Finding",
    "ModelValidationError",
    "RuleMetadata",
    "ScanResult",
]
__version__ = "0.1.0.dev0"

# Populate the default registry: secret detectors (stage 04) + AI-config
# detectors (stage 05).
from agentsentry.detectors.aiconfig import register_all as _register_aiconfig  # noqa: E402
from agentsentry.detectors.secrets import register_all as _register_secrets  # noqa: E402
from agentsentry.engine.registry import default_registry  # noqa: E402

_register_secrets(default_registry)
_register_aiconfig(default_registry)
