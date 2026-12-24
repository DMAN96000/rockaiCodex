# Review note: project tests that change with the behavior they assert

- **Branch:** `review/rockflow-regression-evolution-dec24`, from `6077be4748df4e63b3ec7446bceb4a359df22765`.
- **Code commit under test:** `d261ddd8d554acbb8e2430a39678c3dc5c2064cf`. The commit that adds this note changes only this file.
- **Status: NOT READY. The full test run on that commit is in progress.** Not merged, not deployed. No live model used.

## What it does

An owner may list existing test modules in a check's `project_tests`. A request that changes the behavior such a test
asserts can then change the test too, with proof on both versions. Without that setting nothing opens. Rules and
limits: [INTEGRATION.md](INTEGRATION.md#letting-a-change-revise-the-projects-own-tests). Code: `rockflow/evolution.py`.

## Where the boundaries are

- **Stays closed:** hidden checks, generated-check assets, harnesses, probes, fixtures, helpers, check commands, local
  reference inputs, and any test another check protects, may run or loads. Refused while planning.
- **Edits:** read from exact Git trees and refused before a check runs, except a rename that hides another test, which
  needs the original's results and is refused right after them.
- **Unchanged:** the exact-tree approval, the independent review (now also one finding per changed test) and the human
  Accept. There is no additional approval.

## Independent review

Three reviewers that wrote none of the code made five passes. Their blocking findings were reproduced by tests and
fixed. The last pass found nothing blocking; `d261ddd` fixes its three smaller findings and has not been reviewed.
