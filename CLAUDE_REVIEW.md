# Independent review: require a valid paired display for each UI check before Accept

| | |
|---|---|
| Code under review | `5d1a17658c961d65110c61281f27db55b394191e` "Require a valid paired display for each UI check before Accept" |
| Compared with | `4b31c746d2ec75a253bb82cec71c10e288b79ea4`, its parent (runtime of `7b92113`) |
| Scope set by | The previous review at `c7999ce418f3864981687f121a420bc293e830b9` (branch `review/rockflow-ui-gate-claude`) |
| Reviewer | Claude (Claude Code). This is a report only; no code was changed. |
| Date | 2026-12-15 |

**Disclosure.** I wrote the milestone commits up to `960e52f` and the previous review,
whose Finding 1 this commit answers. To limit that bias, four separate reviewer agents
checked the change: the engine gate, inherited requirements and older records, the
dashboard and its guidance, and valid proof with protected-expectation separation.
Each got the diff and the requirement, not my conclusions. Each reviewer's findings
went to a separate verifier told to refute them and to challenge the key confirmed
behaviors with routes the reviewer had not used. Every finding below was confirmed by
its verifier. I reran the recorded tests, the fail-before, and the scripts behind
both medium findings myself.

## Verdict: GO for a disposable Studio pilot, with an operator briefing

The gate now holds. Missing UI evidence blocks Accept in both the engine and the
dashboard for every outcome label that does not clear the check. We tried these
combinations:

- routes A (missing declared fixture), B (extra test data, so no paired run) and
  C (changed project fixture), each under feature and refactor wording;
- a revision, and a revision of a revision;
- unrelated passing evidence beside the missing check;
- older records written without a checklist by `4b31c74` and by `960e52f`.

Every accept route refused, and the target never moved. Valid UI proof and separately
approved protected expectations still reach normal Accept. The previous report's
Finding 1 is fixed, and its four GO conditions are met, apart from the guidance gap
below. Python 3.9.25 with Git 2.25.1 reproduces the implementer's record exactly: the
same 87 tests, all passing, with no skips.

The guidance is not yet right. It is accurate when the check was skipped, which is
the main pilot case when no UI driver is installed. It is wrong when the check ran:

- **Finding 1 (medium).** Every blocked candidate gets the same text: "the UI behavior
  was not verified by automation", and start a new request "where the UI check can
  run". That text is wrong when the check did run but did not prove the display.
  Following it in those cases gives the same block again.
- **Finding 2 (medium, needs an owner decision).** A feature that adds a new control
  is blocked by its own declared check: the test reports the control as missing on
  the original, which a new control always is. The same test left undeclared is
  accepted.

Both findings fail closed. Neither can move the target or accept unproven UI behavior.

**Brief the pilot operator before starting:**
1. When Accept is blocked, read the Proof row's reason first. Sometimes it says the
   check was skipped, the fixture is missing or changed, or no selected check ran it
   on both versions. Then decline the candidate and start a new request with
   **New Chat**, or type `--new <request>` in the composer. A plain follow-up in the
   same conversation may be routed as a revision and stay blocked. When no check ran
   on both versions, also look for other files the candidate added under `tests/`.
   Such a file prevents the paired run, and a new request can repeat it.
2. Sometimes the reason shows that the check ran. It names what the candidate
   displayed, a control that was not found, a setup error on the original, or a
   display that was never reported. Then the checklist and the "new request" advice
   do not apply. The same test will be blocked again until the test or the change is
   corrected.
3. Do not revise a blocked candidate to clear the check. A revision always inherits it.
4. Record any feature candidate blocked by `missing_control` (Finding 2) for the
   owner. Do not work around it during the pilot.

**Before wider use:** make the guidance depend on the outcome (Finding 1), decide
Finding 2, and correct the fail-before count in VERIFICATION.md (low note 6).

## What the change does

- `ui_observations.pending_items(state)` rebuilds the owed UI checks from the record.
  A declared row is cleared only when all of these hold:
  - its proof binding matches the base and the candidate tree;
  - it has a check;
  - its fixture has a blob whose origin is `approved` or `project`;
  - its label equals `module::test`;
  - both sides reported a display;
  - the suite did not mark the label as not automated;
  - `_outcome`, recomputed from the stored sides, is `demonstrated` or `unchanged`.

  Each of these also stays owed: a suite skip without a row, a plan declaration
  without a matching row, and an item already saved in `manual_preview`.
- `Engine._acceptance_requirements` replaces `_permitted_bases` and the old
  `_owed_manual_preview`. It walks the revision chain and gathers each parent's owed
  items. Both finalize and the acceptance report use it. The blocker is "Accept is
  blocked because a required UI check lacks a valid comparison." followed by
  `NEXT_STEP`.
- The dashboard places the engine's checklist on the selected run of an older record
  without rewriting it. `task_status` blocks on the engine's assessment too.
