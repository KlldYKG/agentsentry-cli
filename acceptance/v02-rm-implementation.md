# 验收报告——v0.2 路线图实施（RM-1..RM-5）

> **结论：IMPLEMENTED，全部门禁复验通过（2026-12-14）。**
> 输入：`docs/roadmap-v0.2.md` 草案（所有者"继续"批复）。
> 实施纪律：与阶段 00-10 相同——每项变更独立可追溯、语料红线 `--enforce` 复验、
> 前提先行实证、发现偏差如实记录。

## 1. 逐项判定

| 条目 | 判定 | 证据 |
|---|---|---|
| RM-1（ghs_/ghu_） | **前提勘误，覆盖实证** | 实测 `SECRETS_GITHUB_TOKEN` 正则 `gh[pousr]_+[36]` 对 ghs_/ghu_/gho_ 均命中；新增语料 2 正（ghs_/ghu_）+ 1 负（过短）固化回归；无代码变更；known-limitations §1-2 表述修正 |
| RM-2（ASIA） | PASS | 正则 `A(KIA\|SIA)+16`；语料 1 正（ASIA）+ 1 负（长度错误）；AKIA 无回归（原样本+单测）；generic 排除表加 `ASIA` |
| RM-3（URI 形态） | **前提勘误 + 修复** | 实测 `user:pass@host`（密码含 @）本就完整匹配；真实缺口 `user@host` 已收录（3 规则）；语料 3 正；无密码负样本不触发 |
| RM-4（Codex TOML） | PASS | tomllib 结构化判定（`network_access`/`writable_roots` 仅限 `[sandbox_workspace_write]`）；点号键/内联表等价覆盖；畸形 TOML 回退行级（语料正样本 `fallback`）；无关表段误报消除（语料负样本 ×2 + 单测） |
| RM-5（跨行数组 + 定位） | **重定位后 PASS** | 实测单行 JSON 列号本就精确；真实缺口为多行数组漏检——`MCP_FS_ROOT_OVERBROAD` 改全文匹配 + 偏移→(行,列) 映射；语料 2 正 1 负；单行列号精确指向成员键（单测断言） |

## 2. 门禁复验（全绿）

| 门禁 | 结果 |
|---|---|
| 语料规模 | 122 案例（63 正 / 59 负，53 规则，较 v0.1.0 +15 案例） |
| secret 红线 | 31/31 = **100%**，负样本 0 误报（`--enforce` exit 0） |
| AI 配置红线 | 32/32 = **100%**，负样本 0 误报（`--enforce` exit 0） |
| 全语料红线 | 63/63 = 100%，59 负样本 0 误报（`--enforce` exit 0） |
| pytest | **233 passed**（较 226 +7：RM 专项回归） |
| ruff | 零违规（`test_ruff_clean` 回归通过） |
| dogfood 自扫描 | exit 0，0 findings |
| 证据链 | 修订规则证据行 version 2/3 + verified_at 2026-12-14（`RULES_REVISED_2026_12_14` 常量 + 契约测试） |

## 3. 实施期质量事件（如实记录）

1. **0 误报红线拦截 RM-4 初版语义偏差**：`writable_roots` 误实现为前缀匹配，基线负案例
   `"~/development"` 误报——红线当场拦截，修正为精确匹配。红线机制第三次自我实证；
2. **build_corpus 键名笔误**：附加案例误用 `suffix=` 键（生成器读 `dir_suffix`），导致 15 个
   案例覆盖基础案例目录——被"写入 122 / 落盘 107"的对账发现，修正键名后重建（教训：重建类
   脚本应有写入数与落盘数一致性自检，已人工对账，暂不引入新脚本）；
3. **dogfood 自扫描 1 findings**：源于本轮验证用临时产物 `.tmp/corpus-scan.json`（扫描结果含
   语料字符串），非仓库卫生问题——临时产物移出仓库后 dogfood 恢复 0 findings。

## 4. 文档同步清单

`docs/rule-plan.md`（RM-2/3/4/5 行）、`docs/rules/secrets.md`（AWS 行 + §5 处置注记）、
`docs/rules/ai-configs.md`（RM-4/RM-5 行）、`docs/known-limitations.md`（全面改写：§1/§2/§5/§7）、
`docs/corpus-coverage.md`（机器重建）、`README.md`/`README.zh-CN.md`（指标 31/31、32/32、0/59）、
`CHANGELOG.md`（Unreleased v0.2 段）、`pyproject.toml`（0.2.0.dev0）。

## 5. 边界声明

- 本轮**未发布**：版本仍为 0.2.0.dev0，未打 tag、未上传 PyPI；发布需按 `docs/release-checklist.md`
  单独执行并经所有者确认；
- 语料指标口径仍是公开合成语料，不外推真实仓库；
- P3 项（RM-6..RM-9）按路线图维持现状，未实施。
