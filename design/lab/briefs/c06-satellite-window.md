# c06 Satellite Window (family 2: Pop-out workspaces) **popout: true**

**One line:** Evidence and the diff pop out into a real second browser window that stays live-linked, and the main window uses the freed space for the run.

## The idea
A two-window desk. The main window is built for **watching and deciding**: Active run on the left (steps, clock, events), Decisions on the right, a compact evidence strip in the middle. The evidence viewer, which wants a lot of room, can become a **satellite**: a real second browser window.

## Primary interaction
- `[data-rf-open="evidence"]` opens a compact **in-app evidence drawer** in the main window (checks plus a diff summary) so the contract works everywhere.
- A **Pop out** button (the visible `[data-rf-open="popout"]` control, always visible near the evidence strip) calls `ctx.popout.open` with the full evidence viewer: file list on the left, selected file diff in the centre (use `ui.diff` split view), a tabs row for Checks, Proof, Review, and Before/after. Use `ctx.popout.open({id:'evidence', title:'Evidence', size:[1100,760], render, onClose})`.
- The satellite is **live-linked**: switching scenario updates both windows; selecting a file in the satellite shows "Viewing booking/rebook.py in the Evidence window" in the main window; answering the decision in the main window updates the satellite's footer. Both windows read the same store via `api.subscribe`.
- While popped out, the main window's evidence area becomes a **placeholder**: "Evidence is open in another window" with Focus window and Dock back, and the run timeline expands to use the room.
- If the browser blocks the window, the kernel falls back to a labelled in-app floating window. Your code must work in either mode (`api.mode`).

## Where the seven modules live
Chat is a small dock tab at the bottom left that expands upward into a 360x380 thread (closed by default). Model chip and skills chips live in a slim bar under the header. Project brief is a collapsible card above the run. The decision is a prominent panel on the right with the options.

## Visual identity
Calm mission control. Soft white `#f5f6fa`, indigo `#4a3fd1` accent, slate text `#1e2233`, orbit-line motif (thin elliptical SVG arcs) behind the placeholder. Type: `"Segoe UI", "Avenir Next", Inter, sans-serif` with `Charter` for the big headline numbers. The satellite window uses the kernel's top bar plus a slightly darker `#eceef7` surface so the two windows read as a pair.

## Avoid
A pop-out button that is not obviously user-triggered and live. Do not call `window.open` yourself; always use `ctx.popout.open`.
