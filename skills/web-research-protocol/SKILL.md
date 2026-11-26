---
name: web-research-protocol
description: "Use when a question needs multi-source, disputed, or decision-critical web evidence, when earlier searches returned noise, or when a research loop must be bounded; runs numbered search iterations with bounded recursion under Jev control, and states the fallback when Jev is unavailable."
---

# Jev-Governed Web Research v5

Resolve `SKILL_ROOT` to the absolute directory containing this installed `SKILL.md`; use that path for scripts and references.
Deep-mode validator: `$SKILL_ROOT/scripts/scout-research-state.py`.

## HARD GATE
- Jev governs the control map when available and authorized. Use its documented fallback when it cannot be used.
- Order: `jev_triage`, then `jev_requirements` and `jev_plan_review` when triage names development. Finalize the applicable plan or its documented fallback before querying.
- A snippet is discovery only. Every accepted claim quotes an opened source, online or offline.
- Every iteration ends with one recorded transition: `continue`, `refine`, `recurse`, or `stop`.
- Recursion caps: depth 2, two child branches per iteration. Budgets: standard 2 iterations and 8 queries; deep 4 iterations and 16 queries. An exhausted budget ends in a report; never extend it silently.
- A refusal, below-floor score, or inconclusive answer is a verdict, not approval and not unavailability. Change evidence or narrow the question; after the attempt limit keep the finding OPEN.
- Use Jev fallback if the tools are absent, calls are not permitted (including offline work), the call errors, or both an initial call and one 10 s retry time out. Never claim Jev approval.

## Current state and prerequisites
v5: bounded iterations and a deep-mode ledger validator. Online work needs a search tool or configured search provider and a full-page reader; Jev is optional. Python 3.10+ runs the validator and combined probe; Bash, curl, jq and mktemp run the SearXNG shell probe.
Select a provider explicitly; never use an unknown or paid fallback without approval. Optional notes: `$SKILL_ROOT/references/searxng.md` and `$SKILL_ROOT/references/deepseek.md`.

## Jev control map
| Decision | Jev call | Fallback when unavailable |
|---|---|---|
| Classify request and depth | `jev_triage` | Take depth from "Choose the depth"; record. |
| Essential questions | `jev_requirements` | One checkable item per essential question. |
| Iteration plan | `jev_plan_review` | Freeze the drafted plan after the plan self-check. |
| Source admission | `jev_search_relevance` | Prefer dated primary or official sources; require independent publishers where the claim needs independent support. |
| Transition, recursion spawn, provider switch | `jev_consult` choice | Ladder: uncovered question and budget -> `continue`; material sub-question and depth < 2 -> `recurse`; failed query or contradiction and budget -> `refine`; else `stop`. |
| Contradiction | `jev_consult` boolean | Keep both claims, mark the contradiction, `refine` if budget remains, else gap. |
| Final prose | `jev_text_review` | Check every claim has a ledger excerpt and every sentence a subject and predicate. |
| External delivery | `jev_anti_slop` | Check every claim against the ledger; report unverified ones. |
| Completion | `jev_acceptance` business and architecture | Apply the termination criteria and run the validator in deep mode; label the result self-accepted, not Jev-accepted. |
| Owner changes the question | `jev_reaim` | Restart with the new question and depth; record the change. |

### Example Jev payloads (check installed tool help)
```
jev_triage {"request":"<owner text>","topics":["<topic>"],"evidence":[{"kind":"user","quote":"<exact line>"}]}
jev_requirements {"request":"<same>","items":[{"text":"<checkable item>","source":"<exact line>"}]}
jev_plan_review outline {"phase":"outline","steps":[{"id","summary","requirement"}],"evidence":[...]}; then detail per step {"phase":"detail","plan":"local://<slug>-plan.md","topic":{"id","section","paths","requirement"},"evidence":[...]}; then finalize {"phase":"finalize","plan":"local://<slug>-plan.md","evidence":[...]}
jev_search_relevance {"query":"<question>","candidates":[{"title":"...","url":"...","evidence":"<excerpt>","reason":"..."},{"title":"...","url":"...","evidence":"<excerpt>","reason":"..."}]}
jev_consult {"mode":"choice","question":"<one decision>","context":"<coverage, depth, budget>","alternatives":[{"label":"continue","meaning":"..."},{"label":"refine","meaning":"..."},{"label":"recurse","meaning":"..."},{"label":"stop","meaning":"..."}],"evidence":[{"kind":"ledger","quote":"<exact ledger line>"}]}
jev_text_review {"text":"<exact synthesis>","rules":[{"class":"clarity","rule":"<exact rule>","scope":"text"}]}
jev_anti_slop {"artifact":"<exact text>","language":"<lang>","register":"<register>","purpose":"<purpose>","audience":"<audience>","rules":[...],"claims":[...]}
jev_acceptance {"aspect":"business|architecture","claim":"<asked and achieved>","evidence":[{"kind":"execution","quote":"<command and output>","source":"<command>"},{"kind":"code","quote":"<installed body>","source":"<file>"}]}
jev_reaim {"interjection":"<verbatim>","evidence":[{"kind":"user","quote":"<same>"}]}
```

