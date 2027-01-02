# Changelog

## 2027-01-02 v2.0 catalog / installers / skilliosis
- Added: unified `skills/issue/` merging issue authoring and issue acceptance with `scripts/create-issue.sh` and prompt-injection consent guard
- Added: `agents` (`~/.agents/skills`, `.agents/skills`) and `codex` (`~/.codex/skills`, `.codex/skills`) targets in `skilliosis.py`, `skills/skilliosis/`, `install.sh`, and `install.ps1`
- Added: `skills/write-a-skill/scripts/validate-skills.py` and `test_validate_skills.py` (18 tests) enforcing cross-harness Agent Skills Spec v1, zero-hardcode portability (`$HOME`/`$SKILL_ROOT`), shadow detection, and live harness discovery
- Added: `skills/llm-docs/quickstart.md` mandatory first-page runbook and hardened prose/manifest enforcement in `validate.py`
- Changed: embedded `evidence-based-research`, `distill`, `gherkin`, and `ponytail` as `SUBSKILL.md` modules inside `skills/rdd/` (v3.2) and rebuilt `bestpractices.sqlite` with updated subskill paths and clean public provenance
- Changed: rewrote `skills/write-a-skill/SKILL.md` for unified cross-harness authoring (`$HOME/.agents/skills`)
- Changed: updated `README.md` and `AGENTS.md` to reflect the 11-skill catalog and direct cross-harness validation workflow
- Removed: standalone `distill`, `evidence-based-research`, `gherkin` (embedded into `rdd`), `issue-authoring` and `issue-acceptance` (merged into `issue`), and retired `architect-partner`, `code-guard`, `todo-planning`, `web-research-protocol` along with their unused cover images

## 2027-01-02 2db1ac4 rdd
- Added: 8-stage E2E lifecycle (`01-analysis`..`08-integration`) plus cross-cutting `00-cross-cutting` layer (on-demand PoCs and 1-3 pass blind-spot reviews)
- Added: embedded `bestpractices/` YAML-to-SQLite v3 subskill (`SUBSKILL.md`, 4 typed templates, 76 verified practices across 17 categories, `bestpractices.sqlite` with bilingual FTS5)
- Added: `validate.py`, `build_db.py`, `test_bestpractices.py` (15 tests), and `docs/batch-digitization.md`
- Changed: restricted Stage 1 strictly to future outcome framing and scoped the ten-step pipeline as a leaf-task sub-loop inside Stages 6-8
- Removed: external `MA` workflow dependency in favor of the embedded `bestpractices` SQLite catalog

## 2026-12-29 ca87be5 rdd
- Added: Wave 0 mode fork (`prototype` vs `full_parity` with Parity Machine) and English-only technical artifacts rule
- Added: v3 typed `tasks/*.toml` (`probe`/`impl`/`gate`), `todo.py render`, `audit-links`, auto-executing `fitness`/`verify` on `done`, and 57 tests in `test_todo.py`
- Added: BP-05 #9-#14 adversarial design/boundary/hygiene gates, 22-class failure taxonomy, and BP-11 project-scoped epic automation (`GUARD`/`TARGET`/`BENCH`)
- Changed: sanitized all paths to portable `$SKILL_ROOT`

## 2026-12-28 585e039 ru-formal
- Changed: rebuilt skill around 4 silent internal phases (Selection, Structure, Form, Review) so only clean final prose is emitted
- Changed: sanitized skill for open-source release
- Removed: bundled `README.md` and `README.evidence.json` demo files from `skills/ru-formal/`

## 2026-12-28 8ed2760 skilliosis
- Added: self-contained `skills/skilliosis/` agent skill with bundled `scripts/skilliosis.py` manager
- Added: non-interactive safety gates (`status` scouting before mutations, `--dry-run` preview, protection of non-catalog skills)

## 2026-12-28 ebef174 installers / skilliosis.py
- Fixed: hardened `install.ps1` with explicit `tar` and TLS checks for Windows
- Fixed: improved Windows path handling, atomic replacement, and read-only file safety in `skilliosis.py`

