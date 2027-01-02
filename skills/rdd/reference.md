# rdd reference blocks

Detailed rules for the blocks that are too long for `SKILL.md`. Load the section named by the block number.

## BP-02. World-First Planning, Parity Mode & Frozen Judge

Never slice a full project from imagination in one shot, and never let the code author rewrite the judge.

### Wave 0 Mode Fork (Mandatory for Rewrites, Migrations & Replacements)
Before Wave 1 planning, determine explicitly whether the target is **(A) Prototype / New Product MVP** or **(B) Full Parity (100% Reference Replacement)**:
- **Prototype / New Product:** Wave 1 fixes MVP boundaries, runs 1--2 critical-risk `probe` PoCs, and builds calibrated 3-layer fitness functions (`GUARD` + `TARGET` + `BENCH`).
- **Full Parity (100% Replacement):** Wave 1 builds the **Parity Machine** before slicing feature waves:
  1. **Machine-Extracted 100% Denominator:** extract the full reference surface directly from the real reference artifact (binary, registries, `--reports`, source AST, protocol tables, upstream test suite, real dumps) -- NEVER enumerate 100% from LLM memory (that is the #1 cause of 80% stalls).
  2. **Differential Oracle & Blind-Spot Map:** feed identical inputs to Reference and Target (`Reference(x) == Target(x)`), and explicitly map blind spots where upstream tests are absent.
  3. **Calibration:** Reference vs Reference MUST score `100.0%` (`exit 0`); blank/broken Target MUST score `0.0%` (`exit != 0`). Only after freezing this Parity Machine are Waves `0% -> 100%` sliced.

### Two-Session Foundation (Medium & Epic Projects)
1. **Session 1 -- World & Frozen Judge:**
   - **100% Surface Inventory + Blind-Spot Map:** enumerate the ENTIRE external contract surface (or machine-extract the parity denominator from reference) and map zero-coverage blind spots. Add explicit integration/differential scenarios for every blind spot BEFORE coding.
   - **Critical-Risk PoCs (`kind = "probe"`):** run minimal PoCs ONLY on the 2--3 hardest architectural cliffs so the plan rests on measured facts, not guesses.
   - **Calibrated Frozen Judge:** build one cheap, representative end-to-end verification harness against a real frozen oracle or golden fixtures recorded directly from the live external system (NEVER invented from memory) and calibrate (`reference = 0`, `planted-bad != 0`).
   - **Freeze the Judge (Separation of Powers):** pin SHA-256 hashes of judge scripts/fixtures in `docs/contracts/` (e.g. `judge_manifest.json`). Code authors may ONLY modify product code; weakening or editing the judge requires explicit owner approval.
2. **Session 2 -- Walking Skeleton & Rolling Wave Plan:**
   - **Task 0 -- Walking Skeleton:** build the thin live end-to-end pipe (`product entrypoint -> dispatcher -> frozen judge`) BEFORE any module task. Every subsequent line of code lands inside the live pipe -- never in an isolated side folder.
   - **100% Wave Frame + Rolling Detail:** partition 100% of the surface into sequential Waves with hard `WAVE-EXIT` gates measured by the frozen judge. Write detailed leaf tasks (`tasks/*.toml`, English-only) ONLY for the next Wave (with blocking `RETRO` every 2--3 tasks); detail Wave N+1 on real judge output at `WAVE-EXIT N`.
   - **Ratchet Rule:** every closed `TARGET` fitness function graduates into the permanent `GUARD` regression shield so later waves cannot regress earlier wins.

## BP-03. Process & Anti-Theater Audit (Adoption & Migration)

Mandatory whenever adopting rdd in an existing repository, recovering a stalled/drifted project, or migrating/rewriting an existing system. Never trust inherited green checkboxes, old metrics or prose claims. The migration steps 0-6 are in `SKILL.md` §4.

### Five-Point Process & Anti-Theater Audit (Before Any New Feature Code)

1. **Claims-to-Binary Audit (Showcase vs Reality):** take EVERY metric, parity percentage, benchmark and `done` checkbox in `README.md`, `TODO.md`, CI and reports -> execute the real product entrypoint against real inputs/oracles -> immediately revert every unproven/partial claim from `done` to `reopen` / `unreviewed`.
2. **Reachability & Graveyard Sweep (`audit-links`):** trace the live dependency graph from the real product binary/entrypoint -> list every library graveyard (tested only by unit tests, unreachable from the real product) and every parallel hack/shim (`compat/`-style embedded clones) -> produce a hard `keep / wire / delete` disposition.
3. **Judge & Benchmark Honesty Calibration:** verify tests and benchmarks are strictly apples-to-apples (never an in-process struct call vs an OS process or full runtime; never a 10-file toy fixture labeled as a real system) and prove every check actually fails on planted defects (`planted-bad` / `--planted-slow`).
4. **Cure the Disease, Not the Symptom (Guardrails First):** before resuming feature work, fix the root process defects in `AGENTS.md`, project skills, tracker rules (`todo.py validate` / `verify:`) and host resource discipline (`nice`, `flock`, `timeout`) so the same failure class cannot recur.
5. **Pre-Scale Gate:** never fan out a new wave or multi-worker fleet until the repaired process and frozen judge have been proven end-to-end on one real vertical slice.

### Fast-Track Rewrite ("Freeze Oracle, Retire Legacy")
If the read-only audit reveals a fundamental architectural failure in core data representation or runtime, do NOT waste tokens inventorying every dead function -- freeze ONLY the behavioral oracle, golden corpus, and contract tests, mark the legacy codebase for full replacement, and proceed directly to clean-room TZ/TODO.

## BP-04. Prioritization, Stop-Tuning & Parallelism

- **Usable-before-Optimizer:** P0 is the shortest path to a real, usable MVP (not a list of components or infrastructure). If the DAG allows an interactive/user-visible MVP ahead of or in parallel with an internal optimizer, schedule the interactive MVP first or in parallel -- never hide a testable MVP behind an internal optimizer. Show a compact flat list of the owner's top 5--10 features with exact unlocking task numbers (`Task N -> what can be tried`), marking `*` on systemic architecture fixes. Do not start P1 until every P0 task is accepted, stage end-to-end checks pass, and budgets are measured. P1/P2 stay frozen; new ideas open P3+.
- **Stop-Tuning Gate:** define an explicit performance margin (e.g. `<= 0.80x` vs baseline + memory within cap + tests/review green). Once cleared, STOP micro-tuning and move to the next task; tune further only on regression (`>= 0.80x`) or scheduled `RETRO`.
- **Parallelism vs sequential gates:** pre-authoring future independent modules across disjoint files/directories (in-tree or via BP-10 isolated `git worktree`s) is encouraged, while release builds, Frozen Judge checks, reviews, and `--no-ff` merges remain strictly sequential per gate (one writer per file).

## BP-05. Architecture, Adversarial Design & Boundary Gate - 14 Checks

Run after the result card and before any code edit; the architect questions are in `SKILL.md` §3.

1. **Data flow & request budget:** draw the sequence including every external call, owner, count, batch shape, persisted state and failure/retry boundary; record a per-task request budget; reject per-item loops where Git identity, tree/compare, bulk read or batch mutation exists.
2. **Native source of truth:** prefer native system metadata (Git commit/tree, compare, ETag, `updated_at`) over downloading content to hash it; never use hardcoded file lists as change detection.
3. **Real content path:** user-visible output MUST receive real source data (or an isolated workspace) and verification MUST exercise that path; fixture markers, mock shortcuts and test-only helpers never count as product behavior.
4. **Explicit `keep / fix / remove` list:** delete or wire dead flags, fields, helpers, shims, speculative abstractions and duplicate reads; no unused product API survives solely because tests call it.
5. **Bad-path tests first:** count requests, assert zero partial writes/mutations, assert real content reaches the target, and prove each bad path fails before the fix.
6. **No skipping design on atomic tasks:** if an inherited task/contract encodes a weak design, stop it, record the blocker and revise with the owner instead of implementing it literally.
7. **Review answers:** the Step 8 review explicitly states data flow, request budget, batching rationale, deletions and how bad paths failed before the fix.
8. **Minimum design rule:** each runner implements only its own task logic using narrow Git compare/tree deltas - never full-repo snapshots or generic unused runner layers.
9. **Adversarial Design First (Ban Reflexive Agreement):** never open a design or planning turn with praise or automatic agreement. Treat every proposed feature, abstraction or technology choice -- whether from the owner or the agent -- as a hypothesis to attack first. Lead with concrete failure modes, hidden operational costs, security/licensing risks and simpler alternatives; endorse only what survives critique.
10. **Scale-Honest & License-Checked Technology Selection:** estimate real target scale (volume, latency, concurrency) before choosing components. Default to the simplest proven primitive already in the stack that meets that scale with headroom. Any specialized or third-party addition MUST state the measured threshold that justifies it and pass an explicit license/compliance check.
11. **Proportional Footprint & No Reinvented Platform Abstractions:** match interface and dependency weight to the real consumer (programmatic/tool interfaces for technical/automated consumers; full multi-user portals only when non-technical users require them). Never build custom product-level abstractions for lifecycle or packaging concerns already handled by standard deployment tooling -- keep core primitives minimal and isolate external software in deployment configuration.
12. **Access-Control Boundary Before Any Shared Ingestion or Indexing Layer:** any design that reads, aggregates, indexes or proxies external data for shared consumers MUST define its authorization boundary before approval: either restrict ingestion strictly to publicly accessible scopes, or propagate source permissions and enforce identity-based filtering on every read. Never defer access control to a later phase when humans or mixed-trust clients can query the data.
13. **Mandatory Deterministic Dry-Run Profiling Before Bulk Costly Processing:** every bulk processing or AI-enrichment pipeline MUST begin with a deterministic, zero-cost dry-run profiling stage (volume breakdown, structure/noise classification, freshness distribution, unsupported formats) to lock filtering, weighting and exclusion rules before running costly processing.
14. **Public-Safe Naming & Repository Hygiene From Commit One:** treat internal organization names, private provider/model aliases, internal environment identifiers and local machine paths as the same leak class as secrets. Use strictly generic placeholders across code, docs, configs and commit messages from the very first commit, and audit both the working tree and commit history before pushing upstream.

## BP-07. Zero Trust - Failure Taxonomy & Independent Review

### Core invariants

1. **Zero Trust Link Rule:** every file, directory, module, contract, scenario or doc has (1) an explicit TZ/task reason, (2) a trivially runnable verification command with observed output, and (3) a live link into the real product entrypoint and tracker (`todo.py validate` + `audit-links`). Isolated folders, dead helpers or `compat/` shims are hard rejects.
2. **Whole-Class Fix Rule:** when a defect, doc error or bad assumption is caught in one place, sweep and fix the entire class across the repository.
3. **Zero Sycophancy & Zero Lying:** push back with facts when a requirement conflicts with constraints; never fabricate metrics or mark partial prototypes `done`.

### Step 8 Independent Review Checklist (all six required)

1. **Live Link:** every new/edited file wired into the real product entrypoint (zero orphan files/dirs/shims).
2. **Real Oracle:** real product binary executed against real inputs/oracle tests (zero mocks in the product path).
3. **Honest Perf:** apples-to-apples benchmarks within budget (`<=` threshold, RSS within cap) with `--planted-slow`/bad-path calibration.
4. **100% Requirements & Bad Paths:** every TZ requirement, bad path and invariant for the task passes.
5. **Truth Sync:** `todo.py validate` = 0, `audit-links` = 0, frozen judge verified, and `TODO.md`/`tasks/`/`ledger.jsonl`/docs agree.
6. **Whole-Class Sweep & Hygiene:** the entire class of every discovered defect is audited and cleaned across the codebase, plus public-safe naming/history audit (no internal orgs, aliases, env IDs or local paths in public repos) and verification of access-control boundaries, scale/license justifications and dry-run profiling gates where applicable.

### Failure taxonomy (22 classes -> stop-gates)

| # | Failure Class | Stop-Gate | Recovery |
|---|---|---|---|
| 1 | Course drift / lost business goal | Blocking `RETRO` every 2--3 tasks vs `card.json` & `TZ.md` | Re-prioritize or cut off-course tasks |
| 2 | Fabricated metrics / fake benchmarks | Observed command output only; apples-to-apples subprocess gate | Re-run on real binary; replace every unverified figure |
| 3 | Library graveyard / `compat/` shims | Live-link check from product entrypoint + `todo.py audit-links` | Wire into live entrypoint or delete |
| 4 | Inverted dependency DAG | `todo.py validate` (`acyclic`, `gate_open`) + PoC vertical slice | Reorder DAG; reset broken tasks |
| 5 | Prototype closed as `done` | 100% of Exit gate and real-oracle scenarios pass before `done` | `todo.py reopen`; never close partial wiring |
| 6 | Silent workaround / stub around blocker | Prohibition on parallel shims; mandatory `todo.py block` | Delete workaround; surface blocker and options |
| 7 | Desynced truth sources | `todo.py validate` = 0 + machine-generated status | Regenerate from single source of truth |
| 8 | Rubber-stamp Step 8 review | 6-point Zero-Trust Review Checklist | Reject to earliest affected step |
| 9 | Symptom-only patch | Whole-Class Fix Rule across file/repo | Sweep and fix every instance of the defect class |
| 10 | Overengineering / scope bloat | BP-05 architect questions + `keep/fix/remove` | Delete speculative dirs/abstractions and dead APIs |
| 11 | Doc contamination (private notes/meta in public docs) | Strict split of public docs vs internal `TODO`/checkpoints | Strip leaked metadata/private gates |
| 12 | Attention-budget / sycophancy violation | Picture/table/diff first, factual pushback | Replace prose walls with compact factual output |
| 13 | Fleet launched without PoC + worker skill | BP-10 PoC #1 and PoC #2 mandatory before scaling | Calibrate on 1 file + 1 wave; encode traps into worker skill |
| 14 | Worker code judged only by syntax/compile | BP-10 mandatory 3-axis evaluation | Audit language utilization, real speed, oracle parity |
| 15 | Session-bound or hung background workers | `systemd --user` cgroup + per-step `timeout` + `429` retry | Re-launch detached in independent cgroups with hard timeouts |
| 16 | Poisoned base or blind WIP harvest | Full `check` = 0 on base before worktrees; line-audit WIP | Fix base first; line-review or discard interrupted WIP |
| 17 | Reflexive agreement / unchallenged design | Adversarial-first critique before endorsement (BP-05 #9) | Attack proposal with failure modes, costs, risks and simpler rivals first |
| 18 | Scale-blind or unvetted-license tech pick | Written target scale + threshold + license check (BP-05 #10) | Default to simplest proven in-stack primitive; justify and license-check additions |
| 19 | Disproportionate stack / reinvented platform layer | Consumer-fit check + isolate external software in deploy config (BP-05 #11) | Strip portal/orchestration bloat from core; reuse platform tooling |
| 20 | Missing access-control boundary on shared ingestion | Explicit public-scope or propagated-ACL enforcement before approval (BP-05 #12) | Block approval until authz boundary and read-time filtering are specified |
| 21 | Blind bulk / AI enrichment without dry-run profiling | Mandatory zero-cost deterministic dry-run profile gate (BP-05 #13) | Profile volume, noise, freshness and unsupported formats before costly run |
| 22 | Internal naming / path leak in public repo | Tree + commit-history hygiene audit from commit one (BP-05 #14) | Replace internal orgs, aliases, env IDs and local paths with generic placeholders |

## BP-08. Blocking RETRO & WAVE-EXIT Gates

- **RETRO cadence:** mandatory blocking `RETRO` tasks inside `TODO.md`/`tasks/` every 2--3 implementation tasks (enforced by `todo.py` `epic_retro_cadence` for `>= 6` tasks). Every `RETRO` audits two lenses:
  1. **Business & Course:** does the live product advance the owner's actual goal? Are priorities/order still optimal? What can be simplified or cut?
  2. **Technical & Zero Trust:** run live end-to-end scenarios (bad + happy), profile changed paths (record before/after measurements), run `todo.py validate` + `audit-links`, confirm zero orphan files/shims, sync code, tests and docs.
  Open findings reopen affected tasks/steps and block the next task; a `RETRO` without real execution and profiling does not close.
- **WAVE-EXIT gates:** mandatory blocking acceptance task at every stage/wave boundary (`epic_wave_exit`) carrying exact runnable acceptance commands and hard thresholds. No task in Wave N+1 opens until Wave N's `WAVE-EXIT` passes and is demonstrated to the owner.

## BP-09. Deterministic Automation & Validator Rules

Commands: `todo.py --root DIR render|validate|status|next|audit-links`; state changes `start`, `block`, `pass`, `review`, `done`, `reopen`; `selfcheck REPORT`; all write commands accept `--dry-run`; `done` auto-executes all deduplicated `fitness.guard`, `fitness.target` and `verify` commands.

Validator checks (`exit 0` valid, `2` invalid, `1` stale index): TZ FR/NFR purity; TODO index and task-file sync (`todo.py render` generates `TODO.md` from `tasks/*.toml`); v3 `tasks/*.toml` 3-kind schema (`task_kind`: `probe`/`impl`/`gate`, stdlib `tomllib`, rejecting waterfall phase kinds) + legacy `.md` support; non-`done` task contract (`task_value`, `task_integration`, `task_critique_rollback`, `task_verify_required`); `audit-links` verification of both owned `files` and file-backed `integration_point` targets on `done` tasks; failure-mode scenario coverage; TZ requirement coverage; acyclic DAG and open gates; observed evidence; orphan scenarios and contracts; `card.json`/ledger/task sync; two distinct clean passes and accepted review; `epic_retro_cadence`, `epic_wave_exit`; disjoint active-task files; zero open questions in `questions.md`.

## BP-10. Orchestrator -> External-Model Fleet (PoC -> Accept -> Scale)

When a repository has large volumes of well-specified implementation work and a cheaper/slower external model is available, apply the PoC -> Extract Recipe -> Scale loop to multi-model delegation:

1. **PoC #1 - Worker Authoring Calibration (1 small -> 1 medium file):**
   - Test the worker model on one real ~100-200 LOC slice, then one ~800 LOC slice.
   - Capture exact CLI invocation flags (`--offline`, valid `--tools`, thinking level vs latency) and recurring language/API pitfalls; distill them into a dedicated project worker skill (`*-worker/SKILL.md`) BEFORE fanning out.
2. **PoC #2 - Zero-Trust Harvest, 3-Axis Audit & Merge (1 Wave, 3-5 Disjoint Worktrees):**
   - **Clean base invariant:** pass full workspace `check` (= 0) on the base commit BEFORE creating worktrees so a dead/uncalled base bug never poisons all workers.
   - **Strict disjoint ownership:** each worker runs in an isolated `git worktree` (outside the repo working tree) with 100% non-overlapping file lists. New-module workers NEVER leave edits in shared router/registry files (`mod.rs`, `index.ts`, etc.); they revert temporary check wiring before committing, and the orchestrator wires everything once after merge.
   - **Host discipline & provenance:** serialize all compiler/test calls via shared `flock` (`nice -n 19`, `JOBS=1`, `THREADS=1`), and tag every worker commit (`[<model>] ...` + `Co-authored-by:`) so provenance is auditable via `git log --grep`.
   - **Mandatory 3-Axis Evaluation (never syntax-only):**
     1. Language & resource utilization (zero non-`Copy` clones, pre-allocated collections, clean ownership, zero stubs/TODOs, clean lint).
     2. Measured runtime speed & memory (release build + apples-to-apples benchmark gate).
     3. Real oracle parity & zero regressions (frozen judge on active task + previously closed tasks + bad-path/timeout verification).
   - **Harvest discipline:** never merge uncommitted WIP from interrupted steps (`429`/OOM/`timeout`) without line-by-line review; fix systemic cross-module seams at the orchestrator level; codify every discovered failure class into orchestrator + worker skills before scaling.
3. **Scale - Repo-Wide Detached Acceptance Queue:**
   - Fan out ONLY independent surface/module work (never blind `RETRO`, `WAVE-EXIT` or downstream integration tests depending on unmerged code).
   - Launch each worker inside an independent `systemd --user` cgroup service (`systemd-run --user --unit=...`) so killing the orchestrator CLI/session or exhausting quota NEVER kills running workers.
   - Use fresh context per focused step (4-5 steps/worker), hard per-step `timeout` (e.g. `45m`, plus `15s` on tests), automatic `429` sleep-until-reset retry, and a queue dispatcher capping concurrency (`MAX_ACTIVE=5`) to avoid quota thrashing.
   - Accept, integrate, verify on all 3 axes, and close gates sequentially via `todo.py` (`--no-ff` merge + push).

## BP-11. Project-Scoped Epic Automation, 3-Layer Fitness Functions & 6-Step Task Loop

Large audits, migrations and multi-host system epics stall at 80% when hidden links (hardlinks, bind-mounts, hooks, firewall chains, cron, systemd dependencies, hardware caps) surface mid-implementation. Build **project-scoped, disposable-after-project automation** for scouting and behavioral verification -- never a permanent universal framework, and never blind edits on live hosts.

1. **Read-Only Project Scout & Dependency Map First (No Live Mutations Before Map):**
   - Write lightweight, project-specific read-only probes (`bin/fitness.py` or `bin/scout*`, JSON stdout, `set -uo pipefail`, degraded-safe) tailored to the epic's task categories.
   - Emit `current_state` + an explicit dependency and link map (consumers, mounts, ports, hooks, error logs, real work volume) before slicing tasks.
   - **Hard Gate (No Blind System Shaking):** zero live host mutations until Steps 1--4 finish, hidden links are mapped, and the owner explicitly approves implementation.
2. **Three-Layer Behavioral Fitness Functions & Before/After Benchmarks:**
   - **`GUARD` suite (regression shield, must be 100% PASS always):** live behavioral invariants across the whole system (boot/Secure Boot, core services, ports, routes, container health, safety constraints). Any `GUARD` failure triggers immediate rollback.
   - **`TARGET` suite (real feature behavior per priority `P0`/`P1`/`P2`):** verifies that each fix or hidden gem actually works end-to-end (e.g. `vainfo` profiles, live `tmpfs` mount inside container, active BPF scheduler ops, HTTP `200`), never just package presence or config text.
   - **`BENCH` measurements (`--bench` / `--compare`):** capture a read-only numeric baseline BEFORE any change, then compare `Baseline -> Current -> Delta` after each task to prove real speedup, latency drop, or wear reduction.
   - Calibrate before any change: `--planted-bad` MUST fail (`0% PASS`, exit non-zero).
3. **Six-Step Task Loop (Proven on PoC #1 Before Scaling):**
   Every task -- starting with PoC #1 validating project automation + workflow on one safe, measurable task -- executes six explicit steps:
   1. **Define problem:** pick a failing `TARGET` fitness function (or add one) and record the exact baseline metric "before".
   2. **Best-practice analysis:** primary official sources (`PASS`/`FAIL`/`UNKNOWN`), minimal non-harmful solution (no speculative overclocking or workarounds).
   3. **Case & link analysis:** live read-only inspection of the target host's exact files, permissions, dependencies and affected `GUARD` invariants.
   4. **Design for the specific case + expected fitness test:** confirm `TARGET=FAIL` and `GUARD=100% PASS`, fill `value`, `integration_point`, `Risks & Critique`, Gherkin `@bad`/`@happy`, `verify:`, and exact `Rollback` (plus timed dead-man's-switch auto-rollback for network/firewall edits).
   5. **Implementation:** only after owner approval -- `--dry-run`, backup, apply one scoped change, run full `GUARD` + `TARGET` + `--compare` (target turns `PASS`, `GUARD` stays `100% PASS`, numeric delta recorded).
   6. **Review:** fresh independent 6-point Zero-Trust review + rerun fitness suite + `RETRO` to refine the project recipe before scaling.

## Extended failure modes

| Symptom | Cause | Fix |
|---|---|---|
| The card or a plan restated on a mid-work message | progress noise | Report progress: N of M tasks, next task, picture of the finished element |
| A question about what the agent can find itself after agreement | needless question | Record the assumption in the card and continue |
| Work continues after a card with a question | turn not yielded | End the turn; wait for the owner |
| Guesses stated as facts in the card | assumptions unmarked | Mark them as assumptions inside the card |
| Stack chosen before the hard requirement | premature choice | Return to the result; isolate the uncertain constraint |
| Only the happy path shown | failure paths skipped | Add failure, interruption and recovery |
| One green probe stands in for the product | partial proof sold | Mark only what ran as proven; keep integrated checks open |
| A phase is sold as a product | phase plan sold as result | Name who uses the result independently; regroup by that result |
| Preparation reported as delivery | planning called done | Report only usable increments with evidence |
| Work stops on a decision the owner already delegated | delegated choice not made | Record the assumption and continue; hand the questions over with the result |
| An owner remark reopens the design | redesign instead of claim task | Add a claim task against the pinned card; do not redesign |
| A phase plan or component list sold as a result | no usable result | Compile epics from leaf tasks; name the beneficiary and the end-to-end check |
| A task or stage starts before TZ and scenarios | skipped TZ | Audit or reconstruct TZ; write bad paths first |
| Tasks live in TZ or Gherkin lives in TODO | wrong file role | Move requirements to TZ, index to TODO, task body to tasks/, Gherkin to scenarios/ |
| Task references an unknown requirement or gate | dangling reference | Fix the reference or add the requirement/gate; validator exits 2 |
| A test written after the code and never red | test never red | Drive tests from scenarios; prove the bad path fails before the fix |
| A stage closes on module checks only | no end-to-end check | Run the stage end-to-end check; a stage ends with a working MVP |
| A stuck project is treated as partly good | inherited statuses trusted | Presume bad implementation; keep only what passes the new TZ and scenarios |
| Probes or tests are deleted to make rework green | weakened contracts | Treat behavior probes as contract; preserve or get owner decision, never weaken |
| Work resumes from chat | chat state | Move evidence and next prerequisites into the owning checklist |
| A complex epic starts without the top-level plan shown | plan not shown | Show stages, tasks, subtasks, gates and the MVP of each stage before the first task |
| A design accepted after one improvement pass | single pass | Run five improvement passes; each removes one superfluous element or flaw |
| A design invented beyond the requirements | scope creep | Cite TZ IDs and scenarios; unknown behavior goes to TZ before code |
| Bestpractices SQLite catalog used only when the owner tags it | manual trigger | Query `bestpractices.sqlite` automatically at every active stage (`01-analysis`..`08-integration` + `00-cross-cutting`); no owner tag is needed |
| A retrospective skipped after two tasks or at a stage boundary | no retro | Run the retrospective before the next task or the stage close |
| A retrospective records findings without fixes | findings only | Fix every flaw, optimize inaccuracies and reopen the affected steps or tasks |
| Profiling skipped for the changed paths | no measurement | Profile everything changed and record before/after measurements in evidence |
| A design reduced to contracts without a process audit | contracts only | Audit the processes, simplify everything and answer the architect questions before contracts |
| An architect question left unanswered | design gap | Answer: needed? why? what task? simpler? covers every need?; cite TZ IDs and scenarios |
