# AgentSentry CLI

[![CI](https://github.com/KlldYKG/agentsentry-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/KlldYKG/agentsentry-cli/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/agentsentry-cli)](https://pypi.org/project/agentsentry-cli/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**完全本地运行、离线的 AI 编程工具配置安全审计器**——覆盖 Claude Code、
OpenAI Codex、Cursor 与通用 MCP（Model Context Protocol）配置，并检测疑似密钥。

English documentation: [README.md](README.md)

## 它解决什么问题

AI 编程助手通过纯文本文件获得真实权力：权限白名单、自动批准 shell 命令的
hooks、按需拉取并执行的 MCP 服务器，以及躺在 `.env` 里的 API 密钥。这些文件
容易过度配置、容易被误提交，而且——与源代码不同——很少被审查工具覆盖。

AgentSentry 读取这些文件，报告风险设置与疑似密钥，并为每条判断附上官方文档
依据。它**完全离线运行**：绝不执行被审计配置中的命令，绝不打开其指向的 URL，
绝不读取 Git 历史，不向任何地方发送任何数据。

**与通用密钥扫描器的关系**（gitleaks、TruffleHog 等）：它们擅长扫描 Git 历史
与仓库内容中的凭据模式。AgentSentry 与之**互补**——补充它们不覆盖的部分：
**AI 工具配置语义**（如裸 `Bash(*)` 白名单、凭据硬编码的 MCP 服务器、被禁用的
审批/沙箱策略），且每条判断可追溯到厂商官方文档。两者配合比任何单独一个覆盖
面更广。

**诚实声明**：PyPI 上的 `agentsentry`（AI agent 运行时基础设施）与 GitHub 上的
`NandiniBhuva/agentsentry`（另一款 agent 配置审计 CLI）与本项目无关。本包名为
`agentsentry-cli`——本地、离线、只报告。

## 检查什么

- **密钥检测**——25 条规则（24 条附厂商文档依据的格式规则 + 1 条保守高熵兜底），
  覆盖 AWS、GitHub、GitLab、Slack、OpenAI、Anthropic、Google、Hugging Face、
  OpenRouter、Stripe、SendGrid、Twilio、npm、PyPI、私钥块与数据库连接串；
- **AI 配置审计**——Claude Code / Codex / Cursor / 通用 MCP 共 28 条规则：
  过度授权、自动批准 hooks、被禁用的审批/沙箱策略、明文远程 MCP 端点、
  MCP 凭据硬编码、危险 `command` 值等；
- **每条规则带证据链**——官方来源 URL、核实日期、证据状态（`VERIFIED` /
  `CONSERVATIVE_ASSUMPTION` / `UNVERIFIED` / `NOT_APPLICABLE`）、适用工具与
  严重度理由。用 `agentsentry-cli explain 规则ID` 查看任意规则。

## 安装

```bash
pip install agentsentry-cli
```

要求 Python 3.11+。运行依赖仅 PyYAML、pathspec——没有其他，运行时零网络调用。

## 30 秒示例

扫描本仓库自带的"故意不安全"演示项目（`examples/demo-project/`——其中所有
凭据均为虚构且无效）：

```bash
git clone https://github.com/KlldYKG/agentsentry-cli
cd agentsentry-cli
agentsentry-cli scan examples/demo-project
```

实际输出（节选）：

```text
AgentSentry scan report
  scanner: agentsentry-cli 0.1.0 (offline, report-only)
  root: examples/demo-project
  scanned: 4 files (skipped: 0)
  findings: 20

CRITICAL (1)
  [SECRETS_AWS_SECRET_ACCESS_KEY] .env:3:1  检测到疑似 AWS 秘密访问密钥赋值
    fix: 撤销并轮换该凭据，改用环境变量注入或密钥管理器；检查该值是否已进入版本历史

HIGH (9)
  [CLAUDE_OVERBROAD_BASH_ALLOW] .claude/settings.json:4:7  permissions.allow 含裸 Bash / 全通配规则（任意 shell 白名单）
    fix: 收窄为具体命令模式，如 Bash(npm run lint)
  [CURSOR_MCP_ENV_SECRET] .cursor/mcp.json:7:9  mcpServers 配置中凭据样式键名为硬编码字面量（而非环境变量插值）
    fix: 改用 ${env:VAR} 插值传入凭据；若该值已泄露，撤销并轮换
  [SECRETS_GITHUB_TOKEN] .env:4:14  检测到疑似 GitHub 访问令牌
    fix: 撤销并轮换该凭据，改用环境变量注入或密钥管理器；检查该值是否已进入版本历史
  ...

MEDIUM (6) / LOW (3) / INFO (1) — 详见完整输出

note: findings are candidates for manual review, not confirmed incidents; evidence is always <redacted>
```

默认阈值为 `--fail-on high`，发现达到阈值故退出码为 1。查看任意规则的证据链
（实际输出）：

```text
$ agentsentry-cli explain CLAUDE_OVERBROAD_BASH_ALLOW
CLAUDE_OVERBROAD_BASH_ALLOW
  category: ai_config   tool: claude_code
  severity: high
  evidence status: VERIFIED
  official source: https://docs.claude.com/zh-CN/docs/claude-code/settings
  verified at: 2026-12-09
  CI blocking: 按 --fail-on 阈值参与阻断

  corpus evidence (generic):
    positive: allow 含裸 Bash 与全通配  [corpora/positive/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW]
    negative boundary: 具体命令模式（官方推荐写法）不触发  [corpora/negative/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW]
```

## 命令行

```text
agentsentry-cli scan [PATH]
  --format terminal|json|sarif     报告格式（默认 terminal）
  --output FILE                    写入文件（stdout 保持干净）
  --baseline FILE                  抑制基线中同 fingerprint 的旧发现
  --update-baseline                （需配对 --baseline）把当前全部发现写入基线
  --fail-on none|low|medium|high|critical   退出码 1 的阈值（默认 high）
  --max-file-bytes N               跳过超过 N 字节的文件（默认 1048576）
  --list-rules                     列出已注册规则（id/严重度/状态/工具）
agentsentry-cli explain 规则ID     显示规则证据链
agentsentry-cli --version
```

退出码：**0** = 扫描完成且未达阈值；**1** = 扫描完成且发现达到阈值；
**2** = 运行或配置错误（`2` 绝不代表"安全"）。

> ⚠️ `--fail-on none` 的语义是"**任何发现即退出 1**"——none 是最低阈值，
> 不是"从不拦截"。在已知有发现的机器上做只报告扫描时，请传更高的阈值并读取
> 报告文件。

### 报告格式

`--format json` 与 `--format sarif` 携带全部规则的完整证据链（JSON 的
`rule_metadata`；SARIF 将扩展信息放在 `properties`——标准 SARIF 2.1.0 字段
永不被改动，输出已通过 OASIS 官方 schema 校验）。三种格式对相同输入
跨格式一致且逐字节确定。

### 基线

```bash
# 一次性接受当前发现，之后只有新发现才使 CI 失败
agentsentry-cli scan . --baseline .agentsentry-baseline.json --update-baseline
agentsentry-cli scan . --baseline .agentsentry-baseline.json
```

基线只存指纹（规则 ID + 路径 + 规范化位置 + 次数）——绝不存密钥值，
且由测试断言。

### 项目配置

扫描根目录下的可选 `.agentsentry.toml`：

```toml
ignore_rules = ["SECRETS_HIGH_ENTROPY_ASSIGNMENT"]  # 要抑制的规则 ID
ignore_paths = ["vendor/**", "node_modules/**"]     # gitignore 风格模式
max_file_bytes = 1048576
```

### GitHub Action

```yaml
- uses: KlldYKG/agentsentry-cli@v0.2.1
  with:
    path: .
    fail-on: high        # ⚠️ 此处绝不要用 `none`——见上文警示
```

复合 Action（无 Docker）、无需额外 token、完全离线运行，并把扫描退出码
透传给步骤。已在第三方仓库于 ubuntu-latest 与 windows-latest 上实测通过：
[agentsentry-action-test](https://github.com/KlldYKG/agentsentry-action-test)。

## 可复现的质量

检测质量按规则公开，可在公开合成语料（`corpora/`，53 条规则 × 各 ≥1 正 +
≥1 负样本，另含边界案例）上复现：

| 指标 | 红线 | v0.2.1 实测 |
|---|---|---|
| 密钥检出率（required） | ≥ 90% | **100%**（31/31） |
| 负样本误报率 | ≤ 5% | **0%**（0/27 案例） |
| AI 配置预埋问题检出 | 100% | **100%**（32/32） |
| 全语料负样本 | — | **0 误报**（0/59 案例） |

本地复现：`python scripts/corpus_metrics.py --scan-result <json> --enforce`。
这些数字**只描述公开合成语料**，不构成对真实仓库的安全保证。CI 矩阵在每次
push 时以 `--enforce` 强制执行两条红线。

## 隐私与安全边界

- **完全离线**——零网络调用；测试套件以 pytest-socket 强制执行；
- **绝不执行**被审计配置中的命令或代码；绝不打开其引用的 URL；
- **绝不读取 Git 历史**（`.git/` 整体跳过），绝不跟随符号链接；
- **证据永远为 `<redacted>`**——原始密钥值不进入发现、报告、日志或基线
  （测试断言）；
- **只报告**——绝不自动修复；
- 公开语料只含虚构凭据（厂商文档规范示例与明显序列）。

## 已知局限

见 [docs/known-limitations.md](docs/known-limitations.md)：规则覆盖边界
（如 AWS 仅 `AKIA` 前缀）、行级解析取舍、平台注记——如实声明，无隐瞒。

## 开发

```bash
pip install -e ".[dev]"
pytest          # 235 个测试，强制离线
ruff check .    # lint（pytest 内的仓库卫生测试同样强制）
```

规则质量数据在 `docs/rule-plan.md`（53 条规则及证据状态）、
`docs/contracts.md`（冻结契约：检测器协议、指纹、阻断语义）与
`docs/corpus-contract.md`（逐规则指标定义）。规则覆盖刻意保持最小且诚实——
如何贡献边界样本见 corpus-contract。

## 许可证

MIT——见 [LICENSE](LICENSE)。作者：kaigeyu。
