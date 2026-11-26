# templates.md - v3 skeletons

Load this file before creating any `docs/llm/` file. English only. Fill applicable sections with evidenced facts; omit unsupported claims and status filler from current-state docs.

## PRD.md

```markdown
# <Project> - PRD

Status: DRAFT
<!-- On user approval replace with: Status: FROZEN YYYY-MM-DD -->
<!-- Later edits need user permission; each lands as:
     Amended: YYYY-MM-DD - <one-line reason> -->

## Problem
One paragraph: whose pain, why now.

## Concept
How the product solves it. 3-6 sentences, no implementation detail.

## Scope
In:
- <capability>
- <capability>
Out (non-goals):
- <explicitly excluded>

## Success criteria
Measurable checks that define "done". Each must be objectively verifiable.
```

Rules: drafted from user input (+ code survey in RETROFIT); agent never freezes it itself - user approval required; after FROZEN, edit only with user permission and an `Amended:` line.

## ROADMAP.md

```markdown
# Roadmap

Epics in priority order. E-numbers never reused. New epics append at the end.

## E1: <epic name> - done
Scope: one line.
- <work item>
- <work item>

## E2: <epic name> - active
Scope: one line.
- <work item>
```

Epic status: `open` | `active` | `done` | `parked`. Flip status as work completes; never rewrite epic history. An epic is `done` when its TODO batch drained with evidence.

## TODO.md

```markdown
# TODO - <epic ref or batch name> (started YYYY-MM-DD)

- [ ] <atomic task - one verifiable action>
  Accept: <command or checkable criterion>
- [x] <atomic task>
  Accept: <criterion>
  Evidence: <what ran, when, observed result - real output, not a summary>
```

Each checklist item, including a nested item, has its own `Accept:` line and, when checked, its own `Evidence:` line. Keep both lines in the task item itself, not in a child list or code fence.

## handoff.md - 6 required answers (v3)

1. **State** - what exists: branch, test count, verifiable facts
2. **Negatives** - what does NOT exist
3. **Queue** - TODO.md state + ROADMAP epic refs (never duplicate task lists here)
4. **Read order** - most important docs first
5. **Smoke test** - copy-paste commands + expected output
6. **Agent errors** - honest log if mistakes happened

## Spec frontmatter v3

```yaml
---
id: short-kebab-id
kind: spec
touches: src/grid/, src/lib/persist.rs
written: YYYY-MM-DD
updated: YYYY-MM-DD
---
```

- `touches`: legacy scope metadata, as comma-separated or YAML-list code paths. Declare checked coverage in `verify.json`.
- `written`: date of the doc's first commit (the migration helper inserts it).
- `updated`: date of the last substantive update. These dates are editorial history, not evidence of review.

## Service topic catalogue

In a multi-service project, the root `00_index.md` links to each `<service>/00_index.md`. Each service has an index and overview; put its owner, repository or module IDs, and topic links in the index. Add other topics only where applicable. Keep these IDs stable: omit inapplicable files rather than renumbering or adding placeholder pages. Keep each fact with its owning service and link to it from consumers.

| File | Use for |
|---|---|
| `00_index.md` | Service entry point and reading order. |
| `10_overview.md` | Purpose, boundaries, and internal modules. |
| `11_processes.md` | Observable scenarios and state transitions. |
| `20_api.md` | HTTP operations, routing, and per-operation rules. |
| `21_models.md` | Entities, associations, and validations. |
| `22_integrations.md` | Outbound calls and links to provider-owned contracts. |
| `23_workflows.md` | Internal lifecycle rules and side effects. |
| `24_auth.md` | Authentication and authorization rules. |
| `25_deploy.md` | Build, launch, runtime configuration, and smoke checks. |
| `26_jobs.md` | Background jobs, queues, schedules, and retries. |
| `27_contract.md` | Consumer-facing data shapes, pagination, and errors. |
| `28_db_layer.md` | Data access, indexes, and database constraints. |
| `29_caching.md` | Cache keys, TTL, and invalidation. |
| `30_mailers.md` | User notifications and their delivery. |
| `31_events.md` | Published and consumed events and payloads. |
| `32_rake.md` | Ruby operational tasks and backfills. |
| `33_admin.md` | Administrative interfaces and operations. |
| `34_storage.md` | Upload, storage, and media processing. |
| `35_realtime.md` | WebSocket and other real-time channels. |
| `36_toggles.md` | Feature flags and switch semantics. |
| `37_tests.md` | Behavior established by tests and coverage boundaries. |

