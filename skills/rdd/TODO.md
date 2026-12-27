# TODO -- rdd

Basis: `TZ.md` §3 (functional requirements), §4 (non-functional requirements), §8 (acceptance), §9 (work priority and delivery stages).

One task = one file in `tasks/`. A task starts only after every gate in its `depends_on` is open and closes only with observed evidence.

## Scenario and task rules

- Every subtask has bad-path and happy-path scenarios; bad paths outnumber happy paths; one happy path per subtask.
- Every bad path states the error outcome and every invariant that must not change.
- Every task and TODO line cites a `TZ.md` FR- or NFR- ID; scenario files are linked from task files.
- Every task references its scenario file in `scenarios/`; Gherkin is not copied into `TODO.md`.
- Every task follows its `contracts`; frozen fields are not changed without a contract update.
- Required failure classes: task in TZ, task missing from index, missing task file, missing bad path, missing evidence, closed gate, state in chat, done before audit.

Status: `[ ]` pending, `[-]` active, `[x]` done, `[!]` blocked.

## Stage P0 -- baseline separation and migration

- [x] 01 TZ, TODO, task files and scenarios separated -- `tasks/01-tz-todo-tasks-separation.md` -- no deps -> G1 -- `scenarios/rdd-core.feature`
  Bad paths: task in TZ, task missing from index, task file absent, task file without scenario (`TZ.md §3 FR-04, FR-05; §4 NFR-06`).
- [x] 02 rdd-migrate algorithm -- `tasks/02-rdd-migrate-algorithm.md` -- G1 -> G2 -- `scenarios/rdd-migration.feature`
  Bad paths: migration starts from code, TODO built before function audit converges, unknown function or contradiction remains (`TZ.md §3 FR-15; §8`).
- [x] 03 Task file contract with bad and good Gherkin -- `tasks/03-task-file-contract.md` -- G1 -> G3 -- `scenarios/rdd-task-contract.feature`
  Bad paths: missing Basis, missing bad path, missing good path, missing Accept or Fail, bad path without error code or invariant (`TZ.md §3 FR-10, FR-11; §8`).

## Stage P1 -- after G3

- [x] 04 card.json, ledger and validator rules -- `tasks/04-automation-ledger.md` -- G3 -> G4 -- `scenarios/rdd-automation.feature`
  Bad paths: verdict only in chat, closed gate started, missing evidence, validator rule without bad artifact, nondeterministic verdict (`TZ.md §3 FR-14; §4 NFR-03, NFR-07`).
- [x] 05 Failure modes and self-check as scenarios -- `tasks/05-failure-modes-self-check.md` -- G3 -> G5 -- `scenarios/rdd-failure-modes.feature`
  Bad paths: text instead of card, done before audit, phase sold as product, failed gate ignored, self-check missing a known failure (`TZ.md §3 FR-17, FR-18; §8`).

## Stage P2 -- after G2, G4, G5

- [x] 06 Final audit and acceptance gate of the rdd skill against TZ -- `tasks/06-final-audit.md` -- G2,G4,G5 -> G6 -- all scenario files
  Bad paths: uncovered FR/NFR, missing evidence, open question, tracker failure, unverified scenario, discrepancy with TZ (`TZ.md §8; §4 NFR-03, NFR-06, NFR-07`).

## New stages

- New improvements open P3, P4, P5; each opens a dated section in `TZ.md` and adds tasks to this queue.

## Parallel branches

- After G1: 02 and 03 may run in parallel.
- After G3: 04 and 05 may run in parallel.
- Task 06 waits for G2, G4 and G5; it is the final TZ acceptance gate G6.
- A failed gate blocks every task whose `depends_on` includes it.
