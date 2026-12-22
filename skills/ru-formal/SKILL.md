---
name: ru-formal
description: "Use when asked for a formal Russian document - a formal document for a manager, a presale proposal, a technical specification, a report, an explanatory note, a служебная записка, an article, release notes, a formal letter, a glossary, a table of indicators, a conclusion - when revising Russian text that is a deliverable, or when the owner asks to make Russian text formal, official, uniform or по ГОСТу. Formal near-legal Russian on GOST and research: sourced terms with a glossary, no coined terms or jargon, the linear frame Goal, Givens, Conclusions, bullet lists, tables with units, sources of record only."
---

HARD GATE: every statement in the text is taken from the owner's material, supported by a source of record opened in this session, or labelled as an assumption. No coined term, figure or source. A text is accepted only when every line of the acceptance list holds and the acceptance report stands next to the text.

## Current state
| Item | State | Date |
|---|---|---|
| Revision | Rebuilt from scratch on the owner's requirements: formal near-legal language, frame Goal -> Givens -> Conclusions, glossary as two tables with fixed columns, nested lists for enumerations inside items, tables with units, sources of record; every rule cites the reference pack; quotes of the pack are verified by a script | 2026-12-22 |
| Sub-files | `~/.omp/agent/managed-skills/ru-formal/patterns.md` (constructions, skeletons, stop-list, examples); `.../refs/gost.md`, `.../refs/science.md`, `.../refs/sources.md` (reference pack; dated catalogue - verify at use time); `.../refs/evidence.json` (one record per quote); `.../README.md` (demo: how the skill was developed) | 2026-12-22 |
| Typography in files | Files are written in ASCII typography: `--` for a dash, straight quotes, `->`, `...`, `-` for a bullet; `ё` is kept. Write ASCII directly; a harness that rewrites other characters after a write is not resisted. | 2026-12-22 |
| Reuse mirror | None: the skill is loaded by pointer; a subagent that writes Russian text gets the path of this file in its brief | 2026-12-22 |

Absolute path of this skill: the directory that holds this file. For OMP it is `~/.omp/agent/managed-skills/ru-formal/`; every `~/.omp/agent/managed-skills/ru-formal/...` path below resolves against that directory, and `skill://ru-formal/<file>` addresses the same files.

## Purpose
One reader meets the same term, the same modal word, the same unit and the same section order in every document of a series. Uniformity is produced by the passport and the frame below, not by taste.

## Passport - fill once per document or series, before the first sentence
| Field | Content |
|---|---|
| Type | note, report, technical specification, official letter - the section set is in `patterns.md`, section 1 |
| Reader | who reads and what decision the text enables |
| Terms | glossary keys: one term for one notion |
| Abbreviations | short form - full form |
| Modality | only the fixed words of rule R4 |
| Units and numbers | designations by the acting state standard, one kind (Russian or international) per document; decimal comma; date in the passport form (default `ДД.ММ.ГГГГ`) |
| References | numbering `[n]` in order of first mention; entry format of the source list |

A document delivered in the chat remains a document: the sentence norm R3 governs its body. When the harness sets an answer format for chat replies (for example an AGENTS.md file), that format governs only the agent's own lines around the document; rules R1, R2, R4 and the source rule govern the wording everywhere.

