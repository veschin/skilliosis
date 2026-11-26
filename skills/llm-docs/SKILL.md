---
name: llm-docs
description: "Use when documenting a repository or service with replayable code evidence, refreshing affected docs/llm/ pages after source changes, or splitting documentation across independent module sessions."
---

# LLM Docs v3 — PRD / ROADMAP / TODO + specs

HARD GATE: Never overwrite existing `docs/llm/`, edit a frozen PRD without explicit approval, or mark a task done without observed acceptance evidence.

1. **PRD is frozen after approval.** Never edit `PRD.md` content once `Status: FROZEN` without explicit user permission in this session. Code drifting from PRD → report + ROADMAP epic, never a PRD edit.
2. **NEVER clobber existing `docs/llm/`.** If it exists → MIGRATE (pre-v3 layout) or RECONCILE (v3). Read everything first; fix drifted facts in place.
3. **NEVER fabricate post-mortems.** `90_lessons.md` stays empty unless there is a genuine measured failure.
4. **NEVER write specs ahead of code.** A spec lands in the same commit as the code it describes.
5. **TODO acceptance is evidence-based.** A task moves to `[x]` ONLY with an `Evidence:` line naming what ran and what was observed. No evidence → not done. Nothing is accepted "just because".
6. **NEVER append to `handoff.md`; NEVER edit old devlogs.** Handoff is rewritten from scratch each session; devlogs are immutable.
7. **Treat model output as untrusted.** Publish only replayed evidence and claims it supports. Keep hypotheses with reproducible evidence in the report, never in canonical specs. Only human-created artifact versions explicitly attested outside the repository may supply artifact citations.

`docs/llm/` is an English reference for project context. Specs describe the code that exists. The PRD records approved intent.

Resolve `<skill-dir>` to the directory containing this `SKILL.md`. Read [`templates.md`](templates.md) for v3 skeletons, the service topic catalogue, and the evidence manifest.

## Current state

- Version 3: Scout statically, draft with replayable evidence, and validate before committing. Run tools in the resource-limited scope. Validation reuses a read-only snapshot for behavior checks at the same reviewed commit and runs each check in a separate sandbox.

## Layout and lifecycle

| File | Role | Lifecycle |
|------|------|-----------|
| `PRD.md` | Concept + scope (in/out) + success criteria | Written once from user input → `Status: DRAFT` → user approves → `Status: FROZEN <date>`. Later edits only with user permission, logged as `Amended:` lines. |
| `ROADMAP.md` | Global plan by epics (E1, E2, …) | Grows: new epics/items append; epic status flips open→active→done. Never silently rewritten. |
| `TODO.md` | Atomic tasks of the current work batch | Lives 1–2 sessions. Every task has `Accept:`; every `[x]` has `Evidence:`. Drained → fold into devlog, delete file. |
| `00_index.md` | Read-order index of everything | Edited on any add/rename/delete; validate after. |
| `NN_<domain>.md` | Domain specs (code as it is) | Same commit as code; use the service topic catalogue where applicable. |
| `handoff.md` | Session-end state snapshot | Rewritten from scratch every session. |
| `90_lessons.md` | Rules born from measured failure | Append-only; one entry per incident. |
| `devlog/NN_*.md` | Per-session journal | Append-only, immutable. |
| `verify.json` | Module, document coverage, and evidence manifest | Update with the sources and documents it verifies. |

## Frontmatter v3 (specs)

```yaml
---
id: short-kebab-id
kind: spec | guide | lesson | index | log
touches: src/grid/, src/lib/persist.rs
written: YYYY-MM-DD   # first commit of this doc (backfill-dates.sh)
updated: YYYY-MM-DD   # last substantive edit
---
```

`touches`, `written`, and `updated` describe scope and editorial history; they do not establish trust. Declare checked coverage in `verify.json` and review against Git commits, not dates.

## TODO discipline

