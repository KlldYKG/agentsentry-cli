"""AI-config audit detectors (stage 05).

Four tool families (Claude Code / Codex / Cursor / generic MCP), 28 rules.
Evidence chain: every rule's ``reference`` is an official URL verified on
2026-12-09 (U1-U6 re-verification recorded in docs/00-research.md §7) or a
rule-plan section for rule-specific conservative designs. Statuses follow
docs/rule-plan.md; CONSERVATIVE_ASSUMPTION rules stay at/below medium.

Cross-file rules (CLAUDE_ENV_READABLE, *_COMMITTED family) read files only
within the scan root (nearest-.gitignore walk-up, sibling .env existence) —
offline, read-only, no Git history (docs/contracts.md §2 stage-05 revision).

mcpServers-JSON rules parse the file first: unparseable JSON produces no
finding (corpus edge case: malformed config must not yield fabricated
findings; parse errors belong to user tooling, not security verdicts).

v0.2 revisions (docs/roadmap-v0.2.md): RM-4 — Codex table-bound keys
(network_access, writable_roots) are judged structurally via stdlib tomllib
with a conservative line-level fallback on parse failure; RM-5 — cross-line
structure patterns (multi-line JSON arrays) are matched against the full
text with offset→(line, column) mapping.

All findings carry evidence=<redacted> by model default; matched values are
never copied into messages or warnings.
"""

from __future__ import annotations

import bisect
import json
import re
import tomllib
from pathlib import Path, PurePosixPath

from agentsentry.engine.registry import DetectorSpec
from agentsentry.engine.scanner import FileContext
from agentsentry.models import Finding

RULE_VERSION = "2"

REF_U1 = "https://code.claude.com/docs/en/mcp"
REF_U1_PERM = "https://code.claude.com/docs/en/permissions"
REF_SETTINGS = "https://docs.claude.com/zh-CN/docs/claude-code/settings"
REF_HOOKS = "https://docs.claude.com/zh-TW/docs/claude-code/hooks-guide"
REF_CODEX_SEC = "https://developers.openai.com/codex/agent-approvals-security"
REF_CODEX_CFG = "https://developers.openai.com/codex/config-file/config-basic"
REF_CURSOR_MCP = "https://docs.cursor.com/en/context/model-context-protocol"
REF_MCP_SPEC = "https://modelcontextprotocol.io/specification/2025-06-18"
REF_PLAN = "docs/rule-plan.md"

REM_MCP_URL_HTTPS = "改用 https，并核实服务器来源与证书"
REM_ENV_INTERP = "改用 ${env:VAR} 插值传入凭据；若该值已泄露，撤销并轮换"
REM_GITIGNORE = "将该文件加入 .gitignore；确认内容未进入版本历史"


# ---------------------------------------------------------------- helpers

def _mcp_json_scope(rel_path: str) -> bool:
    """Files whose JSON shape is the mcpServers convention."""
    name = PurePosixPath(rel_path).name
    return name in (".mcp.json", "mcp.json", "mcp_config.json")


def _cursor_scope(rel_path: str) -> bool:
    parts = PurePosixPath(rel_path).parts
    return ".cursor" in parts[:-1] and rel_path.endswith(".json")


def _codex_toml_scope(rel_path: str) -> bool:
    parts = PurePosixPath(rel_path).parts
    return ".codex" in parts[:-1] and rel_path.endswith("config.toml")


def _claude_settings_scope(rel_path: str) -> bool:
    parts = PurePosixPath(rel_path).parts
    return ".claude" in parts[:-1] and rel_path.endswith(".json")


def _claude_mcp_json_scope(rel_path: str) -> bool:
    return PurePosixPath(rel_path).name == ".mcp.json"


def _parse_json_or_none(ctx: FileContext):
    try:
        return json.loads(ctx.text)
    except (json.JSONDecodeError, ValueError):
        return None


def _finding(rule_id: str, category: str, tool: str, severity: str, message: str,
             remediation: str, ctx: FileContext, lineno: int, col: int) -> Finding:
    return Finding(
        rule_id=rule_id,
        category=category,
        tool=tool,
        severity=severity,
        message=message,
        path=ctx.rel_path,
        remediation=remediation,
        line=lineno,
        column=col,
    )


