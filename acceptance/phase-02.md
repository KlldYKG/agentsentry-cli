# 阶段 02 验收报告 — 合成语料库与指标工具

- 输入基线：阶段 01 终态（初版 `ad40b29` + P0 增强 `1bdd1b2`，结论 DONE）
- 执行日期：2026-12-09
- 结论：**DONE**

## 一、实际完成

| 任务 | 状态 | 证据 |
|---|---|---|
| 正样本：51 条规则每条 ≥1 独立小案例（密钥全部为明确无效的虚构字符串：占位符、厂商文档规范示例、明显假序列） | 完成 | corpora/positive/（51 案例） |
| 负样本：每规则 ≥1 合法或易误报案例（环境变量引用、占位符、注释、具体命令、`${env:}` 插值、已 gitignore 等），另含 1 个畸形 JSON 边界负案例 | 完成 | corpora/negative/（52 案例） |
| 每案例 expected.yaml（required/allowed/forbidden 语义；负案例 target_rule_id 声明保护规则；两处负案例的 allowed 例外均附理由） | 完成 | 各案例目录，全部通过 schema 校验 |
| scripts/build_corpus.py：语料生成器与出处记录（重生成须与 rule-plan 同步） | 完成 | scripts/build_corpus.py |
| rules/rule-ids.json：51 条规则机器可读清单（id/category/tool/severity/verification_status），作为指标工具权威输入 | 完成 | rules/rule-ids.json |
| scripts/corpus_metrics.py：corpus 校验、覆盖/缺样本报警（非零退出）、逐规则+总检出率/误报率、fingerprint 去重、漏报误报清单、机器可读质量报告（corpus_version/scanner_version/command/per_rule/totals/false_*）、coverage markdown 生成、--enforce 红线模式 | 完成 | scripts/corpus_metrics.py |
| docs/corpus-coverage.md：逐规则列出正负样本路径与缺失报警 | 完成 | docs/corpus-coverage.md（工具生成） |
| tests/test_metrics.py：方案要求的五类场景单测 + 缺样本报警 + 校验失败 + 覆盖文档 + 真实语料一致性 | 完成 | tests/test_metrics.py（14 个测试） |

**语料规模**：103 个案例 = 51 正 + 52 负（51 对 + 1 畸形 JSON）；51 条规则（密钥 24、Claude Code 7、Codex 7、Cursor 6、通用 MCP 7）。

## 二、验证命令及退出码

```text
python scripts/build_corpus.py                                   → exit 0（103 cases; rules: 51）
python scripts/corpus_metrics.py --corpus-version git-head --coverage-md docs/corpus-coverage.md
                                                                 → exit 0（校验通过、无缺样本；未提供 --scan-result，故无伪造的检出数字，totals=null）
python -m pytest                                                 → 94 passed（exit 0；累计 80→94）
python -m ruff check .                                           → All checks passed（exit 0）
```

## 三、验收标准逐项判定

| 标准 | 判定 | 证据 |
|---|---|---|
| 20+ 密钥规则与 4×6+ 配置规则均有 ≥1 正 ≥1 负样本 | PASS | 51 条规则全覆盖，missing_samples=[]（coverage md + compute_report 断言） |
| 所有 expected.yaml 通过 schema 校验 | PASS | load_cases 校验 + tests::test_all_expected_yaml_validate |
| 覆盖检查无缺口 | PASS | test_real_corpus_has_no_missing_samples + 工具运行 exit 0 |
| 指标工具五类单测全过，公式与报告一致 | PASS | test_metrics.py::TestFiveScenarios（全命中/漏报/误报/allowed/重复五场景） |
| 重复发现不得虚增检出率 | PASS | test_5_duplicates_do_not_inflate（同 fingerprint 三条 → hit=1） |
| 不得伪造实际扫描结果 | PASS | 未提供 --scan-result 时 totals=null；corpus_metrics.py 不含任何预置检出数据；本阶段未实现生产检测器 |
| 禁止真实密钥/个人数据/版权样本 | PASS | 密钥全部为虚构（ghp_+FAKE 序列、AWS 文档规范示例 AKIAIOSFODNN7EXAMPLE 等）；无个人数据 |

## 四、未解决问题与偏差

- **D1（规则数 52→51）**：`CURSOR_MCP_AUTORUN_HINT` 移除（阶段 02 构建语料时发现：官方仅核实免询问行为本身，配置存储位置 UNVERIFIED，不存在可核实的文件级触发语义；占位正样本=伪造检出，违反 P0-2 可复现原则）。Cursor 类保持 6 条达标；该主题降级为文档提示（阶段 05 写入 docs/rules/ai-configs.md 与 explain 输出）。rule-plan.md 已同步修订并注明理由。
- **D2（Schema 命名）**：执行方案要求 `schemas/corpus.schema.json`；本仓库沿用阶段 01 已建立并被 corpus-contract.md 引用的 `schemas/corpus-expected.schema.json`，保持单一来源。功能等价。
- **D3（负样本 allowed 例外）**：两个"已 gitignore"负案例（CURSOR_MCP_JSON_COMMITTED、MCP_FILE_WITH_SECRETS_COMMITTED）中，硬编码凭据仍会触发 ENV_SECRET 类规则——按契约以 allowed 显式豁免并在 description 写明理由（跟踪规则不触发、凭据规则应触发），这是边界语义的正确表达而非掩盖。
- **M1（生成器 Bug 修复记录）**：build_corpus.py 初版把正/负样本按单一 kind 输出，导致负样本缺失；被指标工具的缺样本报警当场捕获（报警机制有效性的一次实证）后修复重生成。

## 五、安全与隐私检查

- 密钥样本全部为明确无效的虚构字符串（无真实密钥）；AWS 样本使用官方文档公开的规范示例值；
- 无个人数据、无受版权保护的仓库样本；样本文件极小且单问题可定位；
- 指标工具零网络（无 socket 调用；测试套件全局禁网）；不读取 .git/；不扫描个人目录；
- expected.yaml 与报告中不含原始秘密值（仅路径与规则 ID）。

## 六、本阶段 commit hash

```text
<提交 test: add synthetic security corpus，hash 由 git log 程序化读取>
```

## 七、下一阶段所需输入（阶段 03）

- contracts.md（引擎契约：安全遍历、忽略、基线、退出码）、corpora/ 语料与 rule-ids.json（阶段 03 用临时测试检测器驱动引擎测试）；
- 交付：engine（遍历/注册表/超时隔离/统计）、CLI scan 全流程、.agentsentry.toml 忽略、--baseline/--update-baseline、异常输入测试、100k 文件遍历实测。
