---
name: rdd
description: "Use FIRST for every task request - build, fix, set up, configure, migrate, refactor, research, choose or compare tools - and for planning, TZ, mocks or \"прогрил меня\". Before any other tool call, show the owner the result card: a picture, diff or code of the desired result, with what changes and what does not; the owner does not read text or open files."
---

HARD GATE: the owner is a living person with a very limited attention budget. The owner does not read the model's text, does not open the agent's files and does not see the agent work. The only way to convey a result is a picture in the chat. A path to an agent-made file is not a show. The one exception is an artifact the owner brought. The model must make the owner understand the result at one glance and must understand the owner's words unambiguously.

## Current state

The skill ships `00_index.md`, `TZ.md`, `TODO.md`, `tasks/`, `scenarios/`, `docs/contracts/`, `docs/audit.md`, `card.json`, `ledger.jsonl`, `grill-me.md`, `packs/README.md` with sixteen `packs/<kind>.md` files, and the scripts `todo.py` and `test_todo.py`. The result card is agreed exactly once; done requires an audit. Task triage, stages and exits, the owner-visible top-level plan, working MVP per stage, the ten-step task pipeline with returns, architectural design questions, automatic MA, retrospective, architecture gate, migration and ledger rules are mandatory. The workspace is `TZ.md` = requirements, `TODO.md` = stage/task index, `tasks/NN-slug.md` = task files, `scenarios/*.feature` = Gherkin, `docs/contracts/` = frozen formats. New stages P3+ append dated TZ sections.

## Workflow

0. Result card, once per task, by the template. The card is the first visible output; nothing is shown before it.
   1. Picture of the result.
      - Small change (an endpoint, a config, a fix): input and output JSON, the diff, the ideal tests at once with bad paths first.
      - Large development: one screen - a scheme or a render, the tree of MVPs and PoCs, up to five scenarios and up to five constraints. The large card is built from the request; the environment is studied after agreement.
   2. What changes and what stays.
   3. For large development: the split into PoCs and MVPs. A PoC retires one risk; an MVP is usable on its own.
   4. Risk, check and assumptions, one line each.
   5. One question with your own answer proposed, only when a wrong assumption would devalue the result and the agent cannot find the answer itself after agreement. Otherwise record the assumption in the card and continue.

   Before the card: this skill and the read-only evidence of the subject that the picture needs (norm three calls, limit five). What is unknown before the card is not investigated: it becomes an assumption in the card. Before the card there are no edits, no runs, no other skills and no domain packs. Do not weigh variants or look for a perfect form: the first card built on the template goes to agreement, and the owner corrects it. The card is written straight into the reply, with no draft in the reasoning. A picture is anything the owner sees in the chat without opening a file: diff, JSON, code, table, tree, scheme, render. Never render an image file for a non-visual subject.
1. Agreement, exactly once. A question ends the turn. A card without a question is never the last content of a turn: the first working tool call follows it immediately in the same turn. Pin the approved card: file, revision, source turn. A rejected card and its derivatives are never a reference.
2. TODO from the card. Triage first: simple, medium, or epic (see Task plan). An epic is only the compilation of simple and medium tasks. Show the owner the top-level plan of an epic before the first task: stages -> tasks -> subtasks, gates and the working MVP of each stage. Every task names the card element it serves (`Basis:`), is one independently useful result, lives in `tasks/NN-slug.md`, and is indexed in `TODO.md`. Work in order, one task at a time. Questions raised on the way are batched and handed over with the result; they never stop the work. Routine choices are yours and are recorded as assumptions.
3. Owner remarks during work are claims against the card: each becomes a task and reopens the affected checks. They do not reopen the discussion of the result; only the owner's explicit command does.
4. Done means audited. After the last task, run every scenario, constraint and tree node of the card against the real result. Reopen and redo each discrepancy. Until then report "N of M tasks, audit not started", never "done".
5. Acceptance sheet and report. One picture per element of the card, then at most fifteen lines about the subject: no process text, no restated card, no path-only reference.

## Forms

