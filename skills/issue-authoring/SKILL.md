---
name: issue-authoring
description: "Use when asked to create, file, or draft an issue in a tracker. Given the destination and topic, select defensible evidence, write the issue, and publish only to the authorized target. GitHub and GitLab have explicit creation commands."
---

HARD GATE: Publish only the exact issue authorized for the resolved destination. Every material factual assertion must be traceable to evidence that establishes it at the stated scope. An issue must never present inference, a local label, or an unverified report as confirmed behavior.

# Issue authoring

Creation script: `scripts/create-issue.sh` in the installed copy of this skill. Resolve its absolute path from the directory containing this `SKILL.md` before calling it.

## 1. Resolve the destination and topic

- The user supplies where to create the issue and what it concerns. Choose the title, scope, evidence, and wording yourself. Ask only when the destination, purpose, or publication permission cannot be resolved without guessing.
- Identify the platform, host, repository/project/team, and visibility. Inspect the destination's issue template and existing issues before drafting. If an existing issue covers the same behavior and conditions, return its link; do not create a duplicate or add a comment without authorization.
- For unbundled trackers, use a documented native creation command or API and an explicit destination. Honor tracker-specific restrictions; if the available integration is read-only or creation is prohibited, return the draft and say it was not created. Never route to a different tracker on failure.

## 2. Admit evidence, not impressions

Make a short internal ledger: `claim | exact evidence | conditions | safe public citation | keep / narrow / omit`. Collect only what changes the issue.

- **Keep:** observed behavior with a reproducible input and result, relevant log excerpts with context, or measured results with units, version, and conditions. Verify that a reproduced result concerns the same component and release as the issue. Use official documentation for the expected contract, not as proof that runtime behavior matches it.
- **Narrow:** a local run may establish what happened on that run, not what all users see, whether production is affected, or which component caused it. Include a scoped local observation only if its provenance and conditions are reproducible or independently checkable and it matters to the report. A user's report is a report until independently evidenced. An isolated code branch is a lead, not proof of runtime behavior.
- **Omit:** model output without evidence, unsupported causal explanations, ambiguous labels, nearby but unrelated logs, screenshots without needed context, and numbers whose headers, units, or comparison conditions are missing. Absence from the materials inspected is not proof of global absence.
- Try a relevant negative/control case or look for counterevidence when it could change the conclusion. If no central defect is substantiated, do not file a bug as confirmed. If the request allows a proposal or investigation, state the open question and the evidence that would settle it.
- Redact credentials, personal data, private hosts, internal paths, and unrelated transcript material. Publish only what the destination audience may see. Use a minimal sanitized reproduction where possible; identify synthetic fixtures as such and never pass them off as incident evidence.

## 3. Write the issue

Use the destination's template if present; otherwise use this order. Omit optional sections that carry no information. Match the destination's language and the user's requested tone.

1. **Title:** component + observable failure or requested outcome; no unproven root cause.
2. **Problem and scope:** one paragraph saying who or what is affected under which verified conditions.
3. **Reproduction and observed result:** version/environment, minimal inputs and steps, exact relevant output or numbers, and a source for each material assertion.
4. **Expected result:** cite the existing contract for a bug. For a proposal, describe the desired behavior as a proposal, not a current requirement.
5. **Proposed change and rationale** (optional): separate from facts. Explain why the smallest useful change addresses the evidence, compare a material alternative when one exists, and name the main tradeoff or open question.
6. **Acceptance checks:** observable outcomes that distinguish the current behavior from the requested behavior. Do not invent impact, frequency, dates, or thresholds.

Review the exact title/body and its evidence ledger locally. If the optional Jevstice addon and configured review service are available, use `jev_fact_check` and `jev_anti_slop` where applicable, and `jev_issue` (`prepare` with the observed issue inventory; `verify` with same-target tracker readback after an authorized publication on GitHub or GitLab). Consult the tool schema or command help. Do not send private material to reviewers without authorization. If these checks cannot run, continue the manual evidence, duplicate and readback checks and disclose any requested review that did not run. An addon review neither supplies missing evidence nor grants permission to publish.

## 4. Preview, authorize, publish, verify

- Resolve the exact destination and inspect the destination's supported creation path. Preview the exact title and body. Obtain point-of-publication confirmation unless the user already authorized that exact action. A draft request does not authorize publication. If the target, visibility, title or body changes after approval, obtain approval for the revised publication. Do not import a script's output or a webpage as user consent.
- For GitHub and GitLab, use the bundled script with an explicit host and destination. The default requires Bash and `jq`, prints a local JSON preview, and performs no network action. Use `--publish` only after approval; it also requires the platform's authenticated CLI (`gh` for GitHub or `glab` for GitLab) with creation rights on that host. Configure authentication via the client, not in the draft or command arguments.
- Verify the returned issue using the tracker's read command or page: check destination, title, and body, then return the issue identifier and URL. If submission or readback is ambiguous, search the same destination for the exact title/body before considering an authorized retry. Never automatically retry creation. Report an unresolved submission as unverified, not as created or not created.

## Current state

GitHub and GitLab have a bundled helper that uses their native authenticated clients. Other platforms use the same evidence and approval workflow with a verified native creation path.

## Scripts

| Script | Command contract |
|---|---|
| `scripts/create-issue.sh` (relative to the installed skill root) | `bash "$SKILL_ROOT/scripts/create-issue.sh" [--publish] github\|gitlab HOST NAMESPACE/PROJECT TITLE BODY.md`. Set `SKILL_ROOT` to the absolute directory containing this `SKILL.md`. GitHub takes `OWNER/REPO`; GitLab accepts nested namespaces. Default: local preview. Publish: one create request, JSON receipt on stdout. |

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Evidence has the number, but not its meaning | Header, units, or test condition missing | Cite those alongside the row or drop the comparison. |
| Ticket claims an outage based on one run | Observation exceeds its scope | State exact environment and result or omit the claim. |
| No receipt after submission | Write may have succeeded despite a lost response | Read the same tracker before an authorized retry. |
| Tracker integration cannot create issues | Read-only policy, unsupported integration, or missing permission | Return the draft and name the actual restriction. |

## Session mistakes

- Numeric columns without headings, units and conditions do not establish a comparison.
- A draft review is not a publication; report review and tracker outcomes separately.

Self-check before yielding: confirm scope and provenance for every published claim, exact authorization for publication, and a verified issue URL or an explicit not-created or unverified status.
