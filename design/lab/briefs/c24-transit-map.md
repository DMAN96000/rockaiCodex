# c24 Transit Map (family 5: Wildcards)

**One line:** The work as a subway diagram: runs are lines, steps are stations, the decision is a junction, and you navigate by riding the map.

## The idea
A Beck-style diagram (horizontal, vertical and 45 degree segments, thick coloured lines, white station circles). Lines:
- **Main** (grey) along the bottom: base commit `a41c9e2` to a terminus "main" (where Accept lands).
- **Run #42** (blue): seven stations (the seven steps) branching from Main, climbing and rejoining at the **junction** before the Main terminus. The **train** (a small rounded marker, pulsing) sits at the current station: step 4 running, step 5 stopped (a signal-red marker) in the interrupted scenario, and at the junction in ready.
- **Run #41** (red, dashed beyond the last point): branches earlier and stops at **buffers** at station 3, labelled "Interrupted, 2 days ago".
Skills are **roundels** (monogram badges) on the stations where they contributed (use hunk and event data: test-first at station 3, minimal-diff and minor-units at 4, docs-sync at 4, no-side-effects across 4 to 5); clicking a roundel opens its description.

## Primary interaction
- Click a station: an **info board** (a white card on the map like a station sign) shows that step: what happened, the files, the events, the evidence produced (`data-rf="evidence-view"` appears inside the board for steps 3, 5, 6, 7 and the Evidence interchange). `[data-rf-open="evidence"]` is the "Evidence" interchange station on the map (always visible) or the "Open evidence" button on the status board.
- **Ride:** `Left`/`Right` move a selection along the line station by station; `Space` follows the train.
- **The junction is the decision:** click it and the options appear as two exits plus a depot ("To main", "Back to the workshop", "Scrap"), mapped to the primary decision's options with the plain labels. In running the junction carries the non-blocking waitlist question as a small signal flag; in interrupted the buffers/signal offers resume, restart, discard.
- **Service status board** across the top (black bar, amber text like a status board): "Run #42: Running. Good service", "Run #41: Interrupted. Part suspended"; the status chip, step and clock live here along with the model chip as the "train type" badge.
- Chat is an **Intercom** (help point) icon on the map edge that opens a small panel; closed by default.

## Visual identity
White paper `#ffffff` with a faint grid, line colours blue `#0a5db8`, red `#d1383d`, grey `#7b8794`, green `#1c9a5b` (ok), yellow `#f5c400` (interchange). Station circles white with a 3px ring in the line colour. Type: `"Helvetica Neue", Helvetica, Arial, "Liberation Sans", Inter, sans-serif`, bold station names at 14px, status board in a condensed face. Angles are strictly 0/45/90.

## Avoid
Not a flowchart with boxes. The map as the navigation and the junction as decision are the concept.