| Content | Form |
|---|---|
| Interface | Render at target size on the real background |
| Change to an existing object | Diff of input/output JSON or code |
| Composition, structure, tasks | Tree |
| Flow, sequence, dependencies | Scheme |
| Data, comparison | Table or infographic |
| Tests, code | Code in the chat |

- One picture carries one thought and fits one screen. No text before the picture; the first text line after it is the result.
- Inline SVG for a sketch, a local image for material fidelity. Use real local samples for texture, scale and fit; label stand-ins. Never assume missing assets exist.
- Visual work: show the smallest decisive slice first - one control at real size, one transition, a few frames. Test excess by subtraction at equal scale: remove an ornament and ask what becomes harder to recognize or operate.
- Cover failure, interruption and recovery, not only the happy path.
- A mock, a dry run, a real run and owner acceptance are four different observations. A preview is not a PoC, acceptance or a shipped MVP.

## TZ, TODO and task files

- One `TZ.md` per product holds purpose, architecture, FR/NFR, constraints, use cases, epics, acceptance, priority and fixed contracts. It holds no tasks, stories, checklists or evidence. New stages append a dated section; old requirement text is not rewritten.
- `TODO.md` is the index of stages and tasks: status box, ID, title, task file, dependencies/gates, scenario file and bad-path summary. It holds no Gherkin and no task details.
- Every task is a separate file `tasks/NN-slug.md` with frontmatter (`id`, `title`, `priority`, `status`, `depends_on`, `gate_out`, `tz`, `scenarios`, `contracts`, `files`) and sections Outcome, Subtasks, Exit gate, Verification evidence. Never put a task in `TZ.md`.
- Every subtask has bad-path and happy-path scenarios; bad paths come first and name the error outcome and invariant. Gherkin lives in `scenarios/*.feature`.
- Requirements: unique `- FR-01. ...` and `- NFR-01. ...` lines or NFR table rows. Task `tz` references requirement IDs and sections.
- Close a task only with observed `Evidence: command or procedure | observed result | limits` in its Verification evidence section.
- Blocked task: missing input, attempted check, who can resolve it, independent next work.
- `skill://systems-analyst` for FR/NFR and EARS; `skill://gherkin` for scenarios when requested.

## Task plan

- Triage before planning: **simple** (one useful result, one task, one module, no new contract), **medium** (one evaluable result, 2-N tasks with dependencies and a closing gate), **epic** (two or more stages, two or more owners, cross-system contract or a PoC risk). The class follows facts; a manual override is recorded as a decision.
- Show the owner the top-level plan before the first task: stages -> tasks -> subtasks, dependencies, gates and the working MVP of each stage. An epic is always sliced into stages this way; work starts only after the plan is shown.
- An epic has no work of its own: only leaf tasks from simple and medium tasks. A validator rejects an epic without leaf tasks, cycles, or uncovered requirements.
- A stage is not a list of components: completion of a stage yields a working MVP, named by its Demonstration and the end-to-end check of the whole product of the stage. A phase, tool, or infrastructure increment is not a result.
- Every stage splits into tasks; every task splits into subtasks. A subtask is one verifiable step with bad then happy scenarios.
- Stages follow P0 -> P1 -> P2. P0 is the shortest path to the first usable result. Do not start P1 until every P0 task is accepted, the stage end-to-end check passes, and budgets and limits are measured. P1/P2 stay frozen; a new idea is a task, not a mid-stage interruption.
- New improvements open P3, P4, P5: append a dated section to `TZ.md`, add index rows to `TODO.md`, and create task files under `tasks/`.
- Dependencies and gates (`depends_on`, `gate_out`) are explicit. A task with a closed gate is not started; a failed gate blocks all descendants. Parallel work only when files are disjoint; one task - one branch, one writer; no worktrees.
- A task is one independently useful result in `tasks/NN-slug.md`; frontmatter fields `id`, `title`, `priority`, `status`, `depends_on`, `gate_out`, `tz`, `scenarios`, `contracts`, `files`; body Outcome, Subtasks with bad and happy paths, Exit gate, Verification evidence. `TODO.md` references it; never put the task body in `TZ.md`.
- Scenarios come first: Gherkin; bad paths before happy paths; each bad path names its error code and the invariant it must preserve. A bad-path test must fail against a wrong implementation before the fix passes it. A scenario that reveals a new requirement updates `TZ.md` before code and reopens affected checks.
- Task quality bar: answers every question in the file; references TZ IDs and scenario names; describes behavior and result, not process or file names; no open questions; an empty session can execute it without re-scoping. Bad-path conditions are P0: no side result compensates for a missing core interaction.
- Subtask priority is explicit. "All P0 done" means the whole product works end to end, not that code for each module compiles.
- Open questions live in one file and travel in a batch with the result. Scenarios blocked on an owner answer are marked `proposal` and stay out of gates; after the answer update TZ and contracts, remove the mark, reopen affected tasks.