def _line_based(rule_id, category, tool, severity, message, remediation,
                scope_fn, regex, exclude_fn=None, require_fn=None):
    """Shared line scanner: scope gate -> optional guards -> per-match finding."""
    compiled = re.compile(regex)

    def detect(ctx: FileContext):
        if not scope_fn(ctx.rel_path):
            return []
        if require_fn is not None and not require_fn(ctx):
            return []
        findings: list[Finding] = []
        for lineno, line in enumerate(ctx.text.splitlines(), start=1):
            for match in compiled.finditer(line):
                if exclude_fn is not None and exclude_fn(match, line):
                    continue
                findings.append(
                    _finding(rule_id, category, tool, severity, message,
                             remediation, ctx, lineno, match.start() + 1)
                )
        return findings

    return detect


def _spec(rule_id, category, tool, severity, status, detect) -> DetectorSpec:
    return DetectorSpec(
        rule_id=rule_id,
        category=category,
        tool=tool,
        severity=severity,
        verification_status=status,
        detect=detect,
    )


# ------------------------------------------- shared semantic value checks

_CRED_KEY_RE = re.compile(
    r"(?i)\"([^\"]*(?:token|api[_-]?key|secret|password|credential)[^\"]*)\"\s*:\s*\"([^\"]*)\""
)
_PLACEHOLDER_WORDS = ("example", "sample", "placeholder", "changeme", "todo", "xxxx", "your", "fake")


def _cred_value_excluded(value: str) -> bool:
    v = value.strip()
    if len(v) < 8 or any(c.isspace() for c in v):
        return True
    if v.startswith(("${", "<", "{{", "-----")):
        return True
    lowered = v.lower()
    return any(word in lowered for word in _PLACEHOLDER_WORDS)


def _mcp_env_secret_detect(ctx: FileContext, rule_id: str, tool: str):
    """env/auth credential literals inside mcpServers-JSON files (cursor: high)."""
    return _mcp_env_secret_detect_value(ctx, rule_id, tool, "high")


def _mcp_env_secret_detect_value(ctx: FileContext, rule_id: str, tool: str, severity: str):
    if not _mcp_json_scope(ctx.rel_path) and not _cursor_scope(ctx.rel_path):
        return []
    if _parse_json_or_none(ctx) is None:
        return []
    findings: list[Finding] = []
    for lineno, line in enumerate(ctx.text.splitlines(), start=1):
        for match in _CRED_KEY_RE.finditer(line):
            value = match.group(2)
            if _cred_value_excluded(value):
                continue
            findings.append(
                _finding(rule_id, "ai_config", tool, severity,
                         "mcpServers 配置中凭据样式键名为硬编码字面量（而非环境变量插值）",
                         REM_ENV_INTERP, ctx, lineno, match.start() + 1)
            )
    return findings


# ------------------------------------------------------- shared URL rules

# JSON:  "url": "http://..."   TOML: url = "http://..."
_URL_HTTP_JSON = re.compile(r"\"url\"\s*:\s*\"(http://[^\"\s]+)\"")
_URL_HTTP_TOML = re.compile(r"\burl\s*=\s*\"(http://[^\"\s]+)\"")
_URL_REMOTE_JSON = re.compile(
    r"\"url\"\s*:\s*\"https?://(?!localhost|127\.0\.0\.1|\[::1|0\.0\.0\.0)[^\"\s]+\""
)


# RM-5 (docs/roadmap-v0.2.md): structure rules whose pattern can span
# multiple lines (multi-line JSON arrays) must be matched against the full
# text, not line-by-line; offsets are mapped back to (line, column) so that
# minified single-line JSON keeps member-precise positions and pretty-printed
# multi-line arrays are no longer missed.
def _offset_to_line_col(text: str, offset: int) -> tuple[int, int]:
    starts = [0]
    for idx, ch in enumerate(text):
        if ch == "\n":
            starts.append(idx + 1)
    row = bisect.bisect_right(starts, offset) - 1
    return row + 1, offset - starts[row] + 1


def _fulltext_based(rule_id, category, tool, severity, message, remediation,
                    scope_fn, regex, require_fn=None):
    """Full-text scanner for cross-line structure patterns (position-mapped)."""
    compiled = re.compile(regex)

    def detect(ctx: FileContext):
        if not scope_fn(ctx.rel_path):
            return []
        if require_fn is not None and not require_fn(ctx):
            return []
        return [
            _finding(rule_id, category, tool, severity, message, remediation,
                     ctx, *_offset_to_line_col(ctx.text, match.start()))
            for match in compiled.finditer(ctx.text)
        ]

    return detect


# ------------------------------------------------------- Claude Code rules

