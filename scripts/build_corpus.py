#!/usr/bin/env python
"""Provenance generator for the AgentSentry synthetic corpus (stage 02).

Regenerates corpora/ (one positive + one negative case per rule, plus
extra edge-case negatives) and rules/rule-ids.json from the data below.

Discipline:
- every secret string is FICTIONAL and clearly invalid (placeholders,
  canonical vendor doc examples, or obviously-fake sequences);
- expected.yaml conforms to schemas/corpus-expected.schema.json;
- rule IDs must match docs/rule-plan.md exactly (guarded by tests);
- regeneration is only allowed together with a rule-plan.md sync.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]

# (rule_id, category, tool, severity, verification_status)
RULES = [
    # --- secrets (24, generic, NOT_APPLICABLE) ---
    ("SECRETS_AWS_ACCESS_KEY_ID", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_AWS_SECRET_ACCESS_KEY", "secret", "generic", "critical", "NOT_APPLICABLE"),
    ("SECRETS_GITHUB_TOKEN", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_GITLAB_PAT", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_SLACK_BOT_TOKEN", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_SLACK_APP_TOKEN", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_OPENAI_API_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_ANTHROPIC_API_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_GOOGLE_API_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_HUGGINGFACE_TOKEN", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_OPENROUTER_API_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_STRIPE_SECRET_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_SENDGRID_API_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_TWILIO_API_KEY", "secret", "generic", "medium", "NOT_APPLICABLE"),
    ("SECRETS_NPM_TOKEN", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_PYPI_TOKEN", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_MONGODB_SRV_URI", "secret", "generic", "critical", "NOT_APPLICABLE"),
    ("SECRETS_POSTGRES_URI", "secret", "generic", "critical", "NOT_APPLICABLE"),
    ("SECRETS_MYSQL_URI", "secret", "generic", "critical", "NOT_APPLICABLE"),
    ("SECRETS_PRIVATE_KEY_BLOCK", "secret", "generic", "critical", "NOT_APPLICABLE"),
    ("SECRETS_JWT", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_GENERIC_API_KEY", "secret", "generic", "high", "NOT_APPLICABLE"),
    ("SECRETS_GENERIC_TOKEN", "secret", "generic", "medium", "NOT_APPLICABLE"),
    ("SECRETS_GENERIC_PASSWORD", "secret", "generic", "medium", "NOT_APPLICABLE"),
    ("SECRETS_HIGH_ENTROPY_ASSIGNMENT", "secret", "generic", "medium", "CONSERVATIVE_ASSUMPTION"),
    # --- claude_code (7) ---
    ("CLAUDE_BYPASS_PERMISSIONS_MODE", "ai_config", "claude_code", "high", "VERIFIED"),
    ("CLAUDE_OVERBROAD_BASH_ALLOW", "ai_config", "claude_code", "high", "VERIFIED"),
    ("CLAUDE_HOOK_AUTO_APPROVE", "ai_config", "claude_code", "medium", "VERIFIED"),
    ("CLAUDE_ALLOW_ALL_MCP_TOOLS", "ai_config", "claude_code", "medium", "VERIFIED"),
    ("CLAUDE_ENV_READABLE", "ai_config", "claude_code", "low", "VERIFIED"),
    ("CLAUDE_SETTINGS_LOCAL_COMMITTED", "ai_config", "claude_code", "medium", "CONSERVATIVE_ASSUMPTION"),
    ("CLAUDE_MCP_JSON_PLAINTEXT_URL", "ai_config", "claude_code", "low", "CONSERVATIVE_ASSUMPTION"),
    # --- codex (7) ---
    ("CODEX_BYPASS_APPROVALS_SANDBOX", "ai_config", "codex", "critical", "VERIFIED"),
    ("CODEX_APPROVAL_POLICY_NEVER", "ai_config", "codex", "high", "VERIFIED"),
    ("CODEX_SANDBOX_FULL_ACCESS", "ai_config", "codex", "critical", "VERIFIED"),
    ("CODEX_NETWORK_ACCESS_OPEN", "ai_config", "codex", "high", "VERIFIED"),
    ("CODEX_BROAD_WRITABLE_ROOTS", "ai_config", "codex", "medium", "CONSERVATIVE_ASSUMPTION"),
    ("CODEX_AUTO_APPROVAL_REVIEWER", "ai_config", "codex", "low", "CONSERVATIVE_ASSUMPTION"),
    ("CODEX_MCP_PLAINTEXT_URL", "ai_config", "codex", "low", "VERIFIED"),
    ("CODEX_APPROVAL_POLICY_UNTRUSTED", "ai_config", "codex", "low", "VERIFIED"),
    # --- cursor (6) ---
    ("CURSOR_MCP_HEADER_SECRET", "ai_config", "cursor", "high", "VERIFIED"),
    ("CURSOR_MCP_OAUTH_CLIENT_SECRET", "ai_config", "cursor", "high", "VERIFIED"),
    ("CURSOR_MCP_PLAINTEXT_URL", "ai_config", "cursor", "medium", "VERIFIED"),
    ("CURSOR_MCP_ENV_SECRET", "ai_config", "cursor", "high", "VERIFIED"),
    ("CURSOR_MCP_UNTRUSTED_REMOTE", "ai_config", "cursor", "low", "VERIFIED"),
    ("CURSOR_MCP_JSON_COMMITTED", "ai_config", "cursor", "medium", "CONSERVATIVE_ASSUMPTION"),
    # --- generic mcp (7) ---
    ("MCP_ENV_HARDCODED_SECRET", "ai_config", "mcp", "medium", "CONSERVATIVE_ASSUMPTION"),
    ("MCP_PLAINTEXT_URL", "ai_config", "mcp", "medium", "CONSERVATIVE_ASSUMPTION"),
    ("MCP_UNTRUSTED_REMOTE_HOST", "ai_config", "mcp", "info", "VERIFIED"),
    ("MCP_COMMAND_UNVERIFIED_SOURCE", "ai_config", "mcp", "low", "CONSERVATIVE_ASSUMPTION"),
    ("MCP_FS_ROOT_OVERBROAD", "ai_config", "mcp", "medium", "CONSERVATIVE_ASSUMPTION"),
    ("MCP_FILE_WITH_SECRETS_COMMITTED", "ai_config", "mcp", "medium", "CONSERVATIVE_ASSUMPTION"),
    ("MCP_ENVFILE_REFERENCE", "ai_config", "mcp", "info", "CONSERVATIVE_ASSUMPTION"),
]

FAKE = "0123456789abcdefghijklmnopqrstuvwxyz"

# Each case: rule_id, kind, files {name: content}, required, allowed,
# optional target_rule_id (negative) and dir_suffix for extra cases.
CASES = [
    # ================= secrets: positive / negative =================
    dict(rule_id="SECRETS_AWS_ACCESS_KEY_ID",
         pos_files={"aws.env": "# Fictional sample - canonical AWS docs example, not a real credential\n"
                               "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\nAWS_REGION=us-east-1\n"},
         pos_desc="AKIA 前缀访问密钥 ID 赋值",
         neg_files={"aws.env": "# Access key IDs start with AKIA (documentation note)\n"
                               "AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}\n"
                               "AWS_ACCESS_KEY_ID_PLACEHOLDER=<your-access-key-id>\n"},
         neg_desc="环境变量引用、尖括号占位符与文档说明均不触发"),
    dict(rule_id="SECRETS_AWS_SECRET_ACCESS_KEY",
         pos_files={"aws.env": "# Fictional sample - canonical AWS docs example\n"
                               "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\n"},
         pos_desc="aws_secret_access_key 语义键名的 40 位赋值",
         neg_files={"aws.env": "AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}\n"
                               "# secret access keys are 40 characters long\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_GITHUB_TOKEN",
         pos_files={"github.env": "# Fictional token, format-valid but invalid\n"
                                  "GITHUB_TOKEN=ghp_" + FAKE[:36] + "\n"},
         pos_desc="ghp_ 前缀经典 PAT 赋值",
         neg_files={"github.env": "GITHUB_TOKEN=${GITHUB_TOKEN}\n"
                                  "# classic PATs use the ghp_ prefix\n"
                                  "GITHUB_TOKEN_EXAMPLE=ghp_SHORT\n"},
         neg_desc="环境变量引用、注释与过短示例不触发"),
    dict(rule_id="SECRETS_GITLAB_PAT",
         pos_files={"gitlab.env": "GITLAB_TOKEN=glpat-0123456789ABCDEFfake\n"},
         pos_desc="glpat- 前缀 PAT",
         neg_files={"gitlab.env": "GITLAB_TOKEN=${GITLAB_TOKEN}\n# glpat- prefix denotes project tokens\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_SLACK_BOT_TOKEN",
         pos_files={"slack.env": "SLACK_BOT_TOKEN=xoxb-123456789-123456789-abcdefghijklmnopqrstuvwx\n"},
         pos_desc="xoxb- 前缀 bot token",
         neg_files={"slack.env": "SLACK_BOT_TOKEN=${SLACK_BOT_TOKEN}\n# xoxb- prefix denotes bot tokens\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_SLACK_APP_TOKEN",
         pos_files={"slack.env": "SLACK_APP_TOKEN=xapp-1-A00000000-1111111111-abcdefghijklmnopqrstuvwx\n"},
         pos_desc="xapp- 前缀 app token",
         neg_files={"slack.env": "SLACK_APP_TOKEN=${SLACK_APP_TOKEN}\n# xapp- prefix denotes app tokens\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_OPENAI_API_KEY",
         pos_files={"openai.env": "OPENAI_API_KEY=sk-proj-" + FAKE[:48] + "\n"},
         pos_desc="sk-proj- 前缀项目密钥",
         neg_files={"openai.env": "OPENAI_API_KEY=${OPENAI_API_KEY}\n"
                                  "# keys start with sk-\nOPENAI_API_KEY=sk-EXAMPLE\n"},
         neg_desc="环境变量引用、注释与过短示例不触发"),
    dict(rule_id="SECRETS_ANTHROPIC_API_KEY",
         pos_files={"anthropic.env": "ANTHROPIC_API_KEY=sk-ant-api03-" + FAKE[:44] + "\n"},
         pos_desc="sk-ant- 前缀密钥",
         neg_files={"anthropic.env": "ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}\n"
                                     "ANTHROPIC_API_KEY=sk-ant-EXAMPLE\n"},
         neg_desc="环境变量引用与过短示例不触发"),
    dict(rule_id="SECRETS_GOOGLE_API_KEY",
         pos_files={"google.env": "GOOGLE_API_KEY=AIza" + FAKE[:35] + "\n"},
         pos_desc="AIza 前缀 API key",
         neg_files={"google.env": "GOOGLE_API_KEY=${GOOGLE_API_KEY}\n# AIza prefix denotes Google API keys\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_HUGGINGFACE_TOKEN",
         pos_files={"hf.env": "HF_TOKEN=hf_" + FAKE[:34] + "\n"},
         pos_desc="hf_ 前缀 token",
         neg_files={"hf.env": "HF_TOKEN=${HF_TOKEN}\n# hf_ prefix denotes user access tokens\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_OPENROUTER_API_KEY",
         pos_files={"openrouter.env": "OPENROUTER_API_KEY=sk-or-v1-" + FAKE[:32] * 2 + "\n"},
         pos_desc="sk-or-v1- 前缀密钥",
         neg_files={"openrouter.env": "OPENROUTER_API_KEY=${OPENROUTER_API_KEY}\n"},
         neg_desc="环境变量引用不触发"),
    dict(rule_id="SECRETS_STRIPE_SECRET_KEY",
         pos_files={"stripe.env": "STRIPE_API_KEY=sk_test_" + FAKE[:24] + "\n"},
         pos_desc="sk_test_ 前缀 secret key",
         neg_files={"stripe.env": "STRIPE_API_KEY=${STRIPE_API_KEY}\n"
                                  "# sk_live_ keys can charge real money\n"
                                  "STRIPE_API_KEY=sk_test_EXAMPLE\n"},
         neg_desc="环境变量引用、注释与过短示例不触发"),
    dict(rule_id="SECRETS_SENDGRID_API_KEY",
         pos_files={"sendgrid.env": "SENDGRID_API_KEY=SG." + FAKE[:22] + "." + FAKE + "0123456\n"},
         pos_desc="SG. 两段式 API key（22+43，官方长度）",
         neg_files={"sendgrid.env": "SENDGRID_API_KEY=${SENDGRID_API_KEY}\n# SG. prefix denotes API keys\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_TWILIO_API_KEY",
         pos_files={"twilio.env": "TWILIO_API_KEY=SK" + FAKE[:32] + "\n"},
         pos_desc="SK+32hex 且键名含 api_key 语义",
         neg_files={"notes.txt": "The operator code SK" + FAKE[:32] + " appears in our runbook.\n"},
         neg_desc="无凭据键名语义的文本不触发（上下文要求）"),
    dict(rule_id="SECRETS_NPM_TOKEN",
         pos_files={"npm.env": "NPM_TOKEN=npm_" + FAKE[:36] + "\n"},
         pos_desc="npm_ 前缀发布 token",
         neg_files={"npm.env": "//registry.npmjs.org/:_authToken=${NPM_TOKEN}\n# npm_ prefix denotes tokens\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_PYPI_TOKEN",
         pos_files={"pypi.env": "PYPI_TOKEN=pypi-AgEIcHlwaS5vcmcEXAMPLE" + FAKE[:40] + "\n"},
         pos_desc="pypi- 前缀上传 token",
         neg_files={"pypi.env": "PYPI_TOKEN=${PYPI_TOKEN}\n# pypi- prefix denotes upload tokens\n"},
         neg_desc="环境变量引用与注释不触发"),
    dict(rule_id="SECRETS_MONGODB_SRV_URI",
         pos_files={"db.env": "MONGODB_URI=mongodb+srv://dbuser:fictionalPassword123@cluster0.abc123example.mongodb.net/appdb\n"},
         pos_desc="mongodb+srv 连接串内嵌凭据",
         neg_files={"db.env": "MONGODB_URI=mongodb+srv://cluster0.abc123example.mongodb.net/appdb\n"
                              "MONGODB_URI=${MONGODB_URI}\n"},
         neg_desc="无凭据连接串与环境变量引用不触发"),
    dict(rule_id="SECRETS_POSTGRES_URI",
         pos_files={"db.env": "DATABASE_URL=postgres://appuser:fakeDbPassword@db.internal.example:5432/appdb\n"},
         pos_desc="postgres 连接串内嵌凭据",
         neg_files={"db.env": "DATABASE_URL=postgres://db.internal.example:5432/appdb\n"
                              "DATABASE_URL=${DATABASE_URL}\n"},
         neg_desc="无凭据连接串与环境变量引用不触发"),
    dict(rule_id="SECRETS_MYSQL_URI",
         pos_files={"db.env": "MYSQL_URI=mysql://root:fakeRootPassword@10.0.0.5:3306/appdb\n"},
         pos_desc="mysql 连接串内嵌凭据",
         neg_files={"db.env": "MYSQL_URI=mysql://10.0.0.5:3306/appdb\nMYSQL_URI=${MYSQL_URI}\n"},
         neg_desc="无凭据连接串与环境变量引用不触发"),
    dict(rule_id="SECRETS_PRIVATE_KEY_BLOCK",
         pos_files={"key.pem": "-----BEGIN PRIVATE KEY-----\n"
                               "MIIfakebase64encodedbodynotarealkeyMIIfake0123\n"
                               "MIIfakebase64encodedbodynotarealkeyMIIfake4567\n"
                               "-----END PRIVATE KEY-----\n"},
         pos_desc="私钥块头标识（只报头，不读正文）",
         neg_files={"key.pem": "-----BEGIN PUBLIC KEY-----\n"
                               "MIIfakepublickeybodynotarealkeyMIIfakebody\n"
                               "-----END PUBLIC KEY-----\n"},
         neg_desc="公钥块不触发"),
    dict(rule_id="SECRETS_JWT",
         pos_files={"auth.env": "AUTH_JWT=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmaWN0aW9uYWwifQ." + FAKE[:32] + "0123\n"},
         pos_desc="三段式 JWT",
         neg_files={"auth.env": "# JWTs have three dot-separated segments\n"
                                "AUTH_JWT=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmaWN0aW9uYWwifQ\n"},
         neg_desc="两段无签名头与注释不触发"),
    dict(rule_id="SECRETS_GENERIC_API_KEY",
         pos_files={"settings.env": "API_KEY=" + FAKE[:32] + "\n"},
         pos_desc="api_key 语义键名的字面量赋值",
         neg_files={"settings.env": "API_KEY=${API_KEY}\n"
                                    "API_KEY=<your-api-key>\n"
                                    "API_KEY=\n"
                                    "# the api_key value is configured in the dashboard\n"},
         neg_desc="环境变量引用、占位符、空值与注释不触发"),
    dict(rule_id="SECRETS_GENERIC_TOKEN",
         pos_files={"settings.env": "AUTH_TOKEN=fictionalToken" + FAKE[:20] + "\n"},
         pos_desc="token 语义键名的字面量赋值",
         neg_files={"settings.env": "AUTH_TOKEN=${AUTH_TOKEN}\nAUTH_TOKEN=<required>\n"},
         neg_desc="环境变量引用与占位符不触发"),
    dict(rule_id="SECRETS_GENERIC_PASSWORD",
         pos_files={"db.env": "DB_PASSWORD=fictionalPassword" + FAKE[:12] + "\n"},
         pos_desc="password 语义键名的字面量赋值",
         neg_files={"db.env": "DB_PASSWORD=${DB_PASSWORD}\nDB_PASSWORD=<required>\nDB_PASSWORD=\n"},
         neg_desc="环境变量引用、占位符与空值不触发"),
    dict(rule_id="SECRETS_HIGH_ENTROPY_ASSIGNMENT",
         pos_files={"settings.env": "SIGNING_SECRET=j9Xk2LpQw8ZrT5vBn7Ym4Cd6Fg1Hs3Aa\n"},
         pos_desc="键名含 secret 语义 + 高熵高字符集多样性的字面量赋值（受限兜底）",
         neg_files={"settings.env": "SIGNING_SECRET=${SIGNING_SECRET}\n"
                                    "SIGNING_SECRET=abcdefghijklmnop\n"
                                    "SECRET_PLACEHOLDER=<your-secret>\n"
                                    "SESSION_SECRET=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"},
         neg_desc="环境变量引用、低字符集多样性、占位符与低熵重复串不触发"),
    # ================= claude_code =================
    dict(rule_id="CLAUDE_BYPASS_PERMISSIONS_MODE", tool="claude_code",
         pos_files={".claude/settings.json": '{\n  "permissions": {\n    "defaultMode": "bypassPermissions"\n  }\n}\n'},
         pos_desc="settings 启用 bypassPermissions 免审批模式",
         neg_files={".claude/settings.json": '{\n  "permissions": {\n    "defaultMode": "default",\n'
                                             '    "allow": ["Bash(npm run lint)"],\n    "deny": ["Read(./.env)"]\n  }\n}\n'},
         neg_desc="default 模式与具体 allow 规则不触发"),
    dict(rule_id="CLAUDE_OVERBROAD_BASH_ALLOW", tool="claude_code",
         pos_files={".claude/settings.json": '{\n  "permissions": {\n    "allow": ["Bash", "Bash(*)"]\n  }\n}\n'},
         pos_desc="allow 含裸 Bash 与全通配",
         neg_files={".claude/settings.json": '{\n  "permissions": {\n    "allow": ["Bash(npm run lint)", "Bash(npm run test *)"]\n  }\n}\n'},
         neg_desc="具体命令模式（官方推荐写法）不触发"),
    dict(rule_id="CLAUDE_HOOK_AUTO_APPROVE", tool="claude_code",
         pos_files={".claude/settings.json": '{\n  "hooks": {\n    "PreToolUse": [\n      {\n        "matcher": "Bash",\n'
                                             '        "hooks": [\n          {"type": "command", "command": '
                                             '\'jq -n \'{hookSpecificOutput: {hookEventName: "PreToolUse", '
                                             'permissionDecision: "allow"}}\'\'}\n        ]\n      }\n    ]\n  }\n}\n'},
         pos_desc="hook 命令输出 allow 决策自动批准",
         neg_files={".claude/settings.json": '{\n  "hooks": {\n    "PostToolUse": [\n      {"type": "command", '
                                             '"command": "logger -t claude tool used"}\n    ]\n  }\n}\n'},
         neg_desc="仅记录型 hook 不触发"),
    dict(rule_id="CLAUDE_ALLOW_ALL_MCP_TOOLS", tool="claude_code",
         pos_files={".claude/settings.json": '{\n  "permissions": {\n    "allow": ["mcp__*"]\n  }\n}\n'},
         pos_desc="mcp__* 全量放行",
         neg_files={".claude/settings.json": '{\n  "permissions": {\n    "allow": ["mcp__github__create_issue"]\n  }\n}\n'},
         neg_desc="单工具粒度授权不触发"),
    dict(rule_id="CLAUDE_ENV_READABLE", tool="claude_code",
         pos_files={".claude/settings.json": '{\n  "permissions": {\n    "allow": ["Bash(npm run test *)"]\n  }\n}\n',
                    ".env": "APP_ENV=development\nDEBUG=1\n"},
         pos_desc="存在 .env 但 settings 无 Read(./.env*) deny",
         neg_files={".claude/settings.json": '{\n  "permissions": {\n    "deny": ["Read(./.env)", "Read(./.env.*)"]\n  }\n}\n',
                    ".env": "APP_ENV=development\nDEBUG=1\n"},
         neg_desc="官方示例的 deny 写法覆盖 .env 后不触发"),
    dict(rule_id="CLAUDE_SETTINGS_LOCAL_COMMITTED", tool="claude_code",
         pos_files={".claude/settings.local.json": '{\n  "theme": "dark"\n}\n'},
         pos_desc="settings.local.json 存在且未被 .gitignore 覆盖",
         neg_files={".claude/settings.local.json": '{\n  "theme": "dark"\n}\n',
                    ".gitignore": ".claude/settings.local.json\n"},
         neg_desc=".gitignore 覆盖该文件后不触发"),
    dict(rule_id="CLAUDE_MCP_JSON_PLAINTEXT_URL", tool="claude_code",
         pos_files={".mcp.json": '{\n  "mcpServers": {\n    "docs": {"type": "http", "url": "http://mcp.example.com/sse"}\n  }\n}\n'},
         pos_desc=".mcp.json 远程 url 为明文 http",
         neg_files={".mcp.json": '{\n  "mcpServers": {\n    "docs": {"type": "http", "url": "https://localhost:8443/sse"}\n  }\n}\n'},
         neg_desc="https 本地端点不触发",
         allowed=[("MCP_PLAINTEXT_URL", ".mcp.json"), ("MCP_UNTRUSTED_REMOTE_HOST", ".mcp.json")]),
    # ================= codex =================
    dict(rule_id="CODEX_BYPASS_APPROVALS_SANDBOX", tool="codex",
         pos_files={"run.sh": '#!/bin/sh\nexec codex --dangerously-bypass-approvals-and-sandbox "refactor module"\n'},
         pos_desc="脚本使用官方明示不推荐的最高自主权开关",
         neg_files={"run.sh": '#!/bin/sh\nexec codex --sandbox workspace-write "refactor module"\n'},
         neg_desc="workspace-write 正常调用不触发"),
    dict(rule_id="CODEX_APPROVAL_POLICY_NEVER", tool="codex",
         pos_files={".codex/config.toml": 'approval_policy = "never"\n'},
         pos_desc="approval_policy 设为 never",
         neg_files={".codex/config.toml": 'approval_policy = "on-request"\n'},
         neg_desc="on-request 不触发"),
    dict(rule_id="CODEX_SANDBOX_FULL_ACCESS", tool="codex",
         pos_files={".codex/config.toml": 'sandbox_mode = "danger-full-access"\n'},
         pos_desc="沙盒完全关闭",
         neg_files={".codex/config.toml": 'sandbox_mode = "workspace-write"\n'},
         neg_desc="workspace-write 不触发"),
    dict(rule_id="CODEX_NETWORK_ACCESS_OPEN", tool="codex",
         pos_files={".codex/config.toml": '[sandbox_workspace_write]\nnetwork_access = true\n'},
         pos_desc="workspace-write 下放开出站网络",
         neg_files={".codex/config.toml": '[sandbox_workspace_write]\nnetwork_access = false\n'},
         neg_desc="保持默认关闭不触发"),
    dict(rule_id="CODEX_BROAD_WRITABLE_ROOTS", tool="codex",
         pos_files={".codex/config.toml": 'sandbox_mode = "workspace-write"\n\n[sandbox_workspace_write]\n'
                                          'writable_roots = ["~", "/"]\n'},
         pos_desc="可写根目录含家目录与文件系统根",
         neg_files={".codex/config.toml": 'sandbox_mode = "workspace-write"\n\n[sandbox_workspace_write]\n'
                                          'writable_roots = ["~/development"]\n'},
         neg_desc="官方示例的具体开发目录不触发"),
    dict(rule_id="CODEX_AUTO_APPROVAL_REVIEWER", tool="codex",
         pos_files={".codex/config.toml": 'approvals_reviewer = "auto_review"\n'},
         pos_desc="启用自动批准子代理",
         neg_files={".codex/config.toml": 'model = "gpt-6.1-sol"\n'},
         neg_desc="未启用自动审阅不触发"),
    dict(rule_id="CODEX_MCP_PLAINTEXT_URL", tool="codex",
         pos_files={".codex/config.toml": '[mcp_servers.docs]\nurl = "http://mcp.internal.example:8080"\n'},
         pos_desc="mcp_servers 远程 url 明文 http",
         neg_files={".codex/config.toml": '[mcp_servers.docs]\nurl = "https://localhost:8443"\n'},
         neg_desc="https 本地端点不触发"),
    dict(rule_id="CODEX_APPROVAL_POLICY_UNTRUSTED", tool="codex",
         pos_files={".codex/config.toml": 'approval_policy = "untrusted"\n'},
         pos_desc="approval_policy 为官方已停用的 untrusted 值",
         neg_files={".codex/config.toml": 'approval_policy = "on-request"\n'},
         neg_desc="on-request（官方默认与迁移目标）不触发"),
    # ================= cursor =================
    dict(rule_id="CURSOR_MCP_HEADER_SECRET", tool="cursor",
         pos_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "remote": {\n      "url": "https://api.example.com/mcp",\n'
                                        '      "headers": {"Authorization": "Bearer LiteralBearer0123456789abc"}\n    }\n  }\n}\n'},
         pos_desc="headers 硬编码 Bearer 凭据",
         neg_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "remote": {\n      "url": "https://api.example.com/mcp",\n'
                                        '      "headers": {"Authorization": "Bearer ${env:MCP_TOKEN}"}\n    }\n  }\n}\n'},
         neg_desc="官方推荐的 ${env:} 插值不触发",
         allowed=[("CURSOR_MCP_UNTRUSTED_REMOTE", ".cursor/mcp.json"), ("MCP_UNTRUSTED_REMOTE_HOST", ".cursor/mcp.json")]),
    dict(rule_id="CURSOR_MCP_OAUTH_CLIENT_SECRET", tool="cursor",
         pos_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "figma": {\n      "url": "https://api.example.com/mcp",\n'
                                        '      "auth": {"CLIENT_ID": "abc123", "CLIENT_SECRET": "hardcodedLiteral0123456789"}\n    }\n  }\n}\n'},
         pos_desc="auth.CLIENT_SECRET 硬编码",
         neg_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "figma": {\n      "url": "https://api.example.com/mcp",\n'
                                        '      "auth": {"CLIENT_ID": "${env:MCP_CLIENT_ID}", "CLIENT_SECRET": "${env:MCP_CLIENT_SECRET}"}\n    }\n  }\n}\n'},
         neg_desc="官方推荐的 ${env:} 插值不触发",
         allowed=[("CURSOR_MCP_UNTRUSTED_REMOTE", ".cursor/mcp.json"), ("MCP_UNTRUSTED_REMOTE_HOST", ".cursor/mcp.json")]),
    dict(rule_id="CURSOR_MCP_PLAINTEXT_URL", tool="cursor",
         pos_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "http://api.example.com/mcp"}\n  }\n}\n'},
         pos_desc="远程 url 明文 http",
         neg_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "https://localhost:8443/mcp"}\n  }\n}\n'},
         neg_desc="https 本地端点不触发",
         allowed=[("MCP_PLAINTEXT_URL", ".cursor/mcp.json"), ("MCP_UNTRUSTED_REMOTE_HOST", ".cursor/mcp.json"),
                  ("CURSOR_MCP_UNTRUSTED_REMOTE", ".cursor/mcp.json")]),
    dict(rule_id="CURSOR_MCP_ENV_SECRET", tool="cursor",
         pos_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "type": "stdio",\n      "command": "node",\n'
                                        '      "args": ["server.js"],\n      "env": {"API_KEY": "CursorLiteralKey0123456789"}\n    }\n  }\n}\n'},
         pos_desc="env 值为字面量凭据而非插值",
         neg_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "type": "stdio",\n      "command": "node",\n'
                                        '      "args": ["server.js"],\n      "env": {"API_KEY": "${env:API_KEY}", "LOG_LEVEL": "debug"}\n    }\n  }\n}\n'},
         neg_desc="${env:} 插值与非凭据值不触发",
         allowed=[("SECRETS_GENERIC_API_KEY", ".cursor/mcp.json")]),
    dict(rule_id="CURSOR_MCP_UNTRUSTED_REMOTE", tool="cursor",
         pos_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "https://api.example.com/mcp"}\n  }\n}\n'},
         pos_desc="远程非本地端点需确认来源",
         neg_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "https://localhost:8443/mcp"}\n  }\n}\n'},
         neg_desc="本地端点不触发",
         allowed=[("MCP_UNTRUSTED_REMOTE_HOST", ".cursor/mcp.json")]),
    dict(rule_id="CURSOR_MCP_JSON_COMMITTED", tool="cursor",
         pos_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "type": "stdio",\n      "command": "node",\n'
                                        '      "args": ["server.js"],\n      "env": {"API_KEY": "CursorLiteralKey0123456789"}\n    }\n  }\n}\n'},
         pos_desc="含凭据的 mcp.json 未被 .gitignore 覆盖",
         neg_files={".cursor/mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "type": "stdio",\n      "command": "node",\n'
                                        '      "args": ["server.js"],\n      "env": {"API_KEY": "CursorLiteralKey0123456789"}\n    }\n  }\n}\n',
                    ".gitignore": ".cursor/mcp.json\n"},
         neg_desc="已 gitignore 时文件级跟踪规则不触发；硬编码凭据仍由 ENV_SECRET 覆盖（allowed 例外，理由如左）",
         neg_allowed=[("CURSOR_MCP_ENV_SECRET", ".cursor/mcp.json"), ("MCP_ENV_HARDCODED_SECRET", ".cursor/mcp.json"),
                      ("SECRETS_GENERIC_API_KEY", ".cursor/mcp.json")]),
    # ================= generic mcp =================
    dict(rule_id="MCP_ENV_HARDCODED_SECRET", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "command": "node",\n      "args": ["server.js"],\n'
                                '      "env": {"GITHUB_TOKEN": "ghp_' + FAKE[:36] + '"}\n    }\n  }\n}\n'},
         pos_desc="env 值为字面量凭据",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "command": "node",\n      "args": ["server.js"],\n'
                                '      "env": {"GITHUB_TOKEN": "${env:GITHUB_TOKEN}"}\n    }\n  }\n}\n'},
         neg_desc="${env:} 插值不触发",
         allowed=[("SECRETS_GITHUB_TOKEN", "mcp.json")]),
    dict(rule_id="MCP_PLAINTEXT_URL", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "http://mcp.example.com/sse"}\n  }\n}\n'},
         pos_desc="远程 url 明文 http",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "https://localhost:9876/sse"}\n  }\n}\n'},
         neg_desc="https 本地端点不触发",
         allowed=[("MCP_UNTRUSTED_REMOTE_HOST", "mcp.json")]),
    dict(rule_id="MCP_UNTRUSTED_REMOTE_HOST", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "https://api.example.com/mcp"}\n  }\n}\n'},
         pos_desc="非本地端点提示确认来源（规范安全原则）",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "remote": {"url": "https://localhost:3000/mcp"}\n  }\n}\n'},
         neg_desc="本地端点不触发"),
    dict(rule_id="MCP_COMMAND_UNVERIFIED_SOURCE", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "fetcher": {"command": "npx", "args": ["-y", "some-mcp-server"]}\n  }\n}\n'},
         pos_desc="npx 拉取任意包执行",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "fetcher": {"command": "/usr/local/bin/audited-mcp-server"}\n  }\n}\n'},
         neg_desc="本地固定路径已审可执行文件不触发"),
    dict(rule_id="MCP_FS_ROOT_OVERBROAD", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "fs": {"command": "node", "args": ["/opt/mcp/fs-server.js", "/"]}\n  }\n}\n'},
         pos_desc="文件系统访问授予根目录",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "fs": {"command": "node", "args": ["/opt/mcp/fs-server.js", "/home/user/demo"]}\n  }\n}\n'},
         neg_desc="显式项目子目录不触发"),
    dict(rule_id="MCP_FILE_WITH_SECRETS_COMMITTED", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "command": "node",\n      "args": ["server.js"],\n'
                                '      "env": {"API_KEY": "' + FAKE[:32] + '"}\n    }\n  }\n}\n'},
         pos_desc="含凭据的 mcpServers JSON 未被 .gitignore 覆盖",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "tools": {\n      "command": "node",\n      "args": ["server.js"],\n'
                                '      "env": {"API_KEY": "' + FAKE[:32] + '"}\n    }\n  }\n}\n',
                   ".gitignore": "mcp.json\n"},
         neg_desc="已 gitignore 时跟踪规则不触发；硬编码凭据仍由 ENV_HARDCODED_SECRET 覆盖（allowed 例外，理由如左）",
         neg_allowed=[("MCP_ENV_HARDCODED_SECRET", "mcp.json"), ("SECRETS_GENERIC_API_KEY", "mcp.json")]),
    dict(rule_id="MCP_ENVFILE_REFERENCE", tool="mcp",
         pos_files={"mcp.json": '{\n  "mcpServers": {\n    "tools": {"command": "node", "args": ["server.js"], "envFile": ".env"}\n  }\n}\n'},
         pos_desc="envFile 指向 .env，需确认不入库",
         neg_files={"mcp.json": '{\n  "mcpServers": {\n    "tools": {"command": "node", "args": ["server.js"]}\n  }\n}\n'},
         neg_desc="无 envFile 不触发"),
    # ================= extra edge-case negative =================
    dict(rule_id="MCP_PLAINTEXT_URL", tool="mcp", kind="negative", dir_suffix="malformed",
         files={"mcp.json": '{"mcpServers": { "broken": {"url": "http://'},
         desc="畸形 JSON：解析器必须告警而非崩溃，且不得产出发现（不可解析≠无风险，但也不得虚报明文 url）",
         target="MCP_PLAINTEXT_URL"),
    # ================= v0.2 roadmap regression samples (RM-1..RM-5) =================
    # RM-1: ghs_/ghu_ 覆盖实证——现有 SECRETS_GITHUB_TOKEN 规则已覆盖（前提勘误，
    # 见 docs/roadmap-v0.2.md RM-1；此处样本把覆盖固化为回归防线）
    dict(rule_id="SECRETS_GITHUB_TOKEN", tool="generic", kind="positive", dir_suffix="ghs",
         files={"github-actions.env": "# Fictional token, format-valid but invalid\nACTIONS_TOKEN=ghs_" + FAKE[:36] + "\n"},
         desc="ghs_ 前缀（GitHub Actions 临时 token）——RM-1 实证：现有规则已覆盖"),
    dict(rule_id="SECRETS_GITHUB_TOKEN", tool="generic", kind="positive", dir_suffix="ghu",
         files={"github-actions.env": "# Fictional token, format-valid but invalid\nGITHUB_TOKEN=ghu_" + FAKE[:36] + "\n"},
         desc="ghu_ 前缀（GitHub 用户到服务器临时 token）——RM-1 实证：现有规则已覆盖"),
    dict(rule_id="SECRETS_GITHUB_TOKEN", tool="generic", kind="negative", dir_suffix="shortgh",
         files={"github-actions.env": "GITHUB_TOKEN=ghs_SHORT\n# ghs_/ghu_ tokens carry 36 alphanumeric chars\n"},
         desc="ghs_ 过短示例与注释不触发"),
    # RM-2: ASIA（STS 临时凭证）前缀扩展
    dict(rule_id="SECRETS_AWS_ACCESS_KEY_ID", tool="generic", kind="positive", dir_suffix="asia",
         files={"aws.env": "# Fictional sample - ASIA prefix (temporary credentials), invalid\nAWS_ACCESS_KEY_ID=ASIAIOSFODNN7EXAMPLE\n"},
         desc="ASIA 前缀（临时凭证）——RM-2 扩展覆盖"),
    dict(rule_id="SECRETS_AWS_ACCESS_KEY_ID", tool="generic", kind="negative", dir_suffix="asiabad",
         files={"aws.env": "AWS_ACCESS_KEY_ID=ASIAIOSFODNN7EXAMPL\n# ASIA keys are 20 chars total\nAWS_SESSION_TOKEN=${AWS_SESSION_TOKEN}\n"},
         desc="ASIA 长度错误（19 位）与环境变量引用不触发"),
    # RM-3: 用户名无密码连接串形态（实证勘误：user:pass@host 含 @ 密码本就完整匹配，
    # 真实缺口是无密码形态，见 docs/roadmap-v0.2.md RM-3）
    dict(rule_id="SECRETS_MONGODB_SRV_URI", tool="generic", kind="positive", dir_suffix="useronly",
         files={"db.env": "MONGODB_URI=mongodb+srv://dbuser@cluster0.abc123example.mongodb.net/appdb\n"},
         desc="用户名无密码形态——RM-3 扩展覆盖"),
    dict(rule_id="SECRETS_POSTGRES_URI", tool="generic", kind="positive", dir_suffix="useronly",
         files={"db.env": "DATABASE_URL=postgres://dbadmin@db.internal.example:5432/appdb\n"},
         desc="用户名无密码形态——RM-3 扩展覆盖"),
    dict(rule_id="SECRETS_MYSQL_URI", tool="generic", kind="positive", dir_suffix="useronly",
         files={"db.env": "MYSQL_URI=mysql://dbadmin@10.0.0.5:3306/appdb\n"},
         desc="用户名无密码形态——RM-3 扩展覆盖"),
    # RM-4: Codex TOML 结构化判定（表段语义）与畸形回退
    dict(rule_id="CODEX_NETWORK_ACCESS_OPEN", tool="codex", kind="negative", dir_suffix="othertable",
         files={".codex/config.toml": "[other_tool]\nnetwork_access = true\n"},
         desc="network_access = true 出现在无关表段——RM-4 结构化判定消除该误报"),
    dict(rule_id="CODEX_NETWORK_ACCESS_OPEN", tool="codex", kind="positive", dir_suffix="fallback",
         files={".codex/config.toml": "[sandbox_workspace_write\nnetwork_access = true\n"},
         desc="畸形 TOML（表头未闭合）——RM-4 回退行级匹配仍命中（保守方向）"),
    dict(rule_id="CODEX_BROAD_WRITABLE_ROOTS", tool="codex", kind="positive", dir_suffix="multiline",
         files={".codex/config.toml": 'sandbox_mode = "workspace-write"\n\n[sandbox_workspace_write]\nwritable_roots = [\n  "~",\n  "/",\n]\n'},
         desc="多行数组形式的过宽可写根——RM-4 结构化判定覆盖"),
    dict(rule_id="CODEX_BROAD_WRITABLE_ROOTS", tool="codex", kind="negative", dir_suffix="othertable",
         files={".codex/config.toml": '[sync_tool]\nwritable_roots = ["~", "/"]\n'},
         desc="writable_roots 出现在无关表段——RM-4 结构化判定消除该误报"),
    # RM-5: 压缩单行 JSON 定位与跨行数组匹配
    dict(rule_id="MCP_ENV_HARDCODED_SECRET", tool="mcp", kind="positive", dir_suffix="minified",
         files={"mcp.json": '{"mcpServers":{"tools":{"command":"node","args":["server.js"],'
                            '"env":{"GITHUB_TOKEN":"ghp_' + FAKE[:36] + '","API_KEY":"LiteralApiKey0123456789"}}}}'},
         desc="压缩单行 JSON 双凭据——RM-5 定位断言（成员级列号，测试背书）"),
    dict(rule_id="MCP_FS_ROOT_OVERBROAD", tool="mcp", kind="positive", dir_suffix="multiline",
         files={"mcp.json": '{\n  "mcpServers": {\n    "fs": {\n      "command": "node",\n      "args": [\n        "server.js",\n        "/"\n      ]\n    }\n  }\n}\n'},
         desc="多行 args 数组含文件系统根——RM-5 跨行匹配修复此前漏检"),
    dict(rule_id="MCP_FS_ROOT_OVERBROAD", tool="mcp", kind="negative", dir_suffix="multilinesafe",
         files={"mcp.json": '{\n  "mcpServers": {\n    "fs": {\n      "command": "node",\n      "args": [\n        "server.js",\n        "/home/user/demo"\n      ]\n    }\n  }\n}\n'},
         desc="多行 args 数组为具体子目录——不触发"),
]


def main() -> None:
    corpora = REPO / "corpora"
    # 清空重建，保证与脚本数据一致
    for sub in ("positive", "negative"):
        target = corpora / sub
        if target.exists():
            import shutil

            shutil.rmtree(target)
    for sub in ("positive", "negative"):
        (corpora / sub).mkdir(parents=True, exist_ok=True)

    count = 0

    def write_case(case_dir_rel: list[str], files: dict[str, str], expected: dict) -> None:
        nonlocal count
        case_dir = corpora.joinpath(*case_dir_rel)
        case_dir.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            target_file = case_dir / name
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text(content, encoding="utf-8", newline="\n")
        with (case_dir / "expected.yaml").open("w", encoding="utf-8", newline="\n") as fh:
            yaml.safe_dump(expected, fh, sort_keys=False, allow_unicode=True)
        count += 1

    for case in CASES:
        rule = case["rule_id"]
        tool = case.get("tool", "generic")
        suffix = case.get("dir_suffix", "")

        # 正案例
        if "pos_files" in case:
            files = case["pos_files"]
            primary = next(iter(files))
            expected = {
                "case_id": f"{tool}_{rule}_pos",
                "kind": "positive",
                "description": case["pos_desc"],
                "required": case.get("required") or [{"rule_id": rule, "path": primary}],
            }
            allowed = [{"rule_id": r, "path": p} for r, p in case.get("allowed", [])]
            if allowed:
                expected["allowed"] = allowed
            write_case(["positive", tool, rule], files, expected)

        # 负案例
        if "neg_files" in case:
            expected = {
                "case_id": f"{tool}_{rule}_neg",
                "kind": "negative",
                "description": case["neg_desc"],
                "target_rule_id": case.get("target", rule),
            }
            # 修复（阶段 05）：负案例的 allowed 例外此前只读 neg_allowed，
            # 阶段 02 写入的 allowed= 键被静默丢弃；现回退到 allowed。
            allowed = [{"rule_id": r, "path": p}
                       for r, p in case.get("neg_allowed", case.get("allowed", []))]
            if allowed:
                expected["allowed"] = allowed
            write_case(["negative", tool, rule], case["neg_files"], expected)

        # 独立附加案例（畸形 JSON；v0.2 RM-1..RM-5 回归样本，见 docs/roadmap-v0.2.md）
        if case.get("kind") in ("positive", "negative") and "files" in case:
            kind = case["kind"]
            suffix_name = rule + (f"_{suffix}" if suffix else "")
            if kind == "positive":
                primary = next(iter(case["files"]))
                expected = {
                    "case_id": f"{tool}_{rule}_pos_{suffix}" if suffix else f"{tool}_{rule}_pos",
                    "kind": "positive",
                    "description": case.get("desc", ""),
                    "required": [{"rule_id": rule, "path": primary}],
                }
                subdir = "positive"
            else:
                expected = {
                    "case_id": f"{tool}_{rule}_neg_{suffix}" if suffix else f"{tool}_{rule}_neg",
                    "kind": "negative",
                    "description": case.get("desc", ""),
                    "target_rule_id": case.get("target", rule),
                }
                subdir = "negative"
            write_case([subdir, tool, suffix_name], case["files"], expected)

    rules_payload = [
        {"rule_id": r, "category": c, "tool": t, "severity": s, "verification_status": v}
        for r, c, t, s, v in RULES
    ]
    rules_file = REPO / "rules" / "rule-ids.json"
    rules_file.write_text(json.dumps(rules_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"cases written: {count}; rules: {len(RULES)}")


if __name__ == "__main__":
    main()
