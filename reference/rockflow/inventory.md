# Branch inventory

Every remote branch of this repository, sorted into one of four classes. This file records the
evidence; [the catalog](README.md) is the summary.

| Class | Meaning |
| --- | --- |
| **Already present** | The change is in this tree, shown by its content and not by ancestry. |
| **Safe to integrate** | Not in the base, stable, compatible, and verified together on this branch. |
| **Reference only** | Useful to compare or port later. Nothing here is loaded by the application. |
| **Hold for review** | Not integrated. A person has to decide first. See [held](held/README.md). |

## Snapshot and method

- Base: `review/rockflow-public-export` at `c5b8d42f9044c7de74189348645f89f90f74a40d`. It was read with
  `git ls-remote` on 2026-12-07 and was unchanged when this branch was created and again at the end.
- Branch list: 30 heads when the review began. Two more appeared while it ran
  (`claude/design-lab-review-17966201654498` and `review/rockflow-update-index`), so the inventory covers 32.
  No existing head moved. Branches created after the final listing are not covered.
- Ancestry says where to look and is never the evidence. For each branch the evidence is the share of its
  added lines that still appear in the base's copy of the same file (stripped lines, so re-indentation
  does not count as a change). Where a commit was re-landed under another SHA, patches were compared directly.
  For a branch inside the history of `main`, the range is its tip commit. For a branch with later work, the
  range is everything since `main`.
- Whether a feature is **active** was checked in the code (which modules import it) and in the tests that exercise it.
  The suite results are in [VERIFICATION.md](../../VERIFICATION.md). A README or a branch name was not accepted as proof.
- Not every unmatched line was read. Those of `feature/png-screenshot-feedback` and
  `claude/vigilant-rubin-kil1bw`, the two branches the base does not contain as ancestors but carries in other
  commits, were read, and both groups are later rewrites. For the rest, an unmatched line is only "not found in the base".

## Not ancestors of the base

These ten tips carry commits the base does not have. Only they could add something.

