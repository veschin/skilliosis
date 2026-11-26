---
name: todo-planning
description: "Use when creating, rewriting, auditing, or sequencing a project TODO/backlog: split epics into atomic verifiable tasks, map real dependencies and blockers, decide what can run in parallel, and tie analysis and audit to the authoritative specification. Not for a short in-session checklist or tracker commands alone."
---

# TODO planning

**HARD GATE:** Do not dispatch implementation from a TODO row until it has one observable outcome, an authoritative basis, a check that can fail for the wrong behavior, and named prerequisites. Do not turn an open product decision or existing code into a requirement. A planning request does not authorize implementation, delegation, tracker publication, or effects outside its scope.

## 1. Establish scope and authority

1. Read the owner's current instruction, the authoritative specification (such as TZ), the existing TODO and its relevant evidence. Use the declared source of truth. Module specs may elaborate where consistent; code, old tests and earlier plans show current state or history, not the intended answer. Where sources conflict or omit a material rule, cite the gap, show a concrete case with different outcomes and ask the owner in their language. Keep the unaffected work moving.
2. Separate expected behavior, observed behavior, unresolved choices and owner acceptance. Preserve existing IDs, owner comments, open questions, limits on work and prior evidence. When replacing a plan, reconcile every original obligation to a new row, a preserved row or an explicit unresolved item. Do not migrate old pass labels into owner acceptance. If asked to start only the first task, do not start the rest.
3. Use the project's existing task format. This skill owns task slicing and scheduling. Use `gherkin` for product examples, `harden-plan` for substantial design, and the appropriate tracker skill only when operating a tracker.

## 2. Slice from outcomes to tasks

- State what a named consumer can observe or what action a checked artifact enables. Work backward through the smallest end-to-end slice. Split two outcomes if one could pass, fail, ship or be blocked while the other does not. Typical seams: collection vs evaluation; contract vs native verification; current result vs restoration after restart. Merge fragments that cannot be checked or used independently. Do not split by file, layer, person, count of steps, or an arbitrary number of tasks.
- Multiple examples can belong to one task when they prove one rule. Split separate rules that can change independently. Keep test and fix in the same behavior task unless the test/specification is itself an independently requested deliverable.
- Each epic opens with an **analysis task**: map each planned result to exact specification clauses, check the existing baseline and component responsibilities, name examples and acceptance surfaces, record unanswered questions and required inputs. This gates the affected implementation, not independent evidence gathering. An analysis task produces a checkable trace or decision record; it does not write product code by default.
- Each epic closes with an **implementation audit task**: on one delivered revision, reconcile exact clauses, actual component boundaries, tasks and execution evidence. It can start once every preceding task reports evidence or a named block; its pass requires every required outcome to be verified. A missing prerequisite is an audit result, not reason to withhold the audit report. An epic that delivers only a specification or stand audits that actual deliverable, not nonexistent product behavior.

Minimum row: `ID | Observable result | Spec clause or open question | Acceptance check | Direct needs`. Add path/resource ownership when splitting concurrent edits; add status, evidence, and scores without changing the contract. If an existing format cannot carry inline links, record them in the adjacent trace keyed by ID, not only in the epic heading.

## 3. Design the check before dispatch

- For each behavior task, specify a named Gherkin example or equivalent executable check as the project requires: initial state, trigger, expected visible result and protected state that must stay unchanged where relevant. Give concrete boundary and failure cases when they distinguish outcomes. Ask: what plausible incorrect implementation would this check reject? If the answer is none, rewrite it.
- For analysis, audit and docs, name the artifact or procedure, its independent input and what would make it fail. Do not write fake product scenarios for paperwork. For behavior work record the binding, command, tested revision and output; observe the intended failure before fixing when required. Undefined steps, syntax parsing, fixtures and native service runs each prove different things.
- Label evidence precisely: specified, syntax checked, execution failed, verified in fixtures, verified on the real surface, or unverified. Record owner acceptance separately. A scenario or check described in TODO is not an existing executed test.

## 4. Draw only real dependency edges

- For each `A -> B`, write what exact output of A B consumes and at which point: analysis, implementation, verification or publication. Remove transitive edges and order preferences disguised as dependencies. A release sequence, shared topic or higher priority does not by itself imply an edge. Resolve cycles by identifying the contract or evidence both tasks need, or merge an inseparable slice.
- Two tasks can run together only if neither needs an unavailable output of the other, their shared contracts are known, and writable files, data, environments and effect permissions do not conflict. Disjoint files alone are insufficient. Assign one integration owner for shared contracts and merges; each delegated task gets inputs, writable scope, output, check and handoff. Follow the host's delegation rules; no delegation merely because work is parallelizable.
- List what is runnable now, what becomes runnable after each named handoff, and what only joins for integrated verification. Prioritize ready work by owner order and which required downstream outcomes it unlocks. Do not use parallel scheduling to expand the owner's requested scope.

