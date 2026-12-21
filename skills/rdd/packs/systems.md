# distributed system

> Loaded by `rdd` when the task kind is `systems` (a distributed / real-time / multi-service runtime - sync, consistency, failure behaviour).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- the components and, for each shared state machine, ONE owner and its contract (states, transitions, message shapes)
- the failure modes - partition, disconnect, retry storm, slow consumer, split brain - each with detect / recover / degrade
- the consistency model stated (strong / eventual / causal) and where it applies
- the end-to-end sequence of how the parts work together
- backpressure and bounded resources (queues, connections, memory) under load
- idempotency and ordering guarantees made explicit
- observability of the distributed state - you can tell what every node believes

## Pitfalls - hunt these
- a shared state machine or feedback surface that no single component owns
- an unhandled partial failure: a disconnect, a retry storm, a slow consumer
- no consistency story - two components can silently disagree
- a single point of failure or an unbounded resource under load
- a race or ordering assumption between components
- retries with no backpressure or idempotency
