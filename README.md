# AgentSentry (agentsentry-cli)

面向 AI 编码工具的本地安全审计器：审计 Claude Code、Codex、Cursor、通用 MCP 配置中的风险（过度授权、自动批准、外联端点），并检测 AI 配置、`.env*`、提示词与 Skill 文件中的疑似密钥。

**状态：开发中（阶段 01，契约冻结）。** 本包尚不可用——扫描引擎在阶段 03 实现，检测规则在阶段 04/05 接入。

## 安装（开发态）

```bash
pip install -e .[dev]
agentsentry-cli --help
```

## 与其他同名项目的区分（Honest lineage）

PyPI `agentsentry`（AI agent 运行时基础设施）、GitHub `NandiniBhuva/agentsentry`（agent 配置审计 CLI）与本项目无关联。本项目包名为 `agentsentry-cli`，专注**本地、离线、只报告**的 AI 编码工具配置审计与密钥检测。

## 文档

- 需求基线：docs/00-requirements.md
- 官方资料核实表：docs/00-research.md
- 决策冻结：docs/00-decision.md
- 技术契约：docs/contracts.md
- 规则计划：docs/rule-plan.md
