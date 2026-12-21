# performance

> Loaded by `rdd` when the task kind is `performance` (profiling / optimization / scaling a hot path to a latency or throughput target).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- a goal with a budget: the latency / throughput target, stated at p50 AND p99
- measure first - profile and name the ACTUAL bottleneck, never optimize on a guess
- the dominant cost identified, and the optimization aimed squarely at it
- the optimization's tradeoff stated (memory for speed, clarity for cycles) and accepted deliberately
- caching / batching / parallelism applied only where it pays, with a cache-invalidation story
- a benchmark that guards against regression, and a stated 'good enough' stopping point

## Pitfalls - hunt these
- optimizing without measuring; a guessed bottleneck
- micro-optimizing code that is not on the hot path
- a cache with no invalidation or staleness story
- premature / over-optimization that destroys clarity for no real gain
- no benchmark or regression guard
- ignoring the p99 / tail latency
