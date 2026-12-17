# Review note: existing verification assets

For the reviewer of branch `review/rockflow-exact-candidate-diff`.

- Parent: `fa7864a1ce12c1857a3474ec0ef6e6e8a0d0a16c`.
- Latest fix: `00c5dde3edbcb28425b92c171b5065aeb17dda8e`, for Codex's remaining finding on `fa7864a`. Pushed and
  confirmed with `git ls-remote`.
- Earlier fix: `25a3f4fe70ac4dfbbec8190eb95583b0b3ffcfd2`, described from "Earlier fix" below.
- This note is the commit after the latest fix and changes nothing else.

## Codex's finding on `fa7864a`: a run blocked on an older build

**Problem.** `f616a23` stopped such a candidate with the message alone and recorded no `blocker`. Reopened on
`fa7864a`, `task_status` took its generic blocked branch, so:
- it offered Continue;
- it showed only the old one-line message.

The guidance appeared only after Continue had re-derived the stop.

**What changed.**
- `verification.assets_blocker` builds the blocker. The engine's stop and the reader below now share it.
- `verification.recorded_assets_blocker` recognizes the stop an earlier build recorded. It needs all of:
  - status `blocked`;
  - category `verification`;
  - that stop's exact message;
  - every file the message names among the last attempt's staged `paths`.

  It returns the same blocker. It reads the record and never rewrites it.
- `workspace.task_status` shows such a run exactly as a newly blocked one: the same detail and blocker, with
  `continuable: False`, so the dashboard hides Continue. The dashboard already shows the reason, "What you can do"
  and "Abandon this candidate".

**Unchanged:**
- The stored record and candidate.
- The exact patch, which can still be downloaded.
- Accept, which stays unavailable.
- Verification.

Opening the run makes no model call.

**Test.** `BlockedOnAnOlderBuild` in `tests/test_verification_assets.py`.
- It blocks a candidate with `f616a23`'s stop restored verbatim, then checks the record has that build's shape: the
  message alone, no `blocker`, and the staged checkpoint and paths.
- On reopening, it checks:
  - Continue is not offered and the blocker is `verification_assets_changed`;
  - the exact patch matches Git and includes `tests/test_board.py`;
  - Accept is unavailable and `accept` raises;
  - `run.json` is byte-identical and no model call was made.
- It then blocks a second candidate on the current build and checks both read the same: detail, blocker and Continue.

The test restores the old stop in-process, so it also runs from a clean export with no Git history. Separately, I
produced a blocked run with the real `f616a23` code from a `git archive` and opened it with this fix. It read the
same way: Continue hidden, the same blocker and detail, patch tree `f724aa6…` unchanged, Accept unavailable and
`run.json` byte-identical.

**Fail before, pass after.** On a `git archive` of `fa7864a`, the new test fails with
`('stopped', True) != ('stopped', False)`: Continue was offered. The other 11 tests in the file pass there. All 12 pass
on the fix.

**Checks run.**

| Run | Result |
| --- | --- |
| Full suite, Python 3.13.18 + Git 2.43.0 | 1168 OK, 158 skipped (no Streamlit in this interpreter) |
| Full suite, Python 3.9.25 + Streamlit 1.50.0 + Git 2.25.1, isolated `HOME` | 1168 OK, 2 skipped (no `wheel`) |
| `tests/test_verification_assets.py` on a `git archive` of `fa7864a` | 1 failure (the new test), 11 OK |

Every run exited 0. The demos (`rockflow demo`, `--weekly`, the conversation replay) exit 2 on `fa7864a` and on the
fix, and their output is identical once run IDs, paths and hashes are normalized.

**Limit.** A typed `continue` on such a run behaves as on `fa7864a`. It re-derives the same stop on the same tree and
records the blocker, with no model call.

## Earlier fix (`25a3f4f`)

### Problem

A candidate stopped with "Existing verification assets need project-owner reconciliation before this candidate can
be checked: tests/test_board.py", and nothing the owner could do resolved it.

- **The refusal came only after staging.** `verification.changed_baseline_assets` covers any changed existing file
  in discovery scope or under a `tests/` directory. The check that applies it (`Engine._advance`) runs on the staged
  candidate. Planning protects test files only when the check sets `protect_baseline_tests` or lists them in
  `protected_paths`. These checks do neither:
  - checks written by hand;
  - checks reused with `--checks-from` or "Reuse checks";
  - checks registered before `c3b74d9`, for test files added since.

  So the implementer could edit `tests/test_board.py`.
- **The stop was a dead end.**
  - It recorded no `blocker`, so Continue was offered. Continue repeated the same stop on the same staged tree,
    without a model call.
  - The implementer was never told.
  - The message named no owner action.
  - Reviews are read-only presets and can't change a test or the config.

### What changed (`rockflow/engine.py`)

