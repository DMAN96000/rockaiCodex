# RockFlow update index

This documentation branch keeps the runnable public application at the exact `review/rockflow-public-export` baseline listed below. Git establishes source and ancestry. The verification records distinguish local fixtures, AppTests and hosted checks. Use the [Studio checklist](STUDIO_CHECKLIST.md) to record what the running Preview actually loads and does.

## Public source map

| Item | Status | Exact source and scope |
| --- | --- | --- |
| Public application and Codex features | Runnable public baseline | [`c5b8d42f9044c7de74189348645f89f90f74a40d`](https://github.com/DMAN96000/rockaiCodex/commit/c5b8d42f9044c7de74189348645f89f90f74a40d) adds the Steady Polish reference to the audited app tree at [`bfa04a26961903e03a076ad783284048181768d0`](https://github.com/DMAN96000/rockaiCodex/commit/bfa04a26961903e03a076ad783284048181768d0). Its parent [`19bcdaee74c0fd728ef6c699bb097a2085f46a83`](https://github.com/DMAN96000/rockaiCodex/commit/19bcdaee74c0fd728ef6c699bb097a2085f46a83) already contains the integrated PNG handoff fixes. |
| Regression Studio pilot | Runnable synthetic pilot and candidate for selective integration | [`820a03a86571ddfbe9c0ed92890c768dc16a69c1`](https://github.com/DMAN96000/rockaiCodex/commit/820a03a86571ddfbe9c0ed92890c768dc16a69c1). The original-source failure and candidate pass use the same named example. Approval binds check execution to the displayed candidate tree. Acceptance remains a separate decision. Start with the pinned [Studio pilot guide](https://github.com/DMAN96000/rockaiCodex/blob/820a03a86571ddfbe9c0ed92890c768dc16a69c1/STUDIO_PILOT.md) and [verification record](https://github.com/DMAN96000/rockaiCodex/blob/820a03a86571ddfbe9c0ed92890c768dc16a69c1/VERIFICATION.md#source-change-dashboard-pilot). |
| Regression hardening | Included predecessor | [`ef5c24f03ceb261ad90b0a452168c6501d87888f`](https://github.com/DMAN96000/rockaiCodex/commit/ef5c24f03ceb261ad90b0a452168c6501d87888f) is the pilot's direct parent. It binds readiness to complete output, named test identities and reviewed check inputs. |
| Initial regression testing | Included predecessor | [`0ce10df241c4a7c80b8a5836ab24fea4c5247351`](https://github.com/DMAN96000/rockaiCodex/commit/0ce10df241c4a7c80b8a5836ab24fea4c5247351) adds project-approved literal examples and per-candidate evidence. Its hardening and Studio pilot descendants supersede it as standalone integration targets. |
| Claude Steady Polish | Public reference for selective porting | The [sanitized patch and compatibility notes](claude/c2-steady-polish/README.md) were published at [`c5b8d42f9044c7de74189348645f89f90f74a40d`](https://github.com/DMAN96000/rockaiCodex/commit/c5b8d42f9044c7de74189348645f89f90f74a40d). Quiet and Basalt previews, keep/reset, and legacy-theme behavior are the distinct candidates. The patch targets `19bcdaee`, overlaps the current toolbar and reply behavior, and fails a direct apply check on the current public application. |
| Older Claude layout exploration | Reference-only | [`01c5a63321a2ac3425b5805d0abbaba11fc825c4`](https://github.com/DMAN96000/rockaiCodex/commit/01c5a63321a2ac3425b5805d0abbaba11fc825c4) supplies the [eight local mockup views](claude/c2-layouts/prototype.html). The [C2 application port](https://github.com/DMAN96000/rockaiCodex/commit/37808203bb56ece1cebc0312bd633e685d389b8c) is already in the baseline ancestry. |
| Older PNG verification handoff | Report-only | [`6a60c60ea12233bcf6508e6d8178fff28eb87152`](https://github.com/DMAN96000/rockaiCodex/commit/6a60c60ea12233bcf6508e6d8178fff28eb87152) adds a handoff report to the reviewed PNG base. The baseline already carries that base's code. |
| New Claude Design Lab | Runnable offline gallery and design reference | [`f09a28f028702cb8b492a0949e67ad2bd6e1bf59`](https://github.com/DMAN96000/rockaiCodex/commit/f09a28f028702cb8b492a0949e67ad2bd6e1bf59) provides twenty-five fictional dashboard concepts in a [self-contained gallery](https://github.com/DMAN96000/rockaiCodex/blob/f09a28f028702cb8b492a0949e67ad2bd6e1bf59/design/lab/index.html). Download the HTML to view it locally. The branch history adds only `design/lab/` since its base [`9b5fefab055c15d00ee522e737959ce3342fd050`](https://github.com/DMAN96000/rockaiCodex/commit/9b5fefab055c15d00ee522e737959ce3342fd050). The [lab guide](https://github.com/DMAN96000/rockaiCodex/blob/f09a28f028702cb8b492a0949e67ad2bd6e1bf59/design/lab/README.md) records simulated behavior and design limits. |
| Sonnet consolidation | Pending source verification | Parallel work is in progress. Wait for its exact public ref, compare its actual diff to the public baseline and the pilot chain, and check its test evidence before deciding which pieces to port. |

The pinned Design Lab gallery registered all 25 concepts in local Chromium. Its preview, A/B and contact-sheet routes loaded without external requests or page errors.

### Regression dependency chain

The verified ancestry is `c5b8d42 → 0ce10df → ef5c24f → 820a03a`. The [full baseline-to-pilot diff](https://github.com/DMAN96000/rockaiCodex/compare/c5b8d42f9044c7de74189348645f89f90f74a40d...820a03a86571ddfbe9c0ed92890c768dc16a69c1) covers the engine, dashboard, check and model contracts, project registration, recorded evidence, and fixtures. Compare the workspace against the hardening parent before assessing just the last commit.

- The [last commit's actual runtime delta](https://github.com/DMAN96000/rockaiCodex/compare/ef5c24f03ceb261ad90b0a452168c6501d87888f...820a03a86571ddfbe9c0ed92890c768dc16a69c1) touches `engine.py`, `verification.py`, `core.py`, `case_data.py`, `onboarding.py` and `dashboard/app.py` under `rockflow/`.
- The predecessors supply the literal case harness and supporting engine, model, configuration, item-binding, workspace and dashboard view contracts. Reconcile those interfaces and the existing Git snapshot and diff methods if the copy predates the hardening parent. The pilot adds no new runtime dependency on that parent.
- The local fixture uses a project-approved case file and mandatory unittest discovery. Confirm the command runner separately from the model adapter. A custom check runner must establish complete capture of its approved command and evidence before readiness. A passing exit alone is insufficient. Mandatory pytest comparison and hosted Studio compatibility remain outside the verified pilot scope.

For this index, six pilot contract tests and four dashboard AppTests passed at `820a03a` on Python 3.9.25, Git 2.25.1 and Streamlit 1.50.0. The dashboard cases cover the app-file and notebook entry points with synthetic data.

The earlier [acceptance preview](https://github.com/DMAN96000/rockaiCodex/commit/be2bba6e2bd298ecf11ca71aa22c7ebccd31f6d3), [run status](https://github.com/DMAN96000/rockaiCodex/commit/ee079639f54959978b3d5b65508bed5937548195), [research evidence](https://github.com/DMAN96000/rockaiCodex/commit/bb211bfbcbb443b6043468599fa82d6298faabf7) and [conversation finish](https://github.com/DMAN96000/rockaiCodex/commit/ee5d0141dc68e164ea2e8cbb0b74ff33248ed430) review tips are already ancestors of the public baseline.

### Published Codex capabilities

The five source commits below are local provenance. The public baseline has the integrated implementation, with the runnable paths shown here.

| Capability | Local source SHA | Public path and status |
| --- | --- | --- |
| Run Diagnostics | `e3f82bc34a9466604ab6b96bb97e426bf25ad54e` | [Bundle formatter](../../rockflow/troubleshooting.py) and [dashboard UI](../../rockflow/dashboard/app.py). The pinned public UI uses **Details → Copy troubleshooting bundle**. |
| Quality benchmark | `434cc8f15f19e8aa87050b034e0a45d60646453d` | [Offline benchmark](../../example/quality/README.md) with synthetic fixtures, fixed prompts and blind pairwise judging. Run it locally before interpreting any separately approved live comparison. |
| Check and project setup cleanup | `626fa50d101cc1113cd4d6304a57fe33a204ff3d` | [Registration](../../rockflow/onboarding.py) and [check evidence](../../rockflow/verification.py). Shared implementation on the public baseline. |
| Read-only Reviews | `af78e525c02a777640caf2355118f50c121c3cd0` | [Review presets](../../rockflow/reviews.py) and the common dashboard answer renderer. Four explicit presets start read-only review chats. |
| Continuing conversation | `67a21bf3d25e750222756cf8efb01132ac974107` | [Follow-up references](../../rockflow/continuity.py) and [browser fixture](../../tests/browser_continuity.py). Earlier cited evidence stays accessible and changed source is read again when required. |

**Work-side diagnostics status.** The operator reported porting Run Diagnostics in `rockflow-copy`. Treat that as a workspace report. Final **Run Diagnostics** label and click-path verification in the actual App Preview, and the private runner's transport and usage evidence, are still pending. Record the displayed label and observed fields. Preserve missing usage as unknown.
