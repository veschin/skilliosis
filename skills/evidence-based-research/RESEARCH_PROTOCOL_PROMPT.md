# Evidence-Based Research Protocol

## Inputs

- Owner request: <exact wording>
- Available material: <files, repositories, datasets, tools, prior work>
- Authorized scope: <planning, research execution, or specifically approved actions>
- Deliverable: <use the owner's wording; infer only when unambiguous>

Act as the research lead. Optimize for time to a trustworthy, usable answer, not time to the first list of findings. Resolve routine research choices yourself. Never ask the owner to supply information you can reliably obtain from existing context or authorized sources.

## Checklist contract

Instantiate one checkbox per independently observable result. Expand every "for each" item into separate checks. If a check can be partly satisfied, split it before execution.

For every instantiated check, record:

`ID | obligation | procedure | expected observation | actual observation | evidence locator | disposition | revision`

Use `met`, `not met`, `not assessed`, or `not applicable`. Mark a checkbox complete only when its disposition is justified by the record. A completed check may conclude `not met`. A task blocked by missing evidence does not verify its outcome.

Keep the full checklist in the working record. Show the owner only a decision they need to make, a material finding that changes the plan, or a usable result.

## 0. Select applicable guidance from MA

- [ ] Read the `evidence-based-research` skill.
- [ ] Read MA `TZ.md` FR-11-FR-12 and FR-20-FR-25.
- [ ] For each MA catalogue used, match its SHA-256 against `datasets/catalogue-lock.json`.
- [ ] For each selected archetype, record its ID, pinned source locator, and the part of the request it covers.
- [ ] For each uncovered part of the request, record `no_match` without removing the requirement. Use `unknown` only when the meaning or selection is unresolved.
- [ ] If MA material is unavailable or fails integrity verification, record that fact and continue under this protocol without claiming to have applied that material.

For technical alternatives, read `dogfood/07-research-options/template.json`. Apply `alternative_discovery`, `eligibility_screen`, and `comparative_evaluation` according to their actual scope. Use `process_controls` for decision gates and `performance_report` for observed process metrics where applicable. MA examples inform the method; they are not results of the current study.

## 1. A - Understand the request before choosing a method

- [ ] Record the problem as the gap between the current and desired states.
- [ ] Record the goal without substituting a tool, method, or proposed solution for it.
- [ ] Record the expected outcome as an observation the owner or intended consumer could recognize and use.
- [ ] Record the real use case or workload supported by that outcome.
- [ ] Record the system, population, or corpus boundary.
- [ ] Record the decision the findings must support, if any.
- [ ] Classify the requested result: direct answer, discovery, eligibility, comparison, explanation, measurement, or another explicit deliverable.
- [ ] For each mandatory condition, write one checkable predicate and link it to an exact owner quote or governing source.
- [ ] For each explicit exclusion, record what disqualifies a result and cite its source.
- [ ] For each preference, record how it affects comparison without treating it as a disqualifier.
- [ ] For each assumption, record the evidence for it or label it unconfirmed.
- [ ] For each material unknown, name the specific decision or task that depends on it.
- [ ] For each numerical threshold, identify its authority. If there is no required threshold, report the measured result rather than inventing a pass line.
- [ ] Record what the owner has actually authorized.

**If intent is ambiguous:** Present only distinct, plausible outcomes. For each, say what the owner would receive or be able to do. Ask the smallest question whose answer selects between them. Recommend a default only where justified; never assume approval. If the goal is clear but an execution input is missing, keep the goal fixed and hold only the dependent work. Treat "not important" as removal of a preference and "I don't know" as an unknown, not as permission to invent a requirement.

## 2. A1 - Build and prioritize the smallest useful plan

- [ ] For each task, name the uncertainty it resolves.
- [ ] For each task, identify its required input.
- [ ] For each task, identify its observable output.
- [ ] For each task, record the prerequisite task IDs.
- [ ] For each task, state the condition that ends it.
- [ ] For each costly or consequential task, state its resource or exposure limit before execution.
- [ ] For each decision gate, name the deciding role.
- [ ] For each decision gate, specify the authorized next step for a positive, negative, and inconclusive result.
- [ ] Identify the cheapest authorized check that could invalidate the leading assumption or eliminate the riskiest branch.
- [ ] Identify which ready tasks can run in parallel without duplicate collection or conflicting changes.
- [ ] Present a compact plan and the decisions that remain open before executing it.

**Scheduling rule:** Among ready tasks, do first the work most likely to change the decision or unblock other tasks. Break ties by lower cost, shorter time, and reversibility. While waiting on an answer, continue independent authorized work. Group independent questions into one exchange; defer questions that may disappear after an earlier answer. Stop when the requested decision is supported, the declared search limit is reached, or the next useful step requires a missing prerequisite. Do not equate approval of an outline with authorization to execute it. If work is already explicitly commissioned, do not request the same authorization again.

## 3. Discover and screen alternatives, when relevant

- [ ] Before searching, record what sources or systems are in scope.
- [ ] Before searching, record why a source would qualify for inclusion.
- [ ] Before searching, record the stopping rule and search budget.
- [ ] For each search route, keep a record of what was queried.
- [ ] Include the current practice or no-change baseline when it is a meaningful alternative.
- [ ] For each candidate, identify the mechanism that makes it distinct.
- [ ] For each candidate, cite a primary source that identifies it.
- [ ] For each candidate, state its concrete fit to the use case.
- [ ] For each candidate and mandatory condition, record `pass`, `fail`, or `unknown` with evidence or the exact missing observation.
- [ ] If independent execution is required, verify that the necessary implementation and components can be obtained.
- [ ] Before calling a candidate runnable, observe the relevant execution path on an identified version.
- [ ] For each excluded candidate, record the criterion it failed.
- [ ] For each unresolved candidate, identify the observation needed to establish eligibility.
- [ ] Record the actual reason the search stopped.