## Task pipeline

- Empty-session loop: read `00_index.md` and `TZ.md` at the workspace root; run tracker `validate`, `status`, `next`; take one task; create a branch; one writer. The tracker never returns a task whose gate is closed.
- Every task runs all ten steps in order; a skipped step is a defect. From any step return to the earliest affected step and redo it; a return is mandatory whenever a fact, a test or a review contradicts the earlier work.
  1. **Analysis**: read TZ, contracts, scenarios, `info/`, dependencies and risks; grow the failure scenarios - every bad path names its error and invariant; trace every requirement to a scenario and send a new requirement to `TZ.md`; study the task via MA (`skill://ma`, automatic) or a domain pack.
  2. **Design**: full architectural work, not only contracts. Audit the processes, simplify everything, answer the architect questions from TZ, scenarios and MA golden cards: is this needed at all? if yes, why? what task and need does it serve? can it be simpler - what is deleted or reused? does it cover every need and nothing extra? what changes, what stays, and what are the data flow, budgets, failure points and limits? Then the optimal solution for minimum effort: keep/fix/remove list, API, data; the design gate produces contracts and covers every scenario. No implementation before the design is accepted.
  3. **Improvement x5**: five improvement passes over the design; each pass removes one superfluous element or repairs one flaw; re-read the MA golden checks on each pass; a design with an open finding is not accepted.
  4. **TDD**: tests from scenarios, bad paths first; every bad-path test fails against a wrong or missing implementation before the fix passes it.
  5. **Improvement**: rework tests and design from what the tests exposed.
  6. **Implementation**: the smallest code that passes the tests; no code without a failing test.
  7. **Improvement**: delete what the implementation proved unnecessary; run unit, integration, end-to-end checks, budgets, isolation and invariants; re-check keep/fix/remove.
  8. **Code review**: another session or agent reviews TZ, scenarios, bad paths, invariants, tests, evidence, budgets, isolation, and regressions; verdict is `accept` or a numbered `reject`; the author never approves own work.
  9. **Improvement**: apply the review findings and rerun affected checks; a reject returns to the step the finding names. Run clean passes from a clean state: re-read the task, TZ, contracts and scenarios, run every check, verify every scenario, invariant and forgotten item. Record two consecutive clean passes after the last change; continue while findings remain; on the 5th pass without a clean result mark blocked and do not merge.
  10. **Commit**: merge `--no-ff` into main, run the stage end-to-end checks on main, then mark the task done with Evidence. A stale branch is rechecked before merge.
- Design gates are real gates: task N+1 does not start before task N's gate is accepted. The gate is stored in the task state and checked by the tracker or validator.
- Budgets and limits are acceptance: record measured values, thresholds, and the command; a regression blocks the task.
- Task completion is N of M, audit not started until the final audit of the card, every scenario, constraint, and tree node.

## Retrospective

- Mandatory after every two completed tasks and at every stage boundary, before the next task starts or the stage closes.
- Steps: evaluate what was done against the card, TZ, scenarios and gates; list every flaw and fix it; optimize every inaccuracy; profile everything changed and record measurements; reopen the affected steps or tasks.
- A finding becomes a task or a reopened step; an open finding blocks the next task and the stage close. A retrospective without profiling of the changed paths does not close.
- Record the result in the task evidence and ledger; the next task starts only after the retrospective is clean.

