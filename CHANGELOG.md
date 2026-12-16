# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[SemVer](https://semver.org/).

## [0.2.1] — 2026-12-16

### Fixed

- **ISSUE-R01** — the 0.2.0 wheel self-reported version `0.1.0` in
  `--version` and in the scan-result `engine_version` (two hardcoded strings
  that did not follow the pyproject version bump). The runtime version now
  comes from a single source (`agentsentry._version`, reading the installed
  distribution metadata); regression tests pin `--version`, `__version__`
  and `engine_version` to the metadata. Detection behaviour is unchanged —
  this is a reporting-only fix. 0.2.0 remains on PyPI (consider yanking it
  so default installs resolve to 0.2.1).

## [0.2.1] — 2026-12-16

### Fixed

- **ISSUE-R01** — the 0.2.0 wheel self-reported version `0.1.0` in
  `--version` and in the scan-result `engine_version` (two hardcoded strings
  that did not follow the pyproject version bump). The runtime version now
  comes from a single source (`agentsentry._version`, reading the installed
  distribution metadata); regression tests pin `--version`, `__version__`
  and `engine_version` to the metadata. Detection behaviour is unchanged —
  this is a reporting-only fix. 0.2.0 remains on PyPI (consider yanking it
  so default installs resolve to 0.2.1).

## [0.2.0] — 2026-12-16

Per-rule improvements from `docs/roadmap-v0.2.md`; corpus grown to
122 cases (63 positive / 59 negative); all redlines re-verified
(secret 31/31 = 100%, AI-config 32/32 = 100%, 0 false positives).

### Added

- **RM-2** — AWS access key IDs starting with `ASIA` (STS temporary
  credentials) are now detected; the `AKIA` form is unchanged;
- **RM-3** — connection-string rules (mongodb / postgres / mysql) now detect
  the `user@host` form (username without password). Note: `user:pass@host`
  with `@` inside the password was already fully matched — the v0.1.0
  limitation entry was based on an incorrect premise (empirically corrected);
- **RM-5** — `MCP_FS_ROOT_OVERBROAD` now matches multi-line `args` arrays
  (previously missed); findings carry precise (line, column) positions via
  offset mapping; single-line (minified) JSON column positions asserted by
  tests;

### Fixed

- **RM-4** — Codex TOML rules `CODEX_NETWORK_ACCESS_OPEN` /
  `CODEX_BROAD_WRITABLE_ROOTS` are now judged structurally via the stdlib
  `tomllib` parser, restricted to the `[sandbox_workspace_write]` table
  (same key names in unrelated tables no longer produce false positives);
  unparseable TOML falls back to line-level matching (conservative direction
  preserved). Malformed multi-line `writable_roots` arrays are now detected;

### Verified

- **RM-1** — premise correction: GitHub Actions / server tokens (`ghs_`,
  `ghu_`) were already covered by `SECRETS_GITHUB_TOKEN`
  (`gh[pousr]_` + 36 alphanumeric). The v0.1.0 limitation entry was
  incorrect; regression corpus samples added to lock the coverage in.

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
