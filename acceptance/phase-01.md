# 阶段 01 验收报告 — 技术契约与仓库骨架

- 输入基线：**父提交 `f6cb967`**（阶段 00 终态；7221f36 为需求文档提交，f6cb967 为验收报告回填提交）+ `docs/00-decision.md` v1.1（APPROVED，含 Q1–Q5 决议）
- 执行日期：2026-12-09
- 结论：**DONE**

## 一、实际完成

| 任务 | 状态 | 证据 |
|---|---|---|
| pyproject.toml：包名 agentsentry-cli、导入包 agentsentry、CLI 命令 agentsentry-cli（唯一，无别名）、运行依赖仅 PyYAML+pathspec、dev 依赖 pytest/pytest-socket/ruff/build/twine/jsonschema、`authors` 字段按 Q1 决议省略 | 完成 | pyproject.toml |
| Finding/ScanResult 数据模型 + schemas/finding.schema.json + schemas/result.schema.json，正反例校验测试 | 完成 | src/agentsentry/models.py、schemas/、tests/test_schema_models.py |
| docs/contracts.md：Detector 协议、fingerprint 规范、严重度/fail-on、CLI 契约（agentsentry-cli）、退出码 0/1/2、报告一致性、依赖冻结、离线红线 | 完成 | docs/contracts.md |
| docs/rule-plan.md：24 条密钥规则 + 四类 AI 配置规则 7/7/7/7=28 条（≥20、≥4×6），每条带证据状态（VERIFIED/PARTIAL/PENDING_EVIDENCE）与依据 | 完成 | docs/rule-plan.md 第 3 节汇总表 |
| CLI 骨架：--help/--version 正常；scan 未实现时退出码 2 + 明确"尚未实现"且声明"不代表安全"；SARIF 同样诚实退出 2 | 完成 | src/agentsentry/cli.py、tests/test_cli_contract.py |
| pytest + ruff 配置；pytest-socket 全局 `--disable-socket` 强制离线测试 | 完成 | pyproject.toml [tool.pytest.ini_options] |
| 占位目录 rules/ corpora/ action/（仅 README 说明，无伪完成内容） | 完成 | 各目录 README.md |

## 二、验证命令及退出码（干净虚拟环境 .venv，Python 3.13.14 本机）

```text
python -m venv .venv && pip install -e ".[dev]"   → exit 0
python -m pytest                                  → 39 passed, 1 warning（exit 0）
python -m ruff check .                            → All checks passed（exit 0）
agentsentry-cli --help                            → exit 0
agentsentry-cli scan                              → exit 2（stderr 明确"尚未实现/不代表扫描结果安全"）
agentsentry-cli scan --format sarif               → exit 2（同上）
```

测试覆盖要点：Schema↔模型交叉校验（正例 4 + 反例 13 参数化 + 未知字段）、ScanResult 正反例、CLI --help/--version/scan 退出码/未知参数/缺省值、全局禁网下的运行。

## 三、验收标准逐项判定

| 标准 | 判定 | 证据 |
|---|---|---|
| 新环境可 pip install -e .[dev]；--help 正常 | PASS | 上述命令记录 |
| Finding/Result schema 与 Python 模型一致，正反例测试通过 | PASS | tests/test_schema_models.py 39 passed（含 1 处 Schema 层收紧修复，见偏差 D2） |
| 规则数量满足下限，每条有 ID、目标、依据状态 | PASS | rule-plan.md：密钥 24≥20；Claude Code/Codex/Cursor/MCP 各 7≥6 |
| pytest 与 ruff 全过 | PASS | exit 0 / All checks passed |
| 未实现功能明确为占位而不是伪完成 | PASS | scan/SARIF 均退出 2 并声明未实现；rules//corpora//action/ 仅为说明性 README，无空壳规则 |
| 未改阶段 00 已批准范围 | PASS | 契约仅冻结方案与决议已有内容；无新功能 |
| U1–U6 未被写成已核实事实 | PASS | rule-plan.md 中相关规则全部标 PARTIAL 且限 info/low/medium；未设计高风险阻断规则 |

## 四、未解决问题与偏差

- 偏差 D1（密钥规则证据缺口）：阶段 00 调研范围未含各厂商令牌格式官方文档，rule-plan 中 24 条密钥规则全部如实标 PENDING_EVIDENCE；**阶段 04 实现前必须逐条附官方格式依据并记核实日期，未附依据的规则不得进入语料 required 集合**。这是诚实标注，不是缺漏掩盖。
- 偏差 D2（测试驱动的 Schema 修正）：首版 finding.schema.json 未在 Schema 层拒绝 `..` 路径段（仅模型层拒绝），反例测试暴露后已收紧正则并复跑全绿。契约语义不变（schema 与模型本就要求一致）。
- 小项 M1：jsonschema `RefResolver` 弃用警告（DeprecationWarning，非错误）；计划阶段 03 引擎落地时迁移到 `referencing` Registry API，暂保留以维持透明。
- 开发环境注记：本机 Python 3.13.14（开发态）；代码已按 py311 target 编写，未用 3.12+ 专有语法；3.11/3.12 兼容性由阶段 07 CI 四组矩阵正式验证。

## 五、安全与隐私检查

- 无网络：pytest-socket 全局禁 socket，全部测试离线通过；
- 无敏感物：本阶段无扫描行为、无真实密钥、无凭据入库；`git grep` 核对提交内容仅含文档/模型/测试；
- 不自动修复、不读 .git/：尚未有扫描能力，契约已冻结该红线（contracts.md 第 9 节）；
- evidence 默认 `<redacted>` 由模型强制（默认值 + 测试断言）。

## 六、本阶段 commit hash

```text
（见 git log：chore: freeze v0.1 contracts）
```

## 七、下一阶段所需输入（阶段 02）

- docs/contracts.md（Detector 协议、fingerprint、Schema）、docs/rule-plan.md（52 条规则 ID）、schemas/；
- 语料约定：每规则 ≥1 正例 + ≥1 负例，expected.yaml（required/allowed/forbidden），schemas/corpus.schema.json；
- 密钥规则的官方格式依据在阶段 04 前补齐，阶段 02 建样本时使用与 rule-plan 相同的 rule_id。
