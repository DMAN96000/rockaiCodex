# Review note: project tests that change with the behavior they assert

- **Branch:** `review/rockflow-regression-evolution-dec24`, from `6077be4748df4e63b3ec7446bceb4a359df22765`.
- **Tested code commit:** `a789f17f3743f6bed24ae62b39b5735e0ec8b12d`. Later commits change only this file and
  `VERIFICATION.md`.
- **Status: ready for the final check.** The external review gave a conditional GO for a bounded pilot in a disposable
  Studio checkout, on the condition of the full run below. That is not approval for a daily checkout. Not merged, not
  deployed. Scripted models and fictional projects only.

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1359 | 0 | 0 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 1201 | 0 | 158 |

The two demos, the conversation replay and the offline smoke exit 2, 2, 2 and 1, as on the baseline: they stop at an
approval or for a missing comparison. The smoke prerequisite check exits 0. Details: top of `VERIFICATION.md`.

## What it does

An owner may list existing test modules in a check's `project_tests`. A request that changes the behavior such a test
asserts can then change the test too, with proof on both versions. Rules and limits:
[INTEGRATION.md](INTEGRATION.md#letting-a-change-revise-the-projects-own-tests). Code: `rockflow/evolution.py`.

- **Opt-in on purpose.** `register` puts every existing test in the generated check's own protections, so the
  configuration alone cannot tell a project's test from an independent one. Only the owner can. No existing test
  expectation was altered; `GeneratedCheck.test_the_generated_check_keeps_its_own_refusal` is unchanged and passes.
- **Stays closed:** hidden checks, generated-check assets, harnesses, probes, fixtures, helpers, check commands, local
  reference inputs, and any test another check protects, may run or loads. Refused while planning.
- **Edits** are read from exact Git trees and refused before a check runs. One exception: a rename or new test that
  would hide another test is refused right after the original's results are known.
- **Unchanged:** the exact-tree approval, the independent review (now with one finding per changed or new test) and the human
  Accept. No additional approval.

## Findings of the external review (issue 1)

All were reproduced by a failing test here before the fix, and the external review reports all five as fixed.

| Found on | Finding | Now |
| --- | --- | --- |
| `d261ddd` | Two checks that run different tests blocked a legitimate change | Each check answers for the tests it collects |
| `d261ddd` | Retiring a test dropped what its setup asserted, unseen | A test that runs with setup, teardown or inherited code is not retired |
| `d261ddd` | A new test module was not run in full on the original, nor reviewed test by test | It is both |
| `d92d601` | Setup that asserts for one test name only | Same rule as the second row, whatever other tests stay |
| `d92d601` | A test assigned from outside ran without being reviewed | The candidate's tests must be the original's with exactly the changes shown for review |

The import steps below were corrected too, and rehearsed on a throwaway clone with staged, unstaged, binary and
untracked changes, Git 2.25.1.

## Open gates

1. Nothing ran against a live model, a private runner or a named endpoint.
2. Left to the reviewer's judgment: a call in an added test that changes state through the program; a new test module that
   replaces a test of another module, swaps its own through a decorator, or overrides an assertion method. The original
   tests are also run on the candidate without the new modules.
3. Not supported, refused: expectations in tables or loops, a value that becomes an exception, retiring a name that is
   imported with `from module import name`, new imports in an existing module, a new module that needs a new helper file,
   and runners other than `unittest` discovery. A test module with CRLF line endings stops at Git's whitespace check, as
   on the baseline.
4. An option whose target is a declared test was taken from selection to Accept by a reviewer, not by a test here.

## Importing it into an isolated Studio checkout

Do not run this in the daily checkout. Nothing here changes it.

1. In the daily checkout, record what is there. This changes nothing in it:

   ```
   mkdir ../studio-backup
   git status --porcelain=v1 -uall > ../studio-backup/status.txt
   git diff --cached --binary > ../studio-backup/staged.patch
   git diff --binary > ../studio-backup/unstaged.patch
   git diff HEAD --binary > ../studio-backup/all-tracked.patch
   git ls-files --others --exclude-standard > ../studio-backup/untracked.txt
   ```

   Untracked files are only listed: copy the ones you need.
2. `git merge-base --is-ancestor 6077be4748df4e63b3ec7446bceb4a359df22765 HEAD`. If that fails, stop: the baseline has to be
   imported first.
3. Fetch and work in a separate worktree. The daily files stay as they are; its repository gains a branch:

   ```
   git fetch <this repository> review/rockflow-regression-evolution-dec24
   git worktree add ../studio-evolution -b try/regression-evolution HEAD
   cd ../studio-evolution
   git cherry-pick 6077be4748df4e63b3ec7446bceb4a359df22765..a789f17f3743f6bed24ae62b39b5735e0ec8b12d
   git apply --3way ../studio-backup/all-tracked.patch
   ```

4. If the cherry-pick or the patch conflicts, resolve it there or remove the worktree. Never in the daily files. An
   overlap is most likely in `engine.py`.
5. Run the suite there. Give it copies of the project and settings, not the daily ones.
6. Finish or abandon waiting runs before changing a check: the changed configuration ends their evidence.

## Checks that need the private environment

1. The runner returns complete verbose `unittest` output and maps traceback paths to the checked tree. Without both,
   every changed test ends as unverified.
2. Its time limits allow up to `2n + 3` more suite runs, `n` being the most revised assertions in one test.
3. The reviewer model behind the named endpoint returns `test_findings`, one row per changed or new test.
4. **The original blocked request.** First repeat it unchanged: it must still stop while planning. Then add the test
   file to that check's `project_tests` and repeat it. Expect the plan to list the test, the question to show the old
   and new assertion, one "Run reviewed tests" approval, four-way evidence, and the ordinary Accept.
5. In the same project, ask for a change that also edits a fixture or a hidden check. It must be refused.
