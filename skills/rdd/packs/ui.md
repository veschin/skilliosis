# UI / frontend

> Loaded by `rdd` when the task kind is `ui` (frontend / UI / UX / visual / a component / a screen / a design system).
EXCELLENCE is the bar to hit; PITFALLS is the critic's checklist.

## Excellence - good to great
- every state of every screen is designed: loading, empty / first-run, error, success, partial, offline
- a deliberate visual hierarchy - what the eye hits first, second, third - set by a real type / spacing / colour scale
- responsive from small to large viewport, with the layout's reflow stated, not just 'it's responsive'
- a feedback language: how the UI answers every action (hover / active / focus, optimistic update, toast, inline)
- accessibility as a baseline: keyboard path, focus order, AA contrast, labels, reduced-motion - not a later epic
- micro-interactions with concrete timing + easing that make it feel alive, never gratuitous
- copy that survives reality: empty, very long, error, and i18n text all have a place

## Pitfalls - hunt these
- a screen with no empty / loading / error state designed
- no keyboard / focus / screen-reader story; colour-only meaning; low contrast
- a layout that breaks at some viewport or assumes a fixed pixel width
- a flat hierarchy where everything has the same weight
- an action with no visible feedback; motion with no stated intent or duration
- hardcoded copy with no room for empty / long / localised text
