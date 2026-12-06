# c12 Decision Inbox (family 3: Project workbenches)

**One line:** The decision queue is the workbench: triage what needs you like an inbox, with the evidence each decision needs inline.

## The idea
A project as a queue of things that need a human. Left: the **queue** (three decisions, grouped Needs you now, Soon, Later; bold when pending, struck and dimmed when resolved). Centre: the selected decision as a full page: the question in large type, why it matters, **the evidence it needs shown inline** as expandable cards (checks, a diff summary, the proof pair, the older run's partial diff for the #41 item), then the options as large buttons with their consequences. Right: a slim **context rail** with the project brief, status, step, clock, model chip and skill chips.

## Primary interaction (keyboard first, mouse works too)
- `j` / `k` move through the queue, `1` `2` `3` choose an option, `e` expands or collapses the inline evidence, `z` undoes the last answer, `?` shows the shortcuts.
- Choosing an option resolves the item with a visible confirmation of its consequence (the option's `consequence` text, labelled simulated), animates it into a collapsed **Resolved** group, and selects the next pending item. Undo is always available.
- Inline evidence cards are the same data as the Evidence module: `[data-rf-open="evidence"]` is the "Show evidence" control on the selected decision; it expands `data-rf="evidence-view"` inline.
- In the interrupted scenario the first item is the resume/restart choice; in ready it is Accept; in running it is the non-blocking waitlist question.

## Where the seven modules live
Decisions: the whole surface. Evidence: inline in each decision. Project: context rail. Active run: a compact status block at the top of the rail, with the older run as a second block ("#41 interrupted, step 3") that opens a drawer of its details. Model and skills: chips in the rail, clickable. Chat: a "Ask about this decision" composer at the bottom of the centre page (uses the chat-form action) and a small dock at the bottom right showing the thread, closed by default.

## Visual identity
Deep forest green accent `#14532d` on soft grey-white `#f4f5f3`, **orange `#e8590c` flags** for blocking items, amber for soon, blue-grey for later. Strong type hierarchy: question in 26px semibold, everything else 14px. Type: `Inter, "Segoe UI", system-ui, sans-serif`. Generous row height, clear focus state.

## Avoid
No big transcript. The queue, keyboard triage and inline evidence are the concept.
