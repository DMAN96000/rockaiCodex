# RockFlow Design Lab: concept contract

You are building ONE concept for the RockFlow Design Lab: a full-size, interactive, synthetic desktop
dashboard design. 25 concepts share the same fictional project and scenario so they can be compared
fairly. Your concept must differ from the others in **how it works**, not only how it looks.

Nothing here calls a model, a network or the real RockFlow engine. Do not touch anything under
`rockflow/`, `tests/`, `example/` or the existing `design/dashboard/`. Edit **only your own concept
file** `design/lab/src/concepts/cNN-slug.js`. If you think the kernel is wrong, say so in your
report (`kernelIssues`); do not edit it.

## The product in one paragraph

RockFlow is a workspace for doing and reviewing AI-assisted project work. It works on a target Git
repository, in an isolated candidate branch, runs checks, gets an independent model review, shows
evidence against the base, and only moves `main` after the user's explicit acceptance. It is **not a
chat app with tools bolted on**. Design for **one active project at a time, desktop only**. There are
seven modules: **Chat, Model, Skills, Project, Active run, Results and evidence, Decisions**. They do
not all need to be visible at once. Chat may be a small dock, a floating tool, or closed by default;
the project must still make sense with chat closed.

## The sample scenario (shared by all 25)

Project **Tideline Ferry** (fictional). Run **#42** "Waitlist when the next sailing is full" is a bug
fix: rebooking a cancelled sailing crashes with `KeyError` when the next sailing is full. A single
run is shown in three states the user can switch between:

| Scenario | Run #42 | Evidence | Decision waiting for the user |
| --- | --- | --- | --- |
| `running` | Step 4 of 7, writing `waitlist.py`, clock ticking from 06:42 | Diff partial (3 of 6 files). Proof half recorded (fails on main). Checks and review not run yet. | Non-blocking: waitlist or refund when the next sailing is full? |
| `interrupted` | Stopped at step 5 (checks started, no result), clock stopped at 09:48 | Diff complete (6 files) but unverified. Checks never finished. Review not started. | Blocking: resume from step 5, restart, or discard? |
| `ready` | All 7 steps done, 14:26 | 52 of 52 checks pass, proof demonstrated, review passed with one caveat | Blocking: accept the candidate into main? |