## Language rules
- R1 Terms. A word is used as a term only when the glossary defines it or a standard, a law or the manufacturer's official documentation fixes it; every other word is plain literary Russian. A glossary definition is taken from a standard or an academic dictionary, or is labelled as a working definition of the document. One notion - one term; a synonym of a term is prohibited; no coined word. A term is written in lowercase and in the singular; glossary entries follow the alphabet. A designation from the owner's material is kept and defined, or replaced with the replacement reported. [G1 4.1.5; G1 3.9; L1]
- R2 No jargon. Prohibited: colloquial turns, technicisms and professionalisms; foreign words that have a Russian equivalent; calques of English syntax; agent-internal words (issue numbers, flag names, tool names) in text meant for a reader; first and second person verbs; emotional evaluation. Stop-list, each hit replaced and the replacement reported: `баг`, `костыль`, `прогнать тесты`, `зелёные тесты`, `стек` in the meaning of a question-and-answer site; `играть важную роль`, `на сегодняшний день`, `в современном мире`; `очень`, `крайне`, `эффективный`, `оптимальный`, `уникальный`; `очевидно`, `все знают`, `как известно`. Allowed: the standard turns of the formal register - `в соответствии с`, `на основании`, `в целях`, `в случае, если ..., то ...`, `настоящий`, `указанный`. The full stop-list is in `patterns.md`, section 12. [G1 4.1.5; L1; S16]
- R3 Sentence. A full sentence with a predicate; impersonal and infinitive sentences of the register are allowed (`не допускается`, `требуется`). Norm: 20-60 words. Fixed order of parts: condition or basis, claim, qualification, consequence. A sentence over 80 words is split into basis and consequence joined by a connector. Known information precedes new information. Parallel content gets parallel grammar. Conjunction connection prevails over asyndeton; every sentence is linked to the previous one by an explicit connector naming the relation. A cell of a table, a glossary definition and a nominal list item are not sentences and carry no predicate. [S16]
- R4 Modality. One meaning - one word of the standard: obligation `должен`, `следует`, `подлежит`, `необходимо`, `требуется`; limit `должно быть не более (не менее)`, `не должно превышать`; prohibition `не допускается`, `запрещается`, `не следует`; option `могут быть`, `как правило`, `при необходимости`, `допускается`, `разрешается`; recommendation `рекомендуется`, `не рекомендуется`. No other modal word. [G1 4.1.4]
- R5 Enumerations. Three or more homogeneous items form a list, never a chain inside a sentence: a dash bullet `-` for items of equal rank, numbers for steps and for items that are referenced. An enumeration inside a numbered item is a nested bullet list under that item. Complex items end with a semicolon, the last with a full stop; one-word items are separated by commas. One or two items stay inside the sentence. [G2 6.4.6]
- R6 Numbers, units, dates. A unit follows its number; the unit designation is fixed once in the passport by the acting state standard; decimal comma; digits in groups of three; a range as `от ... до ...`. [G2 5.8.3; G3]
- R7 Typography. Files: ASCII only (`--`, straight quotes, `->`, `...`); `ё` is kept.
- R8 Linearity. Sections follow the frame; a section without data is omitted and the order is kept; nothing is used before it is introduced. Each section after the first opens with one sentence that names what the previous section established and what this section adds. [G2 5.3.2.2; L2 п. 6]
- R9 Tables. Figures are given in a table, not in prose. One indicator per row, one column per compared object, one value per cell, a dash for an absent value, numbers aligned by the decimal comma. A unit never stands inside a cell: it stands in the column `Единица измерения` or in the header after a comma (`Ресурс SSD, ТБ`). The caption `Таблица N - Наименование` stands above the table, a reference in the text before it. [G2 6.6]

## Document frame - in this order
| Section | Content | Basis |
|---|---|---|
| 1 Цель | One infinitive phrase: the result and the reader it serves; then the tasks as a numbered list, each with a checkable result | G2 5.7.2; G5 1.4; S1; S2 |
| 2 Термины и сокращения | Two tables with fixed columns: `Термин`, `Определение`, `Источник` and `Сокращение`, `Полная форма`; captions `Таблица N - Термины` and `Таблица N - Сокращения` in the common numbering; a term in lowercase, a definition in one sentence; rows in alphabetical order | G2 6.14, 6.15; G1 3.9 |
| 3 Дано | Numbered statements of fact, each with its source `[n]` or the label `принимается в качестве допущения`; only what the conclusions need | G2 5.7.1; S9; S6 |
| 4 Тогда | Numbered conclusions, each opened by the numbers of the givens: `из положений 1 и 3 следует, что ...`; a conclusion without a given is moved to Дано with a source or removed | S8; S9; S3; S4 |
| 5 Заключение | Brief results answering the goal; completeness of solving each task; what is not established; recommendations for use with a date and an executor | G2 5.9; S12 |
| 6 Источники | Numbered list of sources of record in order of first mention, with the locator used | G2 5.10.2, 6.16, 6.9.1 |

