"""`.agentsentry.toml` configuration (stage 03).

Recognised keys (anything else is a config error, exit code 2):
  ignore_rules  = ["RULE_ID", ...]
  ignore_paths  = ["gitignore-style/glob/**", ...]
  max_file_bytes = 1048576
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

import pathspec

from agentsentry.cli_defaults import DEFAULT_MAX_FILE_BYTES

CONFIG_FILENAME = ".agentsentry.toml"
_ALLOWED_KEYS = frozenset({"ignore_rules", "ignore_paths", "max_file_bytes"})


class ConfigError(ValueError):
    """Malformed or invalid configuration -> exit code 2."""


@dataclass(frozen=True)
class ScanConfig:
    ignore_rules: tuple[str, ...] = ()
    ignore_paths: tuple[str, ...] = ()
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES

    def ignore_paths_spec(self) -> pathspec.GitIgnoreSpec | None:
        if not self.ignore_paths:
            return None
        return pathspec.GitIgnoreSpec.from_lines(self.ignore_paths)


def load_config(root: Path) -> ScanConfig:
    path = root / CONFIG_FILENAME
    if not path.is_file():
        return ScanConfig()
    try:
        data = tomllib.loads(path.read_text("utf-8", errors="strict"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as exc:
        raise ConfigError(f"cannot parse {CONFIG_FILENAME}: {exc}") from exc

    unknown = set(data) - _ALLOWED_KEYS
    if unknown:
        raise ConfigError(f"unknown config keys: {sorted(unknown)}")

    ignore_rules = data.get("ignore_rules", [])
    ignore_paths = data.get("ignore_paths", [])
    max_file_bytes = data.get("max_file_bytes", DEFAULT_MAX_FILE_BYTES)

    if not isinstance(ignore_rules, list) or not all(isinstance(x, str) for x in ignore_rules):
        raise ConfigError("ignore_rules must be a list of strings")
    if not isinstance(ignore_paths, list) or not all(isinstance(x, str) for x in ignore_paths):
        raise ConfigError("ignore_paths must be a list of strings")
    if not isinstance(max_file_bytes, int) or isinstance(max_file_bytes, bool) or max_file_bytes <= 0:
        raise ConfigError("max_file_bytes must be a positive integer")

    return ScanConfig(
        ignore_rules=tuple(ignore_rules),
        ignore_paths=tuple(ignore_paths),
        max_file_bytes=max_file_bytes,
    )
