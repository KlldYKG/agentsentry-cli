# 00-research.md — 官方配置资料核实表

> 核实日期：2026-12-09（所有条目统一标注；后续如复验需更新日期）
> 核实方式：WebSearch 检索官方文档域名并引用返回的文档原文；未能直接打开全文的官方页面按"部分核实"处理，未能找到官方依据的字段一律标 **UNVERIFIED**，不得猜测。
> 约束：本表只记录官方来源（厂商文档域 / OASIS / MCP 官方规范站）。第三方镜像（如 `*.ac.cn`）仅用于辅助定位，引用时一律回填官方原域 URL；镜像与原域不一致时以原域为准并标注差异。

---

## 1. Claude Code（Anthropic）

### 1.1 配置文件位置与格式

| 结论 | 状态 | 依据 |
|---|---|---|
| 用户级设置：`~/.claude/settings.json`，严格 JSON（注释/尾逗号即语法错误） | 已核实 | https://docs.claude.com/zh-CN/docs/claude-code/settings （官方，2026-12-09） |
| 项目级：`.claude/settings.json`；项目本地：`.claude/settings.local.json`（不入库，如输出样式） | 已核实 | 同上 |
| 全局配置选项：`~/.claude.json` | 已核实 | 同上 |
| `$schema` 指向 https://json.schemastore.org/claude-code-settings.json | 已核实 | 同上 |
| 企业托管（managed）settings 的具体系统路径 | UNVERIFIED | 本次检索未见逐路径列表；不写进高风险规则 |

### 1.2 权限相关字段（审计重点）

| 字段 | 语义 | 状态 | 依据 |
|---|---|---|---|
| `permissions.allow` | 免审批自动放行的工具规则，如 `"Bash(npm run lint)"`、`"Bash(npm run test *)"` | 已核实 | settings 页示例（官方，2026-12-09） |
| `permissions.deny` | 阻止工具调用，如 `"Read(./.env)"`、`"Read(./.env.*)"` | 已核实 | 同上 |
| `permissions.ask` | 强制提示确认 | 已核实（permissions 页描述 deny/ask 优先于 hook） | https://code.claude.com/docs/en/permissions （官方，2026-12-09） |
| `hooks`（PreToolUse / PermissionRequest 等） | 可在运行时自动批准（`"behavior": "allow"`）或拒绝工具调用；hook 决策不绕过 deny 规则 | 已核实 | https://docs.claude.com/zh-TW/docs/claude-code/hooks-guide （官方，2026-12-09） |
| MCP 工具规则语法 `mcp__server__*` / `mcp__*` | allow/deny/ask 规则可作用于 MCP 服务器及其工具 | 已核实 | https://code.claude.com/docs/en/permissions （官方，2026-12-09） |
| `bypassPermissions` / `dontAsk` 等权限模式 | 模式存在且会改变提示行为 | 已核实（存在性与语义概述） | 同上 |
| 权限模式的全部枚举值清单 | — | 部分核实 | 本次未逐项核全枚举；规则设计只依赖已核实的 `allow/deny/ask` + hooks |

### 1.3 Claude Code 的 MCP 配置

| 结论 | 状态 | 依据 |
|---|---|---|
| 项目级 `.mcp.json` 使用 `mcpServers` 形状（如 `"type": "stdio"` 条目） | 部分核实 | 第三方整理页描述了 `claude mcp add` 与项目 `.mcp.json`（https://maxylev.github.io/modelcontextprotocol/clients ），官方 MCP 文档页本次未直接打开全文 → **UNVERIFIED（待阶段 05 前用官方 https://code.claude.com/docs/en/mcp 复验）** |

---

## 2. Codex CLI（OpenAI）

### 2.1 配置文件位置与格式

| 结论 | 状态 | 依据 |
|---|---|---|
| 用户级配置：`~/.codex/config.toml`（TOML） | 已核实 | https://developers.openai.com/codex/config-basic （官方，2026-12-09） |
| 项目级：`.codex/config.toml`，**仅受信任项目加载**（不受信任则跳过项目层，含本地钩子与规则） | 已核实 | 同上 |
| 配置档案：`~/.codex/profile-name.config.toml`，经 `--profile` 选择 | 已核实 | 同上 + https://developers.openai.com/codex/agent-approvals-security |
| 优先级：CLI 覆盖 > 项目层（最近者优先）> 档案 > 用户 > 云端下发 > 系统配置 > 内置默认 | 已核实 | config-basic（官方） |
| 组织强控：`requirements.toml`（如禁止 `approval_policy = "never"`、限制 `allowed_sandbox_modes`） | 已核实（存在与用途） | https://openai.com/zh-Hant/index/running-codex-safely + agent-approvals-security |

