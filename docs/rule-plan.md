# rule-plan.md — AgentSentry v0.1 规则计划（阶段 01 冻结数量与目标，阶段 04/05 实现）

> **证据状态四值（P0-1，冻结）**：
> `VERIFIED` = 官方资料直接支持该字段语义和风险判断；
> `CONSERVATIVE_ASSUMPTION` = 基于官方安全原则作出的保守提示（严重度上限 medium）；
> `UNVERIFIED` = 字段或语义尚未核实，仅低置信提示（仅 info/low，永不阻断 CI）；
> `NOT_APPLICABLE` = 不依赖客户端官方语义（密钥格式规则；官方格式依据在阶段 04 逐条附上）。
> **严重度理由独立于证据状态**：每条规则的 severity_rationale 说明风险等级依据，不以"官方文档存在"替代。
> **适用版本**：当前全部 unknown（空列表 + notes 说明），阶段 05 复验 U1–U6 时补充，不猜测。
> 旧标注（VERIFIED/PARTIAL/PENDING_EVIDENCE）映射见 docs/differentiation.md 第 5 节。
> 正负样本计划路径约定：`corpora/positive/<tool>/<RULE_ID>/` 与 `corpora/negative/<tool>/<RULE_ID>/`（阶段 02 落地；契约见 docs/corpus-contract.md）。

## 1. 密钥规则（25 条 ≥ 20，阶段 04 实现）

> **阶段 04 修订（2026-12-09）**：新增第 25 条 `SECRETS_HIGH_ENTROPY_ASSIGNMENT`（受限高熵兜底）。理由：执行方案 v0.1 能力清单明确要求"≥20 条高置信规则 **+ 受限的高熵兜底**"，此前 rule-plan 遗漏该兜底规则本身；兜底为启发式，按 P0-1 定级 CONSERVATIVE_ASSUMPTION（严重度上限 medium，默认不阻断 CI）。

统一属性（除兜底外）：verification_status = **NOT_APPLICABLE**；applicable_tools = `["*"]`；applicable_versions = unknown（notes：格式随厂商演进，实现时以当时官方格式文档为准）；verified_at = unknown（待阶段 04 附格式依据后填写）。样本计划：每条 `corpora/positive/generic/<RULE_ID>/` + `corpora/negative/generic/<RULE_ID>/` 各 ≥1；负样本须覆盖该规则的典型误报源（占位符、示例值、文档引用）。