## Scout report

**Resource gate.** Run every local tool via `python3 "<skill-dir>/scripts/run-limited.py" -- COMMAND ...`, including shell pipelines (put the entire pipeline inside the scope). The limit applies to the whole command tree: at most 90% of available CPU capacity and 90% of available RAM at launch; swap is disabled. Use `--percent` to lower both limits. The exclusive scope refuses concurrent runs and refuses to leave a caller cgroup with existing CPU or memory limits. The bundled scout, validator, and migration command enter the scope automatically if called directly. If cgroup v2 or the systemd user manager is unavailable, stop and report the missing dependency. Use one narrow module or file set at a time and report skipped work, resource failures, and unresolved inputs.

Use `by_top_level`, `by_type`, `files`, and `skipped` to compare slices and decide what to research next. A scout maps the current worktree, not the reviewed Git snapshot. It skips dependency, build-output, cache, ignored, and nested repository directories; already tracked paths remain visible. Line counts use LF separators and include a final unterminated line. The read limits default to 1 MiB per file and 64 MiB total (`--max-file-bytes`, `--max-total-bytes`). Missing, unreadable, binary, and over-budget files are reported separately from zero-line files.

The `history` section uses non-merge commits reachable from the reported `head`, not the file modification time or uncommitted edits. File rows include `last_commit` and `last_development_commit` (commit ID, UTC committer time, and author category); `null` means no matching change was observed. History matches exact paths and does not follow renames. `history.status` distinguishes a complete clone, a shallow clone (omits parentless diffs), and a repository without commits.

Git history is streamed and limited to 5,000 non-merge commits by default. Set `--max-history-commits` lower on constrained hosts; `0` skips analysis of commit contents. `history.status: limited` means older changes were not scanned and counts may be incomplete; `history.shallow` is independent. Co-change analysis counts only commits touching at most 16 areas and reports omissions in `co_changes_skipped_commits`. If more than 4,096 distinct pairs are encountered, `co_changes_pair_limit_hit` is true and the pair list is empty.

`history.areas` groups changes by top-level directory or `(root)`. Repeat `--area RELATIVE_PATH` to group a nested module or an individual file separately. Each path belongs to its longest matching area; an area counts each touching commit once, including changes to paths later deleted. Compare the 30-, 90-, and 365-day counts by author category. `co_changes_90d` lists pairs touched together by at least two commits in 90 days, with counts by category. Co-changes suggest where to look; they do not prove a dependency.

Pass repeatable `--developer-email EMAIL` and `--automation-email EMAIL` with known Git author addresses after mailmap normalization. Unlisted identities remain `unknown`; the report does not expose addresses or infer identity from commit cadence. Use `development` counts to prioritize active modules when attribution is available. A long-unchanged file in an active area warrants inspection, not a claim that it is stale.

**Configuration.** Use `jq` for JSON and `yq` or a safe YAML parser for YAML. Use `ast-grep` to inspect Dockerfile instructions and declared Makefile targets without running recipes. Record Docker stages, base images, argument names, and entry commands; Make targets, prerequisites, and variable names; and CI jobs, rules, dependencies, includes, and variable names. For Compose, extract service and variable names with interpolation and environment-file resolution disabled. Distinguish declared values from computed configuration; report unresolved includes or generated targets and omit secret values.

**Unavailable tool.** Report the executable or module that is missing, link its installation instructions, and continue independent checks. Do not install software without approval or treat a skipped check as evidence.

## Entry-point reachability

At one pinned revision, inventory the module candidates and the entry points supported by the project: routes and controllers, startup and framework hooks, job registration and schedules, CLI tasks, and public exports. Follow the bindings transitively. Record an entry-to-module chain for positive controls. Check both imports and framework or configuration registrations; a test-only caller is not a production entry point.

In the scouting report, record the revision, module path, entry points and binding types checked, replayable command or selector, and unresolved references. Mark a candidate **no path from checked entry points** only when the traversal found none. If a known dynamic binding, external consumer, or missing input could reach it, mark **reachability undetermined** and name the gap. Keep both labels in the investigation report, not the canonical spec; neither label authorizes deletion.