## Migration (rdd-migrate)

- `rdd-migrate` is a subskill of rdd: the same card -> agreement -> TZ -> TODO -> audit loop applied to an existing product. It starts with a migration card and a read-only audit, not with code.
- Step 0 - migration card: target result, boundary (what changes, what stays, what is retired), PoC/MVP, risks, assumptions, one question. Pin it at owner agreement.
- Step 1 - freeze and inventory: archive or tag the current state; stop new features; inventory code, build, tests, probes, CI, deploy, docs, tickets; separate claimed done from observed; keep evidence and a rollback point.
- Step 2 - TZ audit or reconstruction (loop): if a TZ exists, audit it as a draft; if absent, reconstruct from archives, code, tests, probes and owner answers; mark every hypothesis. Typical defects: no observable goal or release boundary; feature list instead of result; no non-goals; no priorities or MVP; no FR/NFR, limits, constraints or contracts; no scenarios or bad paths; contradictions; hidden assumptions; architecture before requirements; order does not reach an evaluable MVP. Write `TZ.md`; re-audit after every change. Gate: TZ.md pinned, no blocking defect, open questions batched.
- Step 3 - function audit (loop) until convergence: map every function to a requirement, a scenario or a known gap; every requirement to a function or a known gap; every probe and test to a scenario. Record observed behavior, status (present, partial, missing, contradicts), owner disposition (keep, change, retire) and evidence. Existing probes and tests are behavior contracts: preserve them before changing code. Do not build TODO or change product behavior while any unknown, orphan or contradiction remains; the audit may add probes, not fixes. Gate: zero unknown, zero orphan, zero contradiction, owner confirms the map.
- Step 4 - pin TZ and build ideal TODO: freeze the converged TZ; build TODO only from it. Every mandatory requirement is covered by a leaf task; every task is one useful result with bad and good Gherkin scenarios, dependencies, gate and evidence; P0 stages lead to the first usable result; P1/P2 stay frozen.
- Step 5 - compliance loop: build the matrix requirement -> task -> implementation -> evidence; existing implemented behavior gets evidence and closes its task; every gap creates a task or a blocker; rerun until zero mandatory gaps and the validator exits 0.
- Step 6 - execute and close: normal task pipeline, two clean passes, independent review, no-ff merge, stage end-to-end checks, budgets, evidence, ledger. Final audit against the card, TZ, scenarios and constraints; every discrepancy creates a P0 task and repeats the audit. Release only after a clean audit; then retire the old system through its own gate and keep rollback and evidence.

## Automation and ledger

- 90% deterministic core, 10% LLM. The tracker, validator, and ledger own state and verdicts; the LLM proposes content (scenarios, design, code, review). An LLM statement never opens a gate.
- `card.json`: the result card is also machine-readable JSON with the same picture reference, result, changes and stays, PoC/MVP, risks, assumptions, and acceptance. The owner and the LLM read the same pinned card.
- Ledger: append-only JSONL or Markdown journal of the card pin (file, revision, turn), task transitions, pass results, review verdicts, evidence, open questions, and decisions. The tracker reads the ledger; no state lives only in chat.
- Validator rules: unique IDs, TZ/scenario/contract references exist, acyclic dependency graph, all gates closed for `next`, evidence format, at least two clean passes, accepted review, no open question, hard invariants, disjoint file ownership. Every rule has a planted bad-artifact test.
- `scripts/todo.py` validates `TZ.md` (FR/NFR only), `TODO.md` (stage/task index), `tasks/NN-slug.md`, `scenarios/*.feature`, gates, requirement coverage and evidence; state changes append to `ledger.jsonl`. Exit codes 0 valid, 2 invalid; 1 is reserved for a stale generated index.

## Tracker

```sh
tracker=~/.omp/agent/managed-skills/rdd/scripts/todo.py
python3 "$tracker" validate; python3 "$tracker" status; python3 "$tracker" next
```

