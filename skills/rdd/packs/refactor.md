# refactor

> Loaded by `rdd` when the task kind is `refactor` (restructure existing code WITHOUT changing its behaviour).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- behaviour preserved - a characterization / regression test net stood up BEFORE touching code
- one clear motivation: the smell, coupling, or duplication being removed
- small, reversible steps, each one green
- the seams and boundaries genuinely improved, not just moved
- strict scope: no behaviour change smuggled in under the refactor
- a measurable improvement (complexity, coupling, readability) and the risk + rollback stated

## Pitfalls - hunt these
- changing behaviour under cover of a refactor
- no test net - behaviour preservation cannot be proven
- one giant non-reversible step
- scope creep beyond the stated motivation
- refactoring with no motivation - churn for its own sake
- breaking a public contract others depend on
