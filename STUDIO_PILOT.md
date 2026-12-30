# Piloting regression verification in a detached dashboard copy

To install or update RockFlow itself, use [SELF_UPDATE.md](SELF_UPDATE.md). This page covers only the earlier pilot.

## Named assertions with an active registration

The full configured unittest check still collects its registered examples. A narrowed comparison runs the reviewed test module on the pinned original source and the exact candidate. An existing protected owner assertion can also supply evidence when its original failure becomes a pass, even when the suite has registered examples. Approval to execute a candidate and acceptance into the project remain separate.

For the supported comparison, RockFlow reads the actual failing assertion location from complete runner output and the corresponding tracked source. It can trace simple `self.assertEqual` observations to a directly imported project function. Proof identifies the observation and the Accept dialog displays its limits. A passing incidental test, an unrelated failure or an unrecognized observation cannot establish a registered project's bug fix. A count assertion compares counts. A feature may proceed with an explicit coverage gap, and a behavior-preserving refactor with a changed assertion shows an orange warning. Complex helpers, ambiguous request language and legacy harnesses can leave coverage unverified. A custom runner without trustworthy, complete unittest identities and snapshot-local traceback locations cannot supply this attribution.

Activation uses a local POSIX helper. TERM, HUP, INT or closure of its owner pipe allow it to release guards it still owns. Once a settings transaction begins, the helper keeps the checkout pinned until its owner finishes or exits. A killed helper or disputed lock leaves the checkout blocked. Ask the repository owner to inspect the paths shown and compare the destination ref, index and working files. An interrupted **Accept** can advance the ref before updating the checkout. An interrupted **Activate** can leave the registration already saved. A saved registration and a usable checkout are separate observations.


Start with a disposable copy and the synthetic reading-room project. Resolve the review commit supplied with the handoff and record its Git tree. The pilot is a small delta from `ef5c24f03ceb261ad90b0a452168c6501d87888f`. Compare that parent with the detached copy before porting. The evidence statement described below is a further delta from `820a03a86571ddfbe9c0ed92890c768dc16a69c1`.

## Native regression setup

Activation requires a POSIX host with working advisory directory locks. The setup change starts at `23b9b62d3c6abb9277cc4baa4d52aae117a99fc8`. In a disposable copy already carrying that pilot, reconcile the new `rockflow/regression_setup.py`, `rockflow/setup_examples.py` and `rockflow/dashboard/setup_panel.py`. The remaining runtime changes are the active-project entry point in `rockflow/dashboard/app.py`, the status copy in `rockflow/dashboard/view.py` and `rockflow/case_data.py`, the expected-value settings write in `rockflow/configure.py`, and the optional destination-ref lock in `rockflow/git.py`. The setup engine reuses the project's runner, exact-tree approval, independently reviewed candidate, and separate Git acceptance. There is no new package or notebook cell to install. Preserve the host's adapter wiring and launcher when reconciling these changes.

Start with the fictional project in `tests/test_regression_setup.py`. When a task of the project stops and names it, choose **Set up regression testing** there and enter “Editing an existing initiative keeps one record instead of creating a duplicate.” The proposal shows the start commit, source operation, existing assertion, example, candidate diff and exact registration. Its test input is `row-1` and its expected record count is `1`. The original project and registration stay untouched while this proposal waits.

1. **Approve this setup candidate to run checks** runs the original assertion and the new named smoke case on their respective snapshots. Require complete per-method output from the configured runner. A missing, skipped, empty, failed or incomplete smoke stops setup.
2. **Accept verified setup files** advances the configured project branch to the reviewed commit. **Activate reviewed registration** saves the approved check and write scope against that exact clean checkout. If the settings write is interrupted after Git acceptance, choose **Finish regression setup** on the project page and retry activation. An exact existing harness and seed can use registration-only activation after the checks pass.
3. Ask for the ordinary repair “Fix editing an existing key with different letter case creating a duplicate.” The synthetic model proposes the literal `ROW-1` and expected count `1`, plus a source change. Approve that exact repair tree to see the same named case fail on the original source and pass on the candidate. The separate acceptance action still controls the target branch.

