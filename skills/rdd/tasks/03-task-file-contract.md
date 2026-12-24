---
id: "03"
title: "Task file contract with bad and good Gherkin"
priority: P0
status: done
depends_on: ["G1"]
gate_out: G3
tz: ["§3 FR-10, FR-11", "§8 Acceptance", "§10 Fixed contracts"]
scenarios: ["scenarios/rdd-task-contract.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["tasks/", "docs/contracts/rdd-artifacts.md", "scripts/todo.py", "scripts/test_todo.py", "scenarios/rdd-task-contract.feature"]
---

# 03 -- Task file contract with bad and good Gherkin

## Outcome

Every task file has frontmatter, Basis, Needs, Accept, Fail, a bad-path scenario and a good-path scenario.

## Subtasks

### 03.1 Task file fields

- **Bad path -- missing Basis.** Given a task file in `tasks/`, when it has no Basis referencing a TZ requirement, then the validator exits 2; invariant: the task stays open. `[TZ.md §3 FR-11; §10]`
- **Bad path -- missing Accept or Fail.** Given a task file, when Accept or Fail is absent, then the validator exits 2; invariant: no task starts. `[TZ.md §3 FR-11; §8]`
- **Happy path -- complete fields.** Given Basis, Needs, Accept and Fail, when the validator checks the task, then it accepts the fields; invariant: task references a TZ ID. `[TZ.md §3 FR-11; §10]`

### 03.2 Bad and good Gherkin

- **Bad path -- missing bad path.** Given a task file, when it has no bad-path scenario, then the validator exits 2; invariant: the task stays open. `[TZ.md §3 FR-10, FR-11; §8]`
- **Bad path -- bad path without error or invariant.** Given a bad-path scenario, when it names no error outcome or no invariant, then the validator exits 2; invariant: the bad path names its error outcome and invariant. `[TZ.md §3 FR-10; §8]`
- **Happy path -- both paths.** Given a task has bad and good Gherkin scenarios with the error code and invariant, when the validator checks the task, then it exits 0; invariant: bad path comes first. `[TZ.md §3 FR-10, FR-11; §10]`

## Exit gate G3

Every scenario in `scenarios/rdd-task-contract.feature` passes; all task files in `tasks/` satisfy the contract. Failure blocks tasks 04 and 05.

## Verification evidence


- python3 scripts/test_todo.py T03 (6 tests) | Ran 6 tests OK; task contract fields and bad-path invariants enforced | temporary fixtures
