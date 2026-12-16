"""Single source of the runtime version.

Reads the installed distribution metadata (``agentsentry-cli``) so the CLI
``--version`` output, the scan-result ``engine_version`` and the package
version can never drift apart again (ISSUE-R01: the v0.2.0 wheel shipped with
hardcoded ``0.1.0`` strings and self-reported the wrong version).
"""

from importlib.metadata import PackageNotFoundError, version

_FALLBACK = "0.0.0+unknown"


def get_version() -> str:
    """Return the installed package version, or a fallback marker when the
    source tree is used without installation."""
    try:
        return version("agentsentry-cli")
    except PackageNotFoundError:  # pragma: no cover - non-installed source tree
        return _FALLBACK