## Local documentation links

Use `[section](#authorization)` for a heading on the current page, `[API](20_api.md#read-items)` for a heading on another page, and `[source proof](21_models.md#evidence-item-declaration)` for a generated proof on another page. For another service, use a relative path such as `../ruby-backend/20_api.md#read-items`. Run `validate.sh` in validation mode after moving or pruning a target; it reports a missing file as `broken link` and a missing fragment as `broken anchor`. In a specification, include explanatory links in a registered claim, not in unregistered prose. A navigational link does not replace that claim's own evidence IDs in `verify.json`.

## `docs/llm/verify.json`

```json
{
  "modules": {
    "api": {
      "repo": "../..",
      "revision": "HEAD",
      "reviewed": "1111111111111111111111111111111111111111",
      "paths": ["services/api"],
      "exclude": {"services/api/fixtures": "Test inputs, not shipped code"}
    }
  },
  "documents": {
    "api/21_models.md": {
      "covers": {"api": ["services/api"]},
      "evidence": {
        "item-declaration": {
          "kind": "quote",
          "module": "api",
          "file": "services/api/items.py",
          "text": "class Item:"
        },
        "api-symbols": {"kind": "symbols", "module": "api", "language": "python"}
      },
      "claims": {
        "declares-item": {"text": "The API source declares `Item`.", "evidence": ["item-declaration"]}
      }
    }
  }
}
```

- `modules` maps stable IDs to repositories and paths. Resolve `repo` relative to the documentation root. `revision` is the Git ref or commit to check; replace the example `reviewed` with the full commit ID actually reviewed. `paths` lists repository-relative prefixes in scope. Optional `exclude` maps repository-relative paths to nonempty reasons.
- `documents` maps documentation-root-relative Markdown paths to `covers`, `evidence`, and optional `claims`. `covers` maps module IDs to repository-relative path prefixes within module scope. `evidence` maps document-local IDs to records. Coverage does not establish correctness or imply that a newly added file was reviewed.
- Source citations and replay use the reviewed Git snapshot, not the working tree. Dates do not establish freshness. Before moving `reviewed`, inspect added, changed, deleted, and renamed paths and reconcile affected coverage, evidence, and prose.

| `kind` | Record fields besides `kind` | What it establishes |
|---|---|---|
| `quote` | `module`, repo-relative `file`, `text` (one or more complete lines, verbatim and without trailing LF) | One exact match at the reviewed commit. The checker reports the discovered range and rejects missing or repeated text. Line numbers are output only. |
| `symbols` | `module`, `language` (`python`, `ruby`, `typescript`), optional repo-relative `paths` within module scope, optional `tool` (exact analyzer version) | Parser-derived declarations and source locations. Use `typescript` for supported JavaScript and TypeScript sources. |
| `symbol` | `module`, `file`, `symbol` (qualified name), optional `backend` (`pyright` by default, or `java-lsp`) | One document symbol from the pinned file. `java-lsp` uses the `java-language-server` executable. |
| `symbol-tree` | `module`, `file`, optional `symbol` (qualified root), optional `backend` (same as `symbol`) | The declaration tree for one pinned Python or Java file or subtree. It does not establish call relationships. |
| `ast-call-loop` | `module`, `file`, `function` (top-level Python function), `call` (callee such as `commands.add_parser`), `values` (ordered string list) | The call takes its first argument from the first loop variable in a uniquely matched literal loop. The validator extracts the literal list/tuple and call statement from the pinned source. This is not a runtime assertion. |
| `markdown-quote` | `module`, `file`, `headings` (ordered heading titles), `anchor`, `text` (expected plain text) | An externally attested Markdown file contains a block quote immediately after `<a id="..."></a>` under exactly those headings. Matching text elsewhere does not count. |
| `artifact` | `module`, `file`, `phrase` (one exact, unique phrase) | What an attested human-created artifact says. It does not prove that the artifact's statement holds in code. |
| `edge` | `from`, `to` (module IDs), `anchors` (objects with `module`, `file`, and exact `text`, as for `quote`) | One static connection supported by the first (source) and last (target) anchors and the intervening binding anchors. A matching name alone is not a binding. |
| `path` | `edges` (ordered, contiguous `edge` IDs from the same document; each `to` equals the next `from`) | A chain of individually evidenced static connections, not runtime traffic. |
| `behavior` | `module`, `check` (trusted registry ID), `stdout` (exact observed output), optional `exit` (defaults to `0`) | Output and exit status for the isolated check at the pinned commit. |

