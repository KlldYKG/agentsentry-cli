---
name: Rule request
about: Propose a new secret-format or AI-config detection rule
title: "[rule] "
labels: rule-request
assignees: ''

---

**Rule kind**: secret format / Claude Code config / Codex config / Cursor config / generic MCP

**What to detect** (the field, key or value pattern):

**Why it is risky** (concrete failure mode, not just "it could be dangerous"):

**Official documentation supporting the semantics** (required):
- link to the vendor docs page that defines the token format / field behavior:
- (secret rules) token prefix and length per the docs:

**Proposed severity** (critical/high/medium/low/info) and rationale:

**Suggested positive sample** (fictional values only):

**Negative boundary** (a lookalike that must NOT trigger, e.g. `${env:VAR}`
interpolation, placeholder text, documentation quotes):
