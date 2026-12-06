# c10 Run Follower (family 2: Pop-out workspaces) **popout: true**

**One line:** The run shrinks to a picture-in-picture card that follows you around the other pages, and can leave the page entirely as a real small window.

## The idea
Watching a run should not mean staying on the run page. The **PiP card** (about 300x150) floats over every other page: status lamp, "Step 4 of 7 · Implement", the ticking clock, a seven-segment step bar and the last recorded event. Hover or click to expand it (last five events, the decision nudge).

## Primary interaction
- Pages on a left rail: **Run** (big version of what the PiP shows), **Project**, **Evidence**, **Decisions**, **Skills**, **Model**. On any page except Run the PiP is visible; on the Run page it docks into the page.
- The PiP is **draggable** (`ctx.drag`) and **snaps to the four corners** on release; remember the corner.
- The **older run #41** is a second, collapsed PiP chip ("#41 stopped at step 3") stacked beside it. Click it to expand its details (last recorded step, cause, partial diff stat) **without losing sight of the current run**, which stays in its own card.
- **Real window:** a button on the PiP, `[data-rf-open="popout"]` ("Float in its own window"), calls `ctx.popout.open({id:'run', title:'Run #42', size:[360,520], ...})` showing the same tracker live (status, step list, clock, last events, decision nudge). While it floats, the PiP in the page shrinks to "Run is in its own window · Focus · Dock back". Fallback is the kernel's labelled in-app window; work in both modes.
- `[data-rf-open="evidence"]` is the Evidence page link in the rail (clicking it shows the evidence page with `data-rf="evidence-view"`); the Run page also has an "Open evidence" button.

## Where the seven modules live
Rail pages as above. A slim header on every page shows project, status chip, model chip and the applied skill chips (clickable). Chat is a round bubble at the bottom left that opens a small thread popover (closed by default). The Decision appears as a bar at the top of every page ("Needs you now: ...") with the options reachable in one click, so the decision is visible whichever page you are on.

## Visual identity
Video-player overlay. A light, quiet page `#eef1f5` so that the dark PiP card (`#14201f`, amber `#f2b84b` accent, white text) pops, like a floating player. Corner snap targets shown faintly while dragging. Type: `"Avenir Next", "Segoe UI", Inter, sans-serif`; clock in `ui-monospace` bold 22px inside the PiP.

## Avoid
The PiP must never cover the decision bar or the rail: keep snap corners inside the page area.
