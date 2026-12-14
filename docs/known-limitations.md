# Known Limitations — AgentSentry CLI

> 本文件如实声明当前版本的已知局限与处置状态。**没有任何一项隐瞒安全或正确性问题**——
> 每项给出影响、临时规避与计划版本。指标类声明只覆盖公开合成语料（见 `docs/corpus-contract.md`），
> 不外推为真实仓库的安全保证。
>
> v0.1.0 局限的 v0.2 处置（RM-1..RM-5）已于 2026-12-14 完成并经全部门禁复验，
> 见 `docs/roadmap-v0.2.md` 与文末 §7 修复记录。

## 1. 密钥规则覆盖面（v0.2 状态）

| 原局限（v0.1.0） | v0.2 处置 | 状态 |
|---|---|---|
| AWS Access Key ID 仅覆盖 `AKIA` 前缀 | RM-2：判定扩展至 `AKIA` 与 `ASIA`（各 +16 位），`AKIA` 无回归 | ✅ 已修复 |
| GitHub Actions 临时 token（`ghs_`/`ghu_` + 40 hex）未收录 | RM-1：**前提勘误**——实证（regex 行为 + 语料）表明现有 `SECRETS_GITHUB_TOKEN` 规则（`gh[pousr]_` + 36 位字母数字）**本就覆盖** `ghs_`/`ghu_`/`gho_`；原表述"40 hex"格式前提有误。已补 2 正 1 负语料样本固化回归防线 | ✅ 覆盖实证 + 样本固化 |
| 连接串凭据含 `@` 的 URI 漏检 | RM-3：**前提勘误**——实证表明 `user:pass@host`（密码含 `@`）本就完整匹配；真实缺口是 `user@host` 无密码形态，已扩展覆盖（mongodb/postgres/mysql 三规则） | ✅ 已修复（缺口重定位） |

## 2. AI 配置规则判定方式

1. **（v0.2 RM-4 已修复）Codex TOML 行级误报**：`network_access` / `writable_roots` 改为 stdlib
   `tomllib` 结构化判定，仅 `[sandbox_workspace_write]` 表段触发（点号键与内联表形态等价覆盖）；
   解析失败回退行级匹配（保守方向不变：宁多报不漏报）。其余 Codex 规则保持行级匹配；
2. **（v0.2 RM-5 已修复）跨行数组漏检**：`MCP_FS_ROOT_OVERBROAD` 改为全文匹配 + 偏移→(行,列) 映射，
   多行 `args` 数组不再漏检；压缩单行 JSON 的列号经测试断言精确指向成员键（行号如实为 1）；
3. **`*_COMMITTED` 规则以 .gitignore 覆盖近似"是否被跟踪"（维持）**：本工具不读 Git 历史（红线），
   已被 gitignore 但实际已被跟踪的文件不会被标记——请以 `git ls-files` 自查为准；
4. **`codex` CLI 开关规则依赖行内 `codex` 关键字（维持）**：经别名/包装脚本间接调用不会被识别。

## 3. 引擎与平台

| 局限 | 影响 | 临时规避 | 计划 |
|---|---|---|---|
| 符号链接测试在 Windows 本机 skip | Windows 本机跳过 2 个 symlink 用例（无创建权限）；CI 双平台矩阵持续执行 | 引擎 symlink 跳过路径另有 OSError 隔离测试背书 | 随 CI 持续覆盖 |
| wheel/sdist 不包含语料 | 安装态 `explain` 诚实省略语料边界节（标注"语料见源码仓库"） | 完整语料在 GitHub 源码仓库与 docs/corpus-coverage.md | 仅在出现真实用户诉求时重开 |

## 4. CI 阻断语义（重要）

- `--fail-on none` 的冻结语义是 **"任何发现即退出 1"**（none 是最低阈值，不是"从不拦截"）。"只报告不拦截"请勿依赖此开关，报告格式与退出码解耦使用；
- UNVERIFIED 级发现无论 fail-on 设什么都不阻断 CI（契约 §5，测试背书）。

## 5. 发布前置配置（已于 v0.1.0 发布时关闭）

- ~~PyPI 受保护 environment~~：所有者已于发布前创建 `pypi` environment 并配置 Trusted Publishing
  （ISSUE-P04 修复 `b642bbe` 后上传成功），本项已关闭。

## 6. 修复记录（阶段 08 runner 验证期发现，阶段 09 关闭）

| Issue | 级别 | 修复 commit | 回归测试 | 当前状态 |
|---|---|---|---|---|
| ISSUE-P01（对抗脚本 14 处 lint 违规） | P2 | `fec1384` | `test_repo_hygiene.py::test_ruff_clean` + `test_all_scripts_compile` | 已修复（CI #2 ruff ✅） |
| ISSUE-P02（5 个语料夹具被 .gitignore 排除） | P2 | `4200ea2` | `test_repo_hygiene.py::test_corpus_fixtures_all_tracked` | 已修复（CI #3 pytest ✅） |
| ISSUE-P03（CI SARIF 步骤误用阈值退出码） | P2 | `44b34b1` | 步骤显式退出码语义 + 注释依据 | 已修复（CI #4/#5 ✅） |

## 7. 修复记录（v0.2，RM-1..RM-5，2026-12-14）

| 条目 | 内容 | 前提勘误 | 回归防线 |
|---|---|---|---|
| RM-1 | ghs_/ghu_ 覆盖实证（无代码变更） | ✔ "40 hex 未收录"表述有误 | 2 正 1 负语料样本 |
| RM-2 | AWS `ASIA` 前缀收录 | — | 1 正 1 负语料 + 单测 |
| RM-3 | 三 URI 规则 `user@host` 无密码形态收录 | ✔ "含 @ 不完整匹配"表述有误 | 3 正语料 + 单测 |
| RM-4 | Codex `network_access`/`writable_roots` 结构化判定（tomllib + 回退） | — | 2 正 2 负语料 + 单测（含回退路径） |
| RM-5 | `MCP_FS_ROOT_OVERBROAD` 全文匹配支持多行数组；单行 JSON 列号断言 | — | 2 正 1 负语料 + 单测 |

实施期质量事件：RM-4 初版把 `writable_roots` 语义实现为前缀匹配（startswith），被全语料
0 误报红线当场拦截（基线负案例 `"~/development"` 误报）——已修正为与 v0.1.0 行级正则一致的
**精确匹配**纪律。红线机制第三次自我实证（前两次：阶段 02 语料生成器 bug、阶段 05 严重度
上限矛盾）。
