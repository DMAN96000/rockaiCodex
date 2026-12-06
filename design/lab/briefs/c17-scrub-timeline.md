# c17 Scrub Timeline (family 4: Run and review desks)

**One line:** Drag a playhead along the run's timeline and the detail pane rebuilds what the run knew and had written at that moment.

## The idea
A video-editor timeline for a run. Top (about 38 percent): the **timeline** with a time ruler (0 to 15:00) and lanes: **Run #42** (the seven steps as coloured clips, recorded events as ticks coloured by kind), **Older run #41** (its own clip ending in a clear break mark at 03:12, toggled on by "Show older run"), and **You** (chat messages as ticks). A **playhead** (red-orange) sits on it. Bottom (about 62 percent): the **detail pane**, which reconstructs the state at the playhead: the current step and what was happening, the event at or before the playhead (full text), the **diff as of that moment** (derive per-hunk times from the events, for example `trebook-1` at 118 s, `rebook-0` at 168 s, `rebook-1` at 233 s, `rebook-2` at 310 s, `waitlist-1` at 372 s, `waitlist-2` and `events-1` at 455 s, `docs-1` and `twait-1` at 502 s), the checks status as of then (base result recorded at 141 s; candidate checks at 640 s), the model call count and elapsed.

## Primary interaction
- Drag the playhead (`ctx.drag`) or click the ruler; arrow keys jump to the previous/next event; Home/End.
- **Live** button: in the running scenario the playhead follows the clock at the right edge (it advances as the clock ticks, using `ctx.every`); dragging it away turns Live off. Interrupted: the timeline ends at 09:48 with a visible stop marker and "no record after this"; the playhead cannot pass it. Ready: the full 14:26 with the decision flag at the end ("Decision waits here"), clicking it moves the playhead there and shows the decision in the detail pane.
- With "Show older run" on, scrubbing also shows what run #41 had at the same elapsed time (until 03:12, then "run #41 had stopped").
- `[data-rf-open="evidence"]`: an "Evidence at this moment" tab in the detail pane (`data-rf="evidence-view"`); other tabs: What happened, Diff.
- Chat input sits at the bottom of the detail pane (collapsed to a single line, closed by default) and sent messages appear as ticks on the You lane.

## Where the seven modules live
Header: project, status chip, step, clock, model chip, applied skill chips. Decision: a panel on the right of the detail pane that always shows the current decision with options, plus the flag on the timeline. Project brief: a collapsible strip. Skills: chips in the header and on clips (a monogram on the clips where they contributed, using each hunk's `skills`).

## Visual identity
Editing suite. Slate `#262b38` background, panels `#303646`, clips in dusty hues (blue `#5a7fb5`, mauve `#9b72a8`, olive `#8c9a5b`, ochre `#c19a4a`), playhead `#ff5a36`, text `#e8ebf2`; detail pane text on a lighter `#f1f3f7` reading surface so long text is comfortable. Type: `Inter, "Segoe UI", sans-serif`, tabular numerals, `ui-monospace` timecodes.

## Avoid
It must not be a static event list. The scrub with reconstructed state is the concept.
