# K1 publication containment (draft)

This is a publication stop, not a successful migration of the old cross-run raw checkpoint.
The valuation-source-state producer and the scoring handoff are intentionally disconnected.
The existing raw artifacts, pinned evidence and historical decision records are NOT deleted by this PR.
The redundant common-price100 Markdown and initial compressed report are removed. The exact report.json.gz and its 101-source fixture remain because test_common_sample replays every actual price. Historical hashes are unchanged. Original recorded-price/valuation/score tests depend on exact original
source bodies and digests; replacing those recordings with synthetic data would no longer verify
the same historical observation. They remain unresolved and require a separately approved evidence
migration. No live ledger, Journal, Watchdog or market-radar-agents change.
YAHOO_AUTOMATED_ACCESS_AUTHORIZED defaults to disabled; do not set it without documented permission.
STOOQ_AUTOMATED_ACCESS_AUTHORIZED defaults to disabled for legacy multi-provider paths.
No raw artifact handoff may resume on the public repository. A separate research design is required.

First CI exposed the original recorded-price test dependency; its original compressed report was restored, not replaced by invented data. The PR-only valuation cohort proof publishes only verification receipts, not its rebuilt raw checkpoint. The existing public January evidence dependencies still require review. This draft does not claim the daily old handoff is operational.
