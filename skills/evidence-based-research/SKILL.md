---
name: evidence-based-research
description: "Use when asked to conduct evidence-based research, compare solution hypotheses with controlled checks, verify external evidence, or deliver reproducible research artifacts and reports. Skip one-off lookups."
---

HARD GATE: publish only claims tied to replayed evidence. A downloaded document proves what it says, not that it is true; a passing replay proves integrity, not entailment. Keep unresolved material claims and workflow commentary out of the report; tell the owner separately about material gaps.

Resolve `SKILL_ROOT` to the absolute directory containing this `SKILL.md`. Run `python3 "$SKILL_ROOT/scripts/research.py" --root DIR …` with Python 3.10 or later. HTTP(S) capture needs curl; importing or replaying PDF needs `pdftotext`, and HTML or DOCX needs Pandoc. Plain text, Markdown, CSV, and JSON need only Python.

By default, use `~/.config/evidence-based-research/studies/<study>/` for protocols, reports, source snapshots, audits and repeat runs. Honor an explicit project output path. Use one writer per study. Keep study data out of the skill repository. Never expose private inputs or archives by default.

Use this workflow as the single entry point when the request covers research through delivery. Do not start separate `researcher`, `web-research-protocol` or `distill` workflows for the same study. Use their standalone workflows for narrower requests that stop at proposing alternatives, finding web sources, or extracting facts from an existing result.

## Run the protocol

1. **Intake and plan (0–2).** Open `$SKILL_ROOT/RESEARCH_PROTOCOL_PROMPT.md`; it is the checklist and the method. Run `init --protocol`. The CLI pins the prompt in the study and generates `protocol.json`. Record exact owner wording, authorized scope, input boundaries and the deliverable. Present the plan and open decisions before executing it. Outline approval does not authorize execution.
2. **Discovery and preregistration (3–4).** Screen mandatory criteria separately from preferences. Keep searches, exclusions, unknowns and stopping reasons. Use `source … --planning` only for discovery material or inputs gathered before outcomes. Complete `design.json` (`problem`, alternatives and selection when applicable, `method.kind`, `procedure`, `criteria`, `controls`). Leave both alternative arrays empty only when no comparison is applicable and the checklist explains why. Record the closest rival, disconfirming observation, limits and negative cases before running `protocol freeze`. Do not collect decision-bearing outcomes before the freeze.
3. **Evidence and challenge (5–6).** After freezing, run only authorized, bounded checks. Keep raw inputs and output, including failed runs, missing observations, exclusions and contrary findings. Replay calculations. Test a plausible assumption that could reverse a material conclusion where feasible. Link each material claim to evidence and record what the evidence does not establish. Do not fetch secret URLs, use browser sessions by proxy, or bypass access restrictions. Import authorized browser exports as local files.
4. **Review and release (7).** Run `check`, then `render llm > DRAFT.jsonl` or `render human PROSE.md > DRAFT.md`. Run `protocol review DRAFT` to pin the exact rendered file. Complete the release checks against those bytes: inspect claim support, the registered criteria, coverage and disclosure separately. Run `protocol release DRAFT > FINAL` with a different output path. `render` creates a candidate; `release` emits only the reviewed bytes. Audit each format separately.

   `protocol review` creates one `P7.05` row per applicable frozen A2 check. The CLI verifies the plan seal separately. Keep the generated `criterion_id`, `obligation` and `expected_observation`; fill the actual observation and its evidence locator. Set `disposition` to `met` only when verification of the released revision is complete. Record the research finding separately in `outcome`: `met`, `not met` or `not assessed`. Report material negative results and gaps. Do not mark an applicable criterion `not applicable` at release; a scope change needs a revision. For older drafts with one summary row, run `protocol review` again on the same bytes to expand A2 without discarding other release checks.

   For P7.10, record acceptance only after the owner explicitly accepts that delivered revision. Match its report digest and revision to the receipt key in `protocol-lock.json` under `releases`. Run `protocol accept RECEIPT_ID OWNER-QUOTE.txt --locator OWNER_MESSAGE` with the exact approving wording in a private UTF-8 file and the original message reference. The CLI records the attestation against that receipt; neither `review` nor `release` establishes acceptance, and the CLI does not authenticate the message. Do not copy a previous acceptance to a correction. For a legacy note in `P7.10`, use the original owner message and the matching receipt before reviewing a different artifact; the note alone is not migrated.