Section sets for a report, a technical specification and a letter, constructions, stop-list and examples: `patterns.md`.

## Sources of record
- Admissible: the owner's material; a normative legal act; a standard; an official portal or publication of the issuing body; a peer-reviewed paper; a monograph or textbook; an academic dictionary or grammar; the manufacturer's official documentation.
- Inadmissible: local files of the workstation, the agent's own artifacts (scripts, drafts, diagrams, reports), model output, blogs, forums, aggregators without the original, search snippets, undated pages.
- Procedure: open the source, not the snippet; cite with the locator (clause, article, page); if nothing admissible is found, label the statement as an assumption or name it under `не установлено`.
- Registry: `refs/sources.md` (laws, portals, verification procedure, gaps), `refs/gost.md`, `refs/science.md`, `refs/evidence.json`. The keys in brackets above refer to this registry.

## Evidence file - only for a large document
- Threshold: write the evidence file when the document has five or more sources of record or belongs to a series (a reference pack, a standard, a report on work). A note with one to four sources goes without it: the agent reads each source and cites the locator.
- File: `<document>.evidence.json` beside the document: `{"document": "...", "as_of": "YYYY-MM-DD", "records": [{"id": "<Дано item>", "url": "...", "locator": "...", "quote": "...", "check": "text"}]}`. One record per given; the quote is copied from the fetched text, never typed from memory. A source that cannot be fetched carries `"check": "skip"` and a `reason`.
- Resources: every source the document needs is opened once and listed; when a source has several forms, the record names the address that returns text (an API endpoint, an export link, a PDF with a text layer); a source without open text is replaced by an admissible one, or the statement becomes an assumption.
- Check: `python3 ~/.omp/agent/managed-skills/ru-formal/scripts/check-evidence.py <document>.evidence.json`. Exit code 0 - every quote is found in its source; 1 - a quote is not found or a source is not fetched: fix the record before delivery. `--no-cache` reads every source again; `--find URL NEEDLE WIDTH` prints the context of a phrase for copying a quote from the page.
- The pack's own file: `refs/evidence.json`, one record per quote of `refs/`; run the checker whenever a registry file is edited.

## Workflow
1. Collect the owner's material, the facts and the sources; list the unknowns. The result card and the plan are agreed under `skill://rdd` when that skill is installed; there is no second approval.
2. Fill the passport and show it in the card.
3. Draft the frame: Цель, Дано, Тогда, Заключение, Источники, glossary.
4. Write in frame order; check every paragraph against R1-R9.
5. A large document (see the threshold): write the evidence file, collect the resources, run the checker until it returns 0.
6. Run the consistency pass over the whole text with the acceptance list. The pass ends in the acceptance report: one line per item of the list with `+` or with the fixed hit and the list of replaced words; the report stands in the chat next to the text. A document is not delivered with an open line.
7. Deliver: the text as a picture in the chat, a file when the task asks for one.

## Acceptance list
- [ ] Every special term is in the glossary and has one meaning; the glossary is a table with the columns `Термин`, `Определение`, `Источник` and abbreviations are a table `Сокращение`, `Полная форма`; every definition is taken from a standard or an academic dictionary or is labelled as a working definition; terms are in lowercase; rows follow the alphabet; every abbreviation is introduced at first use.
- [ ] No jargon, synonym of a term, coined word, foreign characters or agent-internal word; each replacement of the owner's wording is reported.
- [ ] Only the fixed modal words are used, each in one meaning.
- [ ] Sections follow the frame; nothing is used before it is introduced; each section after the first opens with a linking sentence.
- [ ] Every sentence has a predicate, 20-60 words as a rule, and an explicit link to the previous sentence.
- [ ] Every enumeration of three or more items is a list with uniform punctuation, also inside a numbered item; no chain of items joined by semicolons stands inside a sentence.
- [ ] Every Тогда item refers to numbers of Дано items; every Дано item has a source or the assumption label.
- [ ] Every table: one indicator per row, a unit column or a unit in the header, no unit inside a cell, one value per cell, no empty cell, numbers aligned by the decimal comma; the glossary tables are numbered in the common order.
- [ ] Every figure, date and unit follows the passport.
- [ ] Spelling and punctuation follow the academic handbook (S17); the text is re-read before delivery and contains no misprint.
- [ ] Every source is of record and was opened; the list has no local file or agent artifact.
- [ ] A document with five or more sources has its evidence file, and the checker returned exit code 0 for it.
- [ ] Заключение answers the goal, names the completeness of each task and what is not established.

