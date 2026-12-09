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
- **FileContext**（阶段 03 定义，此处冻结语义）：包含相对路径、原始文本（UTF-8 容错解码后）、文件大小、扫描根目录等只读信息。Detector 不得执行网络调用、不得修改任何文件、不得读取 Git 历史；**阶段 05 修订（跨文件规则）**：Detector 可对**扫描根目录之内**的文件做额外只读访问（如最近 `.gitignore` 逐级上溯、同级 `.env*` 存在性检查）——仍然离线、仍然只读、不越出扫描根。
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

## 5. 严重度、证据状态与 fail-on 阈值

- fail-on 取值：`none` / `low` / `medium` / `high` / `critical`；默认 **`high`**；
- **严重度与证据状态解耦但受上限约束**（P0-1，模型与 Schema 双重强制）：

| verification_status | 语义 | 严重度上限 |
|---|---|---|
| VERIFIED | 官方资料直接支持该字段语义和风险判断 | 不限（须给 severity_rationale） |
| CONSERVATIVE_ASSUMPTION | 基于官方安全原则的保守提示 | **medium** |
| UNVERIFIED | 字段或语义尚未核实，仅低置信提示 | **info/low** |
| NOT_APPLICABLE | 不依赖客户端官方语义（如密钥格式规则） | 不限（须给 severity_rationale） |

- **CI 阻断策略（P0-1 冻结，`agentsentry/failon.py` 强制）**：
  - `UNVERIFIED` 发现：无论 fail-on 如何设置，**永不触发阈值失败**；
  - `CONSERVATIVE_ASSUMPTION` 发现：**默认不阻断**（保守默认）；阶段 03 提供显式 opt-in 开关（`--include-conservative`）后可由用户选择纳入；
  - `VERIFIED` / `NOT_APPLICABLE` 发现：按 fail-on 阈值正常参与阻断。
- 精确定义（可阻断发现集合 B = 排除 UNVERIFIED 与（默认）CONSERVATIVE_ASSUMPTION 后的发现）：若 T=none 则 B 非空即触发退出码 1；否则触发条件为 ∃ finding ∈ B，severity_rank(finding) ≥ severity_rank(T)，rank: info=0 < low=1 < medium=2 < high=3 < critical=4；
- 任何 finding 的 rule_id 必须在注册表中登记证据状态；缺失即运行错误（退出码 2），不得静默按可阻断或安全处理。

## 5a. 规则证据元数据（P0-1，版本化 v1.0）