Work in `protocol.json`, not `protocol-lock.json`. Under each rule ID keep at least one row. For repeated obligations, use one row per actual entity or result; add uniquely numbered IDs such as `P3.09.1` and `P3.09.2`. Fill `obligation`, `procedure`, `expected_observation`, `actual_observation`, `evidence_locator`, `disposition` and `revision`. For `not applicable`, record the concrete reason. For `not met` or `not assessed`, record what failed or which observation is missing and reflect material limitations in the result. The CLI verifies presence, revisions, artifact identity and replay. It cannot verify that a free-text locator supports the wording or that every case was instantiated.

For each correction, preserve the original study and identify the affected result, obligation and expected improvement. Run `protocol revise NEW_DIR "reason" --affected P4.01`, repeating `--affected` for each affected rule. Use `--input S1` to copy a pinned source without its evidence records. Use `--reuse-evidence E1` only for an unaffected quote or calculation whose source, selection and method still apply. The CLI copies its source, replays the selected evidence in the new directory, and records the reused IDs. A replay failure prevents the new revision from being created. Old claims, evidence evaluations, release checks and acceptance are not carried forward. Edit and freeze the new plan, rerun affected checks and record observations for the new revision. For an audit-and-repeat request, freeze the initial results and correction list before applying the changes.

New revisions keep byte-exact snapshots of the immediate predecessor's evidence ledger, protocol record and lock, together with the predecessor history already available in its local archive. `check` verifies the retained chain and `pack` verifies and includes it without needing earlier directories. Archives made before chain retention are checked only as far as their stored history extends. This is not a replay of earlier sources or releases; keep the original studies to replay those. The local bundle may include previous private notes, source metadata or acceptance text; review it separately before disclosure.

In the audit, name a concrete observation that would distinguish each live alternative from its closest rival. A sequential success cannot establish the behavior under contention. Publish a failure window inferred from source as an inference unless the failure was observed; for mixed outcomes, preserve categorical traces and separately replay the numerical summaries.

For decisions based on a model, rerun a plausible assumption that could reverse the ranking and preserve both results. A named control counts only when the model enforces its measurable limit. Report any decision reversal and the conditions that caused it.

For cross-layer success claims, define the acknowledgement point and verify the actual state visible to its consumer at that point. Identify work still in flight, state that could remain uncertain after an error, and which versions actually coexist. Do not equate an upstream success signal with downstream correctness or infer rollback from a failed acknowledgement.

## Reuse MA at the method boundary

MA is the optional `metacognitive-autonomy` method catalogue. If you have an authorized checkout, verify each selected catalogue against that checkout's `datasets/catalogue-lock.json`. Read only the matching archetype. Preserve the catalogue digest and archetype ID in the working protocol; MA examples are design inputs, never observations from the current study.
Read `TZ.md` FR-11–FR-12 and FR-20–FR-25 from that MA checkout. For technical alternatives also read `dogfood/07-research-options/template.json`. Use `no_match` for the clear but uncovered part of a request and `unknown` only for unresolved meaning or selection. Record the exact source locator, archetype ID, verified digest and scope whenever MA material is used.

