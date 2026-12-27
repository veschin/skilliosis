---
name: rdd
description: "Use FIRST for every task request - build, fix, set up, configure, migrate, refactor, research, choose or compare tools - and for planning, TZ, mocks or \"прогрил меня\". Before any other tool call, show the owner the result card: a picture, diff or code of the desired result, with what changes and what does not; the owner does not read text or open files."
---

HARD GATE: the owner is a living person with a very limited attention budget. The owner does not read the model's text, does not open the agent's files and does not see the agent work. The only way to convey a result is a picture in the chat. A path to an agent-made file is not a show. The one exception is an artifact the owner brought. The model must make the owner understand the result at one glance and must understand the owner's words unambiguously.

Tracker: `~/.omp/agent/managed-skills/rdd/scripts/todo.py`. Tests: `~/.omp/agent/managed-skills/rdd/scripts/test_todo.py`.

## Current state

Structure follows the write-a-skill template. The core procedure lives here; long blocks live in `~/.omp/agent/managed-skills/rdd/reference.md`; domain pitfalls in `packs/`; grilling in `grill-me.md`; artifact formats in `docs/contracts/rdd-artifacts.md`. The workspace files in this folder (`TZ.md`, `TODO.md`, `tasks/`, `scenarios/`, `card.json`, `ledger.jsonl`) are the skill's own working example.

## 0. Result card, agreement, done

- **Result card, once per task, by the template; first visible output, nothing before it:**
  1. Picture of the result. Small change (endpoint, config, fix): input/output JSON, the diff, ideal tests with bad paths first. Large development: one screen - scheme or render, the tree of MVPs and PoCs, up to 5 scenarios and 5 constraints; built from the request, environment studied after agreement.
  2. What changes and what stays.
  3. Large development: split into PoCs and MVPs; a PoC retires one risk, an MVP is usable on its own.
  4. Risk, check, assumptions - one line each.
  5. One question with a recommended answer, only when a wrong assumption would devalue the result and the agent cannot find the answer itself after agreement; otherwise record the assumption and continue.
- **Before the card:** this skill and read-only evidence strictly needed for the picture (norm 3 calls, limit 5); unknowns become assumptions. No edits, runs, other skills or domain packs before the card. Write the card straight into the reply. A picture is anything visible in chat without opening a file: diff, JSON, code, table, tree, scheme, render. Never render an image file for a non-visual subject.
- **Agreement, exactly once.** A question ends the turn; a card without a question is never the last content of a turn - the first working call follows in the same turn. Pin the approved card (`card.json`: file, revision, source turn). A rejected card and its derivatives are never a reference.
- **Owner remarks during work** are claims against the card: each becomes a task and reopens affected checks; they do not reopen the result discussion unless the owner explicitly commands it.
- **Done means audited:** after the last task verify every scenario, constraint and tree node of the card against the real result; reopen every discrepancy. Until then report "N of M tasks, audit not started", never "done".
- **Acceptance sheet and report:** one picture per element of the card, then at most 15 lines about the subject.
- **Forms:** interface - render at target size on the real background; change - diff of input/output JSON or code; structure/tasks - tree; flow - scheme; data - table; tests - code in chat. One picture, one thought, one screen; cover failure, interruption and recovery. A mock, a dry run, a real run and owner acceptance are four different observations.

## 1. TZ, TODO, tasks and scenarios

