# 阶段 01 验收报告 — 技术契约与仓库骨架（v2，含 P0 差异化契约增强）

- 输入基线：**父提交 `f6cb967`**（阶段 00 终态）+ `docs/00-decision.md` v1.2（APPROVED，含 Q1–Q5 决议）
- 本阶段提交：初版 `ad40b29`（chore: freeze v0.1 contracts）+ P0 增强提交（见 git log，提交信息 `chore: freeze v0.1 contracts (P0 evidence chain and quality profile)`；阶段 01 因此跨两个提交，偏差 D0 如实记录）
- 执行日期：2026-12-09
- 结论：**DONE**

## 一、实际完成

### 1.1 初版（提交 ad40b29）

| 任务 | 状态 | 证据 |
|---|---|---|
| pyproject.toml（包名 agentsentry-cli / 导入包 agentsentry / CLI 唯一命令、依赖冻结、authors 省略） | 完成 | pyproject.toml |
| Finding/ScanResult 模型 + finding/result Schema + 正反例交叉校验 | 完成 | src/agentsentry/models.py、schemas/、tests/test_schema_models.py |
| contracts.md 初版（Detector 协议、fingerprint、CLI、退出码） | 完成 | docs/contracts.md |
| rule-plan.md 初版（52 条规则） | 完成 | docs/rule-plan.md |
| CLI 骨架（--help/--version/scan 诚实退出 2） | 完成 | src/agentsentry/cli.py |
| pytest + ruff + pytest-socket 全局禁网 | 完成 | pyproject.toml |

### 1.2 P0 契约增强（本轮）

| 任务 | 状态 | 证据 |
|---|---|---|
| docs/differentiation.md：定位声明、P0-1/P0-2、暂缓 P1 跨文件风险链、宣传纪律、状态词汇映射 | 完成 | docs/differentiation.md |
| 00-requirements.md 4.1 节 + 00-decision.md v1.2：P0 纳入 v0.1 验收基线（注明所有者批准） | 完成 | 两文档 |
| P0-1 元数据：RuleMetadata 模型 + rule-metadata.schema.json（source_url/verified_at/verification_status/applicable_tools/applicable_versions/severity_rationale） | 完成 | models.py、schemas/rule-metadata.schema.json、tests/test_rule_metadata.py |
| 状态-严重度上限（UNVERIFIED→info/low；CONSERVATIVE_ASSUMPTION→≤medium）模型与 Schema 双重强制 | 完成 | tests/test_rule_metadata.py::TestStatusSeverityCaps |
| CI 阻断策略：UNVERIFIED 永不阻断；CONSERVATIVE_ASSUMPTION 默认不阻断（opt-in 契约至阶段 03）；failon.py 纯函数 + 测试 | 完成 | src/agentsentry/failon.py、tests/test_failon.py |
| explain RULE_ID：参数与契约骨架，注册表未就绪退出 2、stdout 为空、不输出虚构解释 | 完成 | cli.py、tests/test_cli_contract.py::TestExplainSkeleton |
| JSON 表达元数据：ScanResult 可选 rule_metadata 数组（Schema 同步）；SARIF properties 扩展约束写入契约（实现属阶段 06） | 完成 | result.schema.json、contracts.md §5a/§6 |
| P0-2 语料契约：corpus-contract.md（expected.yaml 结构、逐规则公式、去重、质量报告结构、缺样本报警）+ corpus-expected.schema.json 草案；未实现 corpus_metrics.py | 完成 | docs/corpus-contract.md、schemas/corpus-expected.schema.json |
| rule-plan.md 按 P0-1 重构：每条规则含目标字段、严重度理由、四值证据状态、来源/核实日期、适用版本（全部 unknown+notes）、样本计划、修复方向 | 完成 | docs/rule-plan.md（汇总表：52 条 = 15 VERIFIED + 13 CONSERVATIVE_ASSUMPTION + 24 NOT_APPLICABLE + 0 UNVERIFIED） |
| ROADMAP.md 增补 P1 跨文件风险链为 v0.2 候选 | 完成 | ROADMAP.md |

## 二、验证命令及退出码（干净 venv，Python 3.13.14 本机）

```text
pip install -e ".[dev]"                          → exit 0
python -m pytest                                 → 80 passed（exit 0）
python -m ruff check .                           → All checks passed（exit 0）
agentsentry-cli --help / --version               → exit 0
agentsentry-cli scan                             → exit 2（stderr：尚未实现，不代表安全）
agentsentry-cli explain CODEX_SANDBOX_FULL_ACCESS → exit 2（stderr 诚实提示；stdout 为空，无虚构解释）
敏感残留检查 git grep                             → 无密钥样式残留（exit 1=无命中）
```

