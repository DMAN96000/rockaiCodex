# c21 Control Tower (family 5: Wildcards)

**One line:** An air-traffic control desk: runs are flight strips you drag between bays, the candidate is a blip on approach, and you issue clearances with a readback.

## The idea
The metaphor changes the interaction. Three zones.
- **Strip bay (left):** paper flight-progress strips in a rack: `RF042` (run #42) and `RF041` (run #41). Fields: callsign, the type (IMPL), **frequency** (the model: Meridian-L, shown as 118.7 style label), the current **fix** (step), elapsed (ETA field), and flag boxes (applied skills as small boxed monograms, clickable for descriptions). Bays: **Arrivals** (active), **Holding** (stopped or older), **Cleared** (accepted). Strips can be **dragged between bays** (`ctx.drag`, scale-aware): dragging #42 from Holding to Arrivals in the interrupted scenario starts "resume"; dragging the ready #42 strip into Cleared = accept; invalid drops snap back with a plain reason ("Checks never finished"). Every state-changing drop asks for a **readback**: a small panel "Readback: RF042 accept into main?" with a confirm button.
- **Radar scope (centre):** a circular scope with seven rings (the steps) and a route to runway **MAIN**. The run is a blip on its ring (pulses; a sweep line rotates unless frozen); the candidate blip sits at the threshold when ready; #41 circles in a **holding pattern** (orbiting dot) with a break symbol. Click a blip to select its strip and open its data block (evidence summary).
- **Radio (right):** Chat as the radio log: transmissions as `RF042 > TOWER` lines, a Transmit field (closed by default as a collapsed "Radio: standby" strip).
- **Clearance request panel** (amber, flashing softly): the primary decision with options as phraseology buttons (Cleared to land = Accept, Hold position = Ask for changes, Go around = Reject; resume/restart/discard and waitlist/refund/ask map in the same spirit with clear plain labels in brackets). `data-rf="decision"` lives here.
- `[data-rf-open="evidence"]`: "Data block" button on the selected strip/blip opens `data-rf="evidence-view"` (checks, proof, review, diff summary).

## Visual identity
A dark operations console `#17232f` with cyan `#6fd6e8` scope lines and amber `#ffb02e` alerts, paper strips in pale blue `#d7e8f5`, pale yellow `#f6ecc0` and pale pink `#f4d9dc` with black mono text; labels in `"Avenir Next Condensed","Arial Narrow","Roboto Condensed",Inter,sans-serif` and `ui-monospace` for fields. Real ATC strips have tight fields and thin black rules; do that.

## Avoid
Not a generic dark dashboard with a radar picture. Dragging strips between bays with readback is the concept. Phraseology must remain understandable (always show the plain meaning next to the jargon).
