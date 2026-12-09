# 阶段 04 验收报告 — 密钥检测器

- 输入基线：阶段 03 终态（`2dcff48`，DONE）
- 执行日期：2026-12-09
- 结论：**DONE**

## 一、实际完成

| 任务 | 状态 | 证据 |
|---|---|---|
| 24 条高置信规则逐条实现（AWS×2/GitHub/GitLab/Slack×2/OpenAI/Anthropic/Google/HF/OpenRouter/Stripe/SendGrid/Twilio/npm/PyPI/三大数据库 URI/私钥块/JWT + 三条受限通用规则），每条含正则逻辑、严重度、修复建议、官方依据 URL、版本号 | 完成 | src/agentsentry/detectors/secrets/ + evidence_table() |
| **官方格式依据核实（实现前强制前提）**：AWS（官方确认 20/40 字符与示例值）、GitHub（官方凭据前缀表）、GitLab（官方 token 前缀表）、Slack（官方 token types）经官方文档直接核实；其余经官方文档 URL + 多方一致交叉确认，全部记录核实日期 2026-12-09 | 完成 | docs/rules/secrets.md 依据列 + detectors evidence_table() |
| 受限高熵兜底 `SECRETS_HIGH_ENTROPY_ASSIGNMENT`：键名语义 + 熵≥4.0 + ≥3 字符类 + 长度≥28，仅限 AI 配置/.env*/提示词/Skill 文件；排除 env 引用/占位符/纯 hex 哈希/低熵串；CONSERVATIVE_ASSUMPTION（默认不阻断） | 完成 | detectors/secrets entropy_fallback_spec + 语料正负样本 |
| 全量脱敏：evidence=<redacted>，匹配值不进 message/warning（测试断言）；私钥只报头部、正文零读取 | 完成 | tests/test_secrets.py::TestGuarantees |
| 防灾难性正则：~560KB 长输入 + 50 个真 token 检测 <5s | 完成 | test_long_input_performance |
| 基线×真实检测器端到端：同一旧密钥被基线抑制、新增密钥仍报告（熵兜底对新值同报） | 完成 | test_baseline_full_flow（五步流，真实注册表） |
| 语料指标（红线）：**检出率 100%（25/25）≥90%；负样本误报率 0%（0/25 案例）≤5%** | 完成 | acceptance/secrets-metrics.json（--enforce exit 0） |
| docs/rules/secrets.md：逐规则风险/虚构示例/误报边界/修复建议/官方依据 + 已知局限 | 完成 | docs/rules/secrets.md |
| 全语料视角核查：53 负样本（含 AI 负样本与畸形 JSON）上密钥规则 **0 误报**；漏报全部为 AI 规则（阶段 05 范围） | 完成 | acceptance/full-metrics-stage04.json |

测试规模：**177 passed + 2 skipped**（较阶段 03 +57）。

## 二、验证命令及退出码

```text
python scripts/build_corpus.py                                   → exit 0（105 cases; rules: 52）
scan corpora（真实注册表）                                        → 216 files, 29 findings（全部在正样本，负样本 0）
python scripts/corpus_metrics.py --scan-result … --category secret --enforce
                                                                 → exit 0（detection 1.0 / fp 0.0）
python -m pytest                                                 → 177 passed, 2 skipped
python -m ruff check .                                           → All checks passed
```

## 三、验收标准逐项判定

| 标准 | 判定 | 证据 |
|---|---|---|
| 规则数 ≥20 | PASS | 注册表 25 条（24 具体 + 1 兜底） |
| required 检出率 ≥90% | PASS | **100%**（25/25，含兜底规则） |
| negative 误报率 ≤5% | PASS | **0%**（0/25 案例） |
| 附原始指标文件 | PASS | acceptance/secrets-metrics.json + secret-scan-raw.json |
| 所有报告与日志默认脱敏 | PASS | 脱敏测试 + 私钥头报告测试 |
| 全测试/ruff/无网络通过 | PASS | 177 passed（全局禁网）/ All checks passed |
| 长输入无明显失控 | PASS | <5s（560KB） |
| 未联网验证、无真实密钥 | PASS | 全程离线；样本均为虚构字符串与官方文档规范示例 |

## 四、未解决问题与偏差

- **D1（规则 51→52）**：补充 `SECRETS_HIGH_ENTROPY_ASSIGNMENT`——方案能力清单要求的"受限高熵兜底"此前在 rule-plan 中遗漏为独立规则；按 P0-1 定级 CONSERVATIVE_ASSUMPTION（medium 上限、默认不阻断）。rule-plan 已修订并注明。
- **D2（样本修正，非降低标准）**：SECRETS_SENDGRID_API_KEY 正样本生成错误——`FAKE[:43]` 实际 36 字符，第二段长度不足官方 43 位导致漏报；修正为正确长度（FAKE+补齐 43），属"样本确有错误"的修正，规则正则保持官方长度语义不变。
- **D3（正则修复）**：SECRETS_GENERIC_PASSWORD 键名前缀 `\b` 在 `DB_PASSWORD` 失效，改为允许键名前缀 `[a-z0-9_-]*`；负样本回归零误报。
- **D4（重要——注册表清理缺陷）**：阶段 03 的 `Registry.clear()` 测试助手会连导入时注册的正式规则一并清空，跨测试导致 `detectors_run=0` 的静默空转；新增 `unregister(rule_id)` 精确注销并改造 fixture。此缺陷由本阶段端到端测试暴露，已修复并有测试覆盖。
- **M1（已知局限，写入 secrets.md）**：AWS 仅覆盖 AKIA 前缀（ASIA 等变体未收录）；GitHub Actions 临时 token 未收录；connection string 凭据含 `@` 时漏检。列入阶段 09/10 known-limitations 汇总。
- **M2**：正样本上存在少量"额外发现"（如熵兜底对 GENERIC_* 正样本值触发），均为 positive 案例的附带项（不计失败、全量记录），负样本零误报不受影响。

## 五、安全与隐私检查

- 未联网验证密钥：全程离线，pytest-socket 强制；
- 无真实密钥：样本全部为虚构字符串/官方文档公开规范示例；
- 全量脱敏：evidence=<redacted>，匹配值不进 message/warning/异常（测试断言）；
- 私钥正文零读取（只匹配头标识行）；
- 检测器异常/超时由引擎隔离（阶段 03 机制沿用）；
- 指标口径=公开合成语料（secrets-metrics.json 随仓库发布），不外推真实仓库保证。

## 六、本阶段 commit hash

```text
<提交 feat: add secret detectors，hash 由 git log 程序化读取>
```

## 七、下一阶段所需输入（阶段 05）

- 00-research.md 证据表（U1–U6 复验项）、rule-plan.md AI 配置规则（27 条）、detectors/secrets 模式（scope/通用规则接入方式）；
- 交付：detectors/ai_configs/ 四类解析器与规则、预埋问题 100% 检出、畸形 JSON/未知字段处理、重跑阶段 04 密钥指标（防共享回归）、docs/rules/ai-configs.md。