### 2.2 审批与沙盒字段（审计重点）

| 字段 | 已核实取值/语义 | 状态 | 依据 |
|---|---|---|---|
| `approval_policy` | `"on-request"`（示例核实）；`"never"` 在 requirements.toml 禁用示例中出现（说明取值有效） | 部分核实 | https://developers.openai.com/codex/agent-approvals-security ；完整枚举（如 untrusted/on-failure）→ **UNVERIFIED，禁用于高风险阻断规则** |
| `sandbox_mode` | `"read-only"`、`"workspace-write"`；`"danger-full-access"` 由 openai.com 安全页 `allowed_sandbox_modes` 排除项间接证实 | 部分核实 | sandboxing 页 + running-codex-safely |
| `--dangerously-bypass-approvals-and-sandbox`（`--yolo`） | 无沙盒无审批的显式危险开关 | 已核实 | agent-approvals-security（官方） |
| `approvals_reviewer = "auto_review"` | 自动批准子代理，减少人工审批打断 | 已核实 | 同上 + openai.com 安全页 |
| `[sandbox_workspace_write] network_access = true` | 在 workspace-write 下放开网络 | 已核实 | agent-approvals-security |
| `sandbox_workspace_write.writable_roots` | 追加可写目录 | 已核实 | 同上 |
| granular approval（`sandbox_approval`/`rules`/`mcp_elicitations` 等） | 注释形式出现在官方示例 | 部分核实 | 同上（注释代码块，语义未逐项展开） |
| 网络域名策略 `[permissions.*.network] domains`（allow/deny、`*.example.com`、`**.example.com`、`allow_local_binding = false`） | deny 优先于 allow；默认禁本地/专用网地址 | 已核实 | 同上 |

### 2.3 Codex 的 MCP 配置

| 结论 | 状态 | 依据 |
|---|---|---|
| MCP 与其他设置同存于 `config.toml`（`~/.codex/config.toml` 或受信任项目 `.codex/config.toml`）；CLI 可 `codex mcp add` 管理 | 已核实 | https://developers.openai.com/codex/mcp （官方；本次经中文镜像 developers.openai.ac.cn 读取内容，引用回填原域 URL，2026-12-09） |
| 表名 `[mcp_servers.<name>]`（TOML） | 部分核实 | 第三方示例（maxylev.github.io）与镜像页一致；原域 mcp 页返回片段未含表名细节 → 阶段 05 前用原域全文复验 |

---

## 3. Cursor（Anysphere）

### 3.1 MCP 配置（Cursor 的核心 AI 配置面）

| 结论 | 状态 | 依据 |
|---|---|---|
| 项目级：`.cursor/mcp.json`；全局：`~/.cursor/mcp.json`；`mcpServers` 对象 | 已核实 | https://cursor.com/docs/mcp 与 https://docs.cursor.com/en/context/model-context-protocol （官方，2026-12-09） |
| stdio 服务器字段：`type`、`command`、`args`、`env`、`envFile`（envFile 仅 stdio） | 已核实 | cursor.com/docs/mcp |
| 远程服务器：`url` + `headers`；静态 OAuth：`auth` 对象含 `CLIENT_ID`/`CLIENT_SECRET`/`scopes` | 已核实 | 同上 |
| 配置插值：`${env:NAME}`、`${userHome}`、`${workspaceFolder}` 等，作用于 `command/args/env/url/headers` | 已核实 | 同上 |
| 官方文档明示的安全建议：验证来源、审查权限、限制 API key 权限、审计代码；"MCP 服务器可代表用户访问外部服务并执行代码" | 已核实 | docs.cursor.com MCP 页 Security considerations |
| Tool approval 默认开启（Agent 使用 MCP 工具前询问）；Auto-run / Yolo mode 允许免询问 | 已核实（行为层） | 同上 |
| Auto-run 的具体设置存储键/文件（Cursor 全局 settings 数据库/文件路径） | UNVERIFIED | 官方页未给出配置文件位置 → 不得作为确定事实写入规则 |
| `.cursor/rules` 规则文件格式 | UNVERIFIED | 本次未核验，v0.1 不据此设计规则 |

---

## 4. MCP（Model Context Protocol，通用规范）

