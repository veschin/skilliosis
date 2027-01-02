# RDD Subskill: Bestpractices (Schema v3: YAML -> SQLite Catalog)

**Parent skill:** `$SKILL_ROOT/SKILL.md` (`rdd` owns this subskill; not a standalone top-level skill).
Set `SKILL_ROOT` to the directory containing `rdd`'s `SKILL.md`.

HARD GATE: For any complex task under `rdd`, run the 8 stages in strict order and query `$SKILL_ROOT/bestpractices/bestpractices.sqlite` (read-only SQL) at EVERY active stage — always pulling BOTH the active stage AND `00-cross-cutting` (`WHERE stage IN ('<stage>', '00-cross-cutting')`). Never skip a stage, never leak implementation details into Stage 1, and never invent a catalog practice that SQLite did not return.

## Portable Paths & Templates
- Database (read-only): `$SKILL_ROOT/bestpractices/bestpractices.sqlite`
- Source of truth (YAML): `$SKILL_ROOT/bestpractices/datasets/<stage>/<category>/<id>.yaml`
- 4 Canonical Templates: `$SKILL_ROOT/bestpractices/templates/{procedure,research_method,probe_oracle,engineering_rule}.yaml`
- Scripts: `validate.py`, `build_db.py`, `test_bestpractices.py` under `$SKILL_ROOT/bestpractices/scripts/`
- Batch Digitization Guide: `$SKILL_ROOT/bestpractices/docs/batch-digitization.md`

## Stage-by-Stage Mandatory Rules (WHAT, WHICH Practice, WHY)

| Stage ID | Mandatory Actions & Cited Dataset Practices | Why (Failure Mode Prevented) |
|---|---|---|
| `00-cross-cutting` | **`risk_retiring_probe_poc`** (`probe_oracle`): run a cheap executable PoC on ANY stage instead of guessing. **`iterative_blind_spot_review`** (`procedure`): run 1-3 adversarial review passes before closing ANY stage. | Eliminates speculation and catches blind spots before they cascade downstream. |
| `01-analysis` | **`scoped_adversarial_interview`** (check repo/docs first; ask 1 sharp branch question at a time with recommendation), **`outcome_first_result_card`** (strictly future result, zero stack/code talk), **`bad_paths_and_invariants`**, plus `operational_problem_definition` / `project_plan` / `system_cost_benefit_analysis`. | Prevents redundant questions already answered in files, premature architecture debates, and vague goals without failure invariants. |
| `02-research` | **`research_methodology_and_scout_poc`** FIRST (pick optimal research method + run 1-2 cheap scout PoCs before bulk collection), then **`alternative_discovery`**, **`comparative_evaluation`**, and **`deterministic_dry_run_profile`** when profiling real corpora. | Stops mindless bulk volume dumping; discovers high-signal options early and freezes evaluation criteria before gathering decision data. |
| `03-research-review` | **`evidence_distillate_and_method_audit`** (strict evidence-based method compliance + facts-only verbatim distillate with provenance labels), **`eligibility_screen`**, **`analytical_input_validation`**, **`design_feasibility_assessment`**. | Blocks opinions, paraphrases, and unverified claims from polluting design; only replayed facts and verbatim quotes survive into TZ. |
| `04-design` | **`evidence_anchored_architecture`** (anchor every requirement, constraint, and decision strictly to Stage 1 analysis + Stage 3 distillate = TZ), **`adversarial_design_gate`** (attack proposal first, authz boundary, budgets, `keep/fix/remove`), plus domain cards (`database_architecture`, `application_data_model`, `computer_system_design`, `process_model`, `process_controls`). | Prevents architecture invented from thin air; forces return to Stage 1/2 whenever a design choice lacks requirement or evidence backing. |
| `05-prototyping` | **`calibrated_frozen_judge`** (`reference=0`, `planted-bad!=0`) + deep architectural probes (`performance_test_environment`, `software_system_model_analysis`, `risk_retiring_probe_poc`) before scaling. | Ensures verification harness actually catches broken code instead of rubber-stamping broken prototypes. |
| `06-implementation` | **`spec_traced_behavior_tests`** (EVERY test MUST cite a TZ requirement or real source of truth/oracle — forbid filler tests), **`red_first_tdd_slice`**, plus domain rules (`service_operation_extension`, `scheduled_job`, `outbound_notification`, `existing_software_modification`, `test_design_artifact`). | Eliminates useless coverage-padding tests and unwired code; locks expected system behavior directly to TZ and real oracles. |
| `07-review` | **`zero_trust_six_point_review`** (independent 6-point audit + whole-class sweep), **`performance_report`**, **`documentation_review`** (+ cross-cutting `iterative_blind_spot_review`). | Prevents author self-approval, symptom-only patches, fake benchmarks, and desynced artifacts. |
| `08-integration` | **`walking_skeleton_and_live_wire`** (live entrypoint wiring + consumer blast-radius check: unwired code = 0% done), **`release_readiness_method_definition`**, **`public_hygiene_and_gate_close`**. | Guarantees the final live product actually works end-to-end without breaking adjacent user journeys or leaking stale artifacts. |

