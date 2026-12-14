# Independent review: block Accept while a required UI observation is skipped

| | |
|---|---|
| Code under review | `7b921132a2f7423768bf4593c1078ce9fed63bff` "Block Accept while a required UI observation is skipped" |
| Compared with | `960e52f2cefca79fcf2c1d3006962896f36d4337` |
| Verification record read | `4b31c746d2ec75a253bb82cec71c10e288b79ea4` (changes only VERIFICATION.md, so its code is identical to `7b92113`) |
| Reviewer | Claude (Claude Code). This is a report only; no code was changed. |
| Date | 2026-12-14 |

**Disclosure.** I wrote the milestone commits up to `960e52f`, including the
milestone-4 rule that this fix reverses: a skipped declared UI check used to reach
Accept with the status `manual_preview`. To limit that bias, three separate reviewer
agents checked the change. Each got the diff and the requirement, not my
conclusions, and each finding went to a separate verifier told to refute it. I then
reran the key checks myself.

## Verdict: NO-GO for the disposable Studio pilot, for now

The fix works for the cases it covers, and it should be kept. When a skipped UI
check is recorded with the outcome `skipped`, the engine and the dashboard both keep
the manual Preview checklist visible and block Accept. That still holds when other
evidence passes, when a revision inherits the check, when a record was written by
`960e52f`, and on every accept route. The target never moved. A valid observed UI
result still reaches normal Accept, and approving a protected expectation is still
separate from the final Accept. Nothing regressed.

The gate still has a gap, though. A declared UI check that was skipped on the
candidate can be recorded as `unobserved` instead of `skipped`. Three ordinary
routes do this (Finding 1). When it happens, no checklist is listed, Accept is
offered, and accepting moves `main` to a commit whose UI test still skips. This gap
also exists on `960e52f`, so it is not a regression. But it breaks the requirement
under review, the promise in the approval question, and the new INTEGRATION.md text.
A Studio pilot without a UI driver skips every declared UI check, so the pilot
would be testing a gate with a known, reproducible gap.

**What turns this into GO:**
1. Fix Finding 1. Add regression tests for routes A, B and C with feature and
   refactor wording, plus one revision.
2. When a candidate is blocked this way, tell the operator the safe way forward
   (Finding 2).
3. Mark the milestone-4 lines in VERIFICATION.md as superseded (low note 2).
4. Rerun the focused checks below on Python 3.9 with Git 2.25.1.

**If the owner pilots before the fix,** Accept still needs an explicit decision and
the target is disposable. The operator should decline any candidate that declared a
UI check but shows neither a manual Preview checklist nor an observed result.

## What the change does

- `rockflow/engine.py`, in `_acceptance_report` after `_check_proof_policy`: a new
  `manual_preview` blocker. It fires when `state.manual_preview.status` is `needed`,
  when the proof status is `manual_preview`, or when any UI observation has the
  outcome `skipped`. `accept()` uses the same report, so every accept route gets
  the blocker.
- `rockflow/workspace.py`: `task_status` checks manual Preview before eligibility
  and reports the run as `ready`, blocked.
- `rockflow/dashboard/app.py`: Decision shows the checklist when the run is not
  eligible. A new caption says a manual check cannot be recorded as proof or enable
  Accept.
- `INTEGRATION.md`: adds the new blocker code and rule.
- `tests/test_ui_observations.py`: adds an `assert_accept_blocked` helper (the
  report is not eligible, has no preview id, `ws.accept` is refused, no acceptance
  is recorded, and the target head and files are unchanged). It also updates three
  engine tests and splits the dashboard test into a blocked case and an accepted case.

## Findings

### Finding 1. High, confirmed, pre-existing: a skipped declared UI check recorded as `unobserved` reaches Accept

**Scenario.** The request is worded as a feature or a refactor, so there is no
fail-before requirement. The candidate adds a declared UI test (its module sets
`ROCKFLOW_UI_OBSERVATIONS`), and that test skips because the UI driver is not
installed. The candidate then takes one of three routes:

