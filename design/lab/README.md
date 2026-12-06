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

## Exports (no need to open anything)

`exports/` holds PNGs written by `node tools/export.js`:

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
node tools/export.js --top c16,c14  write the PNGs into exports/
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

- Fonts are system fonts, so spacing differs slightly between machines. The PNGs in `exports/`
  were rendered with the fallback sans (Inter) because the named condensed and humanist faces are
  not installed in the build environment.
- "C3 Expand" and "C5 Evidence Tiles" were not found in this repository or its history. The only
  earlier dashboard design is `design/dashboard/` (a conversation plus artifact sheet, "Concept
  A"), which this lab leaves untouched.
- Checked in Chromium through Playwright only. Safari and Firefox were not tested.
