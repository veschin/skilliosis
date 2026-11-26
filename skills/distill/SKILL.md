---
name: distill
description: "Use when research results must be saved as a facts-only artifact — after a research session with an agent, when an agent returned a pile of findings, or the user says \"distill\" / \"дистиллят\" / \"сделай артефакт по фактам\" / \"сохрани факты\". Produces a distillate file: facts, numbers, verbatim quotes, URLs, commands only — no opinions, no conclusions, no recommendations, no invented anything; enforced by a mechanical gate."
---

# Distill - facts-only artifact from research

Turns a research session's material into ONE facts-only artifact. The user invokes this when
an artifact must be born from research; the agent guarantees: facts and quotes only, every
claim sourced, no personal opinion, no invented content. Any claim that cannot be sourced is
marked NOT FOUND / [unverified] / [GAP] or omitted - never filled in.

Set `SKILL_ROOT` to the absolute path of the installed directory containing this `SKILL.md`.

## HARD GATE (mechanical, before delivery)

Run `"$SKILL_ROOT/scripts/check.sh" <artifact>` - it MUST exit 0. It
fails on: missing sections; session-internal URIs (`agent://`, `artifact://`, `history://` -
they die with the session and are not reproduction); opinion wording (best, ideal,
recommended, optimal, perfect, superior, лучш, идеальн, рекоменд, оптимальн, важн, ключев,
критичн); FINDINGS items without a provenance label. Every hit is fixed (rewrite neutrally or
anchor to a quote) and the check re-runs. No clean exit, no delivery.

## Content discipline (every line of the artifact)

- One fact = one verbatim quote from one source. Verbatim = byte-exact; the source is named
  (path / URL / the user's verbatim words). A paraphrase is never presented as a quote.
- Every claim carries a provenance label: QUOTE (verbatim + source) / OBSERVED (named tool
  output) / MEASURED (stand + method + reproduce commands) / DERIVED (arithmetic shown) /
  NOT FOUND (searched and absent, stated explicitly).
- Options are listed as options, never as verdicts. No "recommended", no "лучший вариант".
- A number without a source is a question, not a value. No invented numbers, citations,
  paths, commands, or outputs.
- Uncertain -> [unverified] / [estimate] / [GAP], or omitted.
- Session-internal URIs are never reproduction: every cited agent output is persisted as a
  file next to the artifact before delivery.
- Working language: the user's language (default Russian); quotes stay in the original.
- No internet where the user forbade it; no claims beyond the material given.

## Steps

1. SCOPE: the user names the material (session findings, agent reports, files, URLs) or it is
   the current session's research. Topic slug and location: default
   `<cwd>/research/YYYY-MM-DD-<slug>-distillate.md` (folder created if absent); the user's
   named path wins. If the file exists, create `<slug>-2` - never overwrite without the
   user's word.
2. COLLECT: persist every agent output that will be cited as files next to the artifact.
3. EXTRACT: walk the material; record each fact with its verbatim quote and source; classify
   provenance. Everything without a source is discarded or marked NOT FOUND.
4. WRITE: the artifact in the Registered Report skeleton (below), nothing else.
5. GATE: run `"$SKILL_ROOT/scripts/check.sh" <artifact>`; fix every hit; re-run until exit 0.
6. REPORT: full path, what was verified, what remains unverified.

## Format (Registered Report skeleton)

1. REGISTRATION - question; method; sources (paths/URLs); inclusion/exclusion criteria.
2. FLOW - considered: N -> screened out: N (reasons) -> included: M.
3. FINDINGS - numbered; every item cites its source and carries a provenance label.
4. THREATS TO VALIDITY - where this could be wrong or unrepresentative.
5. VERDICT - useful | useless, one line; locked binary, a format element, not free opinion.
6. REPRODUCTION - files read, commands run.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Artifact carries opinions ("важно", "лучший", "recommended") | Extraction without the gate | check.sh before delivery; rewrite neutrally or anchor to a quote |
| Findings cite session URIs | Reproduction not persisted | persist agent outputs as files first |
| Number without a source | Invented or remembered value | a number without a source is a question, not a value |
| Paraphrase presented as a quote | Sloppy quoting | verbatim = byte-exact; paraphrase is DERIVED or dropped |
| Missing sections | Premature completion | the gate fails; fill all six |

## Current state

The Registered Report skeleton and facts-only rules are adapted from the `architect-partner` distillation procedure.

## Session mistakes

- none yet

## Scripts

| File | Purpose |
|---|---|
| `$SKILL_ROOT/scripts/check.sh` | Hard gate: required sections, banned session URIs, opinion wording, missing provenance labels. Exit 0 = deliverable. |
