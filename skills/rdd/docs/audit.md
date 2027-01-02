# rdd final audit

Revision: `e7e503d4483253aa66eaa16bced945feda457296fcbe3a48a5333fd9b8b8d4ab`.

Hash input: `TZ.md`, `SKILL.md`, `00_index.md`, `scenarios/`, `docs/contracts/`, `scripts/`, `card.json`, `packs/`, `grill-me.md`. State files `tasks/`, `TODO.md`, `ledger.jsonl` and this report are excluded from the revision hash. The open-source mirror is a sanitized copy of the same content; only provenance and private paths change.

## Commands

- `python3 scripts/test_todo.py` -> Ran 40 tests, OK.
- `python3 scripts/todo.py validate` -> exit 0, `Valid TZ, TODO, task files, scenarios, contracts, card and ledger.`
- `python3 -c "import sys; sys.path.insert(0,'scripts'); import todo; print(len(todo.RULES))"` -> `27`.
- `find TZ.md SKILL.md 00_index.md scenarios docs/contracts scripts card.json packs grill-me.md -type f ! -name '*.pyc' ! -path '*__pycache__*' -print0 | sort -z | xargs -0 sha256sum | sha256sum` -> revision above.
- Ledger after task 06: 12 `pass` entries (two clean per task) and 6 `review` entries with `accept`.
- Independent reviewer subagent: tasks 01-05 accepted after three rejection rounds; task 06 and this audit accepted after the fixes.

## Requirement coverage

| Requirement | Evidence |
|---|---|
| FR-01 card first | `SKILL.md` Workflow 0; `card.json` pin; `selfcheck_picture` test |
| FR-02 pre-card budget | `SKILL.md` Workflow 0; text rule only |
| FR-03 agreement pinned | `card.json` pin fields equal the ledger `card` note; `card_pinned` test |
| FR-04 TZ requirements only | `parse_tz`; `tz_no_tasks`, `tz_requirements` tests |
| FR-05 TODO index and task files | `parse_todo`; `todo_format`, `todo_links_tasks`, `todo_mark` tests |
| FR-06 triage and epic rule | `SKILL.md` Task plan |
| FR-07 stages P0 to P2 | `SKILL.md` Task plan; `TODO.md` stages |
| FR-08 new stages P3+ | `SKILL.md` Task plan; `TZ.md` section 9 |
| FR-09 gates and dependencies | `gate_unique`, `gate_exists`, `gate_open`, `acyclic`, `disjoint_files` tests; closed gate named in `next` |
| FR-10 Gherkin first and bad paths | `scenario_contract`, `task_refs`, `task_files`, `task_paths` tests; `scenarios/*.feature` with `@bad`/`@happy`, bad first, `invariant:` |
| FR-11 task file basis needs accept fail | `task_frontmatter`, `task_basis`, `task_paths`, `evidence_format` tests |
| FR-12 ten-step pipeline, architecture design, best-practices catalog, retrospective and clean passes | `clean_passes` test; 10 clean `pass` ledger entries for tasks 01-05; `scenario_contract` test |
| FR-13 independent review | `review_accepted` test; 5 `accept` review entries from reviewer RddReview; reviewer section below |
| FR-14 card, ledger and automation | `card_pinned`, `ledger_state` tests; `test_validate_is_deterministic` |
| FR-15 migration order | `test_migration_rules_in_skill_order`; `scenarios/rdd-migration.feature` |
| FR-16 open questions | `open_questions` test; `questions.md` absent |
| FR-17 done means audited | `selfcheck_audit` test; this audit; evidence rules |
| FR-18 failure modes and self-check | `SKILL.md` Failure modes and Session mistakes; 43 row scenarios in `rdd-failure-modes.feature`; `failure_scenarios` and `selfcheck` tests |
| NFR-01 picture in chat | `SKILL.md` Forms; `scenario_contract` and `selfcheck_picture` tests |
| NFR-02 card budget | `SKILL.md` Workflow 0; `TZ.md` section 5; text rule only |
| NFR-03 deterministic validation | `test_validate_is_deterministic`; tracker owns verdicts |
| NFR-04 Python 3.10+ stdlib, exit codes | imports are stdlib; exit 0 and 2 asserted by tests; 1 reserved |
| NFR-05 no credentials or side effects | tracker reads and writes only workspace files; tests run in temp dirs |
| NFR-06 single source of truth | `tz_no_tasks` (TZ without tasks or evidence), `todo_format` (TODO without Gherkin), `task_files`, `task_paths`, `scenario_contract`; tests |
| NFR-07 planted bad artifact per rule | `test_rules_and_bad_artifacts_match`; 27 `test_bad_artifact_*` tests |

## Limits

- The tracker checks structure and state, not execution.
- Scenario files are checked structurally (tags, order, invariants, failure-row coverage) on the live workspace; behavioral scenarios run as Python fixture tests.
- The open-source mirror differs from the workspace only by sanitization.

## Independent review

- RddReview accept: tasks 01, 02, 03, 04, 05, 06 and this audit.