- **A.** The declared fixture is not in the candidate. For example, the test
  declares `tests/fixtures/garden.json` and that file does not exist.
- **B.** The candidate also adds any other non-module file under `tests/`, such as
  `tests/fixtures/notes.json`. The test support then differs between original and
  candidate, so no paired run is made.
- **C.** The candidate edits its declared project fixture outside `tests/`, so the
  fixture's origin is `changed`.

**What happens on `7b92113`:**
1. The suite passes, because the declared skip is excused through the attempt's
   `ui_not_automated` (`engine.py:2404-2410`).
2. The observation outcome is `unobserved`, not `skipped`:
   - `ui_observations._outcome` checks the fixture origin (line 257) before the skip
     (line 263);
   - `assess()` gives an unpaired row `not_reported` and `unobserved` (lines
     315-323).
3. `apply()` lists a manual Preview checklist only for outcome `skipped` (lines
   388-392), so the run has no `manual_preview`.
4. The proof is `not_demonstrated`/`ui_unobserved`, which does not stop a feature
   or a refactor.
5. The gate at `engine.py:1339-1345` looks only at `manual_preview`, proof status
   `manual_preview` or outcome `skipped`. So the report is eligible with a preview
   id, and `ws.accept` fast-forwards `main`.

The accepted UI test still skips on `main`. A docstring revision of route B is
eligible and accepted too.