- `TZ.md`: purpose, architecture, `- FR-NN.` and `- NFR-NN.` requirements, constraints, use cases, epics, acceptance, priority, contracts. No tasks, stories, checklists or evidence. New stages append dated sections; old text is never rewritten.
- `TODO.md`: index only - status box, ID, title, task file, dependencies/gates, scenario file, bad-path summary. No Gherkin, no task details.
- `tasks/NN-slug.md`: frontmatter `id`, `title`, `priority`, `status`, `depends_on`, `gate_out`, `tz`, `scenarios`, `contracts`, `files` (optional `verify:`); body Outcome, Subtasks (bad paths before happy paths; each bad path names the error outcome and invariant), Exit gate, Verification evidence (`Evidence: command | observed result | limits`). Never put a task in `TZ.md`.
- `scenarios/*.feature`: Gherkin 3; tags `@bad`/`@happy` and `@P0`/`@P1`; bad paths first, each with an `invariant:` line. A bad-path test must fail against a wrong or missing implementation before the fix passes it. A scenario that reveals a new requirement updates `TZ.md` before code and reopens affected checks. Freeze formats in `docs/contracts/`; open questions go to `questions.md` and travel in a batch.
- **Triage:** simple (1 result, 1 task, 1 module, no new contract), medium (1 evaluable result, 2-N tasks, closing gate), epic (2+ stages, 2+ owners, cross-system contract or PoC risk). An epic compiles only leaf tasks. Show the owner the top-level plan before Task 1: stages -> tasks -> subtasks, gates, and the working MVP of each stage. A stage ends with a working MVP and its end-to-end check, not a component list.
- **Priority P0 -> P1 -> P2:** P0 is the shortest path to a usable result. P1/P2 stay frozen; new ideas open P3, P4, P5 with dated TZ sections and TODO rows. Gates are explicit: a closed gate prevents start, a failed gate blocks all descendants. Parallel work only on disjoint files; one task, one branch, one writer. Blocked task: name missing input, attempted check, resolver; move to independent next work.

## 2. Ten-step task pipeline

An empty session starts from `00_index.md`, `TZ.md`, `TODO.md`: `todo.py validate`, `status`, `next`; then one open-gate task, a branch, one writer. Every task runs all ten steps in order; a skipped step is a defect. On any contradiction return to the earliest affected step and redo it.

1. **Analysis:** read TZ, contracts, scenarios, `info/`, dependencies, risks; grow failure scenarios (error + invariant); trace every requirement to a scenario; a new requirement goes to `TZ.md`; consult MA or a domain pack.
2. **Design:** full architectural work - process audit, simplification, the architect questions (Section 3), keep/fix/remove list, API, data, budgets, failure points; contracts cover every scenario. No code before the design is accepted.
3. **Improvement x5:** five passes over the design, each removing one superfluous element or repairing one flaw; re-read MA golden cards on each pass.
4. **TDD:** tests from scenarios, bad paths first; prove each bad-path test fails against missing or wrong code before fixing.
5. **Improvement:** rework tests and design from what TDD exposed.
6. **Implementation:** the smallest code that passes the tests; no code without a failing test.
7. **Improvement:** delete what the implementation proved unnecessary; run unit, integration, end-to-end checks, budgets, isolation, invariants; re-check keep/fix/remove.
8. **Code review:** another session or agent audits the six zero-trust points (Section 3); verdict `accept` or numbered `reject`; the author never approves own work.
9. **Improvement and clean passes:** apply review findings; on reject return to the step named. Re-read task, TZ, contracts, scenarios; run every check; record two distinct consecutive clean passes after the last change (`pass ID "clean: ..."`). On the 5th pass without a clean result mark blocked and do not merge.
10. **Commit:** merge `--no-ff` into main, run stage end-to-end checks on main, mark done with Evidence via `todo.py done`; recheck stale branches before merge.

## 3. Gates: architecture, zero trust, retrospective, automation

