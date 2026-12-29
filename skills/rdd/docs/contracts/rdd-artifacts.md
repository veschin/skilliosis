# rdd artifacts contract (v3)

Frozen formats for rdd workspaces. All technical artifacts (`tasks/*.toml`, configs, schemas, code, tests, Gherkin) MUST be written in English; chat cards and reports follow the owner's language.

## 1. TZ.md

- Holds FR and NFR requirements plus fixed sections: purpose, mode (`prototype` vs `full_parity`), architecture, constraints, use cases, epics, acceptance, priority and contracts.
- No tasks, task checkboxes, task or story definitions, checklists or evidence lines.
- New stages append a dated section; old requirement text is not rewritten.

## 2. TODO.md

- Generated index of stages and tasks (`todo.py render` from `tasks/*.toml`). Edit task files, never hand-maintain status/dependencies in `TODO.md`.
- One line per task: status box, ID, title, task file (`tasks/NN-slug.toml` or legacy `.md`), dependencies/gates, scenario reference or `inline fail_cases`.
- No Gherkin (`Feature:` / `Scenario:`) and no task implementation details.

## 3. tasks/NN-slug.toml (v3 default, stdlib `tomllib`)

Exactly **three task kinds** (`kind`) — never waterfall phase tasks (`analysis`, `design`, `tdd`):
- `probe`: read-only scouting, PoC, fitness suite, or Parity Machine (`read_only = true`, no `rollback` required).
- `impl`: vertical working slice wired into the live entrypoint (requires `[fitness]` with `guard` + `target`, `[[fail_cases]]` with `case`/`invariant`/`check`, and `[rollback]` with `procedure`).
- `gate`: blocking checkpoint (`gate_kind = "retro"` or `"wave_exit"`, no `rollback` required).

Canonical `impl` template (all English, ~25 lines, zero duplicate prose `dod`):

```toml
id = "02"
kind = "impl"
title = "Short imperative vertical slice"
priority = "P0"
status = "pending"
depends_on = ["G1"]
gate_out = "G2"

tz = ["FR-02", "NFR-01"]
contracts = ["docs/contracts/contract.md"]
files = ["src/slice.py"]
value = "Concrete owner/system effect (before -> after)"
integration_point = ["src/main.py (router)", "bin/fitness.py --id T-01"]
critique = ["Top failure risk / hidden link / affected GUARDs"]
verify = ["python3 bin/fitness.py --id T-01"]

[fitness]
guard = ["python3 bin/fitness.py --suite guard"]
target = ["python3 bin/fitness.py --id T-01"]
bench_metric = "latency_ms <= 10"

[[fail_cases]]
case = "Concrete bad input or failure mode"
invariant = "Safety property that must still hold"
check = "runnable-check-failing-before-fix"

[rollback]
procedure = "Exact reversal command"
auto_rollback_sec = 0
```

- Every task requires `value`, `integration_point`, `critique`, and `verify`.
- `todo.py done` automatically executes all deduplicated `fitness.guard`, `fitness.target`, and `verify` commands and appends observed `evidence = ["cmd | observed result | limits"]`.
- Legacy `tasks/NN-slug.md` workspaces remain readable and valid for backwards compatibility.

## 4. scenarios/*.feature

- Gherkin 3 (`Feature:`, `Scenario:`, `Given`, `When`, `Then`, `And`), tagged `@P0`/`@P1` and `@bad`/`@happy` (`@bad` first, each with `invariant:`).
- Optional when a TOML task defines executable `[[fail_cases]]`, mandatory for every `SKILL.md` Failure modes row and whenever `behave`/Cucumber is part of verification.

## 5. card.json and ledger

- `card.json` holds the pinned card: `pin` (`file`, `revision`, `turn`), `picture`, `result`, `changes`, `stays`, `poc`, `mvp`, `risks`, `assumptions`, `acceptance`.
- `ledger.jsonl` is append-only JSONL (`ts`, `action`, `task`, `status`, `note`). Done requires two distinct consecutive clean passes and an accepted review after last start/reopen.

## 6. Evidence & Tracker

- Evidence format: `command or procedure | observed result | limits`.
- Tracker commands (`todo.py --root DIR`): `render`, `validate`, `audit-links`, `status`, `next`, `start`, `block`, `pass`, `review`, `done`, `reopen`, `selfcheck REPORT`.
- `audit-links` verifies both concrete `files` and file-backed `integration_point` targets on `done` tasks. Exit codes: `0` valid, `1` stale, `2` invalid.
