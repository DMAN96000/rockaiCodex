# RockFlow Design Lab

Twenty-five desktop dashboard concepts for RockFlow, in one offline page. It is a design
artifact only: it does not touch the running app, Studio setup, endpoints or the runner, it calls
no model, and nothing in it merges, saves or sends anything. All data is fictional (a ferry
booking service called Tideline Ferry).

## Open it

Double-click `index.html`. It is one self-contained file: no network, no fonts, no storage.

- **Gallery**: five families of five. Each card is a live, frozen miniature with the concept's
  name and a one-line "what is different". Click a card for the full-size interactive preview.
- **Scenario**: Running, Interrupted and Ready at the top. Every thumbnail and preview follows.
  **Reset demo** clears simulated answers, queued skills and chat.
- **Preview**: 1440 x 900, 1100 x 720 or fill the window; an About panel lists how it works,
  what to try, where each of the seven modules lives, what it makes easiest and its tradeoff.
  Keys outside a concept: `[` and `]` previous and next, `1 2 3` scenarios, `g` or Esc gallery.
- **Compare A/B**: press Compare on two cards, or open `#/ab/c06/c16`. Both stay live and share
  the scenario.
- **Contact sheet**: `#/sheet` shows all 25 on one page.

Real second windows (concepts marked pop-out) need the file opened straight from disk or a
server. Some sandboxed viewers block `window.open`; the concept then opens an in-app window that
is labelled as simulated.

## The picks

How they were chosen: five independent judges, each with a different lens (daily use, ideas worth
reacting to, brief coverage and honesty, visual craft, fit for the real product), each ranked
their top six from screenshots of all 25 (three scenarios at 1440 x 900, plus 1100 x 720).
Borda points, 6 for first down to 1 for sixth. The panel ran twice: once on the first build and
again after a polish pass on the 12 concepts with visible defects, so the ranking describes the
concepts as shipped here. The four leaders are within one point of each other, so treat the order
below the first place as a judgement call.

| Rank | Concept | Panel, first run | Panel, after polish |
| --- | --- | --- | --- |
| 1 | c12 Decision Inbox | 19 | 13 |
| 2 | c16 Linked Panes | 10 | 12 |
| 3 | c06 Satellite Window | 13 | 12 |
| 4 | c20 Gate Line | 13 | 12 |
| 5 | c17 Scrub Timeline | 8 | 7 |

c17 tied with c04 Tides and c05 Telescope on the second run (7 each). It sits fifth because it led
them on the two runs combined and because scrubbing is a mechanism none of the others has.

**Top three**

1. **c12 Decision Inbox.** Easiest: answering what needs you, with the evidence for that one
   decision on the same screen and a deliberate confirm for accept and reject. Tradeoff: it is
   decision-first, so reading the actual diff is a click away ("Show hunks") rather than the
   surface you work on.
2. **c16 Linked Panes.** Easiest: tracing a result back to the step that made it. Select a step
   and the diff, checks and review jump to what it produced; hover a hunk and its step lights up.
   Tradeoff: it is the densest of the five. At 1100 x 720 the diff gets about nine lines, and
   Accept is a single click here, with no confirm step (c12 and c20 have one).
3. **c06 Satellite Window.** Easiest: reviewing on two screens. Evidence (and the diff) opens in a
   real second window that stays live-linked, and every applied skill shows what it contributes.
   Tradeoff: without the second window the evidence column is summaries and a file list, and the
   two-row skills strip costs about 110px of height on every view.

**Close fourth, c20 Gate Line**: easiest is seeing exactly which acceptance gate blocks Accept
("Locked by Checks"); the price is ceremony (a lever and railway) around a button, and at 1100
the gate table scrolls behind cue bars. **Fifth, c17 Scrub Timeline**: easiest is answering "what
did it know when it did that"; the price is that scrubbing back adds a note that makes the
decision rail scroll at 1100.

**Best of the other families**, if you want to look sideways: c04 Tides (expandable; the layout
decides what is big and says why), c24 Transit Map (wildcard; the decision is a junction you ride
to), c18 Before and After Desk (a swipe divider between what main and the candidate do).

Things to know before choosing, none of which block a direction:

- After Reject, Discard or Resume the kernel's status chip keeps its old text (only Accept changes
  it). c12 explains this on screen; the other concepts do not.
- "Undo" exists in c12 only because this is a simulation, and says so. In RockFlow accepting
  moves main and is not casually reversible.
- Concepts that were not polished still carry the defects the judges listed (for example
  c13 rotated file names at 1100, c14 run below the fold, c22 orphaned "5", c15 green Evidence tile
  in Interrupted). They are in the gallery as ideas, not as finished screens.

## Exports

The PNGs are not committed on this branch (about 36 MB). `node tools/export.js --top c12,c16,c06,c20,c17`
writes them to `exports/` (git-ignored), about a minute on a laptop:

| File | What it is |
| --- | --- |
| `contact-sheet.png` | all 25, Running, laid out at 1440 x 900 |
| `contact-sheet-interrupted.png`, `contact-sheet-ready.png` | the same in the other two states |
| `contact-sheet-1100.png` | all 25 laid out at 1100 x 720 (the smaller desktop check) |
| `top-<rank>-<id>-<name>-<state>.png` | full-size 1440 x 900 at 2x for the top five: running, interrupted, ready, ready with evidence open, ready with a skill description open, and a 1100 x 720 shot |

## Layout of this folder

```
index.html            the built gallery (generated)
CONTRACT.md           what every concept must provide, and the honesty rules
briefs/               one design brief per concept
src/kernel/           shared fictional data, store, UI parts, pop-out service, base CSS
src/concepts/         one file per concept (c01 to c25)
src/shell/            the gallery page itself
tools/                build, check, shot, export, smoke, judge-shots
```

## Tools (Node and Playwright; no engine code involved)

```
node tools/build.js                 build index.html
node tools/build.js --dev c05       build a one-concept harness page into .dev/
node tools/check.js all             contract check: 3 scenarios x 2 sizes, static mount, live clock, pop-out
node tools/shot.js c05 --s all      screenshot one concept (see the file header for steps)
node tools/smoke.js                 gallery-level checks (thumbnails, routes, scenario switch)
node tools/export.js --top c12,c16,c06,c20,c17  write the PNGs into exports/
node tools/judge-shots.js           screenshots of every concept, for side-by-side review
```

## What every concept has to do

The same seven modules (Chat, Model, Skills, Project, Active run, Results and evidence,
Decisions), not all visible at once, with chat allowed to be closed. In every concept you can
find the model, find the skills and open a short description of what one contributes, open the
evidence, and see the decision that needs you. Tokens, cost and test coverage are shown as
"not available" with a reason, never as zero. Anything that would change a project says it is
simulated. `CONTRACT.md` has the full list and `tools/check.js` enforces the hooks.

## Notes and limits

- Fonts are system fonts, so spacing differs slightly between machines. The PNGs the author
  rendered used the fallback sans (Inter) because the named condensed and humanist faces were
  not installed in the build environment.
- "C3 Expand" and "C5 Evidence Tiles" were not found in this repository or its history. The only
  earlier dashboard design is `design/dashboard/` (a conversation plus artifact sheet, "Concept
  A"), which this lab leaves untouched.
- Checked in Chromium through Playwright only. Safari and Firefox were not tested.
