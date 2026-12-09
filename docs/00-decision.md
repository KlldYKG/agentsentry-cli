# 00-decision.md — AgentSentry v0.1 决策冻结

> 版本：v1.0（2026-12-09）
> **状态：READY_FOR_REVIEW**
> （本文件由项目所有者将上方状态改为 `APPROVED` 后，方可进入阶段 01。执行助手不得代替所有者写 APPROVED。）

## 1. 冻结项

| 项 | 冻结值 | 说明 |
|---|---|---|
| 项目名 / PyPI 包名 | **`agentsentry-cli`** | 暂定名 `agentsentry` 经查重已占用（PyPI nitindig 包 + 多个 GitHub 同名项目），按方案预设规则启用备选名；PyPI 可用性已于 2026-12-09 经官方 API 核实（见 00-research.md 第 6 节） |
| CLI 命令名 | `agentsentry-cli`（建议值，见 Q2） | 保守选择，避免与已占用的 PyPI `agentsentry` 包命令冲突 |
| 作者（AUTHOR_NAME） | **待所有者填写**（Q1） | 用于 LICENSE 与包元数据；未确认前所有发布动作阻塞 |
| Python 版本 | 3.11 为默认，兼容 3.11 / 3.12 | CI 四组：ubuntu/windows × 3.11/3.12 |
| 许可证 | MIT | 与方案一致 |
| 仓库 Owner（GITHUB_OWNER） | 阶段 07 前填写（Q3） | 阶段 00–06 不依赖 |
| 首版范围 | 00-requirements.md 第 4 节五项能力 | 不扩大、不缩减 |
| Non-goals | 00-requirements.md 第 6 节 | 与 v0.1 范围无冲突（已核对） |

## 2. 简化项（单人版，不削弱核心目标）

- 顺序 11 阶段替代五人并行；每阶段一个提交 + 一份验收报告；
- 契约文档 + 自动化检查 + 独立审查提示词替代 CODEOWNERS / 跨人评审；
- 内部检测器注册表 + 版本化 Finding Schema 替代第三方插件系统（首版不承诺外部插件 API 稳定）;
- CI 矩阵：Ubuntu、Windows × Python 3.11、3.12 四组；
- 试用范围：本人拥有的 AgentSentry 仓库 + 本人拥有的合成演示仓库，不依赖外部用户；
- 不引入覆盖率门槛、徽章、复杂看板。

## 3. 风险清单

| # | 风险 | 缓解 |
|---|---|---|
| R1 | 名称近邻混淆：领域内已有 ≥3 个 "AgentSentry" 项目，其一功能相近（AI 配置审计 CLI） | 用 `agentsentry-cli` 包名；README 设 lineage/区分节；宣称收敛到"四类工具官方配置语义审计 + 基线 + 可证伪语料指标" |
| R2 | 配置语义随工具版本漂移（Claude Code/Codex/Cursor 迭代快） | 00-research.md UNVERIFIED 汇总清单强制复验；规则文档标注"核实日期"；每条规则附参考链接 |
| R3 | 误报率超标（负样本 ≤5% 红线） | 阶段 02 语料先行；不达标不进入下一阶段；不得删样本或抬阈值 |
| R4 | 高熵兜底误伤 | 熵兜底限定文件类型与键名语义；占位符/路径/哈希示例排除 |
| R5 | 发布渠道政策变更（GitHub/PyPI 收紧，参考 agent-acceptance 2026-12-02 pull_request_target 事件） | 阶段 07 工作流仅用 `pull_request`；发布前核对平台政策；发版后端到端复测 |
| R6 | SARIF schema 离线化的许可合规 | 使用 OASIS 官方固定 URL 下载 errata 01 schema，核对许可后纳入；不确定则测试内嵌最小校验子集 |
| R7 | 单人精力导致阶段烂尾 | 验收门禁优先于日期；每阶段独立提交可随时暂停 |

## 4. 11 阶段计划（与执行方案一致）

```text
00 需求确认（本文件） → APPROVED
01 技术契约与仓库骨架
02 合成语料库与指标工具
03 遍历引擎、CLI、忽略与基线
04 密钥检测器（≥20 规则，≥90% / ≤5%）
05 四类 AI 配置审计器（每类 ≥6 规则，预埋 100%）
06 终端 / JSON / SARIF 报告器
07 CI 与 GitHub Action
08 独立检查验收（GO/NO_GO）
09 缺陷修复与最终验收
10 文档、公开发布与复盘
```

阶段失败时使用执行方案第四部分末尾的"通用阶段修复提示词"，不降低指标、不删困难样本、不绕过门禁。

## 5. 待所有者确认的问题（冻结前必须答复）

| # | 问题 | 建议默认 |
|---|---|---|
| Q1 | AUTHOR_NAME（用于 LICENSE 与包元数据）：请打字确认姓名或昵称 | 待填写 |
| Q2 | CLI 命令名：`agentsentry-cli`（保守，零冲突）还是 `agentsentry`（简洁，但与已存在的 PyPI agentsentry 包命令冲突风险）？ | `agentsentry-cli` |
| Q3 | GITHUB_OWNER：请打字确认 GitHub 用户名/组织名（阶段 07 前提供即可，不影响 01–06） | 待填写 |
| Q4 | 本地工作目录定于 `WorkBuddy/spaces/2026_11_16_09-23-11/agentsentry/`，是否接受？后续阶段均在此目录执行 | 是 |
| Q5 | 项目名冻结为 `agentsentry-cli` 是否接受？（方案规定冲突时直接使用该备选名，此处按协作纪律再次确认） | 是 |
