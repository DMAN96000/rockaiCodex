# c20 Gate Line (family 4: Run and review desks)

**One line:** The candidate travels down a line of acceptance gates; each gate opens its evidence, and the accept lever only moves when every gate is green.

## The idea
Results as a sequence of gates. A horizontal track runs across the middle of the screen with six gates: **Checks, Proof of fix, Independent review, Scope, Safety (no side effects), Main unchanged**, ending at a terminal "main". The candidate is a small marker sitting at the last gate it passed. Each gate has a lamp: green (passed), amber (pending, run not there yet), red (failed), or hatched (**unavailable**, with the reason; for example a non-blocking "Coverage" gate that reads "n/a: no coverage tool configured").
- Running: the marker is in the workshop before Checks (step 4, writing), gates 1 to 3 pending, Safety shows "no network calls so far" (green, partial), Scope shows 3 of 6 files.
- Interrupted: the marker is stuck before Checks; Checks lamp is red-dashed "never finished"; later gates "not reached".
- Ready: all gates green; the review gate shows its caveat.
A siding below the main track carries **run #41** with its own half-finished gates (Checks never reached), so the older run is inspected without losing the current one.

## Primary interaction
- Click a gate: its evidence panel opens below the track (`data-rf="evidence-view"`): Checks shows the test rows; Proof the before/after pair; Review the verdict and caveat; Scope the file list; Safety the network and write counters; Main unchanged compares `a41c9e2` with the current main (still the same). `[data-rf-open="evidence"]` is the first gate's "Open gate" control or an "Open evidence" button on the track.
- The **accept lever** at the terminal: a large lever you drag or click. It moves only when all required gates are green; otherwise it bounces back with a plain message naming the first closed gate ("Checks never finished"). There is no override. In ready it moves and the decision resolves (Accepted, simulated). Other options (Ask for changes, Reject) are buttons beside it. In interrupted the lever is replaced by the resume/restart/discard choice at the interrupted gate; in running the non-blocking waitlist question is a small flag on step 4.
- `data-rf="decision"` is the decision panel at the terminal end.

## Where the seven modules live
Top bar: project, status chip, step, clock, model chip, applied skill chips. Project brief: collapsible left drawer. Chat: a small "Ask at this gate" button in the evidence panel plus a bottom-right dock, closed by default.

## Visual identity
Signalling. Steel blue-grey `#dfe5ea` ground, dark `#243746` track with sleepers, safety-yellow `#ffc400` and black diagonal hazard stripes on closed gates, signal-green lamps `#27ae60`. Type: `"Avenir Next Condensed","Arial Narrow","Roboto Condensed",Inter,sans-serif` for gate names at 15px bold, body `Inter, system-ui`.

## Avoid
No generic checklist. The track, marker and interlocked lever are the concept.
