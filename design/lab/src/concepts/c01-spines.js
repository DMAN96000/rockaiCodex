/* c01 Spines. Family 1, Expandable workspaces.
   Rule: exactly one module is open at a time. Every other module folds into a coloured spine that keeps showing its live fact.
   Return: Esc, the Fold button, or a click on any spine. The default is an overview where six modules share the room and Chat is a closed spine.
   The overview is a real summary, not a teaser: steps with their state, evidence rows with values, the decision's options as previews that open the Decisions column with that option highlighted. */
RF.register({
  id: 'c01', n: 1, family: 'expand', name: 'Spines',
  oneLine: 'Click a module and it grows into the room; every other module folds into a labelled spine that still shows its live fact.',
  howItWorks: 'Seven modules sit side by side. The overview gives six of them an equal summary and keeps Chat as a closed spine. Click any module and it takes the room while the others fold to narrow spines that keep one live fact each: the clock, the check result, the number of decisions waiting. Esc or Fold returns to the overview.',
  tryThis: ['Click Active run. It grows, the others fold, and its spine neighbours keep ticking and counting.', 'Press 3, then 4: Evidence, then Decisions, without the mouse. Esc folds back to the overview.', 'Click a monogram on the Skills spine: its description opens without unfolding the module.'],
  bestFor: 'Keeping every module one click away while one of them gets the whole room.',
  tradeoff: 'Only one module is ever big, so reading the run and the diff together means flipping back and forth.',
  visual: 'Fog-grey ground. One book-spine colour per module, tall labels, a white reading surface for whichever module is open.',
  accent: '#1F4E79',
  modules: {
    chat: 'Closed spine at the far right. Opens like any module and shows its message count while closed.',
    model: 'Chip in the top bar, plus a Model column with the next-run picker.',
    skills: 'Monogram chips stay on its spine even when folded. Click one for its description.',
    project: 'Project column: the brief, constraints, notes and the files the run touches.',
    run: 'Status, step and clock in the top bar, plus the Active run column with steps, metrics and the older run.',
    evidence: 'Evidence column with Checks, Diff and Proof tabs. Its spine says what is still missing.',
    decisions: '"Needs you" button in the top bar, plus the Decisions column with the queue.'
  },
  css: `
.rf-root { --rf-bg: #dde3ea; --rf-surface: #fff; --rf-wash: #f1f4f7; --rf-wash2: #e3e8ee; --rf-fg: #14202b; --rf-muted: #556574; --rf-line: #c3cdd8; --rf-accent: #1f4e79;
  --rf-font: "Avenir Next", "Segoe UI", "Helvetica Neue", Inter, system-ui, sans-serif; }
.c01-top { position: absolute; left: 0; right: 0; top: 0; height: 60px; display: flex; align-items: center; gap: 16px; padding: 0 16px; background: #14202b; color: #fff; }
.c01-brand { font-weight: 700; letter-spacing: .01em; font-size: 15px; } .c01-brand small { display: block; font-weight: 400; font-size: 12px; color: #a9b8c6; }
.c01-mid { display: flex; align-items: center; gap: 14px; margin-left: 12px; font-size: 13px; } .c01-mid .rf-status { color: #fff; } .c01-mid .rf-dot.t-live { background: #6fb1ff; } .c01-mid .rf-dot.t-ok { background: #62d08c; } .c01-mid .rf-dot.t-stop { background: #ff8b7b; }
.c01-clock { font-variant-numeric: tabular-nums; font-weight: 700; font-size: 18px; letter-spacing: .02em; }
.c01-top .rf-model { background: #1f3345; border-color: #35506a; color: #fff; } .c01-top .rf-model-r { color: #a9b8c6; }
.c01-need { margin-left: auto; display: flex; align-items: center; gap: 10px; max-width: 520px; padding: 6px 12px 6px 10px; border-radius: 9px; background: #b0352b; color: #fff; text-align: left; line-height: 1.25; }
.c01-need.soon { background: #8a5a12; } .c01-need.done { background: #2d7a4d; }
.c01-need b { display: block; font-size: 12px; font-weight: 700; } .c01-need span { font-size: 12.5px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c01-need:hover { filter: brightness(1.08); }
.c01-cols { position: absolute; left: 0; right: 0; top: 60px; bottom: 28px; display: flex; gap: 6px; padding: 8px 8px 4px; }
.c01-foot { position: absolute; left: 0; right: 0; bottom: 0; height: 28px; display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 0 18px; font-size: 12px; color: var(--rf-muted); white-space: nowrap; }
.c01-foot span { display: inline-flex; align-items: center; gap: 6px; }
.c01-col { position: relative; min-width: 0; border-radius: 10px; overflow: hidden; background: var(--rf-surface); box-shadow: 0 1px 0 rgba(20, 32, 43, .08), 0 6px 18px rgba(20, 32, 43, .08); transition: flex .38s cubic-bezier(.3, .8, .2, 1); }
.c01-col[data-state="spine"] { flex: 0 0 66px; background: var(--mc); } .c01-col[data-state="summary"] { flex: var(--w, 1) 1 0; } .c01-col[data-state="open"] { flex: 6 1 0; }
.c01-spine, .c01-panel { position: absolute; inset: 0; transition: opacity .25s; }
.c01-col[data-state="spine"] .c01-panel, .c01-col:not([data-state="spine"]) .c01-spine { opacity: 0; visibility: hidden; pointer-events: none; }
.c01-spine { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 12px 0; color: #fff; width: 100%; text-align: center; }
.c01-spine:hover { background: rgba(255, 255, 255, .1); }
.c01-spine-l { writing-mode: vertical-rl; transform: rotate(180deg); font-weight: 700; font-size: 15px; letter-spacing: .03em; white-space: nowrap; }
.c01-spine-f { writing-mode: vertical-rl; transform: rotate(180deg); font-size: 12.5px; opacity: .92; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-height: 46%; margin-top: auto; padding-bottom: 4px; font-variant-numeric: tabular-nums; }
.c01-spine-b { min-width: 22px; height: 22px; padding: 0 6px; border-radius: 11px; background: #fff; color: var(--mc); font-weight: 800; font-size: 12px; display: grid; place-items: center; }
.c01-chipsrail { position: absolute; left: 0; right: 0; top: 118px; display: none; justify-content: center; z-index: 2; } .c01-col[data-state="spine"] .c01-chipsrail { display: flex; }
.c01-spine-chips { display: grid; gap: 6px; }
.c01-spine-chips .rf-skill-mono { background: #fff; color: var(--mc); width: 28px; height: 28px; font-size: 12px; } .c01-spine-chips .is-available .rf-skill-mono { background: transparent; color: #fff; box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .7); }
.c01-panel { display: flex; flex-direction: column; min-width: 0; }
.c01-head { flex: none; display: flex; align-items: center; gap: 10px; padding: 0 12px; height: 46px; background: var(--mc); color: #fff; }
.c01-head h2 { font-size: 15px; font-weight: 700; flex: 1; text-align: left; } .c01-head button { display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; padding: 4px 9px; border-radius: 7px; background: rgba(255, 255, 255, .16); color: #fff; }
.c01-head button:hover { background: rgba(255, 255, 255, .28); } .c01-head .c01-title { flex: 1; display: flex; align-items: center; gap: 8px; font-size: 15px; font-weight: 700; text-align: left; background: none; padding: 0; }
.c01-head .c01-title:hover { background: none; text-decoration: underline; text-underline-offset: 3px; }
.c01-col[data-state="open"] .c01-sum, .c01-col[data-state="summary"] .c01-full { display: none; } .c01-col[data-state="summary"] [data-c01-fold] { display: none; }
.c01-sum, .c01-full { flex: 1; min-height: 0; overflow: auto; padding: 12px; font-size: 13px; }
.c01-full { padding: 18px 22px 24px; font-size: 14px; }
.c01-sum { display: flex; flex-direction: column; padding: 0; overflow: hidden; font-size: 12.5px; line-height: 1.38; }
.c01-sb { flex: 1; min-height: 0; overflow: auto; padding: 12px 14px 4px; overflow-wrap: break-word; }
.c01-sb.is-more { -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 22px), transparent); mask-image: linear-gradient(to bottom, #000 calc(100% - 22px), transparent); }
.c01-sf { flex: none; padding: 9px 14px 12px; border-top: 1px solid var(--rf-line); }
.c01-sb p { margin: 0 0 5px; } .c01-sum .muted, .c01-full .muted { color: var(--rf-muted); }
.c01-sb h4 { font-size: 12px; font-weight: 700; color: var(--mc); margin: 11px 0 4px; } .c01-sb > h4:first-child { margin-top: 0; }
.c01-sb ul { display: grid; gap: 3px; margin: 0 0 2px; } .c01-sb li { position: relative; padding-left: 14px; }
.c01-sb li::before { content: ""; position: absolute; left: 1px; top: .55em; width: 6px; height: 6px; border-radius: 50%; background: var(--mc); }
.c01-sb ul.todo li::before { border-radius: 1.5px; background: none; box-shadow: inset 0 0 0 1.5px var(--rf-muted); }
.c01-pname b { display: block; font-size: 15px; } .c01-pname span { color: var(--rf-muted); }
.c01-noteline { display: flex; flex-wrap: wrap; gap: 4px 5px; margin: 0 0 6px; } .c01-noteline .c01-kind { margin: 0; }
.c01-rtitle { font-size: 14px; font-weight: 700; line-height: 1.3; margin: 5px 0 3px !important; } .c01-rstat { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; margin: 0 !important; } .c01-rstat .c01-clock { font-size: 16px; }
.c01-st { display: grid; gap: 4px; margin: 0; } .c01-st li { position: relative; display: grid; grid-template-columns: 22px 1fr; gap: 0 8px; padding: 0; font-size: 13px; min-height: 22px; align-items: start; }
.c01-st li::before { display: none; } .c01-st li:not(:last-child)::after { content: ""; position: absolute; left: 10px; top: 23px; bottom: -7px; width: 2px; background: var(--rf-line); }
.c01-st li.s-done:not(:last-child)::after { background: #2d7a4d; }
.c01-st .n { position: relative; z-index: 1; width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; font-size: 12px; font-weight: 700; border: 1.5px solid var(--rf-line); background: #fff; color: var(--rf-muted); }
.c01-st .s-done .n { background: #2d7a4d; border-color: #2d7a4d; color: #fff; } .c01-st .s-current .n { background: #2a62b0; border-color: #2a62b0; color: #fff; } .c01-st .s-stopped .n { background: #b03a2b; border-color: #b03a2b; color: #fff; }
.c01-st .t { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 7px; padding-top: 2px; line-height: 1.3; } .c01-st .t b { font-size: 13px; } .c01-st .t > span { font-size: 12.5px; color: var(--rf-muted); } .c01-st .t > .note { flex-basis: 100%; font-size: 12px; margin-top: 1px; }
.c01-st .t i { font-style: normal; font-weight: 700; } .c01-st .s-done i { color: #1d5a37; } .c01-st .s-current i { color: #2a62b0; } .c01-st .s-stopped i { color: #b03a2b; }
.c01-ststrip { display: none; } .c01-stdots { display: flex; gap: 3px; margin: 0 0 6px; }
.c01-stdots .d { flex: 1 1 0; max-width: 22px; min-width: 16px; aspect-ratio: 1; border-radius: 50%; display: grid; place-items: center; font-size: 12px; font-weight: 700; border: 1.5px solid var(--rf-line); background: #fff; color: var(--rf-muted); }
.c01-stdots .s-done { background: #2d7a4d; border-color: #2d7a4d; color: #fff; } .c01-stdots .s-current { background: #2a62b0; border-color: #2a62b0; color: #fff; } .c01-stdots .s-stopped { background: #b03a2b; border-color: #b03a2b; color: #fff; }
.c01-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(66px, 1fr)); gap: 6px 8px; margin: 0 0 5px; } .c01-stat b { display: block; font-size: 15px; line-height: 1.2; font-variant-numeric: tabular-nums; } .c01-stat span { font-size: 12px; color: var(--rf-muted); line-height: 1.25; display: block; }
.c01-sb .rf-metric { padding: 3px 0; font-size: 12.5px; line-height: 1.3; } .c01-sb .rf-metric + .rf-metric { border-top: 1px dashed var(--rf-line); }
.c01-old { border: 1px dashed var(--rf-muted); border-radius: 8px; padding: 7px 9px; background: #fff; } .c01-old p { margin: 0 0 2px; } .c01-old p:last-child { margin: 0; }
.c01-verdict { margin: 0 0 6px !important; padding: 5px 9px; border-left: 4px solid var(--rf-live); background: var(--rf-wash); font-weight: 600; } .c01-verdict.t-ok { border-color: #2d7a4d; } .c01-verdict.t-stop { border-color: #b03a2b; }
.c01-ev { display: grid; grid-template-columns: 16px 1fr; gap: 0 7px; padding: 4px 0; border-bottom: 1px solid var(--rf-line); } .c01-ev:last-of-type { border-bottom: 0; }
.c01-ev b { display: block; } .c01-ev span.v, .c01-ev span.x { display: block; color: var(--rf-muted); line-height: 1.33; } .c01-ev .m { padding-top: 1px; }
.c01-ev.t-ok .m { color: #2d7a4d; } .c01-ev.t-warn .m { color: #a86a00; } .c01-ev.t-wait .m { color: var(--rf-muted); }
.c01-sb .c01-ba { padding: 6px 9px; margin: 0 0 5px; } .c01-sb .c01-ba b { margin: 0 0 1px; }
.c01-dtag { display: flex; flex-wrap: wrap; align-items: center; gap: 3px 8px; } .c01-q { font-size: 14px; font-weight: 700; line-height: 1.3; }
.c01-sb .c01-q { margin: 4px 0 5px; } .c01-sb .c01-why { color: var(--rf-muted); }
.c01-ck { display: grid; gap: 2px; margin: 0; } .c01-ck div { display: grid; grid-template-columns: 16px 1fr; gap: 0 6px; } .c01-ck .rf-ic { color: #2d7a4d; margin-top: 2px; } .c01-ck span { color: var(--rf-muted); }
.c01-ck .c01-cav .rf-ic, .rf-checklist li.ok.c01-cav .rf-ic { color: #a86a00; } .c01-ck .c01-cav b { color: #7a4d00; }
.c01-ops { display: grid; gap: 5px; } .c01-sb .c01-hint { font-size: 12px; color: var(--rf-muted); margin: 0 0 5px; }
.c01-op { display: grid; gap: 0; width: 100%; text-align: left; padding: 5px 9px; border: 1px solid var(--rf-line); border-radius: 8px; background: var(--rf-surface); }
.c01-op:hover { border-color: var(--mc); background: #fdf6f5; } .c01-op.is-rec { border-color: color-mix(in srgb, var(--mc) 55%, var(--rf-line)); }
.c01-optl { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 6px; } .c01-optl .rf-ic { align-self: center; flex: none; }
.c01-op b { font-size: 13px; } .c01-op em { font-style: normal; font-size: 12px; font-weight: 700; color: var(--mc); white-space: nowrap; } .c01-op .h { color: var(--rf-muted); line-height: 1.33; }
.c01-op.is-chosen { background: var(--mc); border-color: var(--mc); color: #fff; } .c01-op.is-chosen em, .c01-op.is-chosen .h { color: #fff; }
.c01-so { display: none; } .c01-cnt { min-width: 18px; height: 18px; margin: -1px 0; padding: 0 5px; border-radius: 10px; background: #fff; color: var(--mc); font-size: 12px; font-weight: 800; display: inline-grid; place-items: center; } .c01-op.sm { padding: 4px 9px; } .c01-undo { margin: 5px 0 0 !important; color: var(--rf-muted); }
.c01-qi { display: grid; gap: 3px; width: 100%; text-align: left; padding: 6px 0; border-top: 1px solid var(--rf-line); } .c01-qi:hover .c01-qq { text-decoration: underline; text-underline-offset: 2px; }
.c01-qi .c01-tag { justify-self: start; } .c01-qq { font-weight: 600; line-height: 1.33; } .c01-qs { font-size: 12px; color: var(--rf-muted); }
.c01-link { color: var(--mc); text-decoration: underline; text-underline-offset: 2px; font-size: 12.5px; }
.c01-mname { font-size: 16px; font-weight: 700; margin: 0 0 1px !important; } .c01-sb .rf-bars i.on { background: var(--mc); } .c01-sb .rf-bars { margin: 0 6px 0 0; }
.c01-mrow { display: grid; gap: 4px; padding: 6px 0; border-top: 1px solid var(--rf-line); } .c01-mrow .c01-btn { justify-self: start; padding: 4px 9px; }
.c01-sk { display: block; width: 100%; text-align: left; padding: 4px 0; border-top: 1px solid var(--rf-line); } .c01-sk:hover b { text-decoration: underline; text-underline-offset: 2px; }
.c01-sk .h { display: flex; align-items: center; gap: 8px; } .c01-sk .rf-skill-mono { flex: none; background: var(--mc); color: #fff; } .c01-sk.is-available .rf-skill-mono { background: none; color: var(--rf-muted); box-shadow: inset 0 0 0 1.5px var(--rf-line); }
.c01-sk b { font-size: 13px; line-height: 1.25; } .c01-sk span.d { display: block; margin-top: 2px; color: var(--rf-muted); line-height: 1.33; } .c01-sk em { font-style: normal; font-size: 12px; font-weight: 600; color: var(--mc); }
.rf-opt[data-c01-hl] { outline: 3px solid var(--mc, #b0352b); outline-offset: 2px; background: #fdf1ef; }
.c01-hlnote { display: grid; gap: 3px; margin: 10px 0 0 !important; padding: 8px 12px; border-left: 4px solid #b0352b; background: #fdf1ef; font-size: 13px; max-width: 60ch; } .c01-hlnote small { font-size: 12px; font-weight: 700; color: #7a2218; } .c01-hlnote em { font-style: normal; color: var(--rf-muted); }
.c01-bar { display: flex; gap: 3px; margin: 8px 0; } .c01-bar i { flex: 1; height: 7px; border-radius: 2px; background: var(--rf-wash2); } .c01-bar i.done { background: #2d7a4d; } .c01-bar i.current { background: #2a62b0; } .c01-bar i.stopped { background: #b03a2b; }
.c01-mini { display: grid; gap: 6px; margin: 8px 0; } .c01-mini div { display: grid; gap: 1px; font-size: 12.5px; } .c01-mini b { font-size: 12px; color: var(--rf-muted); font-weight: 600; }
.c01-btn { display: inline-flex; align-items: center; gap: 6px; padding: 6px 11px; border-radius: 8px; background: var(--mc); color: #fff; font-weight: 600; font-size: 12.5px; }
.c01-btn:hover { filter: brightness(1.12); } .c01-btn.ghost { background: transparent; color: var(--mc); box-shadow: inset 0 0 0 1.5px var(--mc); }
.c01-chips { display: flex; flex-wrap: wrap; gap: 6px; } .c01-stack { display: grid; gap: 6px; justify-items: start; }
.c01-full h3 { font-size: 13px; margin: 18px 0 8px; color: var(--mc); letter-spacing: .02em; } .c01-full h3:first-child { margin-top: 0; }
.c01-full p { margin: 0 0 8px; max-width: 70ch; } .c01-full ul.dots { list-style: disc; padding-left: 20px; } .c01-full ul.dots li { margin: 2px 0; }
.c01-lead { font-size: 18px; line-height: 1.35; font-weight: 600; max-width: 60ch; margin-bottom: 12px; }
.c01-split { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 28px; } .c01-split > div { min-width: 0; }
.c01-tabs { display: flex; gap: 4px; border-bottom: 2px solid var(--rf-line); margin-bottom: 14px; } .c01-tabs button { padding: 7px 14px; font-weight: 600; border-radius: 7px 7px 0 0; color: var(--rf-muted); }
.c01-tabs button[aria-selected="true"] { color: #fff; background: var(--mc); } .c01-tabs button:hover:not([aria-selected="true"]) { background: var(--rf-wash); }
.c01-card { border: 1px solid var(--rf-line); border-radius: 9px; padding: 12px 14px; margin: 0 0 10px; background: var(--rf-wash); } .c01-card.older { border-style: dashed; background: var(--rf-surface); }
.c01-row { display: grid; grid-template-columns: auto 1fr auto; gap: 12px; align-items: start; padding: 9px 0; border-bottom: 1px solid var(--rf-line); } .c01-row p { margin: 2px 0 0; font-size: 13px; color: var(--rf-muted); }
.c01-kind { display: inline-block; font-size: 12px; font-weight: 700; padding: 1px 7px; border-radius: 4px; background: var(--rf-wash2); margin-right: 6px; } .c01-kind.fact { background: #dcefe3; color: #1d5a37; } .c01-kind.hypothesis { background: #fff1cc; color: #5e4300; } .c01-kind.rejected { background: #f6dcd7; color: #7a2218; }
.c01-before-after { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; } .c01-ba { border: 1px solid var(--rf-line); border-radius: 9px; padding: 12px; } .c01-ba.bad { border-color: #e3a59d; background: #fdf1ef; } .c01-ba.good { border-color: #9fd2b1; background: #eef8f1; } .c01-ba b { display: block; margin-bottom: 4px; }
.c01-dec-q { font-size: 20px; line-height: 1.3; font-weight: 700; max-width: 40ch; margin: 4px 0 10px; }
.c01-tag { display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #fff; background: #b0352b; } .c01-tag.soon { background: #8a5a12; } .c01-tag.later { background: #556574; }
.c01-qrow { display: flex; gap: 10px; align-items: baseline; padding: 8px 0; border-top: 1px solid var(--rf-line); } .c01-qrow .c01-tag { flex: none; }
@container rf (max-width: 1250px) { .c01-col[data-state="summary"] { flex-grow: var(--wn, 1); } .c01-sb { padding: 10px 10px 4px; } .c01-sf { padding: 8px 10px 10px; } .c01-sf .c01-btn { padding: 5px 9px; } .c01-need { max-width: 470px; } .c01-brand small { display: none; } .c01-split { grid-template-columns: 1fr; gap: 14px; } .c01-mid { gap: 10px; } .c01-col[data-state="spine"] { flex-basis: 48px; } .c01-spine-l { font-size: 14px; } }
.rf-skill-mono, .rf-tag, .rf-opt-l em, .rf-msg-w, .rf-test-n, .rf-step-n, .c01-sum code { font-size: 12px; }   /* nothing that carries meaning is under 12px, kernel pieces included */
@container rf (max-height: 780px) { .c01-top { height: 56px; } .c01-cols { top: 56px; } .c01-need { padding: 3px 10px; line-height: 1.2; } .c01-head { height: 40px; } .c01-lo { display: none; } .c01-so { display: block; } .c01-stlist { display: none; } .c01-ststrip { display: block; } .c01-sk { padding: 2px 0; } .c01-sk span.d { margin-top: 0; } .c01-sb h4 { margin: 8px 0 3px; } .c01-sf { padding: 6px 10px 8px; } .c01-sf .c01-btn { padding: 4px 9px; } .c01-ev { padding: 3px 0; } .c01-verdict { padding: 3px 8px; } }
`,
  mount: function (root, ctx) {
    var ORDER = ['project', 'run', 'evidence', 'decisions', 'model', 'skills', 'chat'];
    var META = {
      project: { label: 'Project', ic: 'project', c: '#2f5d50', w: 1.2, wn: 1.1 }, run: { label: 'Active run', ic: 'play', c: '#1f4e79', w: 1.5, wn: 1.02 }, evidence: { label: 'Evidence', ic: 'evidence', c: '#7a2e4d', w: 1.15, wn: .97 },
      decisions: { label: 'Decisions', ic: 'decision', c: '#b0352b', w: 1.35, wn: 1.22 }, model: { label: 'Model', ic: 'model', c: '#0e7c86', w: .85, wn: .91 }, skills: { label: 'Skills', ic: 'skill', c: '#8a5a12', w: .95, wn: 1.2 }, chat: { label: 'Chat', ic: 'chat', c: '#6b4c9a', w: 1, wn: 1 }
    };
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var open = null;       // id of the open module, or null for the overview
    var evTab = 'checks';  // evidence tab
    var skillFocus = '';   // skill whose hunks are highlighted in the diff
    var lastMod = 'project';   // the module most recently opened, so focus can go back to its Open button after a fold
    var optFocus = '';     // decision option previewed from the overview: highlighted in the Decisions column, never answered by the preview

    root.innerHTML = '<div class="c01-top"></div><div class="c01-cols">' + ORDER.map(function (id) {
      var m = META[id];
      return '<section class="c01-col" data-mod="' + id + '" style="--mc:' + m.c + ';--w:' + m.w + ';--wn:' + m.wn + '">' +
        '<button type="button" class="c01-spine" data-c01-open="' + id + '"' + (id === 'evidence' ? ' data-rf-open="evidence"' : '') + ' aria-label="Open ' + m.label + '"></button>' + (id === 'skills' ? '<div class="c01-chipsrail"></div>' : '') +
        '<div class="c01-panel"><div class="c01-head"></div><div class="c01-sum"></div><div class="c01-full"></div></div></section>';
    }).join('') + '</div><div class="c01-foot"><span>' + icon('info', 14) + 'Simulation only. Nothing was merged, saved or sent.</span><span>Keys 1 to 7 open a module. Esc returns to the overview.</span></div>';
    var top = root.querySelector('.c01-top');

    function stateOf(id) { return open ? (open === id ? 'open' : 'spine') : (id === 'chat' ? 'spine' : 'summary'); }
    function setOpen(id) {
      open = id === open ? null : id;
      if (open) lastMod = open; else optFocus = '';
      applyStates();
      if (open) { var f = root.querySelector('.c01-col[data-mod="' + open + '"] .c01-full'); if (f) f.scrollTop = 0; }
    }
    function applyStates() {
      ORDER.forEach(function (id) {
        var col = root.querySelector('.c01-col[data-mod="' + id + '"]'); col.setAttribute('data-state', stateOf(id));
        col.querySelector('.c01-spine').tabIndex = stateOf(id) === 'spine' ? 0 : -1;
      });
    }

    function monoChips(v) {
      return '<div class="c01-spine-chips">' + v.skills.map(function (s) {
        return '<button type="button" class="rf-skill sm ' + (s.applied ? 'is-applied' : 'is-available') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
      }).join('') + '</div>';
    }
    function fact(id, v) {
      var cur = v.run.step;
      return {
        project: v.project.name + ' · ' + (v.diff.totals.files) + ' of 6 files written',
        run: v.run.statusLabel + ' · step ' + v.run.stepNo + ' of 7 · ',
        evidence: v.evidence.checks.candidate.status === 'pass' ? v.evidence.checks.candidate.passed + ' of ' + v.evidence.checks.candidate.total + ' checks pass' : (v.evidence.checks.candidate.status === 'pending' ? 'Checks not run yet' : 'Checks never finished'),
        decisions: v.pendingCount + ' waiting for you', model: v.models.active.name, skills: v.skills.filter(function (s) { return s.applied; }).length + ' applied · ' + v.skills.filter(function (s) { return !s.applied; }).length + ' available',
        chat: v.chat.messages.length + ' messages'
      }[id];
    }
    function spineHtml(id, v) {
      var m = META[id];
      var badge = id === 'decisions' ? '<span class="c01-spine-b">' + v.pendingCount + '</span>' : (id === 'chat' ? '<span class="c01-spine-b">' + v.chat.messages.length + '</span>' : '');
      var f = fact(id, v);
      var factHtml = id === 'run' ? esc(f) + '<span data-rf="elapsed">' + esc(v.run.elapsedText) + '</span>' : esc(f);
      return icon(m.ic, 20) + '<span class="c01-spine-l">' + m.label + '</span>' + badge + '<span class="c01-spine-f">' + factHtml + '</span>';
    }
    function headHtml(id, v) {
      var m = META[id];
      return '<button type="button" class="c01-title" data-c01-open="' + id + '">' + icon(m.ic, 18) + esc(m.label) + '</button>' +
        '<button type="button" data-c01-fold aria-label="Fold ' + m.label + ' back to the overview">' + icon('collapse', 14) + ' Fold</button>';
    }

    /* ---------- summaries (overview) ---------- */
    /* A summary is a working digest: real values from the shared data, wrapped (never cut), with the Open button pinned to the foot of the column.
       Sections marked c01-lo are dropped on short frames (1100x720) so the rest still fits without scrolling. */
    function brk(t) { return esc(t).replace(/([_\/])/g, '$1<wbr>'); }   // paths and test names may wrap after _ and /
    function sec(h, body, cls) { return '<section' + (cls ? ' class="' + cls + '"' : '') + '><h4>' + h + '</h4>' + body + '</section>'; }
    function ul(items, cls) { return '<ul' + (cls ? ' class="' + cls + '"' : '') + '>' + items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; }
    var KIND = { fact: ['fact', 'facts'], hypothesis: ['hypothesis', 'hypotheses'], rejected: ['rejected approach', 'rejected approaches'], preference: ['preference', 'preferences'], issue: ['known issue', 'known issues'] };
    var STATE = { done: 'Done', current: 'In progress', stopped: 'Stopped', pending: 'Waiting', notreached: 'Not reached' };
    function evRow(tone, label, text, extra) {
      return '<div class="c01-ev t-' + tone + '"><span class="m">' + icon(tone === 'ok' ? 'check' : (tone === 'warn' ? 'alert' : 'dashed'), 15) + '</span><div><b>' + label + '</b><span class="v">' + text + '</span>' + (extra ? '<span class="x">' + extra + '</span>' : '') + '</div></div>';
    }
    function stepsHtml(v) {   // one line per step: the state is a word, not only a colour. Only a stopped step carries its note.
      return '<ol class="c01-st" data-c01="steps">' + v.steps.map(function (s) {
        return '<li class="s-' + s.state + '" data-step="' + s.n + '"><span class="n">' + s.n + '</span><span class="t"><b>' + esc(s.short) + '</b><span><i>' + STATE[s.state] + '</i></span>' + (s.state === 'stopped' ? '<span class="note">' + esc(s.note) + '</span>' : '') + '</span></li>';
      }).join('') + '</ol>';
    }
    function stripHtml(v) {   // short frames: seven dots (a glyph or number each, state in the tooltip) and one caption for the step that matters
      var cur = v.steps.filter(function (s) { return s.state === 'current' || s.state === 'stopped'; })[0] || v.steps[v.steps.length - 1];
      return '<div class="c01-ststrip"><div class="c01-stdots">' + v.steps.map(function (s) {
        return '<span class="d s-' + s.state + '" title="' + esc(s.short + ': ' + STATE[s.state]) + '">' + (s.state === 'done' ? icon('check', 12) : (s.state === 'stopped' ? icon('x', 12) : s.n)) + '</span>'; }).join('') + '</div>' +
        '<p><b>Step ' + cur.n + ', ' + esc(cur.short) + ':</b> ' + esc(STATE[cur.state].toLowerCase()) + (cur.state === 'stopped' ? '. ' + esc(cur.note) : '') + '</p></div>';
    }
    function optPreview(d, compact) {   // compact: the options other than the answer, label only (the hint stays as a tooltip)
      return '<div class="c01-ops">' + d.options.filter(function (o) { return !compact || d.answered !== o.id; }).map(function (o) {
        var rec = o.recommended ? '<em>recommended</em>' : '';
        return '<button type="button" class="c01-op' + (compact ? ' sm' : '') + (o.recommended ? ' is-rec' : '') + '" data-c01-open="decisions" data-c01-opt="' + esc(o.id) + '" aria-label="Review option: ' + esc(o.label) + (o.recommended ? ', recommended' : '') + '"' + (compact ? ' title="' + esc(o.hint) + '"' : '') + '>' +
          '<span class="c01-optl"><b>' + esc(o.label) + '</b>' + rec + '</span>' + (compact ? '' : '<span class="h">' + esc(o.hint) + '</span>') + '</button>';
      }).join('') + '</div>';
    }
    function answerCard(d) {   // the chosen option with what it did (simulated), as one card that opens the Decisions column
      var o = d.options.filter(function (x) { return x.id === d.answered; })[0];
      return '<button type="button" class="c01-op is-chosen" data-c01-open="decisions" aria-label="Your answer: ' + esc(o.label) + '"><span class="c01-optl">' + icon('check', 14) + '<b>' + esc(o.label) + '</b><em>your answer</em></span><span class="h">' + esc(d.answeredOption.consequence) + '</span></button>' +
        '<p class="c01-undo"><button type="button" class="c01-link" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo this answer</button></p>';
    }
    function ckHtml(d, v, overview) {   // the decision checklist. A review that passed with a caveat gets an amber alert, never a plain green check
      var cav = v.evidence.review.status === 'pass_caveat';
      if (!overview) return '<ul class="rf-checklist" data-rf="checklist">' + d.checklist.map(function (c) {
        var w = c.ok && cav && /review/i.test(c.label);
        return '<li class="' + (c.ok ? 'ok' : 'no') + (w ? ' c01-cav' : '') + '">' + icon(!c.ok ? 'x' : (w ? 'alert' : 'check'), 14) + '<b>' + esc(c.label) + '</b><span>' + esc(c.detail) + '</span></li>'; }).join('') + '</ul>';
      return '<div class="c01-ck" data-rf="checklist">' + d.checklist.map(function (c) {
        var w = c.ok && cav && /review/i.test(c.label);
        return '<div' + (w ? ' class="c01-cav"' : '') + '>' + icon(!c.ok ? 'x' : (w ? 'alert' : 'check'), 14) + '<p style="margin:0"><b>' + esc(c.label) + '</b><span class="' + (w ? '' : 'c01-lo') + '"> ' + esc(c.detail) + '</span></p></div>'; }).join('') + '</div>';
    }
    function sumBody(id, v) {
      var r = v.run, e = v.evidence, b = v.brief, sc = v.scenario;
      if (id === 'project') {
        var kinds = Object.keys(KIND).filter(function (k) { return v.notes.some(function (n) { return n.kind === k; }); }).map(function (k) {
          var n = v.notes.filter(function (x) { return x.kind === k; }).length; return '<span class="c01-kind ' + k + '">' + n + ' ' + KIND[k][n > 1 ? 1 : 0] + '</span>'; }).join('');
        var noteText = Object.keys(KIND).filter(function (k) { return v.notes.some(function (n) { return n.kind === k; }); }).map(function (k) {
          var n = v.notes.filter(function (x) { return x.kind === k; }).length; return n + ' ' + KIND[k][n > 1 ? 1 : 0]; }).join(', ');
        return '<div class="c01-pname"><b>' + esc(v.project.name) + '</b><span>' + esc(v.project.tagline) + '</span><p style="margin-top:6px"><b style="display:inline;font-size:inherit">Goal:</b> ' + esc(b.goal) + '</p></div>' +
          sec('Asked for', '<p>' + esc(b.request) + '</p>') + sec('Constraints', ul(b.constraints)) +
          sec('Done when', ul(b.done, 'todo'), 'c01-lo') +
          sec('Notes', '<div class="c01-noteline c01-lo">' + kinds + '</div><p class="c01-so">' + noteText + '.</p>') +
          '<p style="margin-top:10px"><b>Base</b> <code>' + esc(v.project.baseBranch) + ' ' + esc(v.project.baseCommit) + '</code>. ' + esc(e.checks.base.label) + '.</p>';
      }
      if (id === 'run') {
        var na = v.metrics.filter(function (m) { return !m.available && m.key !== 'checkTime'; });
        var em = v.metrics[0];
        return '<p class="c01-rstat c01-lo">' + ui.statusChip(v) + '<span><b class="c01-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</b> <span class="muted">' + esc(em.note.toLowerCase()) + '</span></span></p>' +
          '<p class="c01-rtitle">Run ' + esc(r.num) + ' ' + esc(r.title) + '</p><p class="muted c01-lo">' + esc(r.cause || r.sentence) + '</p>' +
          sec('Seven steps', '<div class="c01-stlist">' + stepsHtml(v) + '</div>' + stripHtml(v)) +
          sec('Not available', '<div data-c01="unavailable">' + na.map(ui.metricRow).join('') + '</div>') +
          sec('Older run ' + esc(v.older.num), '<div class="c01-old"><p><b>' + esc(v.older.title) + '</b></p><p>' + esc(v.older.statusLabel) + ' ' + esc(v.older.stoppedAgo) + ' at step ' + v.older.stepNo + ' of 7<span class="c01-lo">, ' + esc(v.older.elapsedText) + ' elapsed</span>.</p><p class="muted c01-lo">' + esc(v.older.cause) + '</p></div>');
      }
      if (id === 'evidence') {
        var c = e.checks.candidate, ct = c.status === 'pass' ? 'ok' : (c.status === 'not_run' ? 'warn' : 'wait');
        var pt = e.proof.status === 'demonstrated' ? 'ok' : (sc === 'interrupted' ? 'warn' : 'wait');
        var rv = e.review, firstSentence = rv.caveat ? rv.caveat.split('. ')[0].replace(/\.$/, '') + '.' : '';
        var dt = sc === 'ready' ? 'ok' : (sc === 'interrupted' ? 'warn' : 'wait');
        var d = v.diff, dtext = d.totals.files + ' of 6 files, ' + RF.fmt.signed(d.totals.add, d.totals.del) + '. ' + (d.partial ? 'Still being written.' : (sc === 'ready' ? 'Complete.' : 'Complete but unverified.'));
        var bd = e.proof.before.detail.split(' at ');
        return '<p class="c01-verdict t-' + e.verdict.tone + '">' + esc(e.verdict.text) + '</p>' +
          '<div class="c01-lo">' + evRow('ok', 'Checks on main', esc(e.checks.base.label.replace(/ on main$/, ''))) + '</div>' + evRow(ct, 'Checks on the candidate', esc(c.label.replace(/ on the candidate$/, ''))) +
          evRow(pt, 'Proof of fix: ' + esc(e.proof.statusLabel), 'Before: ' + esc(bd[0]) + (bd[1] ? '<span class="c01-lo"> at ' + brk(bd.slice(1).join(' at ')) + '</span>' : ''), 'After: ' + esc(e.proof.after.detail)) +
          evRow(rv.status === 'not_started' ? 'wait' : (rv.status === 'pass_caveat' ? 'warn' : 'ok'), 'Review by ' + esc(rv.reviewer) + ': ' + esc(rv.statusLabel), rv.caveat ? esc(firstSentence) : 'Review has not started.') +
          evRow(dt, 'Diff', esc(dtext)) + '<div class="c01-lo">' + evRow(sc === 'ready' ? 'ok' : 'wait', 'Safety', esc(e.safety.label) + (sc === 'interrupted' ? ' so far' : '')) + '</div>' +
          sec('What a traveler sees', '<div class="c01-ba bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + esc(e.behavior.before.lines[0]) + '</div>' +
            (e.behavior.after ? '<div class="c01-ba good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + esc(e.behavior.after.lines[0]) + '</div>' : '<div class="c01-ba"><b>On the candidate</b>' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</div>'), 'c01-lo');
      }
      if (id === 'decisions') {
        var dd = v.decision, rest = v.decisions.slice(1);
        return '<div class="c01-dtag"><span class="c01-tag ' + dd.priority + '">' + (dd.answered ? 'Answered' : (dd.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</span><span class="muted">' + (dd.blocking ? 'Blocking' : 'Not blocking') + ': ' + esc(dd.due) + '</span></div>' +
          '<p class="c01-q">' + esc(dd.question) + '</p>' +
          (dd.checklist ? (dd.answered ? '<div class="c01-lo">' + ckHtml(dd, v, true) + '</div>' : ckHtml(dd, v, true)) : '<p class="c01-why c01-lo">' + esc(dd.why) + '</p>') +
          (dd.answered ? sec('Your answer', answerCard(dd)) + sec('Change your mind', optPreview(dd, true)) : sec('Review an option', optPreview(dd))) +
          sec('Also waiting (' + rest.length + ')', rest.map(function (q) {
            return '<button type="button" class="c01-qi" data-c01-open="decisions"><span class="c01-tag ' + q.priority + '">' + (q.priority === 'later' ? 'Later' : 'Soon') + '</span><span class="c01-qq">' + esc(q.question) + '</span>' + (q.answered ? '<span class="c01-qs">Answered: ' + esc(q.answeredOption.label) + '</span>' : '') + '</button>';
          }).join(''), 'c01-lo');
      }
      if (id === 'model') {
        var m = v.models, w = m.active, rw = m.reviewer;
        function bars(n) { return '<span class="rf-bars" aria-hidden="true">' + [1, 2, 3, 4, 5].map(function (i) { return '<i class="' + (i <= n ? 'on' : '') + '"></i>'; }).join('') + '</span>'; }
        return '<p class="c01-mname">' + esc(w.name) + '</p><p class="muted">Writes run ' + esc(r.num) + '. ' + esc(w.size) + ', ' + esc(w.context) + '.</p><p class="c01-lo">' + esc(w.blurb) + '</p><p class="muted c01-lo">' + esc(w.pace) + '</p><p>' + bars(w.speed) + 'Speed ' + w.speed + ' of 5</p><p>' + bars(w.depth) + 'Depth ' + w.depth + ' of 5</p>' +
          sec('Reviewer', '<p><b>' + esc(rw.name) + '</b> <span class="muted">' + esc(rw.size) + ', ' + esc(rw.context) + '</span></p><p class="muted c01-lo">' + esc(rw.pace) + ' ' + esc(m.reviewerRule) + '</p>') +
          sec('Next run', '<p class="muted">' + esc(m.note) + '</p>' + m.list.filter(function (x) { return x.roles.indexOf('implement') >= 0; }).map(function (x) {
            return '<div class="c01-mrow"><span><b>' + esc(x.name) + '</b> <span class="muted">' + esc(x.size) + '</span></span><button type="button" class="c01-btn ' + (x.id === m.next.id ? '' : 'ghost') + '" data-act="model-pick" data-model="' + esc(x.id) + '">' + (x.id === m.next.id ? 'Next run uses this' : 'Use for next run') + '</button></div>'; }).join(''));
      }
      if (id === 'skills') {
        function skRow(s) {
          var tag = s.applied ? (s.queued ? '' : ' <em>Left out of next run</em>') : (s.queued ? ' <em>In next run</em>' : '');
          return '<button type="button" class="c01-sk ' + (s.applied ? 'is-applied' : 'is-available') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog"><span class="h"><span class="rf-skill-mono">' + esc(s.mono) + '</span><b>' + esc(s.name) + tag + '</b></span><span class="d' + (s.applied ? '' : ' c01-lo') + '">' + esc(s.short) + '</span></button>';
        }
        return sec('Applied to run ' + esc(r.num), v.skills.filter(function (s) { return s.applied; }).map(skRow).join('')) + sec('Available, not applied', v.skills.filter(function (s) { return !s.applied; }).map(skRow).join('')) +
          '<p class="muted c01-lo" style="margin-top:8px">Changes apply from the next run. Run ' + esc(r.num) + ' keeps the skills it started with.</p>';
      }
      return '';
    }
    function sumHtml(id, v) {
      if (id === 'chat') return '';
      var cnt = id === 'decisions' ? '<span class="c01-cnt">' + v.pendingCount + '</span>' : '';
      var btn = '<button type="button" class="c01-btn" data-c01-open="' + id + '"' + (id === 'evidence' ? ' data-rf-open="evidence"' : '') + (cnt ? ' aria-label="Open decisions, ' + v.pendingCount + ' waiting"' : '') + '>Open ' + esc(META[id].label.toLowerCase()) + cnt + icon('chevron-right', 14) + '</button>';
      return '<div class="c01-sb">' + sumBody(id, v) + '</div><div class="c01-sf">' + btn + '</div>';
    }

    /* ---------- full views ---------- */
    function hlOptions(d) {   // the option previewed from the overview gets a ring; it is not answered
      var html = ui.options(d);
      return optFocus ? html.replace('data-option="' + esc(optFocus) + '"', 'data-option="' + esc(optFocus) + '" data-c01-hl="1"') : html;
    }
    function hlNote(d) {   // what pressing the previewed option would do; the consequence text already says "Simulated"
      var o = optFocus ? d.options.filter(function (x) { return x.id === optFocus; })[0] : null;
      return o ? '<p class="c01-hlnote" data-c01="preview"><b>Reviewing ' + esc(o.label) + '</b><small>If you choose it' + (d.answered ? ' (replaces your answer)' : '') + '</small><span>' + esc(o.consequence) + '</span><em>Nothing is decided until you press the option.</em></p>' : '';
    }
    function fullHtml(id, v) {
      var r = v.run;
      if (id === 'project') {
        return '<p class="c01-lead">' + esc(v.brief.request) + '</p><div class="c01-split"><div><h3>Goal</h3><p>' + esc(v.brief.goal) + '</p><h3>Constraints</h3><ul class="dots">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' +
          '<h3>Definition of done</h3><ul class="dots">' + v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><div><h3>Project notes</h3>' + v.notes.map(function (n) {
            return '<div class="c01-row" style="grid-template-columns:1fr"><div><span class="c01-kind ' + n.kind + '">' + n.kind + '</span>' + esc(n.text) + '<p>' + esc(n.source) + '</p></div></div>'; }).join('') +
          '<h3>Files this run touches</h3>' + v.files.filter(function (f) { return f.status; }).map(function (f) { return '<div class="c01-row" style="grid-template-columns:auto 1fr auto;padding:5px 0"><code>' + esc(f.path) + '</code><span></span><span class="muted">' + (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : '+' + f.add + ' −' + f.del)) + '</span></div>'; }).join('') + '</div></div>';
      }
      if (id === 'run') {
        return '<div class="c01-split"><div><p class="c01-lead">' + ui.statusChip(v) + ' · <span data-rf="step">Step ' + r.stepNo + ' of 7: ' + esc(r.step.short) + '</span> · ' + ui.elapsed(v) + '</p><p>' + esc(r.sentence) + '</p>' + (r.cause ? '<p class="muted">' + esc(r.cause) + '</p>' : '') + '<h3>Steps</h3>' + ui.stepsList(v) + '</div>' +
          '<div><h3>Numbers</h3>' + ui.metrics(v) + '<h3>Older run</h3><div class="c01-card older"><b>' + esc(v.older.num) + ' ' + esc(v.older.title) + '</b><p class="muted">' + esc(v.older.statusLabel) + ' ' + esc(v.older.stoppedAgo) + ' · ' + esc(v.older.elapsedText) + ' elapsed · ' + esc(v.older.model.name) + '</p><p>Last recorded: ' + esc(v.older.lastRecorded) + '</p><p class="muted c01-lo">' + esc(v.older.cause) + '</p></div></div></div>';
      }
      if (id === 'evidence') {
        var e = v.evidence, body = '';
        if (evTab === 'checks') body = '<p class="c01-lead">' + esc(e.verdict.text) + '</p><div class="c01-card"><b>Main</b> · ' + esc(e.checks.base.label) + '<br><b>Candidate</b> · ' + esc(e.checks.candidate.label) + '</div>' + ui.testRows(v) + '<p class="muted" style="margin-top:10px">Showing the 8 checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>';
        else if (evTab === 'diff') body = '<p class="muted">' + esc(v.diff.note) + ' Click a skill to see which hunks it shaped.</p><div class="c01-chips" style="margin:8px 0 12px">' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="rf-skill is-applied" data-c01-focus="' + esc(s.id) + '" aria-pressed="' + (skillFocus === s.id) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>'; }).join('') + '</div>' + ui.diffAll(v, { why: true, highlight: skillFocus });
        else body = '<div class="c01-split"><div><h3>Proof of fix · ' + esc(e.proof.statusLabel) + '</h3><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p><h3>Independent review · ' + esc(e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started.') + '</p><h3>Safety and scope</h3><p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p></div>' +
          '<div><h3>What a traveler sees</h3><p class="muted">' + esc(e.behavior.request) + '</p><div class="c01-before-after"><div class="c01-ba bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
          (e.behavior.after ? '<div class="c01-ba good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div class="c01-ba"><b>On the candidate</b><div class="muted">' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</div></div>') + '</div></div></div>';
        return '<div data-rf="evidence-view"><div class="c01-tabs" role="tablist">' + [['checks', 'Checks'], ['diff', 'Diff (' + v.diff.totals.files + ' files)'], ['proof', 'Proof and review']].map(function (t) {
          return '<button type="button" role="tab" data-c01-tab="' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>' + body + '</div>';
      }
      if (id === 'decisions') {
        var d = v.decision;
        return '<div data-rf="decision-full"><span class="c01-tag ' + d.priority + '">' + (d.blocking ? 'Blocking: ' : 'Not blocking: ') + esc(d.due) + '</span><p class="c01-dec-q">' + esc(d.question) + '</p><p class="muted">' + esc(d.why) + '</p>' + (d.checklist ? ckHtml(d, v, false) : '') + hlOptions(d) + hlNote(d) + '</div>' +
          '<h3 style="margin-top:26px">Also waiting</h3>' + v.decisions.slice(1).map(function (q) { return '<div class="c01-qrow"><span class="c01-tag ' + q.priority + '">' + (q.priority === 'later' ? 'Later' : 'Soon') + '</span><div><b>' + esc(q.question) + '</b><div class="muted">' + esc(q.why) + '</div>' + (q.answered ? '<div class="muted">' + esc(q.answeredOption.consequence) + '</div>' : '<div class="c01-chips" style="margin-top:6px">' + q.options.map(function (o) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div></div>'; }).join('');
      }
      if (id === 'model') {
        var m = v.models;
        return '<p class="c01-lead">' + esc(m.note) + '</p>' + m.list.map(function (x) {
          return '<div class="c01-row"><div><b>' + esc(x.name) + '</b> <span class="muted">' + esc(x.size) + ' · ' + esc(x.context) + '</span>' + (x.id === m.active.id ? ' <span class="c01-tag">this run</span>' : '') + (x.id === m.reviewer.id ? ' <span class="c01-tag later">reviewer</span>' : '') + '<p>' + esc(x.blurb) + ' ' + esc(x.pace) + '</p><p>Speed ' + '●'.repeat(x.speed) + '○'.repeat(5 - x.speed) + ' · Depth ' + '●'.repeat(x.depth) + '○'.repeat(5 - x.depth) + '</p></div><span></span><button type="button" class="c01-btn ' + (x.id === m.next.id ? '' : 'ghost') + '" data-act="model-pick" data-model="' + esc(x.id) + '">' + (x.id === m.next.id ? 'Next run uses this' : 'Use for next run') + '</button></div>'; }).join('') + '<p class="muted" style="margin-top:12px">' + esc(m.reviewerRule) + ' Token use and cost: ' + ui.unavailable('This runner does not report token usage.') + '</p>';
      }
      if (id === 'skills') {
        function row(s) { return '<div class="c01-row"><span class="rf-skill-mono" style="background:' + (s.applied ? 'var(--mc)' : 'var(--rf-line)') + ';color:' + (s.applied ? '#fff' : 'var(--rf-muted)') + '">' + esc(s.mono) + '</span><div><button type="button" class="c01-title-link" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" style="font-weight:700;text-decoration:underline;text-underline-offset:3px">' + esc(s.name) + '</button><p>' + esc(s.applied ? s.did : s.contributes) + '</p></div><button type="button" class="c01-btn ghost" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button></div>'; }
        return '<h3>Applied to run #42</h3>' + v.skills.filter(function (s) { return s.applied; }).map(row).join('') + '<h3>Available</h3>' + v.skills.filter(function (s) { return !s.applied; }).map(row).join('') + '<p class="muted" style="margin-top:12px">Changes here apply from the next run. Run #42 keeps the skills it started with.</p>';
      }
      if (id === 'chat') return '<div style="display:grid;grid-template-rows:1fr auto;height:100%;gap:10px">' + ui.chatThread(v) + ui.chatForm('Ask RockFlow about this run') + '</div>';
      return '';
    }

    /* Every render rebuilds the top bar, heads and summaries, which destroys the control that was just used and drops focus out of the root,
       so Esc stopped working after a click. Remember what had focus; afterwards focus the same control (found again by its identity and the zone it sat in),
       or a sensible neighbour. A control that survives but is now hidden (inside a folded .c01-full, or a spine that just opened) counts as lost too:
       it still sits in the DOM, but the keyboard cannot reach it and the next key press would go nowhere. */
    var IDENT = ['data-act', 'data-c01-tab', 'data-c01-focus', 'data-c01-opt', 'data-option', 'data-decision', 'data-model', 'data-skill'];
    var ZONES = ['c01-head', 'c01-sf', 'c01-sb', 'c01-full', 'c01-spine', 'c01-chipsrail', 'c01-top'];
    function usable(el) { return !!el && el.isConnected && el.getClientRects().length > 0 && ctx.doc.defaultView.getComputedStyle(el).visibility !== 'hidden'; }
    function firstUsable(list) { for (var i = 0; i < list.length; i++) if (usable(list[i])) return list[i]; return null; }
    function focusSig() {
      var ae = root.getRootNode().activeElement;
      if (!ae || ae === root || !root.contains(ae)) return null;
      var col = ae.closest('.c01-col'), mod = col ? col.getAttribute('data-mod') : '', zone = ZONES.filter(function (z) { return ae.closest('.' + z); })[0] || '';
      var ids = IDENT.filter(function (a) { return ae.hasAttribute(a); }).map(function (a) { return '[' + a + '="' + ae.getAttribute(a) + '"]'; }).join('');
      return { el: ae, mod: mod, sel: ids ? (mod ? '.c01-col[data-mod="' + mod + '"] ' : '') + (zone ? '.' + zone + ' ' : '') + ids : '' };
    }
    function restoreFocus(sig) {
      if (!sig || ctx.static || usable(sig.el)) return;
      var el = sig.sel ? firstUsable(root.querySelectorAll(sig.sel)) : null;
      if (!el && open) el = firstUsable(root.querySelectorAll('.c01-col[data-mod="' + open + '"] [data-c01-fold]'));
      if (!el && !open) {   // back on the overview: the Open button of the module the keyboard was in, or its spine (Chat has no summary)
        var m = '.c01-col[data-mod="' + (sig.mod || lastMod) + '"] ';
        el = firstUsable(root.querySelectorAll(m + '.c01-sf [data-c01-open]')) || firstUsable(root.querySelectorAll(m + '.c01-spine')) || firstUsable(root.querySelectorAll('.c01-sf [data-c01-open]'));
      }
      if (el) el.focus({ preventScroll: true }); else ctx.focus();
    }
    function render(v, pre) {   // pre: the focus signature taken before the caller changed state (a layout read can make the browser drop focus from a control that is about to hide)
      var sig = pre || focusSig();
      if (optFocus && (v.decision.answered === optFocus || !v.decision.options.some(function (o) { return o.id === optFocus; }))) optFocus = '';   // a preview ends when its option is answered or no longer exists
      top.innerHTML = '<div class="c01-brand">RockFlow<small>' + esc(v.project.name) + ' · main ' + esc(v.project.baseCommit) + '</small></div>' +
        '<div class="c01-mid">' + ui.statusChip(v) + '<span data-rf="step">Step ' + v.run.stepNo + ' of 7 · ' + esc(v.run.step.short) + '</span><span class="c01-clock" data-rf="elapsed">' + esc(v.run.elapsedText) + '</span></div>' +
        ui.modelChip(v) +
        '<button type="button" class="c01-need ' + (v.decision.answered ? 'done' : (v.decision.priority === 'soon' ? 'soon' : '')) + '" data-rf="decision" data-c01-open="decisions"><div><b>' + (v.decision.answered ? 'Answered' : (v.decision.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</b><span>' + esc(v.decision.question) + '</span></div>' + icon('chevron-right', 16) + '</button>';
      ORDER.forEach(function (id) {
        var col = root.querySelector('.c01-col[data-mod="' + id + '"]');
        col.querySelector('.c01-spine').innerHTML = spineHtml(id, v);
        var rail = col.querySelector('.c01-chipsrail'); if (rail) rail.innerHTML = monoChips(v);
        col.querySelector('.c01-head').innerHTML = headHtml(id, v);
        var sum = col.querySelector('.c01-sum'), sb = sum.querySelector('.c01-sb'), sbTop = sb ? sb.scrollTop : 0;
        sum.innerHTML = sumHtml(id, v); sb = sum.querySelector('.c01-sb'); if (sb) sb.scrollTop = sbTop;
        var full = col.querySelector('.c01-full'), st = full.scrollTop;
        if (stateOf(id) === 'open' || !full.firstChild) full.innerHTML = fullHtml(id, v);
        full.scrollTop = st;
      });
      applyStates();
      restoreFocus(sig);
      refreshMore(); ctx.after(450, refreshMore);
    }

    function refreshMore() {   // a summary that cannot show everything fades its last line and scrolls; it never cuts text with no sign of more
      Array.prototype.forEach.call(root.querySelectorAll('.c01-sb'), function (sb) {
        sb.classList.toggle('is-more', sb.scrollHeight > sb.clientHeight + 3 && sb.scrollTop + sb.clientHeight < sb.scrollHeight - 3);
      });
    }
    root.addEventListener('scroll', refreshMore, true);
    root.addEventListener('transitionend', refreshMore);
    function focusHl() {   // move focus to the previewed option so keyboard users land on it
      var el = root.querySelector('[data-c01-hl]');
      if (el) { el.focus({ preventScroll: true }); if (el.scrollIntoView) el.scrollIntoView({ block: 'nearest' }); }
    }
    root.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('[data-act]')) return;   // kernel actions (skill popover, answers) must not also open or fold a module
      var t = e.target.closest ? e.target.closest('[data-c01-open],[data-c01-fold],[data-c01-tab],[data-c01-focus]') : null;
      if (!t) return;
      var sig = focusSig();
      if (t.hasAttribute('data-c01-open')) {
        var id = t.getAttribute('data-c01-open'), o = t.getAttribute('data-c01-opt') || '';
        if (open !== id || o) { optFocus = o; if (open !== id) setOpen(id); render(ctx.view(), sig); if (o) focusHl(); }
      }
      else if (t.hasAttribute('data-c01-fold')) { open = null; optFocus = ''; applyStates(); render(ctx.view(), sig); }
      else if (t.hasAttribute('data-c01-tab')) { evTab = t.getAttribute('data-c01-tab'); render(ctx.view(), sig); }
      else if (t.hasAttribute('data-c01-focus')) { var f = t.getAttribute('data-c01-focus'); skillFocus = skillFocus === f ? '' : f; render(ctx.view(), sig); }
    });
    ctx.onKey(function (e) {
      var typing = e.target && /input|textarea/i.test(e.target.tagName), sig = focusSig();
      if (e.key === 'Escape') {   // from the chat box: the first Esc leaves a half-typed message in place, the next one folds
        if (typing && e.target.value) { e.target.blur(); ctx.focus(); }
        else if (open) { open = null; optFocus = ''; applyStates(); render(ctx.view(), sig); }
      }
      else if (!typing && /^[1-7]$/.test(e.key)) { var id = ORDER[parseInt(e.key, 10) - 1]; if (open !== id) { optFocus = ''; setOpen(id); render(ctx.view(), sig); } }
    });
    ctx.subscribe(render);
  }
});