| rule_id | 目标格式（虚构样本） | 严重度 | severity_rationale（理由） | 修复方向 |
|---|---|---|---|---|
| SECRETS_AWS_ACCESS_KEY_ID | `AKIA`+16 大写字母数字 | high | 长期访问密钥 ID，泄露可与其 secret 配对使用 | 撤销轮换，改 IAM 角色或密钥管理器 |
| SECRETS_AWS_SECRET_ACCESS_KEY | 键名含 `aws_secret_access_key` 的赋值 | critical | 40 位 secret 为账户级凭据，可完全操作云资源 | 立即轮换并审计云日志 |
| SECRETS_GITHUB_TOKEN | `ghp_`/`gho_`/`ghs_`/`github_pat_` 前缀 | high | 仓库/组织读写凭据 | 撤销 token，最小权限重建 |
| SECRETS_GITLAB_PAT | `glpat-` 前缀 | high | 仓库/registry 访问凭据 | 撤销重建，限制 scope |
| SECRETS_SLACK_BOT_TOKEN | `xoxb-` 前缀 | high | 工作区消息读写能力 | 撤销并轮换，限制 scope |
| SECRETS_SLACK_APP_TOKEN | `xapp-` 前缀 | high | 应用级 socket 凭据 | 撤销重建 |
| SECRETS_OPENAI_API_KEY | `sk-`/`sk-proj-` 前缀 | high | 可消费计费 API 与读取组织资源 | 撤销重建，设置用量上限 |
| SECRETS_ANTHROPIC_API_KEY | `sk-ant-` 前缀 | high | 可消费计费 API | 撤销重建 |
| SECRETS_GOOGLE_API_KEY | `AIza` 前缀 | high | 云服务 API 访问凭据 | 轮换并加来源限制 |
| SECRETS_HUGGINGFACE_TOKEN | `hf_` 前缀 | high | 模型/私有仓库访问 | 撤销重建 |
| SECRETS_OPENROUTER_API_KEY | `sk-or-` 前缀 | high | 多模型计费代理凭据 | 撤销重建 |
| SECRETS_STRIPE_SECRET_KEY | `sk_live_`/`sk_test_` 前缀 | high | 支付账户操作能力（live 更甚） | 轮换，限制 API 权限 |
| SECRETS_SENDGRID_API_KEY | `SG.` 前缀 | high | 邮件发送能力，易被滥用钓鱼 | 撤销重建，限制 scope |
| SECRETS_TWILIO_API_KEY | `SK`+32 hex（键名语义辅助） | medium | 需键名语义佐证，单凭格式置信度较低 | 撤销重建 |
| SECRETS_NPM_TOKEN | `npm_` 前缀 | high | 可发布任意包（供应链风险） | 撤销重建，启用 2FA 发布 |
| SECRETS_PYPI_TOKEN | `pypi-` 前缀 | high | 可发布任意包（供应链风险） | 撤销重建，启用可信发布 |
| SECRETS_MONGODB_SRV_URI | `mongodb+srv://user[:password]@` 连接串（v0.2 起含 user@host 无密码形态，RM-3） | critical | 连接串内嵌数据库凭据 | 改用密钥管理器，限制网络访问 |
| SECRETS_POSTGRES_URI | `postgres://`/`postgresql://` 带凭据（user:pass@host 或 user@host，RM-3） | critical | 同上 | 同上 |
| SECRETS_MYSQL_URI | `mysql://` 带凭据（同上口径） | critical | 同上 | 同上 |
| SECRETS_PRIVATE_KEY_BLOCK | `-----BEGIN ... PRIVATE KEY-----` 仅报头标识，不读正文 | critical | 私钥本体即最高价值凭据 | 确认密钥未泄露并轮换 |
| SECRETS_JWT | `eyJ` 头 + 三段式 | high | 可能携带长期有效会话/服务凭据 | 作废会话，缩短有效期 |
| SECRETS_GENERIC_API_KEY | 键名含 `api_key`/`apikey` 且值为高置信字面量 | high | 通用兜底：语义明确的 API 凭据赋值 | 按服务方轮换 |
| SECRETS_GENERIC_TOKEN | 键名含 `token` 且值为字面量 | medium | 语义较宽，置信度中 | 按服务方轮换 |
| SECRETS_GENERIC_PASSWORD | 键名含 `password`/`passwd` 且为字面量 | medium | 语义较宽，置信度中 | 改用密钥管理器 |
| SECRETS_HIGH_ENTROPY_ASSIGNMENT | 键名含 secret/token/key/password/credential 语义 + 高熵（≥4.0 bits）+ ≥3 字符类 + 长度 ≥28，仅限 AI 配置/.env*/提示词/Skill 文件 | medium | 启发式兜底，无官方语义依赖，保守定级 | 按服务方轮换 |

**阶段 04 强制前提**：上表 24 条规则实现前必须逐条附**官方格式依据链接与核实日期**（写入 docs/rules/secrets.md 与规则数据文件）；未附依据的规则不得进入语料 required 集合。规则 22–24 为受限通用规则：仅作用于 AI 配置、`.env*`、提示词/Skill 文件中语义明确的赋值行，配占位符/环境变量引用/模板表达式/明显示例值排除清单。

## 2. Claude Code（tool=claude_code，7 条 ≥ 6）

applicable_versions 统一 = unknown（notes：官方文档未声明字段级最低版本；U1/U4 已于 2026-12-09 复验（见 00-research.md §7），版本范围留待阶段 09/10 以发布日官方文档为准复核，不猜测）。

