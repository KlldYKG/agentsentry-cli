# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[SemVer](https://semver.org/).

## [0.1.0] — 2026-12-10

First release candidate. Fully local, offline AI coding-tool configuration
security auditor.

### Added

- **Secret detection** — 25 rules (24 format-specific with official
  documentation evidence + 1 conservative high-entropy fallback), evidence
  fully redacted, private-key blocks reported as header only;
- **AI configuration audit** — 28 rules across Claude Code / Codex / Cursor /
  generic MCP, each with a four-value evidence status
  (`VERIFIED` / `CONSERVATIVE_ASSUMPTION` / `UNVERIFIED` / `NOT_APPLICABLE`),
  official source URL, verification date and severity rationale;
  `agentsentry-cli explain RULE_ID` exposes the full evidence chain;
- **Safety guarantees** — `UNVERIFIED` findings never block CI regardless of
  `--fail-on`; `CONSERVATIVE_ASSUMPTION` capped at `medium` and non-blocking
  by default; scans are fully offline (pytest-socket enforced); `.git/` is
  never read; no auto-fix; secrets never appear in reports, logs or baselines;
- **Reports** — terminal / JSON / SARIF 2.1.0 (validated against the official
  OASIS schema; evidence metadata in `properties` only), cross-format
  consistent, byte-deterministic;
- **Baseline & ignore** — `.agentsentry.toml` (`ignore_rules`,
  `ignore_paths`, `max_file_bytes`); fingerprint-exact baseline with
  create/update/corruption semantics;
- **GitHub Action** — composite action (6 inputs / 2 outputs, no
  `pull_request_target`); CI matrix ubuntu/windows × Python 3.11/3.12 with
  corpus redlines enforced (`--enforce`) and dogfood self-scan;
- **Public reproducible corpus** — 106 fixture cases (53 rules × ≥1 positive
  + ≥1 negative + boundary cases), per-rule metrics, missing-fixture alarms,
  machine-readable quality reports (`scripts/corpus_metrics.py`).

### Redlines (met on the public synthetic corpus)

- Secret detection rate **100%** (25/25) ≥ 90%; false-positive rate **0%**
  (0/25) ≤ 5%;
- AI-config planted findings **100%** (28/28); full-corpus negatives
  **0 false positives** (0/54);
- Full evidence: `acceptance/secrets-metrics.json`,
  `acceptance/aiconfig-metrics.json`, `acceptance/phase-08-review.md`.

### Fixed during release verification

- ISSUE-P01/P02/P03 — lint hygiene regression, corpus fixtures excluded by
  `.gitignore` (caught by CI clean checkout), CI SARIF step exit-code misuse;
  each fix carries a regression test. See `docs/known-limitations.md` §6.

### Known limitations

See `docs/known-limitations.md` (rule coverage boundaries, line-granularity
parsing trade-offs, platform notes — nothing hidden).