This pilot handles a visible mandatory direct unittest discovery check, or can propose the onboarding detector's unittest command when the project has no checks. Review the proposed interpreter in that case. The setup supports a tracked assertion calling a project data function with fixed literal arguments and one final text argument. Its result must be text or an integer, optionally obtained by taking the length. The model can select that assertion, propose a bounded input and expected result for the same operation, or request clarification. The harness template and command come from RockFlow. Test helpers, arbitrary host services, custom test frameworks and applications without a suitable tracked assertion need a project-specific test seam. A passing smoke establishes only the shown behavior for that input and revision.

For independent review, run `python -m unittest discover -s tests -p test_regression_setup.py -v` with the supported Streamlit installed. Include the app and notebook journeys. Check that changing the draft, destination, project identity or settings denies the old action, that the named method must actually run, and that acceptance without activation leaves the old registration in place. Exercise the public synthetic workflow before considering a host port.

### Repair a protected existing registration

On top of `3a74fccf18c1849d4c555adbe8ea555034972313`, reconcile `rockflow/setup_repair.py` with the existing setup engine and dashboard panel. A task that needs the registered examples offers **Repair regression setup** when they are ineligible for edits. Analysis and read-only reviews remain available. A fix that needs those examples explains the blocker when requested.

The supported project has one visible mandatory unittest discovery check and nonempty, tracked literal examples under `tests/`. Its registered harness reads that file with a literal pathlib expression in `json.loads(...read_text())`, directly or through one single-use module constant. The candidate moves the same Git blob to a free project-root filename and changes only that path expression in the harness. Review the complete diff and proposed registration. Only the exact JSON destination may be added to the read and write scopes. Approval runs every registered named example against the old and new locations and compares the full inventory. File acceptance and registration activation are separate actions. A new chat can use the activated settings for an ordinary fix.

A matching accepted repair can finish activation with the old registration after an interrupted write. Local-only or missing examples, an occupied destination, a changed revision and ambiguous readers stop the repair. The synthetic app and notebook journeys are in `tests/test_regression_setup_repair.py`.

## Reconcile the runtime

| Public path | Behavior to reconcile in the copy |
| --- | --- |
| `rockflow/engine.py` | Evidence eligibility, one bounded request for an example, exact-tree approval, verification and separate acceptance. Preserve the selected item's authorized paths and the complete diff check. |
| `rockflow/verification.py` | Discovery eligibility, named outcomes and diagnostics, paired evidence, protected original assertions and conservative classification for changes to existing Python behavior. |
| `rockflow/core.py`, `rockflow/case_data.py` | Capture contract, declared pytest detection, preflight, and the pinned harness's literal-input policy. Since `820a03a`: the plain-language evidence setup (`evidence_setup`) and the statement read before approval (`evidence_statement`). |
| `rockflow/onboarding.py` | Generate buffered verbose discovery for new unittest registrations. An existing project keeps its saved command. |
| `rockflow/dashboard/app.py`, `rockflow/dashboard/view.py`, `rockflow/workspace.py` | Offer compact project-level regression settings. Explain missing evidence when a fix needs it. For the exact tree, show what the approved run can show (or that no before-and-after case exists and why) and why it replaces an earlier checked candidate, then the source and any test changes, then offer **Approve this candidate to run checks**. Offer no Continue for a stop that missing setup causes. Preserve the existing acceptance controls. |

The first six files contain the runtime delta from the parent; the delta from `820a03a` is in `rockflow/engine.py`, `rockflow/case_data.py`, `rockflow/workspace.py`, `rockflow/dashboard/app.py` and `rockflow/dashboard/view.py`. No new runtime dependency is needed on that base. The engine uses the standard library and Git. The dashboard tests use Streamlit 1.50.0. If the copy predates the parent, first compare the owner's literal case schema, `rockflow/git.py` snapshot/diff/overlay methods, `rockflow/items.py` option binding, `rockflow/configure.py` registration, and `rockflow/workspace.py` and `rockflow/dashboard/view.py` records and preflight. Reconcile any missing interfaces against the reviewed parent. Use the host's existing launcher, integration settings and adapter wiring. A whole-file replacement can discard host changes.