| rule_id | 目标字段/触发条件 | 严重度 | severity_rationale | 状态 | 来源 | 样本计划（负样本边界） | 修复方向 |
|---|---|---|---|---|---|---|---|
| CLAUDE_BYPASS_PERMISSIONS_MODE | 配置/脚本启用 `bypassPermissions` 类免审批模式 | high | 免审批模式使任意工具调用不经确认执行，直接影响主机与代码安全 | VERIFIED | https://code.claude.com/docs/en/permissions | 正：settings 含该模式；负：default/acceptEdits 模式（正常提示模式不算） | 改用 default 模式，对高危工具用 deny/ask |
| CLAUDE_OVERBROAD_BASH_ALLOW | `permissions.allow` 含裸 `Bash` 或全通配 `Bash(*)` 类规则 | high | 允许全部 shell 命令 = 任意代码执行白名单 | VERIFIED | https://docs.claude.com/zh-CN/docs/claude-code/settings | 正：`"Bash"`/`"Bash(*)"`；负：`"Bash(npm run lint)"` 等具体命令（官方推荐写法） | 收窄为具体命令模式 |
| CLAUDE_HOOK_AUTO_APPROVE | hooks 输出 `behavior: allow` 自动批准工具调用 | medium | hook 自动批准降低人工把关频率，但官方明确 deny 规则仍优先，风险有界 | VERIFIED | https://docs.claude.com/zh-TW/docs/claude-code/hooks-guide | 正：hook 配置 behavior allow；负：无 hook 或仅记录型 hook | 限制 matcher 范围，保留 deny 优先 |
| CLAUDE_ALLOW_ALL_MCP_TOOLS | `mcp__*` 或裸服务器通配 allow 规则 | medium | 通配放行全部 MCP 工具，扩大第三方工具攻击面 | VERIFIED | https://code.claude.com/docs/en/permissions | 正：`mcp__*`；负：`mcp__server__tool` 单工具规则 | 按工具粒度授权 |
| CLAUDE_ENV_READABLE | 项目 settings 无 `Read(./.env*)` deny 而工作区存在 .env | low | 官方示例直接给出该 deny 用法；"缺失即建议"属保守推断，故 low | VERIFIED | https://docs.claude.com/zh-CN/docs/claude-code/settings | 正：无 deny+有 .env；负：含 deny 规则的 settings | 添加 deny 规则 |
| CLAUDE_SETTINGS_LOCAL_COMMITTED | `.claude/settings.local.json` 被版本控制跟踪 | medium | 官方定义其为本地不入库文件；"被跟踪=风险"为保守推断（可能含个人路径/偏好） | CONSERVATIVE_ASSUMPTION | https://docs.claude.com/zh-CN/docs/claude-code/settings | 正：本地文件被跟踪（只读判断）；负：.gitignore 已排除 | 加入 .gitignore |
| CLAUDE_MCP_JSON_PLAINTEXT_URL | `.mcp.json` 中 `url` 为 `http://` 明文 | low | 明文传输可被截获；`.mcp.json` 形状与 url 字段经 U1 复验核实（2026-12-09） | VERIFIED | https://code.claude.com/docs/en/mcp | 正：http url；负：https url | 改用 https |

## 3. Codex（tool=codex，7 条 ≥ 6）

applicable_versions 统一 = unknown（notes：U2 已于 2026-12-09 复验（approval_policy/sandbox_mode 完整枚举见 00-research.md §7）；版本范围留待阶段 09/10 复核，不猜测）。

