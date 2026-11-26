---
name: org-md-docx-pdf
description: "Convert .org/.md to .docx/.pdf with Russian-language production quality — auto-patches reference.docx table fonts, TOC updateFields, xelatex+bundled preamble with compact lists, needspace, code styling, and babel :exports handling. Use when the user asks to export, convert, or generate a docx/pdf from org or markdown, or when setting up a document build pipeline."
---

# org-md-docx-pdf

Convert `.org` / `.md` to `.docx` or `.pdf` with production-grade Russian-language output.

Set `SKILL_ROOT` to the absolute path of the installed directory containing this `SKILL.md` before running the commands below.

## Scripts (absolute paths)

| Script | Path | Purpose |
|--------|------|---------|
| `convert-md-org.py` | `$SKILL_ROOT/scripts/convert-md-org.py` | Universal conversion entry point |
| `preamble.tex` | `$SKILL_ROOT/scripts/preamble.tex` | Bundled LaTeX preamble for PDF |
| `scout-deps.sh` | `$SKILL_ROOT/scripts/scout-deps.sh` | Read-only dependency check (JSON) |

## HARD GATE

**NEVER run conversion without explicit user request.** The agent never decides autonomously that it's time to generate a docx/pdf. Even after editing the source — wait for: "собери", "export", "make docx", "сгенерируй pdf", "convert to docx", etc.

Reason: output artifacts may go to the customer; content must be reviewed by the user first.

Exception: `scout-deps.sh` is read-only and safe anytime.

## Pipeline

One command — `convert-md-org.py` auto-detects format and runs the correct pipeline:

```
"$SKILL_ROOT/scripts/convert-md-org.py" INPUT [--output PATH] [--to pdf|docx]
```

### Quick usage

```bash
# Auto-detect format from --output extension
"$SKILL_ROOT/scripts/convert-md-org.py" report.org -o report.pdf
"$SKILL_ROOT/scripts/convert-md-org.py" spec.md -o spec.docx

# Explicit target
"$SKILL_ROOT/scripts/convert-md-org.py" paper.org --to pdf
"$SKILL_ROOT/scripts/convert-md-org.py" draft.md --to docx

# Custom styling
"$SKILL_ROOT/scripts/convert-md-org.py" report.md --reference-doc corp-style.docx
"$SKILL_ROOT/scripts/convert-md-org.py" paper.org --preamble custom.tex --to pdf

# Override title (default: read from #+title: / title: in source)
"$SKILL_ROOT/scripts/convert-md-org.py" draft.md --title "Итоговый отчёт" --to docx

# Extra pandoc args
"$SKILL_ROOT/scripts/convert-md-org.py" paper.org --to pdf --pandoc-arg --toc-depth=5
```

### What it does

**DOCX pipeline (form only, never touches content):**
1. Generate default pandoc `reference.docx` (PID-unique, safe for parallel runs)
2. Patch via zipfile: table font 9pt, bold header row — stdlib only, no python-docx
3. For `.md` without YAML `title:`: auto-detect first `# Heading` and pass `--shift-heading-level-by=-1` so pandoc promotes it to document title (removed from body, correct section hierarchy)
4. Run pandoc with `--metadata lang=ru`, `markdown-fancy_lists-startnum` for `.md`
5. Post-process: `updateFields` patch in `settings.xml` so Word fills TOC on open

**PDF pipeline:**
1. Preprocess `.org`: add `:exports both` to `#+begin_src` blocks lacking explicit `:exports` — so babel code+results pairs render
2. Same `--shift-heading-level-by=-1` auto-detect for `.md` without YAML title
3. Run pandoc with `--pdf-engine=xelatex`, bundled preamble, Libertinus Serif/Sans + Agave fonts
4. A4 paper, TOC depth 3, `tango` highlighting, 1in margins, 10pt article class

### Preamble highlights

The bundled `preamble.tex` adds styling on top of pandoc's LaTeX template:
- Compact lists (neutralizes pandoc's `\\` after `\item` in org-mode lists — 3x spacing fix)
- `needspace` before headings — prevents orphan headings at page bottom
- Generous section spacing: 2.5em/1.0em before/after (up from 1.2em/0.4em)
- Wider inter-word spacing: `\spaceskip=0.33em plus 0.18em` (up from ~0.25em default)
- Inline code coloring (`\texttt` in blue)
- Blockquote: left-border + gray background (`mdframed`), `\small` font (9pt, not 7pt)
- Code blocks with `fvextra`: word-wrap, left border, gray background (`Highlighting` for org, `Shaded` wrapper for md)
- Syntax highlighting colors via `\providecommand` stubs → `\renewcommand` overrides (safe for both org and md)
- Centered title page
- A4 paper size; language/font setup handled by pandoc's template (no direct polyglossia)

### Org specifics

- `#+title:`, `#+author:`, `#+date:` — pandoc reads them automatically; never overridden unless `--title` passed
- `#+begin_src` blocks — `:exports both` added ONLY when no explicit `:exports` present (respects `:exports none`)
- `#+RESULTS:` blocks — passed through as-is
- Pipe tables, `[[file:image.png]]` links, footnotes — all render natively

## Failure modes

| Symptom | Cause | Fix |
|---------|-------|-----|
| `xelatex not found` | No TeX installation | `sudo pacman -S texlive-xetex texlive-latexextra` |
| Libertinus fonts missing | Font package not installed | `sudo pacman -S libertinus-fonts` |
| Lists have 3x normal spacing in PDF | pandoc emits `\\` after `\item` in org-mode | Bundled preamble neutralizes via `\let\\\relax` in list environments |
| Numbered lists collapse in docx | Missing format extension | Always use `markdown-fancy_lists-startnum` for `.md` (handled automatically) |
| TOC shows raw field codes in Word | `updateFields` not set | Auto-patched in settings.xml; use `--no-toc-update` to skip |
| Title shows filename instead of `#+title:` | `--metadata title=` clobbers source metadata | Only set title via `--title` flag or auto-shift; never force |
| `WARNING: Could not fetch resource` | Image not found relative to cwd | Run from the source file's directory or use absolute image paths |
| Fontconfig warnings during PDF generation | Broken system fontconfig XML (`xsi:nil`) | `sudo mv .../48-guessfamily.conf{,.broken}`; script filters on success |
| Blockquote text unreadably small | `\scriptsize` (7pt) from org-centric preamble | Fixed: `\small` (9pt) — one step down, still readable |
| `# Heading` duplicated as title AND body section | Markdown without YAML `title:` | `--shift-heading-level-by=-1` auto-applied when first `#` detected |
| `Missing $ inserted` on `_` in title | `-V title=...` passes raw text to template; `_` needs math mode | Use `--metadata title=...` (pandoc escapes it) or `--shift-heading-level-by=-1` |

## Session mistakes

- Run pandoc and check for its output before patching DOCX settings.
- Leave language and font setup to pandoc's LaTeX template; do not load `polyglossia` again in the preamble.
- Define highlighting fallbacks with `\providecommand` before overriding token commands; they may be undefined in Markdown exports.
- Use `--shift-heading-level-by=-1` to promote a Markdown heading rather than copying its text into `--metadata title=` and leaving a duplicate heading in the body.
- Use `--metadata title=...` for explicit PDF titles so pandoc escapes characters such as `_`.

## Danger zone

- Allow `xelatex` extra time for large documents with many code blocks.
- Parallel conversions are safe (PID-unique temp files), but xelatex is single-threaded per run
- Custom `--reference-doc` bypasses table font patching — user's docx styling is used as-is
