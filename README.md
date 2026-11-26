<img src="images/logo.webp" alt="skilliosis" width="100%">

## Contents

- [Install](#install)
- [The agents](#the-agents)
  - [Base](#base)
  - [Analytics](#analytics)
  - [Development](#development)
  - [Research](#research)

## Install

The installer detects the harnesses present on your machine and asks where
to put the skills. Point it at a folder yourself with `--dest` when you know
better.

Linux, macOS:

```sh
curl -fsSL -o /tmp/skilliosis-install.sh https://raw.githubusercontent.com/veschin/skilliosis/main/install.sh
bash /tmp/skilliosis-install.sh
```

Windows (PowerShell 5.1+):

```powershell
Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/veschin/skilliosis/main/install.ps1" -OutFile "$env:TEMP\skilliosis-install.ps1"
& "$env:TEMP\skilliosis-install.ps1"
```

No questions? Pick the destination folder yourself:

```sh
bash /tmp/skilliosis-install.sh --dest ~/.claude/skills
```

```powershell
& "$env:TEMP\skilliosis-install.ps1" -Dest "$env:USERPROFILE\.claude\skills"
```

The other flags (PowerShell spellings in parentheses):

- `--skill NAME` (`-Skill NAME`) - install a single skill, e.g. `--skill write-a-skill`
- `-y` (`-Yes`) - install into every detected harness, no picker
- `--list` (`-List`) - show what was detected, install nothing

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
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.codex/skills` | no native support - set `CODEX_HOME` per project |
| DeepSeek Harness | `~/.agents/skills` (or `~/.dsh/skills`) | `.agents/skills` (or `.dsh/skills`) |
| opencode | `~/.config/opencode/skills` | `.opencode/skills` |
| OMP | `~/.omp/agent/managed-skills` | `.omp/skills` |

Windows needs `tar.exe`, built in since Windows 10 1803. Append a skill name
to the archive path to install just that skill.

</details>

## The agents

skilliosis collects agent skills from the author's daily OMP setup. Each skill
is a directory with a `SKILL.md` and any files it needs.

### Base

<table>
<tr>
<td width="30%"><img src="images/write-a-skill.webp" alt="Skillogenesis" width="240"></td>
<td><strong><a href="skills/write-a-skill/">write-a-skill</a></strong><br>
Create, revise, or audit an OMP skill. A new skill is installed globally or in the project as a <code>SKILL.md</code>; an audit identifies which rules need revision. No bundled scripts.</td>
</tr>
<tr>
<td><img src="images/llm-docs.webp" alt="Flash-cilla" width="240"></td>
<td><strong><a href="skills/llm-docs/">llm-docs</a></strong><br>
Document a repository or bring its documentation up to date after a code change. The result is a set of pages in <code>docs/llm/</code> and a <code>verify.json</code> manifest that ties claims to evidence at a Git revision.<br>
<code>scout-repo.py</code> inventories the repository; <code>validate.sh</code>, <code>validate.py</code>, and <code>markdown.lua</code> check links and replay evidence; <code>symbols.py</code>, <code>symbols.cjs</code>, <code>symbols.rb</code>, and <code>lsp_symbols.py</code> extract code symbols; <code>run-limited.py</code> limits CPU and memory, <code>check-resource-scope.sh</code> checks that those limits can be applied, and <code>backfill-dates.sh</code> fills in missing document dates.</td>
</tr>
<tr>
<td><img src="images/reflection.webp" alt="Reflectospira" width="240"></td>
<td><strong><a href="skills/architect-partner/reflection/">reflection</a></strong><br>
Review a work session for confirmed mistakes and conventions the owner approved. The result is a set of prevention notes and conventions in <code>AGENTS.md</code>, plus a shorter <code>QUOTES.md</code> once the removed material is recorded elsewhere. No scripts of its own.</td>
</tr>
<tr>
<td><img src="images/distill.webp" alt="Distillospora" width="240"></td>
<td><strong><a href="skills/distill/">distill</a></strong><br>
Save research findings for later verification. The report records facts, measurements, and verbatim quotes with their sources, plus the commands needed to reproduce the findings. <code>check.sh</code> checks the required sections, source labels, and wording.</td>
</tr>
<tr>
<td><img src="images/todo-planning.webp" alt="Plancton" width="240"></td>
<td><strong><a href="skills/todo-planning/">todo-planning</a></strong><br>
Turn a specification into a backlog a team can schedule and verify. Each task names an observable result, its source requirement, its prerequisites, and a check that can reject the wrong result. No bundled scripts.</td>
</tr>
</table>

### Analytics

<table>
<tr>
<td width="30%"><img src="images/architect-partner.webp" alt="Architectococcus" width="240"></td>
<td><strong><a href="skills/architect-partner/">architect-partner</a></strong><br>
Design a subsystem, storage layout, or data flow within an existing system. The main result is an agreed specification with decisions backed by verbatim user quotes and linked evidence. <code>guard.sh</code> checks protected artifacts, <code>quotes.sh</code> maintains the quote book, <code>ref.sh</code> maintains the SQLite claims graph, and <code>check-links.sh</code> checks links in older Markdown reference files.</td>
</tr>
<tr>
<td><img src="images/calculator.webp" alt="Calculobacillus" width="240"></td>
<td><strong><a href="skills/architect-partner/calculator/">calculator</a></strong><br>
Size a system from agreed inputs and documented estimates. The result is an XLSX workbook with formulas and a written justification for the inputs. <code>create.py</code> builds the workbook, <code>check.py</code> evaluates formulas, <code>check_usage.py</code> finds unused inputs, and <code>unwind.py</code> prints the calculation tree for a result.</td>
</tr>
<tr>
<td><img src="images/data-architect.webp" alt="Databacter" width="240"></td>
<td><strong><a href="skills/architect-partner/data-architect/">data-architect</a></strong><br>
Learn how databases, storage formats, and data pipelines work. The answer explains the constraint behind a design, works through an example, and names the cost of the approach. No bundled scripts.</td>
</tr>
<tr>
<td><img src="images/gherkin.webp" alt="Gherkinella" width="240"></td>
<td><strong><a href="skills/gherkin/">gherkin</a></strong><br>
Turn agreed business rules into acceptance scenarios and find cases where two rules give different results. Settled behavior appears as English <code>Given</code>/<code>When</code>/<code>Then</code> scenarios; unresolved decisions appear as questions outside them. No bundled scripts.</td>
</tr>
<tr>
<td><img src="images/autodrawio-v2.webp" alt="Drawioeba" width="240"></td>
<td><strong><a href="skills/autodrawio-v2/">autodrawio-v2</a></strong><br>
Build or inspect C4 architecture diagrams using draw.io's native shapes. <code>build_c4.py</code> turns a JSON specification into an editable <code>.drawio</code> file; <code>parse_c4.py</code> extracts JSON from an existing diagram. <code>open_c4.py</code> opens the diagram in Desktop or emits editor URLs, <code>route_links.py</code> routes connectors, and <code>fix_layout.py</code> adjusts container frames and connector attachments.</td>
</tr>
</table>

### Development

<table>
<tr>
<td width="30%"><img src="images/development.webp" alt="Gearococcus" width="240"></td>
<td><strong><a href="skills/architect-partner/development/">development</a></strong><br>
Delegate research, implementation, experiments, or benchmarks with a fixed scope. The work order names the required artifact, where it goes, and how to verify it. The worker returns that artifact or a refusal report that explains what is missing. No scripts of its own.</td>
</tr>
<tr>
<td><img src="images/code-guard.webp" alt="Guardococcus" width="240"></td>
<td><strong><a href="skills/code-guard/">code-guard</a></strong><br>
Check changed Python, shell, Go, Rust, JavaScript, and TypeScript files. <code>guard.py</code> runs the available tools and reports lint and formatting findings as text or JSON; it can also apply supported fixes.</td>
</tr>
<tr>
<td><img src="images/issue-acceptance-and-issue-authoring.webp" alt="Issuella" width="240"></td>
<td><strong><a href="skills/issue-acceptance/">issue-acceptance</a></strong><br>
Decide which parts of an existing issue justify a change. The review records each claim, its evidence, and the decision: accept, narrow, already satisfied, disagree, or unresolved. No bundled scripts.
<br><br>
<strong><a href="skills/issue-authoring/">issue-authoring</a></strong><br>
Draft a tracker issue from observed behavior and write checks for the expected result. The draft includes reproduction steps and the observed and expected results when applicable. <code>create-issue.sh</code> produces a local JSON preview or, with approval, submits the issue to GitHub or GitLab.</td>
</tr>
<tr>
<td><img src="images/org-md-docx-pdf.webp" alt="Formatella" width="240"></td>
<td><strong><a href="skills/org-md-docx-pdf/">org-md-docx-pdf</a></strong><br>
Export Markdown or Org documents as DOCX or PDF, including documents with Russian text. <code>convert-md-org.py</code> runs the Pandoc conversion; <code>scout-deps.sh</code> reports which conversion tools are installed.</td>
</tr>
<tr>
<td><img src="images/skill-opensource.webp" alt="Openospora" width="240"></td>
<td><strong><a href="skills/skill-opensource/">skill-opensource</a></strong><br>
Prepare an OMP skill for sharing without editing the original. The result is a separate copy or ZIP archive with personal details and session history removed. <code>scan-personal.sh</code> reports possible personal markers as JSON.</td>
</tr>
</table>

### Research

<table>
<tr>
<td width="30%"><img src="images/web-research-protocol.webp" alt="Scoutella" width="240"></td>
<td><strong><a href="skills/web-research-protocol/">web-research-protocol</a></strong><br>
Investigate a question that needs multiple sources within a fixed search budget. Standard mode records claims and source quotes in <code>synthesis.md</code>; deep mode adds a <code>research.json</code> ledger. <code>scout-research-state.py</code> validates deep-mode artifacts, <code>scout-web-search-health.py</code> reports search-provider status, and <code>scout-searxng-health.sh</code> probes a SearXNG endpoint.</td>
</tr>
<tr>
<td><img src="images/summarize-media.webp" alt="Recapella" width="240"></td>
<td><strong><a href="skills/summarize-media/">summarize-media</a></strong><br>
Summarize or critique a YouTube video, article, or pasted text. The result is a Markdown post with a source link, contents, a neutral summary in source order, and a separate critique. <code>scout-video.sh</code> checks video metadata and caption availability; <code>fetch-transcript.py</code> fetches captions and writes plain text and chunks.</td>
</tr>
</table>
