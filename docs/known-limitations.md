# Known Limitations — AgentSentry CLI v0.1.0

> 本文件如实声明 v0.1.0 的已知局限与经所有者批准的延期项。
> **没有任何一项隐瞒安全或正确性问题**——每项给出影响、临时规避与计划版本。
> 指标类声明只覆盖公开合成语料（见 `docs/corpus-contract.md`），不外推为真实仓库的安全保证。
>
> 上述各局限项的 v0.2 处置规划见 `docs/roadmap-v0.2.md`（RM-1…RM-9）。

## 1. 密钥规则覆盖面（阶段 04 实现边界）

| 局限 | 影响 | 临时规避 | 计划 |
|---|---|---|---|
| AWS Access Key ID 仅覆盖 `AKIA` 前缀 | `ASIA`（临时凭证）等变体漏检 | 高熵兜底规则可能捕获键值形态；生产建议同时使用 AWS 官方侧审计 | v0.2 评估收录 |
| GitHub Actions 临时 token（`ghs_`/`ghu_` + 40 hex）未收录 | 此类 token 泄漏漏检 | `ghp_`/`gho_`/`github_pat_` 已覆盖；Actions token 建议用仓库权限侧收敛 | v0.2 评估收录 |
| 连接串凭据含 `@` 的 URI 漏检 | 形如 `postgres://user:p@ss@host` 的凭据不完整匹配 | 检测器对不含 `@` 的凭据仍可检出；复杂口令建议用密钥管理器 | v0.2 设计评估 |

## 2. AI 配置规则判定方式（阶段 05 设计取舍）

1. **行级正则 + 结构守卫混合判定**：JSON 规则先解析防畸形误报，但极度压缩（单行）JSON 上只报 line 1，跨行数组结构定位粒度粗（语义等价，位置不精确）；
2. **TOML 无完整解析器**：Codex 规则为行级语义匹配，`network_access = true` 出现在其他表段下也会触发——保守方向，宁可多报不漏报；
3. **`*_COMMITTED` 规则以 .gitignore 覆盖近似"是否被跟踪"**：本工具不读 Git 历史（红线），已被 gitignore 但实际已被跟踪的文件不会被标记——请以 `git ls-files` 自查为准；
4. **`codex` CLI 开关规则依赖行内 `codex` 关键字**：经别名/包装脚本间接调用不会被识别。

## 3. 引擎与平台

| 局限 | 影响 | 临时规避 | 计划 |
|---|---|---|---|
| 符号链接测试在 Windows 上 skip | Windows 本机跳过 2 个 symlink 用例（无创建权限）；Linux runner（CI）上已实际执行并通过 | 引擎 symlink 跳过路径另有 OSError 隔离测试背书 | 随 CI 持续覆盖 |
| wheel/sdist 不包含语料 | 安装态 `explain` 诚实省略语料边界节（标注"语料见源码仓库"） | 完整语料在 GitHub 源码仓库与 docs/corpus-coverage.md | 阶段 10 决定是否随包分发 |

## 4. CI 阻断语义（重要）

- `--fail-on none` 的冻结语义是 **"任何发现即退出 1"**（none 是最低阈值，不是"从不拦截"）。"只报告不拦截"请勿依赖此开关，报告格式与退出码解耦使用；
- UNVERIFIED 级发现无论 fail-on 设什么都不阻断 CI（契约 §5，测试背书）。

## 5. 发布前置配置（所有者操作项）

- **PyPI 受保护 environment**：`release.yml` 引用名为 `pypi` 的 environment（Trusted Publishing），需所有者在仓库 Settings → Environments 创建并绑定 PyPI（ISSUE-U05，阻塞 PyPI 上传，不阻塞 GitHub Release 附着制品）。

## 6. 修复记录（阶段 08 runner 验证期发现，阶段 09 关闭）

| Issue | 级别 | 修复 commit | 回归测试 | 当前状态 |
|---|---|---|---|---|
| ISSUE-P01（对抗脚本 14 处 lint 违规） | P2 | `fec1384` | `test_repo_hygiene.py::test_ruff_clean` + `test_all_scripts_compile` | 已修复（CI #2 ruff ✅） |
| ISSUE-P02（5 个语料夹具被 .gitignore 排除） | P2 | `4200ea2` | `test_repo_hygiene.py::test_corpus_fixtures_all_tracked` | 已修复（CI #3 pytest ✅） |
| ISSUE-P03（CI SARIF 步骤误用阈值退出码） | P2 | `44b34b1` | 步骤显式退出码语义 + 注释依据 | 已修复（CI #4/#5 ✅） |
