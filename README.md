<img src="images/logo.webp" alt="skilliosis" width="100%">

## Contents

- [Install](#install)
- [Changelog](CHANGELOG.md)
- [The agents](#the-agents)
  - [Base](#base): [write-a-skill](#write-a-skill), [llm-docs](#llm-docs), [rdd](#rdd), [skilliosis](#skilliosis)
  - [Analytics](#analytics): [autodrawio-v2](#autodrawio-v2), [d2](#d2)
  - [Development](#development): [issue](#issue), [org-md-docx-pdf](#org-md-docx-pdf), [ru-formal](#ru-formal), [skill-opensource](#skill-opensource)
  - [Research](#research): [summarize-media](#summarize-media)

## Install

### Python skill manager (`skilliosis.py`)

Zero-dependency Python 3.9+ CLI manager to list, inspect, install, update, and remove skills for the unified **Agents store (`~/.agents/skills`)**, **OMP**, **Pi**, **opencode**, **Antigravity (`agy`)**, **Claude Code**, and **OpenAI Codex** (works from a local clone or standalone):

```sh
# Standalone download + interactive picker
curl -fsSL https://raw.githubusercontent.com/veschin/skilliosis/main/skilliosis.py -o skilliosis.py &&
  python3 skilliosis.py

# Recommended: install once into the unified ~/.agents/skills store
# (read natively by Antigravity, OMP, opencode, Codex, and Pi)
python3 skilliosis.py install --all --target agents

# Or target specific harnesses / project folders
python3 skilliosis.py list
python3 skilliosis.py status
python3 skilliosis.py install d2 rdd --target agents,claude-code
python3 skilliosis.py install --all --target agents --project
python3 skilliosis.py update --target all
python3 skilliosis.py remove d2 --target agents
```

Flags: `--target agents,omp,pi,opencode,agy,claude-code,codex,all` (aliases `unified`, `dsh`, `claude`, `antigravity`, `openai-codex`), `--dest DIR`, `--project` (project-local folders), `--dry-run`, `--source DIR`, `--remote`, `--tar-url URL` (or `SKILLIOSIS_TAR_URL`), `--json` (`list`/`status`).

### Shell installers (Linux, macOS, Windows)

Run the installer for your platform, then choose a detected harness.

#### Linux and macOS

```sh
installer="$(mktemp)" &&
  curl -fsSL https://raw.githubusercontent.com/veschin/skilliosis/main/install.sh -o "$installer" &&
  bash "$installer"
```

#### Windows

Run this in PowerShell 5.1 or later:

```powershell
$installer = Join-Path $env:TEMP 'skilliosis-install.ps1'
Invoke-WebRequest -UseBasicParsing -ErrorAction Stop -Uri 'https://raw.githubusercontent.com/veschin/skilliosis/main/install.ps1' -OutFile $installer
& $installer
```

#### Installer options

Pass these options to `bash "$installer"` on Linux and macOS or `& $installer` on Windows:

| Action | Linux and macOS | Windows |
| --- | --- | --- |
| List detected harnesses without installing | `--list` | `-List` |
| Install to a specific folder without the picker | `--dest DIR` | `-Dest DIR` |
| Install one top-level skill, such as `write-a-skill` | `--skill write-a-skill` | `-Skill write-a-skill` |
| Install into every detected harness without the picker | `-y` | `-Yes` |

> [!TIP]
> **One folder for every harness:** `~/.agents/skills` (and `.agents/skills`
> per project) is natively discovered by Antigravity (`agy`), OMP, opencode,
> OpenAI Codex, Pi, and DeepSeek Harness. For Claude Code, symlink
> `~/.claude/skills -> ../.agents/skills` to avoid duplicate copies. Restart
> Codex after installing - it scans skills at startup.

<details>
<summary>Manual install and the full destination table</summary>

No script? The skills are plain folders in the repo tarball - copy them
wherever your harness looks. `DEST` is the folder from the table below
(`~` is `%USERPROFILE%` on Windows):

```sh
DEST="${DEST:-$HOME/.agents/skills}"; mkdir -p "$DEST"; curl -fsSL https://github.com/veschin/skilliosis/archive/refs/heads/main.tar.gz | tar -xz --strip-components=2 -C "$DEST" skilliosis-main/skills
```

```powershell
$dest="$env:USERPROFILE/.agents/skills"; New-Item -ItemType Directory -Force -Path $dest | Out-Null; $t="$env:TEMP/skilliosis.tar.gz"; Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/veschin/skilliosis/archive/refs/heads/main.tar.gz" -OutFile $t; tar -xzf $t -C $dest --strip-components=2 skilliosis-main/skills; Remove-Item $t
```

| Harness | Personal | Per project |
| --- | --- | --- |
| Unified (`agents` - agy, OMP, opencode, Codex, Pi, DeepSeek Harness) | `~/.agents/skills` | `.agents/skills` |
| OMP | `~/.omp/agent/managed-skills` | `.omp/skills` |
| Pi | `~/.pi/agent/skills` | `.pi/skills` |
| opencode | `~/.config/opencode/skills` | `.opencode/skills` |
| Antigravity (`agy`) | `~/.gemini/config/skills` | `.agents/skills` |
| Claude Code | `~/.claude/skills` (or symlink `../.agents/skills`) | `.claude/skills` |
| OpenAI Codex | `~/.codex/skills` (also reads `~/.agents/skills`) | `.agents/skills` (or `.codex/skills`) |

Windows needs `tar.exe`, built in since Windows 10 1803. Append a skill name
to the archive path to install just that skill.

</details>

## The agents

skilliosis collects portable, cross-harness agent skills following Agent Skills
Spec v1 (`<name>/SKILL.md`). Each skill is a self-contained directory with a
`SKILL.md`, optional embedded `SUBSKILL.md` modules, and any scripts it needs.

### Base

#### [write-a-skill](skills/write-a-skill/)

<img src="images/write-a-skill.webp" alt="Skillogenesis" width="160">

- **Purpose:** Create, improve, migrate, or audit portable cross-harness Agent Skills (unified `$HOME/.agents/skills` store, `$HOME`/`$SKILL_ROOT` zero-hardcode rules, `SUBSKILL.md` convention for nested subskills).
- **Result:** A validated skill conforming to Agent Skills Spec v1 across Antigravity, OMP, opencode, Codex, Claude Code, and Pi, or a mechanical audit report of violations.
- **Scripts:**
  - `validate-skills.py` validates YAML frontmatter, description lengths (`<=1024`), portability (no hardcoded machine/harness paths), shadow duplicates, live harness discovery (`doctor --live`), and installs a portable Git `pre-commit` hook.
  - `test_validate_skills.py` runs 18 unit tests covering planted defects, portability checks, shadow detection, and hook installation.

#### [llm-docs](skills/llm-docs/)

<img src="images/llm-docs.webp" alt="Flash-cilla" width="160">

- **Purpose:** Document how a repository or service actually works, recover missing facts in `docs/llm/`, or refresh docs after source changes.
- **Result:** Evidence-backed pages in `docs/llm/` generated via `--render` from a `verify.json` manifest pinned to a Git revision, with `quickstart.md` as the mandatory first-page runbook and `templates.md` as the schema reference.
- **Scripts:**
  - `scout-repo.py` inventories the repository.
  - `validate.sh` launches the documentation validator.
  - `validate.py` checks links, rejects unregistered prose, and replays evidence.
  - `markdown.lua` extracts Markdown structure for validation.
  - `symbols.py` dispatches symbol extraction.
  - `symbols.cjs` extracts JavaScript and TypeScript declarations.
  - `symbols.rb` extracts Ruby declarations.
  - `lsp_symbols.py` reads symbols from language servers.
  - `run-limited.py` limits CPU and memory.
  - `check-resource-scope.sh` checks support for those limits.
  - `backfill-dates.sh` fills in missing document dates.

#### [rdd](skills/rdd/)

- **Purpose:** Enforce a strict 8-stage E2E engineering lifecycle (`01-analysis`..`08-integration` + `00-cross-cutting` PoC and 1-3 pass blind-spot review) backed by five embedded `SUBSKILL.md` modules: `bestpractices` (SQLite v3), `evidence-based-research`, `distill`, `gherkin`, and `ponytail`.
- **Result:** One agreed outcome-only result card, Wave 0 mode selection (`prototype` vs `full_parity` with a reference-extracted Parity Machine), stage-queried practices from `bestpractices.sqlite` (76 verified practices across 17 categories and 4 typed templates), replayable research packages (`evidence-based-research`), facts-only Registered Report distillates (`distill`), English Gherkin 3 acceptance scenarios (`gherkin`), `TZ.md` requirements, a generated `TODO.md` index (`todo.py render`), typed English-only `tasks/*.toml` (`probe`/`impl`/`gate`), calibrated Frozen Judges (`GUARD`/`TARGET`/`BENCH`), a 14-check adversarial design gate, minimal root-cause code discipline (`ponytail`), independent 6-point zero-trust review with a 22-class failure taxonomy, blocking `RETRO`/`WAVE-EXIT` gates, a pinned `card.json` and ledger, and a final audit against the card.
- **Embedded subskills (`SUBSKILL.md`):**
  - `bestpractices/SUBSKILL.md` -- YAML->SQLite v3 stage practice catalog (76 practices, bilingual FTS5).
  - `evidence-based-research/SUBSKILL.md` -- preregistered research protocol, source capture, quote/stats replay, and ZIP archiving.
  - `distill/SUBSKILL.md` -- facts-only Registered Report distillate with provenance labels and mechanical hard gate.
  - `gherkin/SUBSKILL.md` -- evidence-backed English `Given`/`When`/`Then` scenario authoring.
  - `ponytail/SUBSKILL.md` -- reuse-first, stdlib-first minimal working diff and root-cause discipline.
- **Scripts:**
  - `scripts/todo.py` (Python 3.11+ stdlib `tomllib`) renders `TODO.md`, validates TZ, TODO, task files, scenarios, contracts, card and ledger, audits live links (`audit-links`), auto-executes `fitness` and `verify` commands on `done`, and records state, passes and review evidence.
  - `scripts/test_todo.py` runs 57 planted bad-artifact and v3 TOML tests covering every validator rule.
  - `bestpractices/scripts/validate.py` + `build_db.py` + `test_bestpractices.py` validate typed YAML datasets (76 practices), compile deterministic read-only `bestpractices.sqlite`, verify DB/YAML hash sync, and run 15 calibration tests.
  - `evidence-based-research/scripts/research.py` + `test_research.py` + `test_protocol.py` archive sources, extract verbatim quotes, compute paired/unpaired statistics, verify release receipts, and run 36 protocol and replay tests.
  - `distill/scripts/check.sh` enforces required Registered Report sections, provenance labels, zero session URIs, and zero opinion wording.

#### [skilliosis](skills/skilliosis/)

- **Purpose:** Let an agent directly inspect, install, update, and remove `skilliosis` skills across the unified `~/.agents/skills` store, OMP, Pi, opencode, Antigravity (`agy`), Claude Code, OpenAI Codex, or custom folders using the bundled manager script.
- **Result:** Verified skill installation, update, or removal with pre-mutation `status` / `--dry-run` checks and post-mutation status confirmation.
- **Scripts:**
  - `skilliosis.py` lists available skills, reports per-harness sync status (`up-to-date` / `outdated`), and atomically installs, updates, or removes skills (works from a local clone or standalone via GitHub tarball).

### Analytics

#### [autodrawio-v2](skills/autodrawio-v2/)

<img src="images/autodrawio-v2.webp" alt="Drawioeba" width="160">

- **Purpose:** Build or inspect C4 diagrams that use draw.io's native shapes.
- **Result:** An editable `.drawio` diagram built from JSON, or JSON extracted from an existing diagram.
- **Scripts:**
  - `build_c4.py` builds diagrams.
  - `parse_c4.py` extracts diagram contents.
  - `open_c4.py` opens diagrams in draw.io Desktop or emits editor URLs.
  - `route_links.py` routes connectors.
  - `fix_layout.py` adjusts container frames and connector attachments.

#### [d2](skills/d2/)

- **Purpose:** Author, audit, and render formal software architecture diagrams in D2 v0.12 (context, container, sequence, SQL/ERD, data-flow) with C4 monochrome mode, auto-trace edge coloring, TALA best-seed, and deterministic `/audit` checks.
- **Result:** Clean `.d2` source verified against `d2-server` (`POST /audit`), plus optional `.svg`/`.png` exports.
- **Requires:** Local [`veschin/d2-server`](https://github.com/veschin/d2-server) (`http://localhost:3333`, overridable via `D2_SERVER`).
- **Scripts:**
  - `d2ctl.sh` checks server health, formats `.d2`, runs deterministic `audit`, previews PNGs, renders SVGs/PNGs, and extracts embedded D2 source from PNGs.

### Development

#### [issue](skills/issue/)

<img src="images/issue-acceptance-and-issue-authoring.webp" alt="Issuella" width="160">

- **Purpose:** Unified tracker-issue workflow covering both authoring new issues from verified evidence and assessing/accepting existing issues before implementation.
- **Result:** Either an evidence-backed title and issue body (reproduction steps, observed vs expected behavior, acceptance checks) previewed before explicit submission, or a claim-by-claim acceptance verdict (`accept`, `accept with narrower scope`, `already satisfied`, `disagree`, `unresolved`) verified against primary sources.
- **Scripts:**
  - `create-issue.sh` prints a local JSON preview by default, or submits an explicitly approved issue to GitHub or GitLab (`--publish`).

#### [org-md-docx-pdf](skills/org-md-docx-pdf/)

<img src="images/org-md-docx-pdf.webp" alt="Formatella" width="160">

- **Purpose:** Export Markdown or Org documents, including documents with Russian text.
- **Result:** A DOCX or PDF file.
- **Scripts:**
  - `convert-md-org.py` runs the Pandoc conversion.
  - `scout-deps.sh` reports which conversion tools are installed.

#### [ru-formal](skills/ru-formal/)

- **Purpose:** Write or revise technical or business Russian text (notes, status updates, architecture descriptions, comparisons, call stacks, reports, proposals, specifications, letters) in clean, uniform, native Russian without jargon, meta-text, agent dump, or bureaucracy.
- **Result:** Clean, concise Russian text produced through four silent thinking phases (Selection -> Structure -> Form -> Review), with uniform lists, atomic comparison tables, and zero scaffolding unless requested; large external-source documents (`[full-doc]`) also use `check-evidence.py`.
- **Scripts:**
  - `check-evidence.py` verifies verbatim quotes of an evidence file against web sources for `[full-doc]` deliverables.

#### [skill-opensource](skills/skill-opensource/)

<img src="images/skill-opensource.webp" alt="Openospora" width="160">

- **Purpose:** Prepare an agent skill for sharing without editing the original.
- **Result:** A separate directory or ZIP archive with personal details and session history removed.
- **Scripts:**
  - `scan-personal.sh` reports possible personal markers in JSON.

### Research

#### [summarize-media](skills/summarize-media/)

<img src="images/summarize-media.webp" alt="Recapella" width="160">

- **Purpose:** Summarize or critique a YouTube video, article, or pasted text.
- **Result:** A Markdown post with a source link, contents, a summary in source order, and a separate critique.
- **Scripts:**
  - `scout-video.sh` checks video metadata and caption availability.
  - `fetch-transcript.py` fetches captions and writes plain text and chunks.
