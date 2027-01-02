---
name: write-a-skill
description: "Use when asked to create, improve, migrate, or audit an Agent Skill (global or project-local) across harnesses (Antigravity/agy, OMP, OpenCode, Codex, Claude Code, Pi). Enforces unified store placement, cross-harness Agent Skills format, zero-hardcode portability ($HOME, $SKILL_ROOT), and mechanical validation."
---

# HARD GATE

1. **Zero hardcoded paths.** Never write `/home/<user>`, `/Users/<user>`, `C:\Users\<user>`, `~<user>/`, harness-specific skill roots (`.omp/agent/managed-skills`, `.omp/agent/skills`, `.gemini/config/skills`, `.gemini/skills`, `.claude/skills`, `.pi/agent/skills`, `.config/opencode/skills`, `.codex/skills`), or `skill://` URIs in any skill file or script. Exception tag: comment `<!-- portable-ignore: <reason> -->` or `# portable-ignore: <reason>` on the exact line (or standalone comment `portable-ignore-file: <reason>` in lines 1-5 outside frontmatter for harness-registry tools or verbatim historical quote files). No structured tag + reason = no exception. <!-- portable-ignore: documents forbidden path rules -->
2. **One canonical store — never duplicate across harnesses.** Global skills live ONLY in `$HOME/.agents/skills/<name>/`; project-local skills live ONLY in `<repo>/.agents/skills/<name>/`. Never copy skills into harness-specific folders or call OMP `manage_skill`.
3. **Validate before finishing.** Run `python3 "${SKILL_ROOT:-$HOME/.agents/skills/write-a-skill}/scripts/validate-skills.py" validate --skill <name>` (or `skills-check validate --skill <name>` if symlinked on `PATH`). Exit `0` is mandatory before declaring done.

`SKILL_ROOT="${SKILL_ROOT:-$HOME/.agents/skills/write-a-skill}"`
Validator CLI: `python3 "$SKILL_ROOT/scripts/validate-skills.py"` (optional shortcut: `ln -sf "$SKILL_ROOT/scripts/validate-skills.py" "$HOME/.local/bin/skills-check"`).

## Current state

| Fact | Verified state | Date |
|---|---|---|
| Canonical global store | `$HOME/.agents/skills/<name>/SKILL.md` (natively read by `agy`, `omp`, `opencode`, `codex`, `pi`; `$HOME/.claude/skills` symlinked for Claude Code) <!-- portable-ignore: claude symlink bridge doc --> | 2027-01-02 |
| Project-local store | `<repo>/.agents/skills/<name>/SKILL.md` (committed to project VCS) | 2027-01-02 |
| Format contract | Agent Skills Spec v1 intersection: depth-1 dir, strict YAML, `name == dirname` (`^[a-z0-9]+(-[a-z0-9]+)*$`, `1..64`), `description` `1..1024` (Codex hard cap), standard keys only | 2027-01-02 |
| Mechanical gate | `validate-skills.py validate` + `doctor [--live]` + portable git pre-commit hook | 2027-01-02 |

## Phase 0 — Scope: global or project-local?

