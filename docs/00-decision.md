# 00-decision.md — AgentSentry v0.1 决策冻结

> 版本：v1.2（2026-12-09，纳入所有者批准的 P0 差异化契约增强）
> **状态：APPROVED（2026-12-09，由项目所有者亲自批准）**
> 审批基线：commit `f6cb967`（需求文档 7221f36 + 验收报告回填 f6cb967，HEAD 当时为 f6cb967，工作区干净）。
> **本批准不构成任何公开发布授权**：公开仓库、GitHub Release、PyPI 发布前必须由所有者单独输入"确认公开发布"。
> **v1.2 变更**：所有者批准两项 P0 差异化要求（P0-1 规则证据链产品化、P0-2 公开逐规则质量档案）纳入 v0.1 验收基线，定位声明与细则见 docs/differentiation.md；P1 跨文件风险链明确暂缓至 v0.2。不扩大客户端数量，不增加动态扫描、LLM 解释、评分徽章或自动修复。

## 1. 冻结项

| 项 | 冻结值 | 说明 |
|---|---|---|
| 项目名 / PyPI 包名 | **`agentsentry-cli`** | 暂定名 `agentsentry` 经查重已占用（PyPI nitindig 包 + 多个 GitHub 同名项目），按方案预设规则启用备选名；PyPI 可用性已于 2026-12-09 经官方 API 核实（见 00-research.md 第 6 节） |
| CLI 命令名 | **`agentsentry-cli`**（Q2，已冻结） | 唯一命令名，不提供 `agentsentry` 别名，避免与已占用的 PyPI `agentsentry` 包命令冲突 |
| Python 导入包名 | `agentsentry`（Q5 决议，不变） | 源码目录 `src/agentsentry/`；导入包名与 CLI 命令名分离 |
| 配置文件名 | `.agentsentry.toml`（不变） | 忽略/基线配置 |
| 作者（AUTHOR_NAME） | **PENDING_OWNER**（Q1，延期决议） | 最迟在阶段 10 发布准备前由所有者本人确认；阶段 01 包元数据省略 `authors` 字段，不使用虚构姓名；延期不阻塞阶段 01–06，但**阻塞 LICENSE 定稿和发布** |
| Python 版本 | 3.11 为默认，兼容 3.11 / 3.12 | CI 四组：ubuntu/windows × 3.11/3.12 |
| 许可证 | MIT | 与方案一致 |
| 仓库 Owner（GITHUB_OWNER） | **`KlldYKG`**（Q3，2026-12-10 确认） | 所有者本人确认的个人 GitHub 账号（与 agent-acceptance 同账号）；阶段 07 Action/CI、阶段 10 发布物料均以此为准 |
| 首版范围 | 00-requirements.md 第 4 节五项能力 + 第 4.1 节 P0-1/P0-2 差异化增强 | 不扩大、不缩减；P1 跨文件风险链暂缓至 v0.2 |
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

## 5. 所有者决议记录（原"待确认问题"已于 2026-12-09 审批时答复）

| # | 决议 | 状态 |
|---|---|---|
| Q1 | AUTHOR_NAME 不代为猜测公开署名，暂记 PENDING_OWNER；最迟阶段 10 发布准备前确认；包元数据省略 `authors` 字段，不使用虚构姓名；延期不阻塞 01–06，阻塞 LICENSE 定稿和发布 | 延期（有期限） |
| Q2 | CLI 命令名冻结为 `agentsentry-cli`，不提供别名 | 已冻结 |
| Q3 | GITHUB_OWNER = `KlldYKG`（2026-12-10 所有者确认；取值经 GitHub 连接器程序化读取当前认证账号 login，由所有者选择确认）。用于阶段 07 Action/CI 与阶段 10 发布物料；仓库实际创建仍以创建时为准 | **已冻结** |
| Q4 | 工作目录接受：`C:\Users\xzcac\WorkBuddy\spaces\2026_11_16_09-23-11\agentsentry\` | 已冻结 |
| Q5 | 项目名接受冻结为 `agentsentry-cli`；Python 导入包仍用 `agentsentry`，配置文件仍为 `.agentsentry.toml` | 已冻结 |

审批附加指示（阶段 01 起生效）：验收基线使用父提交 `f6cb967`，不再追加自引用提交；阶段 01 命令契约统一为 `agentsentry-cli`（如 `agentsentry-cli scan`、`agentsentry-cli --help`）；U1–U6 不得写成已核实事实，相关高风险规则须等待复验。
