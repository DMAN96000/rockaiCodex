# c16 Linked Panes (family 4: Run and review desks)

**One line:** The run on the left and its result on the right are linked: select a step and the result jumps to what that step produced, and back.

## The idea
A split desk for reviewing a run as it happens. **Left pane:** Active run (steps, the event log, the numbers, the older run as a collapsible card). **Right pane:** the result, split top and bottom: the diff on top, checks/proof/review below. The panes know about each other.

## Primary interaction
- **Linked selection:** clicking a step on the left makes the right pane jump to and highlight the artifact that step produced: step 3 shows the failing test hunk and the proof's "before"; step 4 the source hunks; step 5 the checks list (honestly "not run yet" or "never finished"); step 6 the review and its caveat; step 7 the proof pair and the candidate commit. Hovering a diff hunk on the right highlights its step on the left and shows the skill chips that shaped it. Event log lines link the same way.
- A **Link** toggle (chain icon) turns linking off so you can browse each side independently.
- Draggable dividers (`ctx.drag`): between left and right, and between the two stacked panes on the right; double-click a pane header to maximise it and again to restore.
- The decision strip is pinned at the bottom of the right pane with the options and the checklist, so you answer next to the evidence. `data-rf="decision"` lives there. `[data-rf-open="evidence"]` is the "Show result" button that focuses the right pane's evidence (`data-rf="evidence-view"` wraps the right pane content).
- In running, the live step and clock update; selecting a step still lets you read earlier output while the run continues.

## Where the seven modules live
Top bar: project, status chip, step, clock, model chip, applied skill chips. Project: a collapsible brief row under the top bar. Chat: a 28px rail on the far right edge with a bubble; click or press `c` and it slides over the right pane as a drawer, closed by default.

## Visual identity
IDE daylight. White `#ffffff` and light grey `#f3f4f6`, one vivid blue `#1769e0`, syntax-ish colours inside diffs, compact 13px density, thin 1px dividers with a grab handle, JetBrains-style ligature mono `ui-monospace, "JetBrains Mono", Menlo, monospace` for code and ids, `Inter, "Segoe UI", sans-serif` for UI.

## Avoid
Do not make two unrelated panels side by side. The linkage and the draggable splits are the concept.
