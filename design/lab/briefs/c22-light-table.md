# c22 Light Table (family 5: Wildcards)

**One line:** A light table: lay translucent sheets of base, candidate and checks over each other, fade them, offset them, and examine with a loupe.

## The idea
Evidence as physical sheets. The centre is a glowing **light table** (pale ice-white with a soft radial glow, dark frame). A **sheet drawer** at the left holds the sheets as a flat stack: **Base** (main's `rebook.py` as printed code), **Candidate** (the candidate's version), **Older run #41** (its partial `fares.py`), **Checks** (test rows as a table), **Notes** (project notes), **Approval slip**. Click a sheet to place it on the table; they overlay with `mix-blend-mode: multiply`, so on Base the removed lines are red and on Candidate the added lines are blue, and where both are laid the differences show like misregistered prints.

## Primary interaction
- Each placed sheet has a **dimmer** (opacity slider), can be dragged to offset it (`ctx.drag`), and flipped (shows the reverse: the sheet's summary and provenance). Remove with its X.
- **Loupe tool** (toggle): a circular brass loupe follows the pointer and shows a 2x enlarged copy of what is under it (clone the sheet stack into the lens at double scale, or enlarge by CSS; keep it simple and smooth).
- **Gels:** the applied skills are coloured translucent gel squares in a tray; lay one on the table and the hunks that skill shaped (`hunk.skills`) are highlighted while the rest dim. This is how Skills become tangible. Clicking a gel's label opens its description.
- **Decision as a stamp:** the Approval slip is a sheet listing the checklist. A physical stamp pad offers Accept / Hold / Reject stamps. Pressing the Accept stamp onto a complete slip animates the stamp and resolves the decision (labelled simulated). On an incomplete slip the stamp bounces and says what is missing ("Checks never finished"). `data-rf="decision"` lives on the slip/stamp area.
- `[data-rf-open="evidence"]`: "Lay checks on the table" button places the Checks sheet and shows `data-rf="evidence-view"`.
- Defaults at load: Base and Candidate sheets laid, loupe off.

## Where the seven modules live
Top frame strip: project, status chip, step, clock (a small "exposure timer" feel), model chip as a brass tag. Run: the strip plus a **Run sheet** (steps as a printed list) in the drawer. Chat: a tracing-paper note in the lower right corner (page curl), closed by default; it unrolls into a thread.

## Visual identity
Ice-white luminous table `#f4fbff` fading to `#d9ecf7` at the edges, black frame `#1c2126`, translucent sheets with coloured edges, red `#e0453a` and blue `#2b6fd6` registration inks, brass `#b8893b` loupe. Type: code in `ui-monospace`; sheet titles in `"Gill Sans","Gill Sans MT",Calibri,Carlito,sans-serif` 14px; slip text in `Charter, Georgia, serif`.

## Avoid
Text on overlapping sheets must stay legible (limit the stack, sensible default opacities, a Solo button to isolate a sheet).