- **Architecture and overengineering gate** (runs after the card and before any code edit, for every task that adds or changes a component, endpoint, recipe, sync, runner or deploy path). Answer first from TZ, scenarios and MA: Is it needed? Why? What tasks and needs does it serve? Can it be simpler - what is deleted or reused? Does it cover every need and nothing extra? What changes and stays? Then the eight checks in `reference.md` (BP-05).
- **MA** (when an MA skill is installed, e.g. `skill://metacognitive-autonomy`): check its `SKILL.md` once after the card and at Analysis, Design and every improvement pass. Use `instances` and `candidates` to grow failure scenarios, pick the simplest solution and verify its checks. Skip the MA interview; never claim a card matched unless `instances` lists it. MA absent, non-zero exit or no usable card: continue silently; a missing MA never blocks.
- **Zero trust:** every file has a TZ/task reason, a runnable verification command with observed output, and a live link into the real product entrypoint and tracker. Fix the whole class of a defect, not one line. Never fabricate metrics. The Step 8 reviewer answers all six points in `reference.md` (BP-07): live link, real oracle, honest perf, 100% requirements and bad paths, truth sync, whole-class sweep.
- **RETRO and WAVE-EXIT:** retrospective every two completed tasks and at each stage boundary - evaluate against the card, TZ, scenarios, gates; fix every flaw; profile changed paths; reopen affected steps; open findings block the next task. A stage boundary has a blocking WAVE-EXIT acceptance task with exact commands and thresholds.
- **Automation and ledger:** 90% deterministic core, 10% LLM; the tracker owns state and verdicts, an LLM statement never opens a gate. `card.json` mirrors the pinned card; `ledger.jsonl` is append-only. Tracker (`~/.omp/agent/managed-skills/rdd/scripts/todo.py`, `--root DIR`): `validate`, `status`, `next`, `audit-links`, `start`, `block`, `pass`, `review`, `done`, `reopen`, `selfcheck REPORT`; `--dry-run` previews state changes. Exit 0 valid, 1 stale, 2 invalid. `done` needs two clean passes, accepted review and evidence; validator rules are in `reference.md` (BP-09).

## 4. Migration (rdd-migrate)

`rdd-migrate` is the same card -> agreement -> TZ -> TODO -> audit loop on an existing product. It starts with a migration card and a read-only audit, not with code.

- Step 0 - migration card: target result, boundary, PoC/MVP, risks, assumptions, one question; pin at agreement.
- Step 1 - freeze and inventory: archive or tag current state; stop new features; inventory code, build, tests, probes, CI, deploy, docs, tickets; separate claimed done from observed; keep a rollback point.
- Step 2 - TZ audit or reconstruction (loop): audit existing TZ as a draft or reconstruct from archives, code, tests, probes and owner answers; mark hypotheses; fix the defects; gate: `TZ.md` pinned, zero blocking defect, open questions batched.
- Step 3 - function audit (loop) until convergence: map every function to a requirement, scenario or gap; every requirement to a function or gap; every probe/test to a scenario; record observed behavior, status and disposition with evidence; existing probes and tests are behavior contracts. Gate: zero unknown, zero orphan, zero contradiction, owner confirms the map. Do not build TODO or change product behavior while any unknown, orphan or contradiction remains; the audit may add probes, not fixes.
- Step 4 - pin TZ and build ideal TODO: freeze converged TZ; leaf tasks only; bad and good Gherkin, dependencies, gates, evidence; P0 reaches the first usable MVP.
- Step 5 - compliance loop: matrix requirement -> task -> implementation -> evidence; close implemented behavior with evidence; every gap opens a task or blocker; rerun until zero mandatory gaps and `validate` exits 0.
- Step 6 - execute and close: the ten-step pipeline, two clean passes, independent review, `--no-ff` merge, stage checks, evidence, ledger; final audit against card, TZ, scenarios, constraints; release only after a clean audit.

Part A (adoption and recovery: five-point process and anti-theater audit) is in `reference.md` (BP-03). World-first planning and the frozen judge (`reference.md`, BP-02) are mandatory for medium and epic projects; the external-model fleet recipe is `reference.md` (BP-10).

## 5. Companion guides