- **Discovery and screening:** in `datasets/engineering-intake/archetypes.json`, use outcome `candidate_list` from `alternative_discovery` to require a source and a fit note per candidate, then use `eligibility_screen` to distinguish pass, fail and unknown for each mandatory criterion. A preferred feature is not a mandatory filter. Do not rank a discovery-only list.
- **Comparative design:** use `comparative_evaluation` in the same catalogue. Register common conditions, measure, units and a source or test for each candidate/measure pair. If comparable published observations answer the question, use them; otherwise design a controlled test. Mark non-comparability in the working record and do not rank incomparable results.
- **Completion and measurement:** use `process_controls` and outcome `observed_process_performance_reported` from `performance_report` in `datasets/framework-design/archetypes.json`. Check both sufficient- and insufficient-evidence cases; record population, observation window and missing values separately from zero. Recompute the result from registered inputs within the predeclared rounding or tolerance.
- **Boundary:** MA intake formalizes the request. The research protocol owns execution and publication. If the optional MA checkout is absent or its catalogue hash differs, continue under the protocol without importing it and record the reason.

## Build the evidence package

- `source S1 INPUT --authority primary`: capture a public HTTP(S) URL or local file. Use `--origin` for a public citation or neutral file name, `--format` to override format detection and `--sha256` for a publisher digest. The tool retains original bytes and normalized text, deduplicated by SHA-256, with URL, retrieval time and declared authority in `evidence.json`. Text types are UTF-8; HTML/DOCX use Pandoc and PDF uses `pdftotext`. If extraction distorts a table, cite the matching row with headings, units, conditions and caption or select unambiguous original prose. Scanned material requires checked transcription; retain the original.
- `quote E1 S1 12-15`: generate the verbatim quote from inclusive extracted-text line positions. Use a single line as `12`. Never type a quotation into the ledger yourself. Keep page/section names in the citation origin or statement if needed for access to the original.
- Before `protocol freeze`, register each paired calculation in `design.json`: for `stats E2 S2 candidate --baseline control --unit ms --pair-id observation_id`, set `method.paired_stats` to `{"E2":{"column":"candidate","baseline":"control","unit":"ms","pair_id":"observation_id"}}`. Add `baseline_pair_id` if the reference IDs were recorded independently, and pass `--baseline-pair-id` with the same column. The CLI rejects changes to registered columns or units, including a switch to an unpaired calculation under the same ID. Do not carry the old calculation into a revision that changes its specification. IDs must be unique, nonblank and match exactly when recorded independently, including in omitted rows. A single shared ID does not verify how the inputs were joined. Check unit, conditions, and outcome comparability separately. Previously saved results still replay.
- Before `protocol freeze`, register exceptions to the default missing-data rule in `design.json`, for example `method.missing_data: {"E2": "omit"}`. An unlisted ID uses `reject`. Pass `--missing omit` only for an ID registered with `omit`; a different flag is rejected. To change the rule, revise and recalculate instead of carrying the old evidence. `omit` counts blank or whitespace-only cells separately from numeric zero and reports omitted rows. It excludes incomplete pairs from both groups and their differences. Invalid or nonfinite values still fail. An empty usable sample has `n=0` and no estimate.
- `stats` output and both rendered formats show `observations.total` (CSV data records), missing cells by numeric column, and `omitted` (excluded records). `n` counts observations actually used; in a paired calculation the unit of analysis is a complete pair. Strict results have zero missing and omitted records. Rendering does not rewrite the evidence ledger or existing release artifacts.
- `claim C1 'Exact bounded statement' E1 --kind observed`: record the wording separately from the evidence. Use `measured` for stats-backed claims, `derived` for explicit calculations, and `inference` for reasoned implications marked as such in prose. Do not substitute authority labels for source verification.
- `check`: rehash snapshots, re-extract text from original bytes, replay citations and calculations, and verify release receipts and report snapshots. For releases with a pinned evidence ledger, replay that ledger separately from the active one. Older receipts without a pinned ledger still verify the report, but cannot independently replay the historical evidence. Check semantic support and scientific design separately.
- For receipts with a versioned audit, `check`, `pack`, and `protocol accept` validate each receipt's release checks and A2 observations against its frozen plan, even when multiple reports share the same study snapshot. Legacy receipts retain their original integrity checks. This structural validation does not establish that the recorded observations are true.
- For plans sealed with numeric-rule enforcement, replay also checks the registered missing-data and pairing rules before rendering, release, and archive creation. The same check applies to historical evidence pinned under such a plan. Older plans still replay without this additional check.
- `pack /local/path/sources.zip`: local ZIP of snapshots, manifests, the current reviewed artifact, and every artifact with a release receipt. New receipts pin the release checks, report hash, and exact evidence ledger with the evidence collection and analysis checks; the archive includes their registered source snapshots. A receipt records passage through the local release gate. The archive may contain private owner messages recorded separately by `protocol accept`; do not disclose the archive or local working notes without separate authorization and disclosure review.

