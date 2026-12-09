# acceptance/phase-06.md — 阶段 06 验收报告：报告器与 explain

> 日期：2026-12-09
> 输入基线：阶段 05 提交（386d76b，feat: add ai-config detectors）
> 结论：**DONE**（所有必选项 PASS；偏差如实记录于 §5）
> 本报告不构成公开发布授权；发布前仍须所有者单独输入"确认公开发布"。

## 1. 完成情况

| 项 | 要求 | 结果 | 判定 |
|---|---|---|---|
| terminal 报告器 | 人类可读、脱敏、确定 | 按严重度分组 + 修复建议 + `<redacted>`；逐字节确定 | PASS |
| JSON 报告器 | 过 result.schema + 证据链 | `rule_metadata` 全量 53 条（逐条过 rule-metadata.schema.json） | PASS |
| SARIF 2.1.0 | 官方 schema 校验 + properties 扩展 | 通过 OASIS 官方 schema 校验（离线副本）；扩展全部在 properties；fingerprint 以命名指纹暴露 | PASS |
| 三报告一致性 | 同一发现集 | 五元组（rule_id/path/line/column/severity）跨格式一致，测试背书 | PASS |
| --output 干净 stdout | 契约 §6 | 三种格式下 stdout 均为空，提示走 stderr | PASS |
| 脱敏 | 原始秘密零泄漏 | 三种报告均断言不含匹配值（测试背书） | PASS |
| explain RULE_ID | 完整实现（P0-1） | 注册表 + 证据表 + 语料正负边界驱动；未注册规则退出 2 不虚构 | PASS |
| M2：SARIF schema 离线副本 | 下载 + 校验 | 从 OASIS 官方域落地（115,632 字节，SHA-256 见 §3） | PASS |
| M3：referencing API 迁移 | 消除弃用警告 | conftest 重写为 referencing.Registry；弃用警告清零 | PASS |
| pytest/ruff | 全过 | **223 passed + 2 skipped**（+8 报告一致性测试）；ruff 全过 | PASS |

## 2. 关键实现事实

- 新模块 `src/agentsentry/reports/`：`terminal.py`（分组渲染）、`sarif.py`（level 映射 critical/high→error、medium→warning、low/info→note；`agentsentryFingerprint/v1` 命名指纹）、`explain.py`（证据链 + 语料边界）、`metadata.py`（RuleMetadata 构造，severity_rationale 以指向 rule-plan 对应行的显式指针表达，避免 53 条文案的代码副本漂移）；
- `explain` 数据全部来自版本控制资产：注册表规格（权威）+ 检测器证据表（官方 URL/核实日期）+ 语料 expected.yaml（正/负样本边界带路径引用）；corpora 缺失时诚实省略该节；
- Registry 新增公开 `get(rule_id)`；`build_rule_metadata` 构造的 RuleMetadata 走模型全量校验（UNVERIFIED/CONSERVATIVE 上限矩阵在注册表层被强制——测试 test_registry_rejects_unverified_critical_metadata 背书）；
- 契约 §7 补充落实细则（三格式一致、SARIF properties 约束、--output 干净 stdout、逐字节确定性）。

## 3. M2 证据（SARIF schema 离线副本）

- 来源（OASIS 官方域）：`https://docs.oasis-open.org/sarif/sarif/v2.1.0/cos02/schemas/sarif-schema-2.1.0.json`（GitHub raw 镜像被本地代理拦截，官方域直连成功）；
- 落地文件：`schemas/vendor/sarif-schema-2.1.0.json`，115,632 字节；
- **SHA-256：`ad6db49878699b091f3eeb765b6e29e92a34bad4da88664d000c923b549c3a25`**；
- 注：OASIS cos02 与 github/codeql-action vendored 副本（约 110KB）可能存在 cos02/正式版差异——以官方域 cos02 为准并在此记录；后续如需切换以 SHA-256 复核。

## 4. 实际命令与退出码

```
python -m pytest                                  # 223 passed, 2 skipped（0 弃用警告）
python -m ruff check .                            # all checks passed
agentsentry-cli scan corpora --format sarif --output out.sarif   # 写入成功，官方 schema 校验 PASS
agentsentry-cli scan corpora --format terminal                   # 分组渲染正常
agentsentry-cli explain MCP_ENV_HARDCODED_SECRET                 # 证据链 + 语料边界输出正常
agentsentry-cli explain DOES_NOT_EXIST                           # exit 2，不虚构
```

## 5. 偏差与如实记录

- **D10（测试更新，行为变更所致）**：阶段 03 骨架期的 4 项旧预期（sarif 退出 2、explain 未实现、UNVERIFIED critical 测试规格）按阶段 06 新契约更新；其中 UNVERIFIED 测试规格从 critical 改为 low（UNVERIFIED 合法上限），并新增"注册表规格 × 上限矩阵拒绝"测试；
- **D11（fail-on none 语义澄清）**：`--fail-on none` 的冻结语义是"任何发现即触发退出 1"（§5），不是"从不退出 1"；报告类测试使用 `--fail-on critical` 取得干净退出。文档无需变更，但此语义在 README 阶段需显式说明（记入阶段 09/10 待办）；
- **D12**：explain 的 severity_rationale 以"指向 rule-plan 对应行"的指针表达而非复制全文——理由：避免 53 条文案双份维护漂移；rule-plan 为版本控制资产，指针可追溯；
- **M4（沿用）**：pytest 0 弃用警告（M3 已清偿）；2 个符号链接测试仍 skip（阶段 08 CI 必查项不变）。

## 6. 安全红线自查

- 三种报告 + explain 全程不渲染匹配值（测试断言背书）；evidence 恒为 `<redacted>`；✓
- 全程离线：pytest-socket 强制 + schema 全部本地解析（$id 与 vendor 副本均入 referencing.Registry）；✓
- 不执行被审计配置中的命令；不读 Git 历史；不自动修复；✓
- 无"首个/唯一"类宣称；指标口径仅限公开合成语料；✓
- 未创建远程仓库 / Release / PyPI 发布；✓

## 7. 本阶段 commit

见仓库 `git log`（提交信息 `feat: add reporters and explain`；hash 由执行环境程序化读取，未手写）。
