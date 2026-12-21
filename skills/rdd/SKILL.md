---
name: rdd
description: "Use FIRST for every task request - build, fix, set up, configure, migrate, refactor, research, choose or compare tools - and for planning, TZ, mocks or \"прогрил меня\". Before any other tool call, show the owner the result card: a picture, diff or code of the desired result, with what changes and what does not; the owner does not read text or open files."
---

HARD GATE: the owner is a living person with a very limited attention budget. The owner does not read the model's text, does not open the agent's files and does not see the agent work. The only way to convey a result is a picture in the chat. A path to an agent-made file is not a show. The one exception is an artifact the owner brought. The model must make the owner understand the result at one glance and must understand the owner's words unambiguously.

## Current state

The skill ships `grill-me.md`, `packs/README.md` with sixteen `packs/<kind>.md` files, and the tracker `scripts/todo.py`. The result card is agreed exactly once; done requires an audit.

## Workflow

0. Result card, once per task, by the template. The card is the first visible output; nothing is shown before it.
   1. Picture of the result.
      - Small change (an endpoint, a config, a fix): input and output JSON, the diff, the ideal tests at once with bad paths first.
      - Large development: one screen - a scheme or a render, the tree of MVPs and PoCs, up to five scenarios and up to five constraints. The large card is built from the request; the environment is studied after agreement.
   2. What changes and what stays.
   3. For large development: the split into PoCs and MVPs. A PoC retires one risk; an MVP is usable on its own.
   4. Risk, check and assumptions, one line each.
   5. One question with your own answer proposed, only when a wrong assumption would devalue the result and the agent cannot find the answer itself after agreement. Otherwise record the assumption in the card and continue.

   Before the card: this skill and the read-only evidence of the subject that the picture needs (norm three calls, limit five). What is unknown before the card is not investigated: it becomes an assumption in the card. Before the card there are no edits, no runs, no other skills and no domain packs. Do not weigh variants or look for a perfect form: the first card built on the template goes to agreement, and the owner corrects it. The card is written straight into the reply, with no draft in the reasoning. A picture is anything the owner sees in the chat without opening a file: diff, JSON, code, table, tree, scheme, render. Never render an image file for a non-visual subject.
1. Agreement, exactly once. A question ends the turn. A card without a question is never the last content of a turn: the first working tool call follows it immediately in the same turn. Pin the approved card: file, revision, source turn. A rejected card and its derivatives are never a reference.
2. TODO from the card. Every task names the card element it serves (`Basis:`). Work in order, one task at a time. Questions raised on the way are batched and handed over with the result; they never stop the work. Routine choices are yours and are recorded as assumptions.
3. Owner remarks during work are claims against the card: each becomes a task and reopens the affected checks. They do not reopen the discussion of the result; only the owner's explicit command does.
4. Done means audited. After the last task, run every scenario, constraint and tree node of the card against the real result. Reopen and redo each discrepancy. Until then report "N of M tasks, audit not started", never "done".
5. Acceptance sheet and report. One picture per element of the card, then at most fifteen lines about the subject: no process text, no restated card, no path-only reference.

## Forms

| Content | Form |
|---|---|
| Interface | Render at target size on the real background |
| Change to an existing object | Diff of input/output JSON or code |
| Composition, structure, tasks | Tree |
| Flow, sequence, dependencies | Scheme |
| Data, comparison | Table or infographic |
| Tests, code | Code in the chat |

- One picture carries one thought and fits one screen. No text before the picture; the first text line after it is the result.
- Inline SVG for a sketch, a local image for material fidelity. Use real local samples for texture, scale and fit; label stand-ins. Never assume missing assets exist.
- Visual work: show the smallest decisive slice first - one control at real size, one transition, a few frames. Test excess by subtraction at equal scale: remove an ornament and ask what becomes harder to recognize or operate.
- Cover failure, interruption and recovery, not only the happy path.
- A mock, a dry run, a real run and owner acceptance are four different observations. A preview is not a PoC, acceptance or a shipped MVP.

## TZ and checklists

- One `TZ.md` per product: goal, FR/NFR, card reference, risks, stories, task checklists, evidence. No separate PRD, ROADMAP, TODO or handoff files for a new product. Keep a short `00_index.md` beside it.
- One product = one epic, stories inside, tasks inside stories. A story is a usable result for one beneficiary, never a component.
- First story: analysis that traces the work to the requirements. Last story: audit of the card against the delivered revision.
- Requirements: unique `- FR-01. ...` and `- NFR-01. ...` lines. Story: `## S11`, `**MVP: ...**`, then separate lines `Result:`, `Critical check:`, `Demonstration:`, `Boundary:`. Checkboxes only inside stories.
- Task: `- [ ] E1.01 <one independently useful result>. Basis: FR-01. Owner: <lane>. Needs: <ids or none>.` followed by an indented `Accept:` check that names the observable expectation and the wrong result it rejects.
- Close a task only with `Evidence: revision | command or procedure | observed result | limits` inside that item.
- Blocked task: missing input, attempted check, who can resolve it, independent next work.
- A requirements skill for FR/NFR and EARS, when one is installed; `skill://gherkin` for scenarios when requested.

