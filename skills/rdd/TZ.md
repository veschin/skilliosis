# rdd -- Technical Specification

This file is written once and extended by dated sections when a new stage is opened.

## 1. Purpose and scope

rdd turns any request into a result the owner can accept after one look.
The path is one agreed card, one TZ, a separate TODO, separate task files, Gherkin scenarios, and an audited delivery.

## 2. Architecture

| Element | Responsibility |
|---|---|
| `SKILL.md` | Procedure: card, agreement, TZ, task plan, pipeline, migration, automation, failure modes. |
| `reference.md` | Long-form blocks: world-first, process audit, gate checks, taxonomy, fleet, extended failure modes. |
| `TZ.md` | Requirements only: FR and NFR, with dated additions. No tasks, stories or checklists. |
| `TODO.md` | Index of stages, tasks, dependencies, gates and status. No task details. |
| `tasks/NN-slug.md` | One task per file: outcome, subtasks, bad and happy paths, gate, evidence. |
| `scenarios/*.feature` | Gherkin acceptance scenarios, bad paths first. |
| `docs/contracts/` | Frozen artifact formats and limits. |
| `scripts/todo.py` | Deterministic tracker and validator. |
| `packs/`, `grill-me.md` | Domain pitfalls and grilling procedure. |

## 3. Functional requirements

### Card and agreement

- FR-01. The first visible output of a task is a result card: a picture of the result, what changes and what stays, PoC/MVP for large work, one-line risk, check and assumptions, and at most one question.
- FR-02. Before the card the agent reads only this skill and read-only evidence of the subject: norm three calls, limit five. No edits, runs, other skills or domain packs before the card.
- FR-03. The card is agreed exactly once and pinned by file, revision and source turn. A rejected card and its derivatives are never a reference. Owner remarks become tasks against the pinned card.

### Requirements and task plan

- FR-04. `TZ.md` holds FR and NFR requirements; no tasks, stories, checklists, risks or open questions. New work appends a dated section; old text is not rewritten.
- FR-05. `TODO.md` is an index of stages and tasks. Every task is a separate file in `tasks/`; the index names stage, task ID, title, needs, gate and status.
- FR-06. Triage classifies work as simple, medium or epic. An epic has no work of its own and is compiled only from leaf tasks.
- FR-07. The top-level plan (stages -> tasks -> subtasks, gates, MVP) is shown to the owner before the first task of an epic. Stages follow P0 -> P1 -> P2; P0 is the shortest path to the first usable result. Every stage splits into tasks with subtasks and ends with a working MVP and an end-to-end check of the whole product. P1/P2 stay frozen until P0 is accepted.
- FR-08. New improvements open new stages P3, P4, P5; each stage appends a dated section to `TZ.md` and adds its tasks to `TODO.md`.
- FR-09. Dependencies and gates are explicit. A closed gate prevents start; a failed gate blocks all descendants. Parallel work only with disjoint files; one task, one branch, one writer.
- FR-10. Scenarios are Gherkin. Bad paths precede happy paths; each bad path names the error code and the invariant it preserves. A scenario that reveals a requirement updates `TZ.md` with a dated addition before code. A bad-path test must fail before the fix passes it.
- FR-11. Every task file holds Basis (TZ requirement IDs), Needs, Accept, Fail, scenario references and evidence. A task is checked only with Evidence.
- FR-12. Every task runs ten mandatory steps in order: analysis with grown failure scenarios and automatic best-practices catalog lookup; design as full architectural work - process audit, simplification, architect questions (needed? why? what task? simpler? covers every need? what changes and stays?) and automatic best-practices datasets; improvement x5; TDD; improvement; implementation; improvement; code review; improvement; commit. From any step return to the earliest affected step and redo it; a skipped step is a defect. The design gate precedes code; two clean passes and an accepted review precede commit. After every two completed tasks and at every stage boundary, a retrospective evaluates what was done, fixes every flaw, optimizes inaccuracies, profiles everything changed and reopens the affected steps.
- FR-13. Another session reviews each task against the TZ, scenarios, bad paths, invariants, tests, evidence, budgets, isolation and regressions. Verdict is `accept` or a numbered `reject`. Reject loops fix -> re-review. Merge is `--no-ff` after accept; stage checks run on main.
- FR-14. Automation is 90% deterministic core and 10% LLM. Tracker, validator and ledger own state and verdicts; LLM proposes content. `card.json` mirrors the pinned card. Ledger is append-only. No state lives only in chat.
- FR-15. Migration (`rdd-migrate`) runs: freeze and inventory; audit or reconstruct TZ; audit functions until convergence; pin TZ; build ideal TODO; verify TZ <-> TODO <-> implementation; run standard rdd; final audit and retirement. Old code and old statuses are not evidence. Probes and tests are behavior contracts and are not weakened.
- FR-16. Open questions live in one file, travel in a batch, and block only affected scenarios marked `proposal`.
- FR-17. Done means audited. After the last task the agent compares the card, every scenario, constraint and tree node with the real result. Each discrepancy reopens work. Until then the report is "N of M tasks, audit not started".
- FR-18. Failure modes and session mistakes stay in the skill; each has a fix. Self-check runs before yielding.

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | The result card fits one screen and is visible in chat; a path to a file is not a show. |
| NFR-02 | The card appears within three minutes and five read calls; otherwise the agent shows the card from the request and marks assumptions. |
| NFR-03 | Validation is deterministic: the same tree and ledger produce the same verdict; an LLM statement never opens a gate. |
| NFR-04 | Scripts use Python 3.10+ stdlib only; tracker exit codes are 0 valid, 1 stale, 2 invalid. |
| NFR-05 | No credentials, no external side effects, no hidden state. |
| NFR-06 | No duplicate source of truth: `TZ.md` = FR/NFR; `TODO.md` = stage and task index; `tasks/` = work; `scenarios/` = behavior; `SKILL.md` = procedure; tracker = verdicts. |
| NFR-07 | Every validator rule has a planted bad-artifact test. |

