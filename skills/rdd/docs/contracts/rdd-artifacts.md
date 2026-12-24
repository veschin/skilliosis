# rdd artifacts contract

Frozen formats for the rdd skill workspace.

## 1. TZ.md

- Holds FR and NFR requirements plus fixed sections: purpose, architecture, constraints, use cases, epics, acceptance, priority and contracts.
- No tasks, task checkboxes, task or story definitions, checklists or evidence lines.
- New stages append a dated section; old requirement text is not rewritten.

## 2. TODO.md

- Index of stages and tasks only.
- One line per task: status box, ID, title, task file, dependencies/gates, scenario file.
- Bad paths are summarized on the line; Gherkin stays in `scenarios/`; no `Feature:` or `Scenario:` lines.
- No task implementation details.

## 3. tasks/NN-slug.md

Frontmatter fields:

```yaml
---
id: "NN"
title: "..."
priority: P0
status: pending
depends_on: []
gate_out: G1
tz: ["§3 FR-xx"]
scenarios: ["scenarios/file.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["path/or/dir/"]
---
```

- `tz` is the Basis (TZ requirement IDs); `depends_on` is the Needs (producer gates); `files` are the owned paths.
- Body sections: Outcome, Subtasks, Exit gate, Verification evidence.
- Subtasks carry Fail (bad path) and Accept (happy path) entries; bad paths come first and each names `then ...` (error outcome) and `invariant: ...`.
- Active tasks must own disjoint `files`.

## 4. scenarios/*.feature

- Gherkin 3; `Feature:` and `Scenario:` only.
- Every scenario has `Given`, `When`, `Then`, `And` as needed.
- Tags on every scenario: priority `@P0` or `@P1`, and `@bad` or `@happy`.
- `@bad` scenarios precede `@happy` scenarios in each file.
- A `@bad` scenario names the error outcome and an `invariant:` line.
- Every row of the SKILL.md Failure modes table has a fix and a negative scenario titled with its symptom.

## 5. card.json and ledger

- `card.json` holds the pinned card: `pin` (`file`, `revision`, `turn`), `picture`, `result`, `changes`, `stays`, `poc`, `mvp`, `risks`, `assumptions`, `acceptance`.
- `ledger.jsonl` is append-only JSONL. Each entry has `ts` (epoch seconds), `action`, `task`, `status`, `note`.
- Actions: `card` (pin), `start`, `block`, `done`, `reopen`, `pass` (`clean` or `findings`), `review` (`accept` or `reject`).
- A done task needs two consecutive clean passes and an accepted review after its last start or reopen.

## 6. Evidence

`command or procedure | observed result | limits`

Only observed evidence counts. Evidence is recorded in the task file after a clean run and matches the `done` ledger note.

## 7. Tracker

Exit codes: 0 valid, 1 stale, 2 invalid. State is append-only in the ledger; no verdict lives only in chat. `selfcheck REPORT` rejects a report that opens with prose or claims done before the final audit task.