- Workspace: `TZ.md`, `TODO.md`, `tasks/`, `scenarios/`, `docs/contracts/`. Start a session from `00_index.md`, `TZ.md` and `TODO.md` at the workspace root, never from chat. `--root DIR` selects another workspace.
- State changes: `start ID "worker, scope, next check"`, `block ID "missing input, attempted check, resolver"`, `done ID "command or procedure | observed result | limits"`, `reopen ID "reason"`. `done` needs an active task; it writes evidence into the task file and the transition into `ledger.jsonl`.
- Passes and review: `pass ID "clean: ..."` records a clean pass or a finding; `review ID "accept: ..."` or `reject: ...` records a reviewer verdict. A done task needs two consecutive clean passes and an accepted review after its last start or reopen.
- `selfcheck REPORT` rejects a report that opens with prose or claims done before the final audit task; otherwise it prints "N of M tasks, audit not started".
- `validate` checks: TZ holds only FR/NFR (no checkboxes, task definitions or evidence); TODO is a well-formed index without Gherkin and matches task files; task frontmatter, bad then happy paths, Basis and invariant-bearing bad paths, scenario and contract refs; Gherkin scenarios carry `@bad`/`@happy` and `@P0`/`@P1` tags, Given/When/Then, bad paths before happy paths, and an invariant on every bad path; every failure-mode row has a fix and a negative scenario; TZ IDs exist and cover all FR/NFR; dependency graph is acyclic and every gate exists; active and done tasks have open gates; done tasks have evidence; no orphan scenarios; `card.json` pin matches the ledger; the ledger matches task state; done tasks have two clean passes and an accepted review; active tasks own disjoint files; `questions.md` has no open questions.
- Exit 0 valid, 2 invalid; 1 is reserved for a stale generated index. State changes accept `--dry-run`.
- The script checks structure and state, not execution. Tracing the promised benefit to its source stays your job.

## MA

Mandatory and automatic: the owner never tags MA. MA returns golden dataset cards (steps and checks) that seed stories, tasks, failure scenarios and the design. Run it once after the result card and again at the Analysis step of every task; consult the matched golden cards at Design and on every improvement pass.

1. `DIR=$(mktemp -d)`. Write `$DIR/request.json`: `messages` with the owner's request verbatim, `scopes` quoting the part that names one result, `observations: []`, `ambiguities: []`. Shape: `~/.omp/agent/managed-skills/metacognitive-autonomy/templates/ma/request.json`.
2. `python3 ~/.omp/agent/managed-skills/metacognitive-autonomy/scripts/ma_request.py start --request "$DIR"`. Read `instances` (matched cards), `candidates` and `uncovered`.
3. Golden datasets are candidates only: use `instances` and `candidates` to grow failure scenarios at Analysis, choose the simplest solution at Design and verify its checks on every improvement pass. Skip the MA interview. Never claim a card matched unless `instances` lists it.
4. MA absent, non-zero exit, `judge.errors` or no usable card -> stop calling MA for that step and continue. A missing MA never blocks a task. Do not report it unless asked.

## Grilling

For "прогрил меня" or forks that block a sound design, read `~/.omp/agent/managed-skills/rdd/grill-me.md`: one question at a time with a recommendation, no building during the interview, answer from code and docs what you can.

## Domain packs

After the card, when the TODO is drafted: name the dominant kind with one reason (`packs/README.md`), read only `~/.omp/agent/managed-skills/rdd/packs/<kind>.md`, and criticize the tasks against its pitfalls.

## Failure modes