- INTEGRATION.md states the rule. VERIFICATION.md marks the milestone-4 lines as
  superseded. Eight tests are new, and several existing assertions were adjusted.

## Findings

### Finding 1. Medium, new: the guidance for a blocked candidate assumes the check did not run

Every owed check gets the same three pieces of text:
- `task_status` (`rockflow/workspace.py:261`): "A manual Preview check is listed: the
  UI behavior was not verified by automation."
- `NEXT_STEP` (`rockflow/ui_observations.py:39`), which also ends the engine blocker
  at `engine.py:1352`: "Leave this candidate unaccepted. Start a new request from the
  target branch where the UI check can run on both versions with the same fixture.
  Revising this candidate cannot clear the missing comparison."
- `_steps` (`ui_observations.py:330-339`, applied to every owed row at `:400`). It
  ends with "Confirm it shows" followed by the declared expected value.

This is right for a skip. It is wrong in each of the following cases, where the check
ran on both versions. All of them reach `ready`, are blocked on 5d1a176, and were
eligible and accepted on 4b31c74 under feature or refactor wording:

| Case | What the record shows | What the operator is told |
|---|---|---|
| `wrong_result`: the test passes but the candidate displays something else | 'After Team (select Garden) the candidate displayed {"rows": ["Prune the apple trees", "Mulch the beds"], …}, not the expected …' | "not verified by automation"; the checklist asks them to confirm the declared value, which automation already showed is not displayed |
| A passing test that never reports its display | 'The test for Team (select Garden) ran on the original without reporting what the UI displayed.' | The same |
| A display reported twice, or too large to record (`unobserved`) | Both sides ran | The same |
| `setup_failure`: the test imports a helper that only the candidate has | 'could not be set up on the original' | The same |
| `missing_control` on the original (Finding 2) | 'The control Team was not found on the original…'; candidate displayed the expected rows | The same |
| Route B where the check can run (a stand-in driver on `PATH`, 2 passed, 0 skipped) | 'No selected check ran the UI check for Team (select Garden) on both versions.' Nothing names the extra `tests/fixtures/` file that prevented the pair | The same |

**Following the guidance literally does not help.** Three verifiers each followed the
guidance with their own scenarios: New Chat from the target, the driver on `PATH`,
and the same model output. The `wrong_result`, unreported, route-B-with-driver and
`missing_control` cases were all blocked again with the same text. The plain-skip
control became demonstrated, eligible and was accepted. So the text is accurate only
for a skip.

**Mitigation.** The Proof sentence and the Decision row show the true cause. For
example: "Candidate: displayed {… 2 of 5 tasks} · Expected: {… 2 of 6 tasks}". Accept
stays refused on every route, and the target never moves.

**Suggested direction.** Choose the text by the owed row's outcome:
- Keep the current sentence for a skip, a missing or changed fixture, and an unpaired
  run.
- When the check ran, say that it ran on both versions and did not show the expected
  display. Quote the row's reason, and say that the test or the change must be
  corrected in a new request.
- Do not emit the "Confirm it shows …" step for a `wrong_result` row.
- Replace "not verified by automation" with the caveat's own accurate wording, "a
  required UI comparison is incomplete" (`view.caveats`).
- Naming the route-B cause needs a new recorded field, because the assessment keeps
  no reason for the missing pair.
- Add a regression test for each outcome.

### Finding 2. Medium, new, needs an owner decision: a feature that adds the control is blocked by its own declared check

Take a feature request ("Add a Team filter to the Breakdown view…") on an app that has
no Team control yet. The candidate adds the control and a declared UI test. The test
runs on both versions with the project's own fixture:
- the original reports `missing_control` (FAIL);
- the candidate displays exactly the expected rows.

| | 4b31c74 | 5d1a176 |
|---|---|---|
| Declared test | Eligible, accepted | Blocked, `manual_preview` |
| Same request again in a new conversation from the target (also with an approved new fixture) | — | Blocked again |
| Docstring revision | — | Blocked (inherited) |
| Same test, undeclared | `observed_pair`, accepted | `observed_pair`, accepted |
| Test reports what the original displays when the control is absent | Demonstrated, accepted | Demonstrated, accepted |

Two related shapes give the same result:
- the declared test imports a helper that only the candidate has (`setup_failure` on
  the original);
- the original's display is too large to record (`unobserved`).

So declaring UI evidence now makes Accept harder than leaving it undeclared. The two
ways that do work are never mentioned to the operator: rewriting the test so that it
reports the original's display, and dropping the declaration. The task status also
says "not verified by automation" right beside the candidate's automated display of
the expected rows.

The block itself follows the new INTEGRATION.md rule: "a reported display on both
versions". It also follows the long-standing classification of `missing_control` as
`not_demonstrated` (`MissingControl.test_a_control_that_was_never_on_the_original_is_not_a_displayed_change`).
The problem is the dead end and the guidance, not a safety gap. Appendix A reproduces
the case.

