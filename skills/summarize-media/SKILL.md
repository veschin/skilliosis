---
name: summarize-media
description: "Use when asked to summarize, retell, or critique a YouTube video, web article, blog post, or pasted text (саммари, пересказ, разбор). Single formatted TG-post output (standard Markdown: ## headers, ### subtopics): header with source link, ToC, compressed neutral retelling of only the valuable content in source order, then a separate critique block (claim - verbatim quote - named counter-authority)."
---

# Summarize Media (video OR article)

Use one Markdown post format for all inputs unless the user asks for a different shape.

## HARD GATE (workflow - in order)

1. **Classify input.** YouTube URL -> video branch. HTTP(S) article/blog -> article branch. Pasted text or a local copy -> offline branch. If network use is disallowed, go directly to the offline branch.
2. **Get the FULL source.** Never summarize from a sample.
   - Video: run `$SKILL_ROOT/scripts/scout-video.sh <url>` (check `feasible`), then `$SKILL_ROOT/scripts/fetch-transcript.py <url> [lang] --outdir <new-writable-directory>`. Read ALL `chunk_lines` at `chunks_path`.
   - Article: open with a full-page reader. If it returns a stub, try full HTML or an authorized public snapshot. Otherwise use the offline branch.
   - Offline: read the complete pasted text, local article, transcript, or caption file in order. For caption files, use cue text, not timestamps or sequence numbers. If the full source is unavailable, report the gap and ask for a complete copy; do not pass excerpts off as the full source.
3. **Read the whole thing before writing.** Summarizing the first 60% omits the back half.
4. **Produce exactly the output contract below.** No intro paragraph, no closing pleasantries, no restating the task. The post IS the response.
5. **Score the draft before delivering.** Use an authorized independent rubric review tool when configured; otherwise self-score as described below. Offline work does not submit source or draft text to external review tools.
6. **Language: match the user.** Russian user -> Russian output. Keep identifiers, quotes, terms verbatim in original.

## OUTPUT CONTRACT (rigid - single format for all content)

```
Механический пересказ статьи "**точное название источника**"
Источник (<url>)

Содержание:
- <раздел>
- <раздел>
- ...

## заголовок раздела

<абзац-пересказ>

### подтопик

<абзац-пересказ>

## Критика

<критический блок>

<критический блок>
```

### Форматирование (markup layer)
- Emit standard Markdown only; omit HTML tags such as `<b>` and `<u>`.
- Source title in the header: `**bold**`; the URL stays bare.
- Section headers and the word "Критика": `##`.
- Подтопики (named sub-items inside a section - individual cases, mechanisms, steps): `###`, on their own line before the paragraph. Use subtopics only where the source has clearly named sub-items; never label every paragraph.
- ToC bullets: plain list, no extra markup.
- Verbatim quotes in Критика: straight quotes "...", no markup inside.

### Header block
- Exactly two lines: `Механический пересказ статьи "**<title>**"` (use видео/текста for non-articles), then `Источник (<url>)`. Without a URL, write `Источник (предоставленный материал)`; without a title, use a neutral label rather than inventing one.

### ToC ("Содержание:")
- Bullet list of the retelling's section headers, in order. Nothing else - no commentary, no counts.

### Пересказ (the sections)
- **Section headers mirror the SOURCE's own structure and order.** Reuse the source's headings (translated to the output language); if none, chunk by topic in source order. NEVER a stamped template.
- **ONLY THE VALUABLE.** Keep: load-bearing claims, concrete numbers, mechanics, named techniques, decisions the reader can act on. Drop: PR framing, mission statements, decorative metaphor, repetition, filler.
- **One thought per paragraph, 1-2 sentences, compressed.** Full coverage of the valuable points, in source order.
- **Attribution discipline**: the author's opinions, estimates, and proposals carry explicit attribution ("По оценке автора", "Автор предлагает", "По мнению автора"). Verifiable facts are stated flatly.
- **Neutral register inside the пересказ**: keep labels, judgments, and conflict-of-interest flags in the Критика block.

### Критика (separate final block)
- The пересказ above stays clean; ALL evaluation goes here.
- Format per item: **short claim** -> `"verbatim quote"` (<=25 words, ellipsize the rest) -> counter-evidence or logical defect. One item per block.
- Cite the competing authority BY NAME when one exists (named research, independent benchmark, established taxonomy). "Research shows" without a name is filler - drop the item.
- Flag: missing evidence, term misuse, overgeneralization, causal reversal, conflict of interest, unsupported normative claims.
- Only what fails scrutiny appears here; defensible claims are simply absent.
- If the source is mostly marketing, one closing line may name the verifiable details (concrete prices, dates, parameters).
- If nothing fails scrutiny, write `Претензий нет - заявления проверяемы или скромны.` only if the available evidence supports it; otherwise state the specific verification limit. Never invent defects to fill the block.

## Scoring (rubric check)

