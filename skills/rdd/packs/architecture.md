# software architecture

> Loaded by `rdd` when the task kind is `architecture` (how to STRUCTURE a system or software - components, boundaries, key design decisions).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- the real problem and constraints named, and the quality attributes that matter here RANKED (what wins a tie)
- the components, their responsibilities, and the boundaries between them
- a single owner for each piece of shared state / each cross-cutting concern
- the key decisions recorded ADR-style: the choice, the rejected alternatives, and the tradeoff
- the failure modes and the detect -> recover -> degrade behaviour for each
- an evolution path: how it extends, and what it deliberately does NOT do yet
- the SIMPLEST design that meets the constraints - complexity justified, not assumed

## Pitfalls - hunt these
- a box-and-arrow diagram with no decisions, tradeoffs, or rejected alternatives
- gold-plating / speculative generality for needs that do not exist yet
- a shared concern (state machine, feedback surface) that no component owns
- ignoring the dominant quality attribute (e.g. optimizing flexibility when latency is the point)
- no failure story; tight coupling that blocks the likely change
