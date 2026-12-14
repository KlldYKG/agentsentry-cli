# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | ✅ |

## Reporting a vulnerability

**Do not open a public issue for security reports.**

Report vulnerabilities privately to the maintainer:

- GitHub: open a private security advisory via
  [Security → Advisories → Report a vulnerability](https://github.com/KlldYKG/agentsentry-cli/security/advisories/new)
  (preferred — keeps the report confidential end-to-end), or
- Email: use the GitHub profile contact of `kaigeyu` (@KlldYKG).

Include: affected version, how to reproduce, and impact assessment. You will
get an initial response within **7 days**. We will credit reporters in the
release notes unless they prefer anonymity.

## Scope notes

This tool is itself a **local, offline, report-only** scanner. Areas of
genuine security interest include:

- regex denial-of-service (ReDoS) in rule patterns on adversarial input;
- path traversal or symlink handling in the traversal engine;
- secret leakage into reports, logs or baselines;
- the GitHub Action (composite, `pull_request`/`push` triggers only — no
  `pull_request_target`).

Out of scope: the fictional credentials in `corpora/` and
`examples/demo-project/` — they are invalid test fixtures by design, not
leaked secrets.

## Design boundaries (by contract, see docs/contracts.md)

The scanner never executes audited commands, never opens audited URLs, never
reads Git history, never auto-fixes, and never performs network calls. A
vulnerability report claiming otherwise should include a reproduction.