Test: *"If this repository vanished, would the skill still mean anything?"*
- **Yes -> Global:** `$HOME/.agents/skills/<name>/` (reusable across projects: CLI workflows, methodologies, personal infra).
- **No -> Project-local:** `<repo>/.agents/skills/<name>/` (tied to one repository's build/deploy/conventions).

## Phase 1 — Understand

1. Read primary docs and live system state. Never rely on memory; live state overrides prose.
2. Read sibling skills touching the same domain; resolve contradictions before adding new rules.
3. Identify high-blast-radius operations (require HARD GATE + dry-run/rollback) and repetitive tasks.

## Phase 2 — Experiment (Scripts)

1. Write read-only scout scripts first (`scripts/scout-*.sh` or `.py`): JSON to stdout only, `set -uo pipefail` (never `-e` in scouts), degrade gracefully with `null` fields.
2. Write mutating action scripts second: backup -> mutate -> verify -> rollback, with `--dry-run`. Never auto-restart live services without a HARD GATE confirmation.
3. **Self-locating scripts (mandatory):** scripts resolve their own root dynamically — never hardcode even `$HOME/.agents/skills`:
   - Bash: `SKILL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"`
   - Python: `SKILL_ROOT = Path(__file__).resolve().parent.parent`
   - Sibling skill from script: `SKILLS_ROOT="${SKILLS_ROOT:-$(cd "$SKILL_ROOT/.." && pwd)}"` / `Path(__file__).resolve().parents[2]`
   - User files/configs: `$HOME/...`, `${XDG_CONFIG_HOME:-$HOME/.config}/...`, `Path.home()`.

## Phase 3 — Write SKILL.md (Portable & Cross-Harness)

**Operational rules, NOT reference dumps.** Target `<= 150` lines; push bulky material to `./references/` or `./docs/` via progressive disclosure.

- **Frontmatter (strict Agent Skills Spec v1):**
  - `name`: lowercase slug (`1..64`, matches folder name).
  - `description`: **trigger-first** (`1..1024` chars — answers *WHEN* to invoke, not *WHAT* it contains; always double-quote if containing `:`, `@`, `*`, `[`, `#`).
  - Optional standard keys only: `license`, `compatibility` (`<= 500`), `metadata` (string->string), `allowed-tools`, `disable-model-invocation`, `argument-hint`. Never emit `x-omp-provenance` or top-level `version`.
- **Portable path rules inside `SKILL.md`:**
  - Declare once near the top: `SKILL_ROOT="${SKILL_ROOT:-$HOME/.agents/skills/<name>}"` (or `.agents/skills/<name>` for project-local).
  - Invoke scripts with `"$SKILL_ROOT/scripts/<name>"` (or inline `"${SKILL_ROOT:-$HOME/.agents/skills/<name>}/scripts/<name>"` so stateless shell calls work with zero prior env setup).
  - Use `$HOME/...` (safe inside double quotes) and XDG variables (`${XDG_CONFIG_HOME:-$HOME/.config}`, `${XDG_DATA_HOME:-$HOME/.local/share}`) for user paths outside the skill.
  - Reference other skills by name (e.g. `rdd` skill) or `${SKILLS_ROOT:-$HOME/.agents/skills}/<other>/...`; never `skill://`.
- **Required sections:** `HARD GATE` · `Current state` (dated table/line) · `Failure modes` (symptom->cause->fix) · `Session mistakes` (always present) · `Scripts` (table with `$SKILL_ROOT/scripts/...`) · closing `Self-check before yielding`.

## Phase 4 — Validate & Commit

1. Keep directory clean: depth-1 only, unique `name` across all `SKILL.md` files (including nested subskills), zero `.git`, `.DS_Store`, broken symlinks, or symlinks escaping the skill root (runtime caches like `__pycache__` and `node_modules` stay untracked via `.gitignore`).
2. Run validation and script self-tests:
   ```sh
   python3 "$SKILL_ROOT/scripts/validate-skills.py" validate --skill <name>
   ```
3. For global store changes, commit inside `$HOME/.agents/skills` (pre-commit hook re-runs validation) and periodically verify harness wiring with `python3 "$SKILL_ROOT/scripts/validate-skills.py" doctor --live`.

## Research preservation

When preserving research inside a skill, store facts-only distillates in `./researches/NN-topic.md` with `./researches/README.md` and one pointer line in `SKILL.md`. Distillates contain verbatim quotes/measurements with provenance labels only (pass `$HOME/.agents/skills/rdd/distill/scripts/check.sh`).

## Craft & Failure modes

- **Invocation = description (WHEN, not WHAT):** lead with concrete trigger situations; collapse duplicate synonyms.
- **Checkable completion criteria & artifact-producing procedures:** every step ends in a verifiable state or output, not vague advice.
- **Escape valves + top-and-tail:** HARD GATE at top, echoed self-check at bottom; every exception requires an explicit tag.

| Symptom | Cause | Fix |
|---|---|---|
| Skill silently missing in Codex | `description > 1024` chars or invalid YAML (unquoted `:`) | Run `validate-skills.py validate`; quote YAML and trim description `<= 1024` |
| Skill missing in `agy` or `omp` | Nested depth-2 folder (`cat/skill/SKILL.md`) or shadow copy in old harness dir | Flatten to depth-1; run `validate-skills.py doctor` to clear shadows |
| Script fails across harnesses or machines | Hardcoded `/home/<user>` or harness-specific skill path | Use `$SKILL_ROOT` in `SKILL.md` and `BASH_SOURCE[0]` / `Path(__file__)` in scripts |
| Premature completion / sprawl / no-op | Fuzzy step endings, bulky reference inline, or default-behavior prose | Sharpen criteria, move reference to `./references/`, delete no-op lines |

## Scripts

| Command | Purpose |
|---|---|
| `python3 "$SKILL_ROOT/scripts/validate-skills.py" validate [--store DIR] [--skill NAME]` | Validate Agent Skills Spec v1 frontmatter, depth-1 layout, artifacts, and zero-hardcode portability |
| `python3 "$SKILL_ROOT/scripts/validate-skills.py" doctor [--live]` | Audit shadow copies across all harnesses, Claude symlink bridge, external configs, and live CLI discovery |
| `python3 "$SKILL_ROOT/scripts/validate-skills.py" install-hook` | Install executable git pre-commit validation hook in `$HOME/.agents/skills` |
| `python3 "$SKILL_ROOT/scripts/test_validate_skills.py"` | Run calibrated positive + planted-bad Frozen Judge test suite |

Optional `PATH` shortcut: `ln -sf "$SKILL_ROOT/scripts/validate-skills.py" "$HOME/.local/bin/skills-check"`.

## Session mistakes

- 2027-01-02: Previous `write-a-skill` mandated hardcoded `~/.omp/agent/managed-skills/...` paths, `manage_skill`, and `reuse/` mirrors — caused multi-harness drift and machine lock-in; replaced with single canonical `$HOME/.agents/skills` store and `$HOME`/`$SKILL_ROOT` portability gate. <!-- portable-ignore: historical mistake log -->

Self-check before yielding: placed in `$HOME/.agents/skills/<name>` (global) or `<repo>/.agents/skills/<name>` (local); zero hardcoded home/harness paths or `skill://` URIs (or explicit structured `portable-ignore: <reason>`); `validate-skills.py validate --skill <name>` exited `0`. <!-- portable-ignore: self-check rule reminder -->
