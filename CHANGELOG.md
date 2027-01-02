# Changelog

The 20 most recent major changes across all skills, installers, and tooling in `skilliosis`.

---

## 1. `rdd`: 8-stage E2E lifecycle and embedded `bestpractices` SQLite subskill (`2027-01-02`, `2db1ac4`)
- Locked a single canonical 8-stage engineering lifecycle (`01-analysis` through `08-integration`) plus a cross-cutting layer (`00-cross-cutting`) for on-demand PoCs and 1-3 pass blind-spot reviews at every stage.
- Embedded the `bestpractices` YAML-to-SQLite v3 subskill directly inside `skills/rdd/bestpractices/` with 76 verified practices across 17 categories and 4 typed templates (`procedure`, `research_method`, `probe_oracle`, `engineering_rule`).
- Added bilingual FTS5 search (with `excludes` intentionally unindexed to avoid false matches), deterministic compilation (`validate.py`, `build_db.py --verify`), and 15 calibration tests.
- Enforced Stage 1 outcome-only framing (sharp interview, zero premature stack/code discussion), methodology-first research with scout PoCs, facts-only evidence distillates, TZ-anchored design, and spec/oracle-motivated tests.

## 2. `rdd`: v3 upgrade with TOML tasks, Parity Mode, and epic automation (`2026-12-29`, `ca87be5`)
- Added the Wave 0 mode fork (`prototype` vs `full_parity`) with a machine-extracted 100% Parity Machine and differential oracle for rewrites and migrations.
- Upgraded `todo.py` and `test_todo.py` (57 tests) to typed English-only `tasks/*.toml` (`probe`, `impl`, `gate`), generated `TODO.md` rendering, live-link auditing (`audit-links`), and automatic `fitness`/`verify` execution on `done`.
- Expanded the architecture gate to 14 checks (adversarial design first, scale/license honesty, access-control boundaries, dry-run profiling, public-safe naming) and added project-scoped epic automation (`GUARD`/`TARGET`/`BENCH` fitness layers) and a 22-class failure taxonomy.

## 3. `ru-formal`: v2 rebuild around 4 silent phases (`2026-12-28`, `585e039`)
- Rebuilt the Russian technical and business writing skill around 4 silent internal phases (Selection, Structure, Form, Review) so only clean final prose is emitted without meta-text or agent dump.
- Enforced strict form matching (uniform tables with bare numbers and units in headers, bullet lists for 3+ items, plain Russian verbs without bureaucracy) and sanitized the skill for open-source distribution.

## 4. `skilliosis`: self-contained manager skill for agents (`2026-12-28`, `8ed2760`)
- Added `skills/skilliosis/` bundling the standalone manager script so agents can inspect, install, update, and remove catalog skills across harnesses non-interactively.
- Added safety gates requiring read-only `status` scouting before mutations, `--dry-run` previews, and strict protection of non-catalog custom skills.

## 5. Windows installers and CLI safety hardening (`2026-12-28`, `ebef174`)
- Hardened `install.ps1` with explicit `tar` and TLS checks for reliable Windows installation.
- Improved Windows path handling, atomic replacement, and read-only file safety inside `skilliosis.py`.

## 6. Cross-harness installer parity (`2026-12-28`, `4aac134`)
- Added Pi (`~/.pi/agent/skills`) and Antigravity (`~/.gemini/config/skills`, `.agents/skills`) detection and install targets to `install.sh` and `install.ps1` matching `skilliosis.py`.

## 7. Python CLI skill manager (`2026-12-28`, `44a2a12`)
- Introduced `skilliosis.py` (stdlib-only Python 3.9+) with `list`, `status`, `install`, `update`, and `remove` commands, `--dry-run`, `--json` output, `--project` scope, and custom `--dest` support.
- Added automated unit test coverage (`tests/test_skilliosis.py`) for discovery, drift detection (`up-to-date` vs `outdated`), atomic installs, and path-traversal protection.

## 8. New skill: `d2` architecture diagrams (`2026-12-28`, `9c8729d`)
- Published the open-source `d2` skill for authoring, reviewing, and rendering software architecture diagrams (context, container, sequence, ERD, data-flow) targeting `d2-server` v0.12.
- Included C4 monochrome auto-trace conventions, TALA layout workflows, and deterministic audit checks.

