# Orchard ledger

Weekly report for a small fictional orchard.

`python -m orchard.report data 14` prints the yield per tree for week 14: the
kilograms picked that week divided by the number of bearing trees.

- `data/trees.csv`: one row per tree: its id, block, the week it was planted and its status.
- `data/harvest.csv`: one row per picking: week, tree and kilograms.
- `NOTES.md`: the grower's field notes.
