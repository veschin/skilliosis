# algorithm / computation

> Loaded by `rdd` when the task kind is `algorithm` (a self-contained algorithm / data structure / parser / computation).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- the chosen approach with its time AND space complexity, and why that fits the input size
- the invariant maintained at each step, stated explicitly
- the edge cases enumerated with expected behaviour: empty, single, maximum, overflow / precision, duplicates, negatives
- determinism stated (or where randomness enters and how it is seeded)
- a correctness argument and a concrete test oracle: a property, a round-trip, or a brute-force check on small inputs
- the common naive approach named and why it is rejected (the trap a generalist falls into)

## Pitfalls - hunt these
- unstated complexity, or a hidden quadratic / repeated work
- off-by-one or boundary handling at the ends of the range
- integer overflow, float precision, or unit / coordinate confusion
- empty / null / single-element input not handled
- non-determinism that breaks reproducibility
- no oracle - no way to know it is correct
