"""Secret detector rules (stage 04).

Each rule is an independent registration unit with: rule_id, regex/logic,
severity, remediation, official reference (format evidence) and version.
All findings carry evidence=<redacted> by model default; matched values are
never copied into messages or warnings.

Format evidence: every rule's ``reference`` is an official documentation URL
verified on 2026-12-09 (see docs/rules/secrets.md for the evidence table).
Rules whose format depends on no client semantics are verification_status
NOT_APPLICABLE; the entropy fallback is CONSERVATIVE_ASSUMPTION (heuristic,
capped at medium per P0-1).
"""

from __future__ import annotations

import re

from agentsentry.engine.registry import DetectorSpec
from agentsentry.engine.scanner import FileContext
from agentsentry.models import Finding

RULE_VERSION = "1"

# ---------------------------------------------------------------- helpers

GENERIC_SCOPE_EXTS = frozenset({".md", ".txt", ".prompt", ".skill"})


def _in_generic_scope(rel_path: str) -> bool:
    """Generic rules only apply to AI configs, .env* and prompt/Skill files."""
    import posixpath

    name = posixpath.basename(rel_path)
    lowered = name.lower()
    if lowered.startswith(".env") or lowered.endswith(".env"):
        return True
    parts = rel_path.lower().split("/")
    if any(seg in (".claude", ".cursor", ".codex") for seg in parts):
        return True
    if name in (".mcp.json", "mcp.json"):
        return True
    _, ext = posixpath.splitext(lowered)
    return ext in GENERIC_SCOPE_EXTS


# Values that already match specific rule formats are out of scope for the
# generic fallbacks (they are fallbacks, not duplicates).
_KNOWN_PREFIXES = (
    "${", "<", "{{", "-----", "//",
    "sk-", "sk_", "sk-or", "pk_live", "pk_test", "rk_live", "rk_test",
    "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_",
    "glpat-", "glrt-", "xoxb-", "xoxp-", "xoxa-", "xapp-",
    "hf_", "AIza", "npm_", "pypi-", "SG.", "AKIA", "ASIA", "eyJ",
    "mongodb://", "mongodb+srv://", "postgres://", "postgresql://", "mysql://",
)
_PLACEHOLDER_WORDS = ("example", "sample", "placeholder", "changeme", "todo", "xxxx", "your")


def _value_is_excluded(value: str) -> bool:
    v = value.strip().strip("\"'")
    if not v:
        return True
    for prefix in _KNOWN_PREFIXES:
        if v.startswith(prefix):
            return True
    lowered = v.lower()
    for word in _PLACEHOLDER_WORDS:
        if word in lowered:
            return True
    return False


def _line_based(ctx: FileContext, regex: re.Pattern[str], rule_id: str, severity: str,
                message: str, remediation: str, scope: str = "all") -> list[Finding]:
    findings: list[Finding] = []
    for lineno, line in enumerate(ctx.text.splitlines(), start=1):
        if scope == "generic" and not _in_generic_scope(ctx.rel_path):
            break
        for match in regex.finditer(line):
            value = match.group(1) if match.groups() else match.group(0)
            if scope == "generic" and _value_is_excluded(value):
                continue
            findings.append(
                Finding(
                    rule_id=rule_id,
                    category="secret",
                    severity=severity,
                    message=message,
                    path=ctx.rel_path,
                    remediation=remediation,
                    line=lineno,
                    column=match.start() + 1,
                )
            )
    return findings


def _simple_rule(rule_id, severity, regex_src, message, remediation, reference,
                 scope="all", flags=0):
    regex = re.compile(regex_src, flags)

    def detect(ctx: FileContext, _re=regex, _id=rule_id, _sev=severity,
               _msg=message, _rem=remediation, _scope=scope):
        return _line_based(ctx, _re, _id, _sev, _msg, _rem, scope=_scope)

    return DetectorSpec(
        rule_id=rule_id,
        category="secret",
        tool="generic",
        severity=severity,
        verification_status="NOT_APPLICABLE",
        detect=detect,
    ), reference


