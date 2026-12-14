# Release Checklist — v0.1.0

> 执行纪律：每步完成后再进行下一步；任何失败保留现状并报告，不重试危险
> 操作、不跳 Hook、不强制推送。凭据只在本机使用，不写入任何文件。
> 前置确认：流程一（AUTHOR_NAME=kaigeyu ✅）、流程二（pypi environment +
> PyPI pending publisher ✅）已完成；本清单执行以所有者输入"确认公开发布"
> 为唯一触发条件。

## 0. 公开前最终检查（发布命令发出前逐项打勾）

- [ ] CI 最新 run 四组矩阵全绿（含双类红线 `--enforce` 与 SARIF 官方 schema 校验）
- [ ] Dogfood 工作流绿（自扫描 0 findings）
- [ ] `acceptance/phase-09-final.md` 结论为 GO
- [ ] `CHANGELOG.md`、`docs/known-limitations.md`、README 双语内容已过审
- [ ] `git status` 干净；HEAD = `chore: finalize v0.1.0 release candidate` 及其后的文档提交
- [ ] wheel/sdist 内容核对通过（语料/测试/文档不随包；LICENSE/METADATA 正确）
- [ ] 语料与示例中密钥均为虚构值（最终抽查）
- [ ] **所有者明确输入"确认公开发布"** ← 唯一触发条件

## 1. 推送 tag（由执行助手完成）

```bash
git tag -a v0.1.0 -m "AgentSentry CLI v0.1.0 — first release candidate"
git push origin v0.1.0
```

tag 推送本身不构成公开发布（仓库此刻仍为私有）。

## 2. 仓库私有转公开（所有者在网页执行）

1. 打开 https://github.com/KlldYKG/agentsentry-cli/settings
2. 拉到底部 **Danger Zone** → **Change repository visibility** → **Change to public**
3. 按提示输入仓库名确认（GitHub 会再次要求打字确认，防误触）

转公开后 CI/dogfood 会自动再跑一轮（公开状态下的第一次全绿即发布证据）。

## 3. 创建 GitHub Release（所有者在网页执行；release.yml 的 release 事件会自动附着构建制品）

1. 打开 https://github.com/KlldYKG/agentsentry-cli/releases/new
2. 选择 tag `v0.1.0`
3. 标题：`v0.1.0 — first release candidate`
4. 说明：粘贴 `CHANGELOG.md` 的 0.1.0 条目（可附"已知局限"链接）
5. 可选：从 `release.yml` 的 artifact 中附加 sdist/wheel（或仅依赖 PyPI 渠道）
6. 点 **Publish release**（确认是 Publish，不是 Save draft）

## 4. PyPI 发布（所有者触发；双闸门保护）

1. 打开 https://github.com/KlldYKG/agentsentry-cli/actions/workflows/release.yml
2. **Run workflow** → 分支 `main` → `publish_pypi` 填 **`true`** → 运行
3. 若 `pypi` environment 配置了 Required reviewers：在 run 页面点 **Review deployments** → 批准 `pypi`
4. 工作流执行 build → twine check → PyPI Trusted Publishing 上传
5. 失败处理：保留现状、贴日志给执行助手；**不重试上传**（PyPI 对同名文件禁止重传，需先诊断）

## 5. 发布后验证（由执行助手完成并记录证据）

- [ ] 全新虚拟环境 `pip install agentsentry-cli==0.1.0` 成功
- [ ] `agentsentry-cli --help` 正常；`--version` 输出 0.1.0
- [ ] 对 `examples/demo-project` 跑合成演示扫描，输出与 README 节选一致
- [ ] 安装态 `explain` 正常（语料节诚实省略）
- [ ] 用 tag `v0.1.0` 在一个测试仓库 PR 上验证 Action（引用 `@v0.1.0`）
- [ ] 记录三个 URL：PyPI 页、GitHub Release 页、Action run 页 → 回填本文件

## 6. 回滚方式

| 场景 | 动作 |
|---|---|
| Release 内容有误（未发 PyPI） | 删除 Release + 删除 tag + 修复后重新打 tag |
| PyPI 包有问题 | PyPI **不可删除/覆盖同名版本**——只能发 0.1.1 修复版；紧急情况可在 PyPI 项目页 yank（从默认解析中隐藏，已装用户不受影响） |
| Action 恶意利用嫌疑 | 立即 disable Actions（Settings → Actions → Disable），撤检代码后再启用 |
| 仓库内容异常 | 转回 Private（可逆），排查后重新转公开 |

## 7. 已知未完成项（发布后如实标注，不得用源码安装冒充）

- （发布后回填）三个渠道 URL：
  - **PyPI**：https://pypi.org/project/agentsentry-cli/ （0.1.0，wheel 44624B + sdist 62846B，上传 2026-12-14T12:01Z）
  - **GitHub Release**：https://github.com/KlldYKG/agentsentry-cli/releases/tag/v0.1.0
  - **PyPI 上传 Action run**：https://github.com/KlldYKG/agentsentry-cli/actions/runs/49281333055 （Release #3，success）
- ✅ 发布后验证（2026-12-14 实测）：全新 venv `pip install agentsentry-cli==0.1.0` 成功；`--version`=0.1.0；demo 扫描 20 findings 与 README 一致；安装态 `explain` 证据链正常（语料节诚实省略）；PyPI 官方 API 元数据核对（author=kaigeyu、MIT、requires-python>=3.11、Owner=KlldYKG）；
- ⏳ **Action @v0.1.0 测试 PR 验证**：dogfood 已持续验证 Action 实跑（`./` 引用，五连绿），但"第三方仓库以 `@v0.1.0` 引用"的路径需要一个独立的测试仓库（所有者创建后即可做，文件清单可由执行助手提供）——挂账至下一步验证；
- Windows runner 上 Action 的 `github.action_path` 路径处理仍未实测（known-limitations 观察项）；
- 发布事故记录：Release run #2 失败 = ISSUE-P04（publish job 缺 `id-token: write`，OIDC 交换失败，**无文件到达 PyPI**）；修复 b642bbe 后 run #3 成功。
