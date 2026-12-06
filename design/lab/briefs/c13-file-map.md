# c13 File Map (family 3: Project workbenches)

**One line:** The repository is a treemap you navigate; each file tile shows who touched it, and everything else hangs off the selected file.

## The idea
Files are the organising surface. A **treemap** of the repository (area proportional to lines of code, with a minimum size so tiny files stay clickable; implement a squarified layout yourself) fills the left two thirds. Tile colour encodes state: modified by run #42 (teal), new (green with a dashed border), planned but not written (hatched), touched by the older run #41 (amber stripe), unchanged (muted slate). In the running state the file being written pulses.

## Primary interaction
- Click a tile: the right **inspector** shows that file: its diff (`ui.diff` with `why`), which run touched it, the skills that shaped each hunk (chips; clicking one opens the description), repository notes about the file (for example `notify.py`), and any check that covers it.
- A **Colour by** switch changes the encoding: State, Skill (tiles tinted by which skill shaped most of their hunks, with a legend that doubles as a filter), Run (#42 vs #41).
- Filter chips: Changed only, Tests, Docs.
- Decisions are **flags planted on the files they concern**: the accept decision flags the whole candidate (a flag on each changed tile, and a banner), the #41 decision flags `fares.py`. Clicking a flag selects the decision in the inspector, where its options live.
- `[data-rf-open="evidence"]`: an "Evidence" button in the inspector or the map header that shows `data-rf="evidence-view"` (checks, proof, review) in the inspector.

## Where the seven modules live
Header strip: project, status chip, step, clock (a thin progress rail along the bottom of the strip), model chip and applied skill chips. The decision banner is under the header ("Needs you: ..."). Chat is a drawer anchored to the selected file ("Ask about rebook.py"), a small tab at the bottom of the inspector, closed by default. Active run lives in the header and in a small "Run" tile row; the older run is a toggle that overlays #41's touched files.

## Visual identity
Survey map. Dark slate `#25323a` ground, muted jewel tiles (teal `#2f8f87`, green `#4f9d5a`, ochre `#c89b3c`, brick `#b5523b`, slate `#4a5a65`), thin dark gutters between tiles, a light inspector panel `#f2f4f3`. Tile labels in condensed sans (`"Avenir Next Condensed","Arial Narrow","Roboto Condensed","Liberation Sans Narrow",Inter,sans-serif`, 12 to 13px, white); inspector text `Inter, system-ui`.

## Avoid
No file list/tree widget as the main surface. The treemap and attribution colouring are the concept.
