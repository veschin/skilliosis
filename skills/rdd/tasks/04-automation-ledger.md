---
id: "04"
title: "card.json, ledger and validator rules"
priority: P1
status: done
depends_on: ["G3"]
gate_out: G4
tz: ["§3 FR-09, FR-14", "§4 NFR-03, NFR-04, NFR-07"]
scenarios: ["scenarios/rdd-automation.feature"]
contracts: ["docs/contracts/rdd-artifacts.md"]
files: ["scripts/todo.py", "scripts/test_todo.py", "card.json", "ledger.jsonl", "docs/contracts/rdd-artifacts.md", "scenarios/rdd-automation.feature"]
---

# 04 -- card.json, ledger and validator rules

## Outcome

The pinned card is in `card.json`; transitions, passes, reviews and evidence append to a ledger; the validator rejects a closed gate, missing evidence and chat-only verdicts.

## Subtasks

### 04.1 Card and ledger

- **Bad path -- verdict only in chat.** Given a task accepted only in a chat message, when the validator reads `card.json` and the ledger, then it exits 2; invariant: the task stays open. `[TZ.md §3 FR-14; §4 NFR-03]`
- **Happy path -- state in files.** Given a pinned card and a ledger with transitions, passes, review and evidence, when the validator runs, then it exits 0 with the same verdict on repeat; invariant: no state in chat. `[TZ.md §3 FR-14; §4 NFR-03]`

### 04.2 Gates and validator tests

- **Bad path -- closed gate started.** Given a task depends on a gate that is not open, when the tracker chooses the next task, then the task is not offered; invariant: a failed gate blocks descendants. `[TZ.md §3 FR-09; §4 NFR-03]`
- **Bad path -- rule without bad artifact.** Given a validator rule exists, when no planted bad artifact makes it fail, then the validator test suite fails; invariant: every rule has a failing test. `[TZ.md §4 NFR-07]`
- **Happy path -- deterministic validation.** Given the same tree and ledger, when the validator runs twice, then both runs exit 0 with the same verdict; invariant: LLM never opens a gate. `[TZ.md §3 FR-14; §4 NFR-03]`

## Exit gate G4

Every scenario in `scenarios/rdd-automation.feature` passes; each rule has a planted bad artifact; validator exits 0 on the valid tree. Failure blocks task 06.

## Verification evidence


- python3 scripts/test_todo.py T04 (13 tests) | Ran 13 tests OK; 27 rules with planted bad artifacts; validate exits 0 | temporary fixtures
