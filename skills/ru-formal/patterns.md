# patterns - Russian constructions of ru-formal

Loaded from `~/.omp/agent/managed-skills/ru-formal/patterns.md`. Rules and the acceptance list are in SKILL.md. Copy a construction verbatim and change only the content in angle brackets. Typography: ASCII (a dash is ` - `, quotes are straight), `ё` is kept. Keys in brackets refer to `refs/gost.md` (G), `refs/science.md` (S) and `refs/sources.md` (L).

## 1 Section sets by document type

The frame Goal -> Givens -> Conclusions is kept in every type; the sections between the givens and the conclusions differ.

| Type | Sections in order | Basis |
|---|---|---|
| Note (explanation, article, release notes, answer with a decision) | 1 Цель; 2 Термины и сокращения; 3 Исходные положения (Дано); 4 Выводы (Тогда); 5 Заключение; Источники | G2, S11, S12 |
| Report on work done | 1 Цель и задачи; 2 Термины и сокращения; 3 Исходные данные (Дано); 4 Выбор направления; 5 Ход выполнения (one block "given -> conclusion" per task); 6 Оценка результатов (Тогда); 7 Заключение; Источники; Приложения | G2 |
| Technical specification | 1 Введение (name, area of application); 2 Основания для разработки; 3 Назначение разработки (functional and operational); 4 Термины и сокращения; 5 Требования; 6 Технико-экономические показатели; 7 Стадии и этапы (table); 8 Порядок контроля и приёмки; Источники | G5 |
| Official letter | Requisites: адресат, заголовок к тексту, дата документа, регистрационный номер; Text: цель обращения; обстоятельства (Дано); просьба или предложение (Тогда); подпись | G4 |

A section without data is omitted; the order of the remaining sections is kept. [G2, 5.3.2.2]

## 2 Skeleton of a note

```markdown
# <Наименование документа>

## 1 Цель

Цель настоящего <документа> - <установить | подтвердить | оценить | определить | обосновать>
<предмет> для <адресат>, чтобы <решение, которое принимает адресат>.
Для достижения указанной цели решены следующие задачи:
- <задача 1>;
- <задача 2>;
- <задача 3>.

## 2 Термины и сокращения

В настоящем документе применяют термины, приведённые в таблице 1.

Таблица 1 - Термины

| Термин | Определение | Источник |
|---|---|---|
| <термин> | <Определение: род и видовое отличие> | [n] |
| <термин> | <понятие, в котором термин употребляется в настоящем документе> | рабочее определение настоящего документа |

В настоящем документе применяют сокращения, приведённые в таблице 2.

Таблица 2 - Сокращения

| Сокращение | Полная форма |
|---|---|
| <АБВ> | <полное наименование> |
| <ГДЕ> | <полное наименование> |

Иные термины применяются в значениях, установленных [n].

## 3 Исходные положения

1. По данным [n], <факт с числом, единицей и датой>.
2. <Положение-факт> [n].
3. В качестве допущения принимается: <положение, источник которого не найден>.

## 4 Выводы

1. Из положений 1 и 2 следует, что <вывод>.
2. Положение 3 не изменяет вывод 1, поскольку <основание>.

## 5 Заключение

В ходе <работы> поставленная цель достигнута: <ответ на цель> (выводы <номера>).
- Установлено: <выводы, которые отвечают цели, с номерами>.
- Не установлено: <что осталось без доказательства> вследствие <причина>.
- Рекомендуется: <действие>; срок - <ДД.ММ.ГГГГ>; ответственный - <роль>.

## Источники

1. <Описание источника; для стандарта - обозначение, наименование, пункт>.
2. <Описание источника>.
```

## 3 Goal and tasks

```markdown
Цель настоящей <работы> состоит в том, чтобы <инфинитив> <предмет>.
Для достижения указанной цели решены следующие задачи:
- <результат, который можно проверить>;
- <результат, который можно проверить>.
```

A goal names the result and the decision it serves. A task names a result that can be checked against a criterion; an executor and a date are given when the result depends on them. Verbs without a result ("разобраться", "изучить", "проанализировать") are not a goal or a task. [S1, S2, G2, G5]

## 4 Givens

```markdown
1. По данным [n], <факт>; значение приведено по состоянию на <ДД.ММ.ГГГГ>.
2. <Положение-факт> [n].
3. В качестве допущения принимается: <положение, источник которого не найден>.
4. Положение <n> действует до <событие>; после <событие> требуется повторная проверка.
5. <Источник> называет элементы, которые приведены в перечне [n]:
   - <элемент>;
   - <элемент>;
   - <элемент>.
```

One item carries one fact. A number carries its unit; a fact that changes carries its date. A fact without a source of record is an assumption and is labelled as one. An enumeration of three or more items inside an item is a nested bullet list under that item; items are never joined by semicolons inside the sentence (rule R5). [G2, S6, S8, S9]

## 5 Conclusions

