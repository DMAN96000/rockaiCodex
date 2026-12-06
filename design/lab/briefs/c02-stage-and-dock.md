# c02 Stage and Dock (family 1: Expandable workspaces)

**One line:** One module is on the stage; the other six shrink into a dock of live mini-tiles, and you can pin a second module beside the stage.

## The idea
A monitor wall in a control room. The stage is large and holds one module (home: Active run). Everything else lives in a dock as a **live miniature**, not an icon: the Run tile shows a step bar and the ticking clock, Evidence shows the check dots (pass / not run / unavailable), Decisions shows the question and a count, Model shows the model name, Skills shows the monogram row, Project shows the files chips, Chat shows the last message and an unread dot.

## Primary interaction
- Click a dock tile: it **swaps with the stage**. The stage module shrinks into that tile's slot while the tile grows into the stage (animate the swap so you can see where each went; a FLIP-style transition on persistent elements).
- **Pin** (pin icon on any tile or stage header) puts that module in a **side slot** (about 30 percent wide) next to the stage, so two modules are open at once. Pinned module is removed from the dock. Max one pinned. Pin again to release.
- "All modules" button shows an even overview grid of all seven live tiles; click any to put it on stage.

## What stays visible, and the way back
The dock (live tiles) is always visible, along the bottom or left edge. The way back: the Home button (returns to Active run on stage, nothing pinned), `Esc` (unpin, else home), and clicking any dock tile. Keys `1` to `7` put modules on stage.

## Where the seven modules live
Chat is a dock tile only (closed by default; on stage it becomes a normal thread). A slim top bar carries status, step, clock, the model chip and a "Needs you" decision button that puts Decisions on stage or pinned.

## Visual identity
Studio monitor wall. Mid-grey felt ground `#3b4048`, tiles with a light bezel and a small coloured status lamp, one hot accent **magenta `#d6336c`** for the focus/pin states and a pale `#eceff3` for stage surfaces. Rounded 12px. Type: `"Avenir Next","Segoe UI",Inter,sans-serif`, weights 500 and 700, tabular numerals for the clock. No gradients.

## Avoid
Do not make columns that grow (that is c01). The defining behaviour is the stage/dock swap and the pinned second slot. Keep the dock tiles genuinely live and legible (text 12px or more).