## Failure modes
| Symptom | Cause | Fix |
|---|---|---|
| One notion carries two names | a synonym tolerated | keep the glossary term, replace the other |
| A glossary definition cites a text that does not contain it | a coined definition hidden behind a source | take the definition from a standard or a dictionary, or label it a working definition |
| A glossary out of alphabetical order, terms capitalised | the list written in the order of use | sort the entries, lowercase the terms |
| A glossary written as a definition list | the form of the first published revision | make the two tables with the fixed columns |
| Items joined by semicolons inside a numbered item | an enumeration left in the sentence | put the items into a nested bullet list under the item |
| A conclusion has no basis | a given is missing | add a sourced Дано item, or label an assumption, or remove the conclusion |
| Units written inside table cells | no unit column | add `Единица измерения`; leave a bare number in the cell |
| Short telegraphic sentences in the document | the chat format carried into the document | join by the relation: condition, basis, consequence; 20-60 words |
| An enumeration inside a sentence | three or more items not split | make a list |
| Quotes or dashes changed after saving | the harness rewrote non-ASCII characters | write ASCII directly |
| `стек`, `баг`, `эффективный`, `очевидно` kept | stop-list not applied | replace, report the replacement |
| A source not opened | a snippet taken as evidence | open it and cite the locator, or label an assumption |
| A quote fails the checker | the quote was typed from memory, or the page changed | copy the quote with `--find`, or re-read the page and correct the statement |
| A page returns no text to the script | a scan or a script-rendered page | record `skip` with the reason, or replace the source |
| A cited standard is replaced | the catalogue aged | check the "ВЗАМЕН" line on docs.cntd.ru and update the registry |
| The text is delivered without the acceptance report | the pass skipped under load | write the report line by line before delivery |

## Session mistakes
- An earlier revision was built on an editorial style guide (short sentences, word cutting, scoring) and did not produce the formal register; the skill was rebuilt on standards and research.
- The first registry named a superseded edition of the units standard; the card on docs.cntd.ru showed the acting edition. Dated catalogues are checked at use time.
- Fresh sessions at a low effort level wrote a glossary out of alphabetical order, kept a stop-list word, wrote units inside table cells and delivered telegraphic sentences, while their own acceptance report showed every line passed. The report of the writer is not evidence: the orchestrator re-checks order, stop-list and figures, and a large document gets the evidence file.
- Registry quotes were first typed by hand, and the address of one full copy was incomplete. Quotes are now generated from the fetched text and verified by the script.
- The first published revision had the glossary as a definition list and let ten items stand in one numbered item joined by semicolons. The owner required a formalized table and nested bullet lists; both are now rules and acceptance lines.

## Scripts
| Script | Use |
|---|---|
| `~/.omp/agent/managed-skills/ru-formal/scripts/check-evidence.py <evidence.json>` | Verifies every verbatim quote of an evidence file against its web source; exit 0 - all found, 1 - a failure, 2 - invalid file. `--find URL NEEDLE WIDTH` prints a context to copy from. Python 3.8+, standard library only; PDF sources need `pdftotext`. |

Self-check before yielding: the passport is filled; the frame order holds; a large document has its evidence file with checker exit 0; the acceptance report stands next to the text without an open line; every source was opened; the file stayed ASCII.
