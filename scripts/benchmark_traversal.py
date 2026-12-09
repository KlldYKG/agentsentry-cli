#!/usr/bin/env python
"""Traversal benchmark (stage 03): build a large tree of small files and
measure scan time / memory across repeated runs.

Not part of CI (CI uses the small corpora); results are recorded manually in
acceptance/phase-03.md. Data is generated in a temp directory and deleted.
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import tempfile
import time
import tracemalloc
from pathlib import Path

from agentsentry.engine.registry import Registry
from agentsentry.engine.scanner import scan


def build_tree(root: Path, total_files: int, dir_count: int) -> float:
    started = time.perf_counter()
    per_dir = total_files // dir_count
    for d in range(dir_count):
        sub = root / f"dir{d:04d}"
        sub.mkdir(parents=True, exist_ok=True)
        for f in range(per_dir):
            (sub / f"file{f:05d}.txt").write_text(
                f"content of file {f} in dir {d}\n", encoding="utf-8"
            )
    return time.perf_counter() - started


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", type=int, default=100_000)
    parser.add_argument("--dirs", type=int, default=100)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--output")
    args = parser.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="agentsentry-bench-"))
    record = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "target_files": args.files,
        "dir_count": args.dirs,
        "runs": [],
    }
    try:
        record["build_seconds"] = round(build_tree(tmp, args.files, args.dirs), 2)
        for run in range(1, args.runs + 1):
            tracemalloc.start()
            t0 = time.perf_counter()
            result = scan(tmp, Registry())
            elapsed = time.perf_counter() - t0
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            record["runs"].append(
                {
                    "run": run,
                    "seconds": round(elapsed, 2),
                    "files_per_second": int(result.scanned_files / elapsed) if elapsed else 0,
                    "scanned_files": result.scanned_files,
                    "peak_python_alloc_mb": round(peak / 1024 / 1024, 1),
                }
            )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(json.dumps(record, ensure_ascii=False, indent=2))
    if args.output:
        Path(args.output).write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