## First check in Studio

Trace the active dashboard's change entry to its check runner by reading the code. Public `rockflow/conversation.py:project` constructs `Engine`; without an injected command runner it uses `LocalRunner`. The project model adapter is a different interface. Record the loaded source paths, Git revision and selected project's registered argv. Use the synthetic project for the first execution.

An injected command adapter must execute the approved check in the supplied snapshot, respect its timeout, return its exit code, actual argv and complete combined output, and set the boolean `Result.output_complete=True` only after capture completes. The evidence limit is 1 MiB. Incomplete, oversized, or ambiguous inventories block verification. Inspect an actual baseline record for the check identity, pinned revision, executed argv, parsed test identities and `inventory_complete`. A declared adapter or a passing exit code alone cannot establish compatibility. The synthetic tests exercise the public local runner.

From the reviewed checkout, using an existing approved environment:

```sh
python -m unittest discover -s tests -p test_studio_pilot.py -v
python -m unittest discover -s tests -p test_dashboard_app.py -k test_pilot -v
python -m unittest discover -s tests -p test_verification_workflow.py -v
python tests/workflow_audit.py
```

The fixture is in `tests/test_studio_pilot.py`. It builds a real temporary Git project using `example/dashboard/fixture.py`, a scripted model, and the owner harness in `tests/test_literal_regressions.py`. The catalogue example expects `blue  moon` to match `Blue Moon`. Streamlit AppTest exercises both public entry wrappers. Confirm test discovery and inspect the counts for skips.

`tests/test_verification_workflow.py` repeats the workflow on two other fictional projects built by `tests/workflow_apps.py`: a metrics board whose team filter is case-sensitive, and an initiatives tracker whose status view does not accept the label people see. One change starts from a direct request and one from a selected recommendation. `tests/workflow_audit.py` prints each human step and the text the dashboard then shows; it asserts nothing and needs Streamlit.

| Input or decision | Expected observation |
| --- | --- |
| Open a project with no registered example file | The project offers setup. Read-only conversations start normally. |
| Normalize repeated spaces in existing source, with a passing original suite and no eligible example | A specific evidence blocker that names what is missing. No candidate check invocation, execution approval prompt or Continue button. |
| A feature-worded change to existing source in the same project | The approval card states above its button that no before-and-after case covers the change, and what is missing. |
| Same change with the owner harness and writable case file | One bounded replan adds the case. The approval card names the recorded example, its input and expected result. The complete source-plus-example diff awaits a single execution approval for its final tree. A feature-worded change to existing source is asked once for an example too, and goes on without one if the model declines. |
| Approve that tree | The original source plus the example fails the named assertion. The same case passes on the candidate. Ready records the compared revisions. The target head still equals the original. |
| Change executable source after a failed approved check | A fresh tree requires fresh approval. The previous decision cannot authorize it. The new card names the earlier tree and the example that did not pass. |
| No revision passes its approved check | The run stops and names the check, its exit code and the example that did not pass. No commit, and nothing to accept. |
| Type text at an approval | Refused with the way forward. The candidate keeps waiting for its exact tree. |
| Accept a ready candidate | The separate acceptance action updates the synthetic target to the reviewed commit. |

## Coverage boundaries

Mandatory direct unittest discovery supports per-method continuity. A required named method must actually pass. An uncollected module, unresolved output, a missing method or a newly skipped baseline success blocks readiness. New registrations use `-v -b`; ordinary warning and logging formats in an existing unbuffered registration are supported. Unknown interleaving reports available unresolved identities. An owner can deliberately change their saved registration to use buffering.

For an ambiguous request changing existing Python source under supported mandatory discovery, the pilot requires repair evidence. Explicit feature and refactor requests retain their own evidence rules. Identity comparisons cannot detect every fixture row or weaker assertion hidden inside an unchanged method. Registered literal examples each have their own identity. A mandatory pytest suite has no stable comparison implementation in this pilot. Custom checks can report their own results and need a supported comparison to demonstrate a repair. Existing protected baseline expectations that legitimately need to change go through the project's own review, followed by a new run on the accepted revision.