## 5. Technology constraints and starting budgets

- The owner does not read agent-made files. Results and reports are shown in chat as a picture.
- The skill is written in English; owner-facing chat uses the owner's language.
- The skill runs on an agent with a same-session reviewer: review by another session is required for acceptance.
- Card budget: three minutes, five read calls, one screen.

## 6. Use cases and priority

| ID | Use case | Priority |
|---|---|---|
| UC-1 | Agent receives a task and shows a result card first. | 1 |
| UC-2 | Agent plans and delivers one task through TZ, TODO, scenarios, pipeline, review and merge. | 1 |
| UC-3 | Agent migrates an existing project: TZ audit, function audit, TODO, compliance. | 1 |
| UC-4 | Agent audits the final product against the card and TZ. | 1 |
| UC-5 | New work opens P3/P4/P5 and appends dated TZ requirements. | 2 |

## 7. Delivery epics

- E0. Card, agreement and TZ/TODO separation.
- E1. Task plan, task files, scenarios and gates.
- E2. Task pipeline, review, merge and final audit.
- E3. Migration algorithm: function audit until convergence, then TODO and compliance.
- E4. Deterministic automation: tracker, validator, card.json, ledger.
- E5. Failure modes and skill self-check.

E0 -> E1 -> E2 -> E3 -> E4 -> E5. E3 starts only after TZ and task contract are accepted.

## 8. Acceptance

- Gherkin scenarios in `scenarios/` cover bad paths and happy paths; bad paths come first.
- Every task file references TZ IDs and a scenario file; every scenario has an expected error or result.
- Tracker validates TZ, TODO, task files, dependencies and gates.
- Migration function audit converges before TODO is built.
- Final audit compares the card, TZ, scenarios and constraints with the delivered result.

## 9. Work priority and delivery stages

- `P0` is the core result. Missing any `P0` item fails the task regardless of `P1` or `P2`.
- `P1` covers requirements outside the core. It is done after all `P0` work and cannot replace `P0`.
- `P2` is an optional improvement.
- New improvements open P3, P4, P5; each adds a dated TZ section and new tasks.
- Dependencies are hard gates, not one linear chain. Parallel branches are allowed when gates are open and files are disjoint.

## 10. Fixed contracts and parameters

- Artifact formats (TZ, TODO, task frontmatter, scenarios, evidence) are fixed in `docs/contracts/rdd-artifacts.md`.
- Tasks live in `tasks/`; Gherkin lives in `scenarios/`; TODO is only an index.
- A conflicting task stops and records a blocker; it does not silently change the contract.

## 2027-01-02 Amendment — Canonical 8-Stage E2E & Embedded Bestpractices Subskill

- Supersedes the external `ma` reference inside FR-12 with the embedded `bestpractices` YAML->SQLite v3 subskill (`bestpractices/SUBSKILL.md`, `bestpractices/bestpractices.sqlite`, 4 typed templates, 76 verified practices across `00-cross-cutting` and `01-analysis`..`08-integration`).
- Locks the canonical 8-stage E2E lifecycle (`01-analysis`..`08-integration`) plus cross-cutting PoC/review layer (`00-cross-cutting`) as the single top-level flow for complex tasks, restricting Stage 1 exclusively to the future target result, boundaries, constraints, and failure scenarios; the ten-step loop runs strictly as a leaf-task sub-loop inside Stages 6-8.
