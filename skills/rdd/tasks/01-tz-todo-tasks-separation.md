---
id: "01"
title: "TZ, TODO, task files and scenarios separated"
priority: P0
status: done
depends_on: []
gate_out: G1
tz: ["§3 FR-04, FR-05; §4 NFR-06", "§8 Acceptance", "§10 Fixed contracts"]
scenarios: ["scenarios/rdd-core.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["TZ.md", "TODO.md", "tasks/", "scenarios/rdd-core.feature", "docs/contracts/rdd-artifacts.md", "scripts/todo.py", "scripts/test_todo.py"]
---

# 01 -- TZ, TODO, task files and scenarios separated

## Outcome

`TZ.md` contains only requirements; `TODO.md` is an index of stages and tasks; every task is a file in `tasks/`; Gherkin lives in `scenarios/`.

## Subtasks

### 01.1 TZ contains only requirements

- **Bad path -- task in TZ.** Given a product has `TZ.md`, `TODO.md`, `tasks/` and `scenarios/`, when a task checkbox or task definition appears in `TZ.md`, then the tracker exits 2 and names the task; invariant: `TZ.md` contains no tasks. `[TZ.md §3 FR-04; §4 NFR-06; §8]`
- **Happy path -- requirements only.** Given `TZ.md` contains FR and NFR only, when the tracker checks the TZ, then it accepts the file; invariant: no tasks, stories or checklists. `[TZ.md §3 FR-04; §4 NFR-06; §10]`

### 01.2 TODO index and task files

- **Bad path -- task missing from index.** Given a task file exists in `tasks/`, when `TODO.md` has no entry for it, then the tracker exits 2 and names the orphan; invariant: every task file is indexed. `[TZ.md §3 FR-05; §4 NFR-06; §8]`
- **Bad path -- task without scenario.** Given a task is listed in `TODO.md`, when its scenario file is absent or empty, then the tracker exits 2; invariant: every task references a Gherkin file. `[TZ.md §3 FR-05, FR-10; §8]`
- **Happy path -- index matches files.** Given every task has a file and every file is listed, when the tracker validates the product, then it exits 0; invariant: `TODO.md` stays an index only. `[TZ.md §3 FR-05; §4 NFR-06; §10]`

## Exit gate G1

Every scenario in `scenarios/rdd-core.feature` passes; the tracker exits 0 on the skill workspace and exits 2 on a planted task in TZ or an orphan task file. Failure blocks tasks 02 and 03.

## Verification evidence


- python3 scripts/test_todo.py T01 (10 tests) | Ran 10 tests OK; TZ task definitions and orphans rejected | temporary fixtures