Unattended execution remains limited to pinned project code and registered literal inputs. Unattended execution of ordinary source would need a separately company-approved isolated job with pinned tooling and input/output attestation, no inherited credentials or network access, restricted filesystem access and enforced resource limits. That capability and hosted Studio behavior require independent validation.

## What an unattended source check would need

Nothing in this repository shows what a hosted Studio can run. The public dashboard path has no command-runner setting: `rockflow/conversation.py:project` builds `Engine` without one, so every check goes to `LocalRunner` under the dashboard's own account. Three things are missing, in order, and only the first is a question about the host.

1. **A host capability.** A company-approved job that the dashboard's process can start by program and wait for, which takes a directory of files and a fixed argument list, runs it with no inherited credentials or environment, no network, a filesystem limited to that directory and scratch space, enforced time and memory limits and a pinned interpreter image, and returns the exit code, the complete combined output and a digest of the input it ran.
2. **A command adapter outside this repository** that wraps the job as `run(check, cwd) -> Result`, with `Result.output_complete=True` only after the whole output arrived, and a host entry point that passes it to `Engine(settings, model, runner=...)`.
3. **A decision about the execution gate.** `Engine._check_permitted` asks for the exact tree's approval whatever the runner is. Letting an attested isolated runner stand in for that approval changes a safeguard and is the project owner's decision. This branch does not make it.

The smallest proof of the first two is the metrics change in `tests/workflow_apps.py`: one changed line in `metrics_board/filters.py` and one example, `{"id": "lowercase_team", "input": "growth", "expected": "Signups, Activation"}`. `python tests/workflow_audit.py --proof DIR` writes it as two plain directories and runs nothing. Run the registered argv (`python -m unittest discover -v -b -s tests`) through the adapter in each. The original source with the example must exit 1 and report the method `test_team_filter_examples.TeamFilterExamples.test_lowercase_team` as `FAIL`. The changed source with the same example must exit 0 and report it as `ok`. Both must report complete output. `RunnerProofTests` asserts that pair of exit codes and outcomes for the same two directories on the public local runner, and `test_direct_request_assembles_the_example_and_asks_once` asserts it through the engine. The files are fictional and use only the standard library.


### Activation recovery and assertion scope

The local POSIX pilot requires `rockflow/activation_guard.py` beside `rockflow/git.py`. The helper holds Git's index, HEAD and destination-ref lock names during the settings write. Closing its private pipe, including when the dashboard is killed, releases its own guards. Reopen setup on the same project and accepted commit. Before the settings write, the panel offers activation again. After the write, it displays the verified receipt once Git is available. Setup never takes over an existing lock using a PID, age, reboot or hostname. If the helper itself dies, a host loses power, or ownership changes, the panel directs the repository owner to inspect the checkout. A project on a shared filesystem requires independent verification of its Git locking semantics.

For native setups, inspect the assertion in the proposal, exact-tree approval and proof. A generated count check compares only the length returned by its named function on the displayed fixture and input. It cannot establish that a field changed or an edit persisted. The engine recognizes the complete pinned harness bytes and records its Git blob and both revision identities. Other registered harnesses can report collected example outcomes with unknown request coverage. An independently paired registered example is labeled **Registered example demonstrated**. Where the native example is the only evidence and the candidate changes another operation, the run stops before approval and identifies the missing project assertion. Free-form intent and arbitrary custom harness semantics have no general automatic binding.

To retest in a disposable public checkout, run `PYTHONPATH=.:tests python -m unittest test_pilot_recovery test_pilot_scope test_regression_setup test_regression_setup_repair`. The interruption tests kill processes only inside temporary synthetic fixtures. The dashboard and notebook journeys use separate execution approval, file acceptance and registration activation. Studio deployment, private adapters and shared storage were outside the local pilot.
