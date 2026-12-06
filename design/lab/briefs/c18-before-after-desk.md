# c18 Before and After Desk (family 4: Run and review desks)

**One line:** One big comparison stage with a swipe divider: sweep it to reveal what main does and what the candidate does, in behaviour, code and checks.

## The idea
Evidence as comparison. The stage fills the room. A vertical **divider handle** (draggable, `ctx.drag`; arrow keys nudge; `f` flips sides) splits it: left shows **On main**, right shows **On the candidate**. Three lenses (tabs, keys `1` `2` `3`):
1. **Behaviour:** a drawn traveller-facing screen (HTML mock) for booking TL-2291: on main "Something went wrong, Error 500, KeyError" and on the candidate "You're on the waitlist, 1st, fare unchanged". The two screens are the same card under the divider.
2. **Code:** a side-by-side diff (`ui.diff` split) where the divider reveals the new side over the old.
3. **Checks:** a grid of dots, one per check (41 on main plus 11 new on the candidate); as the divider sweeps over the grid, dots flip from the main result to the candidate result (the failing proof test flips from red to green; new tests appear).
Honesty: when the candidate side does not exist yet, the right side shows a hatched "Not recorded yet" (running: the diff is partial, checks not run; interrupted: diff complete but nothing verified) rather than a fake result.

## Primary interaction
Dragging the divider (plus the lens tabs). `[data-rf-open="evidence"]` is the "Compare" control that opens the stage if it is collapsed, or the lens tabs; the stage content carries `data-rf="evidence-view"`. Provide quick snap buttons "On main", "Split", "On candidate".

## Where the seven modules live
Slim header: project, status chip, step, clock, model chip, applied skill chips. The run is a **filmstrip** of the seven steps under the stage (click a step to see which lens it produced). The decision is a pinned bar at the bottom with the checklist and options. Project brief and the older run are drawers from the left edge (small tabs). Chat is a caption box under the stage ("Ask about this change"), collapsed by default.

## Visual identity
Gallery wall. Pure white `#ffffff` stage with generous margins and a thin black frame, captions in serif (`Charter, "Bitstream Charter", Georgia, serif`) "On main" and "On the candidate" in 22px, a muted red `#c4372a` for before, green `#1f8a4c` for after, divider handle in black with a white grip. UI chrome in `"Helvetica Neue", Helvetica, Arial, Inter, sans-serif` 13px.

## Avoid
No tabs-only evidence viewer. The swipe divider that changes the content under it is the concept.
