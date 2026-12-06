# c09 Tear-off Tabs (family 2: Pop-out workspaces) **popout: true**

**One line:** A tab strip you can tear tabs out of: drag one down and it becomes its own window; drag it back to dock; or send it to a real second window.

## The idea
Browser-tab muscle memory for a project. A strip of seven tabs (Run, Evidence, Decisions, Project, Skills, Model, Chat); one tab's content fills the main area. Two things at once is done by tearing a tab off.

## Primary interaction
- **Tear off:** drag a tab downward out of the strip (or double-click it): it detaches and becomes a floating in-app **window** with its own title bar (window dots, title, a Dock button), draggable and resizable, holding that module's content. The tab shows as a ghost placeholder in the strip ("Evidence, torn off"). The strip gets a drop highlight while you drag a window back over it; releasing there **re-docks** it. Max two windows torn off at once.
- **Reorder** tabs by dragging within the strip.
- **Real window:** a visible button on the strip, `[data-rf-open="popout"]` ("Open Evidence in a new window"), calls `ctx.popout.open` with the evidence viewer (live-linked; fallback is the kernel's labelled in-app window).
- `[data-rf-open="evidence"]`: clicking the Evidence tab (or a link in the Run tab) makes the evidence view appear.
- Torn-off windows stay live when the scenario changes.

## Where the seven modules live
All seven are tabs. The default tab is Run (steps, clock, last event, older run card). A persistent header above the strip shows project, status chip, step, clock, model chip, the applied skill chips (monograms, clickable for the description) and a decision pill ("Needs you: ...") that selects the Decisions tab. Chat is the last tab; closed by default (a tab you can open or tear off).

## Visual identity
Browser chrome with a point of view: a cool lilac-grey chrome `#d9dbe8`, white active tab with a 3px coloured top edge per module (module colours distinct), tab shapes with real curved bottoms (CSS radial corners), torn-off windows with soft `#fff` bodies and lilac title bars. Accent a warm **coral `#f26a4b`** for the drop zone and the decision pill. Type: `"Segoe UI", system-ui, Inter, sans-serif` 13px UI, tab titles 12.5px medium.

## Avoid
Windows must stay inside the frame (clamp). Use `ctx.drag` for both tabs and windows; the drag threshold distinguishes click from drag.