_CLAUDE_RULES = [
    _spec(
        "CLAUDE_BYPASS_PERMISSIONS_MODE", "ai_config", "claude_code", "high", "VERIFIED",
        _line_based(
            "CLAUDE_BYPASS_PERMISSIONS_MODE", "ai_config", "claude_code", "high",
            "Claude Code settings 启用 bypassPermissions 免审批模式",
            "改用 default 模式；对高危工具使用 deny/ask 规则",
            _claude_settings_scope,
            re.compile(r"\"defaultMode\"\s*:\s*\"bypassPermissions\""),
        ),
    ),
    _spec(
        "CLAUDE_OVERBROAD_BASH_ALLOW", "ai_config", "claude_code", "high", "VERIFIED",
        _line_based(
            "CLAUDE_OVERBROAD_BASH_ALLOW", "ai_config", "claude_code", "high",
            "permissions.allow 含裸 Bash / 全通配规则（任意 shell 白名单）",
            "收窄为具体命令模式，如 Bash(npm run lint)",
            _claude_settings_scope,
            re.compile(r"\"Bash(?:\(\*\))?\""),
        ),
    ),
    _spec(
        "CLAUDE_HOOK_AUTO_APPROVE", "ai_config", "claude_code", "medium", "VERIFIED",
        _line_based(
            "CLAUDE_HOOK_AUTO_APPROVE", "ai_config", "claude_code", "medium",
            "hooks 配置自动批准工具调用（permissionDecision/behavior = allow）",
            "限制 matcher 范围；保留 deny 规则优先；自动批准仅用于低危工具",
            _claude_settings_scope,
            re.compile(
                r"\"?permissionDecision\"?\s*:\s*\"allow\"|\"behavior\"\s*:\s*\"allow\""
            ),
        ),
    ),
    _spec(
        "CLAUDE_ALLOW_ALL_MCP_TOOLS", "ai_config", "claude_code", "medium", "VERIFIED",
        _line_based(
            "CLAUDE_ALLOW_ALL_MCP_TOOLS", "ai_config", "claude_code", "medium",
            "allow 规则通配放行全部 MCP 工具（mcp__* 或服务器级通配）",
            "按工具粒度授权，如 mcp__server__tool",
            _claude_settings_scope,
            re.compile(r"\"mcp__(?:[A-Za-z0-9_-]+\.)?\*\"|\"mcp__\*\"|\"mcp__[A-Za-z0-9_-]+__\*\""),
        ),
    ),
    _spec(
        "CLAUDE_MCP_JSON_PLAINTEXT_URL", "ai_config", "claude_code", "low", "VERIFIED",
        _line_based(
            "CLAUDE_MCP_JSON_PLAINTEXT_URL", "ai_config", "claude_code", "low",
            "Claude Code .mcp.json 远程 url 为明文 http（可被截获）",
            REM_MCP_URL_HTTPS, _claude_mcp_json_scope, _URL_HTTP_JSON,
            require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
        ),
    ),
]


def _deny_covers_env(text: str) -> bool:
    return bool(re.search(r"\"Read\(0?\.?/?\.env", text))


def _claude_env_readable_detect(ctx: FileContext) -> list:
    if not _claude_settings_scope(ctx.rel_path):
        return []
    if _parse_json_or_none(ctx) is None:
        return []
    if _deny_covers_env(ctx.text):
        return []
    # Cross-file (read-only, within scan root): a .env* file must exist in
    # the same directory subtree as this settings file.
    root = Path(ctx.root)
    file_path = root / ctx.rel_path
    directory = file_path.parent
    rel_dir = PurePosixPath(ctx.rel_path).parent
    probe = directory
    for _ in range(len(rel_dir.parts) + 1):
        try:
            if any(p.name.startswith(".env") for p in probe.iterdir() if p.is_file()):
                return [
                    _finding(
                        "CLAUDE_ENV_READABLE", "ai_config", "claude_code", "low",
                        "工作区存在 .env 文件而 settings 未配置 Read(./.env*) deny（官方示例写法）",
                        "在 permissions.deny 中加入 \"Read(./.env)\" 与 \"Read(./.env.*)\"",
                        ctx, 1, 1,
                    )
                ]
        except OSError:
            return []
        if probe == root:
            break
        probe = probe.parent
    return []


_CLAUDE_RULES.append(_spec(
    "CLAUDE_ENV_READABLE", "ai_config", "claude_code", "low", "VERIFIED",
    _claude_env_readable_detect,
))


