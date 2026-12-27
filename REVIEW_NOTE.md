# Review note: one combined release

- **Branch:** `review/rockflow-combined-dec27`, from `00a20abbde09267069664699b89eb180b149e64f`. The one candidate to review.
- **Tested commit:** `22d1ad36b85cf10d2b3cafbbd6ecaa7e5db2bfaf`, tree `cc5282c6c2d7d1d657916aa61910e53685fed584`. The code is `2ef675d35cae8e98ba26292a865e4622a64c9d1b`; the tested commit adds only the offline helper made from it.
  Later commits change only documentation.
- **Status: READY FOR INDEPENDENT REVIEW.** Not merged, not deployed. Scripted model and fictional projects only. No live model, private
  runner or notebook host.

## What is in it

| Part | From | Its own note |
| --- | --- | --- |
| Begin a change sooner, verify less often what is already known, two projects at once, model retries and token counts | `review/rockflow-performance-dec27` | [design/review-performance.md](design/review-performance.md) |
| The project board, one dashboard for each project, what came of the work, Stop | `review/rockflow-dashboard-dec27` | [design/review-dashboard.md](design/review-dashboard.md) |
| Removing a feature with its tests, a project's own new test as proof of a fix | `review/rockflow-test-handling-dec27` | [design/review-test-handling.md](design/review-test-handling.md) |

The part notes keep the results of their own versions. For this version only the results below count. Do not use the part branches alone.

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1966 | 0 | 0 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 1772 | 0 | 194 |
| seven `tests/browser_*.py` scripts in Chromium | Python 3.9.25, Git 2.25.1 | 14 | 0 | 0 |
| `test_stopping` | Python 3.11 and 3.12 | 15 each | 0 | 0 |

All from fresh clones of the tested commit. The skipped tests on 3.13 need Streamlit or setuptools. The offline smoke and its check exit 0.
The two demos and the conversation replay exit 2, as on the base: they stop at an approval.

One CPU and 2 GB for all processes, `python example/performance/benchmark.py --only B08,B09,B10,B11`, seconds in all, `00a20ab` (measured
earlier the same day) → this version: 40-second suite 141.6 → 131.2; suite longer than its limit 230.9 (blocked) → 124.3 (correct, four
Continues); two wrong attempts first 165.4 → 124.1; second change after Accept 163.7 → 123.4. The last three need the settings `workers`
or `reuse_baseline`; without them the gain is modest. The suites sleep, so this shows what is run and when, not how fast a machine is.

## The two points left open on issue 1

1. **The offline helper** `rockflow_offline_integration.py` is built from the final code of this branch, dashboard files included. Its 67
   files equal the code commit in content and mode; the review notes, the verification record, the helper and its test are left out on
   purpose. Rehearsed on fictional local work with edits in two files: 183 targeted tests passed with none skipped, and the patch gave
   exactly the tested tree. Only the two locally edited files then differ from this branch.
2. **The test that hung on Python 3.12 and 3.13** (`test_stopping.Places`). The lock of the shared places is now freed however a step is
   interrupted (`_alone` in `rockflow/capacity.py`). The test interrupts every line and every bytecode step, with bounded waits, and
   nothing is skipped. It passes on 3.9, 3.11, 3.12 and 3.13.

## Please look at these

- **A project's own new test can now prove a fix.** This widens what counts as evidence. The session that built it records the owner's
  approval of 27 December 2026. This session did not see that approval itself; please have the owner confirm it before a merge. It counts only when it is in
  a new test file, fails at its own assertion on the original, passes on the exact candidate, and the independent review confirms it.
- **Protected tests can be removed with the feature they describe**, after one yes of the owner to exactly those tests. RockFlow writes
  that edit, never the implementer.
- **Stop** in the dashboard is new behavior; see the dashboard note.
- **HTTP 500 and 529** are retried like 503, and the tokens a model reports count against the minute's limit.

## Found and fixed while combining

A reviewer without part in the code checked the combined version four times. Each fix below has a test that failed before it. The last
round, on the code commit, found no blocker and one leftover (see Limits).

| Finding | Now |
| --- | --- |
| Removing a function counted as "only a removal" also when a caller was left broken: its `return` gone, or a value still read. No test of that caller, no alarm | Only a statement about nothing else may go with it (`left_out` and `alone` in `rockflow/evolution.py`, a list of what is allowed). A `return`, a value still read, a conversion or default around the call, other data in the same line, or a call of other code of the program stops it before the owner is asked |
| A check of code that stays could go with a removed test: through an assertion method of the project's own, an import named like a Python builtin, or a second name for a list | Each is recognized. RockFlow names the test and asks nothing |
| A new test that hides an error (`except`, `suppress`, `hasattr`, `dir`, `vars`, `getattr` with a default) could look like a failed assertion | It does not count as proof |
| A test of the removed code in a file outside the owner's focused area stopped the change by mistake | The original is measured again for what the change really needs |
| An interruption could mark a running thread as ended on Python 3.9, and its next check failed | A thread never takes back its own place |
| One test was found through two files, so RockFlow's own tests could not run file by file | Found once |

## Tried and left out: four guidance texts

`find-the-cause`, `plan-a-feature`, `usefulness-review` and `explain-it`. A model chose the right text 20 times out of 20, but in a blind
comparison of eight pairs the answers without a text were judged better six times, always slightly. They are on
`review/rockflow-skills-dec27` with the trial, not here. A guide for checking data and assumptions was not tried either; `methodology-review`
covers part of that.

## Limits

- **Known leftover:** `out.extend(label(t) for t in ts)` may leave with `label` although `out` is still used, so a caller without tests
  could return an empty list. The same loop written with `append` is refused. The owner and the reviewer see the dropped line.
- Removing a feature is careful to a fault: a caller that needs something in the place of what is removed must be changed first, in its own request. A line to a logger the module keeps in a variable, or into `row["label"]`, is refused too, although it would be harmless.
- Nothing here ran with a live model, a private runner or a notebook host. `browser_continuity` loses a click now and then on a busy machine, as before.
- The limits of each part are in its note.