**Owner decision.** Choose one:
- **(a)** Under feature wording, accept an original that reports `missing_control`,
  paired with the expected display on the candidate, as satisfying the observation.
  `unchanged` is already accepted this way. Bug-fix wording would stay blocked. This
  changes the acceptance contract, which needs the owner's approval under CLAUDE.md.
- **(b)** Keep the block, and say what to do: the test must report what the original
  displays when the control is absent.

Either way, add feature-wording regression tests for a new control and for a test
that imports code only the candidate has.

This arises only where the declared check actually runs. In a pilot environment
without a UI driver every declared check skips, and Finding 2 cannot occur. Whether a
real model's tests report `missing_control` for new controls was not tested.

### Low notes, new in 5d1a176

1. **Revising a candidate that was already accepted under the older rules.**
   - Example: a route-B feature candidate was accepted on 4b31c74 and is now the
     target head. A docstring-only revision in the same conversation is blocked, with
     `inherited_from` naming the accepted parent.
   - Cause: `_acceptance_requirements` (`engine.py:1230-1252`) walks into accepted
     parents. Its docstring says it collects checks "across the changes Accept would
     bring in", which does not hold here.
   - The guidance's "where the UI check can run" is not needed. The same change typed
     as `--new …` is eligible and accepted with no UI driver.
   - Reached only with history accepted before 5d1a176, or with a candidate merged
     outside RockFlow. It fails safe.
   - Stopping the walk at an accepted parent narrows the gate, so it needs the owner's
     approval. Such a stop should require both a recorded RockFlow acceptance and a
     target head that still contains that commit.
2. **A broken earlier record stops a revision after its checks and review, and Continue
   repeats them.**
   - Finalize now calls `_acceptance_requirements` (`engine.py:2556`), which runs
     `status()` and `_check_proof_policy()` on each parent without catching `Stop`.
     The removed `_owed_manual_preview` caught it.
   - If an earlier record's proof binding, its proof format, or a grandparent's
     `run.json` no longer validates, the revision stops as continuable. Each Continue
     repeats the checks and one independent review call, then stops the same way.
   - The error reads as if it were about the revision.
   - On 4b31c74 the revision reached `ready`, and Accept was blocked instead.
   - Reached only by hand-editing a record. A real settings change is refused earlier,
     on both commits.
   - This conflicts with the CLAUDE.md lesson against repeating a deterministic
     failure. Name the earlier run, and check the whole chain before the checks run.
3. **Older records in the dashboard: only the selected turn gets the engine's
   checklist.**
   - The patch at `app.py:1361-1363` applies to the selected run only. On an older
     record with two turns, the other turn still reads "Candidate ready". The latest
     turn loses one caveat while the earlier turn's Details is open.
   - Several callers use `task_status` without eligibility: `Workspace.view`'s turn
     status, the history menu, the conversation index label and `configure.py`. They
     still describe an older blocked record as "Checked and reviewed. Nothing has
     touched the target branch."
   - Accept stays unavailable everywhere, and no record is rewritten.
4. **NEXT_STEP does not say how to start a new request.**
   - The composer for a ready run says "Ask about this work, or describe the next
     change…". Intake decides whether a same-conversation message is a revision,
     which stays blocked, or a fresh change.
   - New Chat and `--new <request>` both worked end to end. Name them in the
     guidance, or offer a recheck button.
   - Real intake routing with a real model was not tested.
5. **The missing-fixture step cannot be followed as written.**
   - It reads: "The fixture tests/fixtures/garden.json is missing. Use the same
     fixture on both versions before inspecting the app in Preview." The file exists
     on neither version.
   - Say instead that the declared fixture must be added.
6. **VERIFICATION.md under-counts the fail-before.**
   - It says "six new tests produced nine failures". On the parent, the eight new
     tests give 10 failures and 1 error, on both toolchains. The record leaves out:
     - `test_a_different_observed_filter_does_not_clear_an_unreported_one`
       (KeyError `manual_preview`);
     - `test_accept_rechecks_the_approved_observation_if_its_row_is_missing`
       (`(True, 'ready') != (False, 'manual_preview')`).
   - Two adjusted tests also fail on the parent:
     `test_a_skipped_check_is_listed_beside_one_that_observed_nothing` and
     `Dashboard.test_the_manual_checklist_stays_visible_but_accept_is_unavailable`.
     The second fails on its changed message only.
   - The record's statement that the dashboard "directed the operator to a new request
     … and a working UI check" holds only for skip-type rows (Finding 1).
7. **Cosmetic record details.**
   - For a revision of a revision, `inherited_from` names the immediate parent when
     the checklist was saved. When the checklist is rebuilt from an older chain, it
     names the run where the check originated.
   - An older declaration without a module, with no row, is labeled
     `::LabelPage.test_…`.
   - A hand-edited row without `fixture` makes `pending_items` raise `KeyError`. This
     fails closed, but a dashboard render would raise instead of showing the blocker.
   - A check skipped only in the full suite but demonstrated in the narrowed runs is
     blocked, which is conservative. Its Proof then reads `ui_behavior_demonstrated`
     beside "not verified by automation".

