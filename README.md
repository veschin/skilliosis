<img src="images/logo.webp" alt="skilliosis" width="100%">

## Contents

- [Install](#install)
- [Changelog](CHANGELOG.md)
- [The agents](#the-agents)
  - [Base](#base): [write-a-skill](#write-a-skill), [llm-docs](#llm-docs), [reflection](#reflection), [distill](#distill), [todo-planning](#todo-planning), [rdd](#rdd), [skilliosis](#skilliosis)
  - [Analytics](#analytics): [architect-partner](#architect-partner), [calculator](#calculator), [data-architect](#data-architect), [gherkin](#gherkin), [autodrawio-v2](#autodrawio-v2), [d2](#d2)
  - [Development](#development): [development](#development-work-orders), [code-guard](#code-guard), [issue-acceptance](#issue-acceptance), [issue-authoring](#issue-authoring), [org-md-docx-pdf](#org-md-docx-pdf), [ru-formal](#ru-formal), [skill-opensource](#skill-opensource)
  - [Research](#research): [evidence-based-research](#evidence-based-research), [web-research-protocol](#web-research-protocol), [summarize-media](#summarize-media)

## Install

### Python skill manager (`skilliosis.py`)

Zero-dependency Python 3.9+ CLI manager to list, inspect, install, update, and remove skills for **OMP**, **Pi**, **opencode**, **Antigravity (`agy`)**, and **Claude Code** (works from a local clone or standalone):

```sh
# Standalone download + interactive picker
curl -fsSL https://raw.githubusercontent.com/veschin/skilliosis/main/skilliosis.py -o skilliosis.py &&
  python3 skilliosis.py

# Or non-interactive commands (from a clone or standalone script)
python3 skilliosis.py list
python3 skilliosis.py status
python3 skilliosis.py install d2 --target omp,pi,opencode,agy,claude-code
python3 skilliosis.py install --all --target agy --project
python3 skilliosis.py update --target all
python3 skilliosis.py remove d2 --target agy
```

Flags: `--target omp,pi,opencode,agy,claude-code,all` (aliases `claude`, `antigravity`), `--dest DIR`, `--project` (project-local folders), `--dry-run`, `--source DIR`, `--remote`, `--tar-url URL` (or `SKILLIOSIS_TAR_URL`), `--json` (`list`/`status`).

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
> One folder can feed several tools: `.claude/skills` serves Claude Code and
> opencode, `.agents/skills` serves DeepSeek Harness, opencode and recent
> Codex builds. Restart Codex after installing - it scans skills at startup.

<details>
<summary>Manual install and the full destination table</summary>

No script? The skills are plain folders in the repo tarball - copy them
wherever your harness looks. `DEST` is the folder from the table below
(`~` is `%USERPROFILE%` on Windows):

```sh
DEST="${DEST:-$HOME/.claude/skills}"; mkdir -p "$DEST"; curl -fsSL https://github.com/veschin/skilliosis/archive/refs/heads/main.tar.gz | tar -xz --strip-components=2 -C "$DEST" skilliosis-main/skills
```

```powershell
$dest="$env:USERPROFILE/.claude/skills"; New-Item -ItemType Directory -Force -Path $dest | Out-Null; $t="$env:TEMP/skilliosis.tar.gz"; Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/veschin/skilliosis/archive/refs/heads/main.tar.gz" -OutFile $t; tar -xzf $t -C $dest --strip-components=2 skilliosis-main/skills; Remove-Item $t
```

| Harness | Personal | Per project |
| --- | --- | --- |
| OMP | `~/.omp/agent/managed-skills` | `.omp/skills` |
| Pi | `~/.pi/agent/skills` | `.pi/skills` |
| opencode | `~/.config/opencode/skills` | `.opencode/skills` |
| Antigravity (`agy`) | `~/.gemini/config/skills` | `.agents/skills` |
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.codex/skills` | no native support - set `CODEX_HOME` per project |
| DeepSeek Harness | `~/.agents/skills` (or `~/.dsh/skills`) | `.agents/skills` (or `.dsh/skills`) |

Windows needs `tar.exe`, built in since Windows 10 1803. Append a skill name
to the archive path to install just that skill.

</details>

## The agents

skilliosis collects agent skills from the author's daily OMP setup. Each skill
is a directory with a `SKILL.md` and any files it needs.

### Base

#### [write-a-skill](skills/write-a-skill/)

<img src="images/write-a-skill.webp" alt="Skillogenesis" width="160">

- **Purpose:** Create, revise, or audit an OMP skill.
- **Result:** An installed `SKILL.md` for a new or revised skill, or a list of rules that need fixing after an audit.
- **Scripts:** None.

#### [llm-docs](skills/llm-docs/)

<img src="images/llm-docs.webp" alt="Flash-cilla" width="160">

- **Purpose:** Document a repository or update its docs after a code change.
- **Result:** Pages in `docs/llm/` and a `verify.json` manifest that ties claims to evidence at a Git revision.
- **Scripts:**
  - `scout-repo.py` inventories the repository.
  - `validate.sh` launches the documentation validator.
  - `validate.py` checks links and replays evidence.
  - `markdown.lua` extracts Markdown structure for validation.
  - `symbols.py` dispatches symbol extraction.
  - `symbols.cjs` extracts JavaScript and TypeScript declarations.
  - `symbols.rb` extracts Ruby declarations.
  - `lsp_symbols.py` reads symbols from language servers.
  - `run-limited.py` limits CPU and memory.
  - `check-resource-scope.sh` checks support for those limits.
  - `backfill-dates.sh` fills in missing document dates.

#### [reflection](skills/architect-partner/reflection/)

<img src="images/reflection.webp" alt="Reflectospira" width="160">

- **Purpose:** Turn confirmed mistakes and owner-approved conventions from a work session into project rules.
- **Result:** Prevention notes and conventions in `AGENTS.md`; `QUOTES.md` drops entries once their content is recorded elsewhere.
- **Scripts:** None of its own.

#### [distill](skills/distill/)

<img src="images/distill.webp" alt="Distillospora" width="160">

- **Purpose:** Preserve research facts without carrying over the author's opinions or recommendations.
- **Result:** A report with measurements, verbatim quotes, source references, and reproduction commands.
- **Scripts:**
  - `check.sh` checks required sections, provenance labels, and wording.

#### [todo-planning](skills/todo-planning/)

<img src="images/todo-planning.webp" alt="Plancton" width="160">

- **Purpose:** Break a specification into tasks that can be scheduled and checked.
- **Result:** A backlog where each task names an observable outcome, its source requirement, prerequisites, and an acceptance check.
- **Scripts:** None.

#### [rdd](skills/rdd/)

- **Purpose:** Enforce a strict 8-stage E2E engineering lifecycle (`01-analysis`..`08-integration` + `00-cross-cutting` PoC and 1-3 pass blind-spot review) backed by an embedded YAML->SQLite v3 `bestpractices` subskill, starting every request with an outcome-only result card.
- **Result:** One agreed outcome-only result card, Wave 0 mode selection (`prototype` vs `full_parity` with a reference-extracted Parity Machine), stage-queried best practices from `bestpractices.sqlite` (76 verified practices across 17 categories and 4 typed templates: `procedure`, `research_method`, `probe_oracle`, `engineering_rule`), `TZ.md` requirements, a generated `TODO.md` index (`todo.py render`), typed English-only `tasks/*.toml` (`probe`/`impl`/`gate`), Gherkin scenarios, calibrated Frozen Judges (`GUARD`/`TARGET`/`BENCH`), a 14-check adversarial design gate, independent 6-point zero-trust review with a 22-class failure taxonomy, blocking `RETRO`/`WAVE-EXIT` gates, a pinned `card.json` and ledger, and a final audit against the card. Long-form rule blocks live in `reference.md`; SQLite subskill guide in `bestpractices/SUBSKILL.md`.
- **Scripts:**
  - `scripts/todo.py` (Python 3.11+ stdlib `tomllib`) renders `TODO.md`, validates TZ, TODO, task files, scenarios, contracts, card and ledger, audits live links (`audit-links`), auto-executes `fitness` and `verify` commands on `done`, and records state, passes and review evidence.
  - `scripts/test_todo.py` runs 57 planted bad-artifact and v3 TOML tests covering every validator rule.
  - `bestpractices/scripts/validate.py` + `build_db.py` + `test_bestpractices.py` validate typed YAML datasets (4 templates, 76 practices), compile deterministic read-only `bestpractices.sqlite` with bilingual FTS5 (excluding `excludes` from FTS5), verify DB/YAML hash sync, and run 15 calibration tests.

#### [skilliosis](skills/skilliosis/)

- **Purpose:** Let an agent directly inspect, install, update, and remove `skilliosis` skills across OMP, Pi, opencode, Antigravity (`agy`), Claude Code, or custom folders using the bundled manager script.
- **Result:** Verified skill installation, update, or removal with pre-mutation `status` / `--dry-run` checks and post-mutation status confirmation.
- **Scripts:**
  - `skilliosis.py` lists available skills, reports per-harness sync status (`up-to-date` / `outdated`), and atomically installs, updates, or removes skills (works from a local clone or standalone via GitHub tarball).

### Analytics

#### [architect-partner](skills/architect-partner/)

<img src="images/architect-partner.webp" alt="Architectococcus" width="160">

- **Purpose:** Design a subsystem, storage layout, or data flow within an existing system.
- **Result:** An agreed specification with decisions tied to verbatim user quotes and linked evidence.
- **Scripts:**
  - `guard.sh` checks protected artifacts.
  - `quotes.sh` maintains the quote book.
  - `ref.sh` maintains the SQLite claims graph.
  - `check-links.sh` checks links in older Markdown reference files.

#### [calculator](skills/architect-partner/calculator/)

<img src="images/calculator.webp" alt="Calculobacillus" width="160">

- **Purpose:** Size a system using agreed inputs and documented estimates.
- **Result:** An XLSX workbook with formulas and a written justification for the inputs.
- **Scripts:**
  - `create.py` builds the workbook.
  - `check.py` evaluates formulas.
  - `check_usage.py` flags unused inputs.
  - `unwind.py` prints a result's calculation tree.

#### [data-architect](skills/architect-partner/data-architect/)

<img src="images/data-architect.webp" alt="Databacter" width="160">

- **Purpose:** Explain how databases, storage formats, and data pipelines work.
- **Result:** A plain-language explanation with a concrete example and the tradeoff behind the design.
- **Scripts:** None.

#### [gherkin](skills/gherkin/)

<img src="images/gherkin.webp" alt="Gherkinella" width="160">

- **Purpose:** Turn business rules into acceptance scenarios and expose conflicts before implementation.
- **Result:** English `Given`/`When`/`Then` scenarios for agreed behavior, with open decisions written as separate questions.
- **Scripts:** None.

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

#### [development](skills/architect-partner/development/) work orders

<img src="images/development.webp" alt="Gearococcus" width="160">

- **Purpose:** Delegate research, implementation, experiments, or benchmarks within a fixed scope.
- **Result:** A work order with the expected artifact, output location, and verification command. The worker returns the artifact or a refusal report.
- **Scripts:** None of its own.

#### [code-guard](skills/code-guard/)

<img src="images/code-guard.webp" alt="Guardococcus" width="160">

- **Purpose:** Check changed Python, shell, Go, Rust, JavaScript, and TypeScript files.
- **Result:** A text or JSON report of lint and formatting findings, with supported fixes applied when requested.
- **Scripts:**
  - `guard.py` runs the available checks and fixes.

<img src="images/issue-acceptance-and-issue-authoring.webp" alt="Issuella, shared by issue-acceptance and issue-authoring" width="160">

#### [issue-acceptance](skills/issue-acceptance/)

- **Purpose:** Decide which parts of an existing issue justify a change.
- **Result:** A review that records each claim, its evidence, and whether to accept it, narrow it, reject it, or leave it open.
- **Scripts:** None.

#### [issue-authoring](skills/issue-authoring/)

- **Purpose:** Draft a tracker issue from verifiable evidence.
- **Result:** A title and body with reproduction steps where applicable, observed and expected results, and acceptance checks.
- **Scripts:**
  - `create-issue.sh` prints a local JSON preview or submits an approved issue to GitHub or GitLab.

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

- **Purpose:** Prepare an OMP skill for sharing without editing the original.
- **Result:** A separate directory or ZIP archive with personal details and session history removed.
- **Scripts:**
  - `scan-personal.sh` reports possible personal markers in JSON.

### Research

#### [evidence-based-research](skills/evidence-based-research/)

<img src="images/evidence-based-research.webp" alt="Evidentella" width="160">

- **Purpose:** Set the research method and criteria before collecting results, then test claims against archived sources and recorded measurements.
- **Result:** A Markdown report or JSONL claim records, with a local ZIP archive for replaying quotes and calculations.
- **Scripts:**
  - `research.py` archives sources, extracts quotes, computes statistics, and checks and releases reports.
  - `test_research.py` tests evidence replay and both report formats.
  - `test_protocol.py` tests protocol freezing, release, revision, and acceptance.
  - `research_steps.py` runs the CLI from the Behave scenarios.

#### [web-research-protocol](skills/web-research-protocol/)

<img src="images/web-research-protocol.webp" alt="Scoutella" width="160">

- **Purpose:** Research a question that requires multiple sources without letting the search run indefinitely.
- **Result:** A `synthesis.md` with claims and source quotes in standard mode, or a `research.json` evidence ledger in deep mode.
- **Scripts:**
  - `scout-research-state.py` validates deep-mode artifacts.
  - `scout-web-search-health.py` reports search-provider status.
  - `scout-searxng-health.sh` probes a SearXNG endpoint.

#### [summarize-media](skills/summarize-media/)

<img src="images/summarize-media.webp" alt="Recapella" width="160">

- **Purpose:** Summarize or critique a YouTube video, article, or pasted text.
- **Result:** A Markdown post with a source link, contents, a summary in source order, and a separate critique.
- **Scripts:**
  - `scout-video.sh` checks video metadata and caption availability.
  - `fetch-transcript.py` fetches captions and writes plain text and chunks.