## Choose the depth
- **Fast** - one navigational lookup or one known document; use `web_search`/`read` directly and do not open this skill.
- **Standard** - focused multi-source answer; 2 iterations, 8 queries, 2-8 sources, claim table in `synthesis.md`.
- **Deep** - contested or long-form analysis; 4 iterations, 16 queries, depth 2, `research.json`, validator.

## Iterations
State: `research.json` in deep mode; a claim table in `synthesis.md` in standard mode. Root question `R0`; essential questions `Q1..Qn`.

Each iteration `I<n>` runs five steps and then closes:
1. **Plan.** At most 3 queries, one per uncovered essential question; one concept per query. In `I1`, use the first planned query to check that the selected transport returns relevant titles.
2. **Search and status.** Record queries as `useful`, `empty`, or `irrelevant`. For failed transport, record the failure cause separately from the result status; failed transport does not show an absence of evidence.
3. **Admit and read.** When at least two candidates exist and Jev can be used, send them to `jev_search_relevance`; otherwise apply source admission rules and record the limitation. Open admitted pages and extract atomic claims with exact quotes and locators.
4. **Update the ledger.** Add sources, claims, contradictions, gaps, and confirmed dead ends. Close criterion: at least one ledger delta and every query has a status. An iteration that adds nothing is a failed iteration.
5. **Transition.** Record the Jev choice or the deterministic fallback: `continue` plans new queries; `refine` rewrites a failed query or switches to an authorized provider; `recurse` opens a child loop; `stop` goes to Termination.

A below-floor transition stops the iteration: report the uncovered question as a gap and keep the transition OPEN. Do not retry the same framing.

## Recursion
Recursion is a child loop for one material sub-question that the root scope requires.
- Spawn only when the recorded transition is `recurse`, depth is below the current cap, and fewer than two children opened in this iteration.
- Child identity `Q<parent>.<k>`, own 2-query share, one iteration, the same control map.
- Child return is exactly one of: a supported claim, an explicit gap, a contradiction. A child never returns `need_more`.
- The parent resumes at its transition with the child result in the ledger. A question cannot recurse twice; use `refine`.
- Depth 2 cannot spawn. Root depth is 0.

## Termination
Stop when any holds: every essential question has a supported claim or a recorded gap; no material sub-question remains; two consecutive iterations add no ledger delta; the budget is exhausted.

`done` requires every essential question supported and, in deep mode, validator `open_gaps: 0`. Otherwise report `need_more` with the exact gaps and the stop reason. A budget stop reports what was not covered and never extends itself.

## Fallback ladder
Trigger: use the HARD GATE conditions; a refusal or below-floor answer is not a trigger.
1. Append `{"step","decision","rule","at"}` to `jev-fallback.jsonl` for every fallback decision. In standard mode write the same line in the synthesis header.
2. Apply the fallback rule from the control map; use deterministic substitutes only.
3. Halve the budget: standard 1 iteration and 4 queries, deep 2 and 8; depth 1; no provider switch beyond the configured chain.
4. If Jev answers again, resume at the next decision. Earlier fallback decisions stay marked and never become approved.
5. State why Jev could not be used, that the fallback rules were applied, and that there was no Jev approval. A refusal follows the HARD GATE instead.