| 结论 | 状态 | 依据 |
|---|---|---|
| MCP 规范由 modelcontextprotocol.io 发布；有日期版本（如 2025-06-18）与 draft 滚动版 | 已核实 | https://modelcontextprotocol.io/specification/2025-06-18 与 /specification/draft （官方，2026-12-09） |
| 协议基于 JSON-RPC 2.0；Hosts/Clients/Servers 角色；传输含 stdio 与 HTTP 类 | 已核实 | 同上 |
| 官方安全原则（规范原文）：工具=任意代码执行须谨慎对待；工具描述（annotations 等）视为不可信除非来自可信服务器；Host 须先取得用户明确同意才调用工具；用户同意前不得向服务器暴露用户数据 | 已核实 | 同上 Security and Trust & Safety 节 |
| **关键边界：MCP 规范本身不定义客户端配置文件格式**。`mcpServers` JSON 形状是 Claude Code / Cursor / Claude Desktop 等客户端的事实惯例，Codex 用 TOML | 已核实（推断依据：各客户端官方文档各自定义配置；MCP 规范页无配置文件章节） | 上表各官方文档 + 规范站（2026-12-09） |
| MCP registry 的 `server.json` 发布格式（$schema、packages、environmentVariables 的 isSecret 等） | 已核实（存在与用途；用于判断"server 来源/元数据"参考） | https://github.com/modelcontextprotocol/registry 相关文档（本次经第三方镜像页读取，官方 registry 仓库待阶段 05 复验）→ 部分核实 |

**对"通用 MCP"审计器的设计含义（保守假设，写入规则计划时标注）**：
1. 通用 MCP 审计以 `mcpServers` JSON 形状（`.mcp.json` / `mcp.json` / `claude_desktop_config.json` 类文件）为解析对象，位置按文件名约定发现；
2. 对 `command`、`args`、`url`、`env` 中携带凭据、指向不可信来源（npx 任意包名、`http://` 明文、非本地端点）给出基于官方安全原则的保守提示；
3. 无法从官方文档核实的字段语义一律 UNVERIFIED，只做 info/low 级提示。

---

## 5. SARIF 2.1.0 官方 schema 来源

| 结论 | 状态 | 依据 |
|---|---|---|
| SARIF 2.1.0 是 OASIS Standard（2020-03-27 批准），另有 Approved Errata 01（2023-08-28） | 已核实 | https://www.oasis-open.org/standard/sarifv2-1-os （官方标准页，2026-12-09） |
| Errata 01 文本：https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/sarif-v2.1.0-errata01-os.html | 已核实（引用自官方标准页与 errata PDF） | 同上 |
| 官方 JSON Schema（errata 01 OS 包内固定路径）：`https://docs.oasis-open.org/sarif/sarif/v2.1.0/errata01/os/schemas/sarif-schema-2.1.0.json` | 已核实 | 规范 §3.13.3 NOTE 2（errata01 redlined PDF，2026-12-09） |
| 备用路径：`https://raw.githubusercontent.com/oasis-tcs/sarif-spec/...`（分支/目录可能变动） | 部分核实 | 规范 NOTE 2 同时列出该 raw 路径；路径稳定性不如 OASIS 固定 URL |

**v0.1 决定**：将 errata 01 OS 包内的 `sarif-schema-2.1.0.json` 一次性下载并**固定版本纳入开发测试**（记录来源 URL 与获取日期，注意 OASIS 文档许可条款），SARIF 校验离线进行，不在每次扫描时联网获取。

---

## 6. 项目名可用性检查（2026-12-09）

| 名称 | 渠道 | 结果 | 检查方式与证据 |
|---|---|---|---|
| `agentsentry` | PyPI | **已占用** | 官方 JSON API `https://pypi.org/pypi/agentsentry/json` 返回有效包信息：v0.1.3（2026-02-14 发布，MIT，维护者 nitindig，"Production Infrastructure for AI Agents"，Python >=3.9） |
| `agentsentry` | GitHub | **已占用（多个同名项目）** | WebSearch：`NandiniBhuva/agentsentry`（CLI，审计 AI agent 配置文件的危险权限与工具组合——**与本本项目定位语义撞车最严重**）；`Kai26-Han/AgentSentry`（agent 安全实验项目）；另有 agentsentry.org（NHI/AI agent 风险审计器，AGPL，LinkedIn 推广记录） |
| `agentsentry-cli` | PyPI | **未占用（截至 2026-12-09）** | 官方 JSON API `https://pypi.org/pypi/agentsentry-cli/json` 返回 `{"message": "Not Found"}` |
| `agentsentry-cli` | GitHub | **未见既有知名项目** | WebSearch 全网检索 `"agentsentry-cli"`，仅命中无关的 `agent-entry-cli`。注：GitHub 仓库名按 owner 域内唯一、不全局预留，最终可用性以实际创建时为准 → 标注 UNKNOWN-soft |

