---
name: skill-opensource
description: "Use when asked to обезличить a skill, prepare it for open source or sharing (убрать личное, историю сессий, цитаты пользователя, .git), or package a sanitized skill copy as a zip. Runs a staging-copy pipeline - exclude personal files, read everything fully, marker scan, genericize dated attributions and session history, verify scripts, package - and never edits the original skill."
---

# Skill de-personalization (open-source prep)

HARD GATE: work happens ONLY on a staging copy in /tmp; the original skill directory is NEVER edited. Grep-clean is not clean - every shipped file is READ FULLY before packaging.

Set `SKILL_ROOT` to the absolute path of the directory containing this `SKILL.md`. Run the bundled scanner as `sh "$SKILL_ROOT/scripts/scan-personal.sh"`.

## Workflow (in order)

0. **Inventory.** List every file in the source skill, including dotfiles (`find`, hidden on). Classify: publishable vs personal-infrastructure.
1. **Stage.** Copy to `/tmp/<name>/`. EXCLUDE from the copy:
   - `.git/` - commit history carries author identity;
   - personal books and private content: quote books (QUOTES.md), REF books, correspondence, anything with the user's verbatim words or profanity;
   - `__pycache__/`, `*.pyc`, `.env*`, credentials, tokens.
   Rule: a file that exists only because of personal sessions (books, caches, logs, mirrors) does not ship.
2. **Read every remaining file fully** before editing a single line. Grep hits alone are not sanitization.
3. **Marker battery.** Run `sh "$SKILL_ROOT/scripts/scan-personal.sh" <staging-dir>` to report hard and soft matches as JSON. Supply an extra regex as the second argument or via `PERSONAL_MARKERS`, for example `'example-user|sample-project'`. Fix each hit or justify it as a false positive in the report.
4. **Genericize (text level):**
   - Drop personal attributions and dates; keep the rules they introduced.
   - Remove project names, user quotes, and session artifacts from history. Keep the `Current state` and `Session mistakes` headings with a neutral status line or "None yet."
   - Replace machine-specific paths with paths resolved from the installed skill root. Retain generic path references only where they explain installation or behavior.
   - Personal skill/tool/project names in examples -> generic class names ("home-infra skills, work trackers").
   - Personal measured data embedded in scripts/templates (skeleton values, hardware norms, compression ratios) -> `None`/placeholder; verify the script still runs.
   - Project jargon terms (own abbreviations, internal system names) -> rename to neutral equivalents, keep formulas/logic intact.
   - Remove assumptions about local mirrors, tools, or skills. Describe them as optional if they still help.
5. **Verify.** `bash -n` every `.sh`; `python3 -m py_compile` every `.py`; smoke-run changed scripts with bounded output (tiny file, remove after). Re-run the battery on the staging copy; each remaining hit is justified or fixed.
6. **Package.** From the staging parent: `zip -r <archive>.zip <names...> -x '*__pycache__*'`. Verify `unzip -l` matches the staging tree exactly - no excluded file slipped in.
7. **Report.** Per skill: what was stripped, what was kept and why, battery exit status and false-positive count, archive path.

## Failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Battery clean, personal content still ships | grep is necessary, not sufficient | Full read of every file (step 2) is the gate, not the scan |
| Sanitized copy broken | Edits touched script logic | py_compile / bash -n / smoke-run every changed script |
| Session mistakes section deleted | Over-stripping | Keep the header with "None yet." - other skills reference it |
| Measured data left in demo scripts | Numbers look generic | Embedded values in skeletons/norms are personal until proven generic; placeholder them |
| Excluded file in the zip | Zip built from the wrong tree or a stale archive | Zip only from staging; diff `unzip -l` against the staging listing |
| Documented command fails after moving the skill | The command uses a fixed installation path | Resolve the script from the installed skill root |
| False-positive flood drowns real hits | Bare short patterns ("omp", "pass", "token") | Battery uses anchored/compound patterns; triage soft hits, fix hard hits |

## Current state

The scanner is read-only. It requires a compatible `grep` (with recursive search and file exclusions) and Python 3. A scan is a screening aid, not a substitute for reading every shipped file.

## Scripts

| Script | Purpose |
|---|---|
| `sh "$SKILL_ROOT/scripts/scan-personal.sh" <dir> [extra-regex]` | Read-only marker scan. Writes JSON with `ok`, `dir`, `hard`, and `soft` on success. Pass extra patterns as the second argument or via `PERSONAL_MARKERS`. |

## Session mistakes

None yet.

Self-check before yielding: every file read fully; battery re-run clean or hits justified; changed scripts compile and smoke-run; zip listing matches staging; report names what was stripped and what was kept.