**Offline or network disallowed.** Use supplied or otherwise authorized local copies only. Record each full document read as `direct` retrieval, retain the original URL when known, and note the local locator and actual coverage. Do not fabricate required ledger fields; if a required original URL is missing, report the structural limit separately from what the local material supports. With no adequate evidence, report `need_more` and name the missing sources. Do not probe providers or submit evidence to external review tools.

## Search discipline
| Rule | Do | Why |
|---|---|---|
| Length | 2-6 significant words | Long queries dilute ranking |
| One concept | One fact per query | Mixed intent returns mixed pages |
| Operators | `site:`, `-site:`, `"exact phrase"`, `after:YYYY`, `lang:en` | Engines parse them; DeepSeek forwards them |
| Escalation | Rewrite one concept or switch provider; do not page deeper | Relevance degrades with depth |

Use English for technical topics and Russian for Russian law and local names; add `after:` for prices, releases, and policy; request 10-20 results.

DeepSeek ranking fields are discovery hints, not evidence; a `summary` is a snippet until the page is read. Treat search, fetch and probes as potentially billable.

## Deep ledger
```json
{
  "version": 3,
  "task": {"query": "...", "mode": "deep", "as_of": "YYYY-MM-DD", "success_criteria": "..."},
  "questions": [{"id": "Q1", "text": "...", "essential": true}],
  "queries": [{"id": "R1", "question_id": "Q1", "method": "search", "text": "...", "goal": "...", "status": "useful"}],
  "sources": [{"id": "S1", "url": "https://...", "title": "...", "publisher": "...", "source_type": "primary", "published_at": null, "accessed_at": "YYYY-MM-DD", "query_ids": ["R1"]}],
  "claims": [{"id": "C1", "question_id": "Q1", "text": "...", "material": true, "requires_independent": false, "confidence": "high", "evidence": [{"source_id": "S1", "quote": "exact excerpt", "locator": "section/page"}]}],
  "contradictions": [],
  "gaps": [],
  "verdict": "done"
}
```
Enums: `mode` is `standard|deep`; `method` is `search|direct`; `status` is `useful|empty|irrelevant`; `source_type` is `primary|secondary|reference|community`; `confidence` is `high|medium|low`; `verdict` is `done|need_more`. `jev-fallback.jsonl` is a sidecar; the ledger schema stays fixed.

## Failure modes
| Symptom | Cause | Fix |
|---|---|---|
| An iteration closes without a recorded transition | The loop is uncontrolled | Record the Jev result or the deterministic fallback before any further query |
| Recursion goes deeper than 2 | Budget leak | Close the child as a gap and return to the parent |
| Fallback fires on a refusal | A verdict read as an outage | Return to the HARD GATE; keep the finding OPEN |
| A fallback decision is reported as approval | False approval | Label it and reopen the decision |
| The transition repeats the same framing | Brute force | Narrow the question or add evidence; stop at the attempt limit |
| Top results are topical noise | Sentence-like query or weak engine | Rewrite with operators or switch provider; mark `irrelevant` |
| Two sources share a publisher | Syndication counted as independence | Add an independent source or lower the claim |

## Session mistakes
None recorded.

## Scripts
| Script | Type | Purpose |
|---|---|---|
| `$SKILL_ROOT/scripts/scout-research-state.py <research.json> [synthesis.md]` | offline | Validate deep-mode artifacts without network access. |
| `$SKILL_ROOT/scripts/scout-web-search-health.py [--role ROLE] [--searxng-endpoint URL] [--probe-deepseek]` | optional | JSON health report; no network by default. `--probe-deepseek` requires `DEEPSEEK_API_KEY` and may bill. |
| `$SKILL_ROOT/scripts/scout-searxng-health.sh [endpoint] [query]` | optional | Probe an unauthenticated SearXNG JSON endpoint supplied explicitly or via `SEARXNG_ENDPOINT`. |

## Self-check before yielding
- Jev triage, requirements, and final plan precede query 1, or the fallback is logged.
- Every iteration closed with a recorded Jev or fallback transition.
- Recursion depth <= 2; each child returned a claim, gap, or contradiction.
- Budget respected; the report names the stop reason.
- Every material claim quotes an opened source.
- No fallback decision is presented as Jev approval.
- Deep mode `done`: validator `ok: true`, `synthesis_checked: true`, `open_gaps: 0`; otherwise report limitations.
