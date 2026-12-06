# c05 Telescope (family 1: Expandable workspaces)

**One line:** Drill down through columns; the path you took stays visible as progressively narrower strips you can click to climb back.

## The idea
Finder-style Miller columns where depth is the point. Column 0 lists the seven modules, **each row showing a live fact** (the model name, applied skill monograms, the decision question, status and clock, the evidence verdict, the project goal, the chat message count). Click a row and a second column opens to its right with that module's items; click an item and a third column shows detail. Whenever a new column opens, **earlier columns narrow**: ancestors shrink step by step (for example 300px, 190px, 120px, 72px strips) while the newest column takes the remaining width.

## Primary interaction
- Click rows to push columns; ancestors telescope narrower, still readable as labelled strips (rotated or truncated labels with the selected item).
- **Climb back** by clicking any ancestor strip (deeper columns collapse away), `Backspace` or `Left`; `Right` or `Enter` descends. Up/Down moves through rows. A breadcrumb above the columns is clickable too.
- Paths: Project > Brief | Notes | Files > file > diff. Active run > Steps | Events | Numbers | Older run #41 > step or event > detail. Evidence > Checks | Diff | Proof | Behaviour | Review > item > detail. Decisions > queue item > options and the evidence it needs. Model > a model > its pace, depth, "use for next run". Skills > Applied | Available > a skill > its description and where it shaped the diff. Chat > thread (closed by default; opens as a column).
- The default open path is Active run so that the first screen shows status, steps and the clock.

## Where the seven modules live
Column 0 is the permanent index of modules with live facts, so model, skills and the decision are visible at load. The deepest column holds the evidence, diff, options etc. Provide a visible "Open evidence" control in the Active run column that pushes Evidence.

## Visual identity
Blueprint. Deep prussian blue `#0e3a5f` paper, white and pale-cyan `#bfe6f2` linework, a single warm signal `#ffb703` for the selected path and the decision. Labels in `ui-monospace, "SF Mono", "JetBrains Mono", Menlo, monospace` at 12 to 13px for the structure, `"Avenir Next", Inter, sans-serif` for reading text. Thin ruled columns with small corner ticks.

## Avoid
It must not feel like c01. This is about hierarchy and the retained path (progressive narrowing), not peers sharing a row.
