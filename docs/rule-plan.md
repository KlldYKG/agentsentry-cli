# rule-plan.md — AgentSentry v0.1 规则计划（阶段 01 冻结数量与目标，阶段 04/05 实现）

> 证据纪律：**证据状态** 三值——
> `VERIFIED` = 阶段 00 已核实（见 docs/00-research.md，含官方 URL）；
> `PARTIAL` = 官方文档部分核实，剩余语义在 U1–U6 复验前只能按保守提示（info/low）设计；
> `PENDING_EVIDENCE` = 密钥格式规则，阶段 00 调研范围未含密钥格式官方文档，**实现前（阶段 04）必须逐条附官方格式依据链接并标注核实日期，未附依据的规则不得进入语料 required 集合**。
> 所有 UNVERIFIED/PARTIAL 项不得写成已核实事实，不得设计为高风险阻断规则。

## 1. 密钥规则（≥20，阶段 04 实现）

目标文件范围：AI 配置、`.env*`、提示词/Skill 文件及一般文本文件；高熵兜底仅在方案限定范围内使用（contracts.md 第 9 节红线）。

| # | rule_id | 目标格式（虚构样本） | 严重度 | 证据状态 |
|---|---|---|---|---|
| 1 | SECRETS_AWS_ACCESS_KEY_ID | `AKIA`+16 大写字母数字 | high | PENDING_EVIDENCE |
| 2 | SECRETS_AWS_SECRET_ACCESS_KEY | 键名含 `aws_secret_access_key` 的赋值 | high | PENDING_EVIDENCE |
| 3 | SECRETS_GITHUB_TOKEN | `ghp_`/`gho_`/`ghs_`/`github_pat_` 前缀 | high | PENDING_EVIDENCE |
| 4 | SECRETS_GITLAB_PAT | `glpat-` 前缀 | high | PENDING_EVIDENCE |
| 5 | SECRETS_SLACK_BOT_TOKEN | `xoxb-` 前缀 | high | PENDING_EVIDENCE |
| 6 | SECRETS_SLACK_APP_TOKEN | `xapp-` 前缀 | high | PENDING_EVIDENCE |
| 7 | SECRETS_OPENAI_API_KEY | `sk-` / `sk-proj-` 前缀 | high | PENDING_EVIDENCE |
| 8 | SECRETS_ANTHROPIC_API_KEY | `sk-ant-` 前缀 | high | PENDING_EVIDENCE |
| 9 | SECRETS_GOOGLE_API_KEY | `AIza` 前缀 | high | PENDING_EVIDENCE |
| 10 | SECRETS_HUGGINGFACE_TOKEN | `hf_` 前缀 | high | PENDING_EVIDENCE |
| 11 | SECRETS_OPENROUTER_API_KEY | `sk-or-` 前缀 | high | PENDING_EVIDENCE |
| 12 | SECRETS_STRIPE_SECRET_KEY | `sk_live_` / `sk_test_` 前缀 | high | PENDING_EVIDENCE |
| 13 | SECRETS_SENDGRID_API_KEY | `SG.` 前缀 | high | PENDING_EVIDENCE |
| 14 | SECRETS_TWILIO_API_KEY | `SK` + 32 hex（键名语义辅助） | medium | PENDING_EVIDENCE |
| 15 | SECRETS_NPM_TOKEN | `npm_` 前缀 | high | PENDING_EVIDENCE |
| 16 | SECRETS_PYPI_TOKEN | `pypi-` 前缀 | high | PENDING_EVIDENCE |
| 17 | SECRETS_MONGODB_SRV_URI | `mongodb+srv://user:password@` 连接串 | critical | PENDING_EVIDENCE |
| 18 | SECRETS_POSTGRES_URI | `postgres://`/`postgresql://` 带凭据连接串 | critical | PENDING_EVIDENCE |
| 19 | SECRETS_MYSQL_URI | `mysql://` 带凭据连接串 | critical | PENDING_EVIDENCE |
| 20 | SECRETS_PRIVATE_KEY_BLOCK | `-----BEGIN ... PRIVATE KEY-----` 仅报头标识，不读正文 | critical | PENDING_EVIDENCE |
| 21 | SECRETS_JWT | `eyJ` 头 + `.` 分段三段式 | high | PENDING_EVIDENCE |
| 22 | SECRETS_GENERIC_API_KEY | 键名含 `api_key`/`apikey` 且值为高置信字面量 | high | PENDING_EVIDENCE |
| 23 | SECRETS_GENERIC_TOKEN | 键名含 `token` 且值为高置信字面量 | medium | PENDING_EVIDENCE |
| 24 | SECRETS_GENERIC_PASSWORD | 键名含 `password`/`passwd` 且值为字面量（非占位符/引用） | medium | PENDING_EVIDENCE |

