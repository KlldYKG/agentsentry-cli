# acceptance/phase-05.md — 阶段 05 验收报告：四类 AI 配置审计器

> 日期：2026-12-09
> 输入基线：阶段 04 提交（f9f3f50，feat: add secret detectors）
> 结论：**DONE**（所有必选项 PASS；偏差如实记录于 §5）
> 本报告不构成公开发布授权；发布前仍须所有者单独输入"确认公开发布"。

## 1. 阶段目标与完成情况

| 项 | 要求 | 结果 | 判定 |
|---|---|---|---|
| U1–U6 复验 | 阶段 05 前逐条复验官方资料 | 全部完成：U1/U2/U4/U5 已核实（官方域），U3 已核实（证实 Cursor auto-run 无 mcp.json 文件级语义），U6 部分完成（直连被代理拦截，结构经 3 独立来源交叉确认，离线副本推迟至阶段 06 并附校验） | PASS（U6 有明确后续动作） |
| 规则数量 | 四类各 ≥6 | Claude Code 7、Codex 8、Cursor 6、通用 MCP 7（合计 28） | PASS |
| 证据状态 | 每条四值状态 + 官方来源 + 核实日期 + 版本范围 | evidence_table() 28 行全量覆盖；VERIFIED 12 / CONSERVATIVE_ASSUMPTION 16 / UNVERIFIED 0 | PASS |
| 预埋问题检出 | 100% | **28/28 = 100%**（acceptance/aiconfig-metrics.json） | PASS |
| 负样本误报 | ≤5%（预埋口径） | **0/54 = 0%**（全语料负案例，含畸形 JSON） | PASS |
| 密钥回归 | 重跑 secrets 红线防共享回归 | **25/25 = 100% 检出，0% 误报**（acceptance/secrets-metrics.json，--enforce exit 0） | PASS |
| 全语料一致性 | rule-ids.json ↔ 注册表 ↔ rule-plan 三方一致 | 测试背书（test_rules_json_matches_registry 等） | PASS |
| 严重度上限 | UNVERIFIED→info/low；CONSERVATIVE_ASSUMPTION→≤medium | 上限测试覆盖注册表全部 53 条规格 | PASS |
| 脱敏 | 全量 evidence=<redacted>，匹配值零泄漏 | 测试背书（逐 spec 断言） | PASS |
| 畸形 JSON | 不可解析不得产出发现 | 专测 + 语料边界负案例通过 | PASS |
| pytest/ruff | 全过 | **214 passed + 2 skipped**（+37 AI 测试）；ruff 全过 | PASS |

## 2. 关键实现事实

- 新模块 `src/agentsentry/detectors/aiconfig/`（py.typed）：28 条规则、共享语义值检查（凭据键名正则 + 插值/占位符排除清单）、行级判定 + mcpServers JSON 解析守卫；
- **跨文件规则**（CLAUDE_ENV_READABLE / CLAUDE_SETTINGS_LOCAL_COMMITTED / CURSOR_MCP_JSON_COMMITTED / MCP_FILE_WITH_SECRETS_COMMITTED）：扫描根内只读辅助访问——最近 `.gitignore` 逐级上溯（按 gitignore 目录相对路径匹配）、同级 `.env*` 存在性；registry 与 contracts §2 已按"离线、只读、不越扫描根、不读 Git 历史"修订；
- 新增规则 `CODEX_APPROVAL_POLICY_UNTRUSTED`（low，VERIFIED）：U2 复验发现官方已停用 `untrusted` 取值且可致客户端无法启动（00-research.md §7）；
- rule-plan 同步：52→53 条；`CODEX_MCP_PLAINTEXT_URL`/`CLAUDE_MCP_JSON_PLAINTEXT_URL` 升级 VERIFIED（U1/U2）；四类 applicable_versions 注记更新（仍 unknown，不猜测）。

## 3. 实际命令与退出码

```
python scripts/build_corpus.py                       # 107 cases, 53 rules
python scripts/corpus_metrics.py --scan-result ... --category ai_config --enforce   # exit 0
python scripts/corpus_metrics.py --scan-result ... --category secret    --enforce   # exit 0
python scripts/corpus_metrics.py --scan-result ...（全语料）                        # exit 0
python -m pytest                                     # 214 passed, 2 skipped
python -m ruff check .                               # all checks passed
```

## 4. 指标快照（口径=公开合成语料）

| 指标 | 值 |
|---|---|
| AI 配置检出率 | 100%（28/28 required） |
| AI 负样本误报率 | 0% |
| 密钥检出率（回归） | 100%（25/25） |
| 密钥负样本误报率（回归） | 0% |
| 全语料负案例误报 | 0/54 |
| 发现总数（语料扫描） | 89 findings / 220 files / 0 warnings |

## 5. 偏差与开发中修复（如实记录）

- **D5（契约修订，有依据）**：Detector 协议由"不得读取 FileContext 之外路径"修订为"可在扫描根内做额外只读访问"——四条跨文件规则所需；红线不变（离线/只读/不越根/不读 Git 历史），contracts.md §2 与 registry docstring 已同步。
- **D6（测试暴露的规划矛盾，按纪律降级）**：`MCP_ENV_HARDCODED_SECRET` 规划期为 high + CONSERVATIVE_ASSUMPTION，违反 P0-1 上限矩阵（≤medium）——该矛盾自阶段 01 潜伏，本阶段新增的"注册表规格 × 上限矩阵"测试首次覆盖此层后暴露；已降级 medium 并同步 rule-plan / rule-ids.json / 实现。教训：上限测试今后覆盖注册表层而非仅 RuleMetadata 层。
- **D7（生成器潜伏 bug）**：阶段 02 起负案例的 `allowed=` 键从未写入 expected.yaml（生成器只读 `neg_allowed`）——本阶段真实检测器上线后被"误报"判定暴露；已修复为 neg_allowed 缺省回退 allowed，并对既有案例补齐 allowed 例外清单。
- **D8（指标判定暴露的作用域缺陷）**：初版作用域用路径前缀匹配（`.cursor/` 开头），对语料嵌套目录不生效；已改为路径分段匹配。gitignore 上溯匹配同步修正为"相对各 .gitignore 所在目录"（gitignore 语义）。
- **D9**：正样本凭据值含 `fake` 字样与检测器占位词排除清单冲突，导致 3 例漏报——属样本措辞问题，按纪律修正样本值（规则语义不变）。
- **M2（U6 尾巴）**：SARIF schema 离线副本推迟至阶段 06，下载后须与 codeql-action vendored 副本比对 SHA-256。
- **M3**：pytest 16 warnings 为 jsonschema RefResolver 弃用警告（M1 历史项，未迁移 referencing API）——迁移延后至阶段 06 一并处理（同一依赖面）。

## 6. 安全红线自查

- 扫描与测试全程离线（pytest-socket 强制）；零网络验证密钥；未执行被审计配置中的任何命令；✓
- 无真实密钥：新增样本全部为明确无效的虚构字符串（`git grep` 抽查确认）；✓
- evidence 全量 `<redacted>`，message/remediation 不含匹配值（测试背书）；✓
- 不读 Git 历史、不自动修复、不扫描个人目录；✓
- 无"首个/唯一/全面优于"类宣称；指标口径仅限公开合成语料；✓

## 7. 本阶段 commit

见仓库 `git log`（提交信息 `feat: add ai-config detectors`；hash 由执行环境程序化读取，未手写）。