| rule_id | 目标字段/触发条件 | 严重度 | severity_rationale | 状态 | 来源 | 样本计划（负样本边界） | 修复方向 |
|---|---|---|---|---|---|---|---|
| CODEX_BYPASS_APPROVALS_SANDBOX | `--dangerously-bypass-approvals-and-sandbox`/`--yolo` | critical | 官方明示"无沙盒无审批，不推荐"，是最高自主权开关 | VERIFIED | https://developers.openai.com/codex/agent-approvals-security | 正：脚本/别名含该 flag；负：`--sandbox workspace-write` 类正常调用 | 移除 flag，用 read-only/workspace-write |
| CODEX_APPROVAL_POLICY_NEVER | `approval_policy = "never"` | high | 官方在 managed requirements 中将其列为禁用项，属高风险取值 | VERIFIED | https://developers.openai.com/codex/agent-approvals-security | 正：never；负：on-request | 改 on-request |
| CODEX_SANDBOX_FULL_ACCESS | `sandbox_mode = "danger-full-access"` | critical | 官方安全页将其列为 allowed_sandbox_modes 之外的排除项 | VERIFIED | https://openai.com/zh-Hant/index/running-codex-safely | 正：danger-full-access；负：read-only/workspace-write | 改 read-only/workspace-write |
| CODEX_NETWORK_ACCESS_OPEN | `[sandbox_workspace_write] network_access = true`（v0.2 RM-4：tomllib 结构化判定，仅该表段；解析失败回退行级） | high | 沙盒内放开出站网络，扩大数据外传面 | VERIFIED | https://developers.openai.com/codex/agent-approvals-security | 正：network_access=true；负：缺省（默认关）或 false | 保持默认关闭，按需加域名白名单 |
| CODEX_BROAD_WRITABLE_ROOTS | `writable_roots` 含精确 `~` 或 `/`（v0.2 RM-4：结构化判定，仅 [sandbox_workspace_write] 表段） | medium | 字段语义已核实；"过宽"判定阈值为保守假设（官方未定义标准） | CONSERVATIVE_ASSUMPTION | https://developers.openai.com/codex/agent-approvals-security | 正：`~`/`/`；负：`~/development` 类显式项目目录（官方示例） | 收窄到具体项目目录 |
| CODEX_AUTO_APPROVAL_REVIEWER | `approvals_reviewer = "auto_review"` | low | 自动批准子代理减少人工打断；存在性已核实，影响程度表述保守 | CONSERVATIVE_ASSUMPTION | https://openai.com/zh-Hant/index/running-codex-safely | 正：auto_review；负：缺省/人工审阅 | 了解其行为后按需关闭 |
| CODEX_MCP_PLAINTEXT_URL | `[mcp_servers.*]` 远程 `url` 为 `http://` | low | 明文传输；`[mcp_servers]` 配置面经 U2 复验核实（2026-12-09） | VERIFIED | https://developers.openai.com/codex/config-file/config-basic | 正：http url；负：https url | 改用 https |
| CODEX_APPROVAL_POLICY_UNTRUSTED | `approval_policy = "untrusted"` | low | 官方明示该取值**已停用**且可能导致客户端无法启动——属配置正确性/可用性风险而非新增授权 | VERIFIED | https://developers.openai.com/codex/agent-approvals-security | 正：untrusted；负：on-request/on-failure/never | 按官方迁移指引改为 `sandbox_mode = "read-only"` + `approval_policy = "on-request"` |

> **阶段 05 修订（2026-12-09）**：① U2 复验后新增第 8 条 Codex 规则 `CODEX_APPROVAL_POLICY_UNTRUSTED`（官方安全页明示该值已停用、可致客户端无法启动；正式核实记录见 00-research.md §7）；② `CODEX_MCP_PLAINTEXT_URL` 升级 VERIFIED（U2 核实 `[mcp_servers]` 配置面）。Codex 类 7→8 条。

## 4. Cursor（tool=cursor，6 条 ≥ 6）

applicable_versions 统一 = unknown（notes：U3 已于 2026-12-09 复验——auto-run 为 UI 设置/SDK permissions.json，不在 mcp.json 内；版本范围不猜测）。

> **阶段 02 修订（2026-12-09）**：原第 7 条 `CURSOR_MCP_AUTORUN_HINT`（auto-run/Yolo 保守提示）移除。理由：官方仅核实了免询问行为本身，其配置存储位置 UNVERIFIED（U3），**不存在可核实的文件级触发语义**；为它构造"占位正样本"等于伪造检出，违反 P0-2 可复现原则。该主题降级为文档提示（写入 docs/rules/ai-configs.md 与 explain 输出），不作为规则。Cursor 类保持 6 条达标。

