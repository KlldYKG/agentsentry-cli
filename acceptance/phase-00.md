# 阶段 00 验收报告

- 输入基线：`AgentSentry_单人执行方案.md` v1.0（2026-12-09）+ `工作规范_可复用.md`
- 执行日期：2026-12-09
- 结论：**DONE（待所有者将 00-decision.md 状态改为 APPROVED）**

## 一、实际完成

| 任务 | 状态 | 证据 |
|---|---|---|
| docs/00-requirements.md：目标用户、3 场景、5 能力、Non-goals、0/1/2 退出码草案、隐私红线、合成语料口径指标 | 完成 | docs/00-requirements.md |
| docs/00-research.md：Claude Code / Codex / Cursor / MCP 四类核实表，每条含 URL、访问日期（2026-12-09）、支持结论、UNVERIFIED 标注；SARIF 2.1.0 官方 schema 来源；名称查重记录；UNVERIFIED 复验清单（U1–U6） | 完成 | docs/00-research.md |
| GitHub/PyPI 名称可用性检查 | 完成 | 见下"验证命令"与 00-research.md 第 6 节 |
| docs/00-decision.md：冻结项目名/作者/Python/MIT/范围/简化项/风险/11 阶段计划；状态 READY_FOR_REVIEW | 完成 | docs/00-decision.md |
| ROADMAP.md：git 历史扫描、自动修复、外部插件稳定 API、更多工具适配全部置于 v0.2+ | 完成 | ROADMAP.md |
| 本地 Git 初始化 + .gitignore + 提交 `docs: define v0.1 requirements` | 完成 | 见下方命令记录 |

## 二、关键调研结论摘要

1. **名称查重（决定性发现）**：PyPI `agentsentry` 已被占用（v0.1.3，2026-02-14，nitindig，AI agent 生产基础设施）；GitHub 存在多个同名项目，其中 `NandiniBhuva/agentsentry` 与本项目定位语义撞车最严重（同为 AI 配置审计 CLI）。PyPI `agentsentry-cli` 经官方 JSON API 确认未占用（2026-12-09）。→ 按方案规则冻结备选名 **agentsentry-cli**（待 Q5 确认）。
2. **四类工具核实状态**：Claude Code（settings 位置、permissions.allow/deny/ask、hooks 已核实）、Codex（config.toml 双层位置、优先级、approval_policy/sandbox_mode 部分取值、network 策略已核实）、Cursor（mcp.json 双位置、stdio/remote/auth 字段、插值已核实；Auto-run 存储位置 UNVERIFIED）、MCP（规范安全原则已核实；**规范不定义客户端配置文件格式**这一边界已确认）。全部 UNVERIFIED 项收敛为 U1–U6 复验清单。
3. **SARIF 2.1.0**：OASIS Standard + Errata 01（2023-08-28）；官方 schema 固定 URL 为 errata01/os/schemas/sarif-schema-2.1.0.json；决定离线固定纳入开发测试。

## 三、验证命令及退出码

```text
# 名称查重（2026-12-09）
GET https://pypi.org/pypi/agentsentry/json        → 200，包已存在（占用证据）
GET https://pypi.org/pypi/agentsentry-cli/json    → {"message": "Not Found"}（可用证据）
WebSearch "agentsentry" GitHub                     → 命中 NandiniBhuva/agentsentry 等同名项目
WebSearch "agentsentry-cli"                        → 无既有知名项目

# 官方资料（2026-12-09，全部经 WebSearch 官方域核验）
docs.claude.com / code.claude.com        → settings 位置与 permissions 字段（已核实）
developers.openai.com                    → config-basic / agent-approvals-security / mcp（已核实，镜像辅助定位后回填原域）
cursor.com/docs, docs.cursor.com         → MCP 配置（已核实）
modelcontextprotocol.io/specification    → 2025-06-18 与 draft（已核实）
docs.oasis-open.org / oasis-open.org     → SARIF v2.1.0 + Errata 01 + schema URL（已核实）

# 仓库初始化
git init                                 → exit 0
git add -A && git commit -m "docs: define v0.1 requirements" → exit 0（见本文件下方 commit hash）
```

## 四、验收标准逐项判定

| 标准 | 判定 | 证据 |
|---|---|---|
| 四类工具均有资料核实表；未核实项明确标注 | PASS | docs/00-research.md（UNVERIFIED 项 6 处，集中于 U1–U6） |
| v0.1 与 Non-goals 无冲突 | PASS | 00-decision.md 第 1 节核对；ROADMAP v0.2+ 与 v0.1 零重叠 |
| 指标公式、隐私红线、退出码和名称决策均有记录 | PASS | 00-requirements.md 第 5/7/8 节；00-decision.md 第 1 节 |
| 指标明确为"公开合成语料上的指标" | PASS | 00-requirements.md 开头口径声明 + 第 8 节 |
| 未使用真实事故数字作为营销材料 | PASS | 全部文档无未核实数字 |
| 所有文件实际存在 | PASS | 本阶段执行时以 `ls`/git 状态核验 |
| 报告未声称未执行的检查 | PASS | PyPI 检查经官方 API 执行；GitHub 名称检查明示"搜索级证据、最终以创建时为准（UNKNOWN-soft）"；未声称运行了任何扫描器代码 |
| 状态保持 READY_FOR_REVIEW，未代替所有者写 APPROVED | PASS | 00-decision.md |

## 五、未解决问题与偏差

- 偏差 D1：方案任务 2 要求"优先使用官方文档"。WebFetch 直接抓取被环境禁用，改用 WebSearch 引用官方域内容完成核实；其中 Claude Code `.mcp.json` 官方页、Codex config 参考全文等 6 处仅部分核实，已列入 U1–U6 清单于阶段 05 前复验。影响：无（未据此设计实现）。
- 偏差 D2：AUTHOR_NAME / GITHUB_OWNER 未填写（按协作纪律不猜测，见 decision Q1/Q3）；不阻塞 APPROVED 与阶段 01–06，阻塞发布动作。
- 遗留：CLI 命令名歧义（decision Q2）待确认。

## 六、安全与隐私检查

- 本阶段仅创建文档，未编写 detectors/engine/reporters 任何实现代码（PASS）；
- 未创建远程仓库、未上传任何本地内容（PASS）；
- 调研仅访问官方文档/查重端点，未提交本地数据（PASS）；
- 文档中不含任何真实凭据或个人敏感信息（PASS）。

## 七、本阶段 commit hash

程序化读取（`git rev-parse HEAD`，2026-12-09）：

```text
7221f3607c59824c04fb1504258ae234b9993443
```

提交信息 `docs: define v0.1 requirements`，6 个文件，工作区干净（`git status --short` 为空）。注意：初始分支名为 `master`（git 默认），是否改为 `main` 待阶段 01 建 GitHub 仓库时统一决定。

## 八、下一阶段所需输入

- `00-decision.md` 状态为 APPROVED（含 Q1–Q5 答复）；
- 阶段 01 以本阶段三份文档为输入，冻结 Finding/Result Schema、CLI 契约与规则计划。
