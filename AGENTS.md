# Repository Guidelines

## Project Overview

skilliosis is a curated public collection of portable, cross-harness Agent
Skills following **Agent Skills Spec v1** (`skills/<name>/SKILL.md`), together
with a zero-dependency Python skill manager (`skilliosis.py`), Bash/PowerShell
installers (`install.sh`, `install.ps1`), and automated test suites.

All published skills are designed to live in a single unified store
(`$HOME/.agents/skills`, read natively by Antigravity `agy`, OMP, opencode,
OpenAI Codex, Pi, and DeepSeek Harness; symlinked to `~/.claude/skills` for
Claude Code) or in per-harness / project-local skill directories.

## Key Directories & Files

- `skills/<name>/SKILL.md` -- top-level public skills (depth-1 discovery).
- `skills/<name>/<subskill>/SUBSKILL.md` -- embedded subskills (named
  `SUBSKILL.md`, never `SKILL.md`, so recursive scanners in opencode/Codex do
  not duplicate or shadow top-level skills).
- `skills/<name>/scripts/` -- runnable helpers and unit tests (executable
  modes preserved).
- `skilliosis.py` -- zero-dependency Python 3.9+ skill manager CLI (`list`,
  `status`, `install`, `update`, `remove`). Must stay byte-for-byte identical
  to `skills/skilliosis/scripts/skilliosis.py` (enforced by
  `tests/test_skilliosis.py`).
- `install.sh` / `install.ps1` -- public dependency-free shell installers
  supporting `SKILLIOSIS_TAR_URL` for mirrors and offline testing.
- `tests/test_skilliosis.py` -- unit and PTY tests for `skilliosis.py`.
- `README.md` -- hand-written catalog and install guide matching `skills/` and
  `images/`.
- `CHANGELOG.md` -- dated release log (`Added` / `Changed` / `Fixed` /
  `Removed`).

## Conventions & Public Hygiene

- **Agent Skills Spec v1:** depth-1 `<name>/SKILL.md`, strict YAML frontmatter
  (`name` matching directory slug `1..64` chars, `description` `1..1024` chars,
  no non-standard top-level keys).
- **Zero-hardcode portability:** never hardcode `/home/<user>`, `/Users/<user>`,
  or harness-specific skill folders (`~/.omp/...`, `~/.gemini/config/skills`,
  `~/.claude/skills`, etc.) inside published skills. Use `$SKILL_ROOT`,
  `$SUBSKILL_ROOT`, `$HOME`, or self-locating scripts (`Path(__file__).resolve()`).
  Legitimate harness-registry files or leak-guard fixtures must carry explicit
  structured `portable-ignore: <reason>` or `portable-ignore-file: <reason>`
  annotations in comment syntax (`# ...`, `// ...`, or `<!-- ... -->`).
- **Public hygiene:** never commit private infrastructure skills, internal
  organization names, private model aliases, credentials, `.git` subdirs,
  `__pycache__`, `*.pyc`, or `.DS_Store` under `skills/`.
- **Dependency-free tooling:** `skilliosis.py` (Python 3.9+ stdlib),
  `skills/write-a-skill/scripts/validate-skills.py` (Python 3.10+ stdlib +
  optional PyYAML), `skills/rdd/scripts/todo.py` (Python 3.11+ stdlib), and
  `install.sh`/`install.ps1` have zero external package dependencies.

## Verification & QA Gates

Run all verification suites sequentially before committing:

```sh
# 1. Cross-harness spec & portability validation across all public skills
python3 -B skills/write-a-skill/scripts/validate-skills.py validate --store skills

# 2. Skill manager & bundled-copy parity tests
python3 -B -m unittest discover -s tests -p 'test_*.py'

# 3. Per-skill self-test suites
python3 -B skills/write-a-skill/scripts/test_validate_skills.py
python3 -B -m unittest discover -s skills/rdd/scripts -p 'test_*.py'
python3 -B -m unittest discover -s skills/rdd/bestpractices/scripts -p 'test_*.py'
python3 -B -m unittest discover -s skills/rdd/evidence-based-research/scripts -p 'test_*.py'

# 4. DB/YAML sync check for rdd/bestpractices
python3 -B skills/rdd/bestpractices/scripts/validate.py &&
  python3 -B skills/rdd/bestpractices/scripts/build_db.py --verify
```

After any change to `install.sh` or `install.ps1`, run the full installer
branch matrix (interactive, `--dest`, `--skill`, `-y`, `--list`, no-harness)
against a local tarball via `SKILLIOSIS_TAR_URL=file:///...` before committing.
