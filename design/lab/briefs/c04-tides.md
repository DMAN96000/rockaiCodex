# c04 Tides (family 1: Expandable workspaces)

**One line:** The layout resizes itself to what needs you: the module that matters grows as the run changes state, and you can override it.

## The idea
Instead of you choosing what is big, the **state chooses**, and the layout visibly breathes when it changes. Sizes come from a weight per module that depends on the scenario:
- Running: Active run is the hero; Evidence is medium and says "waiting"; Decisions is small but pulsing softly.
- Interrupted: Active run and Decisions are both large (the resume/restart choice is in front); Evidence shrinks to a slim "not available" tile.
- Ready: Evidence and Decisions are large; Active run shrinks to a "done" summary.
Model, Skills, Project and Chat stay small in all states (Chat closed, a thin tile).

## Primary interaction
- Switching scenario animates every tile to its new rectangle (positions and sizes transition; tiles are absolutely positioned from a small layout function, rectangles computed from weights, so the motion is smooth).
- Each tile has a **"why this size"** line ("Decisions grew: 1 blocking decision") so the automatic layout is explainable.
- **Override:** click a tile's grow button to give it the hero slot and **lock** it (lock icon); locked tiles ignore the weights. An "Auto layout" toggle in the top bar releases all locks and returns to the weights. A shrink button on a locked tile releases just that one.
- Tiles show different amounts of content at three sizes (small = headline fact, medium = summary, large = full view).

## Where the seven modules live
All seven are tiles in the same space. Chat is a thin tile, closed by default; clicking it grows it (it follows the same rules). Top strip: status, step, clock, model chip, the "Needs you" decision button, and the Auto layout toggle.

## Visual identity
Tidal. Deep indigo `#1b2150` ground with soft blue-teal `#2a4a7a` tiles, **rounded 26px** corners, generous padding, a warm sand `#f3dcae` highlight for the grown tile and a seafoam `#7fe0c9` for ok. Rounded type: `ui-rounded, "SF Pro Rounded", "Hiragino Maru Gothic ProN", "Avenir Next Rounded", Nunito, Inter, sans-serif`, heavy weights for headline facts. A very slow wave line animation along the top is allowed (stops when frozen).

## Avoid
Do not make it a click-to-expand accordion. The automatic, state-driven resizing with explanations and manual lock is the concept.