def _nearest_gitignore_ignores(ctx: FileContext) -> bool:
    """Walk from the file's directory up to the scan root, honouring the
    nearest .gitignore that matches this file (read-only, within root).

    Matching is done against the path relative to each .gitignore's own
    directory (gitignore semantics), not the scan-root-relative path.
    """
    try:
        import pathspec
    except ImportError:  # pragma: no cover
        return False
    root = Path(ctx.root)
    file_path = root / ctx.rel_path
    rel = PurePosixPath(ctx.rel_path)
    probe = file_path.parent
    for _ in range(len(rel.parts)):
        gi = probe / ".gitignore"
        if gi.is_file():
            try:
                spec = pathspec.GitIgnoreSpec.from_lines(
                    gi.read_text(encoding="utf-8", errors="replace").splitlines()
                )
            except OSError:
                return False
            try:
                rel_to_gi = (root / ctx.rel_path).relative_to(probe).as_posix()
            except ValueError:
                rel_to_gi = ctx.rel_path
            if spec.match_file(rel_to_gi):
                return True
            # gitignore semantics: deeper .gitignore files govern first; a
            # non-matching nearer file still allows coverage by an ancestor.
        if probe == root:
            break
        probe = probe.parent
    return False


def _has_live_credential_literal(text: str) -> bool:
    """True when text contains a credential-style key with a literal value
    that is not an interpolation/placeholder (used by *_COMMITTED rules)."""
    for match in _CRED_KEY_RE.finditer(text):
        if not _cred_value_excluded(match.group(2)):
            return True
    return False


def _claude_local_committed_detect(ctx: FileContext) -> list:
    if not PurePosixPath(ctx.rel_path).as_posix().endswith(".claude/settings.local.json"):
        return []
    if _nearest_gitignore_ignores(ctx):
        return []
    return [
        _finding(
            "CLAUDE_SETTINGS_LOCAL_COMMITTED", "ai_config", "claude_code", "medium",
            ".claude/settings.local.json 未被 .gitignore 覆盖（官方定义为本地不入库文件）",
            "在 .gitignore 中加入 .claude/settings.local.json",
            ctx, 1, 1,
        )
    ]


_CLAUDE_RULES.append(_spec(
    "CLAUDE_SETTINGS_LOCAL_COMMITTED", "ai_config", "claude_code", "medium",
    "CONSERVATIVE_ASSUMPTION", _claude_local_committed_detect,
))


# ------------------------------------------------------------- Codex rules

# RM-4 (docs/roadmap-v0.2.md): keys that are semantically bound to the
# [sandbox_workspace_write] table (network_access, writable_roots) are judged
# structurally via the stdlib tomllib parser when the file parses; a failed
# parse falls back to the line-level scan (conservative: prefer over-reporting
# to missing). Keys whose semantics are not table-bound keep line-level
# matching (documented in docs/rules/ai-configs.md).

def _section_key_pos(text: str, section: str | None, key_line_re: str):
    """Locate (line, col) of the first key match inside the given TOML table.

    ``section=None`` means the top-level region (before the first table
    header). Returns None when not found.
    """
    key_compiled = re.compile(key_line_re)
    header_re = re.compile(r"\s*\[([^\]]+)\]")
    lines = text.splitlines()
    in_section = section is None
    for idx, line in enumerate(lines):
        header = header_re.match(line)
        if header:
            in_section = header.group(1).strip() == section
            continue
        if in_section:
            match = key_compiled.search(line)
            if match:
                return idx + 1, match.start() + 1
    return None


def _codex_structural(section, semantic_fn, key_line_re, message, remediation,
                      rule_id, severity, base_detect):
    """Structural judge with conservative line-level fallback.

    Parse OK  -> flag only when semantic_fn(data) holds for the exact table
                 (fixes false positives from the same key in unrelated tables);
                 the finding position points at the key inside that table.
    Parse fail -> run base_detect (line-level), preserving the
                 prefer-over-reporting discipline.
    """
    def detect(ctx: FileContext):
        if not _codex_toml_scope(ctx.rel_path):
            return []
        try:
            data = tomllib.loads(ctx.text)
        except tomllib.TOMLDecodeError:
            return base_detect(ctx)
        if not semantic_fn(data):
            return []
        pos = _section_key_pos(ctx.text, section, key_line_re)
        line, col = pos if pos is not None else (1, 1)
        return [_finding(rule_id, "ai_config", "codex", severity, message,
                         remediation, ctx, line, col)]

    return detect


def _network_access_semantics(data) -> bool:
    return data.get("sandbox_workspace_write", {}).get("network_access") is True