### Low notes, pre-existing (same on 4b31c74)

8. **No Recheck button for a blocked UI check** (previous low note 1).
   - The wording is now consistent. But "Recheck original request" is offered only
     for an observed run with an outdated proof (`workspace.py:268`), never for a
     `manual_preview` run.
   - With an outdated proof, `_check_proof_policy` raises before
     `_acceptance_requirements`. Decision then lists only the outdated-proof warning,
     while the checklist still shows from the record.
9. **Header and history labels** (previous low note 3).
   - The header still says "Candidate ready" for a blocked run.
   - The History popover shows a green "Candidate ready" (`app.py:346` uses the tone
     of the status key and ignores `blocked`).
10. **Accept without a preview id** (previous low note 6). This is unchanged.
    - `ws.accept` and the CLI `accept --commit` accept an eligible run with the exact
      commit alone.
    - Every blocked case above was refused this way too, so it does not bypass the
      gate.
    - Requiring a preview id would break the CLI's two-step confirmation unless the
      CLI passed one. Documenting that the exact commit is the CLI's confirmation is
      the safer fix.
11. **INTEGRATION.md blocker codes** (previous low note 8). The list at lines 646-650
    still omits `outdated_proof`, which appears nowhere in the docs.
    `previously_accepted` and `preview_unavailable` appear in prose only.
12. **The pre-approval sentence** (`case_data.py:202`) says a check that cannot run is
    "listed for a manual Preview check, never counted as proof". It does not say that
    Accept will be blocked.
13. **CLI and minor wording.**
    - `talk show` prints no checklist or blocked state; only `accept` prints the
      blocker.
    - A blocked run refused through a stale or computed preview id gets "The
      acceptance preview changed…" instead of the UI reason.
    - When both sides skipped, the Proof sentence says "skipped on the original".
    - `recovery_mode` returns `retry` for a blocked run, while `retry()` and
      `resume_blocked()` refuse it. No dashboard button reaches either of them.
14. **For the owner to confirm.** Under feature wording, a declared check that displays
    the expected value on both versions (`unchanged`) is eligible and accepted on both
    commits. This matches INTEGRATION.md, which says a valid paired display is
    evidence but cannot demonstrate a fix.

## Status of the previous report's items

| Item | Status at 5d1a176 |
|---|---|
| Finding 1 (high): routes A, B and C reach Accept | **Fixed.** All six were eligible and accepted on 4b31c74 and are blocked on 5d1a176, on every route and both toolchains. Revisions, unrelated passing evidence and older records are covered as well (see Confirmed behavior). |
| Finding 2 (medium): no way forward, and the message suggests one | **Fixed for skip-type rows.** The message now says a revision cannot clear the check and that a new request is the way forward. A New Chat request where the check runs was demonstrated and accepted. Still wrong where the check ran (new Finding 1). |
| Low 1: Recheck button and multiple blockers | Open (low note 8). The wording is now consistent. |
| Low 2: milestone-4 lines in VERIFICATION.md | **Resolved.** Both lines are marked superseded. |
| Low 3: header and Proof labels | Open (low note 9). |
| Low 4: skipped on the original only is blocked | By rule, and now documented. Any declared check without a reported display on both versions blocks Accept. |
| Low 5: coverage gaps | **Mostly resolved.** Tests now cover A, B and C under both wordings, a revision, an unreported display, a missing row, a different filter, older record shapes and the unpaired dashboard. Still untested: a manual check with a moved target or an outdated proof; a forced dialog in `test_ui_observations`; and the feature-wording cases of Finding 2. |
| Low 6: Accept without a preview id | Unchanged (low note 10). |
| Low 7: the record's toolchain | **Resolved.** The record ran on Python 3.9.25 and Git 2.25.1, and I reproduced it. |
| Low 8: INTEGRATION.md blocker list | Open (low note 11). |

## Confirmed behavior