# ---------------------------------------------------------------- rules

REMEDIATION_GENERIC = "撤销并轮换该凭据，改用环境变量注入或密钥管理器；检查该值是否已进入版本历史"

_SECRET_RULES = [
    # AWS (official: docs.aws.amazon.com IAM UserGuide / S3 MakingRequests —
    # access key ID 20 chars, AKIA... (long-term) or ASIA... (temporary
    # credentials via STS); secret access key 40 chars)
    _simple_rule(
        "SECRETS_AWS_ACCESS_KEY_ID", "high",
        r"\bA(?:KIA|SIA)[0-9A-Z]{16}\b",
        "检测到疑似 AWS 访问密钥 ID（长期 AKIA 或临时 ASIA 前缀）",
        REMEDIATION_GENERIC,
        "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html",
    ),
    (
        _simple_rule(
            "SECRETS_AWS_SECRET_ACCESS_KEY", "critical",
            r"(?i)\baws[_-]?secret[_-]?access[_-]?key\s*[=:]\s*[\"']?([A-Za-z0-9/+=]{40})[\"']?",
            "检测到疑似 AWS 秘密访问密钥赋值",
            REMEDIATION_GENERIC,
            "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html",
        )
    ),
    # GitHub (official: docs.github.com credential types — ghp_/gho_/ghu_/ghs_/ghr_,
    # github_pat_ + 22_59)
    _simple_rule(
        "SECRETS_GITHUB_TOKEN", "high",
        r"\bgh[pousr]_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9]{22}_[A-Za-z0-9]{59}\b",
        "检测到疑似 GitHub 访问令牌",
        REMEDIATION_GENERIC,
        "https://docs.github.com/organizations/managing-programmatic-access-to-your-organization/github-credential-types",
    ),
    # GitLab (official: docs.gitlab.com token overview — glpat-)
    _simple_rule(
        "SECRETS_GITLAB_PAT", "high",
        r"\bglpat-[A-Za-z0-9_-]{20,22}\b",
        "检测到疑似 GitLab 个人访问令牌",
        REMEDIATION_GENERIC,
        "https://docs.gitlab.com/security/tokens/",
    ),
    # Slack (official: docs.slack.dev/authentication/tokens — xoxb-/xapp-)
    _simple_rule(
        "SECRETS_SLACK_BOT_TOKEN", "high",
        r"\bxoxb-\d{8,13}-\d{8,13}-[A-Za-z0-9]{24}\b",
        "检测到疑似 Slack bot 令牌",
        REMEDIATION_GENERIC,
        "https://docs.slack.dev/authentication/tokens/",
    ),
    _simple_rule(
        "SECRETS_SLACK_APP_TOKEN", "high",
        r"\bxapp-\d+-[A-Za-z0-9]+-\d+-[A-Za-z0-9]{24}\b",
        "检测到疑似 Slack app 级令牌",
        REMEDIATION_GENERIC,
        "https://docs.slack.dev/authentication/tokens/",
    ),
    # OpenAI (official: platform.openai.com docs — sk-proj-/sk-)
    _simple_rule(
        "SECRETS_OPENAI_API_KEY", "high",
        r"\bsk-(?!ant-|or-)(?:proj-)?[A-Za-z0-9_-]{40,}\b",
        "检测到疑似 OpenAI API 密钥",
        REMEDIATION_GENERIC,
        "https://platform.openai.com/docs/api-reference/authentication",
    ),
    # Anthropic (official: docs.anthropic.com — sk-ant-)
    _simple_rule(
        "SECRETS_ANTHROPIC_API_KEY", "high",
        r"\bsk-ant-[A-Za-z0-9-]{30,}\b",
        "检测到疑似 Anthropic API 密钥",
        REMEDIATION_GENERIC,
        "https://docs.anthropic.com/en/api/getting-started",
    ),
    # Google (official: cloud.google.com — AIza + 35)
    _simple_rule(
        "SECRETS_GOOGLE_API_KEY", "high",
        r"\bAIza[0-9A-Za-z_-]{35}\b",
        "检测到疑似 Google API 密钥",
        REMEDIATION_GENERIC,
        "https://cloud.google.com/docs/authentication/api-keys",
    ),
    # Hugging Face (official: huggingface.co docs — hf_)
    _simple_rule(
        "SECRETS_HUGGINGFACE_TOKEN", "high",
        r"\bhf_[A-Za-z0-9]{34}\b",
        "检测到疑似 Hugging Face 令牌",
        REMEDIATION_GENERIC,
        "https://huggingface.co/docs/hub/security-tokens",
    ),
    # OpenRouter (official: openrouter.ai docs — sk-or-v1-)
    _simple_rule(
        "SECRETS_OPENROUTER_API_KEY", "high",
        r"\bsk-or-v1-[A-Za-z0-9]{60,64}\b",
        "检测到疑似 OpenRouter API 密钥",
        REMEDIATION_GENERIC,
        "https://openrouter.ai/docs#authentication",
    ),
    # Stripe (official: docs.stripe.com/keys — sk_live_/sk_test_)
    _simple_rule(
        "SECRETS_STRIPE_SECRET_KEY", "high",
        r"\bs[kr]_(?:live|test)_[A-Za-z0-9]{24,}\b",
        "检测到疑似 Stripe secret key",
        REMEDIATION_GENERIC,
        "https://docs.stripe.com/keys",
    ),
    # SendGrid (official: twilio sendgrid docs — SG. + 22 + . + 43)
    _simple_rule(
        "SECRETS_SENDGRID_API_KEY", "high",
        r"\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b",
        "检测到疑似 SendGrid API 密钥",
        REMEDIATION_GENERIC,
        "https://www.twilio.com/docs/sendgrid/ui/account-and-settings/api-keys",
    ),
    # Twilio API key (official: twilio docs — SK + 32 hex, with key-name context)
    _simple_rule(
        "SECRETS_TWILIO_API_KEY", "medium",
        r"(?i)\b(?:twilio[_-])?api[_-]?key\s*[=:]\s*[\"']?SK[A-Za-z0-9]{32}\b",
        "检测到疑似 Twilio API 密钥赋值（键名语义辅助）",
        REMEDIATION_GENERIC,
        "https://www.twilio.com/docs/iam/keys/api-key",
    ),
    # npm (official: docs.npmjs.com — npm_)
    _simple_rule(
        "SECRETS_NPM_TOKEN", "high",
        r"\bnpm_[A-Za-z0-9]{36}\b",
        "检测到疑似 npm 发布令牌",
        REMEDIATION_GENERIC,
        "https://docs.npmjs.com/about-access-tokens",
    ),
    # PyPI (official: pypi.org help — pypi-)
    _simple_rule(
        "SECRETS_PYPI_TOKEN", "high",
        r"\bpypi-[A-Za-z0-9_-]{40,}\b",
        "检测到疑似 PyPI 上传令牌",
        REMEDIATION_GENERIC,
        "https://pypi.org/help/#apitoken",
    ),
    # MongoDB (official: mongodb docs — connection string with credentials;
    # user:pass@host and user@host (no password) forms both reported)
    _simple_rule(
        "SECRETS_MONGODB_SRV_URI", "critical",
        r"\bmongodb(?:\+srv)?://(?:[^\s:@/]+:[^\s@]+|[^\s:@/]+)@[^\s\"']+",
        "检测到内嵌凭据的 MongoDB 连接串",
        REMEDIATION_GENERIC,
        "https://www.mongodb.com/docs/manual/reference/connection-string/",
    ),
    # PostgreSQL (official: postgresql.org libpq — connection URI,
    # postgresql://user[:password]@host)
    _simple_rule(
        "SECRETS_POSTGRES_URI", "critical",
        r"\bpostgres(?:ql)?://(?:[^\s:@/]+:[^\s@]+|[^\s:@/]+)@[^\s\"']+",
        "检测到内嵌凭据的 PostgreSQL 连接串",
        REMEDIATION_GENERIC,
        "https://www.postgresql.org/docs/current/libpq-connect.html",
    ),
    # MySQL (official: dev.mysql.com — URI format, mysql://user[:password]@host)
    _simple_rule(
        "SECRETS_MYSQL_URI", "critical",
        r"\bmysql://(?:[^\s:@/]+:[^\s@]+|[^\s:@/]+)@[^\s\"']+",
        "检测到内嵌凭据的 MySQL 连接串",
        REMEDIATION_GENERIC,
        "https://dev.mysql.com/doc/refman/8.0/en/connecting-using-uris.html",
    ),
    # Private key block (official: RFC 7468 — textual encodings of PKIX/PKCS;
    # report the header only, never the body)
    _simple_rule(
        "SECRETS_PRIVATE_KEY_BLOCK", "critical",
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
        "检测到私钥块头标识（只报告头部，不读取正文）",
        "确认该私钥是否已泄露；轮换密钥对并改用密钥管理器；不要将正文粘贴到 issue/日志中",
        "https://www.rfc-editor.org/rfc/rfc7468",
    ),
    # JWT (official: RFC 7519 — three dot-separated base64url segments)
    _simple_rule(
        "SECRETS_JWT", "high",
        r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{10,}\b",
        "检测到疑似 JWT（可能携带长期有效的会话/服务凭据）",
        "作废相关会话，缩短令牌有效期，避免长期静态 JWT",
        "https://www.rfc-editor.org/rfc/rfc7519",
    ),
    # Generic fallbacks (restricted scope: AI configs, .env*, prompt/Skill files)
    _simple_rule(
        "SECRETS_GENERIC_API_KEY", "high",
        r"(?i)\b(?:x[-_])?api[_-]?key\s*[=:]\s*[\"']?([^\s\"']{16,})",
        "检测到语义明确的 api_key 字面量赋值",
        REMEDIATION_GENERIC,
        "docs/rule-plan.md §1（受限通用规则，无单一官方来源）",
        scope="generic",
    ),
    _simple_rule(
        "SECRETS_GENERIC_TOKEN", "medium",
        r"(?i)\b(?:auth[_-]?)?token\s*[=:]\s*[\"']?([^\s\"']{12,})",
        "检测到语义明确的 token 字面量赋值",
        REMEDIATION_GENERIC,
        "docs/rule-plan.md §1（受限通用规则，无单一官方来源）",
        scope="generic",
    ),
    _simple_rule(
        "SECRETS_GENERIC_PASSWORD", "medium",
        r"(?i)\b[a-z0-9_-]*(?:passphrase|password|passwd|pwd)[a-z0-9_-]*\s*[=:]\s*[\"']?([^\s\"']{6,})",
        "检测到语义明确的 password 字面量赋值",
        "改用密钥管理器；轮换已暴露的口令",
        "docs/rule-plan.md §1（受限通用规则，无单一官方来源）",
        scope="generic",
    ),
]


