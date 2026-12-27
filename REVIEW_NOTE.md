# Review note: begin a change sooner, verify less often what is already known

- **Branch:** `review/rockflow-performance-dec27`, from `00a20abbde09267069664699b89eb180b149e64f`.
- **Tested commit:** `d3f801223a0162843fd5b2dfe76f376d9a3e7ddd`, tree `b243894ec3a3b13a06fb69a082a5fcca6a1460fb`. The code is `f144fe669ea02779a5628af09a0496331903f484`; the
  tested commit adds only the offline helper made from it. The commit after it changes only documentation.
- It replaces `7ebe3bc`, which must not be used: Dot found two blockers in it, and the Stop races below.
- **Status: SUPERSEDED, do not use alone.** `ff57d86` after it fixes the lock described at the end of the reviews; the full tests were not repeated for it here.
  The one candidate to review is `review/rockflow-combined-dec27`, which contains this branch.
- Not merged, not deployed. Scripted model and fictional projects only. No live model, private runner or notebook host.
- The note for the release before this one is `REVIEW_NOTE.md` at `00a20ab`.

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1843 | 0 | 0 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 1667 | 0 | 176 |
| six `tests/browser_*.py` scripts in Chromium, one after a repeat (below) | Python 3.9.25, Git 2.25.1 | 11 | 0 | 0 |

No test is found twice any more. 175 of the skipped tests need Streamlit, 1 needs setuptools. The offline
smoke and its check exit 0. The two demos and the conversation replay exit 2, as on the base: they stop at an approval. `browser_continuity` failed in 2 of 7 runs on a busy machine and passed the others: a click on Details
is lost now and then. `00a20ab` fails at the same line, 1 run in 22. The page's code there is unchanged on this branch.

## Before and after, on one CPU and 2 GB of memory

The same tasks, scripted engineer and required tests on `00a20ab` and `bbd6f6a` (this version without the two model fixes), one after the other, with one CPU and a 2 GB memory limit for all processes
together (peak used: 84 MB): `python example/performance/benchmark.py --only B08,B09,B10,B11`. The suites sleep, so this shows what
is run and when, not how fast a machine is. Every change is judged by its committed code.

| Task | Setting | Seconds, all | Seconds until it is being written | Tests run | Correct |
| --- | --- | ---: | ---: | ---: | --- |
| B08 40-second suite, model answers in 10 s | none | 141.6 → 131.3 | 71 → 50 | 21 → 21 | yes → yes |
| B09 50-second suite, 25-second limit | `workers: 1` | 230.9 → 124.7 | never → 20 | 45 → 25 | **no** → yes |
| B10 two wrong attempts first | `workers: 1` | 165.4 → 124.4 | 41 → 20 | 41 → 33 | yes → yes |
| B11 a second change after Accept | `reuse_baseline: []` | 163.7 → 123.6 | 40 → 21 | 44 → 34 | yes → yes |

In B09 the old version is still blocked after eight Continues; the new one is done after four, so it does not finish unattended: the limit holds for each attempt. One test file that
alone takes longer than the limit still cannot finish. In B11 ten tests are answered from the kept result
of the accepted candidate; everything counted under "tests run" really ran. Quick tasks (B01, B04) send the same bytes and take about as long.

RockFlow's whole suite in one process on one CPU, side by side: 1,763 tests in 2,341 s before, 1,806 in 2,190 s after (on `2d3f9bd`, not repeated since), 218 and 201 MB. In both,
one test of a hang-up signal could not run because `nohup` blocks that signal; it passes in the table above. Before also failed the page-area test Dot reported.
By default the total gain is modest: without `workers` or `reuse_baseline` every required test still runs on both versions.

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

Rehearsed on fictional local work with edits in two of the changed files and a raised time limit: 134 targeted tests passed, the
patch gave exactly the tested tree, both settings were added and the raised limit stayed.

## Kept evidence: Dot's second finding

A kept result now names the key it was stored under and the time it was observed. To be used it must show exactly the tests this
run needs, each with an outcome a pass can have, and matching counts. Dot's case (an intact record of a narrower scope copied over
the full one) fails on the earlier code and runs the original again on this one. The same holds for single files and
for the results a run keeps for its own Continue. Records written by earlier versions are not used.

## Dot's findings on `7ebe3bc` and on Stop, all fixed

