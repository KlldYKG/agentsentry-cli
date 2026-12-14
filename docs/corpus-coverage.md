# corpus-coverage.md — 逐规则正负样本覆盖（阶段 02 生成）

- corpus_version: `v0.2-corpus`
- 生成命令: `corpus_metrics.py --scan-result .tmp/corpus-scan.json --output .tmp/m-full.json --coverage-md docs/corpus-coverage.md --corpus-version v0.2-corpus --scanner-version 0.2.0-dev`

> 本文件由 scripts/corpus_metrics.py --coverage-md 生成，不得手改；缺样本规则见 missing_samples。

| rule_id | tool | category | verification_status | 正样本 | 负样本 | 缺失 |
|---|---|---|---|---|---|---|
| CLAUDE_ALLOW_ALL_MCP_TOOLS | claude_code | ai_config | VERIFIED | `positive/claude_code/CLAUDE_ALLOW_ALL_MCP_TOOLS` | `negative/claude_code/CLAUDE_ALLOW_ALL_MCP_TOOLS` | — |
| CLAUDE_BYPASS_PERMISSIONS_MODE | claude_code | ai_config | VERIFIED | `positive/claude_code/CLAUDE_BYPASS_PERMISSIONS_MODE` | `negative/claude_code/CLAUDE_BYPASS_PERMISSIONS_MODE` | — |
| CLAUDE_ENV_READABLE | claude_code | ai_config | VERIFIED | `positive/claude_code/CLAUDE_ENV_READABLE` | `negative/claude_code/CLAUDE_ENV_READABLE` | — |
| CLAUDE_HOOK_AUTO_APPROVE | claude_code | ai_config | VERIFIED | `positive/claude_code/CLAUDE_HOOK_AUTO_APPROVE` | `negative/claude_code/CLAUDE_HOOK_AUTO_APPROVE` | — |
| CLAUDE_MCP_JSON_PLAINTEXT_URL | claude_code | ai_config | CONSERVATIVE_ASSUMPTION | `positive/claude_code/CLAUDE_MCP_JSON_PLAINTEXT_URL` | `negative/claude_code/CLAUDE_MCP_JSON_PLAINTEXT_URL` | — |
| CLAUDE_OVERBROAD_BASH_ALLOW | claude_code | ai_config | VERIFIED | `positive/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW` | `negative/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW` | — |
| CLAUDE_SETTINGS_LOCAL_COMMITTED | claude_code | ai_config | CONSERVATIVE_ASSUMPTION | `positive/claude_code/CLAUDE_SETTINGS_LOCAL_COMMITTED` | `negative/claude_code/CLAUDE_SETTINGS_LOCAL_COMMITTED` | — |
| CODEX_APPROVAL_POLICY_NEVER | codex | ai_config | VERIFIED | `positive/codex/CODEX_APPROVAL_POLICY_NEVER` | `negative/codex/CODEX_APPROVAL_POLICY_NEVER` | — |
| CODEX_APPROVAL_POLICY_UNTRUSTED | codex | ai_config | VERIFIED | `positive/codex/CODEX_APPROVAL_POLICY_UNTRUSTED` | `negative/codex/CODEX_APPROVAL_POLICY_UNTRUSTED` | — |
| CODEX_AUTO_APPROVAL_REVIEWER | codex | ai_config | CONSERVATIVE_ASSUMPTION | `positive/codex/CODEX_AUTO_APPROVAL_REVIEWER` | `negative/codex/CODEX_AUTO_APPROVAL_REVIEWER` | — |
| CODEX_BROAD_WRITABLE_ROOTS | codex | ai_config | CONSERVATIVE_ASSUMPTION | `positive/codex/CODEX_BROAD_WRITABLE_ROOTS`, `positive/codex/CODEX_BROAD_WRITABLE_ROOTS_multiline` | `negative/codex/CODEX_BROAD_WRITABLE_ROOTS`, `negative/codex/CODEX_BROAD_WRITABLE_ROOTS_othertable` | — |
| CODEX_BYPASS_APPROVALS_SANDBOX | codex | ai_config | VERIFIED | `positive/codex/CODEX_BYPASS_APPROVALS_SANDBOX` | `negative/codex/CODEX_BYPASS_APPROVALS_SANDBOX` | — |
| CODEX_MCP_PLAINTEXT_URL | codex | ai_config | VERIFIED | `positive/codex/CODEX_MCP_PLAINTEXT_URL` | `negative/codex/CODEX_MCP_PLAINTEXT_URL` | — |
| CODEX_NETWORK_ACCESS_OPEN | codex | ai_config | VERIFIED | `positive/codex/CODEX_NETWORK_ACCESS_OPEN`, `positive/codex/CODEX_NETWORK_ACCESS_OPEN_fallback` | `negative/codex/CODEX_NETWORK_ACCESS_OPEN`, `negative/codex/CODEX_NETWORK_ACCESS_OPEN_othertable` | — |
| CODEX_SANDBOX_FULL_ACCESS | codex | ai_config | VERIFIED | `positive/codex/CODEX_SANDBOX_FULL_ACCESS` | `negative/codex/CODEX_SANDBOX_FULL_ACCESS` | — |
| CURSOR_MCP_ENV_SECRET | cursor | ai_config | VERIFIED | `positive/cursor/CURSOR_MCP_ENV_SECRET` | `negative/cursor/CURSOR_MCP_ENV_SECRET` | — |
| CURSOR_MCP_HEADER_SECRET | cursor | ai_config | VERIFIED | `positive/cursor/CURSOR_MCP_HEADER_SECRET` | `negative/cursor/CURSOR_MCP_HEADER_SECRET` | — |
| CURSOR_MCP_JSON_COMMITTED | cursor | ai_config | CONSERVATIVE_ASSUMPTION | `positive/cursor/CURSOR_MCP_JSON_COMMITTED` | `negative/cursor/CURSOR_MCP_JSON_COMMITTED` | — |
| CURSOR_MCP_OAUTH_CLIENT_SECRET | cursor | ai_config | VERIFIED | `positive/cursor/CURSOR_MCP_OAUTH_CLIENT_SECRET` | `negative/cursor/CURSOR_MCP_OAUTH_CLIENT_SECRET` | — |
| CURSOR_MCP_PLAINTEXT_URL | cursor | ai_config | VERIFIED | `positive/cursor/CURSOR_MCP_PLAINTEXT_URL` | `negative/cursor/CURSOR_MCP_PLAINTEXT_URL` | — |
| CURSOR_MCP_UNTRUSTED_REMOTE | cursor | ai_config | VERIFIED | `positive/cursor/CURSOR_MCP_UNTRUSTED_REMOTE` | `negative/cursor/CURSOR_MCP_UNTRUSTED_REMOTE` | — |
| MCP_COMMAND_UNVERIFIED_SOURCE | mcp | ai_config | CONSERVATIVE_ASSUMPTION | `positive/mcp/MCP_COMMAND_UNVERIFIED_SOURCE` | `negative/mcp/MCP_COMMAND_UNVERIFIED_SOURCE` | — |
| MCP_ENVFILE_REFERENCE | mcp | ai_config | CONSERVATIVE_ASSUMPTION | `positive/mcp/MCP_ENVFILE_REFERENCE` | `negative/mcp/MCP_ENVFILE_REFERENCE` | — |
| MCP_ENV_HARDCODED_SECRET | mcp | ai_config | CONSERVATIVE_ASSUMPTION | `positive/mcp/MCP_ENV_HARDCODED_SECRET`, `positive/mcp/MCP_ENV_HARDCODED_SECRET_minified` | `negative/mcp/MCP_ENV_HARDCODED_SECRET` | — |
| MCP_FILE_WITH_SECRETS_COMMITTED | mcp | ai_config | CONSERVATIVE_ASSUMPTION | `positive/mcp/MCP_FILE_WITH_SECRETS_COMMITTED` | `negative/mcp/MCP_FILE_WITH_SECRETS_COMMITTED` | — |
| MCP_FS_ROOT_OVERBROAD | mcp | ai_config | CONSERVATIVE_ASSUMPTION | `positive/mcp/MCP_FS_ROOT_OVERBROAD`, `positive/mcp/MCP_FS_ROOT_OVERBROAD_multiline` | `negative/mcp/MCP_FS_ROOT_OVERBROAD`, `negative/mcp/MCP_FS_ROOT_OVERBROAD_multilinesafe` | — |
| MCP_PLAINTEXT_URL | mcp | ai_config | CONSERVATIVE_ASSUMPTION | `positive/mcp/MCP_PLAINTEXT_URL` | `negative/mcp/MCP_PLAINTEXT_URL`, `negative/mcp/MCP_PLAINTEXT_URL_malformed` | — |
| MCP_UNTRUSTED_REMOTE_HOST | mcp | ai_config | VERIFIED | `positive/mcp/MCP_UNTRUSTED_REMOTE_HOST` | `negative/mcp/MCP_UNTRUSTED_REMOTE_HOST` | — |
| SECRETS_ANTHROPIC_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_ANTHROPIC_API_KEY` | `negative/generic/SECRETS_ANTHROPIC_API_KEY` | — |
| SECRETS_AWS_ACCESS_KEY_ID | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_AWS_ACCESS_KEY_ID`, `positive/generic/SECRETS_AWS_ACCESS_KEY_ID_asia` | `negative/generic/SECRETS_AWS_ACCESS_KEY_ID`, `negative/generic/SECRETS_AWS_ACCESS_KEY_ID_asiabad` | — |
| SECRETS_AWS_SECRET_ACCESS_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_AWS_SECRET_ACCESS_KEY` | `negative/generic/SECRETS_AWS_SECRET_ACCESS_KEY` | — |
| SECRETS_GENERIC_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_GENERIC_API_KEY` | `negative/generic/SECRETS_GENERIC_API_KEY` | — |
| SECRETS_GENERIC_PASSWORD | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_GENERIC_PASSWORD` | `negative/generic/SECRETS_GENERIC_PASSWORD` | — |
| SECRETS_GENERIC_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_GENERIC_TOKEN` | `negative/generic/SECRETS_GENERIC_TOKEN` | — |
| SECRETS_GITHUB_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_GITHUB_TOKEN`, `positive/generic/SECRETS_GITHUB_TOKEN_ghs`, `positive/generic/SECRETS_GITHUB_TOKEN_ghu` | `negative/generic/SECRETS_GITHUB_TOKEN`, `negative/generic/SECRETS_GITHUB_TOKEN_shortgh` | — |
| SECRETS_GITLAB_PAT | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_GITLAB_PAT` | `negative/generic/SECRETS_GITLAB_PAT` | — |
| SECRETS_GOOGLE_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_GOOGLE_API_KEY` | `negative/generic/SECRETS_GOOGLE_API_KEY` | — |
| SECRETS_HIGH_ENTROPY_ASSIGNMENT | generic | secret | CONSERVATIVE_ASSUMPTION | `positive/generic/SECRETS_HIGH_ENTROPY_ASSIGNMENT` | `negative/generic/SECRETS_HIGH_ENTROPY_ASSIGNMENT` | — |
| SECRETS_HUGGINGFACE_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_HUGGINGFACE_TOKEN` | `negative/generic/SECRETS_HUGGINGFACE_TOKEN` | — |
| SECRETS_JWT | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_JWT` | `negative/generic/SECRETS_JWT` | — |
| SECRETS_MONGODB_SRV_URI | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_MONGODB_SRV_URI`, `positive/generic/SECRETS_MONGODB_SRV_URI_useronly` | `negative/generic/SECRETS_MONGODB_SRV_URI` | — |
| SECRETS_MYSQL_URI | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_MYSQL_URI`, `positive/generic/SECRETS_MYSQL_URI_useronly` | `negative/generic/SECRETS_MYSQL_URI` | — |
| SECRETS_NPM_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_NPM_TOKEN` | `negative/generic/SECRETS_NPM_TOKEN` | — |
| SECRETS_OPENAI_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_OPENAI_API_KEY` | `negative/generic/SECRETS_OPENAI_API_KEY` | — |
| SECRETS_OPENROUTER_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_OPENROUTER_API_KEY` | `negative/generic/SECRETS_OPENROUTER_API_KEY` | — |
| SECRETS_POSTGRES_URI | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_POSTGRES_URI`, `positive/generic/SECRETS_POSTGRES_URI_useronly` | `negative/generic/SECRETS_POSTGRES_URI` | — |
| SECRETS_PRIVATE_KEY_BLOCK | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_PRIVATE_KEY_BLOCK` | `negative/generic/SECRETS_PRIVATE_KEY_BLOCK` | — |
| SECRETS_PYPI_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_PYPI_TOKEN` | `negative/generic/SECRETS_PYPI_TOKEN` | — |
| SECRETS_SENDGRID_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_SENDGRID_API_KEY` | `negative/generic/SECRETS_SENDGRID_API_KEY` | — |
| SECRETS_SLACK_APP_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_SLACK_APP_TOKEN` | `negative/generic/SECRETS_SLACK_APP_TOKEN` | — |
| SECRETS_SLACK_BOT_TOKEN | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_SLACK_BOT_TOKEN` | `negative/generic/SECRETS_SLACK_BOT_TOKEN` | — |
| SECRETS_STRIPE_SECRET_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_STRIPE_SECRET_KEY` | `negative/generic/SECRETS_STRIPE_SECRET_KEY` | — |
| SECRETS_TWILIO_API_KEY | generic | secret | NOT_APPLICABLE | `positive/generic/SECRETS_TWILIO_API_KEY` | `negative/generic/SECRETS_TWILIO_API_KEY` | — |

**缺样本报警**：无——全部规则均有 ≥1 正样本与 ≥1 负样本。
