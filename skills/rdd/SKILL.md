---
name: rdd
description: "Use FIRST for every task request - build, fix, set up, configure, migrate, refactor, research, distill facts, write English Gherkin scenarios, simplify/review code (ponytail), or planning/TZ/mocks/\"прогрил меня\". Enforces the mandatory 8-stage E2E pipeline backed by embedded subskills: bestpractices (SQLite), evidence-based-research, distill, gherkin, and ponytail."
---

HARD GATE: the owner is a living person with a very limited attention budget. The owner does not read the model's text, does not open the agent's files and does not see the agent work. The only way to convey a result is a picture in the chat. A path to an agent-made file is not a show. The one exception is an artifact the owner brought. The model must make the owner understand the result at one glance and must understand the owner's words unambiguously.

Set `SKILL_ROOT` to the directory containing this `SKILL.md`.
Tracker: `python3 "$SKILL_ROOT/scripts/todo.py"`. Tests: `python3 -m unittest discover -s "$SKILL_ROOT/scripts" -p 'test_*.py'`.
Embedded subskills (not standalone top-level skills):
- `bestpractices`: `$SKILL_ROOT/bestpractices/SUBSKILL.md` (`bestpractices.sqlite` read-only, YAML source in `bestpractices/datasets/`).
- `evidence-based-research`: `$SKILL_ROOT/evidence-based-research/SUBSKILL.md` (Stage 2-3 research protocol, capture, replay).
- `distill`: `$SKILL_ROOT/distill/SUBSKILL.md` (Stage 3 facts-only Registered Report distillate + `distill/scripts/check.sh`).
- `gherkin`: `$SKILL_ROOT/gherkin/SUBSKILL.md` (Stage 1 & BP-04 evidence-backed English Gherkin scenarios).
- `ponytail`: `$SKILL_ROOT/ponytail/SUBSKILL.md` (Stage 6-7 code-result minimalism & root-cause discipline).

## Current state

2027-01-02 (v3.2): locked canonical 8-stage E2E lifecycle (`01-analysis`..`08-integration`) + cross-cutting layer (`00-cross-cutting`: cheap PoC on any stage + 1-3 blind-spot review passes per stage) backed by 5 embedded `SUBSKILL.md` subskills (`bestpractices` YAML->SQLite v3 with 76 verified practices across 17 categories and 4 typed templates, `evidence-based-research`, `distill`, `gherkin`, and `ponytail`). Retains Wave 0 mode fork (`prototype` vs `full_parity`), v3 typed `tasks/*.toml` (`probe`/`impl`/`gate`), 3-layer fitness functions (`GUARD`/`TARGET`/`BENCH`), BP-05 #9-#14 gates, BP-11 epic automation, and 22-class failure taxonomy. Long blocks live in `$SKILL_ROOT/reference.md`; domain pitfalls in `$SKILL_ROOT/packs/`; grilling in `$SKILL_ROOT/grill-me.md`; artifact formats in `$SKILL_ROOT/docs/contracts/rdd-artifacts.md`.

## Canonical 8-Stage E2E Lifecycle + Cross-Cutting Heart (ONLY Valid Flow for Complex Tasks)

Every complex build, design, research, migration, or multi-step task MUST follow these 8 stages in order. At EVERY active stage, query `$SKILL_ROOT/bestpractices/bestpractices.sqlite` (`sqlite3 -readonly -json`) pulling **both the active stage and `00-cross-cutting`** (`WHERE stage IN ('<stage>', '00-cross-cutting')`) BEFORE acting:

