---
name: llm-docs
description: "Use when documenting how a repository or service actually works, recovering missing facts in docs/llm/, or refreshing that reference after source changes."
---

# LLM Docs v3

HARD GATE: Publish only claims supported by replayed sources. Do not call a slice a repository audit, overwrite existing docs, or edit a frozen PRD without explicit approval.

Write `docs/llm/` in English. Specs describe implemented code; the PRD records approved intent. Resolve `<skill-dir>` to the folder containing this `SKILL.md`. Use [templates.md](templates.md) for layouts and the manifest schema.

## Current state

2026-12-02: One read-only validator, two scopes: declared slice by default, whole-repository checks with `--repository-wide`.
2026-12-17: Before writing the first page, read [quickstart.md](quickstart.md). It is the short, mandatory runbook for local and limited models; open `templates.md` only for schema details missing there.

## First page checklist

1. Read [quickstart.md](quickstart.md) before creating any page.
2. Write behavioral claims into `verify.json` before writing page text; a namespace quote or "X exists/is defined" claim is invalid.
3. Build the page only from frontmatter, headings and complete `--render` blocks.
4. Fix validator errors in the manifest and re-render; never delete prose, pages, links or claims, and never use `rm`, `sed -i` or ad-hoc rewrite scripts to clear errors.

## Choose the scope