## 9. `rdd`: compact `SKILL.md` + `reference.md` split (`2026-12-27`, `364a373`)
- Refactored `skills/rdd/SKILL.md` per `write-a-skill` best practices to keep the operational core concise while moving long-form rule blocks into `reference.md`.
- Standardized portable `$SKILL_ROOT` references across all companion guides and contracts.

## 10. `rdd`: staged planning, ten-step pipeline, and architecture gate (`2026-12-25`, `c45336b`)
- Added top-level staged planning, the ten-step task execution loop with return rules, pre-code architecture and overengineering checks, and blocking retrospectives every 2-3 tasks and at stage boundaries.

## 11. `rdd`: validator test suite and self-audit baseline (`2026-12-24`, `cf79b2e`)
- Added planted bad-artifact tests in `scripts/test_todo.py` covering every validator rule and closed the skill's own dogfooding audit baseline.

## 12. `rdd`: separated task files, Gherkin scenarios, and ledger (`2026-12-24`, `2609ae7`)
- Enforced strict separation between `TZ.md` (requirements), `TODO.md` (index), `tasks/` (one task per file), `scenarios/` (Gherkin bad paths first), `card.json`, and an append-only `ledger.jsonl`.

## 13. `ru-formal`: structured glossary tables and list rules (`2026-12-22`, `4787193`)
- Standardized glossaries into two fixed-column tables (terms and abbreviations) and banned inline semicolon chains of 3+ items in favor of nested lists.

## 14. New skill: `ru-formal` (`2026-12-22`, `a975e50`)
- Published the formal Russian technical writing skill with GOST/research references, verbatim evidence support, a mechanical citation checker (`check-evidence.py`), and a self-written demo document.

## 15. New skill: `rdd` (`2026-12-21`, `da96e49`)
- Published the Result-Driven Development skill centered on a first-turn visual result card, single-agreement discipline, `todo.py` tracking, `grill-me.md` interviewing, and 16 domain pitfall packs (`packs/`).

## 16. New skill: `evidence-based-research` (`2026-12-08`, `db9034d`, `c43811c`)
- Published the reproducible evidence-based research workflow with its `research.py` CLI, source snapshot hashing, verbatim quote extraction, replay validation, test suite, and self-contained packaging.

## 17. Ten portable skills added to the catalog (`2026-11-26`, `0fc3a9b`)
- Expanded the catalog with 10 sanitized, portable skills and full README documentation:
  - `autodrawio-v2` (automated draw.io diagram generation with preserved palette license),
  - `code-guard` (post-edit diagnostics and lint checks across Python, shell, Go, Rust, and JS/TS),
  - `distill` (facts-only Registered Report distillate with `check.sh` opinion and provenance gate),
  - `issue-acceptance` and `issue-authoring` (fact-checked issue triage and structured issue drafting),
  - `org-md-docx-pdf` (document format conversion with optional syntax-highlighted PDF export),
  - `skill-opensource` (pre-publication hygiene and open-source packaging for skills),
  - `summarize-media` (structured summaries for audio, video, and media inputs),
  - `todo-planning` (specification breakdown into schedulable, checkable task backlogs),
  - `web-research-protocol` (bounded multi-source web verification workflow).

## 18. New skills: `gherkin` and `llm-docs` (`2026-11-26`, `0cb92f8`)
- Added `gherkin` (evidence-backed English Gherkin 3 scenario authoring with bad-path discipline) and `llm-docs` (concise repository documentation structure for agent sessions).

## 19. One-line Bash and PowerShell installers (`2026-09-09`, `3303e38`, `b3142eb`)
- Added dependency-free `install.sh` and `install.ps1` installers with automatic harness detection, non-interactive flags, and command-first README examples.

## 20. Initial public release of `skilliosis` (`2026-09-09`, `eecc8a3`, `574aade`, `bb85b9f`)
- Launched `skilliosis` as a public catalog of daily-use agent skills starting with `architect-partner` (including its development domain and sub-skills) and `write-a-skill` (skill authoring methodology), complete with compressed WebP cover art and catalog layout.