def register_all(registry) -> None:
    """Register all secret rules (specific + generic + entropy fallback)."""
    for spec, _reference in _SECRET_RULES:
        registry.register(spec)
    registry.register(entropy_fallback_spec())


# Rules whose logic changed after 0.1.0 (RM-2/RM-3 in docs/roadmap-v0.2.md):
# evidence chain re-verified 2026-12-14, rule version bumped to "2".
RULES_REVISED_2026_12_14 = frozenset({
    "SECRETS_AWS_ACCESS_KEY_ID",   # RM-2: ASIA (temporary credentials)
    "SECRETS_MONGODB_SRV_URI",     # RM-3: user@host (no password) form
    "SECRETS_POSTGRES_URI",        # RM-3
    "SECRETS_MYSQL_URI",           # RM-3
})


def evidence_table() -> list[dict]:
    """Machine-readable evidence chain (rule_id -> official reference).

    Rules in ``RULES_REVISED_2026_12_14`` carry version "2" with the
    re-verification date; all others stay at the 0.1.0 evidence chain
    (version "1", verified 2026-12-09).
    """
    rows = [
        {
            "rule_id": spec.rule_id,
            "source_url": ref,
            "verified_at": "2026-12-14" if spec.rule_id in RULES_REVISED_2026_12_14 else "2026-12-09",
            "version": "2" if spec.rule_id in RULES_REVISED_2026_12_14 else RULE_VERSION,
        }
        for spec, ref in _SECRET_RULES
    ]
    rows.append({
        "rule_id": "SECRETS_HIGH_ENTROPY_ASSIGNMENT",
        # 阶段 06 修正：CONSERVATIVE_ASSUMPTION 必须锚定官方安全原则；
        # 兜底启发式的原则依据 = MITRE CWE-798（硬编码凭据），设计细节在 rule-plan §1
        "source_url": "https://cwe.mitre.org/data/definitions/798.html",
        "verified_at": "2026-12-09",
        "version": RULE_VERSION,
    })
    return rows