Always present: an **older interrupted run #41** ("Fare rounding in minor units", stopped two days ago
at step 3, 03:12 elapsed, cause "rate limit, retry time not recorded", half a change to `fares.py`),
and two extra decisions in the queue (what to do with #41, whether to save a rejected-approach note).

Selected model: **Meridian-L** writes run #42, **Quill-M** reviews (always a different model). Five
skills are applied to the run (Minimal diff, Test first, Money in minor units, No external side
effects, Docs sync); three are available (Release note, Type hints on touched code, Query budget).
Token use, cost and test coverage are **unavailable** (the runner does not report them; no coverage
tool is configured). Show them as unavailable with the reason, never as zero.

## Files

```
design/lab/
  CONTRACT.md                 this file
  briefs/cNN-slug.md          your brief (what is different about your concept)
  src/kernel/*.js base.css    shared kernel. READ, DO NOT EDIT
  src/concepts/c01-spines.js  the reference concept. READ IT FIRST, then do not copy its look or layout
  src/concepts/cNN-slug.js    YOUR FILE (create it; one file, self-contained)
  tools/shot.js check.js      your test tools
```

## Registering your concept

```js
RF.register({
  id: 'c07', n: 7, family: 'popout',        // family: expand | popout | workbench | desk | wild
  name: 'Floating Inspectors',              // short, evocative
  oneLine: '...',                           // under 140 chars: what is DIFFERENT about how it works
  howItWorks: '2 to 3 sentences',
  tryThis: ['3 or more concrete things to try, written as actions'],
  bestFor: 'what it makes easiest, one phrase',
  tradeoff: 'one honest cost, one sentence',
  visual: 'one line on the visual identity',
  accent: '#hex',                           // the concept's signature colour (used on its gallery card)
  popout: true,                             // ONLY if it opens a real second window (see Pop-out)
  modules: { chat: '...', model: '...', skills: '...', project: '...', run: '...', evidence: '...', decisions: '...' },
                                            // seven short phrases: where each module lives and how you reach it
  css: `...`,                               // plain CSS string, scoped to this concept's shadow root
  mount: function (root, ctx) { ... }       // root = the .rf-app element you draw into
});
```

`RF.register` rejects the concept (and `check.js` fails) if a field is missing.

## What `ctx` gives you

| Member | Use |
| --- | --- |
| `ctx.view()` | the current view (see below). Never cache it. |
| `ctx.subscribe(fn)` | calls `fn(view)` now and after every change (scenario, answers, model, skills, chat). Re-render from it. Returns an unsubscribe. |
| `ctx.store` (same object as `RF.store`; there is no `ctx.act`) | `store.setScenario`, `pickModel(id)`, `toggleSkill(id)`, `answer(decisionId, optionId)`, `clearAnswer(id)`, `sendChat(text)`, `resetDemo()`. Each action returns `{ok, reason}`; show `reason` with `ctx.toast(reason)`. |
| `ctx.ui`, `ctx.icon(name,size)`, `ctx.fmt`, `ctx.esc` | shared drawing helpers (see 30-ui.js). Icons: `chevron-right/left/up/down x check alert clock branch file folder skill model chat project play pause stop evidence decision popout dock pin plus minus search grid expand collapse eye lock refresh send info dashed diff link layers sliders history home grip`. |
| `ctx.point(e)` | pointer position in your root's CSS pixels. **Always use it for drag maths** (previews are scaled). |
| `ctx.drag(el, {selector?, start, move({dx,dy,x,y,e,target}), end({moved})})` | scale-aware dragging with pointer capture. |
| `ctx.rectOf(el)`, `ctx.size()`, `ctx.scale()` | geometry in root CSS pixels. |
| `ctx.onKey(fn)` | keydown on your root (only while it has focus). Never listen on `document` or `window`. |
| `ctx.every(ms, fn)`, `ctx.after(ms, fn)` | timers. They are skipped in static thumbnails and when the lab is frozen for screenshots. Do not use raw `setInterval` or `requestAnimationFrame` loops. |
| `ctx.static` | true in thumbnails. No timers, no focus stealing. |
| `ctx.toast(msg, tone)` | transient message. |
| `ctx.openSkill(id, anchorEl)`, `ctx.openModel(anchorEl)`, `ctx.closePop()` | the shared skill and model popovers. |
| `ctx.popout.open(spec)` | user-triggered pop-out. See Pop-out. |
| `ctx.onDispose(fn)` | cleanup. |

Anything with `data-act` is handled for you by the kernel (so you rarely need your own handler):
`skill-info` (+`data-skill`), `skill-queue`, `model-info`, `model-pick` (+`data-model`),
`answer` (+`data-decision`, `data-option`), `unanswer`, `scenario` (+`data-value`), `pop-close`,
`popout-dock`, and a `<form data-act="chat-form"><input name="msg"></form>` sends a chat message.
If your own click handler already handled an element and you do not want the kernel to also act,
call `e.preventDefault()`. If a click on a kernel-action element sits inside something that also has
your own click handler (a card that selects on click), `return` early from your handler when
`e.target.closest('[data-act]')`.

## The view (`ctx.view()`), main fields

```
scenario            'running' | 'interrupted' | 'ready'
tone                'live' | 'stop' | 'ok'
project             {name, tagline, baseBranch, baseCommit, baseChecks, checkCommand ...}
brief               {goal, request, constraints[], conventions[], done[]}
notes[]             {id, kind: fact|hypothesis|rejected|preference|issue, text, source}
files[]             {path, loc, status: 'M'|'A'|'planned'|'older'|'', add, del, isNew, note}
models              {list[], active, next, reviewer, changed, note, reviewerRule}
skills[]            {id, name, mono, short, contributes, did (state-aware), applied, queued}
run                 {num, title, status, statusLabel, tone, sentence, stepNo, stepsTotal, step, steps[], lastRecorded{at,text},
                     startedAt, elapsedMs, elapsedText, clockRunning, branch, commit, baseCommit, events[{t,at,step,kind,text}], model, reviewer, cause}
steps[]             {n, id, label, short, state: done|current|stopped|pending|notreached, note}
older               run #41: {num, title, statusLabel, stoppedAgo, stepNo, steps[], elapsedText, cause, lastRecorded, events[], diff{path,lines,add,del}, model, evidence}
diff                {files[{path,status,kind,hunks[{id,header,start,lines[[' '|'+'|'-', text]],skills[],why,add,del}],add,del,complete}], planned[], totals{files,add,del}, partial, note}
evidence            {checks{base,candidate}, tests[], proof{test,before,after,statusLabel}, review{statusLabel,caveat}, behavior{request,before,after|null,afterNote}, scope, safety, verdict{tone,text}}
metrics[]           {key,label,value,available,reason,note}   // tokens, cost, coverage are unavailable
decisions[]         {id, priority: now|soon|later, blocking, due, question, why, options[{id,label,hint,recommended,consequence}], checklist?, answered, answeredOption, pending, primary}
decision            decisions[0] (the one that needs the user now)
pendingCount        number of unanswered decisions
chat                {messages[{who: you|rockflow, at, text, simulated?}]}
```

Read `src/kernel/10-data.js` and `src/kernel/20-store.js` for the exact shapes. **Do not add your own
facts to the scenario** (extra runs, extra files, extra numbers): every concept must show the same
data. You may add UI-only copy (labels, hints, metaphor names) and derived values.

## Required hooks (the contract that `tools/check.js` enforces)

In the **default state at load, in all three scenarios, at 1440x900 and 1100x720**:

| Hook | Requirement |
| --- | --- |
| `[data-rf="model"]` | Visible. Shows the selected model's name. `ui.modelChip(view)` gives you a button that opens the shared model popover; or build your own and keep the attribute. |
| `[data-rf="skill"]` + `data-skill="id"` | At least one applied skill visible. Click must open a visible `[data-rf="skill-desc"]` containing the skill's `contributes` text. Use `data-act="skill-info"` and the kernel does it, or render your own card and give it `data-rf="skill-desc"`. |
| `[data-rf="decision"]` | Visible, showing the question (or its option labels) of the primary decision. |
| `[data-rf="status"]` | Visible, text equals `view.run.statusLabel` ("Running", "Interrupted", "Candidate ready", "Accepted (simulated)"). `ui.statusChip(view)`. |
| `[data-rf-open="evidence"]` | Visible and clickable. Clicking it must make a visible `[data-rf="evidence-view"]` appear that shows the evidence (checks, diff, or proof). |
| `[data-rf="elapsed"]` | Visible where it fits. Put the clock text in it; the kernel keeps it ticking in the running state. (warn if missing) |
| `[data-rf="step"]` | Visible where it fits: the current or last recorded step. (warn if missing) |
| `[data-rf-open="popout"]` | Only if you declared `popout: true`: the visible user-triggered control that opens the pop-out. |

Switching scenario while your UI is open must update everything (no stale status, no stale evidence)
and must not throw. `check.js` switches scenario after interacting and compares status text.

Honesty rules (reviewers check these):
- Anything the run has not produced yet is shown as not run / not recorded / unavailable, with a
  reason. Never show a zero or a green tick for something that did not happen.
- Tokens, cost and coverage are **unavailable**: use `ui.metricValue` or `ui.unavailable(reason)`.
- Every simulated outcome says so (`RF.copy.sim`). Accepting shows "Accepted (simulated)"; the
  chat reply is labelled simulated by the data. Nothing is saved, merged or sent.
- Changing the model or skills mid-run applies to the **next** run; the run in flight keeps its own.
  Say so (the store's `reason` strings already do).

## Pop-out (family 2 concepts, and any concept that wants it)

`ctx.popout.open({ id, title, size: [w, h], css?, render(container, api) })` is called **from a
user click**. The kernel tries a real `window.open`. If the browser blocks it, it falls back to an
in-app floating window that is labelled honestly ("In-app window (simulated). This browser blocked a
second window."). `render` receives a container and an `api` that has the same `subscribe`, `view`,
`ui`, `esc`, `icon`, `toast`, `point`, `drag` helpers, plus `api.close()` and `api.mode`
(`'window'` or `'inapp'`). Draw the content there with the same `data-rf` hooks and `data-act`
actions; it stays live-linked to the same store. Return an optional dispose function. Give
`onClose` in the spec to restore your main layout. When `popout: true`, `check.js` clicks
`[data-rf-open="popout"]`, expects a second browser window containing `[data-rf="popout-label"]`
text and evidence/run text, then blocks `window.open` and expects the labelled in-app fallback.

## Layout and CSS rules

- Your root is exactly the frame. Reference size **1440x900**; it must also work cleanly at
  **1100x720**. Use flex/grid and `@container rf (max-width: 1250px) { ... }`. **No `@media` width
  queries, no `vw`/`vh` units, no `position: fixed`** (a preview is a scaled box inside a page).
  `cqw`/`cqh` are fine. Absolute positioning inside your root is fine.
- Put theme variables on `.rf-root` (it contains your app and the kernel's popovers and toasts) so
  kernel components inherit your look: `--rf-bg --rf-surface --rf-wash --rf-wash2 --rf-fg --rf-muted
  --rf-line --rf-accent --rf-on-accent --rf-ok --rf-warn --rf-bad --rf-live --rf-add --rf-del --rf-font --rf-mono`.
- Your CSS is isolated in a shadow root: class names cannot collide, but prefix them anyway (`.c07-...`).
- Never set `root.innerHTML` to something that destroys state you need to keep (an open inspector, a
  drag in progress, an input being typed in). Build the static shell once, keep UI-only state in
  closure variables, and update the parts that depend on the view. Preserve `scrollTop` of scroll areas
  you re-render. CSS transitions only run if the element persists across renders, so animate
  persistent elements (toggle a class or attribute) rather than re-creating them.
- Text: at least 12px body, never under 11px; **effective** size (font-size x any transform scale)
  too. Buttons are `<button>`; everything clickable is reachable by keyboard and has a visible focus
  ring (the base `:focus-visible` rule gives one; do not remove it). Respect `prefers-reduced-motion`.
- System fonts only, chosen on purpose and different from the other concepts (see your brief). No
  web fonts, no images, no external files, no libraries, no `localStorage`, no network, no `eval`.
  Draw with HTML, CSS and inline SVG.
- Do not hide the three things a user needs behind more than one click: model, skills, the decision.
- Animation: motion should answer a click (expand, dock, swap). Nothing decorative that loops,
  unless the metaphor needs it (a radar sweep); loops must stop when `ctx.static` or the lab is
  frozen (`ctx.every` already does; for CSS animation the kernel's `.rf-static`/`.rf-frozen` rule
  already switches it off).
- Keep the file self-contained and reasonably sized (aim 400 to 900 lines including CSS).

## Design standard

You are the design lead at a studio known for a distinct point of view. Make deliberate, opinionated
choices that come from **this concept's metaphor**, not from defaults:
- Avoid the generic looks: cream background + serif + terracotta accent; near-black + one acid
  accent; hairline broadsheet columns; identical rounded SaaS cards with soft grey shadows and
  gradient washes; ALL-CAPS tracked eyebrow labels on every heading; middle-dot meta strings
  everywhere; monospace for every small label; "→" on every link.
- Typography carries the personality: pick a deliberate system-font stack (see your brief), a clear
  type scale, intentional weights. One or two families.
- Visual structure is information (borders, rules, numbering encode something). Number things only
  when they really are a sequence (the seven steps are).
- Spend your boldness in one place; keep everything around it quiet.
- Copy is part of the design: plain, specific, active. "Accept into main", not "Submit".
- Make the **primary interaction** feel good: immediate feedback, a clear way back, and sensible
  keyboard support. A concept that only looks different is a failure; the interaction model is the point.

## How to work

1. Read this file, your brief, `src/concepts/c01-spines.js`, `src/kernel/30-ui.js`, `src/kernel/50-mount.js`.
2. Write your concept file. Keep one file; keep it syntax-clean (`node --check`).
3. Look at it. From `design/lab`:

```
node tools/shot.js c07 --s running                          # PNG at 1440x900; Read the PNG to look at it
node tools/shot.js c07 --s all                              # three scenarios
node tools/shot.js c07 --s ready --w 1100 --h 720           # small desktop
node tools/shot.js c07 --s ready --steps 'click:[data-rf-open=evidence]:visible;wait:300' --name evidence
node tools/shot.js c07 --steps 'dragby:.c07-card:visible,200,80;shot:dragged'
node tools/check.js c07                                     # the contract; must end with 0 FAIL
```
   Step commands: `click: dblclick: hover: type:SEL=text press:Key wait:ms scenario:ready drag:SEL>SEL dragby:SEL,dx,dy scroll:SEL,dy shot:label`.
   Selectors pierce the shadow DOM. **Add `:visible`** when the same hook exists in several states
   (`[data-rf=skill]:visible`), otherwise Playwright picks the first match even if it is hidden.
4. Test the **primary interaction** itself with steps (open, drag, swap, close) and screenshot the
   result. Test all three scenarios and both sizes. Test that Esc / the way back works.
5. Critique your own screenshots like a senior designer: hierarchy, alignment, empty areas, clipped
   text, overlaps, low contrast, tiny text, ugly default controls. Fix what you see. Repeat.
6. Run `node tools/check.js cNN` until 0 FAIL, and read every warn.
7. Final answer: a short JSON-able report (the workflow asks for the schema). Be honest about
   anything unfinished.

## Notes from the first build

- `ctx.store` is the way to act on the demo (`answer`, `toggleSkill`, `pickModel`, `sendChat`). There is no `ctx.act`.
- The kernel clock overwrites every `[data-rf="elapsed"]` element with the active run's time. Put another time (an older run, a scrub position) under your own attribute.
- `ctx.after` and `ctx.every` run at once, or not at all, while the lab is frozen or the preview is static. Use a raw timer for anything that must measure real time, such as press-and-hold, and clear it in `ctx.onDispose`.
- `ctx.onKey` only reports key down. Add your own `keyup` listener on the `.rf-root` shell if you need it, and remove it in `ctx.onDispose`.
- Toasts now stack upward (three at most). A concept that needs the bottom edge can still override `.rf-toast` in its own CSS.
- A popover returns focus to what opened it when it closes, and closes itself when the scenario changes.
- Long diff lines end in an ellipsis and carry the full line as a tooltip. A concept that wants horizontal scrolling can override `.rf-dl code` itself.
