# 阶段 03 验收报告 — 遍历引擎、CLI、忽略与基线

- 输入基线：阶段 02 终态（`a0e454c`，DONE）
- 执行日期：2026-12-09
- 结论：**DONE**

## 一、实际完成

| 任务 | 状态 | 证据 |
|---|---|---|
| 安全遍历：跳过 `.git/`、不跟随符号链接（文件跳过+告警、目录剪枝）、遵守根 .gitignore 但 AI 配置路径（`.claude/`、`.cursor/`、`.codex/`、`*.mcp.json`、`mcp.json`、`.env*`）始终保留（理由入契约 §10.1）、config ignore_paths 无条件生效、超大/二进制/不可读文件跳过+告警、单文件失败不中止 | 完成 | src/agentsentry/engine/traversal.py + tests/test_engine.py::TestTraversal |
| UTF-8 容错读取（无效字节替换+告警）、相对路径 POSIX 规范化（中文路径验证）、结果按 path/rule_id/fingerprint 稳定排序、禁止网络调用 | 完成 | engine/scanner.py + 确定性测试 |
| 内部 Detector 注册表、每检测器异常隔离+超时隔离（默认 10s，挂起线程弃置不阻塞扫描——已知限制入契约 §10.2）、扫描统计、`--list-rules` | 完成 | engine/registry.py、scanner.py、CLI |
| `.agentsentry.toml`：ignore_rules/ignore_paths/max_file_bytes；未知键/坏类型/畸形 TOML 一律退出 2；忽略计数进 metrics 可审计 | 完成 | engine/config.py + 测试 |
| `--baseline/--update-baseline`：fingerprint 精确抑制；更新语义=当前全部发现入新基线（本次 exit 0）；首次创建允许不存在的文件；新增必显示、旧问题消失不报错；基线只含 fingerprint+元数据、无时间戳；损坏/不兼容退出 2 | 完成 | engine/baseline.py + tests/test_cli_scan.py::TestBaselineFlow |
| CLI scan 全流程与退出码；fail-on 与证据状态联动（UNVERIFIED 永不阻断经 CLI 验证）；最小 JSON 输出（过 result.schema 校验，标注阶段 06 替换）；SARIF 诚实退出 2 | 完成 | cli.py + tests |
| 引擎测试：空目录、深层目录、中文路径、二进制、非法 UTF-8、超大文件、符号链接（本机不支持→跳过）、畸形配置、基线新增/不变/消失、重复运行一致（metrics 去 duration 后全等）、检测器异常/超时隔离、无网络 | 完成 | tests/test_engine.py、test_cli_scan.py |
| 100,000 小文件实测遍历 | 完成 | scripts/benchmark_traversal.py + acceptance/benchmark-100k.json（真实语料冒烟：212 文件扫描 exit 0） |

测试规模：120 passed + 2 skipped（符号链接两例，Windows 本机无符号链接权限，见偏差 D2）。

## 二、验证命令及退出码

```text
pip install -e ".[dev]"                            → exit 0
python -m pytest                                   → 120 passed, 2 skipped（exit 0）
python -m ruff check .                             → All checks passed（exit 0）
agentsentry-cli scan --list-rules                  → exit 0（"no detector rules registered yet"——如实）
agentsentry-cli scan corpora                       → exit 0（212 files scanned，0 findings，无检测器注册）
agentsentry-cli scan <nonexistent>                 → exit 2
python scripts/benchmark_traversal.py --output acceptance/benchmark-100k.json → exit 0
```

## 三、100k 文件实测记录（真实数据，未伪造）

来源：`acceptance/benchmark-100k.json`（scripts/benchmark_traversal.py 生成，临时目录测试后删除）。

- 环境：Windows-11-10.0.26200，Python 3.13.14（本机开发态）；构建 100 目录 × 1000 文件耗时 112.4s；
- 三轮扫描：**Run1 401.4s（249 文件/秒，冷缓存+新文件首次扫描）→ Run2 55.4s（1806 文件/秒）→ Run3 55.8s（1791 文件/秒）**；每轮 scanned_files=100000；
- 内存：三轮 Python 分配峰值均 **62.5 MB**（无增长趋势）；
- 解读（如实）：热态吞吐 ≈1800 文件/秒受 Windows 逐文件 open+AV 实时扫描影响明显；v0.1 骨架未做批量/异步优化，当前规模可接受；CI 使用小语料数据集，不声称 100k 数字。此数字不构成性能承诺。

## 四、验收标准逐项判定

| 标准 | 判定 | 证据 |
|---|---|---|
| 引擎测试、原契约测试、ruff 通过 | PASS | 120 passed / All checks passed |
| 基线端到端可复现，退出码正确 | PASS | test_baseline_full_flow 五步流 + corrupt/incompatible → 2 |
| 异常文件不致原始内容泄漏或全扫描崩溃 | PASS | 二进制/非法 UTF-8/超大/异常检测器用例；fingerprint 不含秘密值断言 |
| 无网络测试通过 | PASS | pytest-socket 全局禁网下 120 测试全过 |
| 100k 实测记录存在且真实 | PASS | benchmark-100k.json（三轮数据 + 平台信息） |
| 未实现正式检测规则、SARIF/Action | PASS | 注册表为空且 --list-rules 如实报告；SARIF exit 2 |

## 五、未解决问题与偏差

- **D1（fingerprint 模型调整）**：Finding 允许空 fingerprint（检测器侧），引擎按契约 §4 统一计算后覆写；最终报告仍由 result.schema 强制非空。属阶段 01 契约的实现细化，已同步 contracts §10.2。
- **D2（符号链接测试跳过）**：本机（Windows）无符号链接创建权限，`test_symlink_file_skipped`、`test_symlink_dir_loop_no_hang` 标记 skip；**列入阶段 08 必查清单**（在支持环境补测或用管理员会话复现）。
- **D3（修复记录）**：开发中修复 4 处问题——①registry↔scanner 循环导入（TYPE_CHECKING 化）；②traversal 漏导入 PurePosixPath；③sarif 检查在 CLI 重写时遗漏（测试当场抓住后补回）；④首次 `--update-baseline` 指向不存在文件被误判为损坏基线（改为允许首次创建）；另修正一处测试断言错误（步骤 5 场景），全部由既有测试体系暴露。
- **M1**：JSON/terminal 报告器为最小占位（契约 §10.4 已声明），阶段 06 正式实现。

## 六、安全与隐私检查

- 全测试离线（pytest-socket）；引擎代码无任何 socket/URL 导入；
- 不读 `.git/`、不跟随符号链接、不读 git 历史（遍历层强制）；
- 基线文件内容断言不含原始秘密（test_baseline_full_flow 步骤 2）；
- fingerprint 无秘密值（断言）+ evidence 默认 `<redacted>`；
- 不自动修复：引擎无任何写回被扫描目录的路径（唯一写操作是 --update-baseline 指定的基线文件）。

## 七、本阶段 commit hash

```text
<提交 feat: add safe scan engine and baseline，hash 由 git log 程序化读取>
```

## 八、下一阶段所需输入（阶段 04）

- 稳定引擎+注册表接入点（DetectorSpec）、rule-plan.md 密钥规则（24 条，实现前逐条附官方格式依据）、corpora/ 语料（阶段 02 冻结，不得改写迎合实现）；
- 交付：detectors/secrets/、高熵兜底（限 AI 配置/.env*/提示词文件语义键名）、docs/rules/secrets.md、acceptance/secrets-metrics.json（指标 ≥90%/≤5% 红线）、重跑阶段 02 指标工具。