| Symptom | Fix |
|---|---|
| Text about the result instead of the result | Replace the prose with the picture, diff or code |
| A path to an agent-made file offered as the report | Put the picture or the excerpt in the chat |
| An image file rendered for a non-visual subject | Use the in-chat form: diff, JSON, code, table, tree or scheme |
| Three minutes pass without the card | Stop reading and drafting; show the card on what is at hand, the rest as assumptions |
| Five read calls spent before the card | Show the card at once |
| The environment probed before a large card | Not needed: the card comes from the request, the environment is studied after agreement |
| Other skills or packs read before the card | Not allowed before the card; they come after agreement |
| The card or a plan restated on a mid-work message | Report progress: N of M tasks, next task, picture of the finished element |
| A question about what the agent can find itself after agreement | Record the assumption in the card and continue |
| The turn ends on a card without a question | Continue in the same turn: the first working call comes right after the card |
| Work continues after a card with a question | End the turn; wait for the owner |
| Guesses stated as facts in the card | Mark them as assumptions inside the card |
| Stack chosen before the hard requirement | Return to the result; isolate the uncertain constraint |
| Only the happy path shown | Add failure, interruption and recovery |
| One green probe stands in for the product | Mark only what ran as proven; keep integrated checks open |
| A phase is sold as a product | Name who uses the result independently; regroup by that result |
| Preparation reported as delivery | Report only usable increments with evidence |
| Work stops on a decision the owner already delegated | Record the assumption and continue; hand the questions over with the result |
| An owner remark reopens the design | Add a claim task against the pinned card; do not redesign |
| Tasks closed without the audit | Run the full comparison with the card; reopen each discrepancy |
| A phase plan or component list sold as a result | Compile epics from leaf tasks; name the beneficiary and the end-to-end check |
| A complex epic starts without the top-level plan shown | Show stages, tasks, subtasks, gates and the MVP of each stage before the first task |
| A task or stage starts before TZ and scenarios | Audit or reconstruct TZ; write bad paths first |
| Tasks live in TZ or Gherkin lives in TODO | Move requirements to TZ, index to TODO, task body to tasks/, Gherkin to scenarios/ |
| Task references an unknown requirement or gate | Fix the reference or add the requirement/gate; validator exits 2 |
| A test written after the code and never red | Drive tests from scenarios; prove the bad path fails before the fix |
| A stage closes on module checks only | Run the stage end-to-end check; a stage ends with a working MVP |
| A stuck project is treated as partly good | Presume bad implementation; keep only what passes the new TZ and scenarios |
| Migration starts with code or old statuses | Audit or reconstruct TZ first; old statuses are not evidence |
| Probes or tests are deleted to make rework green | Treat behavior probes as contract; preserve or get owner decision, never weaken |
| Task state lives only in chat or a status word | Write evidence, pass log, and ledger; validation owns the state |
| Work resumes from chat | Move evidence and next prerequisites into the owning checklist |
| A task skips a pipeline step | Run all ten steps in order; return to the skipped step and redo it |
| A finding does not reopen earlier steps | Return to the earliest affected step and redo its checks |
| A design accepted after one improvement pass | Run five improvement passes; each removes one superfluous element or flaw |
| A design invented beyond the requirements | Cite TZ IDs and scenarios; unknown behavior goes to TZ before code |
| Overengineering beyond the request | Delete superfluous abstractions; the minimum design meets every requirement |
| A design reduced to contracts without a process audit | Audit the processes, simplify everything and answer the architect questions before contracts |
| An architect question left unanswered | Answer: needed? why? what task? simpler? covers every need?; cite TZ IDs and scenarios |
| MA golden datasets used only when the owner tags them | Run MA automatically at analysis and design; no owner tag is needed |
| A retrospective skipped after two tasks or at a stage boundary | Run the retrospective before the next task or the stage close |
| A retrospective records findings without fixes | Fix every flaw, optimize inaccuracies and reopen the affected steps or tasks |
| Profiling skipped for the changed paths | Profile everything changed and record before/after measurements in evidence |

## Session mistakes

