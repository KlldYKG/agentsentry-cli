# Contributing

Thanks for your interest in improving AgentSentry. This is a
solo-maintained project — the process below is deliberately lightweight.

## The one rule that governs everything

Every rule judgment must be **traceable to official documentation**. Rules
fall into evidence statuses (`docs/rule-plan.md`):

- `VERIFIED` — vendor docs directly support the field semantics and the risk
  judgment; requires an official `http(s)` source URL + verification date;
- `CONSERVATIVE_ASSUMPTION` — based on official security principles;
  severity is capped at `medium`, non-blocking by default;
- `UNVERIFIED` — unconfirmed semantics; severity capped at `info/low`,
  **never** blocks CI;
- `NOT_APPLICABLE` — format rules that do not depend on client semantics
  (most secret-format rules).

Do not fabricate vendor semantics to reach a rule count.

## Reporting bugs

Use the **bug report** issue template. Include: version, OS, Python version,
the command you ran, and the full terminal output. If the bug involves a
missed detection or false positive, redact any real secrets first — reports
containing live credentials will be closed and the content removed.

## Requesting rules

Use the **rule request** template. For a secret-format rule, link the vendor
documentation page that defines the token format. For an AI-config rule, link
the official settings/configuration documentation and state which field and
why it is risky.

## Contributing code or corpus samples

```bash
git clone https://github.com/KlldYKG/agentsentry-cli
cd agentsentry-cli
python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"   # Windows path; Linux/macOS: .venv/bin/pip
pytest          # 226 tests, fully offline (pytest-socket)
ruff check .
```

Before opening a PR:

1. `pytest` and `ruff check .` pass (both are enforced by repo-hygiene tests);
2. New/changed rules update `docs/rule-plan.md` and have ≥1 positive + ≥1
   negative fixture in `corpora/` (see `docs/corpus-contract.md` for the
   `expected.yaml` contract and metric definitions);
3. Redlines still hold: `scripts/corpus_metrics.py --enforce` on both
   categories;
4. No network calls in `src/` (pytest-socket will catch violations);
5. Evidence stays `<redacted>` — never include real secret material in
   fixtures, tests, docs or issues.

## Release process

Maintainer-only (Trusted Publishing via the `pypi` environment; see
`docs/release-checklist.md`). Version bumps follow SemVer; `CHANGELOG.md`
must be updated in the same commit.