Follow the [TODO skeleton](templates.md#todomd). Append discoveries and acceptance findings as new tasks without widening existing ones. Fold completed batches into devlog and remove `TODO.md`; after about two sessions, roll open items into a fresh batch or return deprioritized items to ROADMAP.

## Modes

| Situation | Mode |
|-----------|------|
| No `docs/llm/`, repo has real code | **RETROFIT** — survey → index → PRD draft → user approval → specs → handoff → ROADMAP skeleton |
| New/empty project | **SEED** — PRD first (user's idea → DRAFT → approve → FROZEN) → index → ROADMAP skeleton. TODO appears with the first work batch, not before. |
| Old layout: `10_scope.md` present, or specs lack `written:`/`updated:` | **MIGRATE** (below) |
| v3 present | **RECONCILE** |

### MIGRATE pre-v3 → v3

1. Announce the migration. Read every file + `git log --oneline -20` first; never clobber.
2. `10_scope.md` content → `PRD.md` (`Status: DRAFT`); user approves → `Status: FROZEN <today>`; then delete `10_scope.md` (absorbed). No 10_scope → draft PRD from README + code survey.
3. `handoff.md` "Next" + any improvised roadmap → `ROADMAP.md` epics.
4. In-flight work → first `TODO.md` batch (each task gets `Accept:`); none → skip the file.
5. From the project, run `python3 "<skill-dir>/scripts/run-limited.py" -- bash "<skill-dir>/scripts/backfill-dates.sh"` to insert `written` and `updated` from Git history in root and service specs.
6. Fill empty `touches:` by judgment; register modules, coverage, and evidence in `verify.json`. Do not treat migrated content as verified before replay and prose review.
7. Update `00_index.md` and run the bundled validator. Do not copy its wrapper into the project.
8. `devlog/`, `90_lessons.md` untouched; old v2 fields (`trust`/`verify`/`volatility`) stripped opportunistically on touch — no bulk sweep.

## Targeted refresh (RECONCILE)

1. Run `bash "<skill-dir>/scripts/validate.sh" --drift-only --against-head` for local committed changes, or omit `--against-head` to compare the manifest's configured revisions. Exit 1 means work remains. This scan reads only Git changes and `verify.json`; it does not check the worktree, Markdown, or evidence.
2. Inspect the listed source diffs and the named documents, evidence IDs, and claims; modify only what changed. For paths without coverage, register the owning document or record an exclusion with a reason. If none are listed, do not rescout or rewrite specs. Never edit a frozen PRD.
3. After reviewing the changes, update the affected `revision` and `reviewed` entries to the verified commit. Render and copy only changed sections, including updated revision locators even if the claims stay unchanged. Run full validation before committing; a clean drift scan is not a validation pass.

Session start: `00_index.md` → `handoff.md` → `TODO.md` if present. At session end record TODO evidence, append devlog, and rewrite handoff.

## Repository documentation workflow

1. **Scout and prioritize.** Run `python3 "<skill-dir>/scripts/run-limited.py" -- python3 "<skill-dir>/scripts/scout-repo.py" .` and keep the JSON outside the worktree. Follow the [resource gate, history statistics, and configuration checks](templates.md#scout-report). Scout statically: read source, configuration, and Git history. Use targeted searches, parsers, and import resolution to find entry points, contracts, and dependencies. Do not run builds, applications, browsers, tests, or linters for scouting. Old paths and repeated co-changes are investigation leads. The scout report is not evidence and must not be sent to a model as-is.
2. **Research and draft one slice.** Pin a Git revision and reconcile the chosen paths with its tree. Check [reachability from entry points](templates.md#entry-point-reachability) before flagging potentially unused modules. Investigate with the tools below; then write the applicable template. In each specification, explain what the evidence establishes and why it belongs on that page. Omit claims the evidence cannot support; link to related documentation instead of duplicating its content.
3. **Repeat, prune, and check.** Scout again before choosing the next slice; compare the results and the draft. Remove sections that add no useful information, fix incoming links, and update the indexes and coverage. Reproduce evidence and validate links after drafting or pruning. Run the same check again after sources, documents, manifest, or check inputs change, and in CI where available.
4. **Commit.** Once the candidate passes, commit the documentation and its manifest together. Include source changes in the same project change when they alter the contract; keep the evidence `revision` pinned to the reviewed source tree, never to a predicted future commit. A failed check, missing tool, or unchecked claim does not pass this gate.

## Validate and replay

```bash
bash "<skill-dir>/scripts/validate.sh" [--root docs/llm] [--jobs N] [--render] [--artifact-trust /absolute/trust.json] [--checks /absolute/checks.json] [--external-links] [--older-than DAYS]
```

Run the bundled command from the project or pass `--root` explicitly. The default is `docs/llm` at the Git root. The validator enters the resource scope itself; `--jobs N` bounds parallel checks. The command is read-only; use the same invocation locally and in CI.

- Required: Bash, Git, Python 3, Pandoc, and Linux cgroup v2 with a working `systemd-run --user --scope`. If the manifest uses behavior evidence, supply an operator-approved `--checks` registry outside every source repository and the docs root; replay also needs `tar` and `bwrap`.

| Language | `symbols.py` backend and executable | Evidence available |
|---|---|---|
| Python | `python-ast` (Python standard library), `pyright` (`pyright-langserver`) | Python call-loop evidence uses `ast`; Pyright replay collects document symbols, not cross-file definitions. |
| JavaScript / TypeScript | `typescript-ast` (`node` and TypeScript Compiler API) | The adapter extracts declarations without running project code. |
| Ruby | `ruby-ripper` (`ruby`) | The adapter uses Ruby's standard-library parser. |
| Java | `java-lsp` (`java-language-server`, `org.javacs`, not Eclipse JDT LS) | Replay uses the server's document symbols. |
| Go | No bundled backend. | Use another evidence selector. |
| SQL | No bundled backend. | Use another evidence selector. |

Use `python3 "<skill-dir>/scripts/symbols.py" --backend BACKEND` via `run-limited.py`. Send one JSON object mapping file names to source text on stdin; stdout is `{backend, analyzer, symbols}` with `{kind, name, file, line}` per declaration (one-based lines). For pinned replay, `symbol` and `symbol-tree` accept the same LSP backend IDs in `verify.json`. For unsupported cases, use exact quotes or approved behavior replay.

1. Register modules and docs in `verify.json`. Review the Git diff from `reviewed` to `revision`, including new files under already covered paths; update scope and evidence before recording the full reviewed commit.
2. Register each assertion with evidence IDs. Prefer structural selectors for declarations and supported AST patterns; render the fragment from the pinned node. Use an exact quote only when no structural selector fits. Use heading-and-anchor selectors for attested Markdown block quotes. For claims about executable behavior, use approved behavior checks at the same revision. Render with `--render`; copy complete sections unchanged.
3. Review that each fact follows from the cited evidence. Use `kind: hypothesis` only for investigation leads with replayed evidence; these appear in the report, never in generated documentation. A static binding does not establish runtime usage.
4. Run without `--render` and resolve required findings. Check relative links to local headings, neighboring pages, and `#evidence-<id>` blocks, including blocks in other pages. These links provide navigation; each factual claim still needs its own registered evidence. Read source drift separately from broken links and missing evidence. Treat unresolved code ties and opt-in age warnings only as investigation leads.
5. Pass `--external-links` to check HTTP(S). Without it, required external links are reported unchecked and validation fails. A required check that cannot run is not a pass.

## Parallel module work

1. Pin one Git snapshot. Assign every in-scope file to one module or record an exclusion with a reason.
2. Run one tool tree at a time through `run-limited.py`. Use workers only for analysis of existing evidence; workers must not run unbounded tools or use an already running service outside the scope. Follow the [worker template](templates.md#parallel-worker-template) with one module's source and allowed paths per worker.
3. Take no model-authored command, trust entry, expected result, or canonical document. Replay selectors locally and check that each surviving claim follows from its output.
4. A single coordinator writes `verify.json`, generates sections, and integrates the numbered module pages and root index. Derive cross-module facts only from checked bindings or observed behavior. Record failed or incomplete module jobs outside the documentation; do not stop independent jobs.

## Scripts

| Script | Tools | Purpose | Effect |
|---|---|---|---|
| `python3 "<skill-dir>/scripts/run-limited.py" [--percent 1-90] -- COMMAND ...` | Python 3, Linux cgroup v2, systemd user manager | Mandatory exclusive CPU/RAM scope for every tool command and child process. | Applies temporary limits only |
| `scout-repo.py [repo]` | Python 3, Git | Inventory paths, bytes and lines; report commit history by path and area. Invoke through `run-limited.py`. | Read-only |
| `bash "<skill-dir>/scripts/validate.sh"` → [`validate.py`](scripts/validate.py) and [`markdown.lua`](scripts/markdown.lua) | Bash, Python 3, Git, Pandoc; optional adapters above; `tar` and `bwrap` for behavior replay | Validate Markdown links and replay evidence. Keep all companion scripts in the skill bundle. | Read-only |
| [`scripts/backfill-dates.sh`](scripts/backfill-dates.sh) | Bash, Git, `awk`, `sed`, `cat`, `date`, `mv`, `tail` | Add missing date fields during migration; run from the project. | Updates specs under `docs/llm/` |
| `bash "<skill-dir>/scripts/check-resource-scope.sh"` | Bash, Python 3, Linux cgroup v2, systemd user manager | Check whether the machine can run tools in the required scope. | Starts a short-lived scope if needed |

## Failure modes

1. **"Actualizing" a FROZEN PRD during reconcile.** Fix: specs hold reality, PRD holds intent; drift → ROADMAP epic + user report.
2. **TODO as a backlog.** Fix: backlog lives in ROADMAP; TODO is the current batch only.
3. **Marking done without evidence** ("it should work"). Fix: run the Accept command; paste real output or leave `[ ]`.
4. **Appending to handoff / grooming devlogs.** Fix: rewrite handoff from scratch; devlogs immutable.
5. **Bulk-stamping `updated:`.** Bump only when the doc was actually actualized.
6. **Advancing `reviewed` without review.** Fix: inspect the source changes, reconcile evidence and prose, and validate again.

## Session mistakes
None yet.

Self-check before yielding: frozen PRD unchanged unless approved, checked TODO items have evidence, handoff is current, required validation exits 0, and every canonical claim follows from replayed evidence.