| Starting state | Action |
|---|---|
| Empty project, no `docs/llm/` | **SEED:** Draft the PRD from the owner's input; only freeze it with approval. Create the index and roadmap. |
| Existing code, no `docs/llm/` | **RETROFIT:** Survey and document implemented behavior; draft the PRD separately for owner approval. Do not infer approved product intent from code. |
| Pre-v3 documentation | **MIGRATE:** Follow [migration](templates.md#migration). Preserve existing facts and note those that cannot be replayed. |
| v3 documentation | **RECONCILE:** Read the index, handoff and TODO if present. For changed code, start with `bash "<skill-dir>/scripts/validate.sh" --drift-only --against-head` and review only affected scope. This is a committed-source diff, not validation. |

## Collect, then publish

1. **Inventory first.** Pin the source commit. List tracked paths with Git at that commit; use `scout-repo.py` to group investigation, not to decide what exists at the pin. Give each in-scope path an owning slice or a specific exclusion reason. Record pending and unreadable paths outside canonical specs. For a full audit, start with every tracked path outside the docs root. Keep the scout report outside the worktree.
2. **Read one small slice.** Trace entry points and bindings through implementation, relevant configuration and tests. Enumerate source units before writing summaries: operations, state transitions, permissions, defaults, overrides, validation, errors, side effects and external contracts where present. Read both sides of any binding that matters. Split a dense slice by source unit; carry the unprocessed units forward rather than capping the number of facts.
3. **Record and reconcile.** Put each distinct supported fact in `verify.json` under its owning page, with the conditions and exceptions that change its meaning. A claim must state a trigger or condition and its outcome (effect, default, override, validation, error or state change). A declaration name, namespace quote, or wording such as "X exists" or "X is defined" is not a claim. Each source unit ends with claim IDs, a specific reason it adds no distinct fact, or a named gap with its next check. Keep this scratch inventory outside canonical docs. Do not count a covered directory, symbol list, test source, or code comment as proof of runtime usage. Use [selector rules](templates.md#evidence-manifest) to register evidence. Record statically visible conditions as code facts; use an operator-approved isolated check for claims about observed behavior.
4. **Replay one page before expanding.** Write only frontmatter, headings and manifest entries; run `--render` and apply the complete returned blocks without editing their contents. Preserve existing layout and unrelated blocks. The preview checks links against regenerated blocks without writing files. Run validation without `--render` to check the actual files; fix failures before the next page. When validation reports `prose outside generated claims`, move that prose's facts into real `claims` in `verify.json` and render again; never delete the prose, the page, links or claims to make the validator pass, and never replace content with a stub claim to reach zero errors. Forbidden shortcuts include `rm` on docs, `sed -i`, and ad-hoc scripts that strip or rewrite document text. If old prose lacks evidence, keep it in the recovery material or leave the migration unfinished; do not silently drop it or republish it as fact. Never substitute a worktree line number for a pinned selector.
5. **Review in both directions.** Use the [review checklist](templates.md#review-checklist): claim to source catches overstatement; source to claim catches omissions. For a repository-wide publication, have an independent reviewer do both against the pinned source, record a claim review receipt, and run `--repository-wide`. Report unresolved units or missing review as incomplete; do not promote a passing slice to a repository-wide result. Commit the docs and manifest together when authorized.

For parallel work, [use the worker template and unit check](templates.md#parallel-worker-template). Assign files, unit IDs and the pinned revision before dispatch. Compare returned IDs with the original list before importing claims; omitted and pending units stay open. Only the coordinator writes canonical files. Do not treat worker output or scout reports as evidence. Run local tool trees serially through the resource scope.

## Validate and replay

```bash
bash "<skill-dir>/scripts/validate.sh" --render
bash "<skill-dir>/scripts/validate.sh"
bash "<skill-dir>/scripts/validate.sh" --repository-wide
```

Run from the Git root (default docs root `docs/llm`), or pass `--root DIR`. Validation is read-only. Add `--external-links` if there are HTTP(S) links; required unchecked links fail. If needed, supply the operator-owned `--checks` registry or `--artifact-trust` file, outside all source repositories and the docs root. See `--help` for options and [the manifest reference](templates.md#evidence-manifest) for prerequisites and evidence formats.

`--repository-wide` checks committed local `HEAD`: paths outside the documentation root must be in a local module, and non-excluded source must still match its reviewed snapshot. At least one reference page must exist. Every reference page must have registered evidence and be reachable from `00_index.md`, directly or through other local pages. This mode does not validate uncommitted source, prove that coverage prefixes capture every fact, or decide whether a claim follows from a citation.

## Preserve project state

- Never replace an existing `docs/llm/` tree. Specs and the source changes they describe belong to the same project change; pin evidence to an existing reviewed tree, not a predicted commit.
- Never edit a frozen PRD without explicit approval in this session. Report implementation drift and add a roadmap epic. Keep new or unverified intent out of specs.
- Only check off a TODO with an `Evidence:` line naming the executed check and observed result. Move completed batches to the devlog; never edit old devlogs. Rewrite the handoff; add lessons only for measured failures.

## Failure modes

| Symptom | Action |
|---|---|
| Missing or ambiguous source quote | Read the pinned blob. Choose a uniquely delimited excerpt or a supported selector; otherwise leave a gap. |
| Replay succeeds but wording is stronger than the source | Narrow the fact to the observed branch, binding or configuration; verify the stronger assertion separately. |
| All paths are covered but a branch is missing | Reconcile source units against claim IDs. Merge only equivalent facts, not distinct outcomes. |
| Validator or approved checks unavailable | Report the missing prerequisite and keep the affected slice unverified. |
| `prose outside generated claims` | Move the stated facts into `claims` in `verify.json`, re-render and replace the blocks. Never delete the prose or page. |
| Validation passes with only a namespace or "X exists" claim per page | The page is a stub, not done. Enumerate the source units and add behavioral claims with conditions and outcomes. |
| Tempted to `rm`, `sed -i`, or rewrite docs with a script to clear errors | Stop. Fix the manifest and re-render; report any unresolved gap instead of hiding it. |

## Session mistakes

- A duplicate claim ID silently discarded a fact; the manifest parser now rejects duplicate keys.
- Narrow module scopes and renaming a specification hid gaps from slice validation. Use the repository-wide gate for a whole-repository claim.

## Scripts

| Script | Use |
|---|---|
| `python3 "<skill-dir>/scripts/run-limited.py" -- COMMAND ...` | Resource scope for local tools; see [scout prerequisites](templates.md#scout-report). |
| `python3 "<skill-dir>/scripts/scout-repo.py" .` | Read-only inventory and history leads. |
| `bash "<skill-dir>/scripts/validate.sh" --help` | Run or preview coverage, Markdown and evidence checks through `validate.py` and `markdown.lua`. |
| `python3 "<skill-dir>/scripts/symbols.py" --backend BACKEND` | Inspect declarations from a JSON file-to-text map; run through the resource scope. Uses `lsp_symbols.py`, `symbols.cjs` or `symbols.rb` as needed. |
| `bash "<skill-dir>/scripts/backfill-dates.sh"` | Add missing dates during migration; writes to specs. |
| `bash "<skill-dir>/scripts/check-resource-scope.sh"` | Readiness probe for the resource scope; normally run by the catalogue manager. |

Self-check: every canonical claim follows from replayed evidence, no slice is presented as complete repo coverage, and existing docs and frozen intent are preserved.
