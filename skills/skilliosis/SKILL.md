---
name: skilliosis
description: "Use when asked to install, update, remove, list, or check status of skilliosis skills across the unified ~/.agents/skills store and agent harnesses (OMP, Pi, opencode, Antigravity/agy, Claude Code, Codex), or to sync skills into a project or custom folder."
---

# HARD GATE

1. **Never invoke interactive mode from an agent shell.** Always pass an explicit subcommand (`list`, `status`, `install`, `update`, `remove`) and explicit targets (`--target ...` or `--dest DIR`); non-TTY interactive invocation exits `2`.
2. **Scout before mutating.** Run `status --json` first. If a target skill is already installed and marked `outdated`, inspect or confirm with the user before overwriting — local copies may hold harness-specific paths or private files. Exception tags (state explicitly when used): `[fresh-install]` (target skill does not exist yet), `[force-overwrite]` (user explicitly confirmed replacing drifted local files). No tag = no exception.
3. **Never delete non-skilliosis skills.** Use `remove` only for skill names verified in `status`; `--all` removes catalog skills only.

Set `SKILL_ROOT` to the directory containing this `SKILL.md`.
Primary script: `python3 "$SKILL_ROOT/scripts/skilliosis.py"` (Python 3.9+, stdlib only; defaults to fetching the GitHub tarball when run outside a clone, or reads a local checkout via `--source DIR`).

## Current state

| Fact | Verified state | Date |
|---|---|---|
| Script runtime | Python 3.9+ stdlib only; works standalone (GitHub tarball) or local (`--source DIR`) | 2027-01-02 |
| Harness targets (defaults; verify currency at use time) | `agents` (`~/.agents/skills`, `.agents/skills` — unified store for agy/OMP/opencode/Codex/Pi/dsh), `omp` (`~/.omp/agent/managed-skills`, `.omp/skills`), `pi` (`~/.pi/agent/skills`, `.pi/skills`), `opencode` (`~/.config/opencode/skills`, `.opencode/skills`), `agy` (`~/.gemini/config/skills`, `.agents/skills`), `claude-code` (`~/.claude/skills`, `.claude/skills`), `codex` (`~/.codex/skills`, `.codex/skills`) <!-- portable-ignore: harness target registry --> | 2027-01-02 |
| Target aliases | `unified`/`dsh` -> `agents`, `claude` -> `claude-code`, `antigravity` -> `agy`, `openai-codex` -> `codex`, `all` -> all detected harnesses; `--dest DIR` for any custom folder | 2027-01-02 |
| Safety guarantees | Atomic per-skill replacement, zero symlink/path-traversal escapes, read-only file handling, `--dry-run` on all mutations | 2027-01-02 |

## Workflow

1. **Scout (read-only).** Run `list` and `status` to observe available skills, detected harnesses, and drift (`up-to-date` vs `outdated`):
   ```sh
   python3 "$SKILL_ROOT/scripts/skilliosis.py" list
   python3 "$SKILL_ROOT/scripts/skilliosis.py" status --json
   ```
   Done when: target harness key(s), scope (personal vs `--project`), and exact skill list are verified from live output.

2. **Preview (dry-run).** For any `install --all`, `update`, or `remove` touching existing skills, preview first:
   ```sh
   python3 "$SKILL_ROOT/scripts/skilliosis.py" install d2 --target agents --dry-run
   ```
   Done when: planned targets and skill names match the request with zero unexpected overwrites (or `[fresh-install]` / `[force-overwrite]` stated).

3. **Apply.** Execute the exact mutating command:
   ```sh
   # Recommended: install once into the unified ~/.agents/skills store
   python3 "$SKILL_ROOT/scripts/skilliosis.py" install d2 rdd --target agents
   python3 "$SKILL_ROOT/scripts/skilliosis.py" install --all --target agents --project

   # Or target specific harnesses explicitly
   python3 "$SKILL_ROOT/scripts/skilliosis.py" install d2 --target agy,opencode,codex

   # Update already-installed catalog skills only (never installs new ones)
   python3 "$SKILL_ROOT/scripts/skilliosis.py" update --target all

   # Remove specific skills or all catalog skills (leaves custom skills intact)
   python3 "$SKILL_ROOT/scripts/skilliosis.py" remove d2 --target agents
   ```
   Pass `--source /path/to/skilliosis` for offline local-clone installs, or `SKILLIOSIS_TAR_URL=...` / `--tar-url URL` for mirrors.
   Done when: command exits `0` and prints every affected target path.

4. **Verify.** Re-run `status --json` (and if installing a skill with scripts, smoke-check its entrypoint):
   ```sh
   python3 "$SKILL_ROOT/scripts/skilliosis.py" status --target <targets> --json
   ```
   Done when: every installed/updated skill reports `"up-to-date"` and every removed skill is absent.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Exit `2`: `Interactive mode requires a TTY` | Script invoked without a subcommand in an agent shell | Pass explicit subcommand + `--target` or `--dest` |
| Exit `2`: `Cannot combine --all with explicit skill names` | Both `--all` and skill names passed to `install`/`remove` | Pass either `--all` or explicit skill names, not both |
| Exit `2`: `No harnesses detected for --target all` | Target harness dirs/CLIs do not exist yet | Name targets explicitly (`--target agents` or `--target agy,claude-code`) or use `--dest DIR` |
| Exit `1`: `Skill(s) not installed in selected target(s)` on `update` | `update` only refreshes already-installed skills | Use `install <skill>` for first-time installation |
| Exit `1`: `Failed to fetch archive` | Offline environment or custom mirror required | Pass `--source /path/to/local/skilliosis` or `--tar-url URL` |
| Skill marked `outdated` (`*`) right after local edits | Local copy intentionally differs from upstream (custom paths or private files) | Do not run `update` blindly; inspect diff before overwriting (`[force-overwrite]`) |

## Scripts

| Script | Purpose |
|---|---|
| `python3 "$SKILL_ROOT/scripts/skilliosis.py" list [--json]` | Read-only catalog of available skills and descriptions |
| `python3 "$SKILL_ROOT/scripts/skilliosis.py" status [--target ...] [--dest DIR] [--project] [--json]` | Read-only harness detection and `up-to-date` / `outdated` audit |
| `python3 "$SKILL_ROOT/scripts/skilliosis.py" install [SKILL...\|--all] --target ...\|--dest DIR [--project] [--dry-run]` | Atomically install skills into target harness(es) |
| `python3 "$SKILL_ROOT/scripts/skilliosis.py" update [SKILL...] --target ...\|--dest DIR [--project] [--dry-run]` | Refresh already-installed catalog skills |
| `python3 "$SKILL_ROOT/scripts/skilliosis.py" remove [SKILL...\|--all] --target ...\|--dest DIR [--project] [--dry-run]` | Safely uninstall catalog skills without touching custom skills |

## Session mistakes

None yet.

Self-check before yielding: scouted with `status` first; no interactive call in non-TTY; `--dry-run` or exception tag (`[fresh-install]` / `[force-overwrite]`) verified before overwriting drifted local skills; post-mutation `status` confirmed every target path.
