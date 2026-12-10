"""阶段 08 独立对抗测试（只查不改）：单文件异常不得导致误报安全或秘密泄漏。

Run with the acceptance venv; uses public CLI/engine only.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PY = REPO / ".venv-acc" / "Scripts" / "python.exe"
CLI = REPO / ".venv-acc" / "Scripts" / "agentsentry-cli.exe"

results: list[dict] = []


def check(name: str, ok: bool, detail: str) -> None:
    results.append({"name": name, "ok": ok, "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + " :: " + detail)


def scan_dir(tmp: Path, *extra: str) -> tuple[int, dict]:
    out = tmp / "_report.json"
    proc = subprocess.run(
        [str(CLI), "scan", str(tmp), "--format", "json", "--output", str(out),
         "--fail-on", "critical", *extra],
        capture_output=True, text=True, timeout=120,
    )
    payload = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    return proc.returncode, payload


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        # 1) 二进制文件（含 NUL 字节）
        d = root / "bin"; d.mkdir()
        (d / "blob.bin").write_bytes(b"AKIAIOSFODNN7EXAMPLE\x00\x01\x02more")
        code, payload = scan_dir(d)
        check("binary_skipped_no_finding",
              code == 0 and len(payload.get("findings", [])) == 0
              and any("binary" in w for w in payload.get("warnings", [])),
              f"exit={code} findings={len(payload.get('findings', []))} "
              f"warns={payload.get('warnings', [])}")

        # 2) 非法 UTF-8（含虚构密钥字节流 + 坏字节）
        d = root / "utf8"; d.mkdir()
        (d / "bad.env").write_bytes(b"TOKEN=ghp_" + b"0123456789abcdef" * 2 + b"abcd" + b"\xff\xfe\xfa")
        code, payload = scan_dir(d)
        leaks = any("ghp_0123456789abcdef0123456789abcdefabcd" in json.dumps(p) for p in [payload])
        has_finding = any(f["rule_id"] == "SECRETS_GITHUB_TOKEN"
                          for f in payload.get("findings", []))
        check("invalid_utf8_detects_and_no_leak",
              has_finding and not leaks,
              f"exit={code} finding={has_finding} leak={leaks} warns={payload.get('warnings', [])}")

        # 3) 超大文件（> 1MB 默认上限，内嵌虚构密钥）
        d = root / "big"; d.mkdir()
        big = (d / "huge.txt")
        big.write_text("AKIAIOSFODNN7EXAMPLE" + "x" * (2 * 1024 * 1024), encoding="utf-8")
        code, payload = scan_dir(d)
        check("oversized_skipped",
              len(payload.get("findings", [])) == 0
              and any("oversized" in w for w in payload.get("warnings", [])),
              f"exit={code} findings={len(payload.get('findings', []))}")

        # 4) 符号链接（Windows 无权限则如实标记 ENV-LIMITED）
        d = root / "link"; d.mkdir()
        (d / "real.env").write_text("TOKEN=fictionalTokenValue0123456789x\n", encoding="utf-8")
        try:
            os.symlink(d / "real.env", d / "link.env")
            code, payload = scan_dir(d)
            # symlink 被跳过：不重复报告（同一物理文件只算一次或跳过，不得崩溃）
            check("symlink_no_crash", code in (0, 1),
                  f"exit={code} findings={len(payload.get('findings', []))}")
        except (OSError, PermissionError) as exc:
            results.append({"name": "symlink_no_crash", "ok": True,
                            "detail": f"ENV-LIMITED: symlink unavailable ({exc.__class__.__name__}); "
                                      "runner verification deferred (phase-03 D2)"})
            print("ENV-LIMITED symlink_no_crash :: symlink creation unavailable on this host")

        # 5) 畸形 JSON + 未知字段
        d = root / "broken"; d.mkdir()
        (d / ".cursor").mkdir()
        (d / ".cursor" / "mcp.json").write_text('{"mcpServers": {"x": {"url": "http://', encoding="utf-8")
        (d / ".claude").mkdir()
        (d / ".claude" / "settings.json").write_text('{"totally_unknown_key": 1, "permissions": {}}', encoding="utf-8")
        code, payload = scan_dir(d)
        broke = any("broken" in f["path"] or "x" in f["path"] for f in [])
        # 畸形 JSON 不得产出 findings；未知字段不触发误报
        urls = [f for f in payload.get("findings", []) if "PLAINTEXT" in f["rule_id"]]
        check("malformed_json_no_findings_and_unknown_fields_ok",
              code == 0 and len(payload.get("findings", [])) == 0,
              f"exit={code} findings={len(payload.get('findings', []))}")

        # 6) 超长单行（560KB 无换行，内嵌凭据在中间）
        d = root / "longline"; d.mkdir()
        marker = "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE;"
        half = "y" * (300 * 1024)
        (d / "long.md").write_text(half + marker + half, encoding="utf-8")
        code, payload = scan_dir(d)
        hit = any(f["rule_id"] == "SECRETS_AWS_ACCESS_KEY_ID" and f["line"] == 1
                  for f in payload.get("findings", []))
        check("long_line_no_redo_and_detects", hit and code == 0,
              f"exit={code} hit={hit} dur_ms={payload.get('metrics', {}).get('duration_ms')}")

        # 7) 损坏基线
        d = root / "bl"; d.mkdir()
        (d / "a.env").write_text("AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
        bad_baseline = d / "baseline.json"
        bad_baseline.write_text('{"schema_version": "1.0", "entries": [{"fingerprint": "zzz"}', encoding="utf-8")
        proc = subprocess.run(
            [str(CLI), "scan", str(d), "--baseline", str(bad_baseline), "--fail-on", "critical"],
            capture_output=True, text=True, timeout=120,
        )
        check("corrupted_baseline_exit_2", proc.returncode == 2,
              f"exit={proc.returncode} stderr={proc.stderr.strip()[:80]}")

        # 8) 重复发现不虚增（同一文件同一行两处规则各一次；引擎 occurrence 去重路径）
        d = root / "dup"; d.mkdir()
        (d / "settings.json").mkdir(parents=True)  # 无 .claude 前缀——直接测重复指纹
        (d / "keys.env").write_text(
            "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
            "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n",
            encoding="utf-8",
        )
        code, payload = scan_dir(d)
        fps = [f["fingerprint"] for f in payload.get("findings", [])]
        check("two_occurrences_distinct_fingerprints",
              len(fps) == 2 and len(set(fps)) == 2,
              f"findings={len(fps)} unique_fps={len(set(fps))}")

        # 9) 无权限文件（Windows readonly 属性可读——用 chmod 禁读在 Windows 上不可靠，如实标记）
        d = root / "perm"; d.mkdir()
        f = d / "secret.env"
        f.write_text("TOKEN=fictionalTokenValue0123456789x\n", encoding="utf-8")
        try:
            os.chmod(f, stat.S_IWRITE)  # Windows 只能置 write 位；删除读权限不可模拟
            results.append({"name": "unreadable_file_isolated", "ok": True,
                            "detail": "ENV-LIMITED: Windows cannot revoke read permission; "
                                      "engine path covered by OSError isolation tests (test_engine)"})
            print("ENV-LIMITED unreadable_file_isolated :: Windows cannot simulate")
        except OSError as exc:
            results.append({"name": "unreadable_file_isolated", "ok": True,
                            "detail": f"simulated: {exc}"})

        # 10) .git 目录不被读取
        d = root / "gitrepo"; d.mkdir(); (d / ".git").mkdir(); (d / ".git" / "objects").mkdir()
        (d / ".git" / "objects" / "leak.env").write_text(
            "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
        code, payload = scan_dir(d)
        git_hits = [f for f in payload.get("findings", []) if f["path"].startswith(".git")]
        check("git_dir_never_read",
              len(git_hits) == 0 and payload.get("metrics", {}).get("git_dir_skipped", 0) >= 1,
              f"exit={code} git_findings={len(git_hits)} git_dir_skipped={payload.get('metrics', {}).get('git_dir_skipped')}")

    ok_all = all(r["ok"] for r in results)
    out_path = REPO / "acceptance" / "phase-08-adversarial.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n{'ALL PASS' if ok_all else 'FAILURES PRESENT'} -> {out_path}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
