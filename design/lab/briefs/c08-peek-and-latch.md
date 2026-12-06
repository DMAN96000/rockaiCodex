# c08 Peek and Latch (family 2: Pop-out workspaces)

**One line:** Hold to peek at anything over your work; click to latch it into a split so two things stay open together.

## The idea
Quick Look for a workspace. The main surface is calm: Active run, the Decision and the brief. Along the bottom is a **peek bar** of chips: Evidence, Diff, Checks, Skills, Model, Older run, Chat. Hold a chip (press and hold for about 200 ms, or hold its letter key) and a large **peek sheet** floats over the main surface showing that thing; **release and it disappears**. Click it (a short press) or press Shift+letter and it **latches**: it docks into a persistent split.

## Primary interaction
- Peek: hold. The sheet is blurred-backdrop, large (about 70 percent of the frame), with a hint "Release to close. Click to keep it open." The main surface stays visible and dimmed behind it.
- Latch: a latched item takes the right 45 percent as a **pane**; latch a second and the right column splits into two stacked panes with a **draggable divider** between them (`ctx.drag`). Each pane has a header with the title, a swap button and a close X. Maximum two panes; latching a third replaces the older.
- The main surface narrows to make room (animate the width).
- Keys while the frame has focus: hold `E` Evidence, `D` Diff, `C` Checks, `S` Skills, `M` Model, `O` Older run, `T` Chat; Shift+key latches.
- `[data-rf-open="evidence"]` is the Evidence chip (a plain click latches it, so the contract is satisfied).

## Where the seven modules live
Main surface: Active run (steps, clock, last event), the Decision with options and the brief summary. Model chip and the applied skill chips sit in the header (so they are visible at load; clicking a skill chip opens its description via the kernel popover). Chat is the "Chat" chip in the peek bar, closed by default; peeking it shows the thread and a composer.

## Visual identity
Monochrome, paper-white and ink with one highlighter **yellow `#ffd84d`** used only for the peek/latch state and the decision. Big confident numerals for the clock and counts. Type: `"Helvetica Neue", Helvetica, Arial, Inter, sans-serif` at light and bold weights, tight tracking. Thin 1px black frames, no shadows except the peek sheet's soft one.

## Avoid
Do not build a modal dialog; the peek must be released by letting go. Do not use a hover tooltip as the peek.