```markdown
1. Из положений 1 и 2 следует, что <вывод>.
2. Положение 3 подтверждает вывод 1, поскольку <основание>.
3. Положение 4 не изменяет вывода, так как <основание>.
4. Из положений 1 и 3 следует, что <вывод>; вывод действует при условии, что <условие>.
5. Если <условие> не выполняется, вывод 1 не применяется.
```

A conclusion opens with the numbers of the givens it follows from. A conclusion without such numbers is moved to the givens with a source or removed. [S8, S9, S6]

## 6 Conclusion

```markdown
В ходе <работы> поставленная цель достигнута: <ответ на цель> (выводы <номера>).
- Установлено: <краткие выводы, которые отвечают цели, с номерами>.
- Полнота решения: <какая задача решена полностью, какая - частично и почему>.
- Не установлено: <что осталось без доказательства> вследствие <причина>.
- Рекомендуется: <использование результатов>; срок - <ДД.ММ.ГГГГ>; ответственный - <роль>.
```

The conclusion carries no new fact, number or source. [G2, 5.9; S11, S12]

## 7 Modality, condition, exception, reference

| Meaning | Fixed words | Construction |
|---|---|---|
| Obligation | `должен`, `следует`, `подлежит`, `необходимо`, `требуется` | `<система> должна <действие> в течение <срок>.` |
| Limit | `должно быть не более (не менее)`, `не должно превышать` | `<показатель> должен быть не более <значение>.` |
| Prohibition | `не допускается`, `запрещается`, `не следует`, `не могут быть` | `Не допускается <действие> при <условие>.` |
| Option | `могут быть`, `как правило`, `при необходимости`, `допускается`, `разрешается` | `Допускается <вариант> при <условие>.` |
| Recommendation | `рекомендуется`, `не рекомендуется` | `Рекомендуется <действие> не позднее <срок>.` |
| Right (laws and contracts) | `вправе` | `<роль> вправе <действие>.` |
| Condition | - | `В случае если <условие>, то <следствие>.` |
| Condition | - | `При условии, что <условие>, <следствие>.` |
| Exception | - | `<положение>, за исключением <случай>.` |
| Exception | - | `<положение>, если иное не установлено [n].` |
| Reference | - | `в соответствии с пунктом <номер> [n]` |
| Reference | - | `согласно [n]` |
| Reference | - | `на основании [n]` |
| Basis | - | `на основании изложенного` |
| Basis | - | `исходя из положений <номера>` |

One meaning has one word; a modal word outside this table is replaced. [G1, 4.1.4]

## 8 Connectors by relation

| Relation | Connectors |
|---|---|
| Cause | `поскольку`, `так как`, `ввиду того что` |
| Consequence | `вследствие чего`, `в результате чего`, `поэтому`, `тем самым`, `таким образом`, `из этого следует, что` |
| Condition | `если`, `в случае если`, `при условии, что`, `при` |
| Contrast | `однако`, `при этом`, `в отличие от`, `тогда как`, `несмотря на то что` |
| Addition | `кроме того`, `наряду с этим`, `также` |
| Clarification | `а именно`, `то есть` |
| Purpose | `с целью`, `для того чтобы` |
| Limitation | `в пределах`, `не позднее`, `по состоянию на` |

## 9 Glossary and abbreviations

The glossary is a table with fixed columns; abbreviations are a second table. Both are numbered in the common order of the tables of the document.

```markdown
В настоящем документе применяют термины, приведённые в таблице 1.

Таблица 1 - Термины

| Термин | Определение | Источник |
|---|---|---|
| <термин> | <Определение: род и видовое отличие> | [n] |
| <термин> | <понятие, в котором термин употребляется в настоящем документе> | рабочее определение настоящего документа |

В настоящем документе применяют сокращения, приведённые в таблице 2.

Таблица 2 - Сокращения

| Сокращение | Полная форма |
|---|---|
| <АБВ> | <полное наименование> |
```

- The term is in lowercase and in the singular; the definition is one sentence that starts with a capital letter, names the genus and the difference and does not repeat the term; no punctuation stands at the end of a cell.
- The definition is taken from a standard or an academic dictionary, and the column `Источник` carries the number of that source `[n]`. When neither source has the term, the column carries `рабочее определение настоящего документа`.
- A working definition never cites a source that does not contain it.
- Rows follow the alphabet. The tables are compiled when more than three designations need an explanation; otherwise the explanation stands at the first mention in the text.
- Entries follow the alphabet; a dash stands between the term and the definition; no punctuation stands at the end of an entry.
- The list is compiled when more than three designations need an explanation; otherwise the explanation stands at the first mention in the text.

[G2, 6.14, 6.15, 5.6.2; G1, 3.9; S13]

## 10 Tables

A table replaces prose when figures are listed or compared: "Цифровой материал должен оформляться в виде таблиц" [G2, 6.6.1].

```markdown
Основные показатели сервиса приведены в таблице 1.

Таблица 1 - <Наименование таблицы с прописной буквы без точки>

| Наименование показателя | Обозначение | Единица измерения | <Объект А> | <Объект Б> |
|---|---|---|---|---|
| Ресурс накопителя SSD | V_ssd | ТБ | 64 | 128 |
| Процессорное время | t_cpu | мс | 120 | 95 |
| Скорость обмена | v | ГБ/с | 2 | 2 |
```

