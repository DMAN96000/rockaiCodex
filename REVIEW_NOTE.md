# Review note: an unrelated passing test never unlocks a requested control move

For the reviewer of branch `review/rockflow-exact-candidate-diff`.

- Parent: `c22f9f3eee01d8be04fd78190cd71fb8ee17d247`
- Fix: `6a5d581d2bc9f626464634f2b4470b242724f2b6`, pushed and confirmed with `git ls-remote`.
- This note is the commit after the fix and changes nothing else.

## The blocker

With no registered UI probe, `c22f9f3` held a requested move or replacement only if a scan of the original's source
found the control's label as visible text. The scan read markup, label attributes, and `label=`/`text=` arguments. It
missed a positional label such as `st.button("Export")`.

So for the request "Add an Export shortcut in place of the one below it.", a caption-only test that failed before and
passed after made the candidate eligible for Accept, although Export was untouched. "Add an Export shortcut instead of
the Export button." did the same with both positional and keyword labels.

## What changed (`6a5d581`)

- **`rockflow/engine.py`: the requirement now covers every move or replacement.**
  - `ui_required` covers every request that `ui_requests` reads as a move or a replacement. Before, it applied only
    when a probe, a declared UI check, or the source scan found the label.
  - Without a probe, such a request is never verified. The candidate is kept with its exact patch, and Accept is
    withheld (the `ui_request_unverified` / manual-preview item).
  - If the model supplies no test at all, the run stops before approval with code `independent_observation_missing`.
    That code is not offered as Continue.
  - `SETUP_ACTION` (the generic "module.function" and regression-setup advice) is no longer appended for these
    requests.
- **`rockflow/ui_requests.py`: messages name the missing evidence and the UI check.**
  - `ORDINARY` says why an ordinary test cannot show a control.
  - `missing(req)` gives the exact missing-evidence text plus the UI-check correction: register a probe, or fix the
    probe's report.
  - `verify` and `describe` are reworded to match.
  - When a run is already stopped, `apply` removes `SETUP_ACTION` from the reason and adds the UI-check correction.
  - The source scan (`page_text`) now only adds where the label appears to the message. It decides nothing.
- **`rockflow/case_data.py`:** when a UI request is described, the approval question leaves out the generic unittest
  and regression-setup lines.
- **`INTEGRATION.md`:** the no-probe paragraph is rewritten.
- **`tests/test_layout_and_additive.py`: new Streamlit-style fixtures and four test classes.**
  - The fixtures are a stand-in `tests/streamlit.py`, plus a board written with `st.button("Export")` and one written
    with `st.button(label="Export")`.
  - `StreamlitWithoutAProbe` and `StreamlitKeywordWithoutAProbe` cover projects with no probe.
  - `StreamlitWithAProbe` and `StreamlitKeywordWithAProbe` cover projects with a probe.

Unchanged:
- The probe path.
- Protected checks.
- Independent review.
- The separate final Accept.
- Studio runner compatibility.
- Placement requests, which keep the previous rule.
- Preview.

## Fail before, pass after

The same new test file was run on a `git archive` of `c22f9f3` and on `6a5d581`. Results are on Python 3.13.

| Narrow regression test (each request is a subtest) | On `c22f9f3` | On `6a5d581` |
| --- | --- | --- |
| Positional label: "Add an Export shortcut in place of the one below it." | `True is not false`: Accept eligible | ok |
| Positional label: "Add an Export shortcut instead of the Export button." | `True is not false`: Accept eligible | ok |
| Keyword label: "...instead of the Export button." | `True is not false`: Accept eligible | ok |
| Keyword label: "...in place of the one below it." | Held, but the message lacks the missing-evidence text | ok |
| Move, put-instead-of and "Replace the Export button with..." (both label forms) | `KeyError: 'ui_behavior'`: blocked only incidentally, with generic unittest advice | ok |
| No test supplied (both label forms) | Generic "No eligible before-and-after regression case... What is missing" | ok: names the UI check |

The first two rows are the narrow behavioral regression. In total, the selection gave 6 failures and 6 errors on the
parent, and 13 OK on the fix.

These guards already passed on the parent and still pass:
- A valid Export move that keeps its click result is verified and accepted.
- An unrelated test does not count for the move when a probe exists.
- A caption change is accepted.
- A non-UI helper change (`open_count`) is accepted.

## Focused checks run

These cover 22 test files with an isolated `HOME` each. They are not the full suite, as instructed.

| Interpreter | Tests | Skipped | Exit codes |
| --- | --- | --- | --- |
| Python 3.13.18 + Git 2.43.0 | 655 OK | 149, all needing Streamlit, which this interpreter lacks | all 0 |
| Python 3.9.25 + Streamlit 1.50.0 + Git 2.43.0 | 655 OK | 0 | all 0 |

The 22 files:
- `test_layout_and_additive`, `test_ui_observations`, `test_early_stops`, `test_protected_expectations`
- `test_workspace`, `test_verification_workflow`, `test_options_journey`, `test_resume_blocked`
- `test_proof_reasons`, `test_refinements`, `test_subprocess_adapter`, `test_model_settings`
- `test_model_diagnostics`, `test_transient_recovery`, `test_dashboard_app`, `test_dashboard_view`
- `test_acceptance`, `test_actions`, `test_guidance`, `test_model_selection`
- `test_named_registration`, `test_regression_setup`

Demos: `python -m rockflow demo`, `python -m rockflow demo --weekly` and `python -m example.conversations.demo` each
exit 2 on both the parent and the fix. Their output is identical once run IDs and paths are normalized.

## Unverified and trade-offs

- **Not run (as instructed):** Git 2.25.1, the full suite, the Studio pilots, and any live TST run.
- **Code requests worded as "instead of" are now held on projects without a probe.**
  - Without a page to resolve against, RockFlow cannot tell a code replacement from a control replacement.
  - "Add a done check instead of counting every task in open_count." was Accept-eligible on `c22f9f3` and is now held,
    with its patch kept.
  - "Use a generator expression instead of the counting loop..." was blocked before and is still blocked; its message
    now names the UI check instead of unittest examples.
  - "Count only open tasks in open_count." is unchanged.
  - Registering a probe lets RockFlow tell such requests apart from controls.
- **Open gap: placement wording for an existing control.** "Add the Export button above the task table." with a
  caption-only test is still Accept-eligible on both the parent and the fix. Wording such as "Add a constant above the
  class" is shared with code requests, so this was left out of scope rather than patched with another wording rule.
- **One model call before the no-test stop.** The model is still asked once for a test before that stop, as before.

## Live validation still needed

1. **Studio project with no probe:** ask to move or replace an existing Export button. Supply a candidate whose only
   passing test is unrelated. Confirm:
   - Accept is withheld.
   - The message names control, location and action, and points to the UI check.
   - The downloaded patch matches Git.
2. **The same project with its probe registered:** confirm that a valid move which keeps the click result still
   reaches Accept.
