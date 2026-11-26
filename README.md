<img src="images/logo.webp" alt="skilliosis" width="100%">

A colony of agent skills, cultured in the author's daily `~/.omp` and spoken
in the open `SKILL.md` language. Any harness can graft them in - Claude Code,
Codex, DeepSeek Harness, opencode, OMP. Prognosis: benign.

## The agents

<table>
<tr>
<td width="40%">
<img src="images/architect.webp" alt="architect-partner" width="100%">
</td>
<td width="60%">
<strong><a href="skills/architect-partner/">architect-partner</a></strong> - a design partner for architecture work: subsystems, storage, data flow.
<br><br>
One contract at a time - a spec file agreed with you first. Every decision is locked with you before any action; every claim is anchored to a verbatim quote: no quote, no statement.
<br><br>
Ships with three sub-skills: <em>calculator</em> (sizing workbooks), <em>data-architect</em> (data-systems mentoring), <em>reflection</em> (post-mortems and the quote book).
</td>
</tr>
</table>

<table>
<tr>
<td width="40%">
<img src="images/writeaskill.webp" alt="write-a-skill" width="100%">
</td>
<td width="60%">
<strong><a href="skills/write-a-skill/">write-a-skill</a></strong> - the methodology this colony is grown with.
<br><br>
What makes a skill deterministic, where to plant it - global or per project - and how to audit it afterwards. Every skill in this colony was written against it.
</td>
</tr>
</table>

### [gherkin](skills/gherkin/)

Use `gherkin` to turn agreed business rules into acceptance scenarios and ask concrete questions when the rules conflict or leave an outcome open.

### [llm-docs](skills/llm-docs/)

Use `llm-docs` to document a repository with claims you can check against a specific Git commit. The bundle includes templates, a repository scout, and an evidence validator.

### [autodrawio-v2](skills/autodrawio-v2/)

Build C4 diagrams from JSON with draw.io's native shapes, or extract a diagram's structure from an existing `.drawio` file.

### [code-guard](skills/code-guard/)

Run the available linters and format checks on changed Python, shell, Go, Rust, and JavaScript or TypeScript files.

### [distill](skills/distill/)

Record research findings with their sources and check the resulting document for missing provenance.

### [issue-acceptance](skills/issue-acceptance/)

Check the claims in an existing issue before deciding which changes the evidence supports.

### [issue-authoring](skills/issue-authoring/)

Draft an issue from verifiable evidence. Preview the payload locally before publishing to GitHub or GitLab.

### [org-md-docx-pdf](skills/org-md-docx-pdf/)

Convert Markdown or Org documents to DOCX or PDF with Pandoc and templates that support Russian text.

### [skill-opensource](skills/skill-opensource/)

Prepare a copy of a skill for publication. Scan for personal details without modifying the original.

### [summarize-media](skills/summarize-media/)

Summarize a full transcript or article, and keep the critique separate from the summary.

### [todo-planning](skills/todo-planning/)

Turn a specification into tasks with explicit dependencies and checks.

### [web-research-protocol](skills/web-research-protocol/)

Limit search iterations, tie claims to sources you opened, and record unresolved questions.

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

Every skill carries its host's quirks (paths, versions, local workflows).
Expect to adapt those to your setup.
