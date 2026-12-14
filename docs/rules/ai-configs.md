# AI 配置审计规则（阶段 05）

> 28 条规则：Claude Code 7、Codex 8、Cursor 6、通用 MCP 7。证据链四值状态与逐条官方来源见 `docs/rule-plan.md` §2–§5；U1–U6 复验记录见 `docs/00-research.md` §7（核实日期 2026-12-09）。
> 本文档面向使用者：每类规则的风险语义、正/负样本边界、已知局限与修复方向。

## 1. 检测原理与边界

- **Claude Code 规则**作用于 `.claude/` 目录下的 JSON（settings.json / settings.local.json）与项目根 `.mcp.json`；
- **Codex 规则**作用于 `.codex/` 目录下的 `config.toml`；`--dangerously-bypass-approvals-and-sandbox` / `--yolo` 类 CLI 开关按行匹配于任意含 `codex` 调用的文本文件；
- **Cursor 规则**作用于 `.cursor/` 目录下的 JSON（mcp.json）；先 JSON 解析后判定；
- **通用 MCP 规则**作用于 `mcp.json` / `.mcp.json` / `mcp_config.json`（mcpServers JSON 惯例形状）；
- **畸形 JSON 不产出发现**（不可解析 ≠ 无风险，但也不得虚报）：mcpServers JSON 规则先解析、解析失败即静默跳过；
- **跨文件规则**（ENV_READABLE、*_COMMITTED 族）在**扫描根目录之内**做只读辅助访问：最近的 `.gitignore` 逐级上溯匹配、同级 `.env*` 存在性检查。离线、只读、不读 Git 历史（contracts.md §2 阶段 05 修订）。

## 2. 各类规则速览（风险 → 修复）

### Claude Code（7 条）
| 规则 | 触发 | 修复 |
|---|---|---|
| CLAUDE_BYPASS_PERMISSIONS_MODE (high) | `defaultMode: "bypassPermissions"` | 改 default 模式 + deny/ask |
| CLAUDE_OVERBROAD_BASH_ALLOW (high) | `allow` 含裸 `Bash` / `Bash(*)` | 收窄为具体命令模式 |
| CLAUDE_HOOK_AUTO_APPROVE (medium) | hook 输出 `permissionDecision/behavior: allow` | 限制 matcher、保留 deny 优先 |
| CLAUDE_ALLOW_ALL_MCP_TOOLS (medium) | `mcp__*` 通配授权 | 按工具粒度授权 |
| CLAUDE_ENV_READABLE (low) | 存在 `.env` 而无 `Read(./.env*)` deny | 补 deny 规则 |
| CLAUDE_SETTINGS_LOCAL_COMMITTED (medium) | settings.local.json 未被 gitignore 覆盖 | 加入 .gitignore |
| CLAUDE_MCP_JSON_PLAINTEXT_URL (low) | `.mcp.json` url 为 http:// | 改 https |

### Codex（8 条）
| 规则 | 触发 | 修复 |
|---|---|---|
| CODEX_BYPASS_APPROVALS_SANDBOX (critical) | `--dangerously-bypass-approvals-and-sandbox` / `--yolo` | 移除 flag，用 workspace-write |
| CODEX_APPROVAL_POLICY_NEVER (high) | `approval_policy = "never"` | 改 on-request |
| CODEX_SANDBOX_FULL_ACCESS (critical) | `sandbox_mode = "danger-full-access"` | 改 read-only / workspace-write |
| CODEX_NETWORK_ACCESS_OPEN (high) | `[sandbox_workspace_write] network_access = true`（v0.2 RM-4：仅该表段触发，其他表段同名键不误报；畸形 TOML 回退行级） | 默认关闭 + 域名白名单 |
| CODEX_BROAD_WRITABLE_ROOTS (medium) | `writable_roots` 含 `~` / `/` | 收窄到项目目录 |
| CODEX_AUTO_APPROVAL_REVIEWER (low) | `approvals_reviewer = "auto_review"` | 按需关闭 |
| CODEX_MCP_PLAINTEXT_URL (low) | `[mcp_servers.*]` url 为 http:// | 改 https |
| CODEX_APPROVAL_POLICY_UNTRUSTED (low) | `approval_policy = "untrusted"`（**官方已停用，可致客户端无法启动**） | 官方迁移：read-only + on-request |