## Human and machine artifacts

- **Human:** use the supplied document as the structure and style reference; otherwise use a restrained technical report: title, glossary before the introduction, introduction with purpose and scope, method, results, conclusions and evidence. Do not claim compliance with a specific GOST edition without checking it. Prefer headings, simple bullet lists, flat tables where needed and fenced code. Avoid raw HTML, custom containers, local paths and manual numbering tricks. No production notes, TODOs, status text, filler or apologetic language. Use precise scope and conditions in results instead of omission that would mislead. Keep terminology in the glossary, not repeatedly in the text.
- **LLM:** one JSON object per claim with fields `id`, `kind`, `statement`, `evidence`. Preserve evidence IDs and the exact quote or recalculated result. Omit filler and duplicate narration. Treat this as a local artifact until disclosure is reviewed.
- Both formats reject recognized workspace locators, private-key headers, and recognizable GitHub and GitLab token strings before emitting the artifact; release rechecks the exact artifact. The error does not print the matching text. Keep verbatim captured evidence local; for a deliverable select a safe excerpt or use a redacted example clearly identified as such. Inspect claims, quotations, source labels, code, and metadata separately for other sensitive material and authorization. Passing the local check does not authorize disclosure.
- Put `[C1]` references in prose, not inside fenced examples. Remove workstation paths from the whole document, including commands. An example in the report must work with neutral relative paths or explicit inputs.
- Optional Jev: when installed, configured and permitted, use the host route to fact-check the exact draft and claim inventory with verbatim source excerpts. For external deliverables use the available anti-slop review when applicable. Never send private excerpts without authorization. Local verification stays mandatory even when Jev is used; absence or inconclusive verdict does not become approval. Honor any host-mandated checks.

## Current state

Use `init --protocol` for new studies. Plain `init` and previous archives retain integrity-only replay.

## Failure modes

| Symptom | Action |
|---|---|
| Search hit or paraphrase is cited as original | Open the primary source; generate a quote from the archived text and compare it with the original. |
| Citation replays but does not support the stated conclusion | Narrow the claim; capture contrary evidence and add the scope or condition. |
| Sample mixes unmatched trials | Fix the observation unit; report independent summaries until pairing is warranted. |
| Archive verifies but report has unsupported assertions | Compare every factual sentence with claim IDs, including headings and tables. |
| Frozen method or checklist changed | Preserve the first revision and start `protocol revise`; do not change the recorded pass rule. |
| Ledger or artifact changed since review | Render and review again, then record release checks against the new bytes. |
| Report uses tooling notes as prose | Move them to the local working note; retain only the decision-useful method, evidence and results. |

## Session mistakes

None recorded in this distribution.

## Scripts

| Path | Purpose |
|---|---|
| `$SKILL_ROOT/scripts/research.py` | Capture, replay, validate, render and archive evidence. |
| `$SKILL_ROOT/scripts/test_research.py` | Exercise both report formats and replay rejection cases. |
| `$SKILL_ROOT/scripts/test_protocol.py` | Exercise the freeze, release, revision and acceptance gates. |
| `$SKILL_ROOT/features/steps/research_steps.py` | Run the CLI from the scenarios in `features/research.feature`. |

Run the unit tests with `python3 -m unittest discover -s "$SKILL_ROOT/scripts"`. With curl, Pandoc and uv installed, run the scenarios with `uvx --from behave==1.3.3 behave "$SKILL_ROOT/features"`.
The MA checkout and Jev are not required.

Self-check before delivery: every published claim follows from replayed evidence; external originals are local; statistics honor the registered method; artifacts disclose no unapproved material.