# ------------------------------------------------------- entropy fallback

_ENTROPY_KEY_RE = re.compile(
    r"(?i)\b[a-z0-9_-]*(?:secret|token|api_?key|password|passwd|credential)[a-z0-9_-]*\s*[=:]\s*[\"']?([^\s\"']{20,})"
)
_MIN_LENGTH = 28
_MIN_CLASSES = 3
_MIN_ENTROPY = 4.0


def _shannon_entropy(value: str) -> float:
    if not value:
        return 0.0
    counts: dict[str, int] = {}
    for ch in value:
        counts[ch] = counts.get(ch, 0) + 1
    total = len(value)
    return -sum((n / total) * _log2(n / total) for n in counts.values())


def _log2(x: float) -> float:
    import math

    return math.log2(x)


def _char_classes(value: str) -> int:
    classes = 0
    if any(c.islower() for c in value):
        classes += 1
    if any(c.isupper() for c in value):
        classes += 1
    if any(c.isdigit() for c in value):
        classes += 1
    if any(not c.isalnum() for c in value):
        classes += 1
    return classes


def _entropy_detect(ctx: FileContext) -> list:
    if not _in_generic_scope(ctx.rel_path):
        return []
    findings: list[Finding] = []
    for lineno, line in enumerate(ctx.text.splitlines(), start=1):
        for match in _ENTROPY_KEY_RE.finditer(line):
            value = match.group(1)
            if _value_is_excluded(value):
                continue
            if len(value) < _MIN_LENGTH:
                continue
            if _char_classes(value) < _MIN_CLASSES:
                continue
            if re.fullmatch(r"[0-9a-f]{32,}", value.lower()):
                continue  # hash-like example values
            if _shannon_entropy(value) < _MIN_ENTROPY:
                continue
            findings.append(
                Finding(
                    rule_id="SECRETS_HIGH_ENTROPY_ASSIGNMENT",
                    category="secret",
                    severity="medium",
                    message="检测到疑似高熵凭据赋值（受限兜底，需人工确认）",
                    path=ctx.rel_path,
                    remediation="确认该值是否为凭据；如是则轮换并改用密钥管理器",
                    line=lineno,
                    column=match.start() + 1,
                )
            )
    return findings


def entropy_fallback_spec() -> DetectorSpec:
    return DetectorSpec(
        rule_id="SECRETS_HIGH_ENTROPY_ASSIGNMENT",
        category="secret",
        tool="generic",
        severity="medium",
        verification_status="CONSERVATIVE_ASSUMPTION",
        detect=_entropy_detect,
    )
