"""CLI entry point for the ``agentsentry-cli`` command (Q2 frozen name).

Stage 06: full reporter set (terminal / JSON / SARIF 2.1.0) + explain.
The three reports represent the same findings set; SARIF extension
metadata lives in ``properties`` only; ``--output`` keeps stdout clean.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from agentsentry import __version__
from agentsentry.cli_defaults import DEFAULT_FAIL_ON, DEFAULT_MAX_FILE_BYTES
from agentsentry.engine.baseline import BaselineError, load_baseline, write_baseline
from agentsentry.engine.config import ConfigError, load_config
from agentsentry.engine.registry import default_registry
from agentsentry.engine.scanner import scan
from agentsentry.engine.traversal import load_gitignore
from agentsentry.failon import evaluate_exit_code
from agentsentry.models import ModelValidationError
from agentsentry.reports import render_sarif, render_terminal
from agentsentry.reports.explain import cmd_explain
from agentsentry.reports.metadata import build_rule_metadata

EXIT_OK = 0
EXIT_THRESHOLD = 1
EXIT_ERROR = 2

FORMATS = ("terminal", "json", "sarif")
FAIL_ON_LEVELS = ("none", "low", "medium", "high", "critical")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentsentry-cli",
        description=(
            "Local security auditor for AI coding tool configs (Claude Code, "
            "Codex, Cursor, MCP) and suspected secrets. Offline, report-only."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"agentsentry-cli {__version__}"
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    scan = subparsers.add_parser(
        "scan", help="scan a directory for AI-config risks and suspected secrets"
    )
    scan.add_argument("path", nargs="?", default=".", help="directory to scan")
    scan.add_argument(
        "--format",
        choices=FORMATS,
        default="terminal",
        help="report format: terminal / json / sarif (default: %(default)s)",
    )
    scan.add_argument("--output", help="write the report to a file instead of stdout")
    scan.add_argument(
        "--baseline",
        help="suppress findings whose fingerprint matches the given baseline file",
    )
    scan.add_argument(
        "--update-baseline",
        action="store_true",
        help="write the current findings to the baseline file given by --baseline",
    )
    scan.add_argument(
        "--fail-on",
        choices=FAIL_ON_LEVELS,
        default=DEFAULT_FAIL_ON,
        help="lowest severity that triggers exit code 1 (default: %(default)s)",
    )
    scan.add_argument(
        "--max-file-bytes",
        type=int,
        default=DEFAULT_MAX_FILE_BYTES,
        help="skip files larger than this size in bytes (default: %(default)s)",
    )
    scan.add_argument(
        "--list-rules",
        action="store_true",
        help="list registered detector rules and exit (read-only helper)",
    )

    explain = subparsers.add_parser(
        "explain",
        help="show a rule's risk, official evidence, applicable versions, "
        "negative-sample boundaries and remediation (P0-1)",
    )
    explain.add_argument("rule_id", help="rule identifier, e.g. CLAUDE_BYPASS_PERMISSIONS_MODE")

    return parser


def _cmd_scan(args: argparse.Namespace) -> int:
    if getattr(args, "list_rules", False):
        return _cmd_list_rules()
    root = Path(args.path)
    if not root.is_dir():
        print(f"agentsentry-cli: not a directory: {args.path}", file=sys.stderr)
        return EXIT_ERROR
    if args.update_baseline and not args.baseline:
        print(
            "agentsentry-cli: --update-baseline requires --baseline <FILE>",
            file=sys.stderr,
        )
        return EXIT_ERROR

    try:
        config = load_config(root)
    except ConfigError as exc:
        print(f"agentsentry-cli: config error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    max_file_bytes = (
        args.max_file_bytes
        if args.max_file_bytes != DEFAULT_MAX_FILE_BYTES
        else config.max_file_bytes
    )

    baseline_fps: frozenset[str] | None = None
    if args.baseline:
        baseline_path = Path(args.baseline)
        if baseline_path.is_file():
            try:
                baseline_fps = load_baseline(baseline_path)
            except BaselineError as exc:
                print(f"agentsentry-cli: baseline error: {exc}", file=sys.stderr)
                return EXIT_ERROR
        else:
            # --update-baseline 允许首次创建基线；普通扫描引用不存在的基线视为空
            baseline_fps = frozenset()

    gitignore = load_gitignore(root)
    try:
        result = scan(
            root,
            default_registry,
            max_file_bytes=max_file_bytes,
            ignore_rules=config.ignore_rules,
            ignore_paths=config.ignore_paths_spec(),
            gitignore=gitignore,
        )
    except ModelValidationError as exc:  # defensive: detectors violating contract
        print(f"agentsentry-cli: engine contract violation: {exc}", file=sys.stderr)
        return EXIT_ERROR

    all_findings = list(result.findings)
    suppressed = 0
    if args.update_baseline:
        # 更新语义：当前全部发现进入新基线，本次扫描即视为"已知状态"（exit 0）
        write_baseline(Path(args.baseline), tuple(all_findings))
        suppressed = len(all_findings)
        remaining: list = []
    elif baseline_fps is not None:
        remaining = [f for f in all_findings if f.fingerprint not in baseline_fps]
        suppressed = len(all_findings) - len(remaining)
    else:
        remaining = all_findings

    result = result.__class__(
        findings=tuple(remaining),
        warnings=result.warnings,
        metrics={**result.metrics, "baseline_suppressed": suppressed},
        scanned_files=result.scanned_files,
        skipped_files=result.skipped_files,
        rule_metadata=build_rule_metadata(default_registry.detectors()),
    )

    payload = result.to_dict()
    if args.output:
        output_path = Path(args.output)
        if args.format == "sarif":
            content = json.dumps(
                render_sarif(payload, result.rule_metadata, __version__),
                ensure_ascii=False,
                indent=2,
            ) + "\n"
        elif args.format == "json":
            content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        else:
            import io

            buffer = io.StringIO()
            render_terminal(payload, str(root), __version__, file=buffer)
            content = buffer.getvalue()
        output_path.write_text(content, encoding="utf-8")
        # --output 时 stdout 保持干净（契约 §6），提示走 stderr
        print(f"report written: {output_path}", file=sys.stderr)
        if args.format == "json":
            print("    (payload schema: schemas/result.schema.json)", file=sys.stderr)
    elif args.format == "json":
        json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    elif args.format == "sarif":
        json.dump(
            render_sarif(payload, result.rule_metadata, __version__),
            sys.stdout,
            ensure_ascii=False,
            indent=2,
        )
        sys.stdout.write("\n")
    else:  # terminal
        render_terminal(payload, str(root), __version__)

    try:
        return evaluate_exit_code(
            tuple(remaining), args.fail_on, default_registry.status_by_rule()
        )
    except ValueError as exc:
        print(f"agentsentry-cli: exit-code evaluation error: {exc}", file=sys.stderr)
        return EXIT_ERROR


def _cmd_list_rules() -> int:
    specs = default_registry.detectors()
    if not specs:
        print("no detector rules registered yet (stages 04/05 populate the registry)")
        return EXIT_OK
    for spec in specs:
        print(f"{spec.rule_id}\t{spec.severity}\t{spec.verification_status}\t{spec.tool}")
    return EXIT_OK


def _cmd_explain(args: argparse.Namespace) -> int:
    return cmd_explain(args)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan":
        return _cmd_scan(args)
    if args.command == "explain":
        return _cmd_explain(args)
    parser.print_usage(sys.stderr)
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
