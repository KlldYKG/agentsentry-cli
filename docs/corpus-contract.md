# corpus-contract.md — AgentSentry 合成语料与指标契约（阶段 01 冻结，阶段 02 实现）

> 状态：CONTRACT_FROZEN（本阶段只定义契约与 Schema 草案；`scripts/corpus_metrics.py` 属阶段 02，本阶段不实现、不伪造扫描结果）。
> 上游：docs/differentiation.md P0-2、docs/rule-plan.md、docs/contracts.md。

## 1. 目录与关联方式

```text
corpora/
├─ positive/<tool>/<RULE_ID>/        # 每规则 ≥1 个正案例目录
│   ├─ (样本文件，如 settings.json / .env / mcp.json)
│   └─ expected.yaml
└─ negative/<tool>/<RULE_ID>/        # 每规则 ≥1 个负案例目录
    ├─ (合法或易误报样本文件)
    └─ expected.yaml
```

- 每条规则至少 **1 正 + 1 负**（P0-2 硬性要求）；
- `<tool>` ∈ {claude_code, codex, cursor, mcp, generic}；
- 一个案例目录内的所有文件共同构成该案例；expected.yaml 是该案例的判定清单；
- rule-plan.md 中"样本计划"列必须指向实际存在的案例目录；`docs/corpus-coverage.md`（阶段 02 生成）逐规则列出正负样本路径，任何规则缺样本必须报警。

## 2. expected.yaml 结构

```yaml
case_id: claude_code_CLAUDE_OVERBROAD_BASH_ALLOW_pos1
kind: positive            # positive | negative
description: settings.json 含裸 Bash allow 规则
required:                 # 必须命中的发现（正案例 ≥1 项）
  - rule_id: CLAUDE_OVERBROAD_BASH_ALLOW
    path: .claude/settings.json
allowed:                  # 允许出现但非必需的附带发现
  - rule_id: CLAUDE_ENV_READABLE
    path: .claude/settings.json
forbidden:                # 出现即误报（负案例默认为全部规则）
  - SECRETS_GITHUB_TOKEN
```

- **positive 案例**：`required` 非空；`forbidden` 为空（正案例除 required/allowed 外的额外发现计入 allowed 之外的附带项，不判失败但记录进 per_rule 漏报/误报明细，指标公式见 §3）；
- **negative 案例**：`forbidden` 默认为**全部规则 ID**（允许省略字段，语义等价于全量）；确需例外必须写明理由；
- **negative 案例**可声明 `target_rule_id`（该负样本保护的规则），覆盖检查据此判定"每规则 ≥1 负样本"；
- 所有 expected.yaml 经 `schemas/corpus-expected.schema.json`（阶段 01 草案，本阶段生效）校验；
- 密钥样本只含明确无效的虚构字符串；样本文件尽量小且每个问题可独立定位。

## 3. 指标公式（逐规则优先）

**去重前提**：按 `fingerprint` 去重后的发现集合参与一切统计——**重复 Finding 不得虚增命中数**。

| 指标 | 公式 |
|---|---|
| 总检出率 | Σ 命中的 required 项 / Σ required 总项 |
| 逐规则检出率 | 该规则命中 required 项数 / 该规则 required 总项数 |
| 总负样本误报率 | 出现非 allowed 发现的 negative 案例数 / negative 案例总数 |
| 逐规则误报 | 该规则 ID 在 negative 案例中出现的非 allowed 发现次数（含案例清单） |
| 漏报（false_negatives） | 未命中的 required 项清单（rule_id + 样本路径） |
| 误报（false_positives） | negative 案例中非 allowed 发现清单（rule_id + 样本路径） |

- 命中判定：发现 (rule_id, path) 与 required 项匹配（同案例内同 rule_id+path 多条按 1 计）；
- 验收红线（00-requirements.md）：总检出率 ≥90%，总负样本误报率 ≤5%，四类 AI 配置预埋 required 100% 检出——**逐规则明细随附，退化定位到规则级**。

## 4. 质量报告结构（机器可读，acceptance/secrets-metrics.json 等的统一形态）

```json
{
  "corpus_version": "<corpora/ 目录所在 git commit 或手写版本+日期>",
  "scanner_version": "<agentsentry-cli 包版本>",
  "command": "<产生本报告的完整命令行>",
  "generated_at": "<ISO 时间>",
  "per_rule": [
    {
      "rule_id": "SECRETS_GITHUB_TOKEN",
      "verification_status": "NOT_APPLICABLE",
      "required_total": 1,
      "hit": 1,
      "detection_rate": 1.0,
      "false_positive_cases": [],
      "missing_samples": [],
      "sample_paths": {"positive": ["corpora/positive/generic/SECRETS_GITHUB_TOKEN"], "negative": ["corpora/negative/generic/SECRETS_GITHUB_TOKEN"]}
    }
  ],
  "missing_samples": ["<未配齐正/负样本的 rule_id 清单>"],
  "false_negatives": ["<漏报明细：rule_id + 样本路径>"],
  "false_positives": ["<误报明细：rule_id + 样本路径>"],
  "totals": {"detection_rate": 0.0, "negative_false_positive_rate": 0.0}
}
```

- `missing_samples` 非空 → 指标工具以非零退出码报警（阶段 02 实现；阶段 07 接入 CI 使构建失败）；
- 指标退化判定：与上一份入库指标文件对比，任一规则检出率下降或误报上升 → CI 失败（阶段 07）；
- **口径声明**：所有指标仅描述公开合成语料，随仓库发布原始指标文件，不外推为真实仓库安全保证。