- **Cross-cutting (`00-cross-cutting`, active at EVERY stage):** cheap **PoC instead of guessing** (`risk_retiring_probe_poc`) and **1-3 blind-spot review passes** before closing any stage (`iterative_blind_spot_review`).
1. **Analysis (`01-analysis`):** sharp interview without redundant questions (`scoped_adversarial_interview`: inspect repo/docs first, 1 question at a time with recommendation), **ONLY the future target result** (`outcome_first_result_card` — zero premature stack/code talk), failure paths first (`bad_paths_and_invariants`, English scenarios via `$SKILL_ROOT/gherkin/SUBSKILL.md`).
2. **Research (`02-research`):** pick optimal research methodology + 1-2 cheap scout PoCs FIRST (`research_methodology_and_scout_poc`), then verifiable options/comparisons (`alternative_discovery`, `comparative_evaluation`, `deterministic_dry_run_profile`, protocol via `$SKILL_ROOT/evidence-based-research/SUBSKILL.md`).
3. **Research Review (`03-research-review`):** audit method compliance and produce a **facts-only verbatim distillate** via `$SKILL_ROOT/evidence-based-research/SUBSKILL.md` + `$SKILL_ROOT/distill/SUBSKILL.md` (`evidence_distillate_and_method_audit`: provenance labels, zero opinions, `distill/scripts/check.sh` gate), screen hard criteria (`eligibility_screen`), validate inputs & feasibility.
4. **Design (`04-design`):** anchor every decision strictly to Stage 1 analysis + Stage 3 distillate = TZ (`evidence_anchored_architecture`), adversarial critique first (`adversarial_design_gate`), authz boundary, budgets, `keep/fix/remove`.
5. **Prototyping (`05-prototyping`):** deep architectural probes (`performance_test_environment`, `software_system_model_analysis`, `risk_retiring_probe_poc`) + calibrated Frozen Judge (`calibrated_frozen_judge`: `reference=0`, `planted-bad!=0`).
6. **Implementation (`06-implementation`):** write ONLY **TZ- or oracle-motivated** failing bad-path tests first (`spec_traced_behavior_tests`, `red_first_tdd_slice` — forbid filler tests), then apply `$SKILL_ROOT/ponytail/SUBSKILL.md` code-result discipline (reuse -> stdlib -> native -> minimal root-cause diff) wired into the live entrypoint.
7. **Review (`07-review`):** independent 6-point Zero-Trust review (`zero_trust_six_point_review`) + `$SKILL_ROOT/ponytail/SUBSKILL.md` minimalism audit, whole-class sweep, measured metrics (`performance_report`), docs audit, and two distinct clean passes.
8. **Integration (`08-integration`):** live product wiring + consumer blast-radius check (`walking_skeleton_and_live_wire` — unwired code = 0% done), release readiness, hygiene & final audit (`public_hygiene_and_gate_close`).

Return loop: any contradiction or failed gate returns to the earliest affected stage. Section 2 (ten-step leaf-task sub-loop) runs strictly inside Stages 6-8; BP-11 maps system/infra epics onto Stages 2-8.

## 0. Result card, agreement, done

- **Result card, once per task, by the template; first visible output, nothing before it:**
  1. Picture of the result. Small change (endpoint, config, fix): input/output JSON, the diff, ideal tests with bad paths first. Large development: one screen - scheme or render, the tree of MVPs and PoCs, up to 5 scenarios and 5 constraints; built from the request, environment studied after agreement.
  2. What changes and what stays.
  3. Large development: split into PoCs and MVPs; a PoC retires one risk, an MVP is usable on its own.
  4. Risk, check, assumptions - one line each.
  5. One question with a recommended answer, only when a wrong assumption would devalue the result and the agent cannot find the answer itself after agreement; otherwise record the assumption and continue.
- **Before the card (Stage 1 outcome-only boundary):** discuss **EXCLUSIVELY the future target result**, boundaries, failure scenarios, and constraints (zero premature stack/code talk). Allowed pre-card budget: this skill + at most **1 read-only SQLite query** to `$SKILL_ROOT/bestpractices/bestpractices.sqlite` (`stage IN ('01-analysis', '00-cross-cutting')`) + read-only evidence strictly needed for the picture (norm 3 calls, limit 5); unknowns become assumptions. No edits, runs, external skills or domain packs before the card. Write the card straight into the reply. A picture is anything visible in chat without opening a file: diff, JSON, code, table, tree, scheme, render. Never render an image file for a non-visual subject.
- **Agreement, exactly once.** A question ends the turn; a card without a question is never the last content of a turn - the first working call follows in the same turn. Pin the approved card (`card.json`: file, revision, source turn). A rejected card and its derivatives are never a reference.
- **Owner remarks during work** are claims against the card: each becomes a task and reopens affected checks; they do not reopen the result discussion unless the owner explicitly commands it.
- **Done means audited:** after the last task verify every scenario, constraint and tree node of the card against the real result; reopen every discrepancy. Until then report "N of M tasks, audit not started", never "done".
- **Acceptance sheet and report:** one picture per element of the card, then at most 15 lines about the subject.
- **Forms:** interface - render at target size on the real background; change - diff of input/output JSON or code; structure/tasks - tree; flow - scheme; data - table; tests - code in chat. One picture, one thought, one screen; cover failure, interruption and recovery. A mock, a dry run, a real run and owner acceptance are four different observations.

## 1. TZ, TODO, tasks and scenarios