| Requirement | Result |
|---|---|
| Missing required UI evidence blocks engine Accept, whatever its label | **Yes.** Each case below reaches `ready` and is not eligible, with state `manual_preview`, blocker `manual_preview` and no preview id:<br>• skipped with a valid fixture;<br>• `unobserved` by routes A, B and C;<br>• a display reported twice, or too large;<br>• an original that shows the expected value but fails;<br>• an unattributed original failure;<br>• `setup_failure`, `missing_control` and `wrong_result`;<br>• a passing test that reports nothing.<br>Under bug-fix wording all of these stop before `ready`, as on 4b31c74, except the valid-fixture skip, which is ready and blocked. Only `demonstrated` and `unchanged` paired rows clear. |
| Every accept route refuses | **Yes.** These are refused: `Engine.accept(run)` (preview); `Engine.accept(run, commit)`; `ws.accept(commit)`; `ws.accept` with an all-zero, forged or engine-computed preview id; another run's genuine preview id; the CLI `accept` and `accept --commit <sha>` (exit 1, "Stopped: Accept is blocked because a required UI check lacks a valid comparison…"). |
| The same in the dashboard (Streamlit AppTest) | **Yes.** The conversation offers only "Why it cannot be accepted". Decision shows the warning, the heading "Manual Preview check needed · not automated proof", the steps and the caption. Proof shows the same and claims nothing as observed. Forcing the dialog through session state renders "Complete acceptance preview unavailable…" and no confirm button: with the run id alone, with a forged binding, and with an all-zero binding. On 4b31c74 the same six A/B/C runs offered "Review and accept…" and accepted. |
| Routes A, B, C under feature and refactor wording | **Blocked**, on both toolchains. Each checklist names the fixture and its origin. |
| Inherited requirement | **Blocked.** These were all blocked: docstring revisions; revisions of revisions; a revision with its own running check; a revision whose own new UI module demonstrates the filter against its parent; a 5d1a176 revision of a parent written by 4b31c74 or 960e52f. `inherited_from` is set in each case. A revision that edits the skipped test is refused at planning. |
| Unrelated passing evidence | **Does not clear the check.** A second declared check that is demonstrated, in the same module or in a second module, leaves the missing check owed. So does an ordinary new test that fails before and passes after. Under feature and refactor wording for A, B and C, these were 12 runs; all 12 were accepted on 4b31c74. Beside requested examples, routes A, B and C stop before `ready` on both commits, and a skipped check with a valid fixture is blocked. |
| Older record without a checklist | **Blocked.** Records written by 4b31c74 and 960e52f were refused on every route, including the CLI and the dashboard, each with a rebuilt checklist. These shapes were tested: A, B, C, revisions, a three-deep chain, `wrong_result`, the new-control feature, and records stripped of `manual_preview` and module. Every `run.json` and `events.jsonl` stayed byte-identical. |
| Blocked runs leave the target unchanged | **Yes**, in every blocked scenario on both toolchains. The head of `main`, the checked-out ref, porcelain status, the index and every working file are unchanged, and no acceptance is recorded. |
| Checklist and recovery guidance accurate | **For skip-type rows, yes.** A revision is blocked as stated. New Chat or `--new` with the check runnable gives a demonstrated result, which was accepted, and the earlier candidate stays refused (`manual_preview`, `target_moved`). **Not when the check ran** (Finding 1), for a feature that adds the control (Finding 2), or for the steps in low notes 1, 4 and 5. |
| Valid UI proof reaches normal Accept | **Yes, on both commits and toolchains.** These were tested, each eligible with a preview id:<br>• demonstrated under bug-fix, feature and refactor wording;<br>• `unchanged` under refactor and feature wording;<br>• a project fixture under `data/`;<br>• an approved new fixture;<br>• two observations;<br>• a valid check beside requested examples;<br>• a docstring revision;<br>• older valid records from 4b31c74 and 960e52f.<br>Across these cases, acceptance was confirmed through `ws.accept`, `Engine.accept`, the CLI and the dashboard dialog. A zero preview id is refused first. In the separation matrix, every eligibility line other than route C is byte-identical between the commits. |
| Separately approved protected expectations reach normal Accept | **Yes.** After approval: `ready`, no acceptance, target unchanged, no `manual_preview`. A replayed approval reply accepts nothing. A wrong commit, a zero id, the approval digest used as a preview id, and a stale id are all refused. A fresh preview id accepts, through `ws.accept`, the CLI or the dashboard. Approval never stands in for UI evidence: an approved run that also lacks UI evidence is blocked and keeps its approval. As before, the real paths refuse to combine a protected-expectation edit with a declared UI module before approval, and a revision cannot open a protected expectation. |
| No-UI candidates unaffected | **Yes.** `test_requested_checks`, `test_verification_workflow`, `test_proof_of_fix` and five accept-path tests (85) pass on both commits and both toolchains. The `test_proof_of_fix` accept probe output is identical. |
| Fail-before | **Yes, behavioral.** On 4b31c74 with the 5d1a176 test module, the eight new tests give 10 failures and 1 error, on both toolchains. Each failure is `(True, 'ready') != (False, 'manual_preview')` or `'Review and accept…' != 'Why it cannot be accepted'`, apart from one `KeyError: 'manual_preview'`. |
| Compatibility | The runtime diff adds no Git invocation and no Python 3.10+ syntax. All committed tests listed below pass on Python 3.9.25 with Git 2.25.1. |

## Tests run

**Toolchains.**
- T1: Python 3.13.18, Git 2.43.0, Streamlit 1.50.0.
- T2: Python 3.9.25, Git 2.25.1 first on `PATH`, Streamlit 1.50.0, isolated `HOME`.