- One indicator per row; one column per compared object.
- The unit stands in the column `Единица измерения` or in the header after a comma: `Ресурс SSD, ТБ`. A column never mixes units. The designation is fixed once in the passport by the acting state standard [G3]; the examples follow the Russian designations.
- One value per cell; an absent value is a dash; a repeated number is written again, not replaced by quotes [G2, 6.6.7].
- Numbers are aligned by the decimal comma; the fractional part is separated by a comma.
- Tables are numbered consecutively, the glossary tables included; the caption stands above the table with a capital letter and no full stop; the text refers to the table before it [G2, 6.6.2-6.6.4].

## 11 Examples: before and after

```markdown
Было: Модельку прикрутили к докеру через костыль, чтобы не падала.
Стало: Модель подключена к службе контейнеризации Docker через вспомогательный модуль,
который перезапускает модель после сбоя.
```

```markdown
Было: Тепловое кольцо хранилища держит данные 90 дней.
Стало: Уровень хранения с ограниченным сроком удержания хранит данные в течение 90 дней;
термин введён в разделе 2.
```

```markdown
Было: Сервис хранит метаданные в PostgreSQL. База растёт на 2 ТБ в год. Свободно 16 ТБ.
Стало: Поскольку сервис хранит метаданные в PostgreSQL, а объём базы увеличивается
на 2 ТБ в год, свободного ресурса накопителя SSD объёмом 16 ТБ хватит на восемь лет
при неизменной скорости роста.
```

```markdown
Было: Для восстановления нужны резервная копия, журнал транзакций, доступ к накопителю
и окно обслуживания.
Стало: Для восстановления необходимы:
- резервная копия;
- журнал транзакций;
- доступ к накопителю;
- окно обслуживания.
```

```markdown
Было: Скилл содержит правила языка, каркас документа, список приёмки, образцы и реестр
первоисточников.
Стало: Скилл содержит составные части, названные в перечне:
- правила языка;
- каркас документа;
- список приёмки;
- образцы;
- реестр первоисточников.
```

```markdown
Было: Очевидно, что срок релиза переносить не нужно.
Стало: Из положений 1 и 3 следует, что срок релиза не подлежит переносу, поскольку все
критические дефекты закрыты, а регрессионные испытания пройдены в полном объёме.
```

```markdown
Было: Система показала отличную производительность.
Стало: По результатам испытаний [4] 95 % запросов к сервису завершены за 120 мс и менее
(таблица 2).
```

```markdown
Было: Цель - разобраться с хранением.
Стало: Цель настоящего отчёта - определить, на какой срок хватит ресурса накопителей
сервиса, чтобы руководитель проекта принял решение о закупке.
```

```markdown
Было (столбец "Значение"): 64 ТБ; 120 мс; 2 ГБ/с.
Стало (столбцы "Единица измерения" и "Значение"): ТБ | 64; мс | 120; ГБ/с | 2.
```

```markdown
Было: Желательно бы как-нибудь реплицировать данные, можно и потом.
Стало: Рекомендуется настроить репликацию данных не позднее 01.03.2027.
```

```markdown
Было: По данным стаковерфлоу, таймаут нужно ставить 30 секунд.
Стало: В качестве допущения принимается: таймаут соединения составляет 30 с. Источник
значения в реестре отсутствует; значение подлежит подтверждению по официальной
документации производителя.
```

```markdown
Было: В целом всё прошло успешно, команда молодцы!
Стало:
- Установлено: запас ресурса накопителей составляет восемь лет (вывод 1); при удвоении
скорости роста - четыре года (вывод 2).
- Полнота решения: задача 2 решена частично, поскольку данные о сезонных пиках нагрузки
отсутствуют.
- Рекомендуется: повторить расчёт не позднее 01.03.2027; ответственный - руководитель
службы эксплуатации.
```

```markdown
Было: Это играет важную роль в современном мире микросервисов.
Стало: Это условие определяет работоспособность сервиса при потере одного узла.
```

## 12 Stop-list

Every hit is replaced, and the replacement is reported together with the text. A hit is replaced by a number with a source, by a concrete verb or by deletion. [G1 4.1.5; L1; S16]

| Group | Items |
|---|---|
| Colloquial and professional jargon | `прикинуть`, `прогнать тесты`, `баг`, `костыль`, `пофиксить`, `зелёные тесты`, `моделька`; `стек` in the meaning of a question-and-answer site; `докер` instead of the designation `Docker` |
| Calques of English syntax | `играть важную роль`, `на сегодняшний день`, `в современном мире`, `находить применение` |
| Amplifiers and evaluations without a number | `очень`, `крайне`, `максимально`, `эффективный`, `оптимальный`, `качественный`, `современный`, `инновационный`, `уникальный`, `лучший` |
| Unbounded generalisations | `все знают`, `как известно`, `очевидно`, `всегда`, `никогда`, `любой` without a range |
| Verbs without a result in a goal | `разобраться`, `изучить`, `проанализировать`, `рассмотреть` |
