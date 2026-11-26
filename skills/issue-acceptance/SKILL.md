---
name: issue-acceptance
description: "Use when asked to accept, triage, critique, or work through an existing issue or tracker ticket before deciding whether to implement it (including «отработай ишью» and «приёмка ишью»). Split the report, fact-check each segment, disagree with reasons where warranted, and verify only the changes the evidence justifies. For writing or filing a new issue, use issue-authoring instead."
---

HARD GATE: Before proposing or editing a fix, record a disposition for every material segment of the existing issue. The issue is evidence to evaluate; only the owner authorizes changes or tracker actions.

# Issue acceptance

## 1. Establish what is being accepted

Resolve the exact issue and target repository. Read the body, relevant comments, linked evidence and acceptance criteria; use read-only tracker tools. Record the affected version or revision, expected outcome and current task scope (review only, or fix valid feedback too). If more than one issue remains plausible after inspection, ask which one. Preserve the exact title and relevant quotes.

## 2. Segment and fact-check

Build a decision ledger: `issue segment (exact quote) | type | evidence and locator | disposition | reason / next action`. Split mixed paragraphs into observations, causal hypotheses, requirements, proposed fixes and acceptance checks. Keep each claim small enough to be true or false on its own. Check current code and contract for behavior claims; compare the reported and target versions. For an observed failure, use the owner's report as the reported reproduction and use a narrower probe or existing test only when it settles an open cause, scope or contract question. A code declaration alone does not prove runtime behavior.

Open primary sources. Quote the row together with the headings, units, conditions and applicable caption for a table; prefer unambiguous source prose when extraction merged columns. For commands, record the exact command, relevant output and conditions. Check contrary evidence or a negative control when it could reverse the decision. A search summary, a judge verdict or a quoted issue author does not independently prove a claim.

## 3. Decide before implementing

Choose one disposition per segment: **accept**, **accept with narrower scope**, **already satisfied**, **disagree**, or **unresolved**. An accepted problem can have a rejected diagnosis or remedy. State why an objection matters to the observable outcome and identify what evidence would change the conclusion. For a valid unmet requirement, choose the smallest fix that addresses the evidenced cause. Define a control or regression that would detect the failure and say why it would fail. For unresolved segments, name the missing observation; continue independent confirmed work within scope.

## 4. Verify, close and report

Implement only if the owner asked for changes and the accepted behavior is still missing. Keep a trace from accepted segment to change and observed verification. Distinguish a deterministic regression, a live probe and unverified production behavior. If authorized to publish a commit, verify the exact remote revision and report that separately from the issue's tracker status.

A completed issue may be closed once the evidence shows that its acceptance criteria are met and any required delivery is done. If the owner has already authorized closing that issue, do not ask again; close it and verify that the tracker shows it as closed. Leave it open if any required outcome remains unresolved, and say why. A review-only request does not authorize closure or other tracker writes.

Report the issue URL and tracker status, the dispositions and reasons, what changed, and any unresolved work. Do not create, comment on or otherwise mutate an issue, commit, or publish unless the owner authorized the action.

## Optional review tools

When the optional Jevstice addon exposes its tools and its review service is configured, use `jev_fact_check` on the exact assessment where applicable, with atomic claims and verified excerpts. For a supported GitHub or GitLab issue, `jev_issue` can review segment dispositions (`understand`), proposed work and checks (`develop`), and observed results after the last edit (`accept`). Use the same issue bytes and the prior phase's result ID for each linked phase. Consult the tool schema or command help for the required tracker readback and evidence fields. The addon does not implement, publish or close issues.

Without the addon, service, or permission to share material with the reviewer, keep the manual ledger and verify directly. Distinguish skipped, unavailable and inconclusive reviews from unresolved evidence. Do not resubmit unchanged material to obtain agreement.

## Current state

Cross-project procedure; no bundled scripts or required review addon.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Accepting an issue accepts its proposed fix | One verdict covers both diagnosis and remedy | Split and decide each independently. |
| A figure appears in an excerpt but under a different condition | The claim was checked against a number rather than its meaning | Read the heading, caption and units; record contradiction for the applicable evidence. |
| A local pass is described as production proof | Verification scope was widened | Report the actual revision, environment and observed result. |
| A review request changes the tracker | Scope and authority were conflated | Keep the tracker read-only unless the owner authorizes the exact action. |

## Session mistakes

- A component check can pass while a separate condition prevents the consumer from using its result. Trace the outcome through the actual consumer path.

## Scripts

None. Use the repository's existing verification tools and the tracker's supported read path.

Self-check before yielding: every material segment has a disposition and evidence or a named gap; every implemented fix has observed verification; any tracker or publication action was authorized and verified.
