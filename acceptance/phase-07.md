# acceptance/phase-07.md — 阶段 07 验收报告：GitHub Action 与四组 CI

> 日期：2026-12-10
> 输入基线：阶段 06 提交（0c1124e，feat: add reporters and explain）+ Q3 决议提交（fd8422c）
> 结论：**DONE**（本阶段为文件交付与本地可验证部分；GitHub runner 上的实际执行属阶段 08 创建远程仓库后的验证项，见 §5）
> 本报告不构成公开发布授权；公开仓库与 PyPI 发布仍须所有者单独输入"确认公开发布"。

## 1. 完成情况

| 项 | 要求 | 结果 | 判定 |
|---|---|---|---|
| 四组 CI 矩阵 | ubuntu/windows × Python 3.11/3.12 | `.github/workflows/ci.yml`：ruff + pytest + 语料红线双类 `--enforce` + SARIF 官方 schema 校验；permissions 最小化（contents: read） | PASS |
| GitHub Action | 复合 Action，根目录 `action.yml` | composite；6 个 inputs（path/fail-on/format/output/baseline/max-file-bytes）；2 个 outputs（findings/report-file）；branding shield/red；从 `github.action_path` 安装包；退出码透传 | PASS |
| 发布流程 | PyPI/GitHub Release 流程文件 | `release.yml`：dispatch 默认 `publish_pypi=false`（只 build+twine check）；release 事件仅附着制品；PyPI 上传走 Trusted Publishing + 受保护 environment + 双重显式条件 | PASS |
| Dogfood | 自扫描演示 | `dogfood.yml` 用本仓库 Action 扫描自身；仓库级 `.agentsentry.toml` 忽略故意虚构样本目录后 **exit 0（fail-on high）** | PASS |
| YAML/结构校验 | 静态校验 | 4 份 YAML 全部解析通过 + 结构断言全过（含矩阵取值、inputs 集合、无 pull_request_target、publish_pypi 默认 false） | PASS |
| pytest/ruff | 全过 | **223 passed + 2 skipped**；ruff 全过 | PASS |
| build/twine | 发布核心环节本地可验证 | sdist + wheel 构建成功，`twine check` 双制品 PASSED | PASS |

## 2. 关键实现事实

- **ci.yml** 红线步骤：secrets（≥90% 检出、≤5% 误报）与 ai_config（预埋 100%）两类分别 `--enforce`，任一不达标 CI 失败——指标红线进入 CI 强制闭环（P0-2 的 CI 落地）；SARIF 校验步骤用本仓库 conftest 的离线 `schema_validate` + OASIS 官方 schema 副本；
- **action.yml** 安全设计：不使用 `pull_request_target`（GitHub 2026-12 收紧该事件；与发布/运维纪律一致）；`--fail-on none` 的输入说明显式警告"none=任何发现即失败"（D11 澄清落实）；UNVERIFIED/CONSERVATIVE 永不阻断的语义写进输入描述；
- **release.yml** 发布闸门：① 默认不发布；② PyPI 上传需 dispatch 输入 `publish_pypi=true` **且** 仓库配置受保护的 `pypi` environment **且** 所有者明确指令运行；③ release 事件仅附制品不上传 PyPI（单一显式发布通道）；无 API token 入库（Trusted Publishing）；
- **`.agentsentry.toml`（仓库级，dogfood 用）**：忽略 `corpora/tests/scripts/docs/acceptance`（故意虚构样本与引用其的报告）+ `src/agentsentry/detectors/**`（检测器实现按定义引用危险模式字符串——自引用伪命中）。**该配置仅作用于本仓库自扫描，不随 wheel 分发给用户**；它同时是 `ignore_paths` 特性的真实使用示范。

## 3. 实际命令与退出码

```
python - << EOF（workflow 静态校验脚本）          # ALL STATIC CHECKS PASS
agentsentry-cli scan . --format terminal --fail-on high   # exit 0（自扫描干净）
python -m pytest                                  # 223 passed, 2 skipped
python -m ruff check .                            # all checks passed
python -m build --sdist --wheel                   # 双制品构建成功
python -m twine check dist/*                      # PASSED ×2
```

## 4. 自扫描数字（dogfood 依据）

- 忽略前：125 findings（全部来自语料/测试/文档/数据源中的故意虚构样本与规则文档示例）；
- 忽略后：0 findings（fail-on high，exit 0）——被忽略路径全部有注释理由，配置文件可审计。

## 5. 边界与后续验证项（如实记录）

- **D13（本阶段边界）**：GitHub runner 上的实际执行（四组矩阵绿、Action 在真实 workflow 中运行、dogfood 闭环）**无法在本地验证**——属阶段 08 创建远程仓库后的首推验证项；本地已验证的是全部可本地执行的等价命令（pytest/ruff/build/twine/自扫描/静态校验）；
- **D14**：Action 在 Windows runner 上的 `github.action_path` 反斜杠路径已用引号包裹处理，但未经 runner 实测——阶段 08 验证清单 +1；
- **D15**：`release.yml` 的 `environment: pypi` 引用在仓库不存在该 environment 时 workflow_dispatch 会报错——属预期保护行为；所有者创建远程后需手动配置 `pypi` environment（已写入阶段 08 清单）；
- **M5**：pyproject 当前未声明 corpora 为包数据——wheel 中不含语料，`explain` 对安装态用户诚实省略语料节（已实现的处理）；是否随包分发语料属阶段 10 文档决策；
- 符号链接 2 测试本机 skip（D2/M4 沿用）→ 阶段 08 Linux runner 必查。

## 6. 安全红线自查

- 未创建远程仓库 / Release / PyPI 发布；未运行任何公开动作；✓
- workflow 权限最小化（read），无 token 入库；✓
- 自扫描全程离线；`.agentsentry.toml` 的忽略理由逐条注释、可审计；✓
- 无"首个/唯一"类宣称；✓

## 7. 本阶段 commit

见仓库 `git log`（提交信息 `ci: add workflows and composite action`；hash 由执行环境程序化读取，未手写）。
