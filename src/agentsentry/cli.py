"""CLI entry point for the ``agentsentry-cli`` command (Q2 frozen name).

Stage 01 provides the contract skeleton only: ``--help`` works, ``scan``
explicitly reports "not implemented" with exit code 2 (never 0 — an
unimplemented engine must not masquerade as a clean scan).
"""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from agentsentry import __version__

EXIT_OK = 0
EXIT_THRESHOLD = 1
EXIT_ERROR = 2

FORMATS = ("terminal", "json", "sarif")
FAIL_ON_LEVELS = ("none", "low", "medium", "high", "critical")
DEFAULT_FAIL_ON = "high"
DEFAULT_MAX_FILE_BYTES = 1048576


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
        help="report format (default: terminal)",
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "explain":
        # P0-1：explain 契约已冻结，但规则注册表（阶段 03/04/05）尚未实现。
        # 宁可诚实报错，也不输出虚构的规则解释。
        print(
            "agentsentry-cli: 规则注册表尚未实现（阶段 03 建立注册表，"
            "阶段 04/05 随规则实现提供解释数据）。无法解释规则 "
            f"{args.rule_id}，本次未输出任何规则内容。",
            file=sys.stderr,
        )
        return EXIT_ERROR

    if args.command == "scan":
        if args.format == "sarif":
            # SARIF reporter arrives in stage 06; refusing early keeps exit-code
            # semantics honest instead of emitting an empty/invalid report.
            print(
                "agentsentry-cli: SARIF 报告器尚未实现（阶段 06 提供）。",
                file=sys.stderr,
            )
            return EXIT_ERROR
        print(
            "agentsentry-cli: 扫描引擎尚未实现（阶段 03 提供完整引擎；"
            "阶段 04/05 接入检测规则）。本次运行未扫描任何内容，"
            "退出码 2 不代表扫描结果安全。",
            file=sys.stderr,
        )
        return EXIT_ERROR

    parser.print_usage(sys.stderr)
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
