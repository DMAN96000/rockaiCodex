# Piloting regression verification in a detached dashboard copy

Start with a disposable copy and the synthetic reading-room project. Resolve the review commit supplied with the handoff and record its Git tree. The pilot is a small delta from `ef5c24f03ceb261ad90b0a452168c6501d87888f`. Compare that parent with the detached copy before porting.

## Reconcile the runtime

| Public path | Behavior to reconcile in the copy |
| --- | --- |
| `rockflow/engine.py` | Evidence eligibility, one bounded request for an example, exact-tree approval, verification and separate acceptance. Preserve the selected item's authorized paths and the complete diff check. |
| `rockflow/verification.py` | Discovery eligibility, named outcomes and diagnostics, paired evidence, protected original assertions and conservative classification for changes to existing Python behavior. |
| `rockflow/core.py`, `rockflow/case_data.py` | Capture contract, declared pytest detection, preflight, and the pinned harness's literal-input policy. |
| `rockflow/onboarding.py` | Generate buffered verbose discovery for new unittest registrations. An existing project keeps its saved command. |
| `rockflow/dashboard/app.py` | Show the source and any test changes for the exact tree, then offer **Approve this candidate to run checks**. Preserve the existing acceptance controls. |

These six files contain the runtime delta from the parent. No new runtime dependency is needed on that base. The engine uses the standard library and Git. The dashboard tests use Streamlit 1.50.0. If the copy predates the parent, first compare the owner's literal case schema, `rockflow/git.py` snapshot/diff/overlay methods, `rockflow/items.py` option binding, `rockflow/configure.py` registration, and `rockflow/workspace.py` and `rockflow/dashboard/view.py` records and preflight. Reconcile any missing interfaces against the reviewed parent. Use the host's existing launcher, integration settings and adapter wiring. A whole-file replacement can discard host changes.

## First check in Studio

Trace the active dashboard's change entry to its check runner by reading the code. Public `rockflow/conversation.py:project` constructs `Engine`; without an injected command runner it uses `LocalRunner`. The project model adapter is a different interface. Record the loaded source paths, Git revision and selected project's registered argv. Use the synthetic project for the first execution.

An injected command adapter must execute the approved check in the supplied snapshot, respect its timeout, return its exit code, actual argv and complete combined output, and set the boolean `Result.output_complete=True` only after capture completes. The evidence limit is 1 MiB. Incomplete, oversized, or ambiguous inventories block verification. Inspect an actual baseline record for the check identity, pinned revision, executed argv, parsed test identities and `inventory_complete`. A declared adapter or a passing exit code alone cannot establish compatibility. The synthetic tests exercise the public local runner.

From the reviewed checkout, using an existing approved environment:

```sh
python -m unittest discover -s tests -p test_studio_pilot.py -v
python -m unittest discover -s tests -p test_dashboard_app.py -k test_pilot -v
```

The fixture is in `tests/test_studio_pilot.py`. It builds a real temporary Git project using `example/dashboard/fixture.py`, a scripted model, and the owner harness in `tests/test_literal_regressions.py`. The catalogue example expects `blue  moon` to match `Blue Moon`. Streamlit AppTest exercises both public entry wrappers. Confirm test discovery and inspect the counts for skips.

| Input or decision | Expected observation |
| --- | --- |
| Normalize repeated spaces in existing source, with a passing original suite and no eligible example | A specific evidence blocker. No candidate check invocation or execution approval prompt. |
| Same change with the owner harness and writable case file | One bounded replan adds the case. The complete source-plus-example diff awaits a single execution approval for its final tree. |
| Approve that tree | The original source plus the example fails the named assertion. The same case passes on the candidate. Ready records the compared revisions. The target head still equals the original. |
| Change executable source after a failed approved check | A fresh tree requires fresh approval. The previous decision cannot authorize it. |
| Accept a ready candidate | The separate acceptance action updates the synthetic target to the reviewed commit. |

## Coverage boundaries

Mandatory direct unittest discovery supports per-method continuity. A required named method must actually pass. An uncollected module, unresolved output, a missing method or a newly skipped baseline success blocks readiness. New registrations use `-v -b`; ordinary warning and logging formats in an existing unbuffered registration are supported. Unknown interleaving reports available unresolved identities. An owner can deliberately change their saved registration to use buffering.

For an ambiguous request changing existing Python source under supported mandatory discovery, the pilot requires repair evidence. Explicit feature and refactor requests retain their own evidence rules. Identity comparisons cannot detect every fixture row or weaker assertion hidden inside an unchanged method. Registered literal examples each have their own identity. A mandatory pytest suite has no stable comparison implementation in this pilot. Custom checks can report their own results and need a supported comparison to demonstrate a repair. Existing protected baseline expectations that legitimately need to change go through the project's own review, followed by a new run on the accepted revision.

Unattended execution remains limited to pinned project code and registered literal inputs. Unattended execution of ordinary source would need a separately company-approved isolated job with pinned tooling and input/output attestation, no inherited credentials or network access, restricted filesystem access and enforced resource limits. That capability and hosted Studio behavior require independent validation.