共 24 条 ≥ 20。规则 22–24 属"受限通用规则"：仅作用于 AI 配置 / `.env*` / 提示词/Skill 文件中语义明确的赋值行，配占位符、环境变量引用、模板表达式、明显示例值排除清单（阶段 04 细化，写入 docs/rules/secrets.md）。

## 2. AI 配置规则（四类 × ≥6，阶段 05 实现）

### 2.1 Claude Code（tool=claude_code；依据 docs/00-research.md 第 1 节）

| # | rule_id | 触发目标 | 严重度 | 证据状态 |
|---|---|---|---|---|
| 1 | CLAUDE_BYPASS_PERMISSIONS_MODE | 配置/脚本启用 `bypassPermissions` 类免审批模式 | high | VERIFIED（permissions 页） |
| 2 | CLAUDE_OVERBROAD_BASH_ALLOW | `permissions.allow` 含裸 `Bash` 或全通配 `Bash(*)` 类规则 | high | VERIFIED（settings 示例核实规则语法） |
| 3 | CLAUDE_HOOK_AUTO_APPROVE | hooks 输出 `behavior: allow` 自动批准工具调用 | medium | VERIFIED（hooks-guide） |
| 4 | CLAUDE_ALLOW_ALL_MCP_TOOLS | `mcp__*` / 裸服务器通配 allow 规则 | medium | VERIFIED（permissions 页 MCP 规则语法） |
| 5 | CLAUDE_ENV_READABLE | 项目 settings 无 `Read(./.env*)` deny 而存在 .env 文件 | low | VERIFIED（官方示例含该 deny 用法；"缺失即建议"为保守推断，标 low） |
| 6 | CLAUDE_SETTINGS_LOCAL_COMMITTED | `.claude/settings.local.json` 被版本控制跟踪 | medium | PARTIAL（文件语义已核实；跟踪判断只读实现，U 清单外） |
| 7 | CLAUDE_MCP_JSON_PLAINTEXT_URL | `.mcp.json` 中 `url` 为 `http://` 明文 | low | PARTIAL（.mcp.json 官方全文待 U1 复验；仅保守提示） |

### 2.2 Codex（tool=codex；依据第 2 节）

| # | rule_id | 触发目标 | 严重度 | 证据状态 |
|---|---|---|---|---|
| 1 | CODEX_BYPASS_APPROVALS_SANDBOX | `--dangerously-bypass-approvals-and-sandbox`/`--yolo` 出现在脚本或配置 | critical | VERIFIED（agent-approvals-security） |
| 2 | CODEX_APPROVAL_POLICY_NEVER | `approval_policy = "never"` | high | VERIFIED（requirements.toml 禁用示例证实取值存在） |
| 3 | CODEX_SANDBOX_FULL_ACCESS | `sandbox_mode = "danger-full-access"` | critical | VERIFIED（openai.com 安全页 allowed_sandbox_modes 排除项） |
| 4 | CODEX_NETWORK_ACCESS_OPEN | `[sandbox_workspace_write] network_access = true` | high | VERIFIED（agent-approvals-security） |
| 5 | CODEX_BROAD_WRITABLE_ROOTS | `writable_roots` 含 `~`、`/` 等过宽路径 | medium | PARTIAL（字段已核实；"过宽"判定阈值为保守假设） |
| 6 | CODEX_AUTO_APPROVAL_REVIEWER | `approvals_reviewer = "auto_review"` 自动批准 | low | VERIFIED（存在性）；影响程度表述保守 |
| 7 | CODEX_MCP_PLAINTEXT_URL | `[mcp_servers.*]` 远程 `url` 为 `http://` | low | PARTIAL（表名细节待 U2 复验；仅保守提示） |

### 2.3 Cursor（tool=cursor；依据第 3 节）

