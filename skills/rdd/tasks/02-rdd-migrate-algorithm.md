---
id: "02"
title: "rdd-migrate algorithm"
priority: P0
status: done
depends_on: ["G1"]
gate_out: G2
tz: ["§3 FR-15", "§8 Acceptance", "§9 Work priority"]
scenarios: ["scenarios/rdd-migration.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["SKILL.md", "scenarios/rdd-migration.feature", "scripts/test_todo.py"]
---

# 02 -- rdd-migrate algorithm

## Outcome

`SKILL.md` states the migration order: freeze and inventory; TZ audit or reconstruction; function audit loop until convergence; pin TZ; build ideal TODO; compliance loop; run standard rdd; final audit and retirement.

## Subtasks

### 02.1 Freeze, inventory and TZ audit

- **Bad path -- migration starts from code.** Given an existing project with old statuses, when a migration starts with code changes or a TODO, then the migration is rejected; invariant: old code and statuses are not evidence. `[TZ.md §3 FR-15; §8]`
- **Happy path -- TZ audit or reconstruction.** Given archives, code, tests and probes, when the TZ audit runs, then every requirement has a source and open questions are batched; invariant: no invented requirement. `[TZ.md §3 FR-15; §8]`

### 02.2 Function audit until convergence, then TODO

- **Bad path -- TODO before convergence.** Given an existing project, when TODO is built before every function and requirement converges, then the migration is rejected; invariant: TODO waits for the converged function map. `[TZ.md §3 FR-15; §8]`
- **Bad path -- unknown or contradiction remains.** Given a function without a TZ link or a requirement without a function, when the function audit is called converged, then the audit fails; invariant: no unknown, orphan or contradiction. `[TZ.md §3 FR-15; §8]`
- **Happy path -- convergence then TODO.** Given every requirement maps to a function or known gap, every function maps to a requirement or is retired, every probe is accounted for, and no contradiction remains, when TZ is pinned, then the ideal TODO is built and the compliance loop starts. `[TZ.md §3 FR-15; §8; §9]`

## Exit gate G2

Every scenario in `scenarios/rdd-migration.feature` passes; `SKILL.md` contains the exact order and the convergence gate. Failure blocks task 06.

## Verification evidence


- python3 scripts/test_todo.py test_migration_rules_in_skill_order | Ran 1 test OK; SKILL.md migration order and convergence gate | text assertions