结构以 `schemas/rule-metadata.schema.json` 与 `agentsentry.models.RuleMetadata` 为准（交叉校验测试强制一致）。字段：`rule_id`、`verification_status`、`severity`、`severity_rationale`（风险等级理由，独立于证据状态，不得以"官方文档存在"替代）、`source_url`、`verified_at`（ISO 日期或 `unknown`）、`applicable_tools`、`applicable_versions`（空列表=unknown，必须附 notes 说明，不得猜测）、`notes`。VERIFIED/CONSERVATIVE_ASSUMPTION 必须给出官方 http(s) 来源与核实日期。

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
agentsentry-cli explain RULE_ID                           # P0-1：规则的证据/风险/版本/负样本边界/修复建议
agentsentry-cli --version
```

- PATH 缺省为当前目录；只接受一个位置参数（扫描个人目录被 Non-goals 禁止，用户须显式指定）；
- `--format` 默认 `terminal`；`--output` 写文件时 stdout 不得混入非报告内容（阶段 06 落实）；
- `--update-baseline` 必须与 `--baseline` 同用（阶段 03 校验，违反退出码 2）；
- `explain RULE_ID`：注册表未就绪时退出码 2 并明确提示，**不得输出虚构规则解释**；实现后输出风险、官方证据（来源/日期/状态）、适用版本、负样本边界与修复建议；
- JSON 报告携带可选 `rule_metadata` 数组（P0-1）；SARIF 中证据元数据放入 `properties` 扩展字段，不破坏 SARIF 2.1.0 标准字段（阶段 06 落实）。

### 退出码（冻结）

| 退出码 | 含义 |
|---|---|
| 0 | 扫描完成，未达到 fail-on 阈值 |
| 1 | 扫描完成，发现达到或超过 fail-on 阈值 |
| 2 | 运行/配置错误：无法扫描、配置损坏、基线损坏/不兼容、引擎未实现等。**2 不表示安全** |

## 7. 报告一致性（阶段 06 验收依据）

同一 ScanResult 生成的 terminal/JSON/SARIF 三种报告：发现总数、各规则计数、路径/行号必须一致；时间戳等非确定字段单独处理，不得以删除必要信息换取一致；三种输出均默认脱敏。

**阶段 06 落实细则（实现背书：tests/test_reports.py）**：
- 三报告代表**同一发现集**（rule_id/path/line/column/severity 五元组一致，测试断言）；
- SARIF 2.1.0：`level` 映射 critical/high→error、medium→warning、low/info→note；证据链元数据（verificationStatus/severityRationale/applicableTools）与 finding 附加信息（category/remediation/evidence）一律放 `properties`，标准字段不动；引擎 fingerprint 以命名指纹 `agentsentryFingerprint/v1` 暴露，可回链基线；文档必须通过官方 OASIS schema 校验（离线副本 `schemas/vendor/sarif-schema-2.1.0.json`，来源 https://docs.oasis-open.org/sarif/sarif/v2.1.0/cos02/ ，SHA-256 记录于 acceptance/phase-06.md）；
- JSON：`result.schema.json` 校验；`rule_metadata` 全量 53 条规则证据链、逐条过 `rule-metadata.schema.json`；
- terminal：按严重度分组、含修复建议、全程 `<redacted>`；
- `--output FILE` 时 stdout 保持干净（任何格式），提示走 stderr；
- 三种输出对同一扫描**逐字节确定**（无时间戳等非确定字段）。

## 8. 依赖冻结

- 运行依赖：仅 `PyYAML`（.agentsentry.toml/基线 YAML 解析）、`pathspec`（gitignore 风格排除）；
- 开发依赖：`pytest`、`pytest-socket`、`ruff`、`build`、`twine`、`jsonschema`；
- 如需替代品，必须先写 ADR。

## 9. 离线与隐私红线（贯穿所有阶段）

扫描路径上禁止任何网络调用（pytest-socket 全测试强制）；不读取 `.git/`；不跟随符号链接；不扫描 git 历史；报告/日志/异常/基线默认脱敏；不自动修复。

## 10. 引擎行为（阶段 03 补充冻结）

### 10.1 遍历规则

- 跳过 `.git/` 目录（不读取、不进入）；不跟随任何符号链接（文件符号链接跳过并告警，目录符号链接剪枝）；
- 遵守扫描根 `.gitignore` 的一般排除（pathspec GitIgnoreSpec），**但已知 AI 配置路径始终可扫描**——`.claude/`、`.cursor/`、`.codex/` 目录、`.mcp.json`/`mcp.json` 文件、`.env*` 文件。理由：这些本地 AI 风险文件正是审计目标，即使项目把它们加入 .gitignore（常见做法）也必须能扫到；
- `.agentsentry.toml` 的 `ignore_paths`（gitignore 风格）无条件生效；`ignore_rules` 按规则 ID 抑制发现，抑制计数进入 metrics（可审计，不悄悄吞结果）；
- 超过 `--max-file-bytes`（配置键 `max_file_bytes` 同义，CLI 显式传参优先）、二进制（前 8KB 含 NUL）、不可读文件跳过并产生 warning；单文件失败不中止扫描；
- 文本 UTF-8 容错解码（无效字节替换为 U+FFFD 并告警）；
- 遍历顺序排序（deterministic），结果按 path/rule_id/fingerprint 稳定排序。

### 10.2 检测器隔离与 fingerprint

- 检测器异常被引擎隔离为 warning，被隔离文件不计为"安全通过"；
- 每检测器超时默认 **10 秒**（`DETECTOR_TIMEOUT_SECONDS`），通过工作线程实现；挂起的检测器线程被弃置、不阻塞扫描完成——**已知限制**：被弃置线程在进程存活期内继续占用，进程级硬杀隔离推迟到确有需要时设计（记录为设计取舍，非创新宣称）；
- **fingerprint 由引擎统一计算**（§4 公式：`sha256(rule_id|path|L行:C列[#序号])[:32]`），检测器无需提供；同文件同规则同位置的多个发现按检测顺序以 `#序号` 区分。

### 10.3 基线格式（冻结）

```json
{"schema_version": "1.0", "entries": [{"fingerprint": "...", "rule_id": "...", "path": "..."}]}
```

- entries 按 fingerprint 排序；不含原始秘密值；无时间戳（保证文件确定性）；
- 损坏或 schema_version 不兼容 → 退出码 2；
- `--update-baseline` 语义：当前全部发现写入新基线，本次扫描视为"已知状态"（exit 0）；首次创建允许 `--baseline` 指向不存在的文件；
- 抑制按 fingerprint 精确匹配；新增发现必然显示；旧发现消失不产生错误。

### 10.4 阶段 03 输出形态声明

`--format json` 当前为**最小 ScanResult 转储**（供测试），阶段 06 以正式 JSON 报告器替换；terminal 输出为极简摘要，正式终端报告器属阶段 06；`--format sarif` 在阶段 06 前诚实退出 2。
