# Batch Digitization Protocol (Schema v3: 4 Typed Templates)

## Purpose
Digitize raw engineering sources — skills, standards, or task corpora — into validated, observable, bilingual YAML cards for `bestpractices.sqlite` using parallel worker agents with a strict orchestrator review gate.

## 4 Canonical Templates (`templates/`)
Every YAML card MUST declare `kind` and satisfy its template contract:
1. `$SKILL_ROOT/bestpractices/templates/procedure.yaml` (`kind: procedure`): requires `inputs`, `steps`, `return_trigger`.
2. `$SKILL_ROOT/bestpractices/templates/research_method.yaml` (`kind: research_method`): requires `inputs`, `steps`, `method_selection`, `evidence_rules`, `disqualifiers`.
3. `$SKILL_ROOT/bestpractices/templates/probe_oracle.yaml` (`kind: probe_oracle`): requires `inputs`, `steps`, `hypothesis`, `calibration` (`reference_pass`, `planted_bad_fail`), `stop_threshold`.
4. `$SKILL_ROOT/bestpractices/templates/engineering_rule.yaml` (`kind: engineering_rule`): requires `inputs`, `steps`, non-empty `rules` (`id`, `condition`, `guidance`).

## Pipeline (`Dry-Run Profile -> Disjoint Draft Batches -> Audit -> Promote -> Rebuild`)
1. **Zero-Cost Dry-Run Triage:**
   Profile raw inputs deterministically first; drop out-of-scope noise and map remaining items to canonical `(stage, category)` pairs in `scripts/validate.py:CATEGORIES`.
2. **Worker Ownership & Isolation:**
   - Assign **3-6 disjoint cards per worker** (`status: draft`).
   - Workers NEVER edit `bestpractices.sqlite`, `SUBSKILL.md`, `SKILL.md`, or existing `verified` cards.
   - Workers validate each created file individually:
     ```sh
     python3 "$SKILL_ROOT/bestpractices/scripts/validate.py" --file <path>
     ```
3. **Mandatory Quality Rules for Every Digitized Card:**
   - Preserve exact scope boundaries (`applies` and `excludes`) from the source — never expand scope.
   - Use ONLY canonical `(stage, category)` pairs defined in `scripts/validate.py:CATEGORIES`.
   - Author concrete, non-generic `steps` and **observable `checks`** (`criterion` + concrete artifact/command `evidence` distinct from `criterion`).
   - Author `>= 2` concrete `bad_paths` (failure case + preserved invariant).
   - Provide bilingual search fields (`title_ru`, `>= 4` Cyrillic `tags_ru`, `>= 4` `tags_en`, zero duplicates).
   - Cite exact source traceability without inventing standard section numbers.
   - Quote any YAML scalar containing `: ` to prevent YAML mapping parse errors.
4. **Orchestrator Acceptance Gate (Never Auto-Promote):**
   - Orchestrator audits every `draft` card line-by-line for source accuracy, observable checks, kind-specific fields, and clean `excludes`.
   - Only after audit: flip `status: draft` -> `status: verified`, then run `validate.py`, `build_db.py`, `build_db.py --verify`, and `test_bestpractices.py`.