- **A damaged result kept for Continue was trusted.** Its digest showed only that it was whole. Every field a decision uses is now checked: tree, command,
  exit status, counts, and a result for every test. Any doubt runs the check again.
- **Five tests were found through two modules.** The import that caused it is gone.
- **A module loaded by a computed name could be missed by an area.** Such code now runs everything. A name in a plain list, as in the helper, is read.
- **A program missing on this machine counted as "unchanged".** It is now unknown, so nothing kept is used. The settings step says which it did not find.
- **Stop could leave a check running, or keep a place that blocks the other project.** Each program now has one owner thread that ends its whole group, on Stop
  and when RockFlow ends. A stop is a request that RockFlow meets at its next step, not an exception thrown into any line. Places of ended threads are
  taken back. See `stoppable`, `checkpoint`, `_Program` in `rockflow/core.py` and `rockflow/capacity.py`. This branch has no Stop button.
  The one on `review/rockflow-dashboard-dec27` calls `core.stoppable` in its `rockflow/workspace.py` and has this code merged in.

## A passing suite that prints

A test that prints into its own result line hid that result, and the change stopped with "original unittest inventory is incomplete". RockFlow's own runner now repeats such a run
once, in a fresh checkout with printed text kept apart and within the same time limit. The first run stays the evidence. The second supplies only results that were
hidden, and only when exit status, totals, every listed failure and every result both show are the same. A test that never reports still stops the run.
See `_hides_results` and `_filled` in `rockflow/engine.py`. Such a suite costs twice its time; `-b` in its command avoids that.

## Two small model fixes

- **HTTP 500 and 529 are now retried like 503**, within the same limits on tries and waiting (`TRANSIENT_STATUS`). `SUBPROCESS_RUNNER.md` said on purpose that 500 was not; the owner
  asked for this change, so please look at it. As with 503, only the causes listed there stop at once; a 500 that carries another code is sent again,
  once by default and twice at most.
- **The limit on tokens a minute counts what the model reports.** The report was looked up under a name it never has, so the estimate always stood.

## Findings of the independent reviews, all fixed

Reviewers without part in the code read each round. The last rounds, on `6156024` and `f144fe6`, found no blocker. On the way they found, among others:

- On Python 3.9 a prompt over 64 KB was cut off when the program read it late (a fault of the Stop fix). It is now a file on standard input.
- The repeated run could at first replace the first one although they differed. See above for the rule now.
- A data file (`.json`, `.patch`, `.css`) that names a changed module was followed to its readers only. A program that finds it by a
  pattern was missed and a wrong candidate became ready. Taken back: such a file runs everything, as on `00a20ab`.
- A result put together from kept files, or kept before a Continue, was dated anew. It now has the time of its oldest part, or is not kept.
- Failed files first refused a right correction when a suite in one process depends on order. It now asks how the
  complete check of this candidate runs, and only then applies.
- Two suites with workers gave each other one file at a time and could run out of time. Hence the 30 seconds and the credit.
- The page did not say that a task waits for another project's checks, and could lose its stage. The time line miscounted overlap.
- Docstrings, style comments, and code on a docstring's line count as references, as before. A damaged kept result runs the check.
- Dot, on Python 3.12 and 3.13: an interruption between two protected blocks kept the lock of the shared places, and another project then waited for ever.
  Each step now takes the lock inside the block that frees it (`_alone` in `rockflow/capacity.py`). `test_stopping.Places` interrupts every line and
  every instruction, about 1,500 points, leaves none out, keeps the interrupted thread alive meanwhile and has a limit on every wait.

## For the owner to judge

- **A suite can be longer than its time limit.** Every file passes within the limit on the identical tree, over several Continues.
  Nothing is skipped, but the limit no longer bounds the suite as a whole. Without `workers` nothing changes.
- Killing RockFlow outright (SIGKILL) can still leave a check running. A model call inside an adapter's own code is answered before a stop takes effect.
- Near its time limit, a suite that prints may have no time for its second run and stops as incomplete.
- Older, not from this branch: an error in `setUpClass` can balance one test whose result is hidden. The run counts as failed then.
- A result kept in a project's storage is protected against mix-ups, not against someone who can write there and recompute its digest.

## Not verified here

A live model (the prompt now arrives as a file on the Codex CLI's standard input), a notebook host, and a real suite of an hour. Try there: a two-file change with `workers: 1`; let the check run out of time, press
Continue, and see `files_kept` grow; Accept, then a second request, whose original should be answered from the first.
