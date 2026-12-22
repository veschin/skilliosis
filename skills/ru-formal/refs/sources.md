# sources - index of the ru-formal reference pack

Loaded from `~/.omp/agent/managed-skills/ru-formal/refs/sources.md`. The rule which sources may support a statement is in SKILL.md (section "Sources of record"). This file holds the laws, the portals, the research record and the gaps. Registries: `gost.md` (G), `science.md` (S), this file (L, P). Checked on 2026-12-22. Quotes are stored in `evidence.json`, one record per quote, and checked by `../scripts/check-evidence.py`.

## Laws

| Key | Act | Edition checked | Governs in ru-formal | Opened URL | Access |
|---|---|---|---|---|---|
| L1 | Федеральный закон от 01.06.2005 N 53-ФЗ "О государственном языке Российской Федерации" | ред. от 22.04.2024 N 93-ФЗ | literary norm of the state language; foreign words only without a Russian equivalent; mandatory use in records management | http://pravo.gov.ru/proxy/ips/?docbody=&nd=102092715 (text export: /proxy/ips/?savertf=&nd=102092715&page=all) | text |
| L2 | Постановление Правительства РФ от 13.08.1997 N 1009 "Об утверждении Правил подготовки нормативных правовых актов федеральных органов исполнительной власти и их государственной регистрации" | ред. от 15.11.2024 | structure of an act: preamble, numbered items, subitems, references | https://www.consultant.ru/document/cons_doc_LAW_15490/700cf785424b3ad484e2a07cde91e267a077e01f/ | text (section I) |
| L3 | "Методические рекомендации по юридико-техническому оформлению законопроектов" | - | - | none opened | not verified |

### L1 - evidence

- Статья 1, часть 6: "При использовании русского языка как государственного языка Российской Федерации не допускается употребление слов и выражений, не соответствующих нормам современного русского литературного языка (в том числе нецензурной брани), за исключением иностранных слов, которые не имеют общеупотребительных аналогов в русском языке и перечень которых содержится в нормативных словарях, предусмотренных частью 3 настоящей статьи." (в редакции Федерального закона от 28.02.2023 N 52-ФЗ)
- Статья 1, часть 3: под нормами современного русского литературного языка "понимаются правила использования языковых средств, зафиксированные в нормативных словарях, справочниках и грамматиках".
- Статья 3, часть 1, пункт 1: государственный язык "подлежит обязательному использованию" в деятельности органов власти и "организаций всех форм собственности, в том числе в деятельности по ведению делопроизводства".

### L2 - evidence

- Пункт 2: "Нормативные правовые акты издаются в виде постановлений, приказов, правил, инструкций и положений, если иное не предусмотрено законодательством Российской Федерации." ; "Издание нормативных правовых актов в виде писем, распоряжений и телеграмм не допускается."
- Пункт 6: "Структура нормативного правового акта должна обеспечивать логическое развитие темы правового регулирования. В нормативном правовом акте дается вступительная часть - преамбула для разъяснения оснований, целей и мотивов принятия нормативного правового акта. Положения нормативного характера в преамбулу не включаются."
- Пункт 6: "Нормативные предписания оформляются в виде пунктов, которые нумеруются арабскими цифрами с точкой и заголовков не имеют. Пункты могут подразделяться на подпункты, которые могут иметь буквенную или цифровую нумерацию. Значительные по объему нормативные правовые акты могут делиться на главы, которые нумеруются римскими цифрами и имеют заголовки."
- Пункт 6: "могут воспроизводиться отдельные положения актов законодательства Российской Федерации, которые должны иметь ссылки на эти акты." ; "Если в нормативном правовом акте приводятся таблицы, графики, карты, схемы, то они, как правило, должны оформляться в виде приложений, а соответствующие пункты акта должны иметь ссылки на эти приложения."

## Portals and services of record

| Key | Resource | Role | Opened on 2026-12-22 |
|---|---|---|---|
| P1 | pravo.gov.ru | official portal of legal information; document cards of the state system of legislation; the text is loaded by a script; the export link returns an MHTML archive with the full text | card and export of L1 |
| P2 | publication.pravo.gov.ru | official first publication of legal acts | by a research agent |
| P3 | docs.cntd.ru | electronic fund of legal and normative-technical documents; the title page and preface are open for every standard; part of the body is open for some documents (G3, G4, G5); the rest is paid | G1, G2, G3, G4, G5 cards |
| P4 | protect.gost.ru | portal of the federal agency for technical regulation and metrology | by a research agent |
| P5 | gramota.ru | reference portal on the Russian language; dictionaries and handbooks (S17, S18) | by a research agent |
| P6 | api.crossref.org | register of DOIs: title, authors, year, venue of a paper | S1, S3, S4, S12 |
| P7 | pubmed.ncbi.nlm.nih.gov, pmc.ncbi.nlm.nih.gov, eutils.ncbi.nlm.nih.gov | abstracts and open full texts of papers | S1, S9, S11, S12 and the citing articles |
| P8 | www.gost.ru | named in the prefaces of G2 and G4 as the official site of the standards agency | not opened |

## How to verify a reference at use time

0. The quotes of the registry: `python3 ~/.omp/agent/managed-skills/ru-formal/scripts/check-evidence.py ~/.omp/agent/managed-skills/ru-formal/refs/evidence.json`; exit code 0 means that every record with `check: text` was found in its source; `--no-cache` reads every source again.
1. A paper: open `https://api.crossref.org/works/<DOI>`; title, year and venue must match the registry; the statement is quoted from an opened full text or abstract.
2. A law: open the card on P1; cite the article, the part and the date of the edition; the current edition is listed on the card above the text.
3. A standard: open the card on P3; read the line "ВЗАМЕН ..." and the edition date in the preface; take the text from a full copy and name the copy.
4. A book: a library catalogue record with author, title, city, publisher and year.
5. A web page: the page itself, never a search snippet; record the access date.
6. A blocked source is recorded under "Not verified"; it is never cited as opened.

## Research record

- Date: 2026-12-22. Method: one bounded research loop per question; sources admitted by authority (primary, official, secondary, reference); one iteration per loop, then stop; each claim carries a quote with a locator from an opened page.
- Loops and outcomes:
  1. Standards on setting and reporting a task - G2, G5 supported; G6, G8, G9 records only.
  2. Standards on wording, terms, tables, units - G1, G2 supported; G3 and G4 supported by the text of their first sections.
  3. Laws and legal drafting - L1, L2 supported; L3 not found.
  4. Papers on goals and performance - S1 to S7; four statements rest on citing open-access articles.
  5. Papers on conclusions, argument, terminology, formal style - S8 to S12, S16 supported; S13, S14, S15 not verified.
- Queries: about sixty search queries in total (parent and five research agents); short queries of two or four words returned results, long queries returned empty; discovery relied on known URLs and open APIs (P6, P7).

## Gaps

| Gap | What was tried | How to close |
|---|---|---|
| L3 text | four portals, three blocked, one without the text | a library or the issuing body |
| S15 monograph record | catalogue APIs returned no record | a library catalogue |
| Full texts of S1, S3, S5, S6 | publisher and archive copies are paid or closed | an institutional subscription |
| S13, S14 | iso.org blocks automated reading (HTTP 403) | a national member body catalogue |
| G3 sections 6-8 and приложение Б | body of the standard is paid | a full copy of the standard |
| G4 date format | body of the standard is paid | a full copy of the standard |
| G6, G7, G8, G9 texts | not found open | a full copy; check the acting edition first |
| S12 machine-readable text | PMC and Europe PMC return no text for this scanned article | an OCR copy of the journal or a publisher subscription |