## 5. Localize blockers and refresh the graph

- An unfinished prerequisite task is a dependency. A blocker is a confirmed missing input, decision, capability or authorization that prevents a specific task phase or check. A failing test with an actionable defect is work to fix, not a blocker. A shared editable resource without an owner is a scheduling conflict: assign an owner or serialize that edit.
- Record `task / phase | missing prerequisite | evidence or attempted check | who or what can unblock it | independent next work`. Check safe, authorized alternatives and distinguish `not tested` from `confirmed unavailable`. A fixture may unblock contract verification; it cannot unblock native acceptance. Recompute ready work when an edge, fact, owner decision or resource changes.

## 6. Review the TODO, then audit the delivery

- Before bulk refinement, show the first actionable task and a small varied sample if the owner wants calibration. Check unique IDs, requirement coverage, explicit unknowns, one analysis and one audit at each epic boundary, where each check actually runs, and a cycle-free graph with valid references. Show the first authorized runnable work and any held phase with its precise reason.
- When individual Jev scores are requested, freeze the wording and rubric; score each named task with its exact text, the relevant clauses and check, not an epic summary. Calibrate on a small diverse sample before sending the rest; submit separate per-task requests or supported per-item batches. Record the returned score, uncertainty and missing/stale answers by ID. Check every ID exactly once in the final score register. Retain uncertain numbers as uncertain; do not average away missing coverage or infer defects from low confidence. Retry transport or stale calls only as allowed; reassess scored content only when a named gap gets new evidence or the task materially changes. A readiness score is neither execution evidence nor acceptance.

## Optional review tools

The manual workflow does not require an addon or a special file format. For Jev scoring or backlog diagnostics, the active session must expose the relevant commands through the optional Jevstice addon, with its review service configured. Use the advertised tool schema or command help. If the addon or service is unavailable, audit the TODO manually and label any requested scores or diagnostics unavailable; do not manufacture a score or verdict.

For `jev_todo`, use a v1 JSON document or a `jev-todo-v1` Markdown fence and read the full TODO through the host's native read tool before calling `review`. For `resume`, reread the TODO and saved execution evidence. Use `cleanup` only with an explicit owner-supplied threshold; it proposes changes but does not edit the TODO. Do not submit private evidence to a review service without authorization.

## Worked example

A specification says a connector collects authorized records and a report module evaluates retained records without contacting the source.

| ID | Outcome | Check | Direct needs |
| --- | --- | --- | --- |
| A | Analysis pins the collection contract and read-only boundary. | Compare source clauses, a two-record example and the proposed handoff shape; flag any undefined empty-input outcome. | None |
| B | The connector records the results of its configured request without starting the report. | Change only the configured request and verify that the source receives it and the retained records change accordingly. | A: shared contract |
| C | The report evaluates retained records offline. | Supply an independently constructed snapshot with one match and deny source access; verify the exact result and no source calls. | A: shared contract |
| D | Audit reconciles the delivered collection-to-report flow and its evidence. | Compare the integrated run with the contract and record fixture and real-source results separately. | B and C: results or named blocks |

B and C can proceed in parallel if they do not own the same writable resources. An absent real source blocks the real-source check in D, not C or B's contract check against an authorized fixture.

## Current state

Tracker-neutral planning procedure. Background references: [Agile Alliance INVEST](https://agilealliance.org/glossary/invest/) for small, testable slices and [Cucumber Example Mapping](https://cucumber.io/blog/bdd/example-mapping-introduction/) for separating examples and unresolved questions.

## Failure modes

| Symptom | Cause | Fix |
| --- | --- | --- |
| Everyone edits separate files but integration fails | Shared contract or writable resource was not stabilized | Pin the handoff; assign an integration owner before splitting |
| External credential stops the whole epic | Native acceptance was made an implementation dependency | Attach it to the native check; run independent contract work |
| Every field is present but owner cannot judge success | Check names an activity rather than a falsifiable result | Name an input, exact observation and counterexample |
| A demo is green but acceptance is open | Evidence scope or authority was overstated | Separate the test result, requirement coverage and owner decision |

## Session mistakes

- Implementation before analysis can produce work against the wrong contract. Audit the delivered boundary, not the volume of code.
- A scenario can parse without an execution binding. Report syntax checks, behavioral verification and owner acceptance separately.
- Scoring a large batch without calibration obscures coverage. Pin evaluated wording and retain inconclusive, stale or missing results by task ID.

## Scripts

| Script | Purpose |
| --- | --- |
| None | Reuse the project's tracker, parser, test runner and configured review tools. |

Self-check before yielding: each in-scope result traces to a requirement or explicit gap, has one falsifiable check and named prerequisites, and is either runnable or has its exact held phase and reason recorded. Each epic has analysis first and audit last. No score or prior partial evidence is labeled owner acceptance.
