# Review note: keep useful work, drop only the evidence that no longer counts

- **Branch:** `review/rockflow-reliability-dec24`, from `ea9f510aeb468baf17aaf1d52f3bbe403a516cfc`.
- **Tested code commit:** `1b1b87bf6a7decc410cf2fbbd4ed11c7bbfef923`, tree `899b49800e92bf7088df70b7e5116a22a8c22b5f`. 
- **Status of the tip: NOT READY.** `b6e8532` and `d1a93c9` came after the tested commit above, and their full test run has
  not finished. The results below are for the tested commit only.
- Not merged, not deployed. Scripted model and fictional projects only.
- Use: README, "Check the test command before relying on it" and "Get a candidate back".

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1541 | 0 | 0 |
| same, with `example/self_update/header.patch` applied | same | 1541 | 0 | 0 |
| same, without the patch | Python 3.13.18, Git 2.43.0, no Streamlit | 1375 | 0 | 166 |
| six `tests/browser_*.py` scripts in Chromium | Python 3.9.25, Git 2.25.1 | 10 | 0 | 0 |

165 of the skipped tests need Streamlit, 1 needs setuptools. The two demos, the conversation replay and the offline smoke
exit 2, 2, 2 and 1, as on the base. The smoke check exits 0.

`tests/test_reliability_regressions.py` uses only behavior both versions have: 4 of 4 fail on `ea9f510`, 4 of 4 pass here.

## 1. What a check collects (`7b0d9ec`)

- **Cause:** `unittest` does not enter a directory without `__init__.py`, so detection could propose a command that collects
  nothing and exits 0. That was found only after planning and implementing.
- **Now:** each run of a check has one named result. Detection chooses a start directory that reaches the tests. A request
  stops before any model call when its check collects none and another start directory really does. `regression_coverage`
  says what the results support; only a complete discovery supports a claim about the suite. `check` and Settings run the
  checks once on request.
- **Kept:** a zero-test or incomplete check still cannot make a candidate ready. Exit-status-only checks work as before.

## 2. Keeping a candidate (`4e55988`)

- **Cause:** until a candidate was ready, only its checkout's index named its files. Without the checkout Git could collect them.
- **Now:** each candidate is kept as `refs/rockflow/candidates/<run>` and as a digested binary patch. `candidate list`, `show`
  and `export` work after the checkout, the branch or the settings are gone. Continue uses the kept copy, on the current
  target if it moved.
- **Kept:** recovering applies nothing to the project and accepts nothing. A damaged patch is refused.

## 3. Changed settings (`91b1b4e`)

- **Cause:** any settings change refused the whole run, so the only way on was a new request and a new implementation.
- **Now:** `revalidate` makes a new run with the same source under the current settings and target. The report names which
  evidence no longer counts and why.
- **Kept:** no check result, review, proof, approval or preview is reused. The old run can never be accepted. A blocked
  candidate goes to its open findings first. A narrower read or write scope is enforced before anything starts.

## Found by a separate reviewing agent, fixed in `342c968`

Seven findings, each reproduced first. The serious one: revalidating could step over the reviewer's open question and have a
second review pass the same tree. `26d6d8d` fixes three further cases from the baseline notes.

## Findings of the independent review on `342c968`, fixed in `1b1b87b`

- A patch swapped together with its digest was exported as exact. The export is now written from the recorded tree only.
- `spec/testcounts.py` was not seen as a test, so a check that collected nothing could end ready as a first suite. Every
  other start directory and pattern that could collect tests is now run on the original first.
- Coverage could say "full" beside a mandatory check that failed. It now claims nothing.

## 4. Release separate from Accept (its own commit, after `740c3b7`)

- **Before:** accepting a change of RockFlow's own repository also published it.
- **Now:** Accept moves only the development branch. `release.publish` refuses without the approval of the exact step from the
  installed release to the new one, and that approval is good for one attempt. The browser rehearsal accepts, reloads, sees
  nothing change, and then releases.
- **Kept:** every check before the switch, the way back after a failed start, and the refusal of commits nobody accepted.
- **Migration:** an installed release from before this commit still publishes on Accept. The new rule applies once a release
  that contains it runs.

## Limits

- Evidence is dropped as a whole for a changed group of settings. Unaffected results are run again, not reused.
- "Full" means every file named like a test contributed a test that ran, not that every behavior is tested.
- A run stacked on an unaccepted candidate, a repair, a setup and one with a screenshot cannot be revalidated, only exported.
- Kept refs stay until someone deletes them, and `git push --mirror` would send them.
- Runs made before this branch can be recovered only while Git or their checkout still has the files.

## For the reviewer

1. Can `revalidate` carry anything that counts as an approval (`Engine._revalidation`, `Engine.revalidate`)?
2. Is stopping early right when a check collects nothing but another start directory does (`Engine._collected_none`)?
3. Can anything but `Workspace.publish` with a current approval change what the next start loads?
