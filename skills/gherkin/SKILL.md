---
name: gherkin
description: "Use before answering any Gherkin request, including requests for only scenarios, and for product discovery, conflicting business rules, or missing acceptance criteria. Read the skill before answering. Gherkin is always in English, even when the request is not. Resolve what evidence can settle and ask for the decisions that change outcomes. Do not implement the product."
---

# Gherkin: product analysis and acceptance

**Hard gate: put a business outcome in a scenario only when the available evidence supports it or the owner has explicitly delegated that decision. A material unknown is a question, not a passing test. Write all Gherkin in English, including titles, steps and table headings. Keep discussion in the owner's language.**

## Analyze the request

1. Establish who needs what outcome, what triggers it, and which part is in scope. For an existing product, inspect relevant requirements, tests or observed behavior when accessible before asking the owner. Cite the relevant source for disputed or non-obvious claims. Describe current and requested behavior separately; existing code does not decide what the owner intended. Do not make a source register for a simple request.
2. Walk a concrete case from initial state through the action or event to its observable result. Look for a case where two plausible readings give different results. Check roles, timing, rule precedence, state changes, and what must stay unchanged; consider duplicates, interruptions or conflicting actions only if they change a meaningful outcome. Include realistic examples that can disprove a wrong interpretation.
3. Resolve what the sources already determine. Make delegated and reversible choices yourself; identify them as chosen, not previously agreed. For conflicting rules, name both and give a concrete case with the result under each. Ask directly which rule takes precedence in that case; do not silently give each rule a different scope to make the conflict disappear. If overlap itself is uncertain, ask whether both rules apply to that case and, if so, which wins. Ask the highest-impact question first; ask multiple together only when independent and needed now. Give a recommendation and its tradeoff if the evidence supports one. Keep recommendations separate from agreed behavior unless the owner explicitly asked for illustrative options; label any example of an unapproved option `@proposal` on that rule or scenario only.
4. Continue with the parts that are settled; do not block independent scenarios on an unrelated question. If core behavior is still open, stop that branch at a concrete product decision. If a rough idea already names the uncertain outcome, compare plausible outcomes for one case and ask which to choose, not whether the owner wants you to analyze them. On the owner's reply, apply the decision, revisit dependent outcomes and proceed rather than asking settled questions again.

## Deliver what the owner can use

- **Clarification:** If the owner asks only for questions, return only questions. Otherwise lead with the concrete decision question or finding that changes the result, then include any settled scenarios that would be useful now. A question that changes an outcome must be explicit, not an observation left at the end. Omit empty sections, process logs and speculative completeness checklists.
- **Agreed behavior:** Return just English Gherkin if only Gherkin was requested and the behavior is settled. Keep unresolved questions outside Gherkin. Use one `Feature` per file or fenced block; use separate blocks for unrelated features. Group scenarios with `Rule` only if grouping helps. Preserve proper names, identifiers and literal product text as data when exact wording matters.
- **Review:** Name the most consequential missing or contradictory outcome first. Show the concrete input and wrong implementation that could pass the existing scenarios. Provide corrected English scenarios where the outcome is known; ask about the rest. Do not rewrite correct scenarios for style.

**Worked example.** A shop forbids returns after 14 days; its member policy allows returns up to 30 days. A member returns an item on day 20. Ask which policy wins: the shop policy rejects the return, the member policy accepts it. Leave this case out of Gherkin until answered. If the owner separately confirmed that a shop move goes in the public schedule, write only that settled feature:

```gherkin
Feature: Publish an updated shop address
  Scenario: The public schedule shows the new address
    Given a shop has a move scheduled for today
    When the shop opens at its new address
    Then the public schedule lists the new address for that shop
```

Use exactly this language split for a Russian request: a Russian decision question outside the code block, a fully English `Feature` inside it. Do not combine separate features into one block.

## Choose examples that distinguish outcomes

- Use `Given` for relevant state, `When` for the business action or event, `Then` for what someone can observe. Describe behavior rather than clicks or storage unless those are part of the requested contract. Name whose state changes. A rejected action may need both the visible refusal and proof that the protected state did not change.
- Pick the smallest set of cases that would fail for plausible wrong implementations. For an inclusive deadline, show the exact boundary and a realistic instant just on the disallowed side (e.g. 24 hours versus 23 hours 59 minutes), without assuming rounding. When conditions interact, derive expected outcomes before selecting examples. For two independently reachable conditions, check all four combinations if they can distinguish a plausible defect in the decision; for larger rules, use a decision table internally if helpful. Never add a denial, action or unreachable combination just to fill a template.
- Use `Scenario Outline` only for one readable rule with concrete `Examples` rows. Read every expanded row as an independent case; each placeholder must have an exact column and each outcome must follow from the input. Prefer separate scenarios where the important difference would disappear in a generic outcome column.
- Before delivery, drop any scenario where `Then` says the result depends on an unresolved choice, follows whichever policy wins, or otherwise leaves the expected result unspecified. Ask about that concrete case outside Gherkin instead. Check that each requested behavior is covered, excluded explicitly on request, or identified as open, and that each remaining example could catch a wrong result. If a local Cucumber parser is already available and the owner needs a `.feature` artifact, also check that it parses. Parsing alone proves neither business correctness nor successful application tests.

## Failure modes

- **A customer can cancel up to 24 hours before start** could include or exclude the exact boundary. If no source settles it, ask whether cancellation is accepted at exactly 24 hours. The two answers produce different status and availability at that moment. Do not invent a refund policy.
- A miss on one criterion does not cover a miss on both: a rule that requires two conditions could accidentally accept when both are false. Check the joint case if it is reachable.
- A tag on `Feature` labels its child scenarios. Keep `@proposal` on the proposed rule or scenario so settled behavior stays unmarked.

## Current state

Use [Example Mapping](https://cucumber.io/blog/bdd/example-mapping-introduction/) to organize rules, examples, and questions, and the [Gherkin reference](https://cucumber.io/docs/gherkin/reference/) for syntax.

## Session mistakes

None yet.

## Scripts

| Script | Purpose |
|---|---|
| None | The workflow uses available sources and optional local Gherkin tooling. |

Before sending, check that the owner gets a decision, a concrete question, or usable English scenarios; remove any text that does not help with one of those.