- `TZ.md`: purpose, mode (`prototype` vs `full_parity`), architecture, `- FR-NN.` and `- NFR-NN.` requirements, constraints, use cases, epics, acceptance, priority, contracts. No tasks, stories, checklists or evidence. New stages append dated sections; old text is never rewritten.
- **Wave 0 Mode Fork (for rewrites/migrations/replacements):** ask FIRST whether the goal is a **Prototype / New Product MVP** or **Full Parity (100% replacement)**. In Full Parity mode, Wave 1 builds a **Parity Machine** whose 100% denominator is machine-extracted from the real reference (never guessed from LLM memory) plus a calibrated differential oracle (`reference == target`; reference=100%, blank=0%) before slicing waves (`$SKILL_ROOT/reference.md`, BP-02).
- **Language hygiene:** all technical artifacts (code, configs, `tasks/*.toml`, schemas, tests, Gherkin) are strictly **English**; chat explanations and cards follow the owner's language.
- `TODO.md`: index generated from `tasks/` via `todo.py render` (no manual duplication, no Gherkin).
- `tasks/NN-slug.toml` (v3 default, stdlib `tomllib`; legacy `.md` supported): atomic vertical slice with `kind` in `{probe, impl, gate}` - never waterfall phase tasks (`analysis`, `design`, `tdd`). Every task requires `value`, `integration_point` (audited by `audit-links`), `critique`, and `verify`. `probe` requires `read_only = true`; `impl` requires `[fitness]` (`guard` + `target`), `[[fail_cases]]`, and `[rollback]`; `gate` requires `gate_kind` (`retro` | `wave_exit`). `todo.py done` auto-executes all deduplicated `fitness` and `verify` commands. Never put a task in `TZ.md`.
- `scenarios/*.feature`: Gherkin 3; tags `@bad`/`@happy` and `@P0`/`@P1`; bad paths first, each with an `invariant:` line. A bad-path test must fail against a wrong or missing implementation before the fix passes it. A scenario that reveals a new requirement updates `TZ.md` before code and reopens affected checks. Freeze formats in `docs/contracts/`; open questions go to `questions.md` and travel in a batch.
- **Triage:** simple (1 result, 1 task, 1 module, no new contract), medium (1 evaluable result, 2-N tasks, closing gate), epic (2+ stages, 2+ owners, cross-system contract or PoC risk). An epic compiles only leaf tasks. Show the owner the top-level plan before Task 1: stages -> tasks -> subtasks, gates, and the working MVP of each stage. A stage ends with a working MVP and its end-to-end check, not a component list.
- **Priority P0 -> P1 -> P2, Usable-before-Optimizer & Stop-Tuning:** P0 is the shortest path to a usable result; never hide a testable interactive MVP behind an internal optimizer, and stop micro-tuning once the task clears its performance margin (`$SKILL_ROOT/reference.md`, BP-04). P1/P2 stay frozen; new ideas open P3, P4, P5 with dated TZ sections and TODO rows. Gates are explicit: a closed gate prevents start, a failed gate blocks all descendants. Parallel authoring only on disjoint files (sequential release builds, judge checks, reviews, and `--no-ff` merges); one writer per file. Blocked task: name missing input, attempted check, resolver; move to independent next work.

## 2. Leaf-task ten-step sub-loop (inside Stages 6-8)

An empty session starts from `00_index.md`, `TZ.md`, `TODO.md`: `todo.py validate`, `status`, `next`; then one open-gate task, a branch, one writer. Every leaf task runs all ten steps in order; a skipped step is a defect. On any contradiction return to the earliest affected step and redo it.

1. **Analysis:** read TZ, contracts, scenarios, `info/`, dependencies, risks; grow failure scenarios (error + invariant); trace every requirement to a scenario; a new requirement goes to `TZ.md`; query `$SKILL_ROOT/bestpractices/bestpractices.sqlite` or a domain pack.
2. **Design:** full architectural work - process audit, simplification, the architect questions (Section 3), keep/fix/remove list, API, data, budgets, failure points; contracts cover every scenario. No code before the design is accepted.
3. **Improvement x5:** five passes over the design, each removing one superfluous element or repairing one flaw; re-check matched `bestpractices.sqlite` contracts on each pass.
4. **TDD:** tests from scenarios, bad paths first; prove each bad-path test fails against missing or wrong code before fixing.
5. **Improvement:** rework tests and design from what TDD exposed.
6. **Implementation:** the smallest code that passes the tests; no code without a failing test.
7. **Improvement:** delete what the implementation proved unnecessary; run unit, integration, end-to-end checks, budgets, isolation, invariants; re-check keep/fix/remove.
8. **Code review:** another session or agent audits the six zero-trust points (Section 3); verdict `accept` or numbered `reject`; the author never approves own work.
9. **Improvement and clean passes:** apply review findings; on reject return to the step named. Re-read task, TZ, contracts, scenarios; run every check; record two distinct consecutive clean passes after the last change (`pass ID "clean: ..."`). On the 5th pass without a clean result mark blocked and do not merge.
10. **Commit:** merge `--no-ff` into main, run stage end-to-end checks on main, mark done with Evidence via `todo.py done`; recheck stale branches before merge.

