CLAUDE_OVERBROAD_BASH_ALLOW
  category: ai_config   tool: claude_code
  severity: high
  evidence status: VERIFIED
  official source: https://docs.claude.com/zh-CN/docs/claude-code/settings
  verified at: 2026-12-09
  applicable versions: unknown (官方未声明字段级最低版本，范围见 docs/rule-plan.md 注记)
  severity rationale: docs/rule-plan.md §2 对应行
  CI blocking: 按 --fail-on 阈值参与阻断

  corpus evidence (generic):
    positive: allow 含裸 Bash 与全通配  [corpora/positive/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW]
    negative boundary: 具体命令模式（官方推荐写法）不触发  [corpora/negative/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW]

  rule plan: docs/rule-plan.md §2
