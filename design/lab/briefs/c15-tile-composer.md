# c15 Tile Composer (family 3: Project workbenches)

**One line:** You arrange the workspace: an edit mode where tiles wiggle, resize, reorder and come from a tray, with presets for watching, reviewing or deciding.

## The idea
An editable-looking dashboard, like arranging a phone home screen. Every module is a **tile** with three sizes (S headline fact, M summary, L full view) on a 12-column grid. The tray holds tiles that are not placed.

## Primary interaction
- **Arrange** button toggles edit mode: tiles wiggle slightly (CSS animation; stops when frozen), show a size switch (S/M/L) and an X (return to tray); drag to reorder with grid snapping and a ghost drop target (`ctx.drag`; compute the target cell from `ctx.point`).
- Content responds to size: the same module shows a different amount at S, M and L (for example Evidence: S = verdict dot, M = three check rows, L = tabs with the full diff).
- **Presets** (segmented control): "Watch the run" (Run large, Decision medium, Evidence small), "Review the result" (Evidence large, Run small, Decision medium), "Decide" (Decision large with the evidence summary beside it). Applying a preset animates tiles to their new cells; the last arrangement is also kept when you leave edit mode.
- Outside edit mode a tile's header has an expand icon that opens it as L in place (and pushes others down).
- `[data-rf-open="evidence"]`: the Evidence tile's open control; it must make `data-rf="evidence-view"` visible (tile grows to L).

## Where the seven modules live
Default placement: Run (M), Decision (M), Evidence (S), Project (S), Skills (S, chips visible and clickable), Model (S, shows the model chip). **Chat is in the tray, closed by default** (an "Add chat" button). The header shows status, step, clock; the older run is a sub-section of the Run tile at M and above.

## Visual identity
Playful hardware. Flat saturated tiles with chunky radii (22px): cobalt `#2f5bea`, mint `#2fbf8f`, tangerine `#ff8a3d`, lilac `#8f7bff`, graphite `#2b2f3a`, on a warm light-grey ground `#e9e7e4`. Heavy rounded type: `ui-rounded, "SF Pro Rounded", "Avenir Next Rounded", Nunito, Inter, sans-serif` at 700 for tile titles, large numerals. Make text on every tile at least 4.5:1.

## Avoid
No static grid of equal cards. Edit mode with real resize/reorder and preset arrangements is the concept.