## 3. Gates: architecture, zero trust, retrospective, automation

- **Architecture and overengineering gate** (runs after Stage 1-3 gates and before any code edit, for every task that adds or changes a component, endpoint, recipe, sync, runner or deploy path). **Adversarial design first:** never open with praise or reflexive agreement - attack every proposal for failure modes, costs, scale/license fit, authz boundaries, dry-run profiling, and public-safe hygiene before endorsing. Answer first from TZ, scenarios and `bestpractices.sqlite`: Is it needed? Why? What tasks and needs does it serve? Can it be simpler - what is deleted or reused? Does it cover every need and nothing extra? What changes and stays? Then run all 14 checks in `$SKILL_ROOT/reference.md` (BP-05).
- **Bestpractices subskill (YAML -> SQLite v3, automatic at every stage):** embedded at `$SKILL_ROOT/bestpractices/` (full guide: `$SKILL_ROOT/bestpractices/SUBSKILL.md`). Query `$SKILL_ROOT/bestpractices/bestpractices.sqlite` (`sqlite3 -readonly -json`) automatically at every active stage pulling `stage IN ('<active_stage>', '00-cross-cutting')` via 2-step progressive fetch (shortlist `applies`/`excludes` -> full contract ONLY for matched IDs; always double-quote hyphenated terms like `"dry-run"` inside FTS5 `MATCH`). Never borrow a practice whose `excludes` rejects the scope; mark uncovered scope as `[UNCOVERED]` with a proposed observable check. Update catalog via YAML in `bestpractices/datasets/` + `validate.py && build_db.py && build_db.py --verify`.
- **Zero trust:** every file has a TZ/task reason, a runnable verification command with observed output, and a live link into the real product entrypoint and tracker. Fix the whole class of a defect, not one line. Never fabricate metrics. The Step 8 reviewer answers all six points in `$SKILL_ROOT/reference.md` (BP-07): live link, real oracle, honest perf, 100% requirements and bad paths, truth sync, whole-class sweep & hygiene.
- **RETRO and WAVE-EXIT:** retrospective every 2-3 completed tasks and at each stage boundary - evaluate against the card, TZ, scenarios, gates; fix every flaw; profile changed paths; reopen affected steps; open findings block the next task. A stage boundary has a blocking WAVE-EXIT acceptance task with exact commands and thresholds (`$SKILL_ROOT/reference.md`, BP-08).
- **Automation and ledger:** 90% deterministic core, 10% LLM; the tracker owns state and verdicts, an LLM statement never opens a gate. `card.json` mirrors the pinned card; `ledger.jsonl` is append-only. Tracker (`python3 "$SKILL_ROOT/scripts/todo.py" --root DIR`): `render`, `validate`, `status`, `next`, `audit-links`, `start`, `block`, `pass`, `review`, `done`, `reopen`, `selfcheck REPORT`; `--dry-run` previews state changes. Exit 0 valid, 1 stale, 2 invalid. `done` auto-executes `fitness` + `verify` commands and requires two distinct clean passes, accepted review, and evidence; validator rules are in `$SKILL_ROOT/reference.md` (BP-09).

## 4. Migration (rdd-migrate)

`rdd-migrate` is the same card -> agreement -> TZ -> TODO -> audit loop on an existing product. It starts with a migration card and a read-only audit, not with code.

