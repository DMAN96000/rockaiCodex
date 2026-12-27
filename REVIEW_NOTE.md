# Review note: begin a change sooner, verify less often what is already known

- **Branch:** `review/rockflow-performance-dec27`, from `00a20abbde09267069664699b89eb180b149e64f`.
- **Code commit:** `2d3f9bdca5df0510720b580d7910918633c786c8`, tree `e03103281e3727a8c93587302b4571a4dcf9d242`.
- **Status: RUNS STILL GOING.** The code is ready to read. Rows marked "running" below are not results yet.
- Not merged, not deployed. Scripted model and fictional projects only. No live model, private runner or notebook host.
- The note for the release before this one is `REVIEW_NOTE.md` at `00a20ab`.

## Tests on the code commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1806 | 0 | 0 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | running | | |
| the whole suite in one process on one CPU, before and after | Python 3.9.25, Git 2.25.1 | running | | |

<!-- benchmarks -->

## What was slow, and what changed

1. **A small change waited for the whole original suite before anything was written.** The change is now written while a long
   original suite still runs (RockFlow's own runner; the first 20 seconds are still waited for). Its result is complete before
   anything of the candidate runs, is offered for approval or is reviewed. A failing or incomplete original stops the run as
   before. See `_observe_original`, `_join_original`, `_require_original` in `rockflow/engine.py`.
2. **A suite that ran out of time started over with every Continue, so it could never finish.** With `workers` (1 is enough) each
   test file that finished and passed is kept in the run, and Continue runs only the others.
3. **The next request ran the original again although it was the candidate just accepted.** Where the owner allows
   `reuse_baseline`, a candidate's complete passing suite is kept. The accepted tree is the next original.
4. **A correction ran the whole suite to be told the same failure.** Where a suite runs file by file and took over 30 seconds,
   the files that failed run first. While one fails, that is the answer; when they pass, the complete check runs and alone decides.
5. **False dependencies.** A comment line in a Python file no longer counts as a reference. RockFlow's own area for the page lists
   the offline helper, whose list of test names Dot found to widen a style change to all 77 modules. Everything else in doubt still runs everything.
6. **Two projects.** A long check that runs file by file gives its place to another project's check after 30 seconds. The wait, and
   workers left idle for it, do not count against its limit.
7. **Record keeping.** `run.json` was written and synced twice for every Git command. It is now written when it changes.
8. **Where the time went:** one line in Details and Copy all, for example `Time: 17m 3s in all | planning 1m 0s | writing 2m 0s | ...`.
9. **Context:** the implementer no longer gets the printed list of passing tests.

Core modules of RockFlow itself are reached by most of its test files through real imports, so areas cannot make a change of
those small. For such a project the gains come from 1 to 4 and 7.

**Without any setting:** 1, 7, 8, 9. **With `workers`** (1 on one CPU), or while an area runs: 2, 4, 6. **With areas** (`focused`): 5. **With `reuse_baseline`:** 3, and an unchanged
original that passed within 24 hours.

## Trying it on a local checkout

For a checkout that already holds the release before this one (`d821c53`) and local edits. Two files, no network:

1. `python -B rockflow_offline_integration.py --repo CHECKOUT --expected-local-sha COMMIT --config PROJECT_JSON` tries this code on a
   disposable copy and checks it there. A clash stops it with every file named; nothing local is replaced. After success, look at
   `tested-integration.patch` in the folder it names. It applies to that commit with `git apply --index`.
2. `python -B rockflow_speed_settings.py --repo CHECKOUT --config PROJECT_JSON` shows what it would add: `workers: 1` and
   `reuse_baseline: ["git"]`. `--uses` names other programs the tests run. With `--write` it keeps the old file beside the new one,
   and saves only if the checkout's own rules accept it and no other setting changes, time limits included. Do it while no change is in progress.

Rehearsed on fictional local work with edits in two of the changed files and a raised time limit: 60 targeted tests passed, the
patch gave exactly the tested tree, both settings were added and the raised limit stayed. These two files and their tests
came after the code commit and are not part of its table: `test_offline_integration` and `test_speed_settings`, 27 passed.

## Kept evidence: Dot's second finding

A kept result now names the key it was stored under and the time it was observed. To be used it must show exactly the tests this
run needs, each with an outcome a pass can have, and matching counts. Dot's case (an intact record of a narrower scope copied over
the full one) fails on the earlier code and runs the original again on this one. The same holds for single files and
for the results a run keeps for its own Continue. Records written by earlier versions are not used.

## Findings of the independent reviews, all fixed

Three reviewers without part in the code, two on `6b35b79` and one on the fixes (local commits, now squashed):

- A data file (`.json`, `.patch`, `.css`) that names a changed module was followed to its readers only. A program that finds it by a
  pattern was missed and a wrong candidate became ready. Taken back: such a file runs everything, as on `00a20ab`.
- A result put together from kept files, or kept before a Continue, was dated anew. It now has the time of its oldest part, or is not kept.
- Failed files first refused a right correction when a suite in one process depends on order. It now needs `workers`.
- Two suites with workers gave each other one file at a time and could run out of time. Hence the 30 seconds and the credit.
- The page did not say that a task waits for another project's checks, and could lose its stage. The time line miscounted overlap.
- Docstrings, style comments, and code on a docstring's line count as references, as before. A damaged kept result runs the check.

## For the owner to judge

- **A suite can be longer than its time limit.** Every file passes within the limit on the identical tree, over several Continues.
  Nothing is skipped, but the limit no longer bounds the suite as a whole. Without `workers` nothing changes.
- A result kept in a project's storage is protected against mix-ups, not against someone who can write there and recompute its digest.

## Not verified here

A live model, a notebook host, and a real suite of an hour. Try there: a two-file change with `workers: 1`; let the check run out of time, press
Continue, and see `files_kept` grow; Accept, then a second request, whose original should be answered from the first.