| Branch | Tip | Class | What the content shows |
| --- | --- | --- | --- |
| `feature/png-screenshot-feedback` | [`dd0c55c`](https://github.com/DMAN96000/rockaiCodex/commit/dd0c55c295b27f0ef1ddec0e30df4ea98479d4fc) | Already present, superseded | The base carries the same change as `91b3e63`, re-landed on a newer parent. Both touch the same 27 files (`+1943 −71` and `+1944 −72`). The only differences are the `evidence_read` argument that `bb211bf` added, which the base's copy threads through, and one guard that keeps it off screenshot answers. The base then adds two hardening commits (`21f1451`, `19bcdae`: staged-screenshot binding, a recheck before every hand-off, truncated-helper handling, relative staged paths). 99% of the original lines are present. Taking `dd0c55c` again would remove those fixes. |
| `claude/vigilant-rubin-kil1bw` | [`502891d`](https://github.com/DMAN96000/rockaiCodex/commit/502891d07382d7a1f44051d4a0be8d5b0737d411) | Already present, evolved | The installable `rockflow` command, summary-based commit messages, proof categories, all-problems-at-once `register` validation and the `bdist_wheel` handling of the PEP 517 test are all in the base (965 of 995 added lines). The remainder are extensions, not gaps: the base's `_problems(args, labels=…)` takes labels, and its intent rules add `_IMPROVE` and `_CLEANUP` and a `paths` argument. |
| `review/c2-dashboard-prototype` | [`01c5a63`](https://github.com/DMAN96000/rockaiCodex/commit/01c5a63321a2ac3425b5805d0abbaba11fc825c4) | Reference only; one guard integrated | `design/dashboard/layouts/index.html` is byte-identical (same Git blob, `23a29d5`) to the catalog's [`prototype.html`](claude/c2-layouts/prototype.html). Its notes, two Node walkthrough scripts and the stdlib guard test are not in the base. The guard test passed unchanged against the current base once repointed, so it is integrated as [`tests/test_layout_prototypes.py`](../../tests/test_layout_prototypes.py). The notes and walkthroughs stay at the pinned commit. |
| `review/png-tst-integrated` | [`6a60c60`](https://github.com/DMAN96000/rockaiCodex/commit/6a60c60ea12233bcf6508e6d8178fff28eb87152) | Reference only | One commit adding `REVIEW_ROUND_2.md`, a six-section hand-off report (changes, tests, results, limitations, live validation, integration notes) for the second review round. It adds no code, and the code and records it sits on are in the base (99%). The base's `VERIFICATION.md` carries the same round as "Integrated candidate, second review round: five further fixes". |
| `claude/fervent-darwin-7hix6c` | [`6a5f42b`](https://github.com/DMAN96000/rockaiCodex/commit/6a5f42ba33b86705ab917162aa31e3c58975713d) | Brief: reference only. Fixtures, grader, probe, test: hold | `design/step3/BRIEF.md` is byte-identical to the catalog's [Step 3 brief](claude/step-3-diagnosis/BRIEF.md). The two fixtures, `fixture.py`, `probe.py` and `tests/test_diagnosis_fixtures.py` are absent from the base. Of the commit's added lines, 8% are found: the brief (49 of 49, at its catalog path) and 12 generic lines that happen to match an unrelated `example/dashboard/fixture.py`. The brief says itself that there is no engine change and that its second part needs a decision. See [held](held/README.md#step-3-diagnosis-fixtures-and-probe). |
| `claude/design-lab-review-17966201654498` | [`f09a28f`](https://github.com/DMAN96000/rockaiCodex/commit/f09a28f028702cb8b492a0949e67ad2bd6e1bf59) | Reference only | The Design Lab: twenty-five fictional dashboard concepts in one offline page, from 15 commits since `main` (70 files, +41,701 lines). Every changed path is under `design/lab/`; no runtime, test, example, script or launcher file changes. It is a set of mutually exclusive concepts, so it is linked at the pinned commit and not copied into this tree (about 4.8 MB). Checked here: no e-mail address, local path or company-style identifier in any of its text files, and no network API in its shipped source or page (its two `http://` strings are the SVG namespace); rebuilding `index.html` from `src/` reproduces the committed file byte for byte; its own `node tools/smoke.js` passes (25 of 25 concepts registered, 25 of 25 thumbnails drew, preview, A/B and contact-sheet routes load, no console errors). |
| `review/rockflow-update-index` | [`55bc789`](https://github.com/DMAN96000/rockaiCodex/commit/55bc789e66ee8901dc17c2c949888310178d8354) | Reference only | One commit by the owner, on top of the base: `UPDATE_INDEX.md` and `STUDIO_CHECKLIST.md` (+72 lines) and a two-line pointer in `reference/rockflow/README.md`. Documentation only. It is not merged here because it edits the same README that this branch rewrites, so a merge would conflict. Its facts agree with this inventory where they overlap (the Steady Polish apply failure, the Codex source SHAs as local provenance, the C2 port in the base's ancestry). It lists the regression pilot as a candidate for selective integration; this branch holds it. It lists this consolidation as pending. |
| `review/rockflow-regression-testing` | [`0ce10df`](https://github.com/DMAN96000/rockaiCodex/commit/0ce10df241c4a7c80b8a5836ab24fea4c5247351) | Hold for review | The regression pilot. First of three stacked branches. See [held](held/README.md#regression-pilot). |
| `review/rockflow-regression-hardening` | [`ef5c24f`](https://github.com/DMAN96000/rockaiCodex/commit/ef5c24f03ceb261ad90b0a452168c6501d87888f) | Hold for review | The regression pilot, second of three. Contains the first. |
| `review/rockflow-regression-studio-pilot` | [`820a03a`](https://github.com/DMAN96000/rockaiCodex/commit/820a03a86571ddfbe9c0ed92890c768dc16a69c1) | Hold for review | The regression pilot, third of three. Contains both earlier ones. |

## Ancestors of the base: present by content

Each tip is in the base's history. The percentage is how many of the branch's added lines are still found
in the base, so a revert or a rewrite would show here. A low figure marks code that evolved, not code that
is missing.

| Branch | Tip | Range measured | Lines still present | Note |
| --- | --- | --- | --- | --- |
| `main`, `rockflow-dashboard-stage2` | [`9b5fefa`](https://github.com/DMAN96000/rockaiCodex/commit/9b5fefab055c15d00ee522e737959ce3342fd050) | tip commit | 9 of 9 | Same commit. Theme contrast. |
| `rockflow-dashboard-stage1` | [`dd21f07`](https://github.com/DMAN96000/rockaiCodex/commit/dd21f07b2de50889cbf69fb40528969231924588) | tip commit | 707 of 756 (94%) | The rest sits in README and dashboard code that later work reworked. |
| `analysis-workflow` | [`1197ef2`](https://github.com/DMAN96000/rockaiCodex/commit/1197ef2414c9078b524ebd535b2fc502c3d6266d) | tip commit | 251 of 285 (88%) | `engine.py` evolved. |
| `project-conversations` | [`1ea434c`](https://github.com/DMAN96000/rockaiCodex/commit/1ea434c9238c35c9e921627dc49a34afc9ee445e) | tip commit | 841 of 941 (89%) | `conversation.py` and `engine.py` evolved. |
| `verification-recovery` | [`033b1ac`](https://github.com/DMAN96000/rockaiCodex/commit/033b1ac4b314e4ff67312ba75d6084b23017378a) | tip commit | 512 of 635 (81%) | Runtime code present. The commit also holds a hand-off note that is not in the base, was not opened and was not copied. |
| `pilot-recovery-continuity` | [`e49a3b3`](https://github.com/DMAN96000/rockaiCodex/commit/e49a3b34de7f1a295c6ca018abb493ddd2721734) | tip commit | 565 of 585 (97%) | |
| `engineering-pilot-refinements` | [`8061382`](https://github.com/DMAN96000/rockaiCodex/commit/80613821ca672a58dcb7a370061622036789b796) | tip commit | 259 of 314 (82%) | Runtime code present. Same hand-off-note caveat as above. |
| `reliability` | [`948417d`](https://github.com/DMAN96000/rockaiCodex/commit/948417d03eaa252b7e2e0394ba82ee5ce8c2c7aa) | tip commit | 1438 of 1518 (95%) | Runtime code present. Same hand-off-note caveat. |
| `refinement` | [`db3d989`](https://github.com/DMAN96000/rockaiCodex/commit/db3d9897497187395aace49e9d7da71e61be6244) | tip commit | 760 of 3963 (19%) | A frozen hand-off bundle: documents, chunked copies of source files, a manifest and checksums. The copies are not in the base and were not opened. Its runtime files are present in evolved form (`subprocess_adapter.py` 175 of 199, `git.py` 43 of 56). |
| `claude/ecstatic-keller-wys507` | [`9eb4a65`](https://github.com/DMAN96000/rockaiCodex/commit/9eb4a651b962fd7ac1659bae86e606fbe642af56) | since `main` | 410 of 626 (65%) | Introduced `rockflow/guidance.py`. It is present and has been revised since, with each revision pinned by a test, which explains the lower figure. |
| `claude/rockflow-step-2-foundation-vv7ad7` | [`f1d7c2f`](https://github.com/DMAN96000/rockaiCodex/commit/f1d7c2f1289d074934ef91b123901d50f66e746a) | since `main` | 4535 of 4801 (94%) | |
| `claude/upbeat-bell-nip6oz` | [`955fe9d`](https://github.com/DMAN96000/rockaiCodex/commit/955fe9dd6a1f341944411bc96d6aa704bbd35848) | since `main` | 6244 of 6491 (96%) | |
| `claude/sweet-fermat-qqz8qx` | [`80fe25f`](https://github.com/DMAN96000/rockaiCodex/commit/80fe25fb3de703e3fe89afdf345834fc2bde9910) | since `main` | 9508 of 9602 (99%) | |
| `step2-tst` | [`0f4fe09`](https://github.com/DMAN96000/rockaiCodex/commit/0f4fe090f108c2c3f6bfbca7c07d6684e466ebed) | since `main` | 9562 of 9654 (99%) | |
| `troubleshooting-bundle` | [`bc48a46`](https://github.com/DMAN96000/rockaiCodex/commit/bc48a4681cf01d0874270ef5725b5ec24abe0272) | since `main` | 10174 of 10272 (99%) | |
| `fix/accept-preview` | [`be2bba6`](https://github.com/DMAN96000/rockaiCodex/commit/be2bba6e2bd298ecf11ca71aa22c7ebccd31f6d3) | since `main` | 11106 of 11205 (99%) | |
| `fix/analysis-run-status` | [`ee07963`](https://github.com/DMAN96000/rockaiCodex/commit/ee079639f54959978b3d5b65508bed5937548195) | since `main` | 11497 of 11586 (99%) | |
| `fix/research-evidence` | [`bb211bf`](https://github.com/DMAN96000/rockaiCodex/commit/bb211bfbcbb443b6043468599fa82d6298faabf7) | since `main` | 12414 of 12503 (99%) | |
| `ui/conversation-finish` | [`ee5d014`](https://github.com/DMAN96000/rockaiCodex/commit/ee5d0141dc68e164ea2e8cbb0b74ff33248ed430) | since `main` | 11326 of 11420 (99%) | |
| `ui/c2-integrated` | [`3780820`](https://github.com/DMAN96000/rockaiCodex/commit/37808203bb56ece1cebc0312bd633e685d389b8c) | since `main` | 12137 of 12225 (99%) | The C2 port. See the C2 notes in the catalog. |

## What no branch adds

No other branch holds runtime behavior that the base lacks, apart from the held work:

- For the ancestors, a line that is missing from the base was changed by a later commit on the base's own
  history. That is evolution, not an omission.
- For the ten tips that are not ancestors, the table above accounts for what each one adds: two are already
  present in re-landed form, one is a report, two are layout concept sets (the prototype whose page the catalog
  already holds, and the Design Lab), one is the owner's index document, and the remaining four (the Step 3
  fixtures and the three regression-pilot tips) are held.

Integration on this branch is therefore limited to the reference guard test and the catalog itself. Nothing was
merged, cherry-picked or rebased from another branch.
