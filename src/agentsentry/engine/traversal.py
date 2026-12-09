"""Safe directory traversal (stage 03).

Rules (docs/contracts.md §10):
- never descends into ``.git`` directories;
- never follows symlinks (files are skipped, symlinked dirs are pruned);
- honours the root ``.gitignore`` (pathspec) as a general exclusion, EXCEPT
  known AI-config paths (``.claude/``, ``.cursor/``, ``.codex/``, ``*.mcp.json``,
  ``mcp.json``, ``.env*``) which stay scannable — local AI risk files are the
  audit target even when a project ignores them;
- honours config ignore_paths (pathspec) unconditionally;
- deterministic order (sorted walk).
"""

from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import pathspec

GIT_DIR = ".git"
AI_KEEP_DIR_SEGMENTS = frozenset({".claude", ".cursor", ".codex"})
AI_KEEP_FILE_NAMES = frozenset({".mcp.json", "mcp.json"})
AI_KEEP_NAME_PREFIXES = (".env",)


def is_ai_config_path(rel_posix: str) -> bool:
    parts = PurePosixPath(rel_posix).parts
    if not parts:
        return False
    if any(seg in AI_KEEP_DIR_SEGMENTS for seg in parts[:-1] or ()):
        return True
    if any(seg in AI_KEEP_DIR_SEGMENTS for seg in parts):
        return True
    name = parts[-1]
    if name in AI_KEEP_FILE_NAMES:
        return True
    if name.startswith(AI_KEEP_NAME_PREFIXES):
        return True
    return False


@dataclass
class WalkResult:
    files: list[Path] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def load_gitignore(root: Path) -> pathspec.GitIgnoreSpec | None:
    gitignore = root / ".gitignore"
    if gitignore.is_file():
        try:
            lines = gitignore.read_text("utf-8", errors="replace").splitlines()
            return pathspec.GitIgnoreSpec.from_lines(lines)
        except OSError:
            return None
    return None


def iter_files(
    root: Path,
    gitignore: pathspec.GitIgnoreSpec | None,
    ignore_paths: pathspec.GitIgnoreSpec | None,
) -> WalkResult:
    result = WalkResult()
    skipped: defaultdict[str, int] = defaultdict(int)
    root = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        keep_dirs = []
        for d in dirnames:
            full = Path(dirpath) / d
            if d == GIT_DIR:
                skipped["git_dir"] += 1
                continue
            if full.is_symlink():
                skipped["symlink_dir"] += 1
                continue
            keep_dirs.append(d)
        dirnames[:] = keep_dirs

        for fname in filenames:
            full = Path(dirpath) / fname
            rel = full.relative_to(root).as_posix()
            if full.is_symlink():
                skipped["symlink_file"] += 1
                result.warnings.append(f"skipped symlink: {rel}")
                continue
            if ignore_paths is not None and ignore_paths.match_file(rel):
                skipped["ignore_paths"] += 1
                continue
            if gitignore is not None and gitignore.match_file(rel) and not is_ai_config_path(rel):
                skipped["gitignored"] += 1
                continue
            result.files.append(full)

    result.skipped = dict(skipped)
    return result
