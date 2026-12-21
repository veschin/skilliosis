# backend / API

> Loaded by `rdd` when the task kind is `backend` (a server / API / service / auth / business logic / database access).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- an explicit API contract: each endpoint's request shape, response shape, status codes, and one typed error envelope
- validation at the boundary and AUTHORIZATION on every path (not just authentication)
- idempotency and concurrency handled: what a retry does, what two writers do
- stated transaction boundaries and the consistency guarantee (what is atomic, what is eventual)
- observability built in: structured logs with a correlation id, key metrics, a health / readiness signal
- pagination, limits, and rate limits on anything unbounded or expensive
- versioning / backward-compatibility thought through for a contract others depend on

## Pitfalls - hunt these
- unvalidated input reaching logic or the database; an error path that leaks internals
- a route missing authorization, or an IDOR (one user reaching another's id)
- a non-idempotent write behind a retry; a race between concurrent writers
- an unbounded query, an N+1, or a missing pagination / limit
- secrets in logs or code; no rate limit on an expensive path
- no observability - a production failure would be invisible
