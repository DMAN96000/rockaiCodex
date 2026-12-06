/* c12 Decision Inbox. Family 3, Project workbenches.
   The decision queue is the workbench. Left: what needs a human, grouped like an inbox. Centre: the selected decision as a page, with the evidence it needs inline.
   Right: a slim context rail. Keyboard first: j/k move, 1 2 3 choose, Enter confirms accept, reject and discard, e evidence, z undo (simulation only), ? help. Esc steps back out of anything open. */
(function () {   /* keeps the shared compact block out of the global scope */
var C12_COMPACT = `
  .c12-app { --c12-q: 252px; --c12-r: 312px; --c12-pad: 26px; --c12-dw: 340px; }
  .c12-page { padding: 18px var(--c12-pad) 18px; } .c12-decide-in, .c12-ask-in { padding: 0 var(--c12-pad); }
  .c12-flagrow { margin-bottom: 12px; } .c12-q { margin-bottom: 8px; } .c12-why { margin-bottom: 18px; }
  .c12-ch { grid-template-columns: 22px minmax(0, 1fr) auto; gap: 2px 12px; } .c12-ch .c12-cs { grid-column: 2 / -1; grid-row: 2; } .c12-ch .c12-cc { grid-column: 3; grid-row: 1; } .c12-ch .c12-ti { grid-row: 1 / 3; }
  .c12-cb { padding-left: 18px; } .c12-q { font-size: 25px; } .c12-qhead { padding: 16px 16px 6px; } .c12-qlist { padding: 4px 8px 10px; } .c12-keys { padding: 10px 16px 12px; }
  .c12-clock { font-size: 28px; } .c12-last { margin-top: 3px; } .c12-metrics { grid-template-columns: 1fr; } .c12-pair { grid-template-columns: 1fr; }
  .c12-fh { grid-template-columns: 52px minmax(0, 1fr) 76px 16px; } .c12-fbar { display: none; }
  /* a compact answer tray: the 'If you choose' line carries the consequence, so the hints stop taking height */
  .c12-decide { padding: 12px 0 6px; }
  /* right after an answer the bar carries the confirmation too: keep it to a thin two-row strip and let it take the place of the 'If you choose' line, so the next decision keeps its reading room */
  .c12-banner { display: grid; grid-template-columns: 22px minmax(0, 1fr) 28px; gap: 1px 8px; align-items: start; margin-bottom: 6px; padding: 5px 4px 5px 10px; border-radius: 10px; line-height: 1.35; } .c12-banner > .t { grid-column: 2; padding-top: 3px; } .c12-banner > .c12-okic { padding-top: 3px; } .c12-banner > .c12-x { grid-column: 3; grid-row: 1; width: 26px; height: 26px; } .c12-bacts { grid-column: 2; justify-self: start; gap: 8px; } .c12-banner .c12-btn { padding: 2px 9px; }
  .c12-decide.has-banner:not(.is-armed) .c12-prev { display: none; }
  .c12-hs { display: inline; } .c12-hl { display: none; }
  .c12-optgrid { gap: 8px; } .c12-opt { min-height: 0; padding: 9px 9px 10px; } .c12-optl { font-size: 14.5px; } .c12-optk { margin-right: 6px; width: 22px; height: 22px; } .c12-opth { margin-top: 3px; font-size: 12.5px; line-height: 1.35; }
  /* step two takes the place of the option cards here: the confirm panel already names the option, its key and what it does */
  .c12-decide.is-armed .c12-opts, .c12-decide.is-done .c12-opts { display: none; } .c12-prev.is-armed { margin-top: 0; } .c12-confirm { grid-template-columns: minmax(0, 1fr); } .c12-cfb { flex-direction: row; } .c12-cfb .c12-go { flex: 1; }
  .c12-prev { min-height: 36px; margin-top: 2px; font-size: 13.5px; }
  .c12-ask { padding: 6px 0 7px; } .c12-askrow .rf-chatform input { min-height: 36px; padding: 6px 40px 6px 12px; } .c12-askrow .rf-sendbtn { width: 36px; }
  /* a compact rail: run, model and skills first; project and the older run shrink to a row each */
  .c12-rail { display: flex; flex-direction: column; padding-bottom: 0; } .c12-ans { margin-bottom: 0; padding: 2px 9px; } .c12-rail > section { flex: none; }
  .c12-s-proj { order: 1; padding: 11px 16px 9px; } .c12-s-run { order: 2; } .c12-s-old { order: 3; } .c12-s-model { order: 4; } .c12-s-skills { order: 5; }
  .c12-rs { padding: 7px 16px 7px; } .c12-s-run { padding-bottom: 8px; border-bottom: 1px solid var(--rf-line); } .c12-s-old { padding-top: 7px; padding-bottom: 7px; } .c12-s-skills { border-bottom: 0; }
  .c12-app .rf-skill-mono { min-width: 22px; height: 22px; }
  .c12-chips { gap: 3px 6px; } .c12-rail .rf-skill { padding-top: 0; padding-bottom: 0; } .c12-s-skills h3 { margin-bottom: 6px; }
  .c12-s-proj { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; column-gap: 10px; align-items: baseline; } .c12-ptop { display: contents; }
  .c12-pname { grid-column: 1; grid-row: 1; font-size: 16px; } .c12-more { grid-column: 3; grid-row: 1; } .c12-goal { grid-column: 1 / -1; grid-row: 2; }
  .c12-pmeta { grid-column: 2; grid-row: 1; display: block; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c12-pmeta span { display: inline; } .c12-pmeta .rf-ic { display: none; } .c12-pchk { display: none !important; }
  .c12-s-model { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 4px 12px; align-items: center; } .c12-s-model h3 { flex-direction: column; align-items: flex-start; gap: 0; margin: 0; line-height: 1.3; } .c12-s-model .c12-fine { grid-column: 1 / -1; margin-top: 0; }
  .c12-goal { margin-top: 3px; font-size: 13px; line-height: 1.3; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .c12-more .l { display: none; } .c12-more .s { display: inline; }
  .c12-rtopline { margin-bottom: 4px; } .c12-rtitle { margin-bottom: 2px; } .c12-sbar { margin: 6px 0 5px; } .c12-rs h3 { margin-bottom: 6px; }
  .c12-rail .rf-model { padding: 5px 12px; } .c12-lbl { margin: 4px 0 3px; }
  .c12-olong, .c12-older b, .c12-ometa { display: none; } .c12-oshort { display: inline; } .c12-older { padding: 7px 12px; } .c12-older .rf-ic { grid-row: 1; }
  .c12-dock { padding: 6px 12px; } .c12-dockbtn { padding-top: 6px; padding-bottom: 6px; }
`;
RF.register({
  id: 'c12', n: 12, family: 'workbench', name: 'Decision Inbox',
  oneLine: 'Triage the project like an inbox: j and k through what needs you, evidence inline, 1 2 3 to choose, Enter to confirm risky answers.',
  howItWorks: 'The project is a queue of things that need a person. Pick one and it becomes a full page: the question, why it matters, the evidence that bears on it (checks, diff, proof, the older run) and big option buttons with their consequence. Answering resolves it and jumps to the next one. Accepting into main, rejecting and discarding ask for a second step that spells out the branch, commit and base.',
  tryThis: [
    'Press 1, 2 or 3 to answer a low-risk decision. Watch it leave the queue and the next one open, then press z to bring it back (undo exists only because this is a simulation).',
    'In the Ready scenario press 1: Accept into main only selects. Read the branch, commit and base, then Enter to confirm or Esc to cancel.',
    'Press j and k to move through the queue, then e to open every evidence card on the page at once. Open the Diff or Checks row to read the hunks and tests in place.',
    'Select the "run #41" decision to see the older run\'s half-finished change inline, or open the #41 block in the rail for its full details.',
    'Press ? for every shortcut, and c to open the small chat dock, which is closed by default.'
  ],
  bestFor: 'Clearing a backlog of human decisions fast, with the proof next to each one.',
  tradeoff: 'The live run is only a status block in the rail, so watching it work moves to the edge of the screen.',
  visual: 'Soft grey-white ground, forest-green accent, orange flags for blocking items, a 26px question as the page headline.',
  accent: '#14532d',
  modules: {
    chat: 'A closed pill at the bottom right opens a small chat dock. An "Ask about this decision" box sits under every decision.',
    model: 'Chip in the context rail (Meridian-L writes, Quill-M reviews). Click for the picker.',
    skills: 'Chips in the rail: five applied, three available. Click any chip, or one on a diff hunk, to read what it adds.',
    project: 'Top of the context rail: project, main commit, and a collapsible brief with constraints and done-when.',
    run: 'Status, clock and current step at the top of the rail. The older run #41 is a block below it that opens a drawer.',
    evidence: 'Inline on every decision as expandable rows (hunks, tests, proof, review in full). "Show evidence" (or e) opens them all.',
    decisions: 'The whole surface: the queue on the left, the selected decision as the page, options in a docked answer bar. Accept, reject and discard confirm in a second step.'
  },
  css: `
.rf-root { --rf-bg: #f4f5f3; --rf-surface: #fff; --rf-wash: #f1f3ef; --rf-wash2: #e5e9e2; --rf-fg: #16201a; --rf-muted: #586459; --rf-line: #d7dcd3; --rf-accent: #14532d; --rf-on-accent: #fff; --rf-focus: #14532d;
  --rf-ok: #1e7a44; --rf-warn: #9a6200; --rf-bad: #b3321f; --rf-live: #245fa8; --rf-add: #e2f2e6; --rf-del: #fbe6e2;
  --rf-font: Inter, "Segoe UI", system-ui, -apple-system, "Helvetica Neue", sans-serif;
  --c12-now: #e8590c; --c12-now-bg: #fff0e4; --c12-now-fg: #9f3c00; --c12-soon: #c98a0a; --c12-soon-bg: #fcf1cf; --c12-soon-fg: #6b4700; --c12-later: #6a7f94; --c12-later-bg: #e6edf3; --c12-later-fg: #394b5c; }
.c12-app { --c12-q: 324px; --c12-r: 322px; --c12-pad: 44px; --c12-dw: 380px; position: absolute; inset: 0; display: grid; grid-template-columns: var(--c12-q) minmax(0, 1fr) var(--c12-r); background: var(--rf-bg); font-size: 14px; }
.c12-app [hidden] { display: none !important; }
.c12-app .p-now { --fc: var(--c12-now); --tb: var(--c12-now-bg); --tf: var(--c12-now-fg); } .c12-app .p-soon { --fc: var(--c12-soon); --tb: var(--c12-soon-bg); --tf: var(--c12-soon-fg); } .c12-app .p-later { --fc: var(--c12-later); --tb: var(--c12-later-bg); --tf: var(--c12-later-fg); }
.c12-kbd { display: inline-block; min-width: 20px; padding: 0 5px; border: 1px solid var(--rf-line); border-bottom-width: 2px; border-radius: 5px; background: #fff; color: var(--rf-muted); font: 600 12px/18px var(--rf-font); text-align: center; }
.c12-pill { display: inline-block; padding: 1px 9px; border-radius: 999px; background: #fcf1cf; color: #6b4700; font-size: 12px; font-weight: 600; white-space: nowrap; }

/* queue */
.c12-queue { display: flex; flex-direction: column; min-height: 0; background: #ebeee8; border-right: 1px solid var(--rf-line); }
.c12-qhead { flex: none; padding: 18px 20px 8px; }
.c12-brand { display: flex; align-items: center; gap: 9px; font-weight: 700; font-size: 15px; letter-spacing: -.01em; }
.c12-logo { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 7px; background: var(--rf-accent); color: #fff; }
.c12-logo .rf-ic { fill: #fff; }
.c12-qt { display: flex; align-items: center; justify-content: space-between; margin-top: 20px; }
.c12-qt h2 { font-size: 22px; font-weight: 650; letter-spacing: -.015em; }
.c12-wait { padding: 2px 10px; border-radius: 999px; font-size: 13px; font-weight: 650; }
.c12-wait.has { background: var(--c12-now-bg); color: var(--c12-now-fg); } .c12-wait.clear { background: #dcf0e3; color: #14532d; }
.c12-qsub { margin-top: 3px; font-size: 13px; color: var(--rf-muted); }
.c12-qlist { flex: 1; min-height: 0; overflow: auto; padding: 4px 10px 12px; }
.c12-gh { display: flex; align-items: center; gap: 8px; width: 100%; padding: 14px 10px 6px; font-size: 13px; font-weight: 650; color: #34423a; }
.c12-gh .rf-ic { color: var(--fc); } .c12-gc { margin-left: auto; font-weight: 600; color: var(--rf-muted); font-variant-numeric: tabular-nums; }
.c12-gres { border-radius: 8px; color: var(--rf-muted); } .c12-gres:hover { background: rgba(255, 255, 255, .55); color: var(--rf-fg); } .c12-gres .c12-gc { margin-left: 2px; }
.c12-gres.is-pulse .c12-gc { animation: c12-pulse .6s ease-out; }
.c12-rw { display: grid; grid-template-rows: 1fr; margin-bottom: 6px; }
.c12-rw.is-leaving { animation: c12-leave .28s cubic-bezier(.4, 0, .6, 1) forwards; }
.c12-row { display: block; width: 100%; min-height: 0; overflow: hidden; border-radius: 10px; text-align: left; position: relative; transition: background .12s; }
.c12-row:hover { background: rgba(255, 255, 255, .6); }
.c12-rin { display: grid; grid-template-columns: 20px minmax(0, 1fr); gap: 10px; padding: 13px 14px 13px 13px; }
.c12-flagi { padding-top: 2px; color: var(--fc); } .c12-flagi.blk .rf-ic { fill: currentColor; }
.c12-rq { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; font-size: 14px; line-height: 1.4; font-weight: 650; color: var(--rf-fg); }
.c12-rm { display: block; margin-top: 6px; font-size: 12.5px; color: var(--rf-muted); } .c12-rm b { font-weight: 650; color: var(--tf); }
.c12-row.is-sel { background: #fff; box-shadow: 0 1px 3px rgba(20, 40, 28, .14), inset 4px 0 0 var(--fc); }
.c12-row.is-done .c12-rq { font-weight: 400; color: var(--rf-muted); text-decoration: line-through; text-decoration-thickness: 1px; }
.c12-row.is-done .c12-flagi { color: var(--rf-ok); } .c12-row.is-done.is-sel { box-shadow: 0 1px 3px rgba(20, 40, 28, .14), inset 4px 0 0 var(--rf-ok); } .c12-row.is-done .c12-rm b { color: var(--rf-ok); }
.c12-row.is-back { animation: c12-back .7s ease-out; }
.c12-qempty { margin: 18px 10px; font-size: 13px; color: var(--rf-muted); }
.c12-keys { flex: none; display: flex; flex-wrap: wrap; gap: 6px 14px; padding: 12px 20px 14px; border-top: 1px solid var(--rf-line); font-size: 12.5px; color: var(--rf-muted); width: 100%; text-align: left; align-items: center; }
.c12-keys:hover { background: rgba(255, 255, 255, .5); } .c12-keys span { display: inline-flex; align-items: center; gap: 4px; }

/* centre */
.c12-main { position: relative; display: flex; flex-direction: column; min-width: 0; min-height: 0; background: #fff; }
/* the confirmation of the last answer sits in the bar's own flow, so it pushes the reading pane up instead of covering it */
.c12-banner { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; padding: 9px 10px 9px 14px; border: 1px solid #9ccdb0; border-radius: 12px; background: #e3f2e9; color: #0e3d21; }
.c12-banner.is-new { animation: c12-rise .22s ease-out; } .c12-banner .c12-okic { color: #1e7a44; display: grid; flex: none; } .c12-banner > .t { flex: 1; min-width: 0; } .c12-bacts { display: inline-flex; align-items: center; gap: 10px; flex: none; }
.c12-btn { display: inline-flex; align-items: center; gap: 7px; padding: 5px 11px; border: 1px solid var(--rf-line); border-radius: 8px; background: #fff; font-weight: 600; font-size: 13px; white-space: nowrap; }
.c12-btn:hover { border-color: var(--rf-accent); color: var(--rf-accent); }
.c12-x { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 7px; color: var(--rf-muted); } .c12-x:hover { background: rgba(0, 0, 0, .07); color: var(--rf-fg); }
.c12-pane { position: relative; flex: 1; min-height: 0; }
.c12-scroll { position: absolute; inset: 0; overflow: auto; display: flex; flex-direction: column; }
.c12-fade { position: absolute; left: 0; right: 12px; bottom: 0; z-index: 3; height: 26px; background: linear-gradient(rgba(255, 255, 255, 0), #fff 88%); pointer-events: none; }
.c12-qmw { position: sticky; top: 0; z-index: 4; flex: none; height: 0; }
.c12-qmini { position: absolute; left: 0; right: 0; top: 0; display: flex; align-items: center; gap: 10px; height: 38px; box-sizing: border-box; padding: 0 var(--c12-pad); border-bottom: 1px solid var(--rf-line); background: #fff; box-shadow: 0 3px 8px rgba(20, 40, 28, .08); text-align: left; font-size: 14px; font-weight: 650; }   /* fully opaque, so nothing ghosts through it */
.c12-qmini:hover { background: #f4f7f2; } .c12-qmini .rf-ic { flex: none; color: var(--rf-muted); } .c12-qmt { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c12-qmb { flex: none; font-weight: 600; font-size: 13px; color: var(--rf-accent); }
.c12-page { flex: none; width: 100%; max-width: 868px; margin: 0 auto; padding: 24px 44px 20px; } .c12-page.is-in { animation: c12-in .2s ease-out; }
.c12-flagrow { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.c12-tag { display: inline-flex; align-items: center; gap: 8px; padding: 4px 12px 4px 9px; border-radius: 999px; background: var(--tb); color: var(--tf); font-size: 13px; font-weight: 650; }
.c12-tag .rf-ic { color: var(--fc); } .c12-tag.is-done { background: #dcf0e3; color: #14532d; } .c12-tag.is-done .rf-ic { color: #1e7a44; } .c12-tag.blk .rf-ic { fill: currentColor; }
.c12-nav { margin-left: auto; display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--rf-muted); }
.c12-nav button { display: grid; place-items: center; width: 30px; height: 30px; border: 1px solid var(--rf-line); border-radius: 8px; background: #fff; } .c12-nav button:hover:not(:disabled) { border-color: var(--rf-accent); } .c12-nav button:disabled { opacity: .35; cursor: default; }
.c12-q { font-size: 26px; line-height: 1.24; font-weight: 600; letter-spacing: -.018em; color: #0e1912; margin: 0 0 12px; max-width: 30em; }
.c12-why { font-size: 14px; line-height: 1.6; color: #3b473f; max-width: 64ch; margin-bottom: 26px; }
.c12-evh { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; } .c12-evh h2 { font-size: 14px; font-weight: 650; }
.c12-evbtn { margin-left: auto; display: inline-flex; align-items: center; gap: 8px; padding: 6px 8px 6px 12px; border: 1px solid var(--rf-line); border-radius: 8px; background: #fff; font-weight: 650; font-size: 13.5px; }
.c12-evbtn:hover { border-color: var(--rf-accent); color: var(--rf-accent); } .c12-evbtn[aria-expanded="true"] { background: var(--rf-accent); border-color: var(--rf-accent); color: #fff; } .c12-evbtn[aria-expanded="true"] .c12-kbd { background: rgba(255, 255, 255, .16); border-color: rgba(255, 255, 255, .4); color: #fff; }
.c12-card { margin-bottom: 8px; border: 1px solid var(--rf-line); border-radius: 10px; background: #fff; overflow: hidden; } .c12-card.t-na { border-style: dashed; background: #fafbf9; }
.c12-card.is-open { border-color: #aab5a9; box-shadow: 0 2px 10px rgba(20, 40, 28, .07); }
.c12-ch { display: grid; grid-template-columns: 22px 148px minmax(0, 1fr) auto; gap: 12px; align-items: center; width: 100%; padding: 11px 14px; } .c12-ch:hover { background: #f4f7f2; }
.c12-ti { display: grid; place-items: center; color: var(--ic, var(--rf-muted)); }
.t-ok { --ic: var(--rf-ok); } .t-warn { --ic: #b36b00; } .t-live { --ic: var(--rf-live); } .t-bad { --ic: var(--rf-bad); } .t-info { --ic: #4a6b8a; }
.c12-ct { font-weight: 650; } .c12-cs { color: #3b473f; line-height: 1.45; } .c12-cs b { font-weight: 650; color: var(--c12-now-fg); } .c12-cc { display: inline-flex; align-items: center; gap: 4px; justify-content: flex-end; min-width: 86px; color: var(--rf-muted); font-size: 12.5px; font-weight: 600; white-space: nowrap; } .c12-cc .rf-ic { transition: transform .15s; } .c12-card.is-open .c12-cc .rf-ic { transform: rotate(90deg); } .c12-ch:hover .c12-cc { color: var(--rf-accent); }
.c12-cb { padding: 14px 18px 18px 48px; border-top: 1px solid var(--rf-line); background: #fcfdfb; }
.c12-cb p { margin: 0 0 8px; line-height: 1.55; } .c12-cb h4 { margin: 14px 0 6px; font-size: 13px; font-weight: 650; } .c12-cb h4:first-child { margin-top: 0; } .c12-muted { color: var(--rf-muted); }
/* diff lines wrap inside the row (no sideways scrolling, nothing cut at the edge); the narrow drawer scrolls sideways instead */
.c12-cb .rf-dl { min-width: 0; white-space: pre-wrap; } .c12-cb .rf-dl code { white-space: pre-wrap; overflow: visible; overflow-wrap: anywhere; } .c12-drawer .rf-diff { overflow-x: auto; } .c12-drawer .rf-dl { min-width: max-content; } .c12-drawer .rf-dl code { overflow: visible; }
.c12-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 6px 0 4px; }
.c12-side { padding: 11px 13px; border: 1px solid var(--rf-line); border-radius: 9px; background: #fff; } .c12-side b { display: block; font-size: 13px; color: var(--rf-muted); font-weight: 650; }
.c12-side .res { display: block; margin: 2px 0 3px; font-size: 18px; font-weight: 650; } .c12-side.bad { background: #fdf1ee; border-color: #e6b3aa; } .c12-side.bad .res { color: #a02c1a; }
.c12-side.good { background: #eaf6ee; border-color: #a8d3b6; } .c12-side.good .res { color: #166338; } .c12-side.na { border-style: dashed; background: #fafbf9; } .c12-side.na .res { color: var(--rf-muted); }
.c12-side p { margin: 0; font-size: 13.5px; color: #3b473f; } .c12-side ul { margin: 4px 0 0 16px; list-style: disc; font-size: 13.5px; color: #3b473f; }
.c12-tn { display: block; margin-bottom: 8px; font-family: var(--rf-mono); font-size: 12.5px; color: #2e3b32; word-break: break-all; }
.c12-file { margin-bottom: 8px; border: 1px solid var(--rf-line); border-radius: 8px; background: #fff; overflow: hidden; }
.c12-fh { display: grid; grid-template-columns: 52px minmax(0, 1fr) 62px 76px 16px; gap: 10px; align-items: center; width: 100%; padding: 7px 10px; } .c12-fh:hover { background: #f4f7f2; }
.c12-fh code { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c12-fs { justify-self: start; padding: 0 7px; border-radius: 4px; background: var(--rf-wash2); font-size: 12px; } .c12-fs.s-A { background: var(--rf-add); color: var(--rf-ok); }
.c12-fbar { display: flex; height: 6px; border-radius: 3px; overflow: hidden; background: var(--rf-wash2); } .c12-fbar i { display: block; } .c12-fbar .a { background: #3c9a63; } .c12-fbar .d { background: #d0604e; }
.c12-fst { font: 12.5px var(--rf-mono); text-align: right; white-space: nowrap; } .c12-fst .a { color: var(--rf-ok); } .c12-fst .d { color: var(--rf-bad); } .c12-file .c12-fc { color: var(--rf-muted); transition: transform .15s; } .c12-file.is-open .c12-fc { transform: rotate(90deg); }
.c12-file .rf-diff { margin: 0; border: 0; border-top: 1px solid var(--rf-line); border-radius: 0; } .c12-file .rf-diff-head { display: none; }
.c12-unf { margin-left: 6px; padding: 0 6px; border-radius: 4px; background: var(--rf-warn-bg); color: var(--rf-warn-fg); font: 600 12px var(--rf-font); }
.c12-metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 0 32px; } .c12-metrics .rf-metric { padding: 5px 0; border-bottom: 1px solid var(--rf-line); }
.c12-kind { display: inline-block; margin-right: 6px; padding: 0 7px; border-radius: 4px; background: var(--rf-wash2); font-size: 12px; font-weight: 650; } .c12-kind.fact { background: #dcefe3; color: #1d5a37; } .c12-kind.hypothesis { background: #fff1cc; color: #5e4300; } .c12-kind.rejected { background: #f6dcd7; color: #7a2218; } .c12-kind.issue { background: #e6edf3; color: #394b5c; }
.c12-note { padding: 8px 0; border-bottom: 1px solid var(--rf-line); line-height: 1.5; } .c12-note small { display: block; color: var(--rf-muted); font-size: 12.5px; }
.c12-clear { padding-top: 24px; } .c12-clearic { display: grid; place-items: center; width: 56px; height: 56px; margin-bottom: 18px; border-radius: 16px; background: #dcf0e3; color: #14532d; }
.c12-reslist { margin: 4px 0 22px; border-top: 1px solid var(--rf-line); } .c12-reslist li { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 16px; align-items: start; padding: 14px 0; border-bottom: 1px solid var(--rf-line); } .c12-reslist b { display: block; font-size: 16px; font-weight: 650; } .c12-reslist .q { display: block; margin-top: 2px; color: var(--rf-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c12-reslist .c { display: block; margin-top: 4px; } .c12-reslist .acts { display: flex; gap: 10px; align-items: center; }

/* decide bar */
/* the bar is a docked row under the reading pane, not an overlay: the pane scrolls on its own and its last row always ends clear of the bar */
.c12-decide { position: relative; z-index: 5; flex: none; padding: 14px 0 9px; border-top: 1px solid var(--rf-line); background: #f4f6f2; }
.c12-decide-in { position: relative; width: 100%; max-width: 868px; margin: 0 auto; padding: 0 var(--c12-pad); }
.c12-ask { flex: none; padding: 9px 0 10px; background: #fff; border-top: 1px solid var(--rf-line); } .c12-ask-in { width: 100%; max-width: 868px; margin: 0 auto; padding: 0 44px; }
.c12-optgrid { display: grid; grid-template-columns: repeat(var(--n, 3), minmax(0, 1fr)); gap: 10px; }
.c12-opt { position: relative; display: block; min-height: 96px; padding: 11px 14px 12px; border: 1.5px solid var(--rf-line); border-radius: 12px; background: #fff; text-align: left; transition: border-color .12s, box-shadow .12s, transform .08s, background .12s; }
.c12-opt:hover:not(:disabled) { border-color: var(--rf-accent); box-shadow: 0 3px 10px rgba(20, 83, 45, .16); } .c12-opt:active:not(:disabled) { transform: translateY(1px); } .c12-opt.is-rec { border-color: #78a98c; }
.c12-opt:disabled { cursor: default; } .c12-opt:disabled:not(.is-chosen) { opacity: .55; background: #f1f3ef; }
.c12-opt.is-armed { --arm: var(--rf-accent); border-color: var(--arm); background: #fff; box-shadow: 0 0 0 2px var(--arm), 0 5px 16px rgba(20, 40, 28, .2); } .c12-opt.is-armed.tone-stop { --arm: var(--rf-bad); }
.c12-opt.is-armed .c12-optk { background: var(--arm); color: #fff; } .c12-opt.is-armed .c12-optl em { background: var(--arm); border-color: var(--arm); color: #fff; }
.c12-optk { display: inline-grid; place-items: center; width: 24px; height: 24px; margin-right: 8px; border-radius: 7px; background: #edf0ea; font-weight: 700; font-size: 13px; color: #35433a; vertical-align: 1px; }
.c12-optl { display: block; font-size: 16px; font-weight: 650; line-height: 1.3; } .c12-optl em { position: absolute; top: -10px; right: 12px; padding: 1px 9px; border-radius: 999px; background: #dcefe3; border: 1px solid #a8d3b6; color: #14532d; font-style: normal; font-size: 12px; font-weight: 650; }
.c12-opth { display: block; margin-top: 4px; font-size: 13px; line-height: 1.4; color: var(--rf-muted); } .c12-hs { display: none; }
.c12-opt.is-chosen.tone-stop { background: #8f2a1a; border-color: #8f2a1a; box-shadow: 0 3px 12px rgba(143, 42, 26, .32); }
.c12-opt.is-chosen { background: var(--rf-accent); border-color: var(--rf-accent); color: #fff; box-shadow: 0 3px 12px rgba(20, 83, 45, .35); } .c12-opt.is-chosen .c12-optk { background: rgba(255, 255, 255, .2); color: #fff; } .c12-opt.is-chosen .c12-opth { color: rgba(255, 255, 255, .88); } .c12-opt.is-chosen .c12-optl em { background: #fff; border-color: #fff; color: #14532d; }
.c12-prev { display: flex; align-items: center; gap: 10px; min-height: 40px; margin-top: 4px; line-height: 1.45; color: #2c382f; }
.c12-prev .lead { color: var(--rf-muted); } .c12-prev .c12-okic { color: #1e7a44; display: grid; flex: none; } .c12-prev .t { flex: 1; min-width: 0; }
.c12-pills { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; flex: none; }
.c12-gate { display: inline-flex; align-items: center; gap: 4px; padding: 1px 9px 1px 7px; border-radius: 999px; background: #e6edf3; color: #394b5c; font-size: 12px; font-weight: 600; white-space: nowrap; } .c12-gate .rf-ic { vertical-align: 0; }
/* step two for the answers that move main or delete a branch: select first, read exactly what happens, then confirm */
.c12-prev.is-armed { margin-top: 10px; align-items: stretch; }
.c12-confirm { --arm: var(--rf-accent); flex: 1; min-width: 0; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 8px 18px; align-items: center; padding: 11px 12px 11px 14px; border: 1.5px solid var(--arm); border-radius: 12px; background: #fff; box-shadow: 0 4px 16px rgba(20, 40, 28, .16); } .c12-confirm.tone-stop { --arm: var(--rf-bad); }
.c12-cft { display: flex; align-items: center; flex-wrap: wrap; gap: 4px 10px; font-size: 15px; line-height: 1.35; } .c12-cft .c12-optk { margin: 0; background: var(--arm); color: #fff; } .c12-cft b { font-weight: 700; } .c12-cft .c12-pill { margin-left: 2px; }
.c12-cfh { margin: 4px 0 0; font-size: 13.5px; line-height: 1.45; color: #2c382f; }
.c12-cfd { display: flex; flex-wrap: wrap; gap: 3px 18px; margin: 7px 0 0; } .c12-cfd div { display: inline-flex; gap: 6px; align-items: baseline; min-width: 0; } .c12-cfd dt { flex: none; font-size: 12.5px; color: var(--rf-muted); } .c12-cfd dd { margin: 0; font: 12.5px/1.4 var(--rf-mono); color: #2e3b32; overflow-wrap: anywhere; }
.c12-cfn { margin: 7px 0 0; font-size: 13px; line-height: 1.45; color: #3b473f; } .c12-cfn b { font-weight: 650; color: var(--arm); }
.c12-cfb { display: flex; flex-direction: column; gap: 6px; align-items: stretch; } .c12-cfb .c12-btn { justify-content: center; padding: 7px 11px; }
.c12-go { display: inline-flex; align-items: center; justify-content: center; gap: 10px; padding: 9px 14px; border-radius: 9px; background: var(--arm); color: #fff; font-weight: 650; font-size: 14px; white-space: nowrap; } .c12-go:hover { filter: brightness(1.14); } .c12-go .c12-kbd { background: rgba(255, 255, 255, .18); border-color: rgba(255, 255, 255, .5); color: #fff; }
.c12-askrow { position: relative; display: flex; align-items: center; gap: 10px; } .c12-askrow > .rf-ic { color: var(--rf-muted); } .c12-askrow .rf-chatform { flex: 1; }
.c12-askrow .rf-chatform input { padding: 9px 40px 9px 12px; border-radius: 10px; background: #fff; } .c12-askrow .rf-chatform input:focus { outline: 2px solid var(--rf-accent); outline-offset: 0; border-color: var(--rf-accent); }
.c12-askrow .rf-sendbtn { width: 38px; border-radius: 10px; } .c12-askrow .c12-kbd { position: absolute; right: 56px; top: 50%; transform: translateY(-50%); pointer-events: none; }
.c12-reply { display: grid; gap: 4px; margin-bottom: 8px; padding: 9px 10px 9px 14px; border-left: 3px solid var(--rf-accent); background: #fff; border-radius: 0 8px 8px 0; font-size: 13.5px; line-height: 1.45; position: relative; }
.c12-reply div { padding-right: 70px; } .c12-reply b { font-weight: 650; margin-right: 6px; } .c12-reply .acts { position: absolute; right: 6px; top: 6px; display: flex; gap: 2px; align-items: center; }
.c12-reply .c12-pill { margin-right: 4px; padding: 0 8px; } .c12-reply .clamp { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; padding-right: 70px; }

/* rail */
.c12-col { display: flex; flex-direction: column; min-width: 0; min-height: 0; border-left: 1px solid var(--rf-line); background: var(--rf-bg); }
.c12-rail { flex: 1; min-height: 0; overflow: auto; background: var(--rf-bg); padding-bottom: 2px; }
.c12-proj { padding: 12px 20px 9px; border-bottom: 1px solid var(--rf-line); } .c12-ptop { display: flex; align-items: baseline; justify-content: space-between; gap: 10px; } .c12-pname { font-size: 18px; font-weight: 650; letter-spacing: -.012em; }
.c12-pmeta { display: flex; flex-wrap: wrap; gap: 2px 14px; margin-top: 3px; font-size: 13px; color: var(--rf-muted); } .c12-pmeta span { display: inline-flex; align-items: center; gap: 5px; }
.c12-rs { padding: 9px 20px 9px; border-bottom: 1px solid var(--rf-line); } .c12-rs h3 { display: flex; align-items: baseline; gap: 8px; margin-bottom: 7px; font-size: 13px; font-weight: 650; color: #34423a; } .c12-rs h3 .sub { font-weight: 400; color: var(--rf-muted); }
.c12-rtopline { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; font-size: 14px; } .c12-rnum { color: var(--rf-muted); font-size: 13px; }
.c12-rtitle { font-size: 14px; font-weight: 650; line-height: 1.35; margin-bottom: 6px; }
.c12-clockrow { display: flex; align-items: baseline; gap: 10px; } .c12-clock { font-size: 32px; line-height: 1; font-weight: 600; letter-spacing: -.025em; font-variant-numeric: tabular-nums; } .c12-clockl { font-size: 13px; color: var(--rf-muted); }
.c12-sbar { display: flex; gap: 3px; margin: 8px 0 6px; } .c12-sbar i { flex: 1; height: 7px; border-radius: 2px; background: #d8ddd4; } .c12-sbar .s-done { background: #3c9a63; } .c12-sbar .s-current { background: var(--rf-live); } .c12-sbar .s-stopped { background: var(--rf-bad); } .c12-sbar .s-notreached { background: repeating-linear-gradient(135deg, #d8ddd4 0 3px, #eceee8 3px 6px); }
.c12-ans { margin: 5px 0 2px; padding: 3px 9px; border: 1px dashed #b3bdb1; border-radius: 8px; background: rgba(255, 255, 255, .6); font-size: 12.5px; line-height: 1.35; color: #3b473f; } .c12-ans b { font-weight: 650; }
.c12-step { font-weight: 650; font-size: 14px; } .c12-last { margin-top: 5px; font-size: 13px; line-height: 1.45; color: var(--rf-muted); } .c12-last span { font-weight: 650; color: #3b473f; }
.c12-rail .rf-model { width: 100%; justify-content: space-between; padding: 7px 12px; border-radius: 10px; font-size: 14px; } .c12-rail .rf-model-r { font-size: 13px; }
.c12-fine { margin-top: 8px; font-size: 13px; line-height: 1.45; color: var(--rf-muted); }
.c12-chips { display: flex; flex-wrap: wrap; gap: 5px 6px; } .c12-lbl { margin: 8px 0 5px; font-size: 13px; line-height: 1.4; color: var(--rf-muted); }
.c12-rail .rf-skill { font-size: 12.5px; padding: 1px 9px 1px 3px; background: #fff; } .c12-rail .rf-skill.is-available { background: transparent; }
/* nothing that carries meaning is under 12px: skill monograms, step numbers, test names and tags are raised from the kernel's 11 to 11.5px sizes */
.c12-app .rf-diff-planned code { font-size: 12px; } .c12-app .rf-skill-mono { min-width: 24px; height: 24px; padding: 0 2px; font-size: 12px; } .c12-app .rf-step-n { width: 22px; height: 22px; font-size: 12px; } .c12-app .rf-test-n, .c12-app .rf-tag, .c12-app .rf-diff-status, .c12-app .rf-diff-partial { font-size: 12px; } .c12-app .rf-steps li { grid-template-columns: 24px 1fr; }
/* the same floor for the kernel pieces that draw outside the rail and the page: the chat thread meta, the file name in a diff header (code is .92em), and the skill and model popovers */
.rf-root .rf-msg-w, .rf-root .rf-model-row em, .rf-root .rf-pop .rf-skill-mono, .rf-root .rf-diff-head code { font-size: 12px; }
.c12-s-run { padding-bottom: 4px; border-bottom: 0; } .c12-s-old { padding-top: 7px; }
.c12-oshort { display: none; }
.c12-older { display: grid; grid-template-columns: minmax(0, 1fr) 16px; gap: 2px 8px; width: 100%; margin-top: 0; padding: 7px 12px; border: 1px dashed #b3bdb1; border-radius: 10px; background: rgba(255, 255, 255, .5); text-align: left; align-items: center; } .c12-older:hover, .c12-older[aria-expanded="true"] { background: #fff; border-style: solid; border-color: var(--rf-accent); }
.c12-older .rf-ic { grid-column: 2; grid-row: 1 / 4; color: var(--rf-muted); } .c12-ostat { font-size: 13px; font-weight: 650; color: var(--rf-bad); display: inline-flex; align-items: center; } .c12-older b { font-weight: 650; } .c12-ometa { font-size: 13px; color: var(--rf-muted); line-height: 1.4; }
.c12-goal { margin-top: 10px; line-height: 1.45; font-size: 13.5px; color: #3b473f; } .c12-more { flex: none; color: var(--rf-accent); font-weight: 650; font-size: 13px; text-decoration: underline; text-underline-offset: 3px; } .c12-more .s { display: none; }
.c12-skn { margin: 0 0 8px; font-size: 13px; line-height: 1.4; color: var(--c12-now-fg); } .c12-skw { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 2px 7px; max-width: 100%; } .c12-skt { font-size: 12px; color: var(--c12-now-fg); font-weight: 600; } .c12-skw.is-joining .c12-skt { color: var(--rf-accent); }
.c12-skw.is-leaving .rf-skill { border-style: dashed; border-color: var(--c12-now); color: var(--rf-muted); } .c12-skw.is-leaving .rf-skill-name { text-decoration: line-through; text-decoration-thickness: 1px; }

/* dock, drawer, help */
/* the dock sits under the rail in the same column, so the rail scrolls clear of it instead of running underneath */
.c12-dock { position: relative; flex: none; z-index: 20; padding: 8px 14px; border-top: 1px solid var(--rf-line); background: #eef0eb; }
.c12-dockbtn { display: flex; align-items: center; gap: 9px; width: 100%; padding: 8px 10px 8px 12px; border: 1px solid var(--rf-line); border-radius: 10px; background: #fff; font-weight: 650; font-size: 14px; } .c12-dockbtn:hover { border-color: var(--rf-accent); } .c12-dockbtn .hint { font-weight: 400; font-size: 13px; color: var(--rf-muted); }
.c12-dockbtn .n { margin-left: auto; min-width: 22px; padding: 0 6px; border-radius: 11px; background: var(--rf-accent); color: #fff; font-size: 12px; text-align: center; line-height: 22px; } .c12-dock.is-open .c12-dockbtn { border-color: var(--rf-accent); }
.c12-dockpanel { display: none; position: absolute; right: 10px; bottom: calc(100% + 8px); flex-direction: column; width: calc(100% - 20px); height: min(430px, calc(100cqh - 130px)); border: 1px solid var(--rf-line); border-radius: 14px; background: #fff; box-shadow: 0 16px 44px rgba(20, 40, 28, .28); overflow: hidden; }
.c12-dock.is-open .c12-dockpanel { display: flex; animation: c12-in .16s ease-out; }
.c12-dockh { display: flex; align-items: center; gap: 8px; padding: 10px 10px 10px 14px; border-bottom: 1px solid var(--rf-line); background: #f6f7f4; } .c12-dockh b { font-size: 14px; } .c12-dockh span { flex: 1; font-size: 12.5px; color: var(--rf-muted); }
.c12-dthread { flex: 1; min-height: 0; overflow: auto; padding: 12px; } .c12-dform { flex: none; padding: 10px; border-top: 1px solid var(--rf-line); }
.c12-drawerwrap { position: absolute; top: 0; bottom: 0; left: 0; right: var(--c12-r); overflow: hidden; pointer-events: none; z-index: 30; }
.c12-drawer { position: absolute; top: 0; right: 0; bottom: 0; width: var(--c12-dw); max-width: 96%; display: flex; flex-direction: column; background: #fff; border-left: 1px solid var(--rf-line); box-shadow: -18px 0 44px rgba(20, 40, 28, .2); transform: translateX(104%); visibility: hidden; pointer-events: auto; transition: transform .26s cubic-bezier(.3, .8, .2, 1), visibility 0s .26s; }
.c12-drawer.is-open { transform: none; visibility: visible; transition: transform .26s cubic-bezier(.3, .8, .2, 1); }
.c12-dh { flex: none; display: flex; gap: 10px; align-items: flex-start; padding: 18px 16px 14px 22px; border-bottom: 1px solid var(--rf-line); } .c12-dh > div { flex: 1; min-width: 0; } .c12-dh h2 { margin: 4px 0 3px; font-size: 18px; font-weight: 650; line-height: 1.3; } .c12-dh p { font-size: 13px; color: var(--rf-muted); }
.c12-dlive { flex: none; display: flex; align-items: flex-start; gap: 2px; padding: 8px 22px; border-bottom: 1px solid var(--rf-line); background: var(--rf-wash); font-size: 13px; line-height: 1.4; color: #3b473f; } .c12-dlive .rf-dot { margin: 6px 8px 0 0; }
.c12-db { flex: 1; min-height: 0; overflow: auto; padding: 4px 22px 22px; } .c12-db ul.c12-bl { list-style: disc; padding-left: 18px; display: grid; gap: 3px; line-height: 1.45; } .c12-db h4 { margin: 18px 0 6px; font-size: 13px; font-weight: 650; } .c12-db p { line-height: 1.5; margin: 0 0 6px; }
.c12-ev-l { display: grid; gap: 7px; } .c12-ev-l li { display: grid; grid-template-columns: 46px 1fr; gap: 8px; font-size: 13.5px; line-height: 1.4; } .c12-ev-l time { font: 12.5px var(--rf-mono); color: var(--rf-muted); padding-top: 1px; } .c12-ev-l span { min-width: 0; overflow-wrap: anywhere; }
.c12-help { position: absolute; inset: 0; z-index: 40; display: grid; place-items: center; background: rgba(14, 25, 18, .42); }
.c12-helpcard { width: 520px; max-width: 92%; padding: 22px 26px 22px; border-radius: 16px; background: #fff; box-shadow: 0 24px 60px rgba(0, 0, 0, .35); } .c12-helpcard h2 { margin-bottom: 14px; font-size: 20px; font-weight: 650; display: flex; align-items: center; }
.c12-helpcard h2 .c12-x { margin-left: auto; } .c12-helpcard .c12-fine { margin-top: 14px; } .c12-helpcard dl { display: grid; grid-template-columns: 112px 1fr; gap: 9px 14px; align-items: center; } .c12-helpcard dt { white-space: nowrap; } .c12-helpcard dd { margin: 0; color: #3b473f; }

@keyframes c12-leave { 0% { grid-template-rows: 1fr; opacity: 1; transform: none; } 45% { opacity: .35; transform: translateX(26px); } 100% { grid-template-rows: 0fr; opacity: 0; transform: translateX(34px); margin-bottom: 0; } }
@keyframes c12-in { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes c12-rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes c12-pulse { 0% { transform: scale(1.7); color: #14532d; } 100% { transform: none; } }
@keyframes c12-back { 0%, 35% { background: #fff; box-shadow: 0 0 0 3px #7fbf97, 0 1px 3px rgba(20, 40, 28, .14), inset 4px 0 0 var(--fc); } 100% { } }
@media (prefers-reduced-motion: reduce) { .c12-app *, .c12-app *::before { animation: none !important; transition: none !important; } }
@container rf (max-width: 1250px) {
${C12_COMPACT}
}
/* the same compaction for short windows (a 1280 or 1366 wide laptop is 720 to 800 tall), so the answer bar never starves the reading pane */
@container rf (max-height: 800px) {
${C12_COMPACT}
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store, fmt = ctx.fmt;
    var sel = null, selChanged = false, lastScenario = null;
    var seen = {}, leaving = {}, undo = { running: [], interrupted: [], ready: [] };
    var banner = null, bannerFresh = false;
    var openEv = {}, fileOpen = {};
    var resOpen = false, pulseRes = false, backId = null, previewOpt = null;
    var dockOpen = false, drawerOpen = false, drawerMode = 'older', helpOpen = false, replyDismissed = 0;
    var renderedScenario = null;
    var arm = null;   /* {did, oid, sc}: an option that is selected but not yet confirmed (accept, reject, restart, discard) */

    root.innerHTML = '<div class="c12-app">' +
      '<aside class="c12-queue" aria-label="Decision queue"><div class="c12-qhead"></div><div class="c12-qlist"></div>' +
      '<button type="button" class="c12-keys" data-c12-help aria-label="Show all keyboard shortcuts"><span><kbd class="c12-kbd">j</kbd><kbd class="c12-kbd">k</kbd> move</span><span><kbd class="c12-kbd">1</kbd><kbd class="c12-kbd">2</kbd><kbd class="c12-kbd">3</kbd> choose</span><span><kbd class="c12-kbd">Enter</kbd> confirm</span><span><kbd class="c12-kbd">Esc</kbd> cancel</span><span><kbd class="c12-kbd">e</kbd> evidence</span><span><kbd class="c12-kbd">?</kbd> all keys</span><span><kbd class="c12-kbd">z</kbd> undo (simulation only)</span></button></aside>' +
      '<main class="c12-main"><div class="c12-pane"><div class="c12-scroll"><div class="c12-qmw"><button type="button" class="c12-qmini" data-c12-top hidden aria-label="Back to the top of this decision">' + icon('chevron-up', 15) + '<span class="c12-qmt"></span><span class="c12-qmb">Back to the question</span></button></div><div class="c12-page"></div></div><div class="c12-fade" aria-hidden="true" hidden></div></div>' +
      '<div class="c12-decide"><div class="c12-decide-in"><div class="c12-banner" role="status" hidden></div><div class="c12-opts"></div><div class="c12-prev"></div></div></div>' +
      '<div class="c12-ask"><div class="c12-ask-in"><div class="c12-reply" hidden></div><div class="c12-askrow">' + icon('chat', 17) + ui.chatForm('Ask about this decision') + '<kbd class="c12-kbd">/</kbd></div></div></div></main>' +
      '<div class="c12-col"><aside class="c12-rail" aria-label="Project context"></aside>' +
      '<div class="c12-dock"><div class="c12-dockpanel" role="dialog" aria-label="Chat"><div class="c12-dockh"><b>Chat</b><span>Replies are simulated</span><button type="button" class="c12-x" data-c12-dock aria-label="Close chat">' + icon('x', 15) + '</button></div><div class="c12-dthread"></div><div class="c12-dform">' + ui.chatForm('Message RockFlow') + '</div></div>' +
      '<button type="button" class="c12-dockbtn" data-c12-dock aria-expanded="false" aria-haspopup="dialog" data-fk="dock"></button></div></div>' +
      '<div class="c12-drawerwrap"><section class="c12-drawer" role="dialog" aria-label="Older run"></section></div>' +
      '<div class="c12-help" hidden><div class="c12-helpcard" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts"></div></div></div>';
    var $ = function (s) { return root.querySelector(s); };
    var qhead = $('.c12-qhead'), qlist = $('.c12-qlist'), bannerEl = $('.c12-banner'), scrollEl = $('.c12-scroll'), page = $('.c12-page'), qmini = $('.c12-qmini');
    var fadeEl = $('.c12-fade'), optsEl = $('.c12-opts'), prevEl = $('.c12-prev'), decideEl = $('.c12-decide'), replyEl = $('.c12-reply'), rail = $('.c12-rail'), dock = $('.c12-dock');
    var dthread = $('.c12-dthread'), dockBtn = $('.c12-dockbtn'), drawer = $('.c12-drawer'), helpEl = $('.c12-help');
    $('.c12-helpcard').innerHTML = '<h2>Keyboard shortcuts<button type="button" class="c12-x" data-c12-help-close aria-label="Close shortcuts">' + icon('x', 15) + '</button></h2><dl>' +
      [['j  k', 'Move down and up the queue'], ['1  2  3', 'Choose that option. Accept, reject, restart and discard only select it first.'], ['Enter', 'Confirm the selected accept, reject, restart or discard'], ['Esc', 'Cancel a selection, or close whatever is open, then step back'], ['e', 'Open or close all evidence on this decision'], ['z', 'Undo the last answer (simulation only)'], ['o', 'Open the older run #41'], ['b', 'Read the project brief'], ['c', 'Open or close the chat dock'], ['/', 'Ask about this decision']].map(function (r) {
        return '<dt>' + r[0].split('  ').map(function (k) { return '<kbd class="c12-kbd">' + k + '</kbd>'; }).join(' ') + '</dt><dd>' + r[1] + '</dd>'; }).join('') + '</dl><p class="c12-fine">Every outcome in this demo is simulated. Nothing is merged, saved or sent.</p><p class="c12-fine">Undo exists only because this is a simulation. In RockFlow, accepting moves main and rejecting deletes the candidate, and neither is casually reversible.</p><p class="c12-fine">While this sheet is open, only Esc or ? closes it. Every other key does nothing.</p>';

    /* ---------- state helpers ---------- */
    function byId(v, id) { return v.decisions.filter(function (d) { return d.id === id; })[0] || null; }
    function cur(v) { return sel ? byId(v, sel) : null; }
    function groups(v) {
      var g = { now: [], soon: [], later: [], resolved: [] };
      v.decisions.forEach(function (d) { if (d.answered && !leaving[d.id]) g.resolved.push(d); else g[d.priority].push(d); });
      return g;
    }
    function order(v) { var g = groups(v); return g.now.concat(g.soon, g.later, resOpen ? g.resolved : []); }
    function fullOrder(v) { var g = groups(v); return g.now.concat(g.soon, g.later, g.resolved); }
    function pendingOf(v) { return fullOrder(v).filter(function (d) { return !d.answered; }); }
    function nextPendingAfter(v, id) {
      var all = fullOrder(v), i = -1;
      all.forEach(function (d, k) { if (d.id === id) i = k; });
      var after = all.slice(i + 1).filter(function (d) { return !d.answered; }), before = all.slice(0, Math.max(i, 0)).filter(function (d) { return !d.answered; });
      return (after[0] || before[0] || {}).id || null;
    }
    function active() { var a = root.getRootNode().activeElement; return a && a.getAttribute ? a.getAttribute('data-fk') : null; }
    function refocus(key, had) {
      var el = key ? root.querySelector('[data-fk="' + key + '"]') : null;
      if (el && el !== root.getRootNode().activeElement) { try { el.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
      var a = root.getRootNode().activeElement;
      if (had && !ctx.static && (!a || !root.parentNode.contains(a) || !a.getClientRects().length)) ctx.focus();   /* the focused control was replaced or hidden: keep keyboard shortcuts alive */
    }
    function hasFocus() { var a = root.getRootNode().activeElement; return !!(a && root.parentNode.contains(a)); }
    /* the line under the options is a preview, so it must never read as if the answer was already given */
    function preview(t) { t = clean(t).replace(/^Accepted \(simulated\)\.\s*/, 'Simulated accept. ').replace(/would now be at/, 'would then be at').replace(/Here nothing changed\./, 'Here nothing changes.'); return t; }
    function clean(t) { t = String(t || '').replace(/^Simulated:\s*/, ''); return t.charAt(0).toUpperCase() + t.slice(1); }
    function pill(t) { return /simulated/i.test(t) && !/^Simulated:/.test(t) ? '' : '<span class="c12-pill">' + esc(ctx.copy.simShort) + '</span>'; }
    var HINT_SHORT = { 'confirm-waitlist:ask': 'Keeps the waitlist, asks again at review.' };   /* UI-only shorter wording for one long hint, used when the answer bar is narrow */
    var UNDO_TIP = 'Undo exists only because this is a simulation. In RockFlow, accepting moves main and rejecting deletes the candidate, and neither is casually reversible.';
    function priLabel(d) { return (d.blocking ? 'Blocking' : 'Not blocking') + ': ' + d.due; }
    /* Answers that move main or delete work are a deliberate two steps: select, read exactly what happens, then confirm.
       Every fact shown comes from the view (branch, commit, base, file counts), none is invented. Returns null for one-step answers. */
    function guardOf(v, d, o) {
      var r = v.run, p = v.project, files = v.diff.totals.files, key = d.id + ':' + o.id, base = p.baseBranch + ' at ' + p.baseCommit, old = v.older, rev = null;
      (d.checklist || []).forEach(function (c) { if (c.label === 'Independent review') rev = c.detail; });
      var written = [['Files', files + ' written, unverified']];
      if (key === 'accept-candidate:accept') return { go: 'Confirm accept', stop: false, rows: [['Branch', r.branch], ['Commit', r.commit], ['Base', base]], extra: ['Review', rev || v.evidence.review.statusLabel],
        caution: 'In RockFlow this moves main and is not casually reversible. Here it is simulated: nothing is merged.' };
      if (key === 'accept-candidate:reject') return { go: 'Confirm reject', stop: true, rows: [['Branch', r.branch], ['Commit', r.commit], ['Base', base]], extra: null,
        caution: 'In RockFlow this deletes the candidate branch and cannot be undone from here. Here it is simulated: nothing is deleted.' };
      if (key === 'resume-or-restart:restart') return { go: 'Confirm restart', stop: true, rows: [['Branch', r.branch], ['Base', base]].concat(written), extra: null,
        caution: 'In RockFlow the written files are lost when the branch is reset. Here it is simulated: nothing is reset.' };
      if (key === 'resume-or-restart:discard') return { go: 'Confirm discard', stop: true, rows: [['Branch', r.branch], ['Base', base]].concat(written), extra: null,
        caution: 'In RockFlow this deletes the candidate branch. Here it is simulated: nothing is deleted.' };
      if (key === 'resume-41:discard') return { go: 'Confirm discard', stop: true, rows: [['Branch', old.branch], ['Base', base], ['Change', old.diff.path + ', ' + fmt.signed(old.diff.add, old.diff.del) + ', never verified']], extra: null,
        caution: 'In RockFlow this deletes the run and its branch. Here it is simulated: nothing is deleted.' };
      return null;
    }

    /* ---------- evidence cards ---------- */
    function proofBody(v) {
      var e = v.evidence, p = e.proof, b = e.behavior, ready = p.after.recorded;
      var h = '<span class="c12-tn">' + esc(p.test) + '</span><div class="c12-pair"><div class="c12-side bad"><b>On main</b><span class="res">Fails</span><p>' + esc(p.before.detail) + '</p></div>' +
        (ready ? '<div class="c12-side good"><b>On the candidate</b><span class="res">Passes</span><p>' + esc(p.after.detail) + '</p></div>' : '<div class="c12-side na"><b>On the candidate</b><span class="res">Not recorded</span><p>' + esc(p.after.detail) + '</p></div>') + '</div>';
      h += '<h4>What a traveler sees</h4><p class="c12-muted">' + esc(b.request) + '</p><div class="c12-pair"><div class="c12-side bad"><b>' + esc(b.before.label) + '</b><span class="res">' + esc(b.before.headline) + '</span><ul>' + b.before.lines.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        (b.after ? '<div class="c12-side good"><b>' + esc(b.after.label) + '</b><span class="res">' + esc(b.after.headline) + '</span><ul>' + b.after.lines.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' : '<div class="c12-side na"><b>On the candidate</b><span class="res">Not recorded</span><p>' + esc(b.afterNote) + '</p></div>') + '</div>';
      return h;
    }
    function checksBody(v, withReview) {
      var e = v.evidence;
      return '<p><b>Main:</b> ' + esc(e.checks.base.label) + '. <b>Candidate:</b> ' + esc(e.checks.candidate.label) + '</p>' + ui.testRows(v) +
        '<p class="c12-muted" style="margin-top:8px">Showing the ' + e.tests.length + ' checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>' + (withReview ? '<h4>Independent review</h4><p>' +
        (e.review.caveat ? '<b>' + esc(e.review.statusLabel) + '.</b> ' + esc(e.review.caveat) : 'Not started. It begins at step 6, once the checks have run.') + '</p>' : '');
    }
    function reviewBody(v) {
      var e = v.evidence, m = v.models;
      return '<p><b>' + esc(m.reviewer.name) + '</b> reviewed the change that <b>' + esc(m.active.name) + '</b> wrote. ' + esc(m.reviewerRule) + '</p><p><b>' + esc(e.review.statusLabel) + '.</b> ' + esc(e.review.caveat || 'No review has run yet.') + '</p>';
    }
    function diffBody(v) {
      var files = v.diff.files, max = 1;
      files.forEach(function (f) { max = Math.max(max, f.add + f.del); });
      var h = '<p class="c12-muted">' + esc(v.diff.note) + ' Open a file to read its hunks. A skill chip on a hunk shows which skill shaped it.</p>';
      files.forEach(function (f) {
        var open = fileOpen[f.path] === undefined ? f.path === 'booking/rebook.py' : fileOpen[f.path];
        h += '<div class="c12-file' + (open ? ' is-open' : '') + '"><button type="button" class="c12-fh" data-c12-file="' + esc(f.path) + '" data-fk="file:' + esc(f.path) + '" aria-expanded="' + open + '"><span class="c12-fs s-' + esc(f.status) + '">' + (f.status === 'A' ? 'New' : 'Edited') + '</span><code>' + esc(f.path) + (f.complete === false ? '<span class="c12-unf">unfinished</span>' : '') + '</code>' +
          '<span class="c12-fbar" style="width:' + Math.max(18, Math.round(62 * (f.add + f.del) / max)) + 'px"><i class="a" style="flex:' + f.add + '"></i><i class="d" style="flex:' + f.del + '"></i></span><span class="c12-fst"><span class="a">+' + f.add + '</span> <span class="d">−' + f.del + '</span></span><span class="c12-fc">' + icon('chevron-right', 14) + '</span></button>' + (open ? ui.diff(f, { why: true, view: v }) : '') + '</div>';
      });
      if (v.diff.planned.length) h += '<div class="rf-diff-planned">Not written yet: ' + v.diff.planned.map(function (p) { return '<code>' + esc(p.path) + '</code>'; }).join(', ') + '</div>';
      return h;
    }
    function stateBody(v) {
      return ui.stepsList(v) + '<p class="c12-muted" style="margin-top:8px">' + esc(v.run.cause || v.run.sentence) + '</p>';
    }
    function mainBody(v) {
      return '<p><b>' + esc(v.project.baseBranch) + '</b> is at <code>' + esc(v.project.baseCommit) + '</code>, "' + esc(v.project.baseSubject) + '". The candidate is <code>' + esc(v.run.branch) + '</code> at <code>' + esc(v.run.commit) + '</code>.</p><p>Accepting would move main to the candidate. In this demo nothing moves: no merge, no push.</p>';
    }
    function olderLines(o) {
      return '<div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(o.diff.path) + '</code><span class="rf-diff-stat"><b class="a">+' + o.diff.add + '</b> <b class="d">−' + o.diff.del + '</b></span><span class="rf-diff-partial">unfinished</span></div>' +
        o.diff.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>';
    }
    function olderState(v) {
      var o = v.older;
      return ui.stepsList({ steps: o.steps }) + '<p style="margin-top:8px"><b>Cause:</b> ' + esc(o.cause) + '</p><p><b>Last recorded:</b> ' + esc(o.lastRecorded) + '</p>';
    }
    function notesBody(v) {
      var K = [['fact', 'Facts'], ['hypothesis', 'Hypotheses, not verified'], ['rejected', 'Rejected approaches'], ['preference', 'Preferences'], ['issue', 'Known issues']], h = '';
      K.forEach(function (k) {
        var l = v.notes.filter(function (n) { return n.kind === k[0]; });
        if (!l.length) return;
        h += '<h4>' + k[1] + '</h4>' + l.map(function (n) { return '<div class="c12-note">' + esc(n.text) + '<small>' + esc(n.source) + '</small></div>'; }).join('');
      });
      return h;
    }
    function cardsFor(v, d) {
      var e = v.evidence, t = v.diff.totals, delta = fmt.signed(t.add, t.del), o = v.older, cl = {};
      (d.checklist || []).forEach(function (c) { cl[c.label] = c.detail; });
      function C(id, tone, title, sum, body, act, lead) { return { id: id, tone: tone, title: title, sum: sum, body: body, act: act, lead: lead || '' }; }
      var numbers = C('numbers', 'na', 'Run numbers', 'Tokens, cost and test coverage are not available. This runner does not report them.', function () { return '<div class="c12-metrics">' + ui.metrics(v) + '</div>'; }, 'Show why');
      var proofSum = e.proof.after.recorded ? (cl['Proof of fix'] || 'Fails on main, passes on the candidate') + '.' : 'Fails on main with KeyError. ' + e.proof.after.detail;
      var checksSum = e.checks.candidate.label + ' Review: ' + e.review.statusLabel.toLowerCase() + '.';
      if (d.id === 'confirm-waitlist') return [C('proof', 'warn', 'Proof of fix', proofSum, function () { return proofBody(v); }, 'Show proof'), C('diff', 'live', 'Diff so far', t.files + ' of ' + (t.files + v.diff.planned.length) + ' files written (' + delta + '). booking/rebook.py already returns a waitlist position.', function () { return diffBody(v); }, 'Show hunks'), C('checks', 'na', 'Checks and review', checksSum, function () { return checksBody(v, true); }, 'Show tests'), numbers];
      if (d.id === 'resume-or-restart') return [C('state', 'bad', 'Where it stopped', 'Stopped at step ' + v.run.stepNo + ' of 7 (' + v.run.step.short + '). ' + v.run.lastRecorded.text, function () { return stateBody(v); }, 'Show steps'), C('diff', 'warn', 'Diff', t.files + ' files written (' + delta + '). Complete, but nothing has verified it.', function () { return diffBody(v); }, 'Show hunks'), C('proof', 'warn', 'Proof of fix', proofSum, function () { return proofBody(v); }, 'Show proof'), C('checks', 'na', 'Checks and review', checksSum, function () { return checksBody(v, true); }, 'Show tests'), numbers];
      if (d.id === 'accept-candidate') return [   /* the one amber row leads, so the caveat is read before the green ticks that follow */
        C('review', 'warn', 'Independent review', e.review.caveat || cl['Independent review'] || e.review.statusLabel, function () { return reviewBody(v); }, 'Show reviewer', e.review.statusLabel + '.'),
        C('checks', 'ok', 'Checks', (cl['Checks'] || e.checks.candidate.label) + ' on the candidate, ' + e.checks.base.passed + ' of ' + e.checks.base.total + ' on main.', function () { return checksBody(v); }, 'Show tests'), C('proof', 'ok', 'Proof of fix', proofSum, function () { return proofBody(v); }, 'Show proof'),
        C('diff', 'ok', 'Diff and scope', (cl['Scope'] || v.evidence.scope.label) + ' (' + delta + ').', function () { return diffBody(v); }, 'Show hunks'), C('main', 'ok', 'Main unchanged', (cl['Main unchanged'] || 'Main has not moved') + '. Accepting moves it to ' + v.run.commit + '.', function () { return mainBody(v); }, 'Show commits'), numbers];
      if (d.id === 'resume-41') return [C('diff', 'warn', 'Partial diff', o.diff.path + ' (' + fmt.signed(o.diff.add, o.diff.del) + '). Half a change, never verified.', function () { return olderLines(o); }, 'Show diff'), C('state', 'bad', 'Where it stopped', 'Step ' + o.stepNo + ' of 7, ' + o.elapsedText + ' elapsed, stopped ' + o.stoppedAgo + '. ' + o.cause, function () { return olderState(v); }, 'Show steps'), C('checks', 'na', 'Checks', o.evidence, function () { return '<p>' + esc(o.evidence) + '</p><p class="c12-muted">Nothing was recorded after step 3, so there is no proof of fix and no review for this run.</p>'; }, 'Show detail')];
      if (d.id === 'save-note') {
        var rej = v.notes.filter(function (n) { return n.kind === 'rejected'; })[0], cnt = {};
        v.notes.forEach(function (n) { cnt[n.kind] = (cnt[n.kind] || 0) + 1; });
        return [C('draft', 'info', 'The note to save', rej ? 'Rejected approach: ' + rej.text : 'No draft note.', function () { return rej ? '<p><span class="c12-kind rejected">rejected</span>' + esc(rej.text) + '</p><p class="c12-muted">Source: ' + esc(rej.source) + '. A saved note keeps a later run from trying the same thing.</p>' : ''; }, 'Show note'),
          C('notes', 'info', 'Notes on file', v.notes.length + ' notes: ' + (cnt.fact || 0) + ' facts, ' + (cnt.hypothesis || 0) + ' hypothesis, ' + (cnt.rejected || 0) + ' rejected approach. Facts and hypotheses are kept apart.', function () { return notesBody(v); }, 'Show notes')];
      }
      return [C('checks', 'na', 'Checks', checksSum, function () { return checksBody(v); }, 'Show tests'), C('diff', 'live', 'Diff', t.files + ' files (' + delta + ').', function () { return diffBody(v); }, 'Show hunks')];
    }
    function evKey(d, id) { return d.id + ':' + id; }
    function anyOpen(d, cards) { return cards.some(function (c) { return openEv[evKey(d, c.id)]; }); }
    function cardHtml(d, c) {
      var open = !!openEv[evKey(d, c.id)], ic = { ok: 'check', warn: 'alert', na: 'dashed', live: 'clock', bad: 'x', info: 'info' }[c.tone];
      return '<div class="c12-card t-' + c.tone + (open ? ' is-open' : '') + '"><button type="button" class="c12-ch" data-c12-card="' + c.id + '" data-fk="card:' + c.id + '" aria-expanded="' + open + '"><span class="c12-ti">' + icon(ic, 18) + '</span><span class="c12-ct">' + esc(c.title) + '</span><span class="c12-cs">' + (c.lead ? '<b>' + esc(c.lead) + '</b> ' : '') + esc(c.sum) + '</span><span class="c12-cc">' + (open ? 'Hide' : esc(c.act || 'Show')) + icon('chevron-right', 16) + '</span></button>' +
        (open ? '<div class="c12-cb" data-rf="evidence-view">' + c.body() + '</div>' : '') + '</div>';
    }

    /* ---------- renderers ---------- */
    function rowHtml(d) {
      var done = !!d.answered, meta = done ? 'Resolved: <b>' + esc(d.answeredOption.label) + '</b>' : '<b>' + (d.blocking ? 'Blocking' : 'Not blocking') + ':</b> ' + esc(d.due);
      return '<div class="c12-rw' + (leaving[d.id] ? ' is-leaving' : '') + '"><button type="button" class="c12-row p-' + d.priority + (sel === d.id ? ' is-sel' : '') + (done ? ' is-done' : '') + (backId === d.id ? ' is-back' : '') + '" data-c12-row="' + esc(d.id) + '" data-fk="row:' + esc(d.id) + '"' + (sel === d.id ? ' aria-current="true"' : '') + ' title="' + esc(d.question) + '"><span class="c12-rin"><span class="c12-flagi' + (d.blocking && !done ? ' blk' : '') + '">' + icon(done ? 'check' : 'decision', 17) + '</span><span class="c12-rtx"><span class="c12-rq">' + esc(d.question) + '</span><span class="c12-rm">' + meta + '</span></span></span></button></div>';
    }
    function renderQueue(v) {
      var n = v.pendingCount, g = groups(v), st = qlist.scrollTop;
      qhead.innerHTML = '<div class="c12-brand"><span class="c12-logo">' + icon('decision', 15) + '</span>RockFlow</div><div class="c12-qt"><h2>Decisions</h2><span class="c12-wait ' + (n ? 'has' : 'clear') + '">' + (n ? n + ' waiting' : 'All clear') + '</span></div><p class="c12-qsub">' + esc(v.project.name) + ', run ' + esc(v.run.num) + '</p>';
      var h = '';
      [['now', 'Needs you now'], ['soon', 'Soon'], ['later', 'Later']].forEach(function (G) {
        if (!g[G[0]].length) return;
        h += '<div class="c12-gh p-' + G[0] + '">' + icon('decision', 14) + '<span>' + G[1] + '</span><span class="c12-gc">' + g[G[0]].length + '</span></div>' + g[G[0]].map(rowHtml).join('');
      });
      if (!n && !Object.keys(leaving).length) h += '<p class="c12-qempty">Nothing is waiting for you.</p>';
      if (g.resolved.length) h += '<button type="button" class="c12-gh c12-gres' + (pulseRes ? ' is-pulse' : '') + '" data-c12-res aria-expanded="' + resOpen + '" data-fk="res">' + icon(resOpen ? 'chevron-down' : 'chevron-right', 14) + '<span>Resolved</span><span class="c12-gc">' + g.resolved.length + '</span></button>' + (resOpen ? g.resolved.map(rowHtml).join('') : '');
      qlist.innerHTML = h; qlist.scrollTop = st;
      var s = qlist.querySelector('.is-sel');
      if (s && selChanged) { var lr = ctx.rectOf(qlist), sr = ctx.rectOf(s); if (sr.y < lr.y) qlist.scrollTop += sr.y - lr.y - 8; else if (sr.y + sr.h > lr.y + lr.h) qlist.scrollTop += sr.y + sr.h - lr.y - lr.h + 8; }
    }
    function clearHtml(v) {
      var done = fullOrder(v).filter(function (d) { return d.answered; });
      return '<div class="c12-clear" data-rf="decision"><div class="c12-clearic">' + icon('check', 28) + '</div><h1 class="c12-q">Nothing needs you right now</h1><p class="c12-why">All ' + v.decisions.length + ' decisions are resolved. Every outcome here is simulated: nothing was merged, saved or sent.</p><ul class="c12-reslist">' +
        done.map(function (d) { return '<li><div><b>' + esc(d.answeredOption.label) + '</b><span class="q">' + esc(d.question) + '</span><span class="c">' + esc(clean(d.answeredOption.consequence)) + '</span></div><span class="acts">' + pill(d.answeredOption.consequence) + '<button type="button" class="c12-btn" data-c12-undo="' + esc(d.id) + '" title="' + esc(UNDO_TIP) + '">Undo (simulation only)</button></span></li>'; }).join('') +
        '</ul><button type="button" class="c12-evbtn" data-rf-open="evidence" data-fk="ev">Review the evidence again</button></div>';
    }
    function renderPage(v) {
      var d = cur(v), st = scrollEl.scrollTop;
      page.className = 'c12-page' + (selChanged ? ' is-in' : '');
      if (!d) { page.innerHTML = clearHtml(v); }
      else {
        var cards = cardsFor(v, d), open = anyOpen(d, cards), ord = order(v), i = -1, pend = pendingOf(v), pos = 0;
        ord.forEach(function (x, k) { if (x.id === d.id) i = k; }); pend.forEach(function (x, k) { if (x.id === d.id) pos = k + 1; });
        var where = pos ? pos + ' of ' + pend.length + ' waiting' : (pend.length ? pend.length + ' waiting' : 'None waiting');
        page.innerHTML = '<div class="c12-flagrow p-' + d.priority + '">' + (d.answered ? '<span class="c12-tag is-done">' + icon('check', 15) + '<span>Resolved: ' + esc(d.answeredOption.label) + '</span></span>' : '<span class="c12-tag p-' + d.priority + (d.blocking ? ' blk' : '') + '">' + icon('decision', 15) + '<span>' + esc(priLabel(d)) + '</span></span>') + '<span class="c12-nav"><span>' + where + '</span><button type="button" data-c12-nav="-1" aria-label="Previous decision"' + (i <= 0 ? ' disabled' : '') + '>' + icon('chevron-up', 16) + '</button><button type="button" data-c12-nav="1" aria-label="Next decision"' + (i < 0 || i >= ord.length - 1 ? ' disabled' : '') + '>' + icon('chevron-down', 16) + '</button></span></div>' +
          '<h1 class="c12-q" data-rf="decision">' + esc(d.question) + '</h1><p class="c12-why">' + esc(d.why) + '</p>' +
          '<section class="c12-ev" aria-label="Evidence for this decision"><div class="c12-evh"><h2>Evidence for this decision</h2><button type="button" class="c12-evbtn" data-rf-open="evidence" data-fk="ev" aria-expanded="' + open + '">' + (open ? 'Hide evidence' : 'Show evidence') + ' <kbd class="c12-kbd">e</kbd></button></div>' + cards.map(function (c) { return cardHtml(d, c); }).join('') + '</section>';
      }
      scrollEl.scrollTop = selChanged ? 0 : st;
    }
    function renderConfirm(v, d) {
      var o = d.options.filter(function (x) { return x.id === arm.oid; })[0], g = o ? guardOf(v, d, o) : null;
      if (!g) { arm = null; renderPreview(v); return; }
      var key = arm.did + ':' + arm.oid + ':' + v.scenario;
      prevEl.classList.add('is-armed');
      if (prevEl.getAttribute('data-arm') === key) return;   /* hovering other cards must not rebuild the panel and drop focus from Confirm */
      prevEl.setAttribute('data-arm', key);
      prevEl.innerHTML = '<div class="c12-confirm tone-' + (g.stop ? 'stop' : 'go') + '" role="group" aria-label="Confirm: ' + esc(o.label) + '"><div><p class="c12-cft"><span class="c12-optk">' + (d.options.indexOf(o) + 1) + '</span><b>' + esc(o.label) + '?</b><span class="c12-pill">' + esc(ctx.copy.simShort) + '</span></p>' +
        '<p class="c12-cfh">' + esc(o.hint) + '</p><dl class="c12-cfd">' + g.rows.map(function (r) { return '<div><dt>' + esc(r[0]) + '</dt><dd>' + esc(r[1]) + '</dd></div>'; }).join('') + '</dl>' +
        (g.extra ? '<p class="c12-cfn"><b>' + esc(g.extra[0]) + ':</b> ' + esc(g.extra[1]) + '</p>' : '') + '<p class="c12-cfn">' + esc(g.caution) + '</p></div>' +
        '<div class="c12-cfb"><button type="button" class="c12-go" data-c12-confirm data-fk="confirm">' + esc(g.go) + ' <kbd class="c12-kbd">Enter</kbd></button><button type="button" class="c12-btn" data-c12-cancel data-fk="cancel">Cancel <kbd class="c12-kbd">Esc</kbd></button></div></div>';
    }
    function renderPreview(v) {
      var d = cur(v);
      if (!d) { prevEl.classList.remove('is-armed'); prevEl.removeAttribute('data-arm'); prevEl.innerHTML = ''; return; }
      if (arm && arm.did === d.id && !d.answered) return renderConfirm(v, d);
      prevEl.classList.remove('is-armed'); prevEl.removeAttribute('data-arm');
      if (d.answered) {
        prevEl.innerHTML = '<span class="c12-okic">' + icon('check', 18) + '</span><span class="t"><b>' + esc(d.answeredOption.label) + '.</b> ' + esc(clean(d.answeredOption.consequence)) + '</span>' + pill(d.answeredOption.consequence) + '<button type="button" class="c12-btn" data-c12-undo="' + esc(d.id) + '" data-fk="undo" title="' + esc(UNDO_TIP) + '">Undo (simulation only) <kbd class="c12-kbd">z</kbd></button>';
        return;
      }
      var o = d.options.filter(function (x) { return x.id === previewOpt; })[0] || d.options.filter(function (x) { return x.recommended; })[0] || d.options[0];
      prevEl.innerHTML = '<span class="t"><span class="lead">If you choose</span> <b>' + esc(o.label) + ':</b> ' + esc(preview(o.consequence)) + '</span><span class="c12-pills">' + (guardOf(v, d, o) ? '<span class="c12-gate">' + icon('lock', 12) + 'confirm first</span>' : '') + pill(o.consequence) + '</span>';
    }
    function renderDecide(v) {
      var d = cur(v);
      decideEl.hidden = !d; decideEl.classList.toggle('is-armed', !!(d && arm && arm.did === d.id)); decideEl.classList.toggle('is-done', !!(d && d.answered));
      if (!d) { optsEl.innerHTML = ''; renderPreview(v); return; }
      if (previewOpt && !d.options.some(function (o) { return o.id === previewOpt; })) previewOpt = null;
      optsEl.innerHTML = '<div class="c12-optgrid" style="--n:' + d.options.length + '" role="group" aria-label="Options for this decision">' + d.options.map(function (o, i) {
        var chosen = d.answered === o.id, g = guardOf(v, d, o), armed = !!(arm && arm.did === d.id && arm.oid === o.id);
        return '<button type="button" class="c12-opt' + (o.recommended ? ' is-rec' : '') + (chosen ? ' is-chosen' + (g && g.stop ? ' tone-stop' : '') : '') + (armed ? ' is-armed tone-' + (g && g.stop ? 'stop' : 'go') : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" data-fk="opt:' + esc(o.id) + '" aria-pressed="' + (chosen || armed) + '"' + (d.answered ? ' disabled title="Answered. Undo (simulation only) to choose again."' : ' title="' + esc(o.hint) + (g ? ' Asks you to confirm first.' : '') + '"') + '><span class="c12-optl"><span class="c12-optk">' + (chosen ? icon('check', 15) : (i + 1)) + '</span>' + esc(o.label) + (armed ? '<em>selected, not confirmed</em>' : (o.recommended ? '<em>recommended</em>' : '')) + '</span><span class="c12-opth">' + (HINT_SHORT[d.id + ':' + o.id] ? '<span class="c12-hl">' + esc(o.hint) + '</span><span class="c12-hs">' + esc(HINT_SHORT[d.id + ':' + o.id]) + '</span>' : esc(o.hint)) + '</span></button>';
      }).join('') + '</div>';
      renderPreview(v);
    }
    function renderBanner(v) {
      var d = banner ? byId(v, banner.id) : null;
      var shown = cur(v);
      if (!d || !d.answered || d.id === sel || (shown && shown.answered)) { banner = null; bannerEl.hidden = true; bannerEl.innerHTML = ''; decideEl.classList.remove('has-banner'); return; }   /* a resolved decision carries its own Undo, so the last-answer banner steps aside */
      decideEl.classList.add('has-banner');
      bannerEl.hidden = false; bannerEl.className = 'c12-banner' + (bannerFresh ? ' is-new' : '');
      bannerEl.innerHTML = '<span class="c12-okic">' + icon('check', 20) + '</span><span class="t"><b>Resolved: ' + esc(d.answeredOption.label) + '.</b> ' + esc(clean(d.answeredOption.consequence)) + '</span>' + '<span class="c12-bacts">' + pill(d.answeredOption.consequence) + '<button type="button" class="c12-btn" data-c12-undo="' + esc(d.id) + '" data-fk="bundo" title="' + esc(UNDO_TIP) + '">Undo (simulation only) <kbd class="c12-kbd">z</kbd></button></span><button type="button" class="c12-x" data-c12-dismiss aria-label="Dismiss">' + icon('x', 15) + '</button>';
    }
    function renderRail(v) {
      var r = v.run, p = v.project, m = v.models, st = rail.scrollTop, o = v.older, b = v.brief, lr = r.lastRecorded;
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var nextN = v.skills.filter(function (s) { return s.queued; }).length, skillsChanged = v.skills.some(function (s) { return s.applied !== s.queued; });
      /* only accepting changes the run's status in this demo; every other answer would, in RockFlow, so say plainly that the status chip has not followed it */
      var pd = v.decision, ansNote = pd && pd.answered && r.status !== 'accepted' ? '<p class="c12-ans" role="status"><b>Answered (simulated).</b> This demo does not update the status.</p>' : '';
      var lbl = v.scenario === 'running' ? 'elapsed, counting' : (v.scenario === 'interrupted' ? 'elapsed, stopped' : 'elapsed, final');
      var lastHead = String(lr.text).indexOf(lr.at) >= 0 ? 'Last recorded:' : 'Last recorded at ' + esc(lr.at) + '.';   /* never say the time twice */
      function chip(s) {   /* the kernel only marks queued skills that are not applied, so a skill leaving the next run is marked here */
        var tag = s.applied && !s.queued ? 'leaves after this run' : (!s.applied && s.queued ? 'joins the next run' : '');
        return tag ? '<span class="c12-skw ' + (s.applied ? 'is-leaving' : 'is-joining') + '">' + ui.skillChip(s) + '<small class="c12-skt">' + tag + '</small></span>' : ui.skillChip(s);
      }
      rail.innerHTML = '<section class="c12-proj c12-s-proj" aria-label="Project"><div class="c12-ptop"><div class="c12-pname">' + esc(p.name) + '</div><button type="button" class="c12-more" data-c12-brief data-fk="brief" aria-haspopup="dialog" aria-label="Read the project brief" aria-expanded="' + (drawerOpen && drawerMode === 'brief') + '"><span class="l">Read brief</span><span class="s">Brief</span></button></div>' +
        '<div class="c12-pmeta"><span>' + icon('branch', 14) + esc(p.baseBranch) + ' at ' + esc(p.baseCommit) + '</span><span class="c12-pchk">' + p.baseChecks + ' checks pass</span></div>' +
        '<p class="c12-goal" title="' + esc(b.goal) + '">' + esc(b.goal) + '</p></section>' +
        '<section class="c12-rs c12-s-run" aria-label="Active run"><div class="c12-rtopline">' + ui.statusChip(v) + '<span class="c12-rnum">Run ' + esc(r.num) + '</span></div><h3 class="c12-rtitle">' + esc(r.title) + '</h3>' +
        '<div class="c12-clockrow"><span class="c12-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</span><span class="c12-clockl">' + lbl + '</span></div><div class="c12-sbar">' + v.steps.map(function (s) { return '<i class="s-' + s.state + '" title="Step ' + s.n + ': ' + esc(s.label) + '"></i>'; }).join('') + '</div>' +
        '<p class="c12-step" data-rf="step">Step ' + r.stepNo + ' of 7: ' + esc(r.step.short) + (r.step.state === 'stopped' ? ' (stopped)' : '') + '</p><p class="c12-last"><span>' + lastHead + '</span> ' + esc(lr.text) + '</p>' + ansNote + '</section>' +
        '<section class="c12-rs c12-s-old" aria-label="Older run"><button type="button" class="c12-older" data-c12-drawer data-fk="older" aria-haspopup="dialog" aria-expanded="' + (drawerOpen && drawerMode === 'older') + '" aria-label="Open the older run ' + esc(o.num) + '" title="' + esc(o.num + ' ' + o.title) + '"><span class="c12-ostat"><i class="rf-dot t-stop"></i><span class="c12-olong">Older run ' + esc(o.num) + ' interrupted</span><span class="c12-oshort">Older ' + esc(o.num) + ' interrupted at step ' + o.stepNo + '</span></span><b>' + esc(o.title) + '</b><span class="c12-ometa">Step ' + o.stepNo + ' of 7, ' + esc(o.stoppedAgo) + '</span>' + icon('chevron-right', 16) + '</button></section>' +
        '<section class="c12-rs c12-s-model" aria-label="Model"><h3>Model <span class="sub">' + esc(m.reviewer.name) + ' reviews</span></h3>' + ui.modelChip(v) + (m.changed ? '<p class="c12-fine">' + esc(m.note) + '</p>' : '') + '</section>' +
        '<section class="c12-rs c12-s-skills" aria-label="Skills"><h3>Skills <span class="sub">' + ap.length + ' applied, ' + av.length + ' available</span></h3>' +
        (skillsChanged ? '<p class="c12-skn" role="status">Next run: ' + nextN + ' skill' + (nextN === 1 ? '' : 's') + '. Run ' + esc(r.num) + ' keeps its own.</p>' : '') +
        '<div class="c12-chips">' + ap.map(chip).join('') + '</div><p class="c12-lbl">Available, not applied</p><div class="c12-chips">' + av.map(chip).join('') + '</div></section>';
      rail.scrollTop = st;
    }
    function renderDrawer(v) {
      var o = v.older, b = v.brief, r = v.run, bodyEl = drawer.querySelector('.c12-db'), st = bodyEl ? bodyEl.scrollTop : 0, mode = drawerMode;
      function ul(a) { return '<ul class="c12-bl">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; }
      drawer.classList.toggle('is-open', drawerOpen);
      drawer.setAttribute('aria-label', mode === 'brief' ? 'Project brief' : 'Older run ' + o.num.replace('#', 'number '));
      var live = '<div class="c12-dlive"><i class="rf-dot t-' + esc(v.tone) + '"></i><span>Run ' + esc(r.num) + ' stays live on the right: ' + esc(r.statusLabel) + ', step ' + r.stepNo + ' of 7.</span></div>';   /* this drawer sits beside the rail, so the run, model and skills stay in view */
      var close = '<button type="button" class="c12-x" data-c12-drawer-close aria-label="Close ' + (mode === 'brief' ? 'project brief' : 'older run') + '" data-fk="dclose">' + icon('x', 16) + '</button>';
      if (mode === 'brief') {
        drawer.innerHTML = '<div class="c12-dh"><div><span class="c12-ostat" style="color:var(--rf-accent)">Project brief</span><h2>' + esc(v.project.name) + '</h2><p>' + esc(b.goal) + '</p></div>' + close + '</div>' + live +
          '<div class="c12-db"><h4>The ask</h4><p>' + esc(b.request) + '</p><h4>Constraints</h4>' + ul(b.constraints) + '<h4>Conventions</h4>' + ul(b.conventions) + '<h4>Done when</h4>' + ul(b.done) + '</div>';
      } else {
        drawer.innerHTML = '<div class="c12-dh"><div><span class="c12-ostat"><i class="rf-dot t-stop"></i>Interrupted</span><h2>Run ' + esc(o.num) + ' ' + esc(o.title) + '</h2><p>Stopped ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ' of 7. ' + esc(o.elapsedText) + ' elapsed. Written by ' + esc(o.model.name) + '.</p></div>' + close + '</div>' + live +
          '<div class="c12-db"><h4>Why it stopped</h4><p>' + esc(o.cause) + '</p><h4>Last recorded</h4><p>' + esc(o.lastRecorded) + '</p><h4>Steps</h4>' + ui.stepsList({ steps: o.steps }) +
          '<h4>Recorded events</h4><ul class="c12-ev-l">' + o.events.map(function (e) { return '<li><time>' + fmt.clock(e.t * 1000) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul><h4>Half a change</h4>' + olderLines(o) +
          '<h4>Evidence</h4><p>' + esc(o.evidence) + '</p><p style="margin-top:14px"><button type="button" class="c12-btn" data-c12-goto="resume-41">Decide what to do with ' + esc(o.num) + icon('chevron-right', 14) + '</button></p></div>';
      }
      var nb = drawer.querySelector('.c12-db'); if (nb) nb.scrollTop = st;
    }
    function renderDock(v) {
      dock.classList.toggle('is-open', dockOpen); dockBtn.setAttribute('aria-expanded', String(dockOpen));
      dockBtn.innerHTML = icon('chat', 16) + 'Chat <span class="hint">' + (dockOpen ? 'open' : 'closed') + '</span><span class="n" aria-label="' + v.chat.messages.length + ' messages">' + v.chat.messages.length + '</span>';
      var wasBottom = dthread.scrollHeight - dthread.scrollTop - dthread.clientHeight < 40;
      dthread.innerHTML = ui.chatThread(v);
      if (dockOpen && wasBottom) dthread.scrollTop = dthread.scrollHeight;
    }
    function renderReply(v) {
      var ex = v.chat.messages.filter(function (m) { return m.at === 'now'; });
      if (dockOpen || !ex.length || ex.length <= replyDismissed) { replyEl.hidden = true; return; }   /* the open dock already shows this thread */
      var you = ex.filter(function (m) { return m.who === 'you'; }).pop(), bot = ex.filter(function (m) { return m.who === 'rockflow'; }).pop();
      replyEl.hidden = false;
      replyEl.innerHTML = (you ? '<div class="clamp"><b>You</b>' + esc(you.text) + '</div>' : '') + (bot ? '<div class="clamp"><b>RockFlow</b>' + (bot.simulated ? '<span class="c12-pill">' + esc(ctx.copy.simShort) + '</span> ' : '') + esc(bot.text) + '</div>' : '<div class="clamp c12-muted">RockFlow is replying (simulated)</div>') +
        '<span class="acts"><button type="button" class="c12-x" data-c12-dock="open" aria-label="Open the chat thread" title="Open the chat thread">' + icon('chat', 15) + '</button><button type="button" class="c12-x" data-c12-reply-x aria-label="Dismiss reply">' + icon('x', 15) + '</button></span>';
    }
    function renderHelp() { helpEl.hidden = !helpOpen; }

    /* ---------- answers: one place that reacts to every change in the store ---------- */
    function onScenario(v) {
      lastScenario = v.scenario; seen = {}; leaving = {}; banner = null; openEv = {}; fileOpen = {}; resOpen = false; replyDismissed = 0; arm = null; previewOpt = null;
      v.decisions.forEach(function (d) { seen[d.id] = d.answered || null; });
      var p = pendingOf(v)[0]; sel = p ? p.id : null; selChanged = true;
    }
    function syncAnswers(v) {
      v.decisions.forEach(function (d) {
        var prev = seen[d.id];
        if (d.answered && !prev) {
          undo[v.scenario].push(d.id); banner = { id: d.id }; bannerFresh = true; leaving[d.id] = true;
          if (sel === d.id) { sel = nextPendingAfter(v, d.id); selChanged = true; }
          (function (id) { ctx.after(300, function () { delete leaving[id]; pulseRes = true; render(ctx.view()); }); })(d.id);
        } else if (d.answered && prev && prev !== d.answered) { banner = { id: d.id }; bannerFresh = true; }
        else if (!d.answered && prev) { delete leaving[d.id]; if (banner && banner.id === d.id) banner = null; }
        seen[d.id] = d.answered || null;
      });
    }
    function render(v) {
      var fk = active(), had = hasFocus();
      if (v.scenario !== lastScenario) onScenario(v); else syncAnswers(v);
      if (sel && !byId(v, sel)) { sel = null; selChanged = true; }
      if (selChanged) previewOpt = null;
      if (arm) { var ad = byId(v, arm.did); if (!ad || ad.answered || ad.id !== sel || arm.sc !== v.scenario || !ad.options.some(function (o) { return o.id === arm.oid; })) arm = null; }   /* a selection never outlives its decision, its scenario or an answer */
      var switched = renderedScenario !== null && v.scenario !== renderedScenario; renderedScenario = v.scenario;
      renderQueue(v); renderPage(v); renderDecide(v); renderBanner(v); renderRail(v); renderDrawer(v); renderDock(v); renderReply(v); renderHelp(); updateMini();
      selChanged = false; bannerFresh = false; pulseRes = false; backId = null;
      refocus(fk, had);
      if (switched && !ctx.static) { var da = ctx.doc.activeElement; if (!da || da === ctx.doc.body) ctx.focus(); }   /* a scenario change can close a popover that held focus: never leave the keyboard with nothing focused */
    }
    function answer(did, oid) { var r = store.answer(did, oid); if (!r.ok) ctx.toast(r.reason, 'warn'); }
    function focusFk(key) { if (ctx.static) return; var el = root.querySelector('[data-fk="' + key + '"]'); if (el && el.getClientRects().length) { try { el.focus({ preventScroll: true }); return true; } catch (e) { /* ignore */ } } return false; }
    /* a key or click on an option: one step for low-risk answers, select-then-confirm for accept, reject, restart and discard */
    function pick(did, oid) {
      var v = ctx.view(), d = byId(v, did), o = d ? d.options.filter(function (x) { return x.id === oid; })[0] : null;
      if (!d || !o) return;
      if (d.answered) { ctx.toast('Already answered. Use Undo (simulation only) to choose again.'); return; }
      if (!guardOf(v, d, o)) { arm = null; answer(did, oid); return; }
      if (arm && arm.did === did && arm.oid === oid) { focusFk('confirm'); return; }   /* the same key again never confirms: auto-repeat must not accept into main */
      if (d.id !== sel) { sel = d.id; selChanged = true; }
      arm = { did: did, oid: oid, sc: v.scenario }; banner = null; render(v); focusFk('confirm') || ctx.focus();   /* a new step has begun: the last answer's banner steps aside and gives its room back */
    }
    function confirmArm() { if (!arm) return; var a = arm; arm = null; answer(a.did, a.oid); }
    function cancelArm() {
      if (!arm) return; var oid = arm.oid, inPanel = /^(confirm|cancel)$/.test(active() || '');
      arm = null; render(ctx.view());
      if (inPanel && !focusFk('opt:' + oid)) ctx.focus();
    }
    function undoItem(id) {
      var v = ctx.view(), st = undo[v.scenario];
      if (id) { var k = st.indexOf(id); if (k >= 0) st.splice(k, 1); }
      else { while (st.length && !id) { var c = st.pop(), d = byId(v, c); if (d && d.answered) id = c; } }
      if (!id) { ctx.toast('Nothing to undo.'); return; }
      sel = id; selChanged = true; banner = null; backId = id; arm = null; store.clearAnswer(id);
    }
    function select(id, byUser) {
      var v = ctx.view(), d = byId(v, id);
      if (!d || sel === id) return;
      sel = id; selChanged = true; previewOpt = null; if (byUser) banner = null; if (d.answered) resOpen = true;
      render(v);
    }
    function move(dir) {
      var v = ctx.view(), ord = order(v), i = -1;
      if (!ord.length) return;
      ord.forEach(function (d, k) { if (d.id === sel) i = k; });
      var n = i < 0 ? (dir > 0 ? 0 : ord.length - 1) : i + dir;
      if (n >= 0 && n < ord.length) select(ord[n].id, true);
    }
    function toggleEvidence() {
      var v = ctx.view(), d = cur(v);
      if (!d) { var prim = v.decisions[0]; sel = prim.id; selChanged = true; d = prim; resOpen = true; }
      var cards = cardsFor(v, d), open = !anyOpen(d, cards);
      cards.forEach(function (c) { openEv[evKey(d, c.id)] = open; });
      render(v);
      if (open) {   /* bring the first card into view, but keep the question on screen when it already fits */
        var ev = page.querySelector('.c12-ev'), first = page.querySelector('.c12-card'), sr = ctx.rectOf(scrollEl);
        if (ev && first) { var fr = ctx.rectOf(first), body = first.querySelector('.c12-cb'), seeBottom = sr.y + sr.h;
          var over = Math.max(fr.y + Math.min(fr.h, 340), body ? ctx.rectOf(body).y + ctx.rectOf(body).h / 2 + 24 : 0) - (seeBottom - 16), room = ctx.rectOf(ev).y - sr.y - 14;
          if (over > 0) scrollEl.scrollTop += Math.min(over, Math.max(room, 0)); }
      }
    }
    function setPreview(id) { if (previewOpt === id) return; previewOpt = id; renderPreview(ctx.view()); }
    function setDock(b) { dockOpen = b; renderDock(ctx.view()); renderReply(ctx.view()); if (b) { dthread.scrollTop = dthread.scrollHeight; var i = dock.querySelector('.c12-dform input'); if (i && !ctx.static) i.focus({ preventScroll: true }); } else if (!ctx.static) ctx.focus(); }
    function setDrawer(b, mode) {
      if (mode) drawerMode = mode;
      drawerOpen = b; renderDrawer(ctx.view()); renderRail(ctx.view());
      if (ctx.static) return;
      var el = b ? drawer.querySelector('[data-c12-drawer-close]') : rail.querySelector(drawerMode === 'brief' ? '[data-c12-brief]' : '[data-c12-drawer]');
      if (el) el.focus({ preventScroll: true });
    }
    function setHelp(b) {
      helpOpen = b; renderHelp(); if (ctx.static) return;
      var x = helpEl.querySelector('[data-c12-help-close]');
      if (b && x) x.focus({ preventScroll: true });   /* focus goes into the sheet, so Enter or Space can never press a button underneath it */
      else ctx.focus();
    }
    function updateMini() {   /* one line with the question, only while the real heading has scrolled out of sight */
      var v = ctx.view(), d = cur(v), h = d ? page.querySelector('.c12-q') : null, show = false;
      if (h) { var hr = ctx.rectOf(h);
        show = scrollEl.scrollTop > 8 && hr.y + hr.h <= ctx.rectOf(scrollEl).y + 38;   /* only once the whole heading is behind the bar (38px): no half-cut heading line ever peeks out below it. The scrollTop guard keeps a hidden or not yet laid out preview from showing it */
        $('.c12-qmt').textContent = d.question; }
      if (qmini.hidden === show) qmini.hidden = !show;
      var more = scrollEl.scrollHeight - scrollEl.scrollTop - scrollEl.clientHeight > 6;   /* a row cut by the pane edge is only fine when the pane says there is more below */
      if (fadeEl.hidden === more) fadeEl.hidden = !more;
    }

    /* ---------- events ---------- */
    root.addEventListener('click', function (e) {
      var T = e.target; if (!T || !T.closest) return;
      var el = T.closest('[data-act="answer"]');
      if (el) { e.preventDefault(); if (e.detail > 1) return; pick(el.getAttribute('data-decision'), el.getAttribute('data-option')); return; }   /* the second click of a double click lands on whatever the first click re-laid out (Confirm becomes the next decision's option cards): it must never answer or select anything */
      if (T.closest('[data-act]')) return;
      if (T.closest('[data-c12-confirm]')) return confirmArm();
      if (T.closest('[data-c12-cancel]')) return cancelArm();
      if ((el = T.closest('[data-c12-row]'))) return select(el.getAttribute('data-c12-row'), true);
      if ((el = T.closest('[data-c12-nav]'))) return move(parseInt(el.getAttribute('data-c12-nav'), 10));
      if ((el = T.closest('[data-c12-card]'))) { var v = ctx.view(), d = cur(v), k = evKey(d, el.getAttribute('data-c12-card')); openEv[k] = !openEv[k]; return render(v); }
      if ((el = T.closest('[data-c12-file]'))) { var p = el.getAttribute('data-c12-file'), cu = fileOpen[p] === undefined ? p === 'booking/rebook.py' : fileOpen[p]; fileOpen[p] = !cu; return render(ctx.view()); }
      if (T.closest('[data-rf-open="evidence"]')) return toggleEvidence();
      if (T.closest('[data-c12-res]')) { resOpen = !resOpen; return render(ctx.view()); }
      if ((el = T.closest('[data-c12-undo]'))) return undoItem(el.getAttribute('data-c12-undo'));
      if (T.closest('[data-c12-dismiss]')) { banner = null; return render(ctx.view()); }
      if (T.closest('[data-c12-drawer-close]')) return setDrawer(false);
      if (T.closest('[data-c12-drawer]')) return setDrawer(!(drawerOpen && drawerMode === 'older'), 'older');
      if (T.closest('[data-c12-top]')) { scrollEl.scrollTop = 0; updateMini(); if (!ctx.static) ctx.focus(); return; }   /* the bar hides itself once the question is back in view, so focus must not stay on it */
      if ((el = T.closest('[data-c12-goto]'))) { setDrawer(false); sel = el.getAttribute('data-c12-goto'); selChanged = true; banner = null; var gv = ctx.view(), gd = byId(gv, sel); if (gd && gd.answered) resOpen = true; return render(gv); }
      if (T.closest('[data-c12-dock]')) return setDock(!dockOpen);
      if (T.closest('[data-c12-brief]')) return setDrawer(!(drawerOpen && drawerMode === 'brief'), 'brief');
      if (T.closest('[data-c12-reply-x]')) { replyDismissed = ctx.view().chat.messages.filter(function (m) { return m.at === 'now'; }).length; renderReply(ctx.view()); if (!ctx.static) ctx.focus(); return; }
      if (T.closest('[data-c12-help-close]')) return setHelp(false);
      if (T.closest('[data-c12-help]')) return setHelp(true);
      if (T === helpEl) return setHelp(false);
    });
    root.addEventListener('mouseover', function (e) { var o = e.target.closest && e.target.closest('.c12-opt'); if (o) setPreview(o.getAttribute('data-option')); });
    root.addEventListener('mouseout', function (e) { var o = e.target.closest && e.target.closest('.c12-opt'); if (o && !o.contains(e.relatedTarget)) setPreview(null); });
    root.addEventListener('focusin', function (e) { var o = e.target.closest && e.target.closest('.c12-opt'); if (o) setPreview(o.getAttribute('data-option')); });
    root.addEventListener('focusout', function (e) { var o = e.target.closest && e.target.closest('.c12-opt'); if (o && !o.contains(e.relatedTarget)) setPreview(null); });
    scrollEl.addEventListener('scroll', updateMini, { passive: true });
    dock.querySelector('.c12-dform form').addEventListener('submit', function () {   /* the kernel refocuses the first chat box after sending: win it back for the dock */
      ctx.after(40, function () { var i = dock.querySelector('.c12-dform input'); if (i && dockOpen && root.isConnected) i.focus({ preventScroll: true }); });
    });
    ctx.onKey(function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target, typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable), v = ctx.view();
      if (e.key === 'Escape') {
        if (helpOpen) setHelp(false);
        else if (drawerOpen) setDrawer(false);
        else if (dockOpen) setDock(false);
        else if (typing) { t.blur(); ctx.focus(); }
        else if (arm) cancelArm();
        else if (banner) { banner = null; render(v); }
        else { var d = cur(v); if (d && anyOpen(d, cardsFor(v, d))) toggleEvidence(); }
        return;
      }
      var k = e.key;
      if (helpOpen) {   /* the shortcut sheet is modal: nothing underneath may answer, undo or move while it is up */
        if (k === '?') { e.preventDefault(); setHelp(false); }
        else if (k === 'Tab') { e.preventDefault(); var hx = helpEl.querySelector('[data-c12-help-close]'); if (hx) hx.focus({ preventScroll: true }); }
        else if (k.length === 1 && k !== ' ') e.preventDefault();
        return;
      }
      if (typing) return;
      if (drawerOpen && !/^(o|b|c|\?)$/.test(k)) { if (k.length === 1 && k !== ' ') e.preventDefault(); return; }   /* a drawer is open: only o, b, c, ? and Esc act */
      if (/^(j|k|e|z|o|b|c|\?|[1-9])$/.test(k)) e.preventDefault();   /* a hotkey must never leak its character into a box it just focused */
      if (k === 'j' || ((k === 'ArrowDown') && t.closest && t.closest('.c12-row'))) { e.preventDefault(); move(1); }
      else if (k === 'k' || ((k === 'ArrowUp') && t.closest && t.closest('.c12-row'))) { e.preventDefault(); move(-1); }
      else if (/^[1-9]$/.test(k)) { var d2 = cur(v), n = parseInt(k, 10) - 1; if (e.repeat) return; if (d2) { if (d2.options[n]) pick(d2.id, d2.options[n].id); else ctx.toast('This decision has ' + d2.options.length + ' options.', 'warn'); } }
      else if (k === 'Enter' && arm) { if (e.repeat) { e.preventDefault(); return; } var onBtn = t && t.closest && t.closest('button, a, [role="button"]'); if (!onBtn || (t.closest && t.closest('[data-c12-confirm]'))) { e.preventDefault(); confirmArm(); } }
      else if (k === 'e') toggleEvidence();
      else if (k === 'z') undoItem();
      else if (k === '?') setHelp(!helpOpen);
      else if (k === 'o') setDrawer(!(drawerOpen && drawerMode === 'older'), 'older');
      else if (k === 'b') setDrawer(!(drawerOpen && drawerMode === 'brief'), 'brief');
      else if (k === 'c') setDock(!dockOpen);
      else if (k === '/') { e.preventDefault(); var inp = root.querySelector('.c12-askrow input'); if (inp) inp.focus(); }
    });
    ctx.subscribe(render);
    if (!ctx.static && (!ctx.doc.activeElement || ctx.doc.activeElement === ctx.doc.body)) ctx.focus();
  }
});
})();
