---
id: "05"
title: "Failure modes and self-check as scenarios"
priority: P1
status: done
depends_on: ["G3"]
gate_out: G5
tz: ["§3 FR-01, FR-02, FR-03, FR-09, FR-17, FR-18", "§4 NFR-01, NFR-02", "§8 Acceptance"]
scenarios: ["scenarios/rdd-failure-modes.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["SKILL.md", "scripts/todo.py", "scripts/test_todo.py", "scenarios/rdd-failure-modes.feature"]
---

# 05 -- Failure modes and self-check as scenarios

## Outcome

Every failure mode has a negative scenario; self-check rejects a done report before the final audit.

## Subtasks

### 05.1 Card and done rules

- **Bad path -- text instead of card.** Given an agent starts a task, when the first visible output is prose about the result, then the card rule fails; invariant: a picture appears first. `[TZ.md §3 FR-01, FR-18; §8]`
- **Bad path -- done before audit.** Given all tasks are checked, when the final audit has not compared the card, scenarios and constraints, then the report says "audit not started"; invariant: completion is rejected. `[TZ.md §3 FR-17, FR-18; §8]`
- **Happy path -- final audit precedes done.** Given all tasks have evidence, when every scenario, constraint and card node matches the real result, then the audit passes; invariant: report opens with a picture. `[TZ.md §3 FR-17; §8]`

### 05.2 Gates and self-check

- **Bad path -- failed gate ignored.** Given G1 failed, when task 02 depends on G1, then task 02 is not started; invariant: failure blocks every descendant. `[TZ.md §3 FR-09; §4 NFR-03]`
- **Bad path -- self-check misses a known failure.** Given the failure table, when a known failure has no scenario or check, then self-check fails; invariant: every failure has a fix. `[TZ.md §3 FR-18]`
- **Happy path -- self-check complete.** Given every failure mode has a scenario and self-check rejects a done report without audit, when the skill self-check runs, then it passes; invariant: no contradiction with the failure table. `[TZ.md §3 FR-18; §8]`

## Exit gate G5

Every scenario in `scenarios/rdd-failure-modes.feature` passes; self-check rejects planted bad reports. Failure blocks task 06.

## Verification evidence


- python3 scripts/test_todo.py T05 (5 tests) | Ran 5 tests OK; selfcheck and 31 failure rows covered | temporary fixtures
