# rdd artifacts contract

Frozen formats for the rdd skill workspace.

## 1. TZ.md

- Holds FR and NFR requirements plus fixed sections: purpose, architecture, constraints, use cases, epics, acceptance, priority and contracts.
- No tasks, stories, checklists or evidence.
- New waves append a dated section; old requirement text is not rewritten.

## 2. TODO.md

- Index of waves and tasks only.
- One line per task: status box, ID, title, task file, dependencies/gates, scenario file.
- Bad paths are summarized on the line; Gherkin stays in `scenarios/`.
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
---
```

Body sections: Outcome, Subtasks, Exit gate, Verification evidence.

## 4. scenarios/*.feature

- Gherkin 3; `Feature:` and `Scenario:` only.
- Bad paths precede happy paths.
- Every scenario has `Given`, `When`, `Then`, `And` as needed.
- Tags: `@P0` for core, `@P1` for later.
- A bad path names the error outcome and the invariant.

## 5. Evidence

`command or procedure | observed result | limits`

Only observed evidence counts. Evidence is recorded in the task file after a clean run.

## 6. Tracker

Exit codes: 0 valid, 1 stale, 2 invalid. State is append-only in the ledger; no verdict lives only in chat.
