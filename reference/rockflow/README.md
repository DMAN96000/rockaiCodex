# RockFlow source catalog

One place to see what exists, what runs, and what could be ported later. The application does not load
anything under `reference/`.

Snapshot of 2026-12-07. This branch, `review/rockflow-consolidation-sonnet`, starts from
`review/rockflow-public-export` at `c5b8d42f9044c7de74189348645f89f90f74a40d`. Everything the application
runs (`rockflow/`, `example/`, `scripts/`, the launcher, the smoke scripts) is the base's, unchanged. This branch
adds this catalog, an [inventory](inventory.md), a [held-work note](held/README.md) and two guard tests.
Nothing was merged from another branch, and no two layout concepts were combined into one app. The inventory
covers all 32 remote branches (30 when the review began, plus two that appeared during it).

| Class | Meaning |
| --- | --- |
| **Already present** | In this tree, shown by content and not by ancestry. |
| **Safe to integrate** | Not in the base, stable, compatible, verified together. See [section 2](#2-integrated-on-this-branch). |
| **Reference only** | To compare or port by hand later. Never loaded. See [section 4](#4-reference-only). |
| **Hold for review** | Not integrated until the owner decides. See [held](held/README.md). |

## 1. Runnable now

Everything below runs offline with scripted models, except the dashboard, which also needs Streamlit.
The exact results of the last run are in [VERIFICATION.md](../../VERIFICATION.md).

| What | Command | Needs |
| --- | --- | --- |
| Engine and dashboard tests | `python -m unittest discover -s tests -v` | Python 3.9 or later, Git. Dashboard tests skip without Streamlit. |
| Lifecycle demos | `python -m rockflow demo` and `python -m rockflow demo --weekly` | Nothing more. |
| Conversation, memory and acceptance replay | `python -m example.conversations.demo` | Nothing more. |
| Subprocess-adapter smoke | `./offline_smoke.sh --check`, then `./offline_smoke.sh` | A POSIX shell. |
| Offline quality benchmark (simulated) | `python -m example.quality.benchmark demo DIR --swap` | Nothing more. |
| Dashboard on two fictional projects | `python -m pip install streamlit==1.50.0`, then `python -m rockflow.dashboard --demo DIR` | Streamlit 1.50.0. Served at `127.0.0.1:8501` with no sign-in. |
| Dashboard smoke in a real browser | `python -m unittest discover -s tests -p browser_dashboard.py -v`, and the same for `browser_accept.py`, `browser_reviews.py`, `browser_continuity.py`, `browser_screenshot.py` | Streamlit, Playwright for Python and a `chromium` on `PATH`. |
| Static layout prototype | Open [`claude/c2-layouts/prototype.html`](claude/c2-layouts/prototype.html) in a browser | A browser. No server, no network. |
| Design Lab gallery (on its own branch, not in this tree) | Fetch `claude/design-lab-review-17966201654498`, open `design/lab/index.html`, or run `node design/lab/tools/smoke.js` | A browser, or Node with Playwright for the smoke. |

`python -m rockflow demo --live-codex` needs a live model and is not offline.

### Features that are active

A feature counts as active when code reaches it and a test exercises it. The README was not used as proof.

| Feature | Code | Reached from | Tests |
| --- | --- | --- | --- |
| Manual PNG screenshot feedback, read-only | `rockflow/attachments.py` | engine, conversation, workspace, subprocess adapter, dashboard view | `test_attachments.py`, `test_screenshot.py`, `browser_screenshot.py` |
| Read-only Reviews | `rockflow/reviews.py` | dashboard app, conversation, engine | `test_reviews.py`, `browser_reviews.py` |
| Continuing conversation | `rockflow/continuity.py` | engine, conversation, memory, dashboard view, CLI | `test_continuity.py`, `browser_continuity.py` |
| Specialist guidance | `rockflow/guidance.py` | engine, conversation, dashboard view, CLI | `test_guidance.py` |
| Run diagnostics | `rockflow/troubleshooting.py` | dashboard app, engine, subprocess adapter, workspace | `test_troubleshooting.py`, `test_model_diagnostics.py` |
| Proof of fix and categories | `rockflow/verification.py` | engine | `test_proof_of_fix.py`, `test_proof_category.py`, `test_proof_reasons.py`, `test_verification.py` |
| Project registration and check setup | `rockflow/onboarding.py` | CLI, settings layer | `test_registration.py`, `test_usability.py` |
| Installable `rockflow` command | `setup.cfg`, `setup.py` | `pip install -e .` | `test_usability.py` (packaging tests) |
| Acceptance bound to the previewed branch and commit | `rockflow/engine.py` | CLI, dashboard | `test_acceptance.py`, `browser_accept.py` |
| Settings: Appearance, Projects, Models | `rockflow/configure.py`, `rockflow/dashboard/settings_page.py`, `theme.py` | dashboard app | `test_settings.py`, `test_model_settings.py`, `test_dashboard_app.py` |
| C2 toolbar, run rail and Details drawer | `rockflow/dashboard/app.py`, `view.py`, `style.css` | `python -m rockflow.dashboard` | `test_dashboard_view.py`, `test_dashboard_app.py`, `browser_dashboard.py` |
| Offline quality benchmark | `example/quality/` | its own command | `test_quality_benchmark.py` |

## 2. Integrated on this branch

Two guard tests and this catalog. Nothing from another branch changes what the application does.

- [`tests/test_layout_prototypes.py`](../../tests/test_layout_prototypes.py), from
  `review/c2-dashboard-prototype`. Keeps the prototype below offline, stateless and fictional, and its palettes
  and status wording equal to `theme.py` and `workspace.STATUS_LABELS`. Only the path was changed.
- [`tests/test_reference_catalog.py`](../../tests/test_reference_catalog.py), new. Keeps this catalog's local links,
  the recorded patch digest and the catalog's wording generic.

Why no more: the [inventory](inventory.md) found nothing else that was both missing from the runtime and
outside the held work.

## 3. Already present

All of these are in the application, by content. Per-branch evidence is in the [inventory](inventory.md).

- Every feature in the table above, back to the stage-1 and stage-2 dashboard work.
- The PNG screenshot feature, in its hardened form. The original commit on `feature/png-screenshot-feedback` is
  the same change before the base's two hardening commits.
- The installable command, summary-based commits, proof categories and all-problems-at-once `register`
  validation from `claude/vigilant-rubin-kil1bw`, in extended form.
- The C2 port, [`ui/c2-integrated`](https://github.com/DMAN96000/rockaiCodex/commit/37808203bb56ece1cebc0312bd633e685d389b8c)
  at `37808203bb56ece1cebc0312bd633e685d389b8c`, and the earlier
  [`ui/conversation-finish`](https://github.com/DMAN96000/rockaiCodex/commit/ee5d0141dc68e164ea2e8cbb0b74ff33248ed430)
  at `ee5d0141dc68e164ea2e8cbb0b74ff33248ed430`, which sit in the base's history.

## 4. Reference only

### Claude dashboard concepts

The [interactive dashboard prototype](claude/c2-layouts/prototype.html) is the exact offline HTML from
`review/c2-dashboard-prototype` at `01c5a63321a2ac3425b5805d0abbaba11fc825c4`; it is byte-identical to that commit's
`design/dashboard/layouts/index.html`. Open it in a browser to switch between variants with fictional projects,
chats and run states. The branch also holds the original notes and two Node walkthrough scripts, which stay
there. [Prototype source and notes](https://github.com/DMAN96000/rockaiCodex/tree/01c5a63321a2ac3425b5805d0abbaba11fc825c4/design/dashboard/layouts)

The variants are mutually exclusive concepts. At most one can be the application's layout, and the runtime
implements C2.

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

The checkout also holds the [earlier dashboard mockup](../../design/dashboard/dashboard.html) and the
[C2 screenshots](../../design/dashboard/c2-integrated/). The static mockup predates the toolbar alignment that the
runtime now has.

### Claude C2 Steady Polish, an unapplied patch

The [Steady Polish reference](claude/c2-steady-polish/README.md) holds a
[sanitized source patch](claude/c2-steady-polish/rockflow-c2-steady-polish-public.patch) for the Quiet and Basalt
appearance workflow. It is not applied. On 2026-12-07 it applied cleanly to its original base `19bcdae…` and
produced tree `ac76a16578f905e45e64ec97df86b3e7498f2a8b` (14 files, +671 −137), as its notes state. Against the
current base `git apply --check` fails in the same seven paths: `README.md`, `VERIFICATION.md`,
`rockflow/dashboard/app.py`, `rockflow/dashboard/settings_page.py`, `rockflow/dashboard/style.css`,
`tests/browser_dashboard.py` and `tests/test_dashboard_app.py`. Port its Appearance behavior by hand, comparing the
preview state, the theme mappings and the CSS together.

The saved Claude export `rockflow-c2-ui.patch` (Library version 0, SHA-256
`06d41a7449b00c36b6984990241ae1667710c43d6491b0008140568ecadc9675`) is not in this repository, so its digest cannot be
checked here. Its compatible polish is in the runtime, as the root README's dashboard section describes: **All projects**
starts the Settings row, Add project and Add model lead their lists, long prose folds with actions and Details
outside the fold, and the composer shows the recorded model and step.

### Claude diagnosis concept

The [Step 3 brief](claude/step-3-diagnosis/BRIEF.md) is the exact public brief from `claude/fervent-darwin-7hix6c`
at `6a5f42ba33b86705ab917162aa31e3c58975713d` (the same Git blob). It proposes evidence that distinguishes
competing explanations. The fixtures, grader and probe from that branch are [held](held/README.md#step-3-diagnosis-fixtures-and-probe).

### Claude Design Lab

`claude/design-lab-review-17966201654498` at
[`f09a28f028702cb8b492a0949e67ad2bd6e1bf59`](https://github.com/DMAN96000/rockaiCodex/commit/f09a28f028702cb8b492a0949e67ad2bd6e1bf59)
holds twenty-five fictional dashboard concepts in one offline page, under `design/lab/` only. They are alternatives to each
other and to the layouts above, so none is active and none is copied into this tree (about 4.8 MB).
[Lab guide](https://github.com/DMAN96000/rockaiCodex/blob/f09a28f028702cb8b492a0949e67ad2bd6e1bf59/design/lab/README.md),
[gallery page](https://github.com/DMAN96000/rockaiCodex/blob/f09a28f028702cb8b492a0949e67ad2bd6e1bf59/design/lab/index.html)
(download the HTML to view it locally). Checked for this catalog: the page rebuilds from its source byte for byte, its own gallery
smoke passes, and its text holds no e-mail address, local path or company-style identifier. Pick a behavior and write real
acceptance criteria before porting anything from it.

### Hand-off report

`review/png-tst-integrated` at `6a60c60ea12233bcf6508e6d8178fff28eb87152` adds one report file over the reviewed
base and no code. [Report-only commit](https://github.com/DMAN96000/rockaiCodex/commit/6a60c60ea12233bcf6508e6d8178fff28eb87152)

### The owner's update index

`review/rockflow-update-index` at
[`55bc789e66ee8901dc17c2c949888310178d8354`](https://github.com/DMAN96000/rockaiCodex/commit/55bc789e66ee8901dc17c2c949888310178d8354)
adds an update index and a Studio implementation checklist beside this catalog, and is not merged here. It edits this
file too, so combining the two needs a manual step: keep this README and add that branch's one-sentence pointer to
`UPDATE_INDEX.md` and `STUDIO_CHECKLIST.md` under the opening paragraph.

## 5. Held for review

Not integrated, and linked separately: the [regression pilot](held/README.md#regression-pilot) (three stacked branches),
the [Step 3 fixtures and probe](held/README.md#step-3-diagnosis-fixtures-and-probe), other in-flight work, and older hand-off
bundles. Each entry says why it waits.

## 6. Overlaps and conflicting implementations

| Overlap | What exists | What this branch does |
| --- | --- | --- |
| Screenshot feedback | `dd0c55c` on `feature/png-screenshot-feedback`, and the base's `91b3e63`, `21f1451`, `19bcdae`. The first is the same change before two hardening commits. | The base's. Re-taking `dd0c55c` would drop the hardening. |
| Command, proof categories and register checks | `502891d` and its two predecessors, and the base's extended versions. | The base's. |
| Dashboard layout | Eight prototype variants (A, B, C, C1–C5), twenty-five Design Lab concepts, the earlier static mockup, the runtime's C2 port and the Steady Polish patch. Only one layout can be the application. | The runtime's C2 stays. Every other concept is reference. |
| This catalog and the owner's index | This README and `UPDATE_INDEX.md` on `review/rockflow-update-index`, both under `reference/rockflow/`. They agree where they overlap, and both edit this README. | Neither is merged into the other. Combining them is a manual step (see above). |
| Appearance and navigation | The Steady Polish patch against the runtime's `theme.py`, `appearance.css`, Settings and folding. They edit the same files and the patch fails in seven paths. | Not applied. Port by hand. |
| Regression evidence | The pilot against the base's proof and check-output code. | Held. |
| Guidance | The Step 3 brief proposes a second guidance text and one structural rule. `guidance.py` already holds `methodology-review`. | Held. The brief itself says the rule needs a decision. |

## 7. Corrections to the earlier catalog

The earlier catalog could not be checked end to end from this repository. Checked on 2026-12-07:

- **Confirmed.** The prototype page and the Step 3 brief are byte-identical to their source commits. The Steady
  Polish patch's SHA-256 is `bb466fa0…`, as stated, and it reproduces tree `ac76a16…` on `19bcdae`.
- **Not in this repository.** `fd4b099c3f95b5552589c6318eff962ada4c10f8`, which the earlier catalog called the
  tested tree, and the five source commits it listed as Codex work (`e3f82bc3…`, `434cc8f1…`, `626fa50d…`,
  `af78e525…`, `67a21bf3…`) do not exist here. Neither do the patch `rockflow-consolidated-review.patch` and the
  inventory it cited. They are provenance only. Section 1 gives in-repo evidence for the same five features: the module,
  what calls it and its tests.
- **Reworded.** The "tested tree" is now the base commit above. A prompt addressed to a named person was reworded
  to address the owner.

## Requested variants without an obtainable implementation

None of the 32 remote branches is named for the later `ui/modular-workspace` or `ui/design-playground` requests. The Design
Lab branch appeared during this review, and whether it answers the design-playground request is for the owner to say. The Steady
Polish implementation is available as the reference above. See the [inventory](inventory.md) for what each of the ten branches
beyond the base carries.

> Identify the exact commit, branch, or files for each later RockFlow UI variant you implemented. Compare them with
> this checkout and list the missing behaviors or artifacts. Leave work-side configuration, model wiring, company
> data and credentials out. If the owner separately authorizes publication, put only the approved generic missing
> work on a new review branch. Keep the working application and main intact.