| rule_id | 目标字段/触发条件 | 严重度 | severity_rationale | 状态 | 来源 | 样本计划（负样本边界） | 修复方向 |
|---|---|---|---|---|---|---|---|
| CURSOR_MCP_HEADER_SECRET | `headers` 中硬编码 `Authorization: Bearer <字面量>` | high | 请求头明文凭据，泄露即第三方服务身份 | VERIFIED | https://cursor.com/docs/mcp（headers 字段 + 插值建议） | 正：硬编码 Bearer；负：`${env:TOKEN}` 插值（官方推荐） | 改 `${env:}` 插值 |
| CURSOR_MCP_OAUTH_CLIENT_SECRET | `auth.CLIENT_SECRET` 为硬编码字面量 | high | 官方示例明示推荐 `${env:}` 插值而非硬编码 | VERIFIED | https://cursor.com/docs/mcp | 正：硬编码 CLIENT_SECRET；负：`${env:}` 插值 | 改 env 插值 |
| CURSOR_MCP_PLAINTEXT_URL | 远程 `url` 为 `http://` | medium | 明文传输可被中间人截获 MCP 流量 | VERIFIED | https://cursor.com/docs/mcp（url 字段） | 正：http；负：https | 改 https |
| CURSOR_MCP_ENV_SECRET | `env` 值为高置信字面量凭据而非插值 | high | 官方安全建议：用受限 API key 并经配置传递；硬编码泄露面大 | VERIFIED | https://docs.cursor.com/en/context/model-context-protocol | 正：字面量凭据；负：`${env:}` 或非凭据值（如 `1`、`true`、路径） | 改 env 插值 |
| CURSOR_MCP_UNTRUSTED_REMOTE | 远程 `url` 指向非本地端点 | low | 官方 Security considerations 明示"验证来源"；未知端点默认仅 info/low 提示 | VERIFIED | https://docs.cursor.com/en/context/model-context-protocol | 正：非 localhost url；负：`https://localhost:8443/mcp` 等本地端点 | 确认服务器来源与代码 |
| CURSOR_MCP_JSON_COMMITTED | `.cursor/mcp.json` 被跟踪且 env 含凭据样式值 | medium | 官方未直书"勿提交"，依安全建议保守推断；跟踪判断只读 | CONSERVATIVE_ASSUMPTION | https://docs.cursor.com/en/context/model-context-protocol | 正：被跟踪+凭据 env；负：未被跟踪或 env 无凭据 | 加入 .gitignore，改 env 插值 |

## 5. 通用 MCP（tool=mcp，7 条 ≥ 6）

**边界前提（阶段 00 已核实）**：MCP 规范本身不定义客户端配置文件格式；`mcpServers` JSON 形状是 Claude Code/Cursor/Claude Desktop 的事实惯例，Codex 用 TOML。因此通用 MCP 规则以 `mcpServers` JSON 文件为解析对象，状态多为 CONSERVATIVE_ASSUMPTION（依托规范安全原则与客户端官方建议）。

applicable_versions 统一 = unknown（notes：U5 已于 2026-12-09 复验——registry server.json 为发布清单而非客户端配置，边界不变；版本范围不猜测）。