- Step 0 - migration card: target result, boundary, PoC/MVP, risks, assumptions, one question; pin at agreement.
- Step 1 - freeze and inventory: archive or tag current state; stop new features; inventory code, build, tests, probes, CI, deploy, docs, tickets; separate claimed done from observed; keep a rollback point. **Fast-Track Rewrite ("Freeze Oracle, Retire Legacy"):** if the read-only audit reveals a fundamental architectural failure in core data representation or runtime, freeze ONLY the behavioral oracle, golden corpus, and contract tests, mark the legacy codebase for full replacement, and go straight to clean-room TZ/TODO.
- Step 2 - TZ audit or reconstruction (loop): audit existing TZ as a draft or reconstruct from archives, code, tests, probes and owner answers; mark hypotheses; fix the defects; gate: `TZ.md` pinned, zero blocking defect, open questions batched.
- Step 3 - function audit (loop) until convergence: map every function to a requirement, scenario or gap; every requirement to a function or gap; every probe/test to a scenario; record observed behavior, status and disposition with evidence; existing probes and tests are behavior contracts. Gate: zero unknown, zero orphan, zero contradiction, owner confirms the map. Do not build TODO or change product behavior while any unknown, orphan or contradiction remains; the audit may add probes, not fixes.
- Step 4 - pin TZ and build ideal TODO: freeze converged TZ; leaf tasks only; bad and good Gherkin, dependencies, gates, evidence; P0 reaches the first usable MVP.
- Step 5 - compliance loop: matrix requirement -> task -> implementation -> evidence; close implemented behavior with evidence; every gap opens a task or blocker; rerun until zero mandatory gaps and `validate` exits 0.
- Step 6 - execute and close: the ten-step pipeline, two clean passes, independent review, `--no-ff` merge, stage checks, evidence, ledger; final audit against card, TZ, scenarios, constraints; release only after a clean audit.

Part A (adoption and recovery: five-point process and anti-theater audit) is in `$SKILL_ROOT/reference.md` (BP-03). World-first planning, Parity Mode and the frozen judge (`$SKILL_ROOT/reference.md`, BP-02) and project-scoped epic automation (`$SKILL_ROOT/reference.md`, BP-11: read-only `scout` -> `current_state` + link map -> 3-layer `GUARD`/`TARGET`/`BENCH` fitness suite -> 6-step task loop with zero live mutations before Steps 1-4 and rollback) are mandatory for large audits, migrations and multi-host epics; the external-model fleet recipe is `$SKILL_ROOT/reference.md` (BP-10).

## 5. Companion guides