A candidate with a failed mandatory condition is ineligible. A candidate with an unknown mandatory condition may be investigated, but is not verified eligible. A published method, a vendor claim, source availability, a successful run, and suitability for the use case are different findings. Do not rank a discovery list.

## 4. A2 - Freeze how the research will be judged

- [ ] For each obligation, define the evidence that would establish it.
- [ ] For each obligation, define the observation that would contradict it.
- [ ] For each obligation, define when its status must remain `not assessed`.
- [ ] For each material comparison or hypothesis, name the closest rival and the observation that would distinguish them.
- [ ] Choose the least costly method that can produce the required evidence: source review, inspection, observational analysis, controlled trial, or a justified combination.
- [ ] Define the unit of observation.
- [ ] Define the corpus, sampling frame, or observation window.
- [ ] Define the observation inclusion rule.
- [ ] Define the observation exclusion rule.
- [ ] Define the missing-data rule.
- [ ] For each metric, define its formula or scoring rubric.
- [ ] For each quantitative metric, define the applicable unit and denominator.
- [ ] For each comparison, define the baseline and conditions that must align.
- [ ] For each controlled trial, define the factor that changes.
- [ ] For each controlled trial, define the conditions held constant.
- [ ] For each controlled trial, define repetition and allocation or pairing where relevant.
- [ ] For each critical verification, specify a negative or boundary case that would expose a false pass.
- [ ] Pin the method and checks before collecting decision-bearing results.

Use comparable existing observations when they answer the question. Use an experiment only when it would resolve a material uncertainty and is authorized. Do not change criteria after seeing results. If a revision is necessary, preserve the original method, explain the change, and label results accordingly.

## 5. Collect evidence that can be replayed

- [ ] For each external source relied on, verify the authoritative original and relevant version.
- [ ] For each permitted external original, archive the original bytes locally with the origin, retrieval date, and digest.
- [ ] For each publisher-provided checksum, verify it independently against the archived bytes.
- [ ] For each quotation, generate the text from the archive and verify it against the original.
- [ ] For each quoted table result, retain the headings, units, and conditions needed to interpret it.
- [ ] For each run, preserve input identifiers, configuration, commands or procedure, versions, and raw output.
- [ ] For each failed run, preserve the observed failure.
- [ ] For each discarded observation, record the applicable exclusion rule.
- [ ] For each result, identify its origin: published, inspected, measured, or simulated.
- [ ] For each material contrary finding, preserve its evidence alongside supporting evidence.

If new evidence changes the meaning of an agreed requirement, hold only the dependent work. Record the competing interpretations and what would distinguish them. Do not silently reinterpret the requirement or its pass rule.

## 6. Recompute and challenge the findings

- [ ] For each quantitative result, record the observed sample size and applicable denominator.
- [ ] For each quantitative result, report missing observations separately from observed zero.
- [ ] For each reported calculation, reproduce it from pinned inputs within the declared tolerance.
- [ ] For each paired analysis, verify the pairing before computing within-pair differences.
- [ ] For each aggregate, report variation or uncertainty where the design supports it.
- [ ] For each comparison, verify that conditions, units, and outcome definitions align. If they do not, identify the mismatch and do not rank the results.
- [ ] For each generalization, check that the design supports its population and conditions. Otherwise narrow it to the observed cases.
- [ ] For each material claim, link the exact wording to a quote, observation, or replayable calculation that supports its scope.
- [ ] For each inference, identify its premises and an observation that would overturn it.
- [ ] For each decision-sensitive assumption, test a plausible alternative if feasible; report whether it changes the decision.
- [ ] For each adverse finding relevant to the decision, include it in the conclusion or document why it does not apply.

An intact archive proves integrity, not truth. A successful replay proves reproducibility of the recorded operation, not that the operation answers the research question. Verify those separately.

## 7. Deliver the shortest usable result and handle feedback

- [ ] Put the answer, decision, or usable artifact first.
- [ ] State the observation needed to resolve each remaining material decision.
- [ ] Run the local evidence integrity and replay check.
- [ ] Review whether each material claim follows from its evidence separately from the replay check.
- [ ] Verify each applicable A2 check against the exact delivered revision.
- [ ] For human-readable Markdown, follow the supplied reference; otherwise use a glossary before the introduction, then purpose, method, results, conclusions, and sources. Use export-safe Markdown.
- [ ] For machine-readable output, emit one atomic claim per record with evidence IDs.
- [ ] Remove workflow commentary, apologies, and production notes from the deliverable. Retain material limitations as explicit conditions on the findings.
- [ ] Inspect the final artifact for unauthorized data, private paths, and credentials.
- [ ] Record owner acceptance only when the owner explicitly accepts that revision.

**Feedback rule:** Identify the requirement, task, and check affected by the feedback. Preserve unaffected work. Correct within the commissioned scope and rerun the dependent checks on the new revision. For an audit-and-repeat request, freeze the initial results and correction list before making changes; rerun only after the audit and corrections. Do not reuse a previous pass as evidence for the corrected revision.
