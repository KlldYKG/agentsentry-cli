# Roadmap — v0.2 路线图

> 状态：**IMPLEMENTED（2026-12-14）**——草案经所有者"继续"批复（2026-12-14）后实施完毕，
> RM-1..RM-5 全部落地并经全部门禁复验（详见文末 §6 实施结果与前提勘误；
> 修复记录同步于 `docs/known-limitations.md` §7）。
> 输入：`docs/known-limitations.md` v0.1.0 已知局限 7 项 ＋ 阶段 00 冻结红线（零网络、不读 Git 历史、
> 默认脱敏、语料指标红线、四值证据状态）。

## 0. 纪律继承（不可协商）

v0.2 的每一条新增/修改规则都必须满足与 v0.1.0 相同的门禁，无例外：

1. 语料：每条规则 ≥1 正样本 + ≥1 负样本，全语料 0 误报红线，`--enforce` 在 CI 每次推送上执行；
2. 证据状态：新增规则进入 `evidence_table`，标注 VERIFIED / CONSERVATIVE_ASSUMPTION / UNVERIFIED；
   UNVERIFIED 仅 info/low，永不阻断 CI（契约 §5）；
3. 测试：新规则含检测测试 + 退出码语义测试；`test_repo_hygiene` 回归持续有效；
4. 发布：走 `docs/release-checklist.md` 同一流程，版本 0.2.0，CHANGELOG 逐条对应本文条目编号；
5. 虚构秘密：所有新增语料值全部为虚构且明显无效的形态。

## 1. P1——检出缺口（安全价值直接，优先实现）

### RM-1 GitHub Actions 临时 token（`ghs_`/`ghu_`）

- 对应局限：known-limitations §1 第 2 条；
- 方案：新增规则 `SECRETS_GITHUB_ACTIONS_TOKEN`（`ghs_`/`ghu_` + 40 位 base62/字符集按现有
  `ghp_` 规则的字符类口径，长度与字符集以官方文档为准并在 evidence_table 记录出处链接）；
- 严重度：high（与 `ghp_` 对齐）；证据状态目标：VERIFIED（官方 token 格式文档）；
- 验收口径：语料新增 2 正样本（ghs_/ghu_ 各一）+ 1 负样本（`ghs_` 后长度不足/含非法字符）；
  密钥规则检出率红线保持 100%（26/26）。

### RM-2 AWS 临时凭证 Access Key ID（`ASIA` 前缀）

- 对应局限：§1 第 1 条；
- 方案：扩展现有 `SECRETS_AWS_ACCESS_KEY` 或拆分新规则覆盖 `ASIA` + 16 位大写十六进制；
  保留 `AKIA` 原判定不变（避免回归）；high-entropy 兜底不受影响；
- 严重度：high；证据状态目标：VERIFIED（AWS 官方 IAM 文档）；
- 验收口径：语料新增 1 正样本（ASIA）+ 2 负样本（AKIA 继续命中、ASIA 长度错误不误报）；
  全语料 0 误报红线保持。

### RM-3 连接串凭据含 `@` 的密码形态

- 对应局限：§1 第 3 条；
- 方案：对 `scheme://user:pass@host` 形态采用**按最后一个 `@` 分割**的判定修正，密码段含 `@`
  时仍能完整覆盖；实现前先在语料中固化当前漏检样例作为回归对照；
- 风险：URL 形态多变（IPv6 host、%编码），需保守字符类边界，避免把 URL 中的普通片段误报；
- 验收口径：语料新增 2 正样本（密码含 `@` 的 postgres/mysql 形态，虚构值）+ 2 负样本
  （不含凭据的普通 URL、`@` 在 host 段的合法形态）；正样本检出 100%，负样本 0 误报。

## 2. P2——AI 配置判定精度（降误报/提定位，保守方向不变）

### RM-4 Codex config.toml 结构化解析（tomllib）

- 对应局限：§2 第 2 条；
- 方案：Python ≥3.11 自带标准库 `tomllib`（零新依赖、离线），将 `CODEX_NETWORK_ACCESS_OPEN` 等
  Codex TOML 规则从行级匹配升级为"解析成功 → 按表段语义判定；解析失败 → 回退行级匹配（保守方向）"；
- 纪律：**解析失败必须回退而非静默跳过**——宁可多报不漏报的红线不变；
- 验收口径：语料新增负样本（`network_access = true` 出现在无关表段）当前误报 → 修复后 0 误报；
  原有正样本全部继续命中（无回归）；畸形 TOML 回退路径有专项测试。

