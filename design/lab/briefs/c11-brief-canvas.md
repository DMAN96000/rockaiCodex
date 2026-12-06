# c11 Brief Canvas (family 3: Project workbenches)

**One line:** The project brief is a freeform canvas of cards you arrange and edit; the run, evidence and decision hang off it with lines.

## The idea
No transcript in the middle. The **brief** is the organising surface: Goal, Request, Constraints, Conventions and Definition of done are cards on a pan-able canvas, **editable-looking** (double-click to edit text inline with `contenteditable`; edits show a small "Draft, not saved" badge because this is a simulation). Notes are sticky cards by kind (fact, hypothesis, rejected approach, preference, known issue) with distinct treatments (hypotheses dashed, rejected struck through). The run, evidence, decision, skills tray and model tag are **cards connected to the brief by lines**: each "Definition of done" item is connected to the check or fact that satisfies it and shows a tick, an open ring, or "not yet" depending on the scenario.

## Primary interaction
- Drag any card (`ctx.drag`, scale aware); drag the canvas background to pan; double-click to edit; a "Tidy" button animates cards back to the default arrangement.
- Hover/focus a card highlights its connecting lines (SVG paths recomputed as cards move).
- Click the Evidence card to expand it in place (it grows over the canvas, with a close button) showing `data-rf="evidence-view"`; `[data-rf-open="evidence"]` is its open button.
- The Decision card is the only card with a strong accent and holds the options; answering it updates the Definition-of-done ticks.
- Chat is a small dock at the bottom right, **closed by default** as a note-shaped tab. Open it and **drag a message onto the canvas**: it becomes a new sticky note (simulated, local).
- Initial camera shows everything needed at load without panning.

## Where the seven modules live
Canvas cards: Project brief cluster (centre), Active run card (status, step, clock, steps), Evidence card, Decision card, Skills tray (chips, clickable) and a Model tag with the chip. Chat as above.

## Visual identity
Whiteboard. Cool white `#f7f8fb` canvas with a faint dot grid, pastel sticky colours (lemon `#fff3a8`, sky `#cfe6ff`, mint `#d3f2dd`, blush `#ffd9d6`, lilac `#e5dcff`), cards rotated -1.5 to 1.5 degrees, tape strips, soft drop shadow. Ink `#23283a`. Type: `"Avenir Next", "Segoe UI", Inter, sans-serif` 14px; card titles bold; handwriting is not needed.

## Avoid
Do not let it become a kanban. Free positioning, lines and inline editing are the concept.
