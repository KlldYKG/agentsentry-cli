# 00-requirements.md — AgentSentry v0.1 需求基线

> 版本：v1.0（2026-12-09，阶段 00 产出）
> 状态：READY_FOR_REVIEW（冻结以 `00-decision.md` 标记 APPROVED 为准）
> 指标口径声明：本文所有检出率/误报率指标均为**公开合成语料上的指标**，不外推为对真实仓库的任何保证。

## 1. 项目定义

AgentSentry 是一个**完全本地运行的 Python 命令行安全审计器**，面向使用 Claude Code、Codex、Cursor、通用 MCP 等 AI 编码工具的开发者，扫描工作区中的：

1. AI 工具配置内的过度授权、自动批准、不可信来源、外联端点及应忽略但未忽略的文件；
2. AI 配置、`.env*`、提示词和 Skill 文件中的疑似密钥；
3. 历史遗留问题与新增问题（通过基线区分）。

输出终端、JSON、SARIF 三种报告，并提供 GitHub Action。**只报告和给出修复建议，不自动修改被扫描项目。**

## 2. 目标用户

- 在个人或团队仓库中使用 AI 编码工具（Claude Code / Codex / Cursor / MCP 服务器）的开发者；
- 维护开源仓库、需要审查 AI 生成贡献是否夹带密钥或过宽授权的维护者；
- 希望在 CI 中对 AI 相关配置做轻量安全卡点的小型团队。

## 3. 三个核心使用场景

| # | 场景 | 用户动作 | AgentSentry 行为 |
|---|---|---|---|
| S1 | 本地自查 | 开发者在提交前对自己项目跑 `agentsentry-cli scan` | 报告疑似密钥、AI 配置风险；旧问题被基线抑制，只突出新增 |
| S2 | CI 卡点 | 维护者在 PR 上启用 GitHub Action | 扫描 PR diff 所在工作区，输出 SARIF/摘要评论；按 fail-on 阈值决定通过/失败 |
| S3 | 配置体检 | 开发者对本人 AI 工具配置目录（如 `.claude/`、`.cursor/`、`.codex/`）做一次审计 | 报告过宽授权、自动批准、外联端点、配置文件中的密钥 |

## 4. 五项 v0.1 能力（与验收指标绑定）

| 能力 | v0.1 验收目标 |
|---|---|
| 本地 CLI | Python 3.11+；扫描指定目录；0/1/2 退出码语义明确；`explain RULE_ID` 查看规则证据与修复建议 |
| 密钥检测 | ≥20 条高置信规则 + 受限的高熵兜底；合成语料检出率 ≥90%，负样本误报率 ≤5% |
| AI 配置审计 | Claude Code、Codex、Cursor、通用 MCP 四类；每类 ≥6 条经官方资料核实或明确标注保守假设的规则；预埋问题 100% 检出 |
| 基线与忽略 | `.agentsentry.toml` 忽略规则；基线只抑制相同 fingerprint 的旧问题 |
| 报告与发布 | 终端、JSON、SARIF 2.1.0 三种报告一致；GitHub Action；GitHub 公开仓库、v0.1.0 Release、PyPI 包、双语文档 |

### 4.1 差异化契约增强（所有者已批准，2026-12-09，详见 docs/differentiation.md）

以下两项为 **P0 级、纳入 v0.1 验收基线**（与上表同等约束力）：

- **P0-1 规则证据链产品化**：每条 AI 配置规则带版本化证据元数据（source_url/verified_at/verification_status/applicable_tools/applicable_versions/severity_rationale）；UNVERIFIED 规则仅 info/low 且永不阻断 CI；CONSERVATIVE_ASSUMPTION 最高 medium 且默认不阻断；JSON/SARIF 能表达元数据（SARIF 经 properties 扩展）。
- **P0-2 公开逐规则质量档案**：每规则 ≥1 正 + ≥1 负样本；指标支持逐规则覆盖/漏报/误报/样本路径；质量报告含 corpus_version、scanner_version、command 与机器可读原始结果；CI 在缺样本或指标退化时失败。

## 5. 退出码草案（契约冻结在阶段 01 `docs/contracts.md`）

| 退出码 | 含义 |
|---|---|
| 0 | 扫描完成，未达到失败阈值（fail-on） |
| 1 | 扫描完成，发现达到或超过失败阈值的问题 |
| 2 | 运行/配置错误（无法扫描、配置损坏、内部错误），不表示"安全" |

## 6. Non-goals（v0.1 明确不做）

1. 不读取 Git 历史，不解压压缩包，不监控运行时进程；
2. 不自动修复、不自动改写任何被扫描文件；
3. 不联网验证密钥有效性，不把扫描内容发送到 LLM、遥测或任何第三方；
4. 不承诺外部插件 API 稳定（首版仅内部检测器注册表）；
5. 不对全仓库任意字符串做熵扫描（熵兜底仅限 AI 配置、`.env*`、提示词/Skill 文件中语义明确的赋值）；
6. 不提供 IDE 插件、仪表盘、云端服务；
7. 不扫描个人目录（桌面/下载/文档/Home），只扫描用户显式指定的路径。

## 7. 隐私红线（全程不可突破）

1. 所有密钥样本均为格式相似但明确无效的人工虚构字符串；不使用真实密钥制作样本；
2. 扫描默认不跟随符号链接、不读取 `.git/`、不扫描 git 历史；
3. 报告显示相对路径和脱敏证据（`<redacted>`），默认不显示密钥前后片段；
4. fingerprint 不包含原始秘密值；
5. 未核实的 AI 配置语义写成 UNVERIFIED 或保守假设，不写成确定事实。

## 8. 验收指标（公开合成语料口径）

| 指标 | 公式 | 红线 |
|---|---|---|
| 密钥检出率 | 命中的 required 项数 / required 总项数（positive 语料） | ≥90% |
| 密钥负样本误报率 | 出现非 allowed 发现的 negative 案例数 / negative 案例总数 | ≤5% |
| AI 配置预埋检出率 | 四类工具预埋 required 项命中比例 | 100% |
| 规则数量 | 密钥规则 / 四类 AI 配置规则 | ≥20 条 / 每类 ≥6 条 |

上述指标只在 `corpora/` 公开合成语料上计算并随仓库发布原始指标文件；文档与 README 必须注明"不代表真实仓库表现"。

## 9. 与既有工具的关系（Honest lineage）

- 与 gitleaks / trufflehog 等通用密钥扫描器**互补**：AgentSentry 的差异点是 AI 工具配置语义审计（权限、自动批准、外联端点）+ AI 配置文件的密钥覆盖范围；
- v0.1 不宣称首创"密钥正则扫描"，只宣称"面向 AI 编码工具配置的本地语义审计 + 基线工作流"组合；
- 已知同名近邻（2026-12-09 查重）：PyPI `agentsentry`（nitindig，AI agent 运行时基础设施）、GitHub `NandiniBhuva/agentsentry`（AI agent 配置审计 CLI）、agentsentry.org（NHI 风险审计器）。本项目改用包名 `agentsentry-cli` 并在 README 主动区分，详见 `00-research.md` 第 6 节。