**Sources.**
- Clean `git archive` exports of 5d1a176, 4b31c74 and 960e52f. Each reviewer's copy
  was checked against its commit's `rockflow/` and `tests/`.
- A fail-before tree: 4b31c74 with the 5d1a176 `tests/test_ui_observations.py`.

Committed tests ran from the export root as
`PYTHONPATH=tests python -m unittest <ids>`. Nothing ran in the local checkout, which was only read.

### My own runs

| Command | T1 | T2 |
|---|---|---|
| The 87 tests in the VERIFICATION.md command, on 5d1a176 | Ran 87 in 69.359s, OK | Ran 87 in 93.092s, OK, no skips |
| The 8 new tests on the fail-before tree | Ran 8 in 9.127s, FAILED (failures=10, errors=1) | Ran 8 in 12.273s, FAILED (failures=10, errors=1) |
| The 8 new tests on 5d1a176 | Ran 8 in 10.281s, OK | not run by me (a verifier: Ran 8 in 12.378s, OK) |
| Appendix A script on 5d1a176 | Ran 3 in 3.015s, OK | Ran 3 in 3.763s and 4.229s, OK |
| Appendix A script on 4b31c74 | Ran 3 in 2.275s, OK | Ran 3 in 2.962s and 3.276s, OK |
| Verifier script for Finding 1's wording cases (W1–W5), on 5d1a176 | not rerun | Ran 5 in 9.162s, OK |
| Verifier script for the test that reports the original's display, on 5d1a176 | not rerun | Ran 1 in 1.188s, OK |
| Verifier script for Finding 2 (new control, fresh request, revision, undeclared) | not rerun | Ran 3, OK on 5d1a176 (5.435s) and on 4b31c74 (3.554s) |
| Reviewer script for Finding 2 (new control, fresh request, undeclared, setup failure, large report), on 5d1a176 | not rerun | Ran 4 in 5.594s, OK |

The VERIFICATION.md command:
```
PYTHONPATH=tests python -m unittest -v test_ui_observations test_acceptance test_protected_expectations.Approval test_protected_expectations.ApprovedChange test_protected_expectations.Dashboard test_dashboard_app.DashboardAppTests.test_options_follow_up_and_acceptance_through_the_dialog test_dashboard_app.DashboardAppTests.test_moved_target_blocks_acceptance_with_an_explanation
```
A loader count confirmed that it selects exactly 87 tests on both toolchains:
`test_ui_observations` 48, `test_acceptance` 22, Approval 7, ApprovedChange 6,
protected Dashboard 2, and 2 `test_dashboard_app` tests.

The eight new tests:
```
test_ui_observations.DataOutsideTheTests.test_skipped_check_with_changed_project_fixture
test_ui_observations.ManualPreview.test_skipped_check_with_missing_fixture
test_ui_observations.ManualPreview.test_skipped_check_without_a_paired_run
test_ui_observations.ManualPreview.test_an_unreported_display_still_needs_evidence_when_the_suite_passes
test_ui_observations.ManualPreview.test_a_different_observed_filter_does_not_clear_an_unreported_one
test_ui_observations.ManualPreview.test_accept_rechecks_the_approved_observation_if_its_row_is_missing
test_ui_observations.ManualPreview.test_a_revision_inherits_an_unpaired_observation
test_ui_observations.Dashboard.test_unpaired_check_shows_the_checklist_and_a_fresh_start
```

### Committed tests run by the reviewers and verifiers

All rows are on 5d1a176 unless they say otherwise.

| Command | T1 | T2 |
|---|---|---|
| `test_ui_observations` (whole module) | Ran 48 in 34.439s, OK | Ran 48 in 47.956s, OK |
| `test_protected_expectations.Approval .ApprovedChange .Dashboard` | Ran 15 in 10.498s, OK (also OK on 4b31c74) | Ran 15 in 14.180s, OK (also OK on 4b31c74) |
| `test_requested_checks test_verification_workflow test_proof_of_fix` + 4 `NamedRegistrationTests` accept tests + `LiteralRegressionTests.test_automatic_comparison_and_future_candidate_rerun` | Ran 85 in 71.204s, OK (4b31c74: 70.905s, OK) | Ran 85 in 97.108s, OK (4b31c74: 101.774s, OK) |
| `test_ui_observations.Dashboard`, the 2 `test_dashboard_app` acceptance tests, `test_dashboard_view`, `test_workspace` | Ran 48 in 16.329s, OK (4b31c74: 47, OK) | Ran 48 in 22.799s, OK (4b31c74: 47, OK) |
| `test_ui_observations.Outcomes .Declaration .ManualPreview` | Ran 23 in 11.819s, OK | Ran 23 in 15.411s, OK |
| `test_ui_observations.ManualPreview .DataOutsideTheTests .BehaviorPreserving` | Ran 18 in 16.525s, OK | Ran 18 in 21.782s, OK |
| Dashboard set: `test_ui_observations.Dashboard`, 4 new A/B/C/revision tests, `test_protected_expectations.Dashboard`, 2 `test_dashboard_app` tests | Ran 11 in 17.879s, OK | Ran 11 in 25.878s, OK |
| Fail-before tree: 8 new + 3 adjusted tests, one at a time and together | Ran 11, FAILED (failures=11, errors=1); the adjusted `BehaviorPreserving` and revision tests pass | not run |

