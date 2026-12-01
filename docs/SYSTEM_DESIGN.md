# System design v0.1
## Architecture
React/TypeScript/Vite UI; FastAPI modular monolith; PostgreSQL; scikit-learn forecasting; enumerated constrained decision optimization initially (SciPy only if needed). Docker and CI. No mandatory LLM or external service.
## Domain
Store, User, SKU, Batch, SalesObservation, PriceBookEntry, ForecastRun, PolicyVersion, Proposal, PriceAction, Outcome, BenchmarkRun. All operational entities scoped to store. UTC timestamps; local business date explicit; monetary amounts integer minor units; mass grams; quantities integral. Batch cutoff is supplied by authorized manager, not inferred from model.
## Contracts
POST /imports (CSV multipart, idempotency key); GET /batches; POST /forecasts; POST /proposals; POST /proposals/{id}/approve; POST /proposals/{id}/execute; POST /actions/{id}/reverse; POST /outcomes; GET /benchmarks/{id}. All mutations authorize store and role; invalid input 422, stale version/conflict 409, unauthorized 403. Imports bounded by size and row count; reject duplicate keys and nonfinite values. No secrets in logs.
## Decision
Forecast demand through cutoff using historical as-of observations. Candidate discount response estimated with uncertainty; unsupported elasticity uses explicit conservative scenario assumptions, not causal claims. Optimize expected waste subject to price floor and expected contribution guardrail; deterministic tie-break favors lower discount. Abstain if no eligible action or evidence insufficient. FIFO/FEFO allocation assumption documented and tested.
## State and integrity
Proposal pending → approved/rejected/expired; approved → executed/expired; execution failure leaves approved if retryable. Execute locks proposal and price entry, checks cutoff/version/policy again, writes price and append-only audit atomically; unique idempotency key prevents duplicate effects. Reverse checks current version and cutoff; never restore sale eligibility to expired goods. Reject stale proposals. Scheduled eligibility check and every sale path enforce cutoff. No real payment or POS integration.
## Verification
Unit tests for bounds/cutoff/forecast leakage; integration tests for authorization, concurrency, idempotency and rollback; end-to-end import→approve→execute→observe. Use isolated synthetic store and labeled demo data. Deployment uses secrets via environment, least privilege, migrations and backups. No customer PII needed.
