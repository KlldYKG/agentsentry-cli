# AgentSentry CLI

![PyPI](https://img.shields.io/pypi/v/agentsentry-cli)

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

**A fully local, offline security auditor for AI coding-tool configurations and  
suspected secrets** — covering Claude Code, OpenAI Codex, Cursor and generic  
MCP (Model Context Protocol) setups.

中文文档：[README.zh-CN.md](README.zh-CN.md)

## The problem it addresses

AI coding assistants are configured through plain-text files that grant real  
power: permission allow-lists, hooks that auto-approve shell commands, MCP  
servers fetched and executed on demand, and API keys sitting in `.env` files.  
These files are easy to over-configure, easy to commit by accident, and —  
unlike source code — are rarely covered by review tooling.

AgentSentry reads those files, reports risky settings and suspected secrets,  
and explains every judgment with its official documentation source. It runs  
**entirely offline**: it never executes commands found in the audited configs,  
never opens the URLs they point to, never reads Git history, and never sends  
anything anywhere.

**How it relates to generic secret scanners** (gitleaks, TruffleHog, …):  
those tools excel at scanning Git history and repo content for credential  
patterns. AgentSentry is complementary — it adds what they do not cover:  
**AI-tool configuration semantics** (e.g. a bare `Bash(*)` allow rule, an MCP  
server with hardcoded credentials, a disabled approval/sandbox policy), each  
traceable to the vendor's official documentation. Using both together covers  
more ground than either alone.

**Honest lineage**: PyPI `agentsentry` (AI-agent runtime infrastructure) and  
GitHub `NandiniBhuva/agentsentry` (an agent-config auditing CLI) are unrelated  
projects. This package is `agentsentry-cli` — local, offline, report-only.

## What it checks

- **Secret detection** — 25 rules (24 format-specific rules backed by vendor  
  documentation + 1 conservative high-entropy fallback), covering AWS,  
  GitHub, GitLab, Slack, OpenAI, Anthropic, Google, Hugging Face, OpenRouter,  
  Stripe, SendGrid, Twilio, npm, PyPI, private-key blocks and database URIs;
- **AI configuration audit** — 28 rules across Claude Code / Codex / Cursor /  
  generic MCP: over-broad permissions, auto-approving hooks, disabled  
  approval/sandbox policies, plaintext remote MCP endpoints, hardcoded  
  MCP credentials, dangerous `command` values and more;
- **Every rule carries an evidence chain** — official source URL, verification  
  date, evidence status (`VERIFIED`, `CONSERVATIVE_ASSUMPTION`, `UNVERIFIED`,  
  `NOT_APPLICABLE`), applicable tools, and a severity rationale. Inspect any  
  rule with `agentsentry-cli explain RULE_ID`.

## Install

```bash
pip install agentsentry-cli
```

Requires Python 3.11+. Runtime dependencies: PyYAML, pathspec — nothing else,  
no network calls at runtime.

## 30-second example

Scan the deliberately-insecure demo project shipped in this repository  
(`examples/demo-project/` — every credential there is fictional and invalid):

```bash
git clone https://github.com/KlldYKG/agentsentry-cli
cd agentsentry-cli
agentsentry-cli scan examples/demo-project
```

Actual output (abridged):

```text
AgentSentry scan report
  scanner: agentsentry-cli 0.1.0 (offline, report-only)
  root: examples/demo-project
  scanned: 4 files (skipped: 0)
  findings: 20

CRITICAL (1)
  [SECRETS_AWS_SECRET_ACCESS_KEY] .env:3:1  检测到疑似 AWS 秘密访问密钥赋值
    fix: 撤销并轮换该凭据，改用环境变量注入或密钥管理器；检查该值是否已进入版本历史

HIGH (9)
  [CLAUDE_OVERBROAD_BASH_ALLOW] .claude/settings.json:4:7  permissions.allow 含裸 Bash / 全通配规则（任意 shell 白名单）
    fix: 收窄为具体命令模式，如 Bash(npm run lint)
  [CURSOR_MCP_ENV_SECRET] .cursor/mcp.json:7:9  mcpServers 配置中凭据样式键名为硬编码字面量（而非环境变量插值）
    fix: 改用 ${env:VAR} 插值传入凭据；若该值已泄露，撤销并轮换
  [SECRETS_GITHUB_TOKEN] .env:4:14  检测到疑似 GitHub 访问令牌
    fix: 撤销并轮换该凭据，改用环境变量注入或密钥管理器；检查该值是否已进入版本历史
  ...

MEDIUM (6) / LOW (3) / INFO (1) — see full output

note: findings are candidates for manual review, not confirmed incidents; evidence is always <redacted>
```

Exit code `1` because the default threshold is `--fail-on high`. Inspect any  
rule's evidence chain (actual output):

```text
$ agentsentry-cli explain CLAUDE_OVERBROAD_BASH_ALLOW
CLAUDE_OVERBROAD_BASH_ALLOW
  category: ai_config   tool: claude_code
  severity: high
  evidence status: VERIFIED
  official source: https://docs.claude.com/zh-CN/docs/claude-code/settings
  verified at: 2026-12-09
  CI blocking: participates in --fail-on threshold

  corpus evidence (generic):
    positive: bare Bash and wildcard allow rules  [corpora/positive/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW]
    negative boundary: specific command patterns (the documented style) do not trigger  [corpora/negative/claude_code/CLAUDE_OVERBROAD_BASH_ALLOW]
```

## CLI

```text
agentsentry-cli scan [PATH]
  --format terminal|json|sarif     report format (default: terminal)
  --output FILE                    write report to file (stdout stays clean)
  --baseline FILE                  suppress findings whose fingerprint is in the baseline
  --update-baseline                (requires --baseline) write all current findings to it
  --fail-on none|low|medium|high|critical   exit-1 threshold (default: high)
  --max-file-bytes N               skip files larger than N bytes (default 1048576)
  --list-rules                     list registered rules (id/severity/status/tool)
agentsentry-cli explain RULE_ID   show a rule's evidence chain
agentsentry-cli --version
```

Exit codes: **0** = scan completed below threshold; **1** = scan completed and  
findings reached the threshold; **2** = runtime or configuration error  
(a `2` never means "safe").

> ⚠️ `--fail-on none` means "any finding exits 1" — `none` is the lowest  
> threshold, not "never block". For report-only runs on machines with known  
> findings, pass a higher threshold and read the report file instead.

### Reports

`--format json` and `--format sarif` carry the full evidence chain of all  
rules (`rule_metadata` in JSON; vendor-extension `properties` in SARIF —  
standard SARIF 2.1.0 fields are never altered, and the output validates  
against the official OASIS schema). All three formats are cross-consistent  
and byte-deterministic for identical inputs.

### Baseline

```bash
# accept current findings once, then only new ones fail CI
agentsentry-cli scan . --baseline .agentsentry-baseline.json --update-baseline
agentsentry-cli scan . --baseline .agentsentry-baseline.json
```

Baselines store fingerprints only (rule ID + path + normalized location +  
occurrence) — never secret values — and assert so in tests.

### Project configuration

Optional `.agentsentry.toml` at the scan root:

```toml
ignore_rules = ["SECRETS_HIGH_ENTROPY_ASSIGNMENT"]  # rule IDs to suppress
ignore_paths = ["vendor/**", "node_modules/**"]     # gitignore-style patterns
max_file_bytes = 1048576
```

### GitHub Action

```yaml
- uses: KlldYKG/agentsentry-cli@v0.1.0
  with:
    path: .
    fail-on: high        # ⚠️ never use `none` here — see note above
```

The action is composite (no Docker), requires no extra tokens, runs fully  
offline and passes the scan's exit code through to the step. Verified live  
from a third-party repository on ubuntu-latest and windows-latest:  
[agentsentry-action-test](https://github.com/KlldYKG/agentsentry-action-test).

## Quality you can reproduce

Detection quality is published, per-rule and reproducible on the public  
synthetic corpus (`corpora/`, 53 rules × ≥1 positive + ≥1 negative, plus  
boundary cases):

| Metric                               | Redline | v0.1.0 measured                    |
| ------------------------------------ | ------- | ---------------------------------- |
| Secret detection (required findings) | ≥ 90%   | **100%** (31/31)                   |
| Negative-sample false-positive rate  | ≤ 5%    | **0%** (0/25 cases)                |
| AI-config planted findings           | 100%    | **100%** (32/32)                   |
| Full-corpus negatives                | —       | **0 false positives** (0/59 cases) |

Reproduce locally: `python scripts/corpus_metrics.py --scan-result <json> --enforce`.  
These numbers describe the **public synthetic corpus only** and are not a  
guarantee for real repositories. The CI matrix runs both redlines on every  
push (`--enforce`).

## Privacy & security boundaries

- **Fully offline** — zero network calls; enforced in the test suite by  
  pytest-socket;
- **Never executes** commands or code found in audited configs; never opens  
  the URLs they reference;
- **Never reads Git history** (`.git/` is skipped entirely) and never follows  
  symlinks;
- **Evidence is always `<redacted>`** — raw secret material never enters  
  findings, reports, logs or baselines (asserted by tests);
- **Report-only** — no auto-fix, ever;
- The public corpus contains only fictional credentials (vendor documentation  
  canonical examples and obvious sequences).

## Known limitations

See [docs/known-limitations.md](docs/known-limitations.md): rule-coverage  
boundaries (e.g. AWS `AKIA` prefix only), line-granularity parsing trade-offs,  
platform notes — stated as-is, nothing hidden.

## Development

```bash
pip install -e ".[dev]"
pytest          # 226 tests, offline enforced
ruff check .    # lint (also enforced by pytest via repo-hygiene tests)
```

Rule quality data lives in `docs/rule-plan.md` (53 rules with evidence  
status), `docs/contracts.md` (frozen contracts incl. detector protocol,  
fingerprint, blocking semantics) and `docs/corpus-contract.md` (per-rule  
metric definitions). Rule coverage is intentionally minimal and honest —  
see the corpus-contract for how to contribute boundary samples.

## License

MIT — see [LICENSE](LICENSE). Author: kaigeyu.