- **Grilling** ("прогрил меня"): read `$SKILL_ROOT/grill-me.md`; one question at a time with a recommendation; no building during the interview.
- **Domain packs:** after the card, when the TODO is drafted, name the dominant kind from `$SKILL_ROOT/packs/README.md` and read only `$SKILL_ROOT/packs/<kind>.md`; audit tasks against its pitfalls.
- **Harness mapping:** OMP - `task` for the independent reviewer, `ask` for the single question, `todo` tool mirrors stages (files stay the source of truth); Antigravity (`agy`) - `invoke_subagent`, `ask_question`, `update_steps`.
- **Embedded subskills:** `bestpractices/SUBSKILL.md` (SQLite catalog), `evidence-based-research/SUBSKILL.md` (research protocol & replay), `distill/SUBSKILL.md` (facts-only distillate), `gherkin/SUBSKILL.md` (English scenarios), and `ponytail/SUBSKILL.md` (code-result minimalism).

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
| Large epic stalls at 80% as hidden links surface mid-run | weak upfront scouting / blind edits | Build project-scoped read-only `scout` + `desired_state` + `verify` before any live mutation (`reference.md`, BP-11) |
| Live host mutated before full link map and rollback exist | live mutation before design & rollback | Stop mutations; complete Steps 1-4 of BP-11 with calibrated `verify` and rollback first |
| Design opens with reflexive praise instead of adversarial critique | sycophancy / unchallenged proposal | Attack every proposal for failure modes, costs, license/scale fit, and simpler rivals before endorsing (`reference.md`, BP-05 #9-#11) |
| Shared ingestion, bulk processing, or public repo ships without boundary/dry-run/hygiene gate | skipped authz, profiling, or naming check | Enforce authz boundary, zero-cost dry-run profile, and public-safe naming/history audit before approval (`reference.md`, BP-05 #12-#14) |
| Task is unwired or lacks business value, critique, rollback, or live verify | vague task contract / module built in isolation | Enforce v3 `tasks/*.toml` (`probe`/`impl`/`gate`) contract (`value`, `integration_point`, `critique`, `fitness`/`verify`, `rollback`) via `todo.py validate` and `audit-links` |
| Rewrite/parity epic guesses 100% scope from LLM memory or mixes languages in technical files | skipped Parity Mode fork / English-only rule | Ask Prototype vs Full Parity at Wave 0; machine-extract 100% denominator from reference (`reference.md`, BP-02); keep all technical artifacts strictly English |
| Bestpractices SQLite catalog used only when the owner tags it | manual trigger | Query `bestpractices.sqlite` automatically at every active stage (`01-analysis`..`08-integration` + `00-cross-cutting`); no owner tag is needed |
| Stage 1 (01-analysis) drifts into stack, schema, or implementation details | premature design | Stop and strip internals; Stage 1 runs a sharp interview without redundant questions and discusses EXCLUSIVELY the future target result, boundaries, constraints, and scenarios |
| Research dumps volumes blindly without methodology or scout PoC, or outputs opinions instead of distillate | skipped methodology / opinion leakage | Design methodology + cheap scout PoC first (`research_methodology_and_scout_poc`); Stage 3 accepts ONLY facts-only evidence distillate (`evidence_distillate_and_method_audit`) |
| Unmotivated filler tests written without TZ or oracle basis | coverage padding | Every test MUST cite a TZ requirement or real source of truth (`spec_traced_behavior_tests`); delete unmotivated tests |

More failure modes: `$SKILL_ROOT/reference.md` (extended catalog) and `$SKILL_ROOT/scenarios/rdd-failure-modes.feature`.

## Session mistakes

- Agents answered a request to show the result with a text brief, then a table, then a path to a file. The card is now the first reply.
- Thinking level, not the template, sets the delay of a large card. One run ended the turn on a card that announced work; the card is now never the last content of a turn without a question.
- An agent reported tasks closed without an audit, and the owner rejected the whole result. Done now requires the audit.
- An agent stopped on "waiting for your three decisions" and, without an answer, opened the next story while the first was unfinished. Questions are batched; blocked work moves to the next task of the same story.
- A requested scheme came as ten SVGs and was rejected as noise. One picture, one thought, one screen. A test shown as an SVG was rejected; the same test as code in the chat was accepted.
- A phase plan postponed hard interactions until after infrastructure. Derive critical probes from the result before fixing the build order.
- Requirements and tasks lived in one file. Keep TZ for requirements, TODO for the index, task files for work, scenarios for Gherkin.
- A project used atomic tasks and green mock tests to hide bad architecture: per-file network loops, content hashing, duplicate reads, dead flags, test-only helpers, fixture markers as the product data path. The architecture gate now runs before any implementation.
- Stage best practices were previously tagged by hand in repeated sessions; flaws accumulated and changed paths were never profiled. Stage best practices (`bestpractices.sqlite`) now run automatically, and a retrospective is mandatory every two tasks and at every stage boundary.
- Large system/migration epics stalled at 80% when hidden links (hardlinks, hooks, firewall chains, hardware caps) surfaced mid-execution. BP-11 now requires project-scoped read-only `scout` + `desired_state` + `verify` and a 6-step task loop before any live mutation.
- Feature-design sessions suffered from reflexive agreement that hid scale/license mismatches, platform overengineering, missing ingestion authz boundaries, blind bulk processing, and leaked internal names. BP-05 #9-#14 and BP-07 #17-#22 now enforce adversarial design critique and boundary/hygiene gates from commit one.

## Scripts

| Script | Purpose |
|---|---|
| `python3 "$SKILL_ROOT/scripts/todo.py"` | Tracker and validator for TZ, TODO, task files (`*.toml` and legacy `*.md`), scenarios, card and ledger. Python 3.11+, stdlib only (`tomllib`). `--help` lists commands. |
| `python3 -m unittest discover -s "$SKILL_ROOT/scripts" -p 'test_*.py'` | Planted bad-artifact tests (`test_todo.py`) for every validator rule. Stdlib unittest. |
| `python3 "$SKILL_ROOT/bestpractices/scripts/validate.py"` / `build_db.py` | Validate YAML datasets, build deterministic `bestpractices.sqlite` with FTS5, and `--verify` DB/YAML sync. |
| `python3 "$SKILL_ROOT/evidence-based-research/scripts/research.py"` | Capture, replay, validate, render, and archive study evidence (`SUBSKILL.md`). |
| `bash "$SKILL_ROOT/distill/scripts/check.sh" <artifact>` | Hard gate for Stage 3 Registered Report distillates (sections, URIs, opinion wording, provenance labels). |

Self-check before yielding: the card was the first visible output and showed the result with what changes and what does not; the owner agreed once; triage, stages and the top-level plan ran; every task ran the ten steps with returns and has scenarios, accept/fail, and a card element; retrospectives ran every two tasks and at stage boundaries; two clean passes and review precede done; the audit ran; the report opens with a picture.