测试规模：80 个（较初版 +41），新增覆盖：证据状态四值正反例、UNVERIFIED+high/critical 模型与 Schema 双重拒绝、CONSERVATIVE_ASSUMPTION 上限、UNVERIFIED/CONSERVATIVE_ASSUMPTION 在任意 fail-on（含 none）下均不触发阈值失败、未注册 rule_id 视为契约错误、explain 行为、ScanResult 元数据往返。

## 三、验收标准逐项判定（对照新提示词 10 条完成标准）

| # | 标准 | 判定 | 证据 |
|---|---|---|---|
| 1 | 干净虚拟环境 pip install -e .[dev] | PASS | 命令记录 |
| 2 | agentsentry-cli --help 正常 | PASS | 命令记录 |
| 3 | Schema 与模型一致，正反例通过 | PASS | tests/test_schema_models.py + test_rule_metadata.py |
| 4 | 证据状态/来源/日期/版本进入版本化契约 | PASS | rule-metadata.schema.json + RuleMetadata + contracts.md §5a |
| 5 | UNVERIFIED 严重度与 CI 阻断限制有自动化测试 | PASS | test_rule_metadata.py::TestStatusSeverityCaps + test_failon.py |
| 6 | 规则数量达下限且无无依据高风险规则 | PASS | rule-plan.md：密钥 24≥20、四类各 7≥6；全部 high/critical 规则均为 VERIFIED 或 NOT_APPLICABLE 且带 severity_rationale |
| 7 | 语料契约支持逐规则指标、缺样本报警、可复现质量报告 | PASS | corpus-contract.md §3/§4（实现属阶段 02，未伪造结果） |
| 8 | pytest 与 ruff 全过 | PASS | 80 passed / All checks passed |
| 9 | 无提前实现、无伪造测试结果 | PASS | scan/explain 均诚实退出 2；rules//corpora/ 仍为说明性 README；corpus_metrics.py 未创建 |
| 10 | 全部必选项通过才写 DONE | PASS | 本表 |

## 四、未解决问题与偏差

- **D0（提交结构偏差）**：阶段 01 收到增强提示词时初版已提交（ad40b29），P0 增强以第二提交落盘，故本阶段跨两个提交而非"原则上一个"；未改写任何阶段 00 历史。
- **D1（密钥规则证据）**：24 条密钥规则状态为 NOT_APPLICABLE（不依赖客户端官方语义）；阶段 04 实现前必须逐条附官方格式依据链接与核实日期，未附依据不得进入语料 required 集合。
- **D2（Bug 修复记录）**：P0 增强中发现并修复两处问题——①models.py 严重度秩计算与 SEVERITY_LEVELS 枚举顺序相反（critical=0），导致上限检查恒假；已修正为与 failon.SEVERITY_RANK 语义一致（info=0…critical=4），并由 test_failon 全参数化验证兜底；②Schema `$id` 为虚构 URL，jsonschema 遇 `$ref` 会尝试远程拉取——**被 pytest-socket 禁网钩子当场拦截**（离线红线生效的直接证据），已在 tests/conftest.py 以本地 store 解析全部 `$id`。
- **D3（resolver 复用）**：jsonschema `RefResolver` 已弃用（DeprecationWarning），统一收敛到 tests/conftest.py 单点；阶段 03 迁移 `referencing` Registry API。
- **M1**：本机 Python 3.13.14 为开发态；代码按 py311 target 编写，3.11/3.12 兼容由阶段 07 CI 验证。

## 五、安全与隐私检查

- 无网络：pytest-socket 全局禁网，80 测试全过；`$ref` 远程拉取企图被当场拦截（D2②）；
- 无敏感物：无真实密钥、无凭据入库；git grep 无密钥样式残留；
- 不执行被审计配置中的命令：本阶段无扫描行为；Detector 协议红线已冻结（contracts.md §2/§9）；
- evidence 默认 `<redacted>`：模型强制 + 测试断言；RuleMetadata 不含任何秘密值。

## 六、本阶段 commit hash

```text
ad40b292aaa682ac06434e6536c25661955299ee  chore: freeze v0.1 contracts（初版）
<P0 增强提交 hash 由 git log 程序化读取，见下方提交后回填>
```

## 七、下一阶段所需输入（阶段 02）

- docs/corpus-contract.md（expected.yaml/公式/质量报告结构）、docs/rule-plan.md（52 条 rule_id 与样本计划）、schemas/corpus-expected.schema.json；
- 交付：corpora/ 正负样本（每规则 ≥1+1）、scripts/corpus_metrics.py、docs/corpus-coverage.md、指标工具五类单测；密钥规则格式依据在阶段 04 前补齐，语料 rule_id 与 rule-plan 完全一致。