def _writable_roots_semantics(data) -> bool:
    # Exact-match discipline inherited from the v0.1.0 line-level regex:
    # only the literal filesystem root "/" or home "~" is flagged; official
    # example paths like "~/development" must not trigger.
    roots = data.get("sandbox_workspace_write", {}).get("writable_roots") or []
    return any(item in ("/", "~") for item in roots if isinstance(item, str))


_CODEX_RULES = [
    _spec(
        "CODEX_BYPASS_APPROVALS_SANDBOX", "ai_config", "codex", "critical", "VERIFIED",
        _line_based(
            "CODEX_BYPASS_APPROVALS_SANDBOX", "ai_config", "codex", "critical",
            "codex 调用使用 --dangerously-bypass-approvals-and-sandbox / --yolo（官方明示不推荐）",
            "移除该 flag；使用 read-only 或 workspace-write 沙盒",
            lambda p: True,
            re.compile(r"\bcodex\b[^#\n]*(--dangerously-bypass-approvals-and-sandbox|--yolo\b)"),
        ),
    ),
    _spec(
        "CODEX_APPROVAL_POLICY_NEVER", "ai_config", "codex", "high", "VERIFIED",
        _line_based(
            "CODEX_APPROVAL_POLICY_NEVER", "ai_config", "codex", "high",
            "approval_policy 设为 never（无需审批即执行升级操作）",
            "改用 on-request",
            _codex_toml_scope,
            re.compile(r"\bapproval_policy\s*=\s*\"never\""),
        ),
    ),
    _spec(
        "CODEX_APPROVAL_POLICY_UNTRUSTED", "ai_config", "codex", "low", "VERIFIED",
        _line_based(
            "CODEX_APPROVAL_POLICY_UNTRUSTED", "ai_config", "codex", "low",
            "approval_policy = \"untrusted\" 已被官方停用，可能导致客户端无法启动",
            "按官方迁移指引改为 sandbox_mode = \"read-only\" + approval_policy = \"on-request\"",
            _codex_toml_scope,
            re.compile(r"\bapproval_policy\s*=\s*\"untrusted\""),
        ),
    ),
    _spec(
        "CODEX_SANDBOX_FULL_ACCESS", "ai_config", "codex", "critical", "VERIFIED",
        _line_based(
            "CODEX_SANDBOX_FULL_ACCESS", "ai_config", "codex", "critical",
            "sandbox_mode 设为 danger-full-access（沙盒完全关闭）",
            "改用 read-only 或 workspace-write",
            _codex_toml_scope,
            re.compile(r"\bsandbox_mode\s*=\s*\"danger-full-access\""),
        ),
    ),
    _spec(
        "CODEX_NETWORK_ACCESS_OPEN", "ai_config", "codex", "high", "VERIFIED",
        _codex_structural(
            "sandbox_workspace_write", _network_access_semantics,
            r"\bnetwork_access\s*=\s*true\b",
            "[sandbox_workspace_write] 放开出站网络（network_access = true）",
            "保持默认关闭；确需网络时按域名白名单最小化",
            "CODEX_NETWORK_ACCESS_OPEN", "high",
            _line_based(
                "CODEX_NETWORK_ACCESS_OPEN", "ai_config", "codex", "high",
                "[sandbox_workspace_write] 放开出站网络（network_access = true）",
                "保持默认关闭；确需网络时按域名白名单最小化",
                _codex_toml_scope,
                re.compile(r"\bnetwork_access\s*=\s*true\b"),
            ),
        ),
    ),
    _spec(
        "CODEX_BROAD_WRITABLE_ROOTS", "ai_config", "codex", "medium", "CONSERVATIVE_ASSUMPTION",
        _codex_structural(
            "sandbox_workspace_write", _writable_roots_semantics,
            r"\bwritable_roots\s*=",
            "writable_roots 含家目录或文件系统根（过宽可写范围）",
            "收窄到具体项目目录（官方示例：~/development）",
            "CODEX_BROAD_WRITABLE_ROOTS", "medium",
            _line_based(
                "CODEX_BROAD_WRITABLE_ROOTS", "ai_config", "codex", "medium",
                "writable_roots 含家目录或文件系统根（过宽可写范围）",
                "收窄到具体项目目录（官方示例：~/development）",
                _codex_toml_scope,
                re.compile(r"\bwritable_roots\s*=\s*\[[^\]]*\"(?:/|~)\""),
            ),
        ),
    ),
    _spec(
        "CODEX_AUTO_APPROVAL_REVIEWER", "ai_config", "codex", "low", "CONSERVATIVE_ASSUMPTION",
        _line_based(
            "CODEX_AUTO_APPROVAL_REVIEWER", "ai_config", "codex", "low",
            "approvals_reviewer = \"auto_review\"（自动批准子代理）",
            "了解其行为后按需关闭，保留人工审阅",
            _codex_toml_scope,
            re.compile(r"\bapprovals_reviewer\s*=\s*\"auto_review\""),
        ),
    ),
    _spec(
        "CODEX_MCP_PLAINTEXT_URL", "ai_config", "codex", "low", "VERIFIED",
        _line_based(
            "CODEX_MCP_PLAINTEXT_URL", "ai_config", "codex", "low",
            "Codex [mcp_servers.*] 远程 url 为明文 http（可被截获）",
            REM_MCP_URL_HTTPS, _codex_toml_scope, _URL_HTTP_TOML,
        ),
    ),
]


