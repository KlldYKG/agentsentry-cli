"""Safe scan engine (stage 03): traversal, registry, config, baseline, scanner.

Network-free by construction: no imports or calls touch sockets; the test
suite enforces this globally with pytest-socket.
"""

from agentsentry.engine.baseline import (
    BASELINE_SCHEMA_VERSION,
    BaselineError,
    load_baseline,
    write_baseline,
)
from agentsentry.engine.config import (
    DEFAULT_MAX_FILE_BYTES,
    ConfigError,
    ScanConfig,
    load_config,
)
from agentsentry.engine.registry import DetectorSpec, Registry, default_registry
from agentsentry.engine.scanner import DETECTOR_TIMEOUT_SECONDS, FileContext, scan

__all__ = [
    "BASELINE_SCHEMA_VERSION",
    "DEFAULT_MAX_FILE_BYTES",
    "DETECTOR_TIMEOUT_SECONDS",
    "BaselineError",
    "ConfigError",
    "DetectorSpec",
    "FileContext",
    "Registry",
    "ScanConfig",
    "default_registry",
    "load_baseline",
    "load_config",
    "scan",
    "write_baseline",
]