- Agents answered a request to show the result with a text brief, then a table, then a path to a file. The card is now the first reply.
- Thinking level, not the template, sets the delay of a large card. One run ended the turn on a card that announced work; the card is now never the last content of a turn without a question.
- An agent reported tasks closed without an audit, and the owner rejected the whole result. Done now requires the audit.
- An agent stopped on "waiting for your three decisions" and, without an answer, opened the next story while the first was unfinished. Questions are batched; blocked work moves to the next task of the same story.
- A requested scheme came as ten SVGs in 25,000 characters and was rejected as noise. One picture, one thought, one screen.
- A test was shown as an SVG and rejected; the same test as code in the chat was accepted. Form follows content.
- A button sketch stacked lettering, art and several borders. Compare an actual-size reduction before proposing more controls.
- A phase plan postponed hard interactions until after infrastructure. Derive critical probes from the result before fixing the build order.
- Requirements and tasks lived in one file. Keep TZ for requirements, TODO for the index, task files for work, scenarios for Gherkin.
- A project used atomic tasks and green mock tests to hide bad architecture: repeated network loops, hashing instead of native change metadata, duplicate reads, dead flags, test-only helpers, and fixture markers as the product data path. The architecture gate now runs before any implementation.
- MA was tagged by hand in repeated sessions. MA now runs automatically at analysis and design; the golden dataset cards are consulted on every improvement pass.
- Flaws accumulated and changed paths were never profiled. A retrospective is now mandatory every two tasks and at every stage boundary.

## Architecture and overengineering gate

This gate is mandatory for every task that adds or changes a component, endpoint, recipe, sync, runner, or deploy path. It runs after the result card and before any code edit.

The gate starts with the architect questions answered from TZ, scenarios and MA golden cards: is it needed at all? if yes, why? what tasks and needs does it serve? can it be simpler - what is deleted or reused? does it cover every need and nothing extra? what changes, what stays? A design without answers is rejected and returns to Analysis or scenario growth.

1. Draw the data flow and sequence for the requested result, including every external call, its owner, count, batch shape, persisted state, and failure/retry boundary. Record a per-task request budget. Reject per-item loops when a Git identity, tree/compare, bulk read, or batch mutation exists.
2. Name the source of truth for versions and change detection. Prefer native system metadata (Git commit/tree, compare, ETag, updated_at) over downloading content to hash it. A hardcoded file list is not change detection.
3. Prove the real content path: the user-visible result must receive real source data (or an isolated workspace) and verification must exercise that path. Fixture markers, mock shortcuts, and test-only helpers never count as product behavior; keep them in test recipes or mocks and name them as such.
4. Produce a keep/fix/remove list before coding: dead flags, fields, helpers, shims, speculative abstractions, and duplicate reads are deleted or wired to real use. No unused product API survives because tests call it.
5. Write bad-path tests first from scenarios: count requests, assert no partial writes/mutations, assert the real content reaches the model, and prove each bad path fails against a wrong implementation before the fix. Test-green is not done: audit the owner-visible flow and call the architecture gate again.
6. Atomic task granularity is not an excuse to skip design. A task file that only lists files or checkboxes is incomplete. If an inherited task or contract encodes a weak design, stop that task, record the blocker, and revise the task/contract with the owner instead of implementing it literally.
7. Independent review must explicitly answer: where is the data flow, what is the request budget, why batch, what is deleted, and how do bad paths fail before the fix? An author never accepts their own branch; a re-audit reopens every affected task.
8. Minimum design rule: each runner implements the logic of its own task and controls its execution. Docs task: obtain the Git delta of changed files, describe those changes, publish only docs paths. Tests task: obtain only the changed-file delta, write tests for those files, verify and publish only test paths. A full-repository snapshot, broad prompt, or generic runner layer that does not serve the specific task is overengineering; use Git compare/tree metadata to narrow the input before generation.

## Scripts

| Script | Use |
|---|---|
| `~/.omp/agent/managed-skills/rdd/scripts/todo.py` | Tracker and validator for TZ, TODO, task files, scenarios, card and ledger. Python 3.10+, stdlib only. `--help` lists commands. |
| `~/.omp/agent/managed-skills/rdd/scripts/test_todo.py` | Planted bad-artifact tests for every validator rule. Stdlib unittest. |

Self-check before yielding: the card was the first visible output and showed the result with what changes and what does not; the owner agreed once; triage, stages and the top-level plan ran; every task ran the ten steps with returns and has scenarios, accept/fail, and a card element; retrospectives ran every two tasks and at stage boundaries; two clean passes and review precede done; the audit ran; the report opens with a picture.
