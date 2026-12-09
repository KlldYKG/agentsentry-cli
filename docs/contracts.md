# contracts.md — AgentSentry v0.1 技术契约（阶段 01 冻结）

> 状态：FROZEN（2026-12-09，阶段 01）。任何修改必须：更新本文 + Schema + 数据模型 + 全部受影响测试，并生成 ADR 说明原因。发现契约冲突时先记录 ADR 并停止，不得静默扩大功能。
> 上游依据：docs/00-requirements.md、docs/00-decision.md（APPROVED，基线 f6cb967）。

## 1. 命名（Q2/Q5 决议）

| 项 | 冻结值 |
|---|---|
| PyPI 包名 | `agentsentry-cli` |
| Python 导入包名 | `agentsentry`（`src/agentsentry/`） |
| CLI 命令名 | `agentsentry-cli`（唯一命令，不提供 `agentsentry` 别名） |
| 用户配置文件 | `.agentsentry.toml` |

## 2. Detector 协议

```python
def detect(file_context: FileContext) -> list[Finding]: ...
```

- **注册方式**：内部检测器注册表（`engine/registry`），模块导入时注册；v0.1 不实现动态第三方加载，不承诺外部插件 API 稳定（阶段 00 决议）。
- **FileContext**（阶段 03 定义，此处冻结语义）：包含相对路径、原始文本（UTF-8 容错解码后）、文件大小、扫描根目录等只读信息。Detector 不得执行网络调用、不得读取 FileContext 之外的路径、不得修改任何文件。
- **异常隔离**：单个 Detector 抛出异常由引擎捕获为 warning，不中止扫描；被隔离的文件不得计入"安全通过"。
- **纯函数要求**：同一输入多次调用产生相同输出（阶段 03 重复运行一致性测试依赖此性质）。

## 3. Finding / ScanResult 契约

字段与约束以 `schemas/finding.schema.json`、`schemas/result.schema.json` 和 `src/agentsentry/models.py` 为准（三者由 `tests/test_schema_models.py` 交叉校验一致）。要点：

- `category` 枚举：`secret` / `ai_config`；
- `tool` 枚举：`claude_code` / `codex` / `cursor` / `mcp` / `generic`；
- `severity` 枚举：`critical` / `high` / `medium` / `low` / `info`；
- `path`：相对 POSIX 风格，line/column 从 1 开始；
- `evidence`：默认 `<redacted>`，任何报告/日志/异常不得输出原始匹配值；
- `references`：http(s) 官方链接；
- `schema_version`：`"1.0"`。

## 4. fingerprint 规范

```
fingerprint = sha256( f"{rule_id}|{path}|{normalized_location}" ) 的十六进制表示（截取前 16 字节 = 32 个 hex 字符）
normalized_location = f"L{line}:C{column}"；行内多处命中按命中序号追加 f"#{occurrence_index}"（从 0 开始）
```

- **同文件多处区分**：同 rule_id + 同 path 的多个发现通过 `normalized_location`（行/列 + 序号）区分；
- **不含秘密值**：fingerprint 输入不含任何匹配文本或密钥内容，因此基线文件可安全入库；
- **稳定性**：只要问题本身未变（规则、路径、位置），fingerprint 跨运行稳定；基线按 fingerprint 精确匹配抑制，新增问题必须显示；
- 基线文件只保存 fingerprint 清单与元数据（规则、路径），损坏或 schema 不兼容时退出码 2（阶段 03 落实）。

## 5. 严重度与 fail-on 阈值

- fail-on 取值：`none` / `low` / `medium` / `high` / `critical`；默认 **`high`**；
- 语义：存在**严重度 ≥ 所选阈值**的发现时退出码 1；`none` 表示任何发现都触发（即只报告不拦截时用 `none` 之外的最高容忍档，或显式 `none`）；
- 精确定义：设阈值 T，若 T=none 则 findings 非空即触发；否则触发条件为 ∃ finding，severity_rank(finding) ≥ severity_rank(T)，其中 rank: info=0 < low=1 < medium=2 < high=3 < critical=4。

## 6. CLI 契约（命令名 agentsentry-cli，Q2 冻结）

```text
agentsentry-cli scan [PATH]
agentsentry-cli scan [PATH] --format terminal|json|sarif
agentsentry-cli scan [PATH] --output FILE
agentsentry-cli scan [PATH] --baseline FILE
agentsentry-cli scan [PATH] --update-baseline
agentsentry-cli scan [PATH] --fail-on none|low|medium|high|critical
agentsentry-cli scan [PATH] --max-file-bytes N            # 默认 1048576
agentsentry-cli scan [PATH] --list-rules                  # 只读辅助命令
agentsentry-cli --version
```

- PATH 缺省为当前目录；只接受一个位置参数（扫描个人目录被 Non-goals 禁止，用户须显式指定）；
- `--format` 默认 `terminal`；`--output` 写文件时 stdout 不得混入非报告内容（阶段 06 落实）；
- `--update-baseline` 必须与 `--baseline` 同用（阶段 03 校验，违反退出码 2）。

### 退出码（冻结）

| 退出码 | 含义 |
|---|---|
| 0 | 扫描完成，未达到 fail-on 阈值 |
| 1 | 扫描完成，发现达到或超过 fail-on 阈值 |
| 2 | 运行/配置错误：无法扫描、配置损坏、基线损坏/不兼容、引擎未实现等。**2 不表示安全** |

## 7. 报告一致性（阶段 06 验收依据）

同一 ScanResult 生成的 terminal/JSON/SARIF 三种报告：发现总数、各规则计数、路径/行号必须一致；时间戳等非确定字段单独处理，不得以删除必要信息换取一致；三种输出均默认脱敏。

## 8. 依赖冻结

- 运行依赖：仅 `PyYAML`（.agentsentry.toml/基线 YAML 解析）、`pathspec`（gitignore 风格排除）；
- 开发依赖：`pytest`、`pytest-socket`、`ruff`、`build`、`twine`、`jsonschema`；
- 如需替代品，必须先写 ADR。

## 9. 离线与隐私红线（贯穿所有阶段）

扫描路径上禁止任何网络调用（pytest-socket 全测试强制）；不读取 `.git/`；不跟随符号链接；不扫描 git 历史；报告/日志/异常/基线默认脱敏；不自动修复。
