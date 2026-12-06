# c14 Living Brief (family 3: Project workbenches)

**One line:** The project is a document with live blocks: type / to drop the run, the evidence or the decision into the page.

## The idea
Not a transcript: a **working document** about the change. A narrow single column (about 760px) holds editable prose (Goal, Request; click to edit, "Draft, not saved" badge) with **live blocks** between paragraphs: a Run block (status, step, clock, compact steps), an Evidence block (checks and the diff, collapsible), a Decision block (options; answered state), a Skills block (applied and available chips), a Model block, an Older run block, a Notes block (facts, hypotheses, rejected approaches clearly marked).

## Primary interaction
- **Slash menu:** on an empty line type `/`; a menu lists block types (Run, Evidence, Decision, Skills, Model, Older run, Files, Notes). Arrow keys and Enter insert a live block at the caret; `Esc` cancels. Keep a visible "+ Add block" affordance too.
- Blocks have a grip (drag to reorder, `ctx.drag` with vertical reordering), a collapse caret, and an X that removes the block (it can be re-inserted via `/`).
- A sticky **outline** at the left (anchors to blocks, with a status dot for run, evidence and decision) scrolls to the block.
- `/ask` is Chat: it inserts an inline **reply block** ("RockFlow, simulated") instead of a thread; closed by default. A small "Ask" button does the same.
- `[data-rf-open="evidence"]`: the Evidence block's "Open evidence" button (and the outline entry) expands the block's detail, which has `data-rf="evidence-view"`.
- The page opens already containing Request, Run, Decision, Skills and Evidence (collapsed) blocks so the contract hooks are visible at load. Keep the model chip and skill chips in the page header bar (sticky).

## Visual identity
Quiet editorial document. White page `#fffefd` on a pale grey desk `#eceeef`, wide margins, body in `Charter, "Bitstream Charter", "Iowan Old Style", Georgia, serif` 17px with line-height 1.65; UI chrome in `Inter, system-ui, sans-serif` 13px; live blocks are set in with a left rule in their module colour and a slightly tinted ground `#f6f8f7`. Highlighter marks `#d8f3c9` for edited text. No columns, no cards-in-a-grid.

## Avoid
It must not read as a stack of dashboard cards: prose first, blocks as inline objects.