| # | rule_id | 触发目标 | 严重度 | 证据状态 |
|---|---|---|---|---|
| 1 | CURSOR_MCP_HEADER_SECRET | `headers` 中硬编码 `Authorization: Bearer <字面量>` 类凭据 | high | VERIFIED（headers 字段 + 官方建议用 env 插值） |
| 2 | CURSOR_MCP_OAUTH_CLIENT_SECRET | `auth.CLIENT_SECRET` 为硬编码字面量 | high | VERIFIED（官方示例推荐 `${env:}` 插值） |
| 3 | CURSOR_MCP_PLAINTEXT_URL | `url` 为 `http://` 明文 | medium | VERIFIED（url 字段） |
| 4 | CURSOR_MCP_ENV_SECRET | `env` 值为高置信字面量凭据而非 `${env:}` 插值 | high | VERIFIED（env 字段 + 官方安全建议） |
| 5 | CURSOR_MCP_AUTORUN_HINT | 存在 auto-run/Yolo 免询问使用的保守提示 | info | PARTIAL（行为已核实；存储位置 UNVERIFIED → 不做确定性判定，仅提示用户自查） |
| 6 | CURSOR_MCP_UNTRUSTED_REMOTE | 远程 `url` 指向非本地端点，提示确认来源 | low | VERIFIED（官方 Security considerations："verify the source"） |
| 7 | CURSOR_MCP_JSON_COMMITTED | `.cursor/mcp.json` 被跟踪且 env 含凭据样式值 | medium | PARTIAL（跟踪判断只读；官方未直接写"勿提交"，依安全建议保守推断） |

### 2.4 通用 MCP（tool=mcp；依据第 4 节，含"规范不定义客户端配置文件格式"边界）

| # | rule_id | 触发目标 | 严重度 | 证据状态 |
|---|---|---|---|---|
| 1 | MCP_ENV_HARDCODED_SECRET | `mcpServers.*.env` 值为高置信字面量凭据 | high | PARTIAL（mcpServers 为客户端事实惯例非规范定义 → 规则本身保守，按 Cursor/Claude 官方建议佐证） |
| 2 | MCP_PLAINTEXT_URL | 远程 `url` 为 `http://` | medium | PARTIAL（同上边界；传输安全性提示） |
| 3 | MCP_UNTRUSTED_REMOTE_HOST | `url` 指向非本地主机 → 提示确认服务器来源与工具描述不可信原则 | info | VERIFIED（MCP 规范安全原则：工具描述视为不可信、须经用户同意） |
| 4 | MCP_COMMAND_UNVERIFIED_SOURCE | `command` 为 `npx`/`uvx` 等拉取任意包的执行方式 | low | PARTIAL（官方安全原则佐证"验证来源"；具体包信誉不做判定） |
| 5 | MCP_FS_ROOT_OVERBROAD | args 将文件系统根/家目录整体授予（如 filesystem server 指向 `/` 或 `~`） | medium | PARTIAL（保守假设；无官方逐字段语义） |
| 6 | MCP_FILE_WITH_SECRETS_COMMITTED | mcpServers JSON 被跟踪且含凭据样式 env 值 | medium | PARTIAL（跟踪判断只读；依据各客户端官方安全建议） |
| 7 | MCP_ENVFILE_REFERENCE | `envFile` 指向 `.env`（提示确认该文件不入库） | info | PARTIAL（envFile 字段仅 Cursor 文档核实；其他客户端 UNVERIFIED → 仅保守提示） |

四类合计 7+7+7+7 = 28 条 ≥ 4×6。

## 3. 数量与状态汇总

| 类别 | 数量 | VERIFIED | PARTIAL | PENDING_EVIDENCE |
|---|---|---|---|---|
| 密钥 | 24 | 0 | 0 | 24 |
| Claude Code | 7 | 4 | 3 | 0 |
| Codex | 7 | 4 | 3 | 0 |
| Cursor | 7 | 4 | 3 | 0 |
| 通用 MCP | 7 | 1 | 6 | 0 |
| **合计** | **52** | 13 | 15 | 24 |

- 密钥规则全部 PENDING_EVIDENCE 是诚实结论：阶段 00 调研范围为 AI 配置语义与 SARIF，未核验各厂商令牌格式文档；阶段 04 实现时逐条附官方链接并记核实日期，未附依据的规则不得进入 required 集合（不得伪装已核实）；
- PARTIAL 规则一律 info/low/medium 且不阻断，U1–U6 复验后按结果调整；
- 本计划的 rule_id 冻结后，阶段 02 语料与阶段 04/05 实现必须使用完全相同的 ID；变更需同步样本与文档（方案衔接条款）。