After the draft exists, before delivery, evaluate the post once against this 0..2 rubric (using an authorized external review tool when available, or self-scoring via the fallback below):

```json
{"mode":"score","question":"Выполняет ли пост контракт пересказа источника <название>?","context":"<текст поста>","evidence":[],"criteria":["0 - искажает источник, теряет ценные пункты или смешивает пересказ с оценкой агента","1 - пересказ верен и полон, но содержит наполнитель, повторы либо критика идёт без цитат или без названного контр-авторитета","2 - все ценные пункты в порядке источника без наполнителя, атрибуция расставлена, каждый пункт критики несёт цитату и названного автора"]}
```

- The reply names the nearest step. Step 2 -> deliver. Step 1 -> fix what that step names, score the changed draft once more, deliver. Step 0 or a second step 1 -> rewrite the failing block and deliver.
- Below step 2, append after the post, outside every block: `Оценка рубрики: <N>/2 - ниже верхней ступени.`
- At most two external scoring calls per post; name the source in `question` so each post stays bounded. NEVER resubmit identical material after a refusal.
- **Fallback.** If an external scoring call is unavailable, not permitted, refused, below the confidence floor or out of attempts, self-score using the same rubric and append `Самооценка (<причина>): <N>/2.` Never label a self-score as an independent external verdict. For `без критики`, score the retelling alone.

## What counts as evidence (the bar for Критика pushback)

- Peer-reviewed research, named manual with published RCT support, established taxonomy (DSM/ICD, validated instruments), independent benchmarks (named leaderboard/lab), textbook neuroscience.
- NOT evidence: another pop blog, a course the author sells, "many experts say", author's anecdote presented as universal.
- When the field itself is split, name both camps and let the split stand. Do not pretend one side is settled.
- Offline, use only supplied or authorized local references. Identify limits of independent verification; never invent counter-authorities or describe an unchecked claim as verified.

## Style rules (both blocks)

- For Russian output, use straight quotes, short paragraphs, and neutral wording. Load `ru-formal` if available; it is not an installation prerequisite.
- Minimum expressiveness: every paragraph conveys one thought in the fewest words that preserve meaning.

## When NOT to use this skill / shape overrides

- User explicitly asks for a different shape ("5 bullet points", "make a table", "без критики", "без разметки") -> honor their shape; the contract is the default, not a straitjacket. "Без критики" = drop the Критика block, keep header + ToC + пересказ.
- User asks to *implement* advice from the source (write code, configure a system) -> different task; this skill only produces the post.

## Current state and prerequisites

Resolve `SKILL_ROOT` to the absolute directory containing this installed `SKILL.md`. The online video branch requires `yt-dlp`, Bash and jq for the scout, and Python 3 for extraction; the selected caption track must be available as SRT. The article branch requires a full-page reader. The offline branch requires only readable source text. The scripts do not use browser profiles or perform audio transcription.

## Scripts

| Script | Purpose |
|---|---|
| `$SKILL_ROOT/scripts/scout-video.sh <url>` | Anonymous video metadata and caption feasibility as JSON; no media download. |
| `$SKILL_ROOT/scripts/fetch-transcript.py <url> [lang] [--outdir DIR] [--chunk-words N]` | Anonymous SRT retrieval and conversion to plain text and chunked lines; prints paths as JSON. |

## Failure modes

- **Пересказ too long** -> PR fluff or author's metaphors crept in -> re-apply the ONLY-THE-VALUABLE filter.
- **Критика without quotes** -> "the author claims X" is weaker than `"X"` -> always quote verbatim.
- **Критика without named counter-authority** -> "research shows" is filler -> name the source or drop the item.
- **Critique leaks into пересказ** -> evaluative wording or tags above the Критика block -> strip them; пересказ stays neutral, attribution instead of flags.
- **Stamped headers** -> fixed template instead of the source's own sections -> re-chunk to mirror source structure and order.
- **HTML tags in output** -> rendering depends on the channel -> use standard Markdown only.
- **Every paragraph promoted to a subtopic** -> markup inflation -> subtopics only for clearly named sub-items.
- **Article is incomplete** -> the reader provided an excerpt or paywall stub -> use authorized full HTML, a public snapshot, or a complete supplied copy.
- **No caption access** -> captions missing, format unavailable, or anonymous extraction blocked -> use a full local transcript or caption file; never retry with a browser profile or account.
- **Summarizing from first 60%** -> back half missed -> read ALL chunks always.
- **Review score loop** -> resubmitting the same draft after a refusal -> one rescore on changed text, then the fallback.
- **Self-score labelled as independent verdict** -> fallback output claims an external verdict -> name the cause in the line.
- **Score line inside the post** -> contract drift -> the line goes after the post, outside all blocks.

## Session mistakes

None recorded.

Self-check before yielding: read the complete source, preserve source order and attribution, separate critique from retelling, and label any self-score.