1. **The asset list.** `Engine._advance` computes, from the base, the existing verification assets of each unittest
   discovery check. It uses the same predicate the late check uses.
2. **The edit-time refusal.** `Engine._refuse_asset_edits` runs before `git.edit` writes anything. An edit to one of
   those files is refused as a rejected edit, and the implementer is told, through `edit_error`, to do one of:
   - put new assertions in a new test module, requesting a replan if needed;
   - return a question that names an existing test asserting the behavior being changed.

   A plan may still name such a file. My first version refused the plan instead. The full suite caught that it broke
   revisions (`test_options_journey`): a revision builds on its own candidate, and option 2's targets include a test
   module the first layer created.
3. **The late stop's blocker.** `Engine._assets_changed` makes the staged-candidate stop, kept for candidates staged
   before this change, record a blocker:
   - `verification_assets_changed`, with `continuable: False`, the assets and the owner's action;
   - `task_status` no longer offers Continue;
   - the dashboard already shows the reason, "What you can do" and "Abandon this candidate".

   The UI probe's files branch uses the same blocker.

**Unchanged:**
- Generated checks keep their plan-time refusal and wording.
- The pinned-expectation route.
- Probe protection.
- The staged-candidate check itself.

Nothing is edited, deleted or skipped, and a fixture is never evidence. Studio and Preview are not touched.

### Tests (`tests/test_verification_assets.py`, 11 tests)

Uses the board and Streamlit stand-in of `test_layout_and_additive`, with a hand-written discovery check unless noted.

| Case | Test | On `f616a23` | On the fix |
| --- | --- | --- | --- |
| No tests, no checks | A new test module is written; nothing refused; not evidence, Accept withheld | pass | pass |
| Existing unit tests | An edit to `tests/test_board.py` is refused before it is written | **fail** (late stop after 1 call) | pass |
| | The implementer is told, adds a new module instead; existing test unchanged and run on both; accepted | **fail** (blocked) | pass |
| | Generated check keeps its plan refusal and wording | pass | pass |
| Probe with fixtures | An edit to `tests/fixtures/board_tasks.json` is refused before it is written | **fail** | pass |
| | A plan that edits the probe keeps the probe check's refusal | pass | pass |
| | A source-only move is verified by the probe, accepted; the fixture is never evidence | pass | pass |
| Incompatible test | An edit that skips the test pinning Export below the table is refused | **fail** | pass |
| | A move that breaks that test is never acceptable; the test is not in the patch | pass | pass |
| Incomplete setup | A probe without `ui_probe` never runs for the request or counts | pass | pass |
| Staged before this change | Blocked with `verification_assets_changed`, not continuable; a typed continue makes no model call; abandon works | **error** (`KeyError: 'blocker'`) | pass |

I copied the final test file onto a `git archive` of `f616a23`: 4 failures and 1 error there, all 11 pass on the fix.

### Checks run

| Run | Result |
| --- | --- |
| Full suite, Python 3.13.18 + Git 2.43.0 | 1167 OK, 158 skipped (no Streamlit in this interpreter) |
| Full suite, Python 3.9.25 + Streamlit 1.50.0 + Git 2.25.1, isolated `HOME` | 1167 OK, 2 skipped (no `wheel`) |
| `tests/test_verification_assets.py` on a `git archive` of `f616a23` | 4 failures, 1 error (expected) |

Git 2.25.1 is Ubuntu 20.04's `git_2.25.1-1ubuntu3` package, unpacked outside the repository and put first on `PATH`.
Every run exited 0.

**Demos.** `python -m rockflow demo`, `--weekly` and `python -m example.conversations.demo` each exit 2 on both the
parent and the fix, as before. Once run IDs, paths and hashes are normalized, all three are identical.

**Not run:** live TST, the Studio integration and a real browser probe.

### Limits

- **The planner isn't told up front.** A plan naming an asset is accepted, and the refusal comes at the first edit
  to it. If the implementer repeats that edit, the run stops as `unchanged_failure`, with nothing written to the
  asset. That stop's Continue asks the implementer again.
- **A revision can't edit a test module that an earlier unaccepted layer of the same candidate created.** This was
  already true: the late check stopped it. It is now refused at the edit, with feedback.
- **An existing test that asserts what the request changes** still ends in a blocked run that can't be accepted. The
  owner reconciles that test in their own workflow. The stop doesn't yet name it as the reason.

### Live validation still needed

1. **Project 1 (hand-written discovery check), unchanged:** "Move Export above the task table in render_board."
   - The implementer is refused if it edits `tests/test_board.py`, and adds a new test module instead.
   - If `tests/test_board.py` asserts the old order, the run is blocked, can't be accepted, and the test file is
     unchanged.
2. **A candidate staged before this change and stopped with the old message:**
   - Details shows "What you can do" and "Abandon this candidate";
   - there is no Continue button.
3. **Project 2 (registered Playwright probe):** a source-only move is still verified and reaches Accept.