| rule_id | 目标字段/触发条件 | 严重度 | severity_rationale | 状态 | 来源 | 样本计划（负样本边界） | 修复方向 |
|---|---|---|---|---|---|---|---|
| MCP_ENV_HARDCODED_SECRET | `mcpServers.*.env` 值为高置信字面量凭据 | medium | 凭据硬编码泄露面大；但 mcpServers 形状为事实惯例而非规范字段——阶段 05 修正：规划期 high 与 CONSERVATIVE_ASSUMPTION 上限矛盾，由上限测试暴露后按纪律降级 medium | CONSERVATIVE_ASSUMPTION | https://modelcontextprotocol.io/specification/2025-06-18（安全原则）+ cursor.com/docs/mcp | 正：env 含字面量凭据；负：`${env:}` 插值/非凭据值 | 改 env 插值 |
| MCP_PLAINTEXT_URL | 远程 `url` 为 `http://` | medium | 明文传输 MCP 流量可被截获 | CONSERVATIVE_ASSUMPTION | https://modelcontextprotocol.io/specification/2025-06-18 | 正：http；负：https | 改 https |
| MCP_UNTRUSTED_REMOTE_HOST | `url` 指向非本地主机 | info | 规范原文：工具描述视为不可信、调用须经用户同意——直接支持"确认来源"提示 | VERIFIED | https://modelcontextprotocol.io/specification/2025-06-18 | 正：非 localhost url；负：localhost url | 验证服务器来源与代码 |
| MCP_COMMAND_UNVERIFIED_SOURCE | `command` 为 `npx`/`uvx` 等拉取任意包的执行方式 | low | 规范安全原则"验证来源"佐证；不判定具体包信誉，避免编造 | CONSERVATIVE_ASSUMPTION | https://modelcontextprotocol.io/specification/2025-06-18 | 正：npx 任意包名；负：本地已审代码/固定路径可执行文件 | 改本地固定路径或锁定版本 |
| MCP_FS_ROOT_OVERBROAD | args 将文件系统根/家目录整体授予（v0.2 RM-5：全文匹配支持多行数组） | medium | 组合语义保守假设（无官方逐字段说明）；过宽文件系统访问扩大破坏半径 | CONSERVATIVE_ASSUMPTION | https://modelcontextprotocol.io/specification/2025-06-18（roots/同意原则） | 正：`/` 或 `~`；负：显式项目子目录 | 收窄到项目目录 |
| MCP_FILE_WITH_SECRETS_COMMITTED | mcpServers JSON 被跟踪且含凭据样式 env 值 | medium | 依各客户端官方安全建议保守推断；跟踪判断只读 | CONSERVATIVE_ASSUMPTION | https://cursor.com/docs/mcp（安全建议） | 正：被跟踪+凭据；负：未跟踪或无凭据 | gitignore + env 插值 |
| MCP_ENVFILE_REFERENCE | `envFile` 指向 `.env` | info | envFile 字段仅 Cursor 文档核实，其他客户端 UNVERIFIED → 仅保守提示 | CONSERVATIVE_ASSUMPTION | https://cursor.com/docs/mcp（envFile 仅 stdio） | 正：envFile 指向 .env；负：无 envFile | 确认该文件不入库 |

## 6. 数量与状态汇总

| 类别 | 数量 | VERIFIED | CONSERVATIVE_ASSUMPTION | UNVERIFIED | NOT_APPLICABLE |
|---|---|---|---|---|---|
| 密钥 | 25 | 0 | 1 | 0 | 24 |
| Claude Code | 7 | 6 | 1 | 0 | 0 |
| Codex | 8 | 6 | 2 | 0 | 0 |
| Cursor | 6 | 5 | 1 | 0 | 0 |
| 通用 MCP | 7 | 1 | 6 | 0 | 0 |
| **合计** | **53** | 18 | 11 | 0 | 24 |

> 修订历史：阶段 02 修订 52→51（Cursor AUTORUN_HINT 移除，理由见第 4 节）；阶段 04 修订 51→52（高熵兜底补充，见第 1 节）；阶段 05 修订 52→53（U2 复验新增 CODEX_APPROVAL_POLICY_UNTRUSTED，见第 3 节）。每类仍 ≥6 达标。

- 无 UNVERIFIED 状态规则进入计划：凡证据不足者均按 CONSERVATIVE_ASSUMPTION 设计为 info/low/medium 保守提示（如 CLAUDE_MCP_JSON_PLAINTEXT_URL 引用 U1 待复验并以保守级发布）；若阶段 05 复验后仍无法确认语义，可降级为 UNVERIFIED（info/low，永不阻断）或移除，不得伪装 VERIFIED；
- 未为凑数编造官方语义：CURSOR_MCP_AUTORUN_HINT 与 MCP_ENVFILE_REFERENCE 等不确定项均为 info 级保守提示并明确标注待复验项；
- rule_id 冻结后，阶段 02 语料与阶段 04/05 实现必须使用完全相同的 ID；变更需同步样本、Schema、文档与测试。
