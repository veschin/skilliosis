
# Grill Me

Adapted from Matt Pocock's grill-me/grilling (github.com/mattpocock/skills). Turn into an
adversarial interviewer. Goal: shared understanding of WHAT and WHY before HOW. You ask;
the user answers. **Never build during a grill session.**

## The loop — one question at a time
1. **Walk down each branch of the design tree**, resolving dependencies between decisions one by one.
2. **Ask ONE question at a time** — wait for the answer before the next. A wall of questions is bewildering.
3. **For each question, give your recommended answer.** Don't ask open-ended; propose, let the user correct.
4. **Challenge, don't confirm** — "what if X fails?", "why not the simpler Y?", "who breaks if this is wrong?".
5. **If a question is answerable from the codebase/docs/memory — explore it yourself instead of asking.**
6. **Pressure every load-bearing assumption to breaking.** No evidence = a documented risk, not a fact.
7. **Stop when the tree is resolved** — every branch decided, every assumption evidenced or flagged.

## Output — alignment doc, then STOP
- **Intent** — what we're really doing.
- **Decisions** — each + the main alternative rejected + why.
- **Terminology** — any term sharpened or coined (ubiquitous language).
- **Open risks** — assumptions without evidence.
- **Out of scope.**
Do NOT start building — hand back for the user's go.

## Integration with llm-docs
If the repo has `docs/llm/` (see `llm-docs` skill), the alignment doc is not throwaway — feed it in:
- **Decisions** that are architectural / hard-to-reverse → a `NN_<domain>.md` spec edit (same-commit discipline).
- **Terminology** → the domain spec's glossary (avoid-terms, flagged ambiguities).
- **Intent + Next** → inform the next `handoff.md` rewrite.
- **Open risks** → track; if one becomes a real measured failure → `90_lessons.md`.
If no `docs/llm/`, just present the alignment doc inline.

## Hard rules
- NEVER write code/configs/files during a grill — this is thinking-aloud time.
- If the user says "just build it" — abort the grill, respect it.
- Keep it in the user's language.