- **Grilling** ("прогрил меня"): read `~/.omp/agent/managed-skills/rdd/grill-me.md`; one question at a time with a recommendation; no building during the interview.
- **Domain packs:** after the card, when the TODO is drafted, name the dominant kind from `~/.omp/agent/managed-skills/rdd/packs/README.md` and read only `packs/<kind>.md`; audit tasks against its pitfalls.
- **Harness mapping:** OMP - `task` for the independent reviewer, `ask` for the single question, `todo` tool mirrors stages (files stay the source of truth); Antigravity - `invoke_subagent`, `ask_question`, `update_steps`. References: `skill://systems-analyst` for FR/NFR and EARS, `skill://gherkin` for scenarios.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Text about the result instead of the result | prose replaces the artifact | Replace the prose with the picture, diff or code |
| A path to an agent-made file offered as the report | a file path is not a show | Put the picture or the excerpt in the chat |
| An image file rendered for a non-visual subject | form does not follow content | Use the in-chat form: diff, JSON, code, table, tree or scheme |
| Three minutes pass without the card | over-reading before the show | Stop reading and drafting; show the card on what is at hand, the rest as assumptions |
| Five read calls spent before the card | budget ignored | Show the card at once |
| The environment probed before a large card | environment studied too early | Not needed: the card comes from the request, the environment is studied after agreement |
| Other skills or packs read before the card | triggers fired too early | Not allowed before the card; they come after agreement |
| The turn ends on a card without a question | turn ended early | Continue in the same turn: the first working call comes right after the card |
| Tasks closed without the audit | done claimed early | Run the full comparison with the card; reopen each discrepancy |
| A task skips a pipeline step | step order ignored | Run all ten steps in order; return to the skipped step and redo it |
| A finding does not reopen earlier steps | local fix only | Return to the earliest affected step and redo its checks |
| Migration starts with code or old statuses | adopted repo trusted | Audit or reconstruct TZ first; old statuses are not evidence |
| Task state lives only in chat or a status word | state not written | Write evidence, pass log, and ledger; validation owns the state |
| Overengineering beyond the request | design not minimal | Delete superfluous abstractions; the minimum design meets every requirement |

More failure modes: `reference.md` (extended catalog) and `scenarios/rdd-failure-modes.feature`.

## Session mistakes

- Agents answered a request to show the result with a text brief, then a table, then a path to a file. The card is now the first reply.
- Thinking level, not the template, sets the delay of a large card. One run ended the turn on a card that announced work; the card is now never the last content of a turn without a question.
- An agent reported tasks closed without an audit, and the owner rejected the whole result. Done now requires the audit.
- An agent stopped on "waiting for your three decisions" and, without an answer, opened the next story while the first was unfinished. Questions are batched; blocked work moves to the next task of the same story.
- A requested scheme came as ten SVGs and was rejected as noise. One picture, one thought, one screen. A test shown as an SVG was rejected; the same test as code in the chat was accepted.
- A phase plan postponed hard interactions until after infrastructure. Derive critical probes from the result before fixing the build order.
- Requirements and tasks lived in one file. Keep TZ for requirements, TODO for the index, task files for work, scenarios for Gherkin.
- A project used atomic tasks and green mock tests to hide bad architecture: per-file network loops, content hashing, duplicate reads, dead flags, test-only helpers, fixture markers as the product data path. The architecture gate now runs before any implementation.
- MA was tagged by hand in repeated sessions; flaws accumulated and changed paths were never profiled. MA now runs automatically, and a retrospective is mandatory every two tasks and at every stage boundary.

## Scripts

| Script | Purpose |
|---|---|
| `~/.omp/agent/managed-skills/rdd/scripts/todo.py` | Tracker and validator for TZ, TODO, task files, scenarios, card and ledger. Python 3.10+, stdlib only. `--help` lists commands. |
| `~/.omp/agent/managed-skills/rdd/scripts/test_todo.py` | Planted bad-artifact tests for every validator rule. Stdlib unittest. |

Self-check before yielding: the card was the first visible output and showed the result with what changes and what does not; the owner agreed once; triage, stages and the top-level plan ran; every task ran the ten steps with returns and has scenarios, accept/fail, and a card element; retrospectives ran every two tasks and at stage boundaries; two clean passes and review precede done; the audit ran; the report opens with a picture.