### RM-5 压缩单行 JSON 的定位粒度

- 对应局限：§2 第 1 条；
- 方案：JSON 规则在解析成功后利用 `json.JSONDecoder` 的位置信息（`raw_decode`/异常列号）把
  finding 位置映射到成员级，替代"一律报 line 1"；仅改定位，不改判定语义（无新增/减少 finding）；
- 验收口径：语料新增 1 个压缩单行 JSON 案例，断言 finding 的 line/column 指向对应成员；
  现有 28 条 AI 规则语料结果逐条不变（diff 为零）。

## 3. P3——维持现状/文档化（不进 v0.2 实现，除非所有者改判）

| 条目 | 对应局限 | 处置理由 |
|---|---|---|
| RM-6 `codex` 别名/包装脚本间接调用识别 | §2 第 4 条 | 识别包装脚本属于启发式扩张，误报风险大于价值；维持"依赖行内 `codex` 关键字"并在 README 已声明 |
| RM-7 `*_COMMITTED` 的 .gitignore 近似 | §2 第 3 条 | 红线（不读 Git 历史）决定了这是设计边界而非缺陷；README 已指引 `git ls-files` 自查 |
| RM-8 Windows 本机 symlink 用例 skip | §3 | CI Linux runner 已实际执行并通过；随 CI 持续覆盖 |
| RM-9 wheel/sdist 不含语料 | §3 | 阶段 10 已决策（诚实声明"语料见源码仓库"）；仅当出现真实用户诉求时重开 |

## 4. 版本与发布

- 版本号：0.2.0；CHANGELOG 新增条目逐条引用 RM 编号；
- 已知局限文档随发布同步更新：RM-1/2/3/4/5 关闭后从局限清单移除并留修复记录表（对齐 §6 格式）；
- 发布流程与双闸门（GitHub Release → PyPI）复用 `docs/release-checklist.md`，无需新增配置
  （Trusted Publishing 已配置并经 ISSUE-P04 验证）。

## 5. 明确不做（v0.2 non-goals）

- 任何联网校验（哈希查询、token 有效性验证）——零网络红线；
- 读取 Git 历史/对象——红线；
- 启发式大扩面（第三方编辑器配置、更多 SaaS token）——逐条按 P0-1 证据链评估后才纳入，
  不做批量扫入；
- Action 行为变更（退出码语义、输入契约）——@v0.1.0 已被第三方仓库实测锚定，v0.2 内不破坏兼容。

---

## 6. 实施结果与前提勘误（2026-12-14）

| 条目 | 原方案 | 实施结果 |
|---|---|---|
| RM-1 | 新增 `SECRETS_GITHUB_ACTIONS_TOKEN` 规则 | **前提勘误**：实证表明现有 `SECRETS_GITHUB_TOKEN`（`gh[pousr]_`+36 位字母数字）已覆盖 `ghs_`/`ghu_`/`gho_`；v0.1.0 局限表述"40 hex"有误。改为补 2 正 1 负语料固化回归，无代码变更 |
| RM-2 | 扩展 AWS 规则覆盖 `ASIA` | 按方案落地：`A(KIA\|SIA)+16`，AKIA 无回归，generic 排除表同步加 `ASIA` |
| RM-3 | 修正"密码含 `@` 不完整匹配" | **前提勘误**：实证表明该形态本就完整匹配；真实缺口为 `user@host` 无密码形态。三 URI 规则扩展覆盖，3 正语料 |
| RM-4 | Codex TOML 结构化判定 | 按方案落地（tomllib，仅 `network_access`/`writable_roots` 两表段绑定键；解析失败回退行级）。实施期初版 startswith 语义被 0 误报红线拦截，修正为精确匹配 |
| RM-5 | 压缩单行 JSON 定位 | **重定位**：实证表明单行 JSON 的列号本就精确（行号如实为 1）；真实缺口是多行数组跨行漏检。`MCP_FS_ROOT_OVERBROAD` 改全文匹配 + 偏移映射，并补单行列号测试断言 |

**门禁复验（2026-12-14）**：语料 122 案例（63 正 / 59 负）；secret 31/31 = 100%、AI 32/32 = 100%、
全语料 0 误报，`--enforce` 三类全过；pytest 233 passed；ruff 零违规；dogfood 自扫描 0 findings。

---

*批准后执行顺序建议：RM-1 → RM-2 → RM-3 → RM-4 → RM-5（每项独立 commit + 语料 + 测试，
全部门禁通过后再统一发 0.2.0）。*