For `behavior`, the operator supplies `--checks /absolute/trusted-checks.json` outside every source repository and the docs root. This trusted registry maps check IDs to argv arrays, for example `{"show-items":["python3","-m","services.api.check_items"]}`. The manifest can select a registered ID but cannot supply its command. The validator never executes commands from Markdown; on Linux it runs approved registry entries against the pinned checkout in an isolated `bwrap` sandbox. If the registry or sandbox is unavailable, replay fails.

For `artifact`, the operator supplies `--artifact-trust /absolute/trust.json` outside the source repositories and docs root. Format: `{"module":{"path/to/file":"<SHA-256 of its raw Git blob>"}}`. The operator adds an entry only after establishing the file was created by a human. Hashes bind that attestation to exact bytes; Git author metadata and model output do not establish origin. A move within the file keeps the phrase selector, but modified bytes require the operator to re-attest. A missing or repeated phrase fails.

`--render` emits each evidence block and factual claim as a complete Markdown section keyed by document path and ID. Claims have `text`, a nonempty `evidence` list of IDs from the same document, and an optional `kind` (default `fact`). `hypothesis` appears only in the report with its supporting evidence. Copy generated sections unchanged, including their delimiters:

```markdown
<!-- llm-docs: api-symbols -->
<generated section from --render>
<!-- /llm-docs -->
```

Validation requires each generated section to match. Never edit the generated body. A quote includes the pinned code in a code block; behavior evidence includes the isolated run output. Review that each claim actually follows from its cited evidence. Do not write unsupported factual prose outside these sections.
A checked numbered specification needs at least one factual claim with replayed evidence. Only frontmatter and section headings may be written outside generated blocks. Indexes and planning documents remain free-form; that exemption is not evidence for any claim.

## Parallel worker template

Give each documentation session one module ID, one pinned revision, and the allowed files with their original contents. Do not give it output from another worker as a source. Use this task:

```text
Document only the supplied module at the supplied Git revision.
Return a JSON array, with no Markdown or prose outside it.
Each item is one English factual claim and a nonempty array of evidence selectors.
Prefer a qualified symbol or symbol-tree for declarations and a supported AST
selector for code structure. Do not copy the matched code: replay extracts it.
Use a unique exact quote only if no structural selector fits. Never supply line
positions. For a human-attested Markdown block quote, supply the heading titles,
explicit anchor, and expected plain text. For runtime claims, identify the
observable behavior to the coordinator; the coordinator must replay an approved
check at the pinned revision before publishing the claim. Omit unsupported claims.
Do not generate commands, trust entries, manifests, expected output, or Markdown.
```

Complete response shape (the coordinator supplies `module`, commit, and IDs):

```json
[
  {"claim":"Catalog declares a check method.","evidence":[{"kind":"symbol","file":"src/catalog.py","symbol":"Catalog.check"}]},
  {"claim":"Catalog declares the Catalog.base and Catalog.inspect methods.","evidence":[{"kind":"symbol-tree","file":"src/catalog.py","symbol":"Catalog"}]},
  {"claim":"The policy says managers publish approved policy only.","evidence":[{"kind":"artifact","file":"policy.md","phrase":"Managers publish approved policy only."}]}
]
```

A quote selector is `{"kind":"quote","file":"services/api/items.py","text":"class Item:"}`. The same validator that renders the block searches the pinned file for a unique exact match and returns its text and observed location. A move within the file leaves the selector unchanged; after reviewing the new revision, regenerate the displayed location and revalidate.

In `10_overview.md`, the coordinator copies the generated section. Its executable selector is displayed alongside its output. For example, part of Pyright's replay of the `Catalog` tree is:

```text
class Catalog :1
  method base :2
  method inspect :5
  method check :8
```

A human-attested `policy.md` yields `Managers publish approved policy only.` plus its source position and digest. If that phrase is present twice, replay returns `phrase is ambiguous`; if the version was never attested, replay returns `no human attestation`. The coordinator publishes neither block after an error.