Apart from the fail-before row, none had a failure, an error or a skip.

### Disposable scenario scripts (not committed)

All of these used a scripted model, temporary Git repositories and the repository's
own fictional fixtures. Some scripts assert; others print states that the reviewers
compared across commits. The reviewers and verifiers also found and fixed errors in
their own scripts: wrong expectations, relative paths, an f-string that Python 3.9
rejects, and a heuristic that matched `not_demonstrated`. Each script was rerun
after its fix. None of these errors was a product failure.

| Scenario | 5d1a176 | 4b31c74 |
|---|---|---|
| Routes A, B, C × feature and refactor, bug-fix control (engine, 9) | OK on T1 and T2; all six blocked, controls stop before ready | FAILED (failures=6): all six accepted |
| Passing evidence beside the missing check (21) | OK on T1 and T2 | FAILED (failures=12): all 12 accepted |
| Every outcome label under feature and refactor wording (14) | OK on T1 and T2 | Every label except the skip accepted |
| Revision chains r1/r2 for A, B, C (8) | OK on T1 and T2 | r2 of every chain accepted |
| Adversarial routes: two modules, suite-only skip, revision with its own check, revision editing the test (14) | OK on T1 and T2 | 6 accepted |
| Older records built on 4b31c74 and 960e52f, read with 5d1a176 (engine, Workspace, CLI, dashboard; byte-identical records) | OK on T1 and T2 | Eligible when built |
| Mixed-version chains (older parent, 5d1a176 revision) | Blocked on T1 and T2 | The same revision accepted |
| Dashboard AppTest: A, B, C × wordings, forced dialog (7) | OK on T1 and T2 | FAILED (failures=6) |
| Following the guidance: revision, New Chat, `--new`, stand-in driver | Skip cases recover; ran cases blocked again (Finding 1) | — |
| Finding 1 wording cases (W1–W5; W2, U, B2) | Blocked with the fixed text on T1 and T2 | All eligible |
| Finding 2: new control, fresh request, revision, undeclared, reporting test | Blocked / blocked / blocked / accepted / accepted, on T1 and T2 | All accepted |
| Accepted-parent revision (low note 1) | Blocked; `--new` accepted | A/B/C revisions accepted |
| Broken earlier record at finalize (low note 2) | Stops after review; Continue repeats | Ready; Accept blocked |
| Valid proof matrix and sep_valid (8), protected-expectation record and composition (7 + 7) | OK on T1 and T2 | Matrix identical except route C. Record composition: 3 of 7 eligible; real-path composition: the unpaired revision eligible |
| Accept without a preview id | Valid run accepted; blocked run refused | Valid run and route B both accepted |

## Not verified

- Studio, a real browser, how `st.dialog` renders (AppTest only), and two browser
  sessions at once.
- A real UI driver. The runnable-check cases used a stand-in executable on `PATH`.
- Real model calls. In particular:
  - how often a real model's candidate takes route A, B or C, or declares a check for
    a new control (Finding 2);
  - how intake routes a same-conversation "new request" (low note 4).
- The full suite on either toolchain, the offline demos, the conversation replay and
  the subprocess smoke. These were not run, as instructed.
- `regression_setup`'s accept path was not rechecked. It calls `Engine.accept`.
- Any fix for Findings 1 and 2: none exists yet.

## Pilot scenarios

Use a disposable target. Before each Accept, check that the destination has not moved.

1. **Skipped check.** Without a UI driver, ask for a UI feature whose test declares a
   fixture. Expect:
   - the checklist under Decision and Proof;
   - "Why it cannot be accepted" and no Accept;
   - the destination unchanged.
2. **Fixture variations.** Repeat with a candidate that adds a file under
   `tests/fixtures/`, a missing declared fixture, and a changed project fixture.
   Expect the same block, with each checklist naming the fixture.
3. **Revision.** Revise a blocked candidate. Expect it to stay blocked, with "Revising
   this candidate cannot clear the missing comparison."
4. **Recovery.** Start a New Chat request where the check can run. Expect an observed
   result and a working Accept through the dialog. The old candidate stays refused.
5. **Older record.** In a copy of a project used before this change, open a ready
   candidate that had a declared UI check. Expect no Accept on the latest turn; other
   turns may still read "Candidate ready" (low note 3).
6. **Check that ran but failed to prove**, only if the pilot has a runnable UI check.
   Let the candidate display a different value. Expect a block. Note that the guidance
   points at the environment (Finding 1).