## Tracker

```sh
tracker=~/.omp/agent/managed-skills/rdd/scripts/todo.py
python3 "$tracker" validate; python3 "$tracker" status; python3 "$tracker" next
```

- Entry file: `TZ.md` or `docs/llm/TZ.md`. Start a session from `00_index.md` and `TZ.md` at the workspace root, never from chat. `--root DIR` selects another workspace.
- State changes: `start ID "worker, scope, next check"`, `block ID "missing input, attempted check, resolver"`, `done ID "snapshot | executed check | observed result and limits"`, `reopen ID "reason"`, `deliver STORY "output | observed benefit | limits and next decision"`.
- `done` needs an active task. `deliver` needs every story task done and the MVP demonstrated; it is not owner approval.
- After editing a checklist: `sync --dry-run`, review, `sync`, `validate`. Exit 0 valid, 1 stale, 2 invalid. State changes accept `--dry-run`.
- The script checks structure, not execution. Tracing the promised benefit to its source stays your job.

## Grilling

For "прогрил меня" or forks that block a sound design, read `~/.omp/agent/managed-skills/rdd/grill-me.md`: one question at a time with a recommendation, no building during the interview, answer from code and docs what you can.

## Domain packs

After the card, when the TODO is drafted: name the dominant kind with one reason (`packs/README.md`), read only `~/.omp/agent/managed-skills/rdd/packs/<kind>.md`, and criticize the tasks against its pitfalls.

## Failure modes

| Symptom | Fix |
|---|---|
| Text about the result instead of the result | Replace the prose with the picture, diff or code |
| A path to an agent-made file offered as the report | Put the picture or the excerpt in the chat |
| An image file rendered for a non-visual subject | Use the in-chat form: diff, JSON, code, table, tree or scheme |
| Three minutes pass without the card | Stop reading and drafting; show the card on what is at hand, the rest as assumptions |
| Five read calls spent before the card | Show the card at once |
| The environment probed before a large card | Not needed: the card comes from the request, the environment is studied after agreement |
| Other skills or packs read before the card | Not allowed before the card; they come after agreement |
| The card or a plan restated on a mid-work message | Report progress: N of M tasks, next task, picture of the finished element |
| A question about what the agent can find itself after agreement | Record the assumption in the card and continue |
| The turn ends on a card without a question | Continue in the same turn: the first working call comes right after the card |
| Work continues after a card with a question | End the turn; wait for the owner |
| Guesses stated as facts in the card | Mark them as assumptions inside the card |
| Stack chosen before the hard requirement | Return to the result; isolate the uncertain constraint |
| Only the happy path shown | Add failure, interruption and recovery |
| One green probe stands in for the product | Mark only what ran as proven; keep integrated checks open |
| A phase is sold as a product | Name who uses the result independently; regroup by that result |
| Preparation reported as delivery | Report only usable increments with evidence |
| Work stops on a decision the owner already delegated | Record the assumption and continue; hand the questions over with the result |
| An owner remark reopens the design | Add a claim task against the pinned card; do not redesign |
| Tasks closed without the audit | Run the full comparison with the card; reopen each discrepancy |
| Work resumes from chat | Move evidence and next prerequisites into the owning checklist |

## Session mistakes

- Agents answered a request to show the result with a text brief, then a table, then a path to a file. The card is now the first reply.
- Thinking level, not the template, sets the delay of a large card. One run ended the turn on a card that announced work; the card is now never the last content of a turn without a question.
- An agent reported tasks closed without an audit, and the owner rejected the whole result. Done now requires the audit.
- An agent stopped on "waiting for your three decisions" and, without an answer, opened the next story while the first was unfinished. Questions are batched; blocked work moves to the next task of the same story.
- A requested scheme came as ten SVGs in 25,000 characters and was rejected as noise. One picture, one thought, one screen.
- A test was shown as an SVG and rejected; the same test as code in the chat was accepted. Form follows content.
- A button sketch stacked lettering, art and several borders. Compare an actual-size reduction before proposing more controls.
- A phase plan postponed hard interactions until after infrastructure. Derive critical probes from the result before fixing the build order.
- Requirements and tasks lived in separate files. Keep the checklist beside its story and demonstration.

## Scripts

| Script | Use |
|---|---|
| `~/.omp/agent/managed-skills/rdd/scripts/todo.py` | Tracker for TZ checklists. Python 3.10+, stdlib only. `--help` lists commands. |

Self-check before yielding: the card was the first visible output and showed the result with what changes and what does not; the owner agreed once; every task names its card element; the audit ran; the report opens with a picture.