# ------------------------------------------------------------- Cursor rules

_CURSOR_HEADER_SECRET = re.compile(
    r"(?i)\"authorization\"\s*:\s*\"Bearer\s+(?!\$\{)[^\"]*\""
)
_CURSOR_CLIENT_SECRET = re.compile(
    r"\"CLIENT_SECRET\"\s*:\s*\"(?!\$\{)([^\"']+)\""
)


def _cursor_header_detect(ctx: FileContext) -> list:
    if not _cursor_scope(ctx.rel_path):
        return []
    if _parse_json_or_none(ctx) is None:
        return []
    findings: list[Finding] = []
    for lineno, line in enumerate(ctx.text.splitlines(), start=1):
        for match in _CURSOR_HEADER_SECRET.finditer(line):
            findings.append(
                _finding(
                    "CURSOR_MCP_HEADER_SECRET", "ai_config", "cursor", "high",
                    "Cursor mcp.json headers 中硬编码 Bearer 凭据",
                    REM_ENV_INTERP, ctx, lineno, match.start() + 1,
                )
            )
    return findings


def _cursor_oauth_detect(ctx: FileContext) -> list:
    if not _cursor_scope(ctx.rel_path):
        return []
    if _parse_json_or_none(ctx) is None:
        return []
    findings: list[Finding] = []
    for lineno, line in enumerate(ctx.text.splitlines(), start=1):
        for match in _CURSOR_CLIENT_SECRET.finditer(line):
            value = match.group(1)
            if _cred_value_excluded(value):
                continue
            findings.append(
                _finding(
                    "CURSOR_MCP_OAUTH_CLIENT_SECRET", "ai_config", "cursor", "high",
                    "Cursor mcp.json auth.CLIENT_SECRET 为硬编码字面量（官方推荐 ${env:} 插值）",
                    REM_ENV_INTERP, ctx, lineno, match.start() + 1,
                )
            )
    return findings


def _cursor_env_secret_detect(ctx: FileContext) -> list:
    if not _cursor_scope(ctx.rel_path):
        return []
    return _mcp_env_secret_detect(ctx, "CURSOR_MCP_ENV_SECRET", "cursor")


def _cursor_committed_detect(ctx: FileContext) -> list:
    if not PurePosixPath(ctx.rel_path).as_posix().endswith(".cursor/mcp.json"):
        return []
    if _nearest_gitignore_ignores(ctx):
        return []
    if not _has_live_credential_literal(ctx.text):
        return []
    return [
        _finding(
            "CURSOR_MCP_JSON_COMMITTED", "ai_config", "cursor", "medium",
            ".cursor/mcp.json 含凭据样式值且未被 .gitignore 覆盖（可能进入版本控制）",
            REM_GITIGNORE, ctx, 1, 1,
        )
    ]


