---
id: "06"
title: "Final audit and acceptance gate of the rdd skill against TZ"
priority: P2
status: done
depends_on: ["G2", "G4", "G5"]
gate_out: G6
tz: ["§3 FR-01..FR-18", "§4 NFR-01..NFR-07", "§8 Acceptance", "§9 Work priority"]
scenarios: ["scenarios/rdd-core.feature", "scenarios/rdd-migration.feature", "scenarios/rdd-task-contract.feature", "scenarios/rdd-automation.feature", "scenarios/rdd-failure-modes.feature", "scenarios/rdd-final-audit.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["TZ.md", "TODO.md", "tasks/", "scenarios/", "docs/", "SKILL.md", "scripts/todo.py", "scripts/test_todo.py", "card.json", "ledger.jsonl"]
---

# 06 -- Final audit and acceptance gate of the rdd skill against TZ

## Outcome

Every mandatory requirement has evidence; no open blocking question remains; the tracker exits 0; another session accepts the audit.

## Subtasks

### 06.1 Requirements, tasks and evidence

- **Bad path -- uncovered requirement.** Given the rdd skill after all tasks, when a mandatory FR or NFR has no scenario or evidence, then the audit fails; invariant: every requirement is covered. `[TZ.md §8; §4 NFR-06]`
- **Bad path -- missing evidence.** Given a task is marked done, when its evidence has no command or observed result, then the audit fails; invariant: the task reopens. `[TZ.md §8; §4 NFR-03]`
- **Bad path -- open question or tracker failure.** Given an open question blocks a requirement or the tracker exits nonzero, then the audit fails; invariant: no blocking question remains. `[TZ.md §8; §4 NFR-03]`
- **Happy path -- complete audit.** Given every FR and NFR has scenario and evidence, the tracker exits 0, and another session accepts the audit, then the rdd skill is accepted. `[TZ.md §8; §4 NFR-03, NFR-06, NFR-07; §9]`

### 06.2 Scenario and contract consistency

- **Bad path -- scenario fails or brags.** Given a scenario in `scenarios/` fails or has no expected outcome, then the audit fails; invariant: all scenarios pass on the accepted revision. `[TZ.md §8]`
- **Happy path -- all scenarios and contracts match.** Given all scenario files pass, the task files match the contract, and the audit report names the revision, then G6 and the TZ acceptance are recorded. `[TZ.md §8; §10]`

## Exit gate G6

Every scenario in all scenario files passes; audit report names the revision, commands, observed results and limits. No downstream task remains.

## Verification evidence


- python3 scripts/test_todo.py | Ran 40 tests OK; python3 scripts/todo.py validate exit 0; docs/audit.md revision e7e503d4 | temporary fixtures and local workspace