7. **New control**, only if the check runs. Ask for a feature that adds a control, with
   a declared check. Expect a block from `missing_control`. Record what the operator
   does (Finding 2).
8. **Protected expectation.** Approve an expectation change. Expect no change to the
   target until a separate Accept.
9. **Restart.** Restart the dashboard while a candidate is blocked. Expect it to stay
   blocked with the same checklist.

## Appendix A: reproduction of Findings 1 and 2

Save this as `new_control.py` at the root of a clean export of 5d1a176 or 4b31c74.
Run it with `PYTHONPATH=tests:. python new_control.py`. It passes on both commits and
both toolchains:
- On 5d1a176 it asserts that the declared new control is blocked with the "not
  verified by automation" text, and that a fresh request in a new conversation is
  blocked again.
- On 4b31c74 it asserts that the same candidate is eligible.
- On both commits it asserts that a test reporting the original's display, and the
  undeclared test, are eligible.

```python
"""A feature that adds the Team control and declares a UI check for it (Findings 1 and 2).

Run from the root of a clean export of 5d1a176 or 4b31c74:
    PYTHONPATH=tests:. python new_control.py
Scripted model, disposable Git repositories, the repository's own fictional orchard fixtures.
"""
import unittest

from rockflow import ui_observations
from rockflow.core import Stop
from rockflow.workspace import task_status
from test_ui_observations import BARE, FIXED, LABEL, SOURCE, UI_TEST, OrchardProject, added

FEATURE = "Add a Team filter to the Breakdown view so choosing a team lists only that team's tasks."
NEW = hasattr(ui_observations, "NEXT_STEP")  # True on 5d1a176, False on 4b31c74
# The same test, but on the original it reports what the page displays instead of "missing_control".
REPORTS_ORIGINAL = UI_TEST.replace('            browser.report(self, "missing_control")\n'
                                   '            self.fail(str(missing))\n',
                                   '            pass\n')
UNDECLARED = UI_TEST.replace("ROCKFLOW_UI_OBSERVATIONS", "OBSERVED")
assert REPORTS_ORIGINAL != UI_TEST and UNDECLARED != UI_TEST


class NewControl(OrchardProject):
    app = BARE

    def candidate(self, test, chat=None):
        if chat:
            self.chat = self.ws.create_conversation("orchard")["id"]
        run = self.checked(dict(path=SOURCE, old=BARE, new=FIXED), added(test), request=FEATURE)
        self.assertEqual(run["status"], "ready", run.get("error"))
        return run, self.ws.acceptance("orchard", run["id"], include_diff=True)

    def assert_blocked(self, run, report):
        self.assertEqual((report["eligible"], report["state"]), (False, "manual_preview"))
        with self.assertRaises(Stop):
            self.ws.accept("orchard", run["id"], run["commit"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_declared_new_control(self):
        run, report = self.candidate(UI_TEST)
        row = run["proof_of_fix"]["ui_behavior"]["observations"][LABEL]
        print("declared:", row["outcome"], row["baseline"]["reported"], row["candidate"]["reported"],
              "| eligible", report["eligible"], report["state"])
        self.assertEqual((row["outcome"], row["candidate"]["reported"]), ("missing_control", "displayed"))
        if not NEW:
            self.assertTrue(report["eligible"])
            return
        self.assert_blocked(run, report)
        detail = task_status(self.ws.view(self.chat)["turns"][-1], eligibility=report)["detail"]
        print("status:", detail)
        self.assertIn("not verified by automation", detail)
        self.assertIn("where the UI check can run on both versions", detail)
        # Follow the guidance: a new request from the target, in a new conversation. Blocked again.
        again, report = self.candidate(UI_TEST, chat=True)
        print("fresh request: eligible", report["eligible"], report["state"])
        self.assert_blocked(again, report)

    def test_test_reports_the_original_display(self):
        run, report = self.candidate(REPORTS_ORIGINAL)
        outcome = run["proof_of_fix"]["ui_behavior"]["observations"][LABEL]["outcome"]
        print("reports original:", outcome, "| eligible", report["eligible"])
        self.assertEqual((outcome, report["eligible"]), ("demonstrated", True))

    def test_undeclared(self):
        run, report = self.candidate(UNDECLARED)
        print("undeclared:", run["proof_of_fix"]["status"], "| eligible", report["eligible"])
        self.assertTrue(report["eligible"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

Output on 5d1a176, T2:
```
declared: missing_control missing_control displayed | eligible False manual_preview
status: A manual Preview check is listed: the UI behavior was not verified by automation. Leave this candidate unaccepted. Start a new request from the target branch where the UI check can run on both versions with the same fixture. Revising this candidate cannot clear the missing comparison.
fresh request: eligible False manual_preview
reports original: demonstrated | eligible True
undeclared: observed_pair | eligible True
Ran 3 tests ... OK
```
On 4b31c74 the first line ends `eligible True ready`.