### Cursor（6 条）
| 规则 | 触发 | 修复 |
|---|---|---|
| CURSOR_MCP_HEADER_SECRET (high) | headers 硬编码 Bearer 字面量 | `${env:}` 插值 |
| CURSOR_MCP_OAUTH_CLIENT_SECRET (high) | auth.CLIENT_SECRET 硬编码 | `${env:}` 插值 |
| CURSOR_MCP_ENV_SECRET (high) | env 凭据样式键为字面量 | `${env:}` 插值 |
| CURSOR_MCP_PLAINTEXT_URL (medium) | url 为 http:// | 改 https |
| CURSOR_MCP_UNTRUSTED_REMOTE (low) | 非本地端点（http/https） | 核实来源 |
| CURSOR_MCP_JSON_COMMITTED (medium) | 含凭据且未 gitignore | gitignore + 插值 |

> **Cursor auto-run / Yolo 说明（U3 复验结论）**：auto-run 是 UI 设置（Settings → Agents → Run Mode）与 SDK `permissions.json` 字段，**不在 `.cursor/mcp.json` 内**，故 v0.1 无文件级规则；请用户在 Cursor 设置中自查 auto-run 范围与命令 allowlist/denylist。

### 通用 MCP（7 条）
| 规则 | 触发 | 修复 |
|---|---|---|
| MCP_ENV_HARDCODED_SECRET (medium) | env 凭据样式键为字面量 | `${env:}` 插值 |
| MCP_PLAINTEXT_URL (medium) | url 为 http:// | 改 https |
| MCP_UNTRUSTED_REMOTE_HOST (info) | 非本地端点 | 核实来源（规范：工具描述不可信） |
| MCP_COMMAND_UNVERIFIED_SOURCE (low) | command 为 npx/uvx/pnpm dlx/bunx | 本地固定路径或锁版本 |
| MCP_FS_ROOT_OVERBROAD (medium) | args 含 `"/"` 或 `"~"` 整体授予（v0.2 RM-5：支持多行数组形态） | 收窄到项目子目录 |
| MCP_FILE_WITH_SECRETS_COMMITTED (medium) | 含凭据且未 gitignore | gitignore + 插值 |
| MCP_ENVFILE_REFERENCE (info) | envFile 指向 .env | 确认该文件不入库 |

## 3. 指标（公开合成语料，不外推为真实仓库保证）

- 预埋问题检出率 **100%**（28/28 required 命中）；负样本误报率 **0%**（0/54 全语料负案例）；
- 原始机器可读报告：`acceptance/aiconfig-metrics.json`（corpus_version / scanner_version / command / per_rule 全量保留）；
- 逐规则正负样本见 `corpora/positive|negative/<tool>/<RULE_ID>/`，每案例 expected.yaml 定义 required/allowed/forbidden。

## 4. 已知局限（如实声明）

1. **行级正则 + 结构守卫的混合判定**：JSON 规则先解析防畸形误报，但行级匹配在极度压缩（单行）JSON 上只报 line 1，列位置可能不精确；跨行数组结构（如 allow 数组跨多行）按行判定，语义等价但定位粒度粗；
2. **TOML 无完整解析器**：Codex 规则为行级语义匹配，`network_access = true` 若出现在其他表段下也会触发（保守方向：宁可多报不漏报；`--format json` 的 message 已说明上下文）；
3. **`*_COMMITTED` 规则以 .gitignore 覆盖近似"是否被跟踪"**：实际跟踪状态由 Git 决定；本工具不读 Git 历史（红线），故为保守近似——已被 gitignore 但实际已被跟踪的文件不会被本规则标记（由用户自查 `git ls-files`）；
4. **`codex` CLI 开关规则依赖行内 `codex` 关键字**：经别名/包装脚本间接调用不会被识别；
5. 每条规则只要求 ≥1 正 + ≥1 负样本，负样本边界不一定穷尽全部误报形态——语料是可证伪的最小集，欢迎按 corpus-contract 贡献边界样本。
