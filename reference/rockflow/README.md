# RockFlow source catalog

Start with the [verified update index](UPDATE_INDEX.md) and the [Studio implementation checklist](STUDIO_CHECKLIST.md) to compare candidates and record work in a disposable copy.

The working application is the tested tree at `fd4b099c3f95b5552589c6318eff962ada4c10f8`. This directory contains design references for comparison and selective porting. The application does not load these files.

## Claude dashboard concepts

The [interactive dashboard prototype](claude/c2-layouts/prototype.html) is the exact offline HTML from `review/c2-dashboard-prototype` at `01c5a63321a2ac3425b5805d0abbaba11fc825c4`. Open the HTML in a browser to switch between variants using fictional projects, chats and run states. The public source also contains the original walkthroughs. [Prototype source and notes](https://github.com/DMAN96000/rockaiCodex/tree/01c5a63321a2ac3425b5805d0abbaba11fc825c4/design/dashboard/layouts)

| Variant | Status | What to compare or port |
| --- | --- | --- |
| [A · Chat-first sidebar](claude/c2-layouts/prototype.html#layout=a) | Alternate mockup | Left project rail and compact navigation for narrow widths. |
| [B · Command bar](claude/c2-layouts/prototype.html#layout=b) | Alternate mockup | Shallow toolbar and keyboard jump palette. |
| [C · Run workspace](claude/c2-layouts/prototype.html#layout=c) | Prototype family | Project tabs, a dedicated Run panel and the compact drawer. |
| [C1 · Split pane](claude/c2-layouts/prototype.html#layout=c1) | Alternate mockup | Resizable run pane and grouped sections. |
| [C2 · Compact rail](claude/c2-layouts/prototype.html#layout=c2) | Selected concept with a runtime port | Details drawer dismissal and focus, with the current runtime as the behavior baseline. |
| [C3 · Expandable workspace](claude/c2-layouts/prototype.html#layout=c3) | Alternate mockup | Expand and restore a reading pane for long evidence or diffs. |
| [C4 · Separate Settings page](claude/c2-layouts/prototype.html#layout=c4) | Alternate mockup | Full-page Settings and a run-only sidebar. |
| [C5 · Evidence tiles](claude/c2-layouts/prototype.html#layout=c5) | Alternate mockup | Expandable evidence tiles, pinned next action and an Appearance matrix. |

The original application port, `ui/c2-integrated` at `37808203bb56ece1cebc0312bd633e685d389b8c`, is already an ancestor of the tested app. The earlier `ui/conversation-finish` at `ee5d0141dc68e164ea2e8cbb0b74ff33248ed430` is also in its history. The checkout includes the [earlier dashboard mockup](../../design/dashboard/dashboard.html) and [C2 screenshots](../../design/dashboard/c2-integrated/). [C2 application port](https://github.com/DMAN96000/rockaiCodex/commit/37808203bb56ece1cebc0312bd633e685d389b8c)

The saved Claude export `rockflow-c2-ui.patch`, Library version 0, has SHA-256 `06d41a7449b00c36b6984990241ae1667710c43d6491b0008140568ecadc9675`. Its compatible polish is integrated in the [dashboard](../../rockflow/dashboard/app.py), [Settings](../../rockflow/dashboard/settings_page.py) and [layout styles](../../rockflow/dashboard/style.css). The app puts **All projects** at the start of the Settings row, puts the Add project and Add model controls before their lists, folds long prose while leaving actions and Details visible, and shows the recorded model and step. The catalog keeps a single application implementation. The static C2 mockup predates this toolbar alignment.

The later [Claude C2 Steady Polish reference](claude/c2-steady-polish/README.md) includes a [sanitized source patch](claude/c2-steady-polish/rockflow-c2-steady-polish-public.patch) for the Quiet and Basalt appearance workflow. The patch targets its original base. Use the compatibility notes to port selected behavior to the current app.

## Claude diagnosis concept

The [Step 3 brief](claude/step-3-diagnosis/BRIEF.md) is the exact public brief from `claude/fervent-darwin-7hix6c` at `6a5f42ba33b86705ab917162aa31e3c58975713d`. It proposes evidence that distinguishes competing explanations and describes two fictional fixtures. The source branch contains the fixtures, grader and probe. There is no Step 3 engine implementation in that branch. Compare its separation criteria with the current evidence rules before deciding whether to port it. [Diagnosis fixtures and probe](https://github.com/DMAN96000/rockaiCodex/tree/6a5f42ba33b86705ab917162aa31e3c58975713d/example/diagnosis)

## Codex work in the application

| Source commit | Status | Inspect or reuse |
| --- | --- | --- |
| `e3f82bc34a9466604ab6b96bb97e426bf25ad54e` | Integrated | [Run diagnostics](../../rockflow/troubleshooting.py) for recorded activity, timing and transport evidence in the existing bundle. |
| `434cc8f15f19e8aa87050b034e0a45d60646453d` | Integrated as an offline tool | [Quality benchmark](../../example/quality/README.md) for source and screenshot cases, data-driven comparisons and blind judging. Regenerate the simulated report with the documented demo. |
| `626fa50d101cc1113cd4d6304a57fe33a204ff3d` | Integrated | [Project check setup](../../rockflow/onboarding.py) and [check evidence](../../rockflow/verification.py) share existing behaviors. |
| `af78e525c02a777640caf2355118f50c121c3cd0` | Integrated | [Read-only Reviews](../../rockflow/reviews.py) has four presets and uses the same answer renderer as ordinary chat. |
| `67a21bf3d25e750222756cf8efb01132ac974107` | Integrated | [Continuing conversation](../../rockflow/continuity.py) and [synthetic replay](../../tests/browser_continuity.py) cover a narrow follow-up, changed evidence and older chats. |

The standalone Codex patches describe the same five inputs. The saved `rockflow-consolidated-review.patch` reproduces the working app commit above. The saved `rockflow-consolidation-inventory.md` records the ref comparison and verification. `review/png-tst-integrated` at `6a60c60ea12233bcf6508e6d8178fff28eb87152` is a handoff report over the reviewed base. [Report-only commit](https://github.com/DMAN96000/rockaiCodex/commit/6a60c60ea12233bcf6508e6d8178fff28eb87152)

## Requested variants without an obtainable implementation

The GitHub refs, coding checkout and available RockFlow exports did not identify exact deliverables for the later `ui/modular-workspace` or `ui/design-playground` requests. The Steady Polish implementation is available as the separate reference above.

> Identify the exact commit, branch, or files for each later RockFlow UI variant you implemented. Compare them with this checkout and list the missing behaviors or artifacts. Leave work-side configuration, model wiring, company data and credentials out. If Dylan separately authorizes publication, put only the approved generic missing work on a new review branch. Keep the working application and main intact.