**Controls from the same script:**
- With the valid fixture, the outcome is `skipped` and Accept is blocked.
- The same skipped test without the declaration is refused ("Newly collected tests
  did not pass"). So the declaration earns the skip excuse without the manual
  Preview obligation.
- Bug-fix wording with a missing fixture is blocked ("Fix unverified"). The gap is
  limited to feature and refactor wording.

**Why it matters.** Before approval, the operator was told: "If it cannot run here
it is listed for a manual Preview check". In these routes nothing is listed and
Accept is offered. INTEGRATION.md at `7b92113` says a skipped UI check gets the
`manual_preview` blocker and that any other newly added skipped test is refused.
Neither holds on these routes. Whether a candidate takes route A, B or C depends only
on which files the model writes; adding a fixture file under `tests/` is common.

**Not a regression.** `960e52f` behaves the same, and there the valid-fixture
control was accepted too.

**Suggested direction.** Decide the obligation from what the run reported, not only
from the row's outcome:
- Treat a declared UI check as owed whenever the verified attempt's
  `ui_not_automated` names it, or either side's status starts with `skipped`,
  whatever the fixture or pairing outcome.
- Record it in `state["manual_preview"]`, so that `_owed_manual_preview` carries it
  into revisions.
- Alternatively, refuse a candidate whose declared fixture is missing or changed.

Gating only on the latest attempt's `ui_not_automated` would miss the revision case.

**Reproduction.** The script in Appendix A, run on Python 3.13 and on Python 3.9 +
Git 2.25.1. I reran it myself on `7b92113`, with the same result.

### Finding 2. Medium, confirmed, not a safety issue: a blocked candidate has no way forward, and the message suggests one

The blocker says "Run the check where it can observe the displayed result."
`task_status` says "Accept is blocked until the required UI check runs and verifies
the result." Neither can happen within this candidate or its revisions:

- `retry` refuses ("Retry is available for blocked or interrupted runs").
  `resume_blocked` refuses ("This run has no staged candidate to continue in place.
  Use retry."). Meanwhile `recovery_mode` returns `retry` for this run.
- A revision's base is the first candidate's commit:
  - A revision that edits the skipped test is refused at planning ("Existing
    regression files are protected by check policy…").
  - A revision that adds a new, running UI module compares against a base that
    already has the fix. Its outcome is `unchanged`, so the inherited check stays
    owed.
- With a stand-in UI driver on `PATH`, so that the check really runs:
  - the first candidate stays blocked;
  - a docstring revision whose suite runs the UI test (2 passed, 0 skipped) is
    still blocked by the inherited check.
- Only a fresh request from `main`, where the check can run, clears the block. This
  was shown end to end: demonstrated, eligible, accepted. Nothing tells the operator
  this.
- A ready candidate built under `960e52f` was eligible then and is refused now. That
  tightening is intended; only the guidance is missing.

The target stayed unchanged throughout. In a pilot without the UI driver, every
candidate with a declared UI check ends here.

**Suggested direction.** Say in the blocker and in `task_status` that this candidate
and its revisions cannot clear the check. Say that the safe way forward is to decline
it and ask again as a new request where the UI check can run. Optionally offer that
as the recovery action, the way `recheck_request` is offered for `outdated_proof`.

### Low notes

1. **Conversation status with more than one blocker.** When the target also moved,
   or the proof is outdated, the conversation shows only the manual Preview
   sentence. The "Recheck original request" button that `960e52f` showed for
   `outdated_proof` is gone. Decision still lists every blocker, Accept is blocked
   and the target does not move.
   - The dashboard reviewer rated this medium. Its verifier refuted it to low:
     - the manual blocker is decisive, because a fresh request on the moved `main`
       in the same environment is blocked again;
     - an outdated proof beside a skipped check needs a hand-edited record;
     - the lost button only queued what retyping the request does.
   - Suggestion: keep `recheck_request` for `outdated_proof` in the manual Preview
     branch of `task_status`.
2. **Superseded lines in VERIFICATION.md at `4b31c74`.** Two milestone-4 lines carry
   no superseded marker: the row at line 50 ("mandatory checks, the independent
   review and Accept still apply") and the "Changed rule, for the owner to confirm"
   bullet at line 77 ("the candidate reaches Accept with the status
   `manual_preview`"). The new section at the top says it supersedes them, but a
   reader who lands on milestone 4 sees the old rule.
3. **Header and Proof labels.**
   - The header for a blocked ready run still says "Candidate ready" with an orange
     dot. This is existing behavior; target-moved runs did the same.
   - For a skipped check beside passing requested examples, the conversation's
     Proof line is a blue "Requested examples observed" next to the blocked caption.
4. **Skipped on the original only.** This is blocked with a checklist, even though
   the candidate's own run displayed the expected result. It matches the stated rule
   but may surprise operators.
5. **Coverage gaps.** The commit's tests cover only rows with the outcome `skipped`.
   No test covers:
   - a skip whose fixture is missing or changed, or whose run was unpaired
     (Finding 1);
   - a revision of such a run;
   - manual Preview combined with a moved target or an outdated proof;
   - forcing the Accept dialog open through session state.
6. **Accept without a preview id.** The engine and the Workspace API still accept
   with the exact commit and no preview id when the report is eligible. The CLI uses
   this. It is pre-existing and the same on `960e52f`. Every blocker, `manual_preview`
   included, is re-evaluated under the run lock, so it does not bypass this gate.
   Only the dashboard always requires a preview id.
7. **Toolchain of the record.** The `4b31c74` record ran only on Python 3.12.14 with
   Git 2.56.1, and says so. The seven tests it lists pass on Python 3.9.25 with Git
   2.25.1 (see Tests run).
8. **INTEGRATION.md blocker list.** It still omits `previously_accepted` and
   `outdated_proof`. This is pre-existing.

## Confirmed behavior

| Requirement | Result |
|---|---|
| A skipped required UI observation keeps the checklist visible and blocks Accept in the engine | **Yes, when the outcome is `skipped`** (feature, bug-fix and refactor wording); **no** on the Finding 1 routes. The acceptance status is not eligible, its state is `manual_preview`, and there is no preview id. These are all refused: `ws.accept(commit)`; `Engine.accept(run, commit)`; `Engine.accept(run)` (preview); `ws.accept` with an all-zero preview id; and `ws.accept` with a preview id computed from the engine's own digest. The CLI commands `python -m rockflow --config <cfg> --session <session> accept` and `accept --commit <sha>` exit 1 with "Stopped: Accept is blocked because a required UI check was skipped…". |
| The same, in the dashboard (Streamlit AppTest) | **Yes** for a new skipped check, a skipped check beside passing examples, and a revision. The conversation shows "Why it cannot be accepted" and no "Review and accept…". Decision shows the warning, the heading "Manual Preview check needed · not automated proof", all three steps and the new caption. Proof shows the checklist and nothing that reads as observed. Forcing the dialog open through session state, with or without a forged accept binding, renders "Complete acceptance preview unavailable…" with only "Refresh preview" and no confirm button. |
| The block holds when another example passes | **Yes.** Blocked in all these cases: a skipped check beside passing requested examples; one check demonstrated and one skipped (bug-fix and feature wording); skipped on the candidate only; skipped on the original only; unusable paired runs plus a skip. |
| The block holds when a revision inherits the skipped check | **Yes.** A revision that does not touch the test inherits the check (`inherited_from` names the first run) and is blocked. So is a revision of that revision. The dashboard shows the inherited checklist, and the earlier candidate stays blocked. |
| The target stays unchanged | **Yes** in every blocked scenario, on both toolchains: the head, the checkout and the files are unchanged, and no acceptance is recorded. `Engine.accept` is the only code that fast-forwards the target (`engine.py:1276`). `workspace.accept`, the CLI and `regression_setup` all go through it. |
| A valid observed UI result still reaches normal Accept | **Yes.** A candidate that demonstrates the UI behavior is eligible with a preview id. In the dashboard, "Review and accept…" opens the dialog, and confirming moves `main` to the candidate and records the acceptance. For the DisplayedResult, BehaviorPreserving and LongReports classes (13 tests), the per-run eligibility and accept results are byte-identical on `7b92113` and `960e52f`; DataOutsideTheTests matches too. The four ready candidates in `test_proof_of_fix` accept identically on both commits. |
| Protected-expectation approval stays separate from final Accept | **Yes.** Before approval: the run is `needs_input` with no commit and Accept is refused. After the approval reply: the run is ready and the approval is recorded, but there is no acceptance, and `main` and the files are unchanged. Accept then needs the exact commit and a current preview id: a wrong commit, three wrong preview ids and a stale preview id after `main` moved are all refused. Sending the approval reply again does not accept. The two gates compose: an approved run with a skipped UI row, or with a needed manual Preview, is blocked and keeps its approval. That was checked on a disposable record, because the real paths refuse to combine a protected-expectation edit with a declared UI module before approval. |
| Old records | A ready manual Preview record written by `960e52f` is refused by `7b92113` on every route, with no JSON edited. A candidate already accepted under the old rule still reads as accepted, and reading it does not rewrite `run.json`. |
| Fail-before matches the record | **Yes.** On `960e52f` with the `7b92113` test module, exactly the first four of the seven recorded tests fail. The three engine tests fail with `(True, 'ready') != (False, 'manual_preview')` and the dashboard test with `'Review and accept…' != 'Why it cannot be accepted'`. The last three pass. |
| Compatibility | The diff uses no Python 3.10+ syntax and no newer Git features. Every committed test listed below also passes on Python 3.9.25 with Git 2.25.1. |

## Tests run

**Toolchains.**
- T1: Python 3.13.18, Git 2.43.0, Streamlit 1.50.0.
- T2: Python 3.9.25, Git 2.25.1 first on `PATH`, Streamlit 1.50.0, isolated `HOME`.

**Sources.**
- Clean `git archive` exports of `7b92113` and `960e52f`, one per reviewer. Each
  `7b92113` export was checked to match the commit's `rockflow/` and `tests/`.
- A fail-before tree: `960e52f` with the `7b92113` `tests/test_ui_observations.py`.

Committed tests ran from the export root as `PYTHONPATH=tests python -m unittest
<ids>`. The full suite, the demos, the replay, the smoke, Studio and real models
were not run.

### Committed tests on `7b92113`

| Command | T1 | T2 |
|---|---|---|
| The 7 tests listed in `4b31c74` (IDs below) | Ran 7 in 11.148s, OK; separate rerun 11.181s, OK | Ran 7 in 14.301s, OK; separate rerun 16.131s, OK |
| The same 7 on the fail-before tree | Ran 7, FAILED (failures=4): the first four | not run |
| `test_ui_observations test_acceptance` (whole modules) | Ran 62 in 51.451s, OK | Ran 62 in 64.683s, OK |
| `test_ui_observations.Dashboard test_protected_expectations.Dashboard` | Ran 4 in 7.670s, OK | Ran 4 in 11.044s, OK |
| `test_dashboard_view test_workspace` | Ran 43 in 8.602s, OK | Ran 43 in 11.369s, OK |
| `test_protected_expectations` (whole module) | Ran 41 in 25.962s, OK | Ran 41 in 36.893s, OK |
| `test_protected_expectations.Approval test_protected_expectations.ApprovedChange` | Ran 13 in 8.216s, OK | Ran 13 in 10.795s, OK |
| `test_requested_checks` | Ran 33 in 29.085s, OK | not run |
| `test_verification_workflow` | Ran 33 in 31.422s, OK | not run |
| `test_proof_of_fix` | Ran 14 in 14.423s, OK | not run |
| 4 `test_named_registration` accept tests and `test_literal_regressions…test_automatic_comparison_and_future_candidate_rerun` | Ran 5 in 9.767s, OK | not run |

None of these had a failure, an error or a skip on `7b92113`.

The seven recorded tests:
```
test_ui_observations.ManualPreview.test_a_check_that_cannot_run_here_leaves_a_manual_checklist_and_no_proof
test_ui_observations.ManualPreview.test_a_revision_of_the_candidate_still_carries_the_manual_check
test_ui_observations.BesideRequestedExamples.test_a_skipped_declared_check_leaves_its_checklist_beside_the_observed_examples
test_ui_observations.Dashboard.test_the_manual_checklist_stays_visible_but_accept_is_unavailable
test_ui_observations.DisplayedResult.test_the_filter_fix_is_demonstrated_by_what_the_page_displays
test_ui_observations.Dashboard.test_the_observed_result_can_be_accepted
test_protected_expectations.Dashboard.test_the_edit_is_approved_and_accepted_from_the_dashboard
```

### Disposable scenario scripts (not committed)

These scripts use a scripted model, temporary Git repos and the repo's own synthetic
fixtures. Most of them print observed states rather than assert, so the evidence is
the printed lines. Three errors in the reviewers' own scripts were found and fixed
during the review: a wrong expectation, a stale variable, and a file outside the
write scope. None was a product failure.

| Scenario | `7b92113` | `960e52f` |
|---|---|---|
| Engine scenarios: skipped check by wording, beside examples, revisions and chains, mixed outcomes, unusable pairs, missing/extra/changed fixtures (29 probes) | Blocked as described on T1 and T2, except the Finding 1 routes | The skipped-check cases and Finding 1 routes are eligible and accepted |
| Finding 1, reviewer's script (routes A, B, C) | Ran 3 on T1 and T2, OK; all eligible and accepted | Same |
| Finding 1, verifier's script (Appendix A: control, A', B', undeclared, bug-fix) | Ran 5 on T1 and T2, OK; A' and B' accepted, control blocked. I reran it on T1 with the same result. | A', B' and the control are all accepted |
| Finding 1, revision of route B | Eligible and accepted on T1 and T2 | not run |
| Finding 2: recovery, revision base, stand-in driver, fresh request | Blocked throughout on T1 and T2; the fresh request was accepted | not run |
| Old-record read: built on `960e52f`, read by `7b92113`, including the CLI | Refused on every route; CLI exit 1 | Eligible when built |
| Dashboard AppTest: new skip, beside examples, revision, observed | Ran 4 on T1 and T2, OK | FAILED (failures=3): the three blocked cases; observed OK |
| Dashboard status with a moved target or outdated proof | OK on T1 and T2; see low note 1 | Shows "main has moved" and the Recheck button |
| Protected-expectation edit plus a skipped declared UI module | Refused before approval on T1 and T2 | FAILED (failures=1): the first candidate is eligible |
| Approved record plus a skipped row or a needed manual Preview | Ran 2 on T1 and T2, OK; blocked, approval kept | FAILED (failures=2): both eligible |
| Approval versus Accept, and a repeated approval reply | OK on T1 and T2 (the repeated reply on T1 only) | Same output |
| Observed-accept matrix (DisplayedResult, BehaviorPreserving, LongReports, DataOutsideTheTests) | Ran 13, then 8 (DataOutsideTheTests with ManualPreview), on T1, OK; ran 15 on T2, OK | Identical output |
| `test_proof_of_fix` accept probe | Ran 8, OK; four ready candidates accepted | Identical output |
| Historical accepted record | Reads as accepted; `run.json` unchanged | not run |
| Accept without a preview id (low note 6) | Accepted | Accepted |
| Composer after a blocked candidate | Enabled; a follow-up request is taken | not run |

## Not verified

- Studio, a real browser, how `st.dialog` renders (AppTest only), and two browser
  sessions at once.
- A real UI driver. One check used a stand-in driver on `PATH`.
- Real model calls. In particular, how often a real model's candidate takes
  route A, B or C.
- The full suite on either toolchain (not run, as instructed). The offline demos,
  the conversation replay and the subprocess smoke were also not run.
- `regression_setup`'s accept path. Only the code was read: it calls `Engine.accept`.
- Any fix for Findings 1 and 2: none exists yet.

## Pilot scenarios to run once Findings 1 and 2 are fixed

1. **Feature with a declared fixture.** In Studio without the UI driver, ask for a
   UI feature whose test declares a fixture. Expect: the manual Preview checklist is
   shown, Accept is unavailable, and the destination does not move.
2. **Fixture variations.** Repeat with a candidate that adds a fixture file under
   `tests/`, with a missing declared fixture, and with a changed project fixture.
   Expect the same block.
3. **Revision.** Revise the blocked candidate. Expect: the revision is blocked, and
   the message says to start a new request where the check can run.
4. **Observed result.** Where the UI driver is available, ask again. Expect: the
   observed result is shown, and Accept works through the dialog.
5. **Protected expectation.** Approve an expectation change. Expect: the target is
   unchanged until a separate Accept.

## Appendix A: Finding 1 reproduction

Save the script as `f1_unobserved_skip.py` at the root of a clean export of
`7b92113` (or `960e52f`). Run it with `PYTHONPATH=tests:. python
f1_unobserved_skip.py`. It uses only the repo's synthetic `OrchardProject` test
fixture and a scripted model.

```python
"""Independent check of finding 1: a declared UI check skipped on the candidate, recorded as 'unobserved'.
Run from an export root with PYTHONPATH=tests:. ; scripted model, disposable project."""
import json, sys, unittest
import test_ui_observations as T
from test_ui_observations import ADDED, FIX, LABEL, SKIPPED_TEST, SOURCE, APP, OrchardProject, added
from rockflow.workspace import task_status

FEATURE = "Add a Team filter to the Breakdown view so choosing a team lists only that team's tasks."


def report(tc, run, name, accept=False):
    proof = run.get("proof_of_fix") or {}
    row = ((proof.get("ui_behavior") or {}).get("observations") or {}).get(LABEL, {})
    att = run["attempts"][-1] if run.get("attempts") else {}
    acc = tc.ws.acceptance("orchard", run["id"], include_diff=True) if run.get("commit") else {}
    st = task_status(tc.ws.view(tc.chat)["turns"][-1])
    print(f"[{name}] status={run['status']} proof={proof.get('status')}/{proof.get('reason_code')} "
          f"outcome={row.get('outcome')} cand_side={row.get('candidate', {}).get('status', '')[:40]!r} "
          f"ui_not_automated={att.get('ui_not_automated')} manual_preview_in_run={'manual_preview' in run}", flush=True)
    print(f"[{name}] task_status key={st['key']} blocked={st.get('blocked')} manual_preview={st.get('manual_preview')} "
          f"eligible={acc.get('eligible')} state={acc.get('state')} blockers={[b['code'] for b in acc.get('blockers', [])]} "
          f"preview_id={'preview_id' in acc}", flush=True)
    if accept and acc.get("eligible"):
        tc.ws.accept("orchard", run["id"], run["commit"], preview_id=acc["preview_id"])
        on_main = (tc.repo.root / ADDED).read_text() if (tc.repo.root / ADDED).exists() else ""
        print(f"[{name}] ACCEPTED main_moved={tc.repo.head('main') != tc.base} main==commit={tc.repo.head('main') == run['commit']} "
              f"skipUnless_on_main={'skipUnless' in on_main}", flush=True)


class F1(OrchardProject):
    def test_0_control_valid_fixture_feature(self):
        report(self, self.checked(FIX, added(SKIPPED_TEST), request=FEATURE), "control: valid fixture, feature", accept=True)

    def test_1_absent_fixture_feature(self):
        test = SKIPPED_TEST.replace('"fixture": "tests/fixtures/orchard_tasks.json"', '"fixture": "tests/fixtures/garden.json"')
        report(self, self.checked(FIX, added(test), request=FEATURE), "A': absent declared fixture, feature", accept=True)

    def test_2_extra_test_data_feature(self):
        run = self.checked(FIX, added(SKIPPED_TEST), added("{\"note\": \"orchard team\"}\n", "tests/fixtures/notes.json"),
                           request=FEATURE)
        report(self, run, "B': extra tests/fixtures/notes.json, feature", accept=True)

    def test_3_extra_test_data_undeclared_skip(self):
        plain = SKIPPED_TEST.replace("ROCKFLOW_UI_OBSERVATIONS", "NOTES")
        run = self.checked(FIX, added(plain), added("{\"note\": \"orchard team\"}\n", "tests/fixtures/notes.json"),
                           request=FEATURE)
        print(f"[B'-undeclared] status={run['status']} error={str(run.get('error'))[:140]!r}", flush=True)

    def test_4_absent_fixture_bugfix(self):
        test = SKIPPED_TEST.replace('"fixture": "tests/fixtures/orchard_tasks.json"', '"fixture": "tests/fixtures/garden.json"')
        run = self.checked(FIX, added(test))
        print(f"[A'-bugfix] status={run['status']} error={str(run.get('error'))[:120]!r} main_moved={self.repo.head('main') != self.base}",
              flush=True)


if __name__ == "__main__":
    unittest.main()
```

Output on `7b92113` (Python 3.13.18, Git 2.43.0), filtered to the decisive lines:

```
[control: valid fixture, feature] task_status key=ready blocked=True manual_preview=True eligible=False state=manual_preview blockers=['manual_preview'] preview_id=False
[A': absent declared fixture, feature] task_status key=ready blocked=None manual_preview=None eligible=True state=ready blockers=[] preview_id=True
[A': absent declared fixture, feature] ACCEPTED main_moved=True main==commit=True skipUnless_on_main=True
[B': extra tests/fixtures/notes.json, feature] task_status key=ready blocked=None manual_preview=None eligible=True state=ready blockers=[] preview_id=True
[B': extra tests/fixtures/notes.json, feature] ACCEPTED main_moved=True main==commit=True skipUnless_on_main=True
[B'-undeclared] status=blocked error='regression verification incomplete. Newly collected tests did not pass: test_breakdown_filter.TeamFilter.test_selecting_garden_shows_its_tas'
[A'-bugfix] status=blocked error='Fix unverified. The fixture tests/fixtures/garden.json is not in the candidate, so the two runs are not the same check. ' main_moved=False
Ran 5 tests in 4.582s
OK
```

On Python 3.9.25 with Git 2.25.1 the output is the same. On `960e52f`, A' and B' are
identical, and the control is accepted too.