## SQLite Schema (v3 — Zero Dead Tables)
- `stages(id, stage_order, title_ru, gate_rule)` — `00-cross-cutting` + 8 stages.
- `categories(stage, category, title_ru, description_en)` — 17 canonical categories.
- `practices(id, kind, stage, category, title_ru, summary_en, applies, excludes, tags_ru, tags_en, status, rel_path, inputs_json, steps_json, kind_payload_json, checks_json, bad_paths_json, rules_json, sources_json)`
- `practices_fts(id, kind, stage, category, title_ru, summary_en, applies, tags_ru, tags_en)` — bilingual FTS5 (`excludes` intentionally unindexed).
- `metadata(key, value)` — `schema_version=3`, `corpus_sha256`, `practice_count`.

### Query 0 — Taxonomy Map (~220 tokens)
```sh
sqlite3 -readonly -json "$SKILL_ROOT/bestpractices/bestpractices.sqlite" \
  "SELECT s.stage_order, c.stage, c.category, c.title_ru, COUNT(p.id) AS cnt
   FROM stages s JOIN categories c ON c.stage = s.id
   LEFT JOIN practices p ON p.stage = c.stage AND p.category = c.category AND p.status = 'verified'
   GROUP BY c.stage, c.category ORDER BY s.stage_order, c.category;"
```

### Query 1 — Active Stage + Cross-Cutting Shortlist (Always Run First)
Stage browse (returns current stage AND `00-cross-cutting` PoC/review rules):
```sh
sqlite3 -readonly -json "$SKILL_ROOT/bestpractices/bestpractices.sqlite" \
  "SELECT id, kind, stage, category, title_ru, applies, excludes
   FROM practices WHERE stage IN ('04-design', '00-cross-cutting') AND status = 'verified'
   ORDER BY stage, category, id;"
```
Bilingual FTS5 search (**HARD RULE: always double-quote hyphenated terms like `"dry-run"` or `"тест-план"` — bare hyphens crash FTS5**):
```sh
sqlite3 -readonly -json "$SKILL_ROOT/bestpractices/bestpractices.sqlite" \
  "SELECT p.id, p.kind, p.stage, p.title_ru, p.applies, p.excludes
   FROM practices_fts f JOIN practices p ON p.id = f.id
   WHERE p.stage IN ('02-research', '00-cross-cutting') AND p.status = 'verified'
     AND practices_fts MATCH 'методол* OR альтернатив* OR \"dry-run\"'
   ORDER BY bm25(practices_fts, 0, 0, 0, 0, 10.0, 5.0, 3.0, 10.0, 8.0) LIMIT 6;"
```

### Query 2 — Full Contract Fetch (Only for Matched IDs Passing `applies`/`excludes`)
```sh
sqlite3 -readonly -json "$SKILL_ROOT/bestpractices/bestpractices.sqlite" \
  "SELECT id, kind, title_ru, inputs_json, steps_json, kind_payload_json, checks_json, bad_paths_json, rules_json, sources_json
   FROM practices WHERE id IN ('evidence_anchored_architecture', 'adversarial_design_gate');"
```

## Escape Valves & Catalog Updates
- **`[UNCOVERED]`:** If no practice matches `applies` without violating `excludes`, never force-fit a card; declare `[UNCOVERED]` with a proposed observable check.
- **`[SIMPLE]`:** Trivial one-line edits or direct lookups skip the 8-stage pipeline.
- **Rebuild after YAML edits:**
  ```sh
  python3 "$SKILL_ROOT/bestpractices/scripts/validate.py" && \
  python3 "$SKILL_ROOT/bestpractices/scripts/build_db.py" && \
  python3 "$SKILL_ROOT/bestpractices/scripts/build_db.py" --verify
  ```

Self-check before yielding: active stage + `00-cross-cutting` queried read-only, Stage 1 stayed strictly outcome-only with zero redundant questions, research chose methodology + scout PoC before bulk work, Stage 3 produced facts-only distillate, design traced to TZ, every test cited a TZ requirement or oracle, 1-3 review passes ran, and integration verified the live product.
