# c19 Run Ledger (family 4: Run and review desks)

**One line:** Runs as ledgers: the current run is a pinned live ribbon while you read an older run's entries beside it, line by line, with running totals.

## The idea
Accounting for work. The main surface is a **ledger**: a ruled table whose lines are the recorded events of a run, with columns Time, Step, What happened, and **running balances** Files, Added, Removed, Checks passed (derive from events and hunks; unknown stays blank or n/a, never zero). Two ledgers exist: run #42 and run #41.

## Primary interaction
- **Pinned ribbon:** the current run (#42) is a sticky one-row ribbon at the top that is **always visible**: status, step, clock, balances; click it to open its ledger below.
- Select run #41 in the run index (left column) and its ledger opens in the main area **under the ribbon, without losing sight of the current run**. A **Compare** toggle puts the two ledgers in aligned columns so you can read what each run had done at the same step.
- Click any ledger line: a drawer opens with that line's detail (the hunk, test or note behind it). Lines for checks show "not recorded" when there is no result.
- **Totals row** at the foot with double-underline; in ready it shows 52 of 52 checks and 6 files.
- The **sign-off line** below the totals is the decision: "Approved by ______" with the primary decision's options as stamps/buttons; `data-rf="decision"` lives there and the other queue items are listed as "Open items".
- `[data-rf-open="evidence"]`: the "Show checks and diff" button in the ledger header opens a drawer with `data-rf="evidence-view"`.

## Where the seven modules live
Left column: Project (brief, notes folded), the run index (#42, #41), Model and Skills as a small "Terms" block with chips (clickable). Chat is a memo tab on the right edge that slides out a narrow memo pad thread; closed by default.

## Visual identity
Ledger paper. Pale mint `#eef5f0` page, ruled lines `#b9d0c2`, bottle-green ink `#14532d`, red ledger ink `#a4262c` for stops and negatives, a rotated rubber **INTERRUPTED** stamp on run #41 (stamp text may be capitals; it is the one exception), tabular mono numerals `ui-monospace, "SF Mono", Menlo, monospace`, headings in `Rockwell, "Roboto Slab", Charter, Georgia, serif`, body `"Gill Sans","Gill Sans MT",Calibri,Carlito,sans-serif`.

## Avoid
Not a timeline graphic and not a card list. Rows, running balances, the pinned ribbon and the sign-off line are the concept.
