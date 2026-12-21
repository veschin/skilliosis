# data / pipeline

> Loaded by `rdd` when the task kind is `data` (a data pipeline / ETL / schema / warehouse / batch or stream processing).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- a defined schema: tables / types, keys, constraints, and the units / timezone / encoding conventions
- idempotent, replayable processing - a re-run produces the same result
- explicit handling of late, duplicate, out-of-order, and malformed records (a dead-letter path, not a crash)
- bounded memory at volume: streaming / chunking instead of load-everything
- a migration / backfill story with a forward AND a rollback step
- data-quality checks and a surfaced count of what was dropped or quarantined
- lineage / observability: where data came from and whether the run was healthy

## Pitfalls - hunt these
- no dedup / idempotency key - a re-run double-counts
- unbounded memory on a large input (load-all instead of stream)
- a malformed / missing-field record crashes the run instead of a dead-letter path
- schema drift or an implicit type with no validation
- timezone / encoding / null-vs-empty pitfalls
- no migration plan, or one with no rollback
