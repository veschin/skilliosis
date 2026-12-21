# analytics / analysis

> Loaded by `rdd` when the task kind is `analytics` (analysis of data / metrics / experiments to support a decision).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- the decision the analysis serves, and the question stated precisely
- the RIGHT metric chosen (and why), with vanity metrics and wrong denominators rejected
- data caveats stated up front: sampling, bias, missing data, the time period
- correlation-vs-causation discipline, and the confounders named
- segmentation that survives Simpson's paradox - the aggregate AND the segments
- statistical rigor where it matters (significance, confidence intervals), not false precision
- a clear narrative ending in the action it implies, and a reproducible query / notebook

## Pitfalls - hunt these
- a vanity metric or the wrong denominator
- correlation reported as causation
- ignored sampling / survivorship bias
- p-hacking or false precision with no significance
- an unsegmented aggregate hiding a reversal (Simpson's paradox)
- a chart with no decision; a non-reproducible result
