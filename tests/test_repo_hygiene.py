"""仓库卫生回归测试（阶段 08 CI 失败的修复闭环）。

背景：阶段 08 验收期新增的对抗脚本未过 lint（CI ruff 步骤拦下，
run #1 四组矩阵全红）。本测试把 lint 纳入 pytest 强制范围，
使"只跑 pytest、漏跑 ruff"的验收盲区不再可能。
"""

from __future__ import annotations

import py_compile
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_ruff_clean() -> None:
    """ruff check . 必须零违规（与 CI 的 lint 步骤同一标准）。"""
    proc = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "."],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, (
        f"ruff found violations (CI would fail):\n{proc.stdout}\n{proc.stderr}"
    )


def test_all_scripts_compile() -> None:
    """scripts/ 下所有 Python 脚本必须可编译（语法层卫生）。"""
    scripts = sorted((REPO_ROOT / "scripts").glob("*.py"))
    assert scripts, "scripts/ 目录不应为空"
    for script in scripts:
        # 语法错误时 py_compile 抛异常，测试失败并指明文件
        py_compile.compile(str(script), doraise=True)


def test_corpus_fixtures_all_tracked() -> None:
    """corpora/ 下每个磁盘文件必须被 git 跟踪（阶段 08 CI 教训回归）。

    背景：仓库 .gitignore 的 `.env` 规则曾把 5 个语料夹具排除在仓库外——
    本地测试靠磁盘残留文件通过，CI 干净 checkout 缺文件导致
    CLAUDE_ENV_READABLE 端到端红线测试失败。本测试确保这类缺失
    在本地 pytest 阶段即被发现。
    """
    tracked = subprocess.run(
        ["git", "ls-files", "corpora"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    ).stdout.splitlines()
    tracked_set = set(tracked)
    on_disk = {
        p.relative_to(REPO_ROOT).as_posix()
        for p in (REPO_ROOT / "corpora").rglob("*")
        if p.is_file()
    }
    missing = sorted(on_disk - tracked_set)
    assert not missing, (
        "corpus fixture files exist on disk but are NOT tracked by git "
        f"(CI clean checkout would miss them): {missing}"
    )