**结论与风险**：
1. 按方案预设规则，暂定名 `agentsentry` 冲突 → 启用备选 **`agentsentry-cli`**（PyPI 已确认可用）；
2. 领域内已有至少三个 "AgentSentry" 同名项目，其一（NandiniBhuva/agentsentry）功能相近 → README 必须"Honest lineage"式主动区分，避免误导；该项目的存在也意味着本项目的差异化宣称需收敛到"四类 AI 编码工具官方配置语义审计 + 基线工作流 + 合成语料可证伪指标"；
3. CLI 命令名（console script）命名存在歧义：`agentsentry` 命令可能与已安装的 PyPI `agentsentry` 包命令冲突 → 见 00-decision.md 待确认项 Q2。

---

## 7. 阶段 05 前必须复验的清单（UNVERIFIED 汇总）

> **2026-12-09 阶段 05 前置复验已完成**，结果如下（全部为当日官方域检索核实）：

| # | 项 | 复验结果 | 状态 | 依据与影响 |
|---|---|---|---|---|
| U1 | Claude Code `.mcp.json` 官方文档全文 | 项目根 `.mcp.json`（project scope）、`~/.claude.json`（local/user scope）、顶层键 `mcpServers`；插件 `.mcp.json` 亦为官方形状；未信任目录中的 project scope server 需人工批准（pending approval 信任门禁） | **已核实** | https://code.claude.com/docs/en/mcp ；CLAUDE_MCP_JSON_PLAINTEXT_URL 升级 VERIFIED |
| U2 | Codex `approval_policy` 完整枚举与 `[mcp_servers]` 表名 | 官方确认取值：`untrusted`（**已停用，可能导致客户端无法启动**）、`on-failure`、`on-request`（默认）、`never`；`sandbox_mode`：`read-only`、`workspace-write`（默认）、`danger-full-access`；`~/.codex/config.toml` + 受信任项目 `.codex/config.toml` 分层；MCP 服务器经 config 配置（config-basic 官方页） | **已核实** | https://developers.openai.com/codex/config-file/config-basic 、https://developers.openai.com/codex/agent-approvals-security ；CODEX_MCP_PLAINTEXT_URL 升级 VERIFIED；**新增规则 CODEX_APPROVAL_POLICY_UNTRUSTED**（官方明示该值已停用） |
| U3 | Cursor 自动批准/Yolo 的配置存储位置 | auto-run/Yolo 为 **UI 设置**（Settings → Features → MCP / Agents → Run Mode）；SDK 场景经 `permissions.json`（`autoRun.allow_instructions` 等）配置；**均不在 `.cursor/mcp.json` 内** | **已核实（证实原决策）** | https://docs.cursor.com/en/context/model-context-protocol + cursor.com changelog（SDK permissions.json）；证实阶段 02 移除 `CURSOR_MCP_AUTORUN_HINT` 的理由成立：mcp.json 内确无可核实的文件级触发语义 |
| U4 | Claude Code managed settings 路径 | macOS：`/Library/Application Support/ClaudeCode/managed-settings.json`；Linux/WSL：`/etc/claude-code/managed-settings.json`；Windows：`C:\Program Files\ClaudeCode\managed-settings.json`。注：第三方资料存在 `/etc/claude/managed-settings.json` 写法，以官方页为准并记录差异 | **已核实** | https://docs.claude.com/en/docs/claude-code/admin-setup （官方）；系统路径在常规扫描根之外，无检测器影响 |
| U5 | MCP registry server.json 官方 schema | `$schema` = `https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json`；`remotes` 条目 type 为 `streamable-http`/`sse`（SSE 已弃用）；registry server.json 是**发布清单而非客户端配置**——边界与阶段 00 结论一致 | **已核实** | https://modelcontextprotocol.io/registry/remote-servers |
| U6 | SARIF schema 文件下载与 OASIS 许可 | 直连下载被本地代理拦截（502/56）；schema 结构经三个独立来源交叉确认（github/codeql-action 内置副本 110KB、pkg.go.dev sarif 包常量、多个独立项目引用同一 URL）；**离线固定副本推迟至阶段 06 实现 SARIF 时下载并以 vendored 副本校验 SHA-256**；OASIS 许可条款（RM 公开规范许可）允许实现引用 | **部分完成（有明确后续动作）** | https://raw.githubusercontent.com/oasis-tcs/sarif-spec/master/Schemata/sarif-schema-2.1.0.json （官方固定 URL 不变） |

**对规则计划的影响**：CLAUDE_MCP_JSON_PLAINTEXT_URL 与 CODEX_MCP_PLAINTEXT_URL 由 CONSERVATIVE_ASSUMPTION 升级 VERIFIED；新增 CODEX_APPROVAL_POLICY_UNTRUSTED（low，VERIFIED，官方明示停用值）；U3 证实 Cursor auto-run 主题保持在文档提示层，不做文件级规则。详见 rule-plan.md 对应行。
