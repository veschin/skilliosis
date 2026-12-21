# debugging / diagnosis

> Loaded by `rdd` when the task kind is `debugging` (diagnose and root-cause a bug or incident in existing behaviour).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- a reliable, minimal reproduction established FIRST
- the actual ROOT cause found - not the symptom - with an evidence chain that proves it
- each hypothesis tested against an observation, not assumed
- the blast radius mapped: what else is affected by the same cause
- a fix that addresses the cause, with why it does
- a regression test that FAILS before the fix and passes after
- prevention: how this class of bug is kept from recurring

## Pitfalls - hunt these
- fixing the symptom while the cause survives
- no reliable reproduction - debugging by guess
- guess-and-check with no hypothesis; stacking workarounds
- no regression test to prove the fix and prevent relapse
- ignoring the blast radius (the same cause elsewhere)
- a 'fix' that only masks the failure