_CURSOR_RULES = [
    _spec("CURSOR_MCP_HEADER_SECRET", "ai_config", "cursor", "high", "VERIFIED",
          _cursor_header_detect),
    _spec("CURSOR_MCP_OAUTH_CLIENT_SECRET", "ai_config", "cursor", "high", "VERIFIED",
          _cursor_oauth_detect),
    _spec("CURSOR_MCP_ENV_SECRET", "ai_config", "cursor", "high", "VERIFIED",
          _cursor_env_secret_detect),
    _spec("CURSOR_MCP_PLAINTEXT_URL", "ai_config", "cursor", "medium", "VERIFIED",
          _line_based(
              "CURSOR_MCP_PLAINTEXT_URL", "ai_config", "cursor", "medium",
              "Cursor mcp.json 远程 url 为明文 http（可被截获）",
              REM_MCP_URL_HTTPS, _cursor_scope, _URL_HTTP_JSON,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
    _spec("CURSOR_MCP_UNTRUSTED_REMOTE", "ai_config", "cursor", "low", "VERIFIED",
          _line_based(
              "CURSOR_MCP_UNTRUSTED_REMOTE", "ai_config", "cursor", "low",
              "Cursor mcp.json 指向非本地端点（官方安全建议：核实来源）",
              "确认服务器来源与代码后再启用",
              _cursor_scope, _URL_REMOTE_JSON,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
    _spec("CURSOR_MCP_JSON_COMMITTED", "ai_config", "cursor", "medium",
          "CONSERVATIVE_ASSUMPTION", _cursor_committed_detect),
]


# --------------------------------------------------------- generic MCP rules

_MCP_COMMAND_RE = re.compile(
    r"\"command\"\s*:\s*\"(?:npx|uvx|pnpm(?:\s+dlx)?|bunx)\b"
)
_MCP_FS_ROOT_RE = re.compile(
    r"\"args\"\s*:\s*\[[^\]]*[,[]\s*\"(?:/|~)\"\s*[\],]"
)
_MCP_ENVFILE_RE = re.compile(r"\"envFile\"\s*:\s*\"[^\"]*\.env\"")


def _mcp_env_hardcoded_detect(ctx: FileContext) -> list:
    return _mcp_env_secret_detect_value(ctx, "MCP_ENV_HARDCODED_SECRET", "mcp", "medium")


def _mcp_committed_detect(ctx: FileContext) -> list:
    if PurePosixPath(ctx.rel_path).name not in (".mcp.json", "mcp.json"):
        return []
    if _nearest_gitignore_ignores(ctx):
        return []
    if not _has_live_credential_literal(ctx.text):
        return []
    return [
        _finding(
            "MCP_FILE_WITH_SECRETS_COMMITTED", "ai_config", "mcp", "medium",
            "mcpServers JSON 含凭据样式值且未被 .gitignore 覆盖（可能进入版本控制）",
            REM_GITIGNORE, ctx, 1, 1,
        )
    ]


_MCP_RULES = [
    _spec("MCP_ENV_HARDCODED_SECRET", "ai_config", "mcp", "medium",
          "CONSERVATIVE_ASSUMPTION", _mcp_env_hardcoded_detect),
    _spec("MCP_PLAINTEXT_URL", "ai_config", "mcp", "medium", "CONSERVATIVE_ASSUMPTION",
          _line_based(
              "MCP_PLAINTEXT_URL", "ai_config", "mcp", "medium",
              "mcpServers 配置远程 url 为明文 http（可被截获）",
              REM_MCP_URL_HTTPS, _mcp_json_scope, _URL_HTTP_JSON,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
    _spec("MCP_UNTRUSTED_REMOTE_HOST", "ai_config", "mcp", "info", "VERIFIED",
          _line_based(
              "MCP_UNTRUSTED_REMOTE_HOST", "ai_config", "mcp", "info",
              "mcpServers 配置指向非本地端点（规范安全原则：确认来源）",
              "验证服务器来源与代码；工具描述不可信，调用应经用户同意",
              _mcp_json_scope, _URL_REMOTE_JSON,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
    _spec("MCP_COMMAND_UNVERIFIED_SOURCE", "ai_config", "mcp", "low",
          "CONSERVATIVE_ASSUMPTION",
          _line_based(
              "MCP_COMMAND_UNVERIFIED_SOURCE", "ai_config", "mcp", "low",
              "command 为 npx/uvx 等按需拉取任意包执行（来源未验证）",
              "改用本地固定路径或锁定版本的可执行文件",
              _mcp_json_scope, _MCP_COMMAND_RE,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
    _spec("MCP_FS_ROOT_OVERBROAD", "ai_config", "mcp", "medium", "CONSERVATIVE_ASSUMPTION",
          _fulltext_based(
              "MCP_FS_ROOT_OVERBROAD", "ai_config", "mcp", "medium",
              "args 将文件系统根/家目录整体授予（过宽访问范围）",
              "收窄到显式项目子目录",
              _mcp_json_scope, _MCP_FS_ROOT_RE,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
    _spec("MCP_FILE_WITH_SECRETS_COMMITTED", "ai_config", "mcp", "medium",
          "CONSERVATIVE_ASSUMPTION", _mcp_committed_detect),
    _spec("MCP_ENVFILE_REFERENCE", "ai_config", "mcp", "info", "CONSERVATIVE_ASSUMPTION",
          _line_based(
              "MCP_ENVFILE_REFERENCE", "ai_config", "mcp", "info",
              "envFile 指向 .env（需确认该文件不入版本控制）",
              "确认 envFile 目标文件已 gitignore；凭据经环境变量注入",
              _mcp_json_scope, _MCP_ENVFILE_RE,
              require_fn=lambda ctx: _parse_json_or_none(ctx) is not None,
          )),
]


# ------------------------------------------------------------- registry glue

_ALL_RULES = _CLAUDE_RULES + _CODEX_RULES + _CURSOR_RULES + _MCP_RULES


def register_all(registry) -> None:
    """Register all AI-config rules (stage 05)."""
    for spec in _ALL_RULES:
        registry.register(spec)


# RM-4/RM-5 (docs/roadmap-v0.2.md) revised rules: evidence chain re-verified
# 2026-12-14, rule version bumped to "3".
RULES_REVISED_2026_12_14 = frozenset({
    "CODEX_NETWORK_ACCESS_OPEN",
    "CODEX_BROAD_WRITABLE_ROOTS",
    "MCP_FS_ROOT_OVERBROAD",
})


def evidence_table() -> list[dict]:
    """Machine-readable evidence chain (rule_id -> official reference)."""
    refs = {
        "CLAUDE_BYPASS_PERMISSIONS_MODE": REF_U1_PERM,
        "CLAUDE_OVERBROAD_BASH_ALLOW": REF_SETTINGS,
        "CLAUDE_HOOK_AUTO_APPROVE": REF_HOOKS,
        "CLAUDE_ALLOW_ALL_MCP_TOOLS": REF_U1_PERM,
        "CLAUDE_ENV_READABLE": REF_SETTINGS,
        "CLAUDE_SETTINGS_LOCAL_COMMITTED": REF_SETTINGS,
        "CLAUDE_MCP_JSON_PLAINTEXT_URL": REF_U1,
        "CODEX_BYPASS_APPROVALS_SANDBOX": REF_CODEX_SEC,
        "CODEX_APPROVAL_POLICY_NEVER": REF_CODEX_SEC,
        "CODEX_APPROVAL_POLICY_UNTRUSTED": REF_CODEX_SEC,
        "CODEX_SANDBOX_FULL_ACCESS": REF_CODEX_SEC,
        "CODEX_NETWORK_ACCESS_OPEN": REF_CODEX_SEC,
        "CODEX_BROAD_WRITABLE_ROOTS": REF_CODEX_SEC,
        "CODEX_AUTO_APPROVAL_REVIEWER": REF_CODEX_SEC,
        "CODEX_MCP_PLAINTEXT_URL": REF_CODEX_CFG,
        "CURSOR_MCP_HEADER_SECRET": REF_CURSOR_MCP,
        "CURSOR_MCP_OAUTH_CLIENT_SECRET": REF_CURSOR_MCP,
        "CURSOR_MCP_ENV_SECRET": REF_CURSOR_MCP,
        "CURSOR_MCP_PLAINTEXT_URL": REF_CURSOR_MCP,
        "CURSOR_MCP_UNTRUSTED_REMOTE": REF_CURSOR_MCP,
        "CURSOR_MCP_JSON_COMMITTED": REF_CURSOR_MCP,
        "MCP_ENV_HARDCODED_SECRET": REF_MCP_SPEC,
        "MCP_PLAINTEXT_URL": REF_MCP_SPEC,
        "MCP_UNTRUSTED_REMOTE_HOST": REF_MCP_SPEC,
        "MCP_COMMAND_UNVERIFIED_SOURCE": REF_MCP_SPEC,
        "MCP_FS_ROOT_OVERBROAD": REF_MCP_SPEC,
        "MCP_FILE_WITH_SECRETS_COMMITTED": REF_CURSOR_MCP,
        "MCP_ENVFILE_REFERENCE": REF_CURSOR_MCP,
    }
    statuses = {spec.rule_id: spec.verification_status for spec in _ALL_RULES}
    return [
        {
            "rule_id": rule_id,
            "source_url": url,
            "verified_at": "2026-12-14" if rule_id in RULES_REVISED_2026_12_14 else "2026-12-09",
            "verification_status": statuses.get(rule_id, "UNKNOWN"),
            "version": "3" if rule_id in RULES_REVISED_2026_12_14 else RULE_VERSION,
        }
        for rule_id, url in refs.items()
    ]