## 2026-12-28 4aac134 installers
- Added: Pi (`~/.pi/agent/skills`) and Antigravity (`~/.gemini/config/skills`, `.agents/skills`) target parity in `install.sh` and `install.ps1`

## 2026-12-28 44a2a12 skilliosis.py
- Added: zero-dependency Python 3.9+ skill manager CLI (`list`, `status`, `install`, `update`, `remove`, `--dry-run`, `--json`, `--project`, `--dest`)
- Added: 27 unit tests in `tests/test_skilliosis.py`

## 2026-12-28 9c8729d d2
- Added: `skills/d2/` for formal architecture diagrams targeting `d2-server` v0.12 (context, container, sequence, ERD, data-flow)
- Added: `scripts/d2ctl.sh` helper with C4 monochrome auto-trace, TALA layout, and deterministic audit support

## 2026-12-27 364a373 rdd
- Added: `skills/rdd/reference.md` holding long-form rule blocks
- Changed: slimmed `skills/rdd/SKILL.md` to follow `write-a-skill` conventions

## 2026-12-25 c45336b rdd
- Added: staged planning, ten-step task pipeline, pre-code architecture and overengineering gate, and blocking retrospectives

## 2026-12-24 cf79b2e rdd
- Added: `scripts/test_todo.py` planted bad-artifact validator test suite
- Added: `card.json`, `ledger.jsonl`, and `docs/audit.md` closing the skill's self-audit baseline

## 2026-12-24 2609ae7 rdd
- Added: `00_index.md`, `TZ.md`, `TODO.md`, `docs/contracts/rdd-artifacts.md`, 6 task files in `tasks/`, and 6 Gherkin scenario files in `scenarios/`

## 2026-12-22 4787193 ru-formal
- Changed: standardized glossaries into two fixed-column tables (terms and abbreviations)
- Fixed: replaced inline semicolon enumerations of 3+ items with nested lists

## 2026-12-22 a975e50 ru-formal
- Added: `skills/ru-formal/` skill for structured Russian technical and business writing (`SKILL.md`, `patterns.md`, GOST/research references, `scripts/check-evidence.py`)

## 2026-12-21 da96e49 rdd
- Added: `skills/rdd/` skill with result-card workflow, `scripts/todo.py` tracker, `grill-me.md` interview guide, and 16 domain pitfall packs (`packs/`)
- Removed: workstation paths and unpublished companion references

## 2026-12-08 db9034d / c43811c evidence-based-research
- Added: `skills/evidence-based-research/` with `scripts/research.py` CLI, replay/hash verification, quote extraction, Gherkin features, and tests
- Fixed: made the skill self-contained and fixed single-skill `tar` listing under `pipefail`
- Removed: references to unpublished companion skills and private catalogues

## 2026-11-26 0fc3a9b catalog (10 skills)
- Added: `autodrawio-v2`, `code-guard`, `distill`, `issue-acceptance`, `issue-authoring`, `org-md-docx-pdf`, `skill-opensource`, `summarize-media`, `todo-planning`, and `web-research-protocol`
- Added: README catalog sections and preserved draw.io palette license and highlighted/plain PDF conversion

## 2026-11-26 0cb92f8 gherkin / llm-docs
- Added: `skills/gherkin/` (evidence-backed English Gherkin 3 scenarios) and `skills/llm-docs/` (compact repository docs for agent sessions)

## 2026-09-09 3303e38 installers / README
- Added: `install.sh` (Bash) and `install.ps1` (PowerShell) detect-and-ask installers
- Changed: redesigned `README.md` with hero layout, agent cards, and command-first installer examples

## 2026-09-09 eecc8a3 / bb85b9f architect-partner / write-a-skill
- Added: initial public release of `skilliosis` with `skills/architect-partner/` (including development domain and sub-skills) and `skills/write-a-skill/`
- Added: compressed WebP logo and cover artwork (`images/`)
