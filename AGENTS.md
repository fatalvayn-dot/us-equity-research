# Development contract

The authoritative Atlas engineering and model-governance policy is
[docs/ATLAS_GOVERNANCE.md](docs/ATLAS_GOVERNANCE.md). Product and user constraints
are summarized in [docs/RESEARCH_OPERATING_POLICY.md](docs/RESEARCH_OPERATING_POLICY.md).
Historical project decisions and evidence are retained for reference, not as
current workflow instructions.

## Engineering

- Work in `fatalvayn-dot/us-equity-research`; do not modify the legacy
  `fatalvayn-dot/radar-agent` repository.
- Inspect the relevant code, tests, current main and directly related open PRs
  before changing behavior. Do not reread or replay unrelated historical work.
- Use a feature branch and focused PR. Run tests selected by the risk of the
  change; merge only when relevant checks pass.
- Independent modules and companies may progress in parallel. Only explicit
  dependencies block a task.
- Isolate failures at the narrowest scope. One symbol, source or module failure
  must not stop unrelated work.
- Use test-driven development for behavior changes: add a failing regression
  test, implement the smallest fix, then refactor.
- Distinguish offline fixtures, synthetic rehearsals, live source validation
  and forward investment performance. Never claim one proves another.
- Record meaningful implementation evidence and blockers in the status history;
  do not append repetitive no-change entries.

## Data and safety

- Never invent facts, identifiers, source results, dates, hashes or successful
  test runs. Missing, unavailable, stale, conflicting and true-zero values are
  distinct states.
- Preserve source, period, currency, unit, issuer identity and publication /
  retrieval timestamps. Never use information unavailable at a decision cutoff.
- Preserve the existing V1 universe, source evidence, decision journals and
  ledgers unless a separately reviewed migration and rollback plan authorizes a
  change.
- Do not store secrets, raw provider responses or prohibited raw market fields
  in code, logs, artifacts or reports.
- No paid APIs or subscriptions, new permissions, real-money orders, leverage,
  margin, options or futures.
- Do not mark a dependent investment decision ready while its own critical
  evidence gate is unresolved. This does not block independent modules.

## User-facing language

Reports, dashboards, missing-data explanations and status messages are in
Turkish. Preserve original source text, symbols, URLs, accounting labels and
machine-readable field names.
