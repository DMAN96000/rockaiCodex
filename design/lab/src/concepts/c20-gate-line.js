/* c20 Gate Line. Family 4, Run and review desks.
   Metaphor: railway signalling. Run #42 is a wagon on a line of six acceptance gates. A gate opens (green) only when its evidence is in.
   Primary interaction: click a gate and its evidence opens below with a notch pointing up at it; drag or press the accept lever at the terminal.
   The lever is interlocked: it will not move past its stop until every gate is green, and it tells you which gate is holding it.
   Way back: Esc, Close, or the Gate sheet. Run #41 sits on a siding under the workshop and opens in the same panel. */
RF.register({
  id: 'c20', n: 20, family: 'desk', name: 'Gate Line',
  oneLine: 'The candidate rolls down six acceptance gates. Each gate opens its evidence, and the accept lever stays locked until every gate is green.',
  howItWorks: 'The run is a wagon on a line. Six gates stand between it and main: checks, proof of fix, independent review, scope, safety and main unchanged. Click a gate and its evidence opens below with a notch pointing at it. At the end of the line an interlocked lever accepts the candidate, but it only moves when all six lamps are green, and when it will not move it names the gate holding it.',
  tryThis: [
    'Switch to Ready, then drag the lever at the end of the line to the right, or focus it and press Enter. The wagon rolls into main (simulated).',
    'Switch to Running and try the lever anyway. It stops at its lock, bounces back, and the gate holding it flashes.',
    'Click the Proof of fix gate, then press the right arrow key to walk down the line gate by gate. Esc returns to the gate sheet.',
    'Click the Run #41 siding under the workshop to inspect the older run in the same panel while the current line stays in view.',
    'Click Scope, pick a file, and click a skill monogram on a hunk to see what that skill contributed.'
  ],
  bestFor: 'Seeing exactly which piece of evidence is still missing before you accept, and why the accept control will not move.',
  tradeoff: 'The line shows one candidate, so comparing two runs side by side is limited to the siding card.',
  visual: 'Signal-box steel grey with a dark rail, hazard-stripe barriers on closed gates, green lamps when open, and condensed gate names.',
  accent: '#ffc400',
  modules: {
    chat: 'Small Chat pill at the bottom right, closed by default. "Ask at this gate" in an evidence panel opens it with the gate named.',
    model: 'Model chip in the top bar. The reviewer is named inside the Independent review gate.',
    skills: 'Strip under the top bar: applied skills solid, available skills dashed. Click one for what it contributes.',
    project: 'Brief rail on the left edge opens a drawer with request, constraints, notes and files. The workshop shows the run.',
    run: 'Workshop depot at the head of the line: seven steps, last recorded line. Status, step and clock sit in the top bar.',
    evidence: 'Six gates on the line. Click one and its evidence opens below with a notch pointing up at it.',
    decisions: 'Terminal at the end of the line: the question, its options, the accept lever, and the queue below.'
  },
  css: `
.rf-root { --rf-bg: #dfe5ea; --rf-surface: #fff; --rf-wash: #eef2f5; --rf-wash2: #d9e1e8; --rf-fg: #17242f; --rf-muted: #4b5b68; --rf-line: #b3c0cb;
  --rf-accent: #243746; --rf-on-accent: #fff; --rf-focus: #0b5fd1; --rf-ok: #1b7d45; --rf-warn: #8f5a00; --rf-bad: #bd3326; --rf-live: #1f5ea8;
  --rf-warn-bg: #fff0bd; --rf-warn-fg: #5a4000; --rf-add: #dcf2e4; --rf-del: #fae0dc;
  --rf-font: Inter, "Segoe UI", "Helvetica Neue", system-ui, sans-serif;
  --c20-cond: "Avenir Next Condensed", "Arial Narrow", "Roboto Condensed", Inter, system-ui, sans-serif;
  --c20-ink: #243746; --c20-ink2: #16232d; --c20-yel: #ffc400; --c20-grn: #27ae60; --c20-amb: #e8920e; --c20-red: #d4402f;
  --c20-hz: repeating-linear-gradient(135deg, #ffc400 0 6px, #16232d 6px 12px); }
.c20-app { position: absolute; inset: 0; display: grid; grid-template-columns: 40px minmax(0, 1fr) var(--tw); grid-template-rows: 52px 42px minmax(0, 1fr); --tw: 344px; --ap: 40px; --dy: 0px; background: var(--rf-bg); }
@container rf (max-width: 1250px) { .c20-app { --tw: 300px; --ap: 32px; } .c20-depot .rw, .c20-dl em, .c20-flag .ft { display: none; } .c20-deck:not([data-mode="sheet"]) .c20-dh .ds { display: none; } }
@container rf (max-height: 780px) { .c20-app { --dy: 22px; } }
.c20-top :focus-visible, .c20-brief:focus-visible, .c20-dh :focus-visible, .c20-chat .ch :focus-visible, .c20-drawer .dh :focus-visible { outline-color: var(--c20-yel); }

/* top bar and skills strip */
.c20-top { grid-column: 1 / -1; display: flex; align-items: center; gap: 16px; padding: 0 14px 0 16px; background: var(--c20-ink2); color: #fff; border-bottom: 3px solid var(--c20-yel); min-width: 0; }
.c20-brand { display: flex; flex-direction: column; line-height: 1.15; flex: none; } .c20-brand b { font: 700 18px var(--c20-cond); } .c20-brand span { font-size: 12px; color: #a9bac7; }
.c20-runcell { flex: 1 1 0; min-width: 0; display: flex; align-items: baseline; gap: 16px; }
.c20-run { flex: 0 1 auto; min-width: 0; font: 600 14px/1.25 var(--rf-font); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c20-run em { font: 700 15px var(--c20-cond); color: var(--c20-yel); margin-right: 8px; }
.c20-top .rf-status { color: #fff; font-size: 14px; flex: none; } .c20-top .rf-dot.t-live { background: #7db4ff; } .c20-top .rf-dot.t-ok { background: #54d68a; } .c20-top .rf-dot.t-stop { background: #ff8b7b; }
.c20-stepx { font-size: 13px; color: #cfdbe5; white-space: nowrap; flex: none; } .c20-clock { font: 700 21px var(--c20-cond); font-variant-numeric: tabular-nums; flex: none; min-width: 52px; }
.c20-evb { flex: none; display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 3px; background: var(--c20-yel); color: var(--c20-ink2); font: 700 13.5px var(--rf-font); white-space: nowrap; } .c20-evb:hover { background: #ffd23d; } .c20-evb .rn { display: none; }
.c20-top .rf-model { background: #20323f; border-color: #4a6579; color: #fff; flex: none; gap: 6px; } .c20-mod .sep { width: 1px; height: 16px; background: #4a6579; margin: 0 4px; } .c20-top .rf-model:hover { border-color: var(--c20-yel); } .c20-top .rf-model-r { color: #a9bac7; }
.c20-skills { grid-column: 1 / -1; display: flex; align-items: center; gap: 8px; padding: 0 14px 0 16px; background: #cdd7df; border-bottom: 1px solid var(--rf-line); min-width: 0; overflow: hidden; }
.c20-skills .lab { font: 700 14px var(--c20-cond); color: var(--c20-ink); flex: none; margin-right: 2px; } .c20-sk { display: flex; gap: 6px; align-items: center; min-width: 0; }
.c20-div { width: 1px; height: 22px; background: #98a8b5; margin: 0 6px; flex: none; } .c20-skills .rf-skill { background: #fff; flex: none; } .c20-skills .rf-skill.is-available { background: transparent; border-color: #7b8c9a; }
@container rf (max-width: 1250px) { .c20-skills { padding: 0 10px; gap: 4px; } .c20-skills .lab { display: none; } .c20-sk { gap: 4px; } .c20-skills .rf-skill { font-size: 12px; } .c20-sk.avail { flex: 0 1 auto; } .c20-sk.avail .rf-skill-mono { display: none; } .c20-sk.avail .rf-skill { padding: 3px 9px; min-width: 0; flex: 0 1 auto; } .c20-sk.avail .rf-skill-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c20-div { margin: 0 2px; } }

/* brief rail and drawer */
.c20-brief { grid-column: 1; grid-row: 3; display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 12px 0; background: var(--c20-ink); color: #fff; width: 100%; }
.c20-brief:hover { background: #2f4658; } .c20-brief .vl { writing-mode: vertical-rl; transform: rotate(180deg); font: 700 16px var(--c20-cond); white-space: nowrap; } .c20-brief .vs { writing-mode: vertical-rl; transform: rotate(180deg); font-size: 14px; color: #dbe6ee; margin-top: auto; white-space: nowrap; }
.c20-brief .go { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: var(--c20-yel); color: var(--c20-ink2); } .c20-brief .go svg { transition: transform .2s; } .c20-brief[aria-expanded="true"] .go svg { transform: rotate(180deg); }
.c20-brief kbd { font: 700 12px/16px var(--rf-font); padding: 0 5px; border: 1px solid #7b8c9a; border-radius: 3px; color: #dbe6ee; }
.c20-drawer { position: absolute; left: 40px; top: 94px; bottom: 0; width: 392px; z-index: 22; background: #fff; border-right: 3px solid var(--c20-ink); box-shadow: 8px 0 24px rgba(22, 35, 45, .22); display: flex; flex-direction: column; transform: translateX(-110%); visibility: hidden; transition: transform .26s cubic-bezier(.3, .8, .2, 1), visibility 0s .26s; }
.c20-drawer[data-open="true"] { transform: none; visibility: visible; transition-delay: 0s; }
.c20-drawer .dh { display: flex; align-items: center; gap: 10px; padding: 10px 12px; background: var(--c20-ink); color: #fff; } .c20-drawer .dh b { font: 700 16px var(--c20-cond); } .c20-drawer .dh span { flex: 1; font-size: 12.5px; color: #cfdbe5; }
.c20-drawer .dh button, .c20-dh button.ic { display: inline-grid; place-items: center; width: 28px; height: 28px; border-radius: 4px; } .c20-drawer .dh button:hover { background: rgba(255, 255, 255, .16); }
.c20-drawer .db { flex: 1; min-height: 0; overflow: auto; padding: 14px 16px 18px; font-size: 13.5px; } .c20-drawer .lead { font-size: 15.5px; line-height: 1.38; font-weight: 600; margin-bottom: 8px; }
.c20-drawer h4, .c20-ev h4 { font: 700 15px var(--c20-cond); color: var(--c20-ink); margin: 16px 0 6px; } .c20-drawer ul { list-style: disc; padding-left: 18px; } .c20-drawer li { margin: 2px 0; }
.c20-more { flex: none; display: flex; align-items: center; justify-content: center; gap: 6px; width: 100%; height: 26px; background: #ffeaa0; color: var(--c20-ink2); border-top: 1px solid #d9b13c; font: 700 13px var(--rf-font); } .c20-more:hover { background: var(--c20-yel); } .c20-more[hidden] { display: none; }
.c20-note { padding: 6px 0; border-top: 1px solid var(--rf-line); } .c20-kind { display: inline-block; font-size: 12px; font-weight: 700; padding: 0 6px; border-radius: 3px; margin-right: 6px; background: var(--rf-wash2); }
.c20-kind.fact { background: #d6efdf; color: #14552f; } .c20-kind.hypothesis { background: #fff0bd; color: #5a4000; } .c20-kind.rejected { background: #f7d9d4; color: #7a1f14; } .c20-note small { display: block; color: var(--rf-muted); font-size: 12px; }
.c20-fl { display: flex; gap: 8px; padding: 3px 0; font-size: 12.5px; } .c20-fl code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c20-fl span { color: var(--rf-muted); }

/* the line */
.c20-main { grid-column: 2; grid-row: 3; min-width: 0; min-height: 0; display: flex; flex-direction: column; padding: 0 14px 12px; }
.c20-track { position: relative; flex: none; height: calc(232px - var(--dy)); display: grid; grid-template-columns: minmax(0, 1.5fr) repeat(6, minmax(0, 1fr)); }
.c20-rail, .c20-trail { position: absolute; left: 20%; right: -14px; top: calc(113px - var(--dy) / 2); height: 14px; background:
  linear-gradient(#2b4153, #2b4153) 0 2px / 100% 2px no-repeat, linear-gradient(#2b4153, #2b4153) 0 10px / 100% 2px no-repeat, repeating-linear-gradient(90deg, #78899a 0 5px, transparent 5px 15px) 0 0 / 100% 100%; }
.c20-depot { position: relative; margin: 3px 0 2px 0; padding: 8px 10px 6px 12px; overflow: hidden; min-height: 0; background: #fff; border: 2px solid var(--c20-ink); border-radius: 4px; display: flex; flex-direction: column; min-width: 0; z-index: 2; }
.c20-depot .dh { display: flex; align-items: baseline; gap: 8px; margin-bottom: 4px; } .c20-depot .dh b { font: 700 16px var(--c20-cond); } .c20-depot .dh span { margin-left: auto; font-size: 12.5px; color: var(--rf-muted); }
.c20-dl { display: grid; gap: 1px; } .c20-dl li { display: flex; align-items: center; gap: 7px; height: 17px; font-size: 13px; color: var(--rf-muted); position: relative; }
.c20-dl .n { flex: none; display: inline-grid; place-items: center; width: 19px; height: 19px; border-radius: 3px; background: var(--rf-wash2); color: var(--rf-muted); font: 700 12px var(--rf-font); font-style: normal; }
.c20-dl li.s-done { color: var(--rf-fg); } .c20-dl li.s-done .n { background: var(--c20-ink); color: #fff; } .c20-dl li.s-current { color: var(--rf-fg); font-weight: 700; } .c20-dl li.s-current .n { background: var(--c20-yel); color: var(--c20-ink2); }
.c20-dl li.s-stopped { color: var(--rf-bad); font-weight: 700; } .c20-dl li.s-stopped .n { background: var(--c20-red); color: #fff; } .c20-dl li.s-notreached .n { background: repeating-linear-gradient(135deg, #cdd7df 0 3px, #e6ecf0 3px 6px); }
.c20-dl em { font-style: normal; white-space: nowrap; font-size: 12px; font-weight: 700; } .c20-flag .ft { font-style: normal; } .c20-flag { margin-left: auto; display: inline-flex; align-items: center; gap: 3px; padding: 0 5px; height: 20px; border-radius: 3px; background: #fff0bd; color: #5a4000; font-size: 12px; font-weight: 700; border: 1px solid #d9b13c; }
.c20-flag:hover { background: #ffe28a; } .c20-flag.done { background: #dbe6ee; border-color: #8fa3b3; color: var(--c20-ink2); }
.c20-depot .df { display: block; width: 100%; text-align: left; margin-top: auto; padding-top: 5px; border-top: 1px solid var(--rf-line); font-size: 12px; line-height: 1.3; color: var(--rf-muted); } .c20-depot .df:hover span { color: var(--rf-fg); text-decoration: underline; text-underline-offset: 2px; } .c20-depot .df b { display: block; color: var(--rf-fg); } .c20-depot .df span { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }

.c20-gate { position: relative; display: flex; flex-direction: column; align-items: flex-start; justify-content: flex-start; min-width: 0; padding: 10px 4px 0 8px; text-align: left; transition: background .2s; }
.c20-gate:hover { background: rgba(255, 255, 255, .45); } .c20-gate.is-open { background: rgba(255, 255, 255, .8); box-shadow: inset 0 -4px 0 var(--c20-yel); }
.c20-gname { display: block; width: 100%; min-height: 36px; font: 700 15px/1.15 var(--c20-cond); color: var(--c20-ink2); overflow-wrap: break-word; hyphens: manual; }
.c20-gnum { position: absolute; left: 8px; top: 62px; width: 18px; height: 18px; border-radius: 3px; background: var(--c20-ink); color: #fff; font: 700 12px/18px var(--rf-font); text-align: center; font-style: normal; }
.c20-portal { position: absolute; left: 0; right: 0; top: 56px; height: calc(100px - var(--dy)); pointer-events: none; }
.c20-lintel { position: absolute; left: var(--ap); right: 6px; top: 0; height: 28px; z-index: 2; background: var(--c20-ink); border-radius: 5px 5px 2px 2px; display: grid; place-items: center; }
.c20-post { position: absolute; top: 26px; width: 6px; height: calc(74px - var(--dy)); background: var(--c20-ink); border-radius: 0 0 2px 2px; } .c20-post.l { left: var(--ap); } .c20-post.r { right: 6px; }
.c20-bar { position: absolute; left: calc(var(--ap) / 2 + 50% - 12px); top: 26px; width: 18px; height: calc(72px - var(--dy)); background: var(--c20-hz); border: 2px solid var(--c20-ink2); border-top: 0; border-radius: 0 0 3px 3px; transition: height .5s cubic-bezier(.3, .8, .2, 1), border-width .3s, opacity .3s; z-index: 1; }
.c20-gate[data-st="ok"] .c20-bar { height: 0; border-width: 0; } .c20-gate[data-st="no"] .c20-bar { opacity: .5; }
.c20-lamp { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; color: #fff; background: #5b6e7d; box-shadow: 0 0 0 2px #0f1a22; transition: background .3s, box-shadow .3s; }
/* Lamp language. Solid green is the only "verified". Hollow amber ring: something recorded, not finished. Hollow grey ring with a clock: waiting, not run yet. Hatched grey: not verified or not reached. Solid red with a dashed halo: failed or never finished. */
.c20-lamp[data-st="ok"] { background: var(--c20-grn); box-shadow: 0 0 0 2px #0f1a22, 0 0 10px 3px rgba(39, 174, 96, .55); }
.c20-lamp[data-st="part"] { background: #16232d; color: #ffb43a; border: 3px solid var(--c20-amb); }
.c20-lamp[data-st="wait"] { background: #16232d; color: #dbe6ee; border: 3px solid #9fb0be; }
.c20-lamp[data-st="stop"] { background: var(--c20-red); outline: 2px dashed #ff9d90; outline-offset: 2px; }
.c20-lamp[data-st="no"] { background: repeating-linear-gradient(135deg, #8798a6 0 3px, #566a79 3px 6px); } .c20-lamp.sm { width: 20px; height: 20px; }
.c20-gstat { position: absolute; left: 8px; right: 2px; top: calc(164px - var(--dy)); display: grid; gap: 1px; }
.c20-gstat .h, .c20-gstat .d { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; } .c20-gstat .h { font: 700 14px/1.2 var(--rf-font); } .c20-gstat .d { font-size: 12.5px; line-height: 1.3; color: var(--rf-muted); }
.c20-gate[data-st="ok"] .h { color: #14693a; } .c20-gate[data-st="part"] .h { color: #8a5200; } .c20-gate[data-st="wait"] .h { color: #3d4f5d; } .c20-gate[data-st="stop"] .h { color: #b02a1c; } .c20-gate[data-st="no"] .h { color: #3d4f5d; }
.c20-gate.is-flag { animation: c20-flash .5s ease-in-out 3; } @keyframes c20-flash { 50% { background: #ffe28a; box-shadow: inset 0 0 0 3px var(--c20-red); } }
.c20-marker { position: absolute; z-index: 6; width: 40px; height: 30px; left: 0; top: 0; pointer-events: none; transition: left .8s cubic-bezier(.45, .1, .2, 1); }
.c20-wagon { position: absolute; left: 0; right: 0; top: 0; height: 22px; background: var(--c20-yel); color: var(--c20-ink2); border: 2px solid var(--c20-ink2); border-radius: 4px; font: 700 13px/18px var(--c20-cond); text-align: center; transition: background .4s; }
.c20-marker[data-done="true"] .c20-wagon { background: var(--c20-grn); color: #fff; } .c20-wagon::after { content: ""; position: absolute; right: -2px; top: 4px; width: 5px; height: 8px; background: #fff; border: 1.5px solid var(--c20-ink2); border-radius: 0 2px 2px 0; }
.c20-wh { position: absolute; bottom: 0; width: 11px; height: 11px; border-radius: 50%; background: var(--c20-ink2); border: 2px solid #78899a; } .c20-wh.a { left: 5px; } .c20-wh.b { right: 5px; }

/* lower area: siding card and the evidence deck */
.c20-low { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 6fr); margin-top: 10px; }
.c20-lcol { min-width: 0; min-height: 0; padding-right: 12px; display: flex; }
.c20-old { position: relative; flex: 1; min-height: 0; overflow: hidden; display: flex; flex-direction: column; gap: 6px; padding: 10px 10px 10px 12px; background: #eef2f5; border: 2px dashed #6f8191; border-radius: 4px; text-align: left; }
.c20-old:hover { background: #fff; border-color: var(--c20-ink); } .c20-old[aria-expanded="true"] { background: #fff; border: 2px solid var(--c20-ink); box-shadow: inset 4px 0 0 var(--c20-yel); }
.c20-old::before { content: ""; position: absolute; left: 22px; top: -12px; height: 12px; border-left: 3px dotted #6f8191; }
.c20-old > * { flex: none; } .c20-osteps { display: none; } .c20-osteps > span { display: flex; align-items: center; gap: 7px; height: 18px; font-size: 13px; color: var(--rf-muted); } .c20-osteps > .s-done { color: var(--rf-fg); } .c20-osteps > .s-done .n { background: var(--c20-ink); color: #fff; } .c20-osteps > .s-stopped { color: var(--rf-bad); font-weight: 700; } .c20-osteps > .s-stopped .n { background: var(--c20-red); color: #fff; } .c20-osteps > .s-notreached .n { background: repeating-linear-gradient(135deg, #cdd7df 0 3px, #e6ecf0 3px 6px); } .c20-old .oh { display: flex; align-items: baseline; gap: 8px; } .c20-old .oh b { font: 700 16px var(--c20-cond); } .c20-old .oh em { white-space: nowrap; font-style: normal; font-size: 13px; font-weight: 700; color: var(--c20-ink); margin-left: auto; text-decoration: underline; text-underline-offset: 3px; }
.c20-old .ot { font-weight: 650; font-size: 13.5px; line-height: 1.3; } .c20-old .os { font-size: 12.5px; color: var(--rf-bad); font-weight: 600; line-height: 1.3; }
.c20-ticks { display: flex; gap: 3px; } .c20-ticks i { flex: 1; height: 8px; border-radius: 2px; background: repeating-linear-gradient(135deg, #cdd7df 0 3px, #e6ecf0 3px 6px); } .c20-ticks i.done { background: var(--c20-ink); } .c20-ticks i.stopped { background: var(--c20-red); }
.c20-old .og { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; font-size: 12.5px; color: var(--rf-muted); } .c20-old .og span { flex: 1 1 100%; } .c20-pip { width: 12px; height: 12px; border-radius: 50%; background: #5b6e7d; flex: none; }
.c20-pip[data-st="ok"] { background: var(--c20-grn); } .c20-pip[data-st="part"] { background: radial-gradient(circle closest-side, transparent 0 50%, #c97800 54%); } .c20-pip[data-st="wait"] { background: radial-gradient(circle closest-side, transparent 0 50%, #5b6e7d 54%); } .c20-pip[data-st="stop"] { background: var(--c20-red); }
.c20-pip[data-st="no"] { background: repeating-linear-gradient(135deg, #8798a6 0 2px, #566a79 2px 4px); } .c20-old .oc, .c20-old .of { font-size: 12.5px; line-height: 1.35; color: var(--rf-muted); } .c20-old .oc { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; } .c20-old .of code { color: var(--rf-fg); font-size: 12px; overflow-wrap: anywhere; }
.c20-old .ol { display: block; padding-top: 6px; border-top: 1px solid var(--rf-line); font-size: 12.5px; line-height: 1.3; color: var(--rf-muted); } .c20-old .ol time { display: block; font: 700 12px var(--rf-mono); color: var(--rf-bad); } .c20-old .ol span { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
.c20-old .octa { margin-top: auto; font-weight: 700; font-size: 13px; line-height: 1.25; color: var(--c20-ink); text-decoration: underline; text-underline-offset: 3px; }
.c20-deck { position: relative; min-width: 0; min-height: 0; display: flex; flex-direction: column; background: #fff; border: 2px solid var(--c20-ink); border-radius: 4px; }
.c20-notch { position: absolute; top: -9px; left: var(--nx, 50%); width: 16px; height: 16px; background: var(--c20-ink); transform: translateX(-50%) rotate(45deg); transition: left .3s cubic-bezier(.3, .8, .2, 1), opacity .2s; z-index: 0; } .c20-deck[data-mode="sheet"] .c20-notch, .c20-deck[data-mode="older"] .c20-notch { opacity: 0; }
.c20-dh { position: relative; z-index: 1; flex: none; display: flex; align-items: center; gap: 10px; min-height: 46px; padding: 6px 10px 6px 12px; background: var(--c20-ink); color: #fff; }
.c20-dh .dt { flex: none; font: 700 17px var(--c20-cond); white-space: nowrap; } .c20-dh .ds { font-size: 13px; line-height: 1.25; color: #cfdbe5; min-width: 0; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow-wrap: anywhere; } .c20-dh .sp { flex: 1; }
.c20-dh button.tab { flex: none; white-space: nowrap; padding: 5px 12px; border-radius: 3px; font: 700 14.5px var(--c20-cond); color: #cfdbe5; } .c20-dh button.tab[aria-selected="true"] { background: var(--c20-yel); color: var(--c20-ink2); } .c20-dh button.tab:not([aria-selected="true"]):hover { background: rgba(255, 255, 255, .14); }
.c20-dh button.ac { flex: none; display: inline-flex; align-items: center; gap: 6px; padding: 5px 10px; border-radius: 3px; background: rgba(255, 255, 255, .14); font-size: 13px; font-weight: 600; white-space: nowrap; } .c20-dh button.ac:hover, .c20-dh button.ic:hover { background: rgba(255, 255, 255, .26); }
.c20-dh button.ac.key { background: var(--c20-yel); color: var(--c20-ink2); } .c20-dh button.ac.key:hover { background: #ffd23d; } .c20-dh button.ic { width: 30px; height: 30px; display: inline-grid; place-items: center; border-radius: 3px; }
.c20-dh .c20-lamp { box-shadow: 0 0 0 2px #0b141b; }
.c20-db { flex: 1; min-height: 0; overflow: auto; padding: 8px 16px 14px; font-size: 13.5px; }
.c20-db p { margin: 0 0 6px; } .c20-db .mut { color: var(--rf-muted); } .c20-sheetnote { margin: 8px 0 0; font-size: 12.5px; color: var(--rf-muted); } .c20-lgd { display: flex; flex-wrap: wrap; gap: 4px 16px; } .c20-lgd span { display: inline-flex; align-items: center; gap: 6px; }
.c20-srow { display: grid; grid-template-columns: 24px minmax(0, 1fr) minmax(150px, 1.4fr) 16px; gap: 12px; align-items: center; width: 100%; padding: 8px 8px; border-bottom: 1px solid var(--rf-line); text-align: left; }
.c20-srow:hover { background: var(--rf-wash); } .c20-srow .sn b { display: block; font: 700 16px var(--c20-cond); } .c20-srow .sn span { display: block; font-size: 12.5px; color: var(--rf-muted); line-height: 1.35; } .c20-srow .ss b { display: block; font-size: 13.5px; } .c20-srow .ss span { font-size: 12.5px; color: var(--rf-muted); }
.c20-srow[data-st="ok"] .ss b { color: #14693a; } .c20-srow[data-st="part"] .ss b { color: #8a5200; } .c20-srow[data-st="wait"] .ss b { color: #3d4f5d; } .c20-srow[data-st="stop"] .ss b { color: #b02a1c; } .c20-srow[data-st="no"] .ss b { color: #3d4f5d; }
.c20-na { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 8px; margin-top: 6px; } .c20-naitem { padding: 5px 8px; border: 1px dashed #7b8c9a; border-radius: 3px; background: repeating-linear-gradient(135deg, #f4f7f9 0 5px, #e9eef2 5px 10px); font-size: 12.5px; line-height: 1.35; } .c20-naitem b { display: block; font-size: 13px; }
.c20-ev .rf-tests { gap: 0; } .c20-ev .rf-test { padding: 3px 0; } .c20-rule { margin: 0 0 8px; padding: 6px 10px; background: var(--rf-wash); border-left: 4px solid var(--c20-ink); font-size: 13px; line-height: 1.4; } .c20-ev h4:first-child { margin-top: 0; } .c20-pair { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 12px; margin-bottom: 12px; } .c20-trio { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 12px; } .c20-cols { display: grid; grid-template-columns: minmax(150px, 220px) minmax(0, 1fr); gap: 16px; align-items: start; }
.c20-card { border: 1px solid var(--rf-line); border-left: 6px solid var(--bc, var(--rf-line)); border-radius: 3px; padding: 9px 12px; background: #fff; min-width: 0; } .c20-card .k { display: block; font-size: 12.5px; color: var(--rf-muted); font-weight: 600; }
.c20-card .big { display: block; font: 700 22px/1.15 var(--c20-cond); margin: 2px 0 3px; } .c20-card p { margin: 0; font-size: 13px; line-height: 1.4; } .c20-card[data-st="ok"] { --bc: var(--c20-grn); } .c20-card[data-st="stop"] { --bc: var(--c20-red); } .c20-card[data-st="part"] { --bc: var(--c20-amb); } .c20-card[data-st="wait"] { --bc: #7b8c9a; } .c20-card[data-st="plain"] { --bc: var(--c20-ink); }
.c20-card[data-st="no"] { --bc: #8798a6; background: repeating-linear-gradient(135deg, #fff 0 8px, #f1f4f7 8px 16px); } .c20-card[data-st="na"] { --bc: #8798a6; border-style: dashed; border-left-style: solid; }
.c20-ask { padding: 10px 12px; margin-bottom: 12px; background: #fff0bd; border: 1px solid #d9b13c; border-radius: 3px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; } .c20-ask > span { flex: 1 1 100%; font-size: 13px; color: #5a4000; font-weight: 600; }
.c20-btn { display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 3px; border: 1.5px solid var(--c20-ink); background: #fff; font-size: 13px; font-weight: 650; } .c20-btn:hover { background: var(--c20-ink); color: #fff; } .c20-btn.rec { background: var(--c20-ink); color: #fff; } .c20-btn.rec:hover { background: #3a5469; }
.c20-fl2 { display: grid; gap: 3px; } .c20-fb { display: flex; align-items: center; gap: 6px; padding: 5px 8px; text-align: left; border-left: 4px solid transparent; font-size: 12.5px; border-radius: 2px; width: 100%; } .c20-fb:hover { background: var(--rf-wash); } .c20-fb[aria-pressed="true"] { background: var(--rf-wash2); border-left-color: var(--c20-yel); font-weight: 700; }
.c20-fb code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c20-fb .pl { font-size: 12px; color: var(--rf-muted); font-style: italic; } .c20-fb .a { color: var(--rf-ok); } .c20-fb .d { color: var(--rf-bad); }
.c20-askc { display: flex; align-items: center; gap: 12px; margin-top: 10px; padding: 7px 12px; background: #fff9e0; border: 1px solid #d9b13c; border-left: 6px solid var(--c20-yel); border-radius: 3px; } .c20-askc p { flex: 1; min-width: 0; margin: 0; font-size: 13px; line-height: 1.4; color: #4a3600; } .c20-askc p b { display: block; font: 700 15px var(--c20-cond); color: var(--c20-ink2); }
.c20-skn { margin: 8px 0 0; padding: 9px 12px; border: 1px solid var(--rf-line); border-radius: 3px; background: var(--rf-wash); display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 4px 10px; align-items: center; font-size: 13px; line-height: 1.4; } .c20-skn b { grid-column: 1 / -1; font: 700 15px var(--c20-cond); color: var(--c20-ink); } .c20-skn p { margin: 0; color: var(--rf-muted); } .c20-skn p.w { grid-column: 1 / -1; }
.c20-quote { margin: 8px 0; padding: 8px 12px; border-left: 5px solid var(--c20-yel); background: #fff9e0; font-size: 13.5px; line-height: 1.45; } .c20-ev .rf-diff { font-size: 12px; } .c20-ev .rf-dl code, .c20-ev .rf-sl code { white-space: pre-wrap; overflow: visible; text-overflow: clip; overflow-wrap: anywhere; } .c20-ev .rf-dl i, .c20-ev .rf-dl b, .c20-ev .rf-sl i { align-self: start; } .c20-ev .rf-hunk-why { align-items: flex-start; }
.c20-log { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 240px); gap: 18px; } .c20-log > div { min-width: 0; } .c20-db code { overflow-wrap: anywhere; } .c20-ev .rf-diff { max-width: 100%; } .c20-evl li span { min-width: 0; overflow-wrap: anywhere; } .c20-evl li { display: grid; grid-template-columns: 46px 52px minmax(0, 1fr); gap: 8px; padding: 5px 0; border-bottom: 1px solid var(--rf-line); font-size: 13px; line-height: 1.35; }
.c20-evl time { font: 600 12.5px var(--rf-mono); color: var(--rf-muted); } .c20-evl .st { font-size: 12px; color: var(--rf-muted); } .c20-evl li.last { background: #fff0bd; box-shadow: -8px 0 0 #fff0bd, 8px 0 0 #fff0bd; font-weight: 600; }
@container rf (max-width: 1250px) { .c20-log { grid-template-columns: minmax(0, 1fr); } .c20-pair { gap: 10px; margin-bottom: 8px; } .c20-trio { gap: 8px; margin-bottom: 8px; } .c20-trio .c20-card p { font-size: 12.5px; } .c20-card { padding: 6px 10px; } .c20-card .big { font-size: 19px; margin: 1px 0 2px; } .c20-card p { font-size: 12.5px; line-height: 1.35; } .c20-cols { grid-template-columns: 148px minmax(0, 1fr); gap: 10px; } .c20-fb { flex-wrap: wrap; } .c20-fb code { flex: 1 1 100%; white-space: normal; } .c20-fb code .dir { display: block; font-size: 12px; color: var(--rf-muted); font-weight: 400; } .c20-srow { grid-template-columns: 24px minmax(0, 1fr) minmax(130px, 1.3fr) 16px; gap: 8px; } .c20-runcell { flex-direction: column; align-items: flex-start; justify-content: center; gap: 1px; } .c20-run { max-width: 100%; } .c20-db { padding: 8px 12px 12px; } .c20-rule { margin-bottom: 8px; padding: 5px 9px; } .c20-ev .rf-test { padding: 2px 0; } .c20-ev h4 { margin: 10px 0 4px; } .c20-askc { margin-top: 8px; padding: 7px 10px; } }

/* terminal */
.c20-term { grid-column: 3; grid-row: 3; min-width: 0; min-height: 0; display: flex; flex-direction: column; background: #c5d0d9; border-left: 3px solid var(--c20-ink); --ls: 1; --lw: 150px; }
@container rf (max-width: 1250px) { .c20-term { --ls: .86; --lw: 146px; } }
.c20-thead { position: relative; flex: none; height: calc(232px - var(--dy)); } .c20-trail { left: 0; right: auto; width: calc(100% - 14px - var(--lw) - 14px - 22px); }
.c20-msign { position: absolute; left: 14px; width: calc(100% - 14px - var(--lw) - 24px); top: 10px; } .c20-msign b { display: block; font: 700 30px/1 var(--c20-cond); color: var(--c20-ink2); } .c20-msign code { display: block; margin-top: 4px; font-size: 13px; font-weight: 700; color: var(--c20-ink2); } .c20-msign span { display: block; margin-top: 1px; font-size: 12.5px; line-height: 1.3; color: var(--rf-muted); }
.c20-buf { position: absolute; left: calc(100% - 14px - var(--lw) - 14px - 22px); top: calc(93px - var(--dy) / 2); width: 18px; height: 54px; background: var(--c20-hz); border: 3px solid var(--c20-ink2); border-radius: 3px; }
.c20-pips { position: absolute; left: 14px; width: calc(100% - 14px - var(--lw) - 22px); top: calc(162px - var(--dy)); display: flex; align-items: center; } .c20-pips .c20-pip { width: 16px; height: 16px; border: 2px solid #0f1a22; flex: none; } .c20-pips .w { flex: 1; height: 3px; background: #5b6e7d; min-width: 2px; }
.c20-pipnote { position: absolute; left: 14px; width: calc(100% - 14px - var(--lw) - 22px); top: calc(188px - var(--dy)); font-size: 12.5px; line-height: 1.3; color: var(--rf-fg); } .c20-pipnote b { font-weight: 700; display: block; }
.c20-lvr { position: absolute; right: 12px; top: 8px; width: var(--lw); height: calc(218px - var(--dy)); }
.c20-acc { position: relative; display: block; width: 100%; overflow: hidden; padding: 12px 8px 7px 9px; text-align: left; background: #fff; border: 2px solid var(--c20-ink2); border-radius: 3px; }
.c20-acc::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 6px; background: var(--c20-hz); }
.c20-acc .al { display: block; font: 700 15px/1.15 var(--c20-cond); white-space: nowrap; color: var(--c20-ink2); }
.c20-acc .as { display: flex; align-items: flex-start; gap: 4px; margin-top: 3px; font: 700 12.5px/1.3 var(--rf-font); color: #5a4000; } .c20-acc .as svg { flex: none; margin-top: 1px; }
.c20-acc:hover { box-shadow: 0 0 0 3px var(--c20-yel); }
.c20-acc[data-st="free"] { background: #1b7d45; border-color: #0f4f2a; } .c20-acc[data-st="free"]::before { background: #54d68a; } .c20-acc[data-st="free"] .al, .c20-acc[data-st="free"] .as { color: #fff; }
.c20-acc[data-st="done"] { background: #d6efdf; border-color: #1b7d45; } .c20-acc[data-st="done"]::before { background: #1b7d45; } .c20-acc[data-st="done"] .as { color: #14552f; }
.c20-acc[data-st="void"] { background: #e3e9ee; border-style: dashed; border-color: #6f8191; } .c20-acc[data-st="void"]::before { background: #9aa8b3; } .c20-acc[data-st="void"] .as { color: #3d4f5d; }
.c20-leverwrap { position: absolute; right: 0; bottom: 0; width: calc(150px * var(--ls)); height: calc(124px * var(--ls)); } .c20-lever { transform: scale(var(--ls)); transform-origin: 0 0; }
.c20-nolever { display: none; margin-top: 6px; padding: 6px 8px; font-size: 12.5px; line-height: 1.4; border: 1px dashed #6f8191; background: repeating-linear-gradient(135deg, #cfd9e1 0 5px, #c5d0d9 5px 10px); color: var(--rf-fg); }
.c20-lvr[data-st="hidden"] .c20-nolever { display: block; } .c20-lvr[data-st="hidden"] .c20-leverwrap { display: none; }
.c20-tl { flex: 1; min-height: 0; overflow: auto; padding: 0 14px 6px 14px; display: flex; flex-direction: column; gap: 10px; }
.c20-dcard { background: #fff; border: 2px solid var(--c20-ink); border-radius: 4px; padding: 9px 12px 10px; flex: none; }
.c20-dtag { display: inline-block; white-space: nowrap; padding: 1px 8px; border-radius: 3px; font: 700 13px var(--c20-cond); background: var(--c20-ink); color: #fff; } .c20-dtag.soft { background: #fff0bd; color: #5a4000; border: 1px solid #d9b13c; padding: 0 7px; } .c20-dtag.ok { background: #dbe6ee; color: var(--c20-ink2); border: 1px solid #8fa3b3; padding: 0 7px; }
.c20-q { margin: 6px 0 3px; font: 700 16.5px/1.27 var(--rf-font); } .c20-why { margin: 0 0 7px; font-size: 12.5px; line-height: 1.4; color: var(--rf-muted); }
.c20-dopts { display: grid; gap: 5px; margin-bottom: 8px; } .c20-opt { display: block; padding: 6px 10px; border: 1.5px solid var(--rf-line); border-radius: 3px; background: #fff; } .c20-opt:hover { border-color: var(--c20-ink); background: var(--rf-wash); }
.c20-opt b { font-size: 14px; white-space: nowrap; } .c20-opt em { font-style: normal; font-size: 12px; font-weight: 700; color: #14693a; margin-left: 8px; white-space: nowrap; } .c20-opt span { display: block; font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; } .c20-opt.on { background: var(--c20-ink); border-color: var(--c20-ink); color: #fff; } .c20-opt.on span, .c20-opt.on em { color: #dbe6ee; }
.c20-wlink { float: right; margin: 2px 0 0; padding: 0; font-size: 12.5px; font-weight: 700; color: var(--c20-ink); text-decoration: underline; text-underline-offset: 3px; } .c20-wlink:hover { color: #0b5fd1; }
.c20-ans { margin: 0 0 8px; font-size: 12.5px; line-height: 1.4; color: var(--rf-muted); }
.c20-dec[data-mode="ready"] .c20-dopts { display: none; }
.c20-lever { position: relative; flex: none; width: 150px; height: 124px; --a: -45deg; } .c20-quad { position: absolute; inset: 0; }
.c20-arm { position: absolute; left: 70.5px; top: 26px; width: 9px; height: 80px; transform-origin: 50% 100%; transform: rotate(var(--a)); background: linear-gradient(90deg, #4a6479, #243746 55%, #16232d); border-radius: 4px 4px 0 0; transition: transform .4s cubic-bezier(.3, 1.5, .5, 1); }
.c20-lever.is-drag .c20-arm { transition: none; } .c20-lever.is-bump { animation: c20-bump .18s linear 2; } @keyframes c20-bump { 25% { translate: -2px 0; } 75% { translate: 2px 0; } }
.c20-knob { position: absolute; left: 50%; top: -14px; width: 28px; height: 28px; margin-left: -14px; border-radius: 50%; background: var(--c20-yel); border: 3px solid var(--c20-ink2); cursor: grab; box-shadow: 0 2px 0 rgba(22, 35, 45, .35); touch-action: none; }
.c20-knob::after { content: ""; position: absolute; inset: 6px; border-radius: 50%; border: 2px solid var(--c20-ink2); opacity: .55; } .c20-lever.is-drag .c20-knob { cursor: grabbing; } .c20-knob:hover { background: #ffd23d; }
.c20-lever[data-st="free"] .c20-knob, .c20-lever[data-st="done"] .c20-knob { background: var(--c20-grn); } .c20-lever[data-st="void"] .c20-knob { background: #9aa8b3; cursor: default; }
.c20-lever[data-st="done"] .c20-knob, .c20-lever[data-st="void"] .c20-knob { cursor: default; } .c20-lockic { position: absolute; left: 66px; top: 96px; color: var(--c20-yel); display: none; } .c20-lever[data-st="locked"] .c20-lockic { display: block; }
.c20-qt { font: 700 14px var(--rf-font); fill: #3a4a57; }
.c20-lside { min-width: 0; display: grid; gap: 6px; align-content: start; } .c20-lc { margin: 0; font-size: 12.5px; line-height: 1.4; color: var(--rf-muted); } .c20-lc b { color: var(--rf-fg); display: block; font-family: var(--c20-cond); font-size: 15px; }
.c20-lc .lk { font-weight: 700; color: var(--rf-fg); text-decoration: underline; text-underline-offset: 3px; } .c20-lc .lk:hover { color: #0b5fd1; } .c20-side { display: block; padding: 5px 9px; border: 1.5px solid var(--rf-line); border-radius: 3px; width: 100%; text-align: left; }
.c20-side:hover { border-color: var(--c20-ink); background: var(--rf-wash); } .c20-side b { font-size: 13.5px; } .c20-side span { display: block; font-size: 12px; color: var(--rf-muted); line-height: 1.3; } .c20-side.on { background: var(--c20-ink); color: #fff; } .c20-side.on span { color: #dbe6ee; }
.c20-queue { flex: none; } .c20-qh { display: flex; align-items: center; gap: 6px; width: 100%; text-align: left; font: 700 15px var(--c20-cond); color: var(--c20-ink); margin: 2px 0 4px; padding: 2px 0; } .c20-qh:hover { text-decoration: underline; text-underline-offset: 3px; } .c20-qh span { flex: 1; } .c20-qi { background: #eef2f5; border: 1px solid #a9b8c5; border-radius: 3px; margin-bottom: 5px; }
.c20-qb { display: flex; align-items: center; gap: 8px; width: 100%; padding: 6px 8px; text-align: left; font-size: 12.5px; line-height: 1.3; } .c20-qb:hover { background: #fff; } .c20-qb .tag { flex: none; font: 700 12px var(--c20-cond); padding: 0 6px; background: #6f8191; color: #fff; border-radius: 2px; }
.c20-qb .qt { flex: 1; min-width: 0; display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; } .c20-qb[aria-expanded="true"] .qt { display: block; font-weight: 650; } .c20-qb[aria-expanded="true"] { align-items: flex-start; } .c20-qb.ans .tag { background: var(--c20-ink); } .c20-qo { padding: 2px 8px 8px; font-size: 12.5px; color: var(--rf-muted); } .c20-qo .c20-btn { margin: 6px 6px 0 0; padding: 3px 9px; font-size: 12.5px; }
@container rf (min-height: 781px) { .c20-osteps { display: grid; } .c20-old .c20-ticks { display: none; } }
@container rf (max-height: 780px) { .c20-old .of, .c20-old .oc, .c20-lc .x { display: none; } .c20-tfoot { height: 42px; } .c20-side { padding: 4px 9px; } .c20-opt { padding: 4px 10px; } .c20-q { font-size: 16px; margin: 5px 0 6px; } .c20-dl li { height: 16px; } .c20-dl .n { width: 16px; height: 16px; font-size: 12px; } .c20-depot { padding: 5px 8px 3px 10px; } .c20-depot .dh { margin-bottom: 1px; } .c20-depot .df { padding-top: 3px; } .c20-dcard { padding: 8px 11px 9px; } .c20-dopts { margin-bottom: 6px; } }

/* chat dock */
.c20-tfoot { flex: none; height: 46px; display: flex; justify-content: flex-end; align-items: center; padding: 0 14px; }
.c20-pill { display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border-radius: 3px; background: var(--c20-ink2); color: #fff; font-size: 13px; font-weight: 650; border: 2px solid var(--c20-yel); } .c20-pill:hover { background: #2a4153; }
.c20-pill i { font-style: normal; font-size: 12px; padding: 0 6px; border-radius: 9px; background: var(--c20-yel); color: var(--c20-ink2); font-weight: 700; }
.c20-chat { position: absolute; right: calc(var(--tw) + 14px); bottom: 14px; z-index: 30; width: 360px; height: 360px; display: flex; flex-direction: column; background: #fff; border: 2px solid var(--c20-ink); border-radius: 4px; box-shadow: 0 14px 36px rgba(22, 35, 45, .35); transition: opacity .2s, transform .2s, visibility 0s; }
@container rf (max-width: 1250px) { .c20-chat { width: 320px; height: 300px; } }
.c20-chat[data-open="false"] { opacity: 0; transform: translateY(10px); visibility: hidden; transition: opacity .2s, transform .2s, visibility 0s .2s; }
.c20-chat .ch { display: flex; align-items: center; gap: 8px; padding: 8px 10px 8px 12px; background: var(--c20-ink); color: #fff; } .c20-chat .ch b { font: 700 16px var(--c20-cond); } .c20-chat .ch span { flex: 1; font-size: 12.5px; color: #cfdbe5; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c20-chat .ch button { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 3px; } .c20-chat .ch button:hover { background: rgba(255, 255, 255, .22); } .c20-chat .cb { flex: 1; min-height: 0; overflow: auto; padding: 10px 12px; } .c20-chat .rf-chatform { padding: 8px 10px 10px; border-top: 1px solid var(--rf-line); }
.c20-chat .rf-sendbtn { border-radius: 3px; } .c20-chat .rf-chatform input { border-radius: 3px; } .c20-chat .rf-msg p { border-radius: 4px; }
/* shared kernel bits sized up to the 12px body floor, inside this concept only */
.rf-root .rf-skill-mono, .rf-root .rf-diff-status, .rf-root .rf-diff-partial, .rf-root .rf-msg-w, .rf-root .rf-tag, .rf-root .rf-opt-l em, .rf-root .rf-model-row em { font-size: 12px; } .c20-db code, .c20-old code { font-size: 12px; }
/* narrow overrides: these come last so they beat the base rules above */
@container rf (max-width: 1250px) { .c20-top { gap: 12px; } .c20-evb .rw { display: none; } .c20-evb .rn { display: inline; } .c20-gname { font-size: 13px; letter-spacing: -.02em; } .c20-gate { padding: 10px 0 0 6px; } .c20-gnum, .c20-gstat { left: 6px; } .c20-dh button.ac .al { display: none; } .c20-dh button.ac { padding: 5px 8px; } }
@media (prefers-reduced-motion: reduce) { .c20-gate.is-flag, .c20-lever.is-bump { animation: none; } .c20-marker, .c20-arm, .c20-bar { transition: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store || RF.store;
    var GATES = [
      { id: 'checks', name: 'Checks', rule: 'Every project check passes on the candidate, and nothing that passed on main now fails.' },
      { id: 'proof', name: 'Proof of fix', rule: 'The new test fails on main and passes on the candidate. Both halves are recorded.' },
      { id: 'review', name: 'Independent review', rule: 'A different model from the writer reviews the change and finds nothing blocking.' },
      { id: 'scope', name: 'Scope', rule: 'Only the files the plan named have changed, all inside the project scope.' },
      { id: 'safety', name: 'Safety', rule: 'No email, live-data write or network action beyond the model calls.' },
      { id: 'main', name: 'Main unchanged', rule: 'Main is still at the commit this run started from, so accepting cannot overwrite newer work.' }
    ];
    var LAMP_IC = { ok: 'check', wait: 'clock', stop: 'x', no: 'minus' };
    var DOTS = '<svg class="rf-ic" width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="5" cy="12" r="2.3"/><circle cx="12" cy="12" r="2.3"/><circle cx="19" cy="12" r="2.3"/></svg>';   /* recorded so far, not finished */
    var MINA = -45, MAXA = 45, LOCKA = -33;
    var sel = null, selAuto = true, deckTab = 'sheet', scopeFile = '', drawerOpen = false, chatOpen = false, chatAbout = '', queueOpen = '', queueUser = null, qShown = true, wasShort = false, focusReturn = null, notchPlaced = false, whyOpen = false, lastScenario = '';
    var leverA = MINA, dragging = false, bumping = false, justDragged = false, placed = false, lastKey = '';

    root.innerHTML = '<div class="c20-app">' +
      '<header class="c20-top"></header><div class="c20-skills"></div>' +
      '<button type="button" class="c20-brief" data-c20="drawer" aria-expanded="false" aria-controls="c20-drawer" aria-keyshortcuts="B" aria-label="Project brief" title="Open the project brief (B)">' + icon('project', 20) + '<span class="go">' + icon('chevron-right', 16) + '</span><span class="vl">Project brief</span><kbd aria-hidden="true">B</kbd><span class="vs"></span></button>' +
      '<main class="c20-main"><div class="c20-track"><div class="c20-rail"></div><section class="c20-depot" aria-label="Active run"></section>' + GATES.map(function (g, i) {
        return '<button type="button" class="c20-gate" data-c20="gate" data-id="' + g.id + '" data-st="wait" aria-expanded="false"><i class="c20-gnum">' + (i + 1) + '</i><span class="c20-gname">' + esc(g.name) + '</span>' +
          '<span class="c20-portal"><span class="c20-lintel"><span class="c20-lamp" data-st="wait"></span></span><span class="c20-post l"></span><span class="c20-post r"></span><span class="c20-bar"></span></span><span class="c20-gstat"><b class="h"></b><span class="d"></span></span></button>';
      }).join('') + '</div>' +
      '<div class="c20-low"><div class="c20-lcol"><button type="button" class="c20-old" data-c20="older" aria-expanded="false"></button></div>' +
      '<section class="c20-deck" data-mode="sheet"><i class="c20-notch"></i><div class="c20-dh"></div><div class="c20-db"></div><button type="button" class="c20-more" data-c20="more" data-for="deck" hidden>' + icon('chevron-down', 14) + 'More below. Scroll, or press here.</button></section></div></main>' +
      '<aside class="c20-term"><div class="c20-thead"><div class="c20-msign"></div><div class="c20-trail"></div><i class="c20-buf"></i><div class="c20-pips"></div><div class="c20-pipnote"></div>' +
      '<div class="c20-lvr"><button type="button" class="c20-acc" data-c20="accept" data-rf="accept" data-st="locked"><span class="al">Accept into main</span><span class="as"></span></button><div class="c20-nolever">Lever withdrawn: the run stopped before it finished, so there is nothing to accept yet.</div><div class="c20-leverwrap"><div class="c20-lever" data-st="locked"><svg class="c20-quad" viewBox="0 0 150 124" width="150" height="124" aria-hidden="true"><defs><pattern id="c20-hz" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="8" fill="#ffc400"/><rect x="4" width="4" height="8" fill="#16232d"/></pattern></defs>' +
      '<path d="M18.4 49.4 A80 80 0 0 1 131.6 49.4" fill="none" stroke="#9fb0be" stroke-width="12" stroke-linecap="round"/><path class="q-lock" d="M31.4 38.9 A80 80 0 0 1 131.6 49.4" fill="none" stroke="url(#c20-hz)" stroke-width="12" stroke-linecap="round"/>' +
      '<circle cx="75" cy="106" r="13" fill="#243746"/><circle cx="75" cy="106" r="4.5" fill="#ffc400"/><text class="c20-qt" x="1" y="121">Hold</text><text class="c20-qt" x="149" y="121" text-anchor="end">Accept</text></svg>' +
      '<div class="c20-arm"><button type="button" class="c20-knob" tabindex="-1" aria-hidden="true" title="Accept lever. The labelled Accept into main button does the same."></button></div></div></div></div></div>' +
      '<div class="c20-tl"><div class="c20-dcard"><div class="c20-dec" data-rf="decision" data-mode="run"><div class="c20-dq"></div><div class="c20-dopts" data-grp="dopts"></div><div class="c20-lside" data-grp="lside"></div></div></div><div class="c20-queue"></div></div><button type="button" class="c20-more" data-c20="more" data-for="term" hidden>' + icon('chevron-down', 14) + 'More below. Scroll, or press here.</button><div class="c20-tfoot"><button type="button" class="c20-pill" data-c20="chat" aria-expanded="false" aria-controls="c20-chat">' + icon('chat', 15) + 'Chat<i></i></button></div></aside>' +
      '<div class="c20-marker" data-done="false" aria-hidden="true"><span class="c20-wagon">#42</span><i class="c20-wh a"></i><i class="c20-wh b"></i></div>' +
      '<aside class="c20-drawer" id="c20-drawer" data-open="false" aria-label="Project brief"><div class="dh"><b>Project brief</b><span></span><button type="button" data-c20="drawer" aria-label="Close the project brief (Esc)" title="Close (Esc)">' + icon('x', 15) + '</button></div><div class="db"></div><button type="button" class="c20-more" data-c20="more" data-for="drawer" hidden>' + icon('chevron-down', 14) + 'More below</button></aside>' +
      '' +
      '<section class="c20-chat" id="c20-chat" data-open="false" aria-label="Chat"><div class="ch"><b>Chat</b><span></span><button type="button" data-c20="chat" aria-label="Close chat">' + icon('x', 14) + '</button></div><div class="cb"></div>' + ui.chatForm('Ask RockFlow about this run') + '</section>' +
      '</div>';

    var $ = function (s) { return root.querySelector(s); };
    var top = $('.c20-top'), skillsEl = $('.c20-skills'), depot = $('.c20-depot'), trackEl = $('.c20-track'), deck = $('.c20-deck'), dh = $('.c20-dh'), db = $('.c20-db'), old = $('.c20-old');
    var gateEls = [].slice.call(root.querySelectorAll('.c20-gate')), marker = $('.c20-marker'), thead = $('.c20-thead'), term = $('.c20-term');
    var decEl = $('.c20-dec'), dq = $('.c20-dq'), dopts = $('.c20-dopts'), leverEl = $('.c20-lever'), lvr = $('.c20-lvr'), accBtn = $('.c20-acc'), tl = $('.c20-tl'), bufEl = $('.c20-buf'), lside = $('.c20-lside'), knob = $('.c20-knob'), qlock = $('.q-lock'), queueEl = $('.c20-queue');
    var drawer = $('.c20-drawer'), drawerDb = $('.c20-drawer .db'), railEl = $('.c20-rail'), cueBtns = [].slice.call(root.querySelectorAll('.c20-more')), chatEl = $('.c20-chat'), chatBody = $('.c20-chat .cb'), briefBtn = $('.c20-brief'), pill = $('.c20-pill');

    function setHtml(el, html) { if (el.__h === html) return false; el.__h = html; el.innerHTML = html; return true; }
    function setText(el, t) { if (el.textContent !== t) el.textContent = t; }

    /* ---------- derived: the six gates for the current scenario ---------- */
    function info(v) {
      var sc = v.scenario, e = v.evidence, ready = sc === 'ready', run = sc === 'running', files = v.diff.totals.files, acc = isAccepted(v), base = v.project.baseCommit, rv = v.models.reviewer.name;
      /* Only gates whose evidence is really in are 'ok' (green). 'part' = some of it is recorded, not all. 'wait' = not run yet.
         'no' = not verified or not reached. 'stop' = failed or never finished. A run that stopped at step 5 never verified scope, safety or main, so those read 'no'. */
      return [
        { st: ready ? 'ok' : (run ? 'wait' : 'stop'), head: ready ? e.checks.candidate.passed + ' of ' + e.checks.candidate.total + ' pass' : (run ? 'Not run yet' : 'Never finished'),
          det: ready ? 'Main: ' + e.checks.base.passed + ' of ' + e.checks.base.total : (run ? 'Starts at step 5' : 'No result recorded'),
          block: run ? 'Checks have not run yet. They start at step 5.' : 'Checks never finished. The run stopped at step 5.' },
        { st: ready ? 'ok' : 'part', head: ready ? 'Proven' : 'Half recorded', det: ready ? 'Fails on main, passes here' : (run ? 'After: not recorded yet' : 'After: not recorded'), block: 'Proof of fix is only half recorded. The after run is missing.' },
        { st: ready ? 'ok' : (run ? 'wait' : 'no'), head: ready ? 'Passed' : (run ? 'Not started' : 'Not reached'), det: ready ? '1 caveat to read' : (run ? rv + ', at step 6' : 'Stopped at step 5'),
          block: run ? 'Independent review has not started.' : 'Independent review was not reached.' },
        { st: ready ? 'ok' : (run ? 'part' : 'no'), head: ready ? files + ' of 6 files' : (run ? files + ' of 6 files' : 'Not verified'), det: ready ? 'All inside the plan' : (run ? 'In the plan so far' : files + ' files written'),
          block: run ? 'Scope is still filling in: ' + files + ' of 6 files are written.' : 'Scope was not verified. The files are written, but the run stopped before anything checked them.' },
        { st: ready ? 'ok' : (run ? 'part' : 'no'), head: ready ? 'Clean' : (run ? 'Clean so far' : 'Not verified'), det: ready ? '0 network calls' : (run ? 'No network calls yet' : 'No calls recorded'),
          block: run ? 'Safety is only checked so far. The run is still writing.' : 'Safety was not verified. No calls were recorded, but the run stopped before its checks and review.' },
        { st: ready ? 'ok' : (run ? 'part' : 'no'), head: acc ? 'Accepted, simulated' : (ready ? 'Unchanged' : (run ? 'Unchanged so far' : 'Not rechecked')), det: acc ? 'Now ' + v.run.commit : (ready ? 'Still ' + base : (run ? 'Rechecked at accept' : 'Base was ' + base)),
          block: run ? 'Main is only unchanged so far. It is checked again at accept.' : 'Main has not been rechecked since the run stopped. It is checked again at accept.' }
      ];
    }
    function firstClosed(inf) { for (var i = 0; i < inf.length; i++) if (inf[i].st !== 'ok') return i; return -1; }
    function passedPrefix(inf) { var n = 0; while (n < inf.length && inf[n].st === 'ok') n++; return n; }
    function isAccepted(v) { return v.scenario === 'ready' && v.decision.answered === 'accept'; }
    function leverState(v, inf) {
      if (v.scenario === 'interrupted') return 'hidden';
      if (firstClosed(inf) >= 0) return 'locked';
      var d = v.decision; if (d.answered === 'accept') return 'done'; if (d.answered) return 'void'; return 'free';
    }
    function lampIc(st) { return st === 'part' ? DOTS : (LAMP_IC[st] ? icon(LAMP_IC[st], 13) : ''); }
    function lamp(st, sm) { return '<span class="c20-lamp' + (sm ? ' sm' : '') + '" data-st="' + st + '">' + lampIc(st) + '</span>'; }

    /* ---------- top bar, skills ---------- */
    function renderTop(v) {
      var r = v.run, stopped = r.step.state === 'stopped';
      setHtml(top, '<div class="c20-brand"><b>RockFlow</b><span>' + esc(v.project.name) + '</span></div><div class="c20-runcell"><div class="c20-run" title="' + esc(r.num + ' ' + r.title) + '"><em>' + esc(r.num) + '</em>' + esc(r.title) + '</div><span class="c20-stepx" data-rf="step">' + (stopped ? 'Stopped at step ' : 'Step ') + r.stepNo + ' of 7 · ' + esc(r.step.short) + '</span></div>' + ui.statusChip(v) +
        '<span class="c20-clock" data-rf="elapsed"></span><button type="button" class="c20-evb" data-c20="evidence" data-rf-open="evidence" title="Jump to the gate that needs your eyes">' + icon('evidence', 15) + '<span class="rw">Open evidence</span><span class="rn">Evidence</span></button>' + '<button type="button" class="rf-model c20-mod" data-rf="model" data-act="model-info" aria-haspopup="dialog" title="Models for this run. Press to see them."><span class="rf-model-n">' + esc(v.models.active.name) + '</span><span class="rf-model-r">writes</span><i class="sep"></i><span class="rf-model-n">' + esc(v.models.reviewer.name) + '</span><span class="rf-model-r">reviews</span></button>');
      setText(top.querySelector('.c20-clock'), r.elapsedText);
      if (setHtml(skillsEl, '<span class="lab">Skills</span><div class="c20-sk">' + ui.skillChips(v, 'applied') + '</div><i class="c20-div"></i><span class="lab">Available</span><div class="c20-sk avail">' + ui.skillChips(v, 'available') + '</div>')) {
        v.skills.forEach(function (s) { var b = skillsEl.querySelector('[data-skill="' + s.id + '"]'); if (b) b.title = s.name + ': ' + (s.applied ? 'applied to this run. ' : (s.queued ? 'queued for the next run. ' : 'available, not applied. ')) + s.short; });
      }
    }

    /* ---------- the line ---------- */
    function renderLine(v, inf) {
      var r = v.run, flagged = v.scenario === 'running';
      setHtml(depot, '<div class="dh"><b>Workshop</b><span><i class="rw">Run </i>' + esc(r.num) + '</span></div><ol class="c20-dl" data-rf="steps">' + v.steps.map(function (s) {
        var tag = s.state === 'current' ? '<em>now</em>' : (s.state === 'stopped' ? '<em>stopped</em>' : '');
        var flag = flagged && s.n === 4 ? '<button type="button" class="c20-flag' + (v.decision.answered ? ' done' : '') + '" data-c20="jump" aria-label="A question is waiting for you at this step. Jump to it.">' + icon(v.decision.answered ? 'check' : 'decision', 12) + '<i class="ft">' + (v.decision.answered ? 'Set' : 'Ask') + '</i></button>' : '';
        return '<li class="s-' + s.state + '" data-step="' + s.n + '"><i class="n">' + s.n + '</i><span>' + esc(s.short) + '</span>' + tag + flag + '</li>';
      }).join('') + '</ol><button type="button" class="df" data-c20="log" title="' + esc('Last recorded ' + r.lastRecorded.at + '. ' + r.lastRecorded.text + ' Press to read the whole run log.') + '"><b>Last recorded ' + esc(r.lastRecorded.at) + '</b><span>' + esc(r.lastRecorded.text) + '</span></button>');
      gateEls.forEach(function (el, i) {
        var s = inf[i], g = GATES[i];
        el.setAttribute('data-st', s.st); el.classList.toggle('is-open', sel === g.id); el.setAttribute('aria-expanded', String(sel === g.id));
        el.setAttribute('aria-label', 'Gate ' + (i + 1) + ', ' + g.name + ': ' + s.head + '. ' + s.det + '. Opens its evidence.');
        var lp = el.querySelector('.c20-lamp'); lp.setAttribute('data-st', s.st); var ih = lampIc(s.st); if (lp.__h !== ih) { lp.__h = ih; lp.innerHTML = ih; }
        setText(el.querySelector('.h'), s.head); setText(el.querySelector('.d'), s.det); el.querySelector('.c20-gstat').title = s.head + '. ' + s.det;
      });
      var o = v.older;
      setHtml(old, '<span class="oh"><b>Siding</b><em>Inspect ' + icon('chevron-right', 13) + '</em></span><span class="ot">Run ' + esc(o.num) + ': ' + esc(o.title) + '</span><span class="os">' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ' of 7</span>' +
        '<span class="c20-ticks" aria-hidden="true">' + o.steps.map(function (s) { return '<i class="' + (s.state === 'done' ? 'done' : (s.state === 'stopped' ? 'stopped' : '')) + '"></i>'; }).join('') + '</span>' +
        '<span class="c20-dl c20-osteps" role="list" aria-label="Steps of run ' + esc(o.num) + '">' + o.steps.map(function (s) { return '<span role="listitem" class="s-' + s.state + '"><i class="n">' + s.n + '</i><span>' + esc(s.short) + '</span>' + (s.state === 'stopped' ? '<em>stopped</em>' : '') + '</span>'; }).join('') + '</span>' +
        '<span class="og">' + GATES.map(function () { return '<i class="c20-pip" data-st="no"></i>'; }).join('') + '<span>No gate reached</span></span><span class="oc">' + esc(o.cause) + '</span>' +
        '<span class="of"><code>' + esc(o.diff.path) + '</code> holds half a change: +' + o.diff.add + ' −' + o.diff.del + '. ' + esc(o.elapsedText) + ' elapsed, ' + esc(o.model.name) + '.</span>' +
        '<span class="ol"><time>' + RF.fmt.clock(o.events[o.events.length - 1].t * 1000) + ' last recorded</time><span>' + esc(o.events[o.events.length - 1].text) + '</span></span>' +
        '<span class="octa">Open all ' + o.events.length + ' recorded events</span>');
      old.setAttribute('aria-expanded', String(sel === 'older'));
      setText(briefBtn.querySelector('.vs'), v.project.name + ' · main ' + v.project.baseCommit);
    }

    /* ---------- the deck ---------- */
    function sheetHtml(v, inf) {
      var na = v.metrics.filter(function (m) { return !m.available; });
      var lg = [['ok', 'Verified (the only green)'], ['part', 'Half recorded'], ['wait', 'Not run yet'], ['no', 'Not verified or not reached'], ['stop', 'Failed or never finished']];
      return '<div>' + GATES.map(function (g, i) {
        var s = inf[i];
        return '<button type="button" class="c20-srow" data-c20="gate" data-id="' + g.id + '" data-st="' + s.st + '">' + lamp(s.st, true) + '<span class="sn"><b>' + (i + 1) + '. ' + esc(g.name) + '</b></span><span class="ss"><b>' + esc(s.head) + '</b><span>' + esc(s.det) + '</span></span>' + icon('chevron-right', 16) + '</button>';
      }).join('') + '</div><p class="c20-sheetnote c20-lgd">' + lg.map(function (x) { return '<span><i class="c20-pip" data-st="' + x[0] + '"></i>' + x[1] + '</span>'; }).join('') + '</p><p class="c20-sheetnote">Accept into main needs all six lamps green. Click a row for its evidence. Keys: 1 to 6 open a gate, left and right arrows step, D goes to the decision, B opens the brief, Esc goes back.</p>' +
        '<h4 style="margin:10px 0 4px;font:700 15px var(--c20-cond)">Not reported by this runner</h4><div class="c20-na">' + na.map(function (m) { return '<div class="c20-naitem"><b>' + esc(m.label) + ': n/a</b>' + esc(m.reason) + '</div>'; }).join('') + '</div>';
    }
    function logHtml(v) {
      var ev = v.run.events.slice().reverse();
      return '<div class="c20-log"><div><ul class="c20-evl">' + ev.map(function (e, i) { return '<li' + (i === 0 ? ' class="last"' : '') + '><time>' + esc(e.at) + '</time><span class="st">step ' + e.step + '</span><span>' + esc(e.text) + (i === 0 ? ' (last recorded)' : '') + '</span></li>'; }).join('') + '</ul></div>' +
        '<div><h4 style="margin:0 0 4px;font:700 15px var(--c20-cond)">Readouts</h4>' + ui.metrics(v) + '</div></div>';
    }
    function fileName(p) { var k = p.lastIndexOf('/'); return '<span class="dir">' + esc(p.slice(0, k + 1)) + '</span><b>' + esc(p.slice(k + 1)) + '</b>'; }
    function pairCard(label, st, big, text) { return '<div class="c20-card" data-st="' + st + '"><span class="k">' + esc(label) + '</span><b class="big">' + esc(big) + '</b><p>' + esc(text) + '</p></div>'; }
    function askCard(g) { return '<div class="c20-askc"><p><b>Something unclear about ' + esc(g.name) + '?</b>Ask RockFlow with this gate named. The reply is simulated.</p><button type="button" class="c20-btn" data-c20="ask">' + icon('chat', 14) + 'Ask at this gate</button></div>'; }
    function skillNote(v, ids, title) {
      var list = ids.map(function (id) { return v.skills.filter(function (x) { return x.id === id; })[0]; }).filter(Boolean);
      return list.length ? '<div class="c20-skn"><b>' + esc(title) + '</b>' + list.map(function (sk) { return ui.skillChip(sk) + '<p>' + esc(sk.did) + '</p>'; }).join('') + '</div>' : '';
    }
    function gateBody(v, inf, id) {
      var e = v.evidence, sc = v.scenario, ready = sc === 'ready', run = sc === 'running', i = GATES.map(function (g) { return g.id; }).indexOf(id), s = inf[i];
      if (id === 'checks') {
        var c = e.checks.candidate;
        var ask = sc === 'interrupted' && !v.decision.answered ? '<div class="c20-ask" data-grp="ask"><span>The run stopped here. ' + esc(v.decision.question) + '</span>' + v.decision.options.map(function (o) { return '<button type="button" class="c20-btn' + (o.recommended ? ' rec' : '') + '" data-act="answer" data-decision="' + esc(v.decision.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>' : '';
        return ask + '<div class="c20-pair">' + pairCard('On main', 'ok', e.checks.base.passed + ' of ' + e.checks.base.total + ' pass', 'The baseline before any change.') +
          pairCard('On the candidate', s.st, ready ? c.passed + ' of ' + c.total + ' pass' : s.head, ready ? 'Nothing that passed on main now fails.' : c.label) + '</div>' +
          '<h4>The 8 checks that matter for this change</h4>' + ui.testRows(v) + '<p class="mut" style="margin-top:8px">' + c.total + ' checks run in full. Check time: ' + (ready ? '92 s' : 'n/a, ' + (run ? 'the checks have not run yet.' : 'the checks never finished.')) + '</p>';
      }
      if (id === 'proof') {
        var p = e.proof, b = e.behavior;
        return '<p><code>' + esc(p.test) + '</code></p><div class="c20-pair">' + pairCard('On main', 'stop', 'Fails', p.before.detail) +
          (p.after.recorded ? pairCard('On the candidate', 'ok', 'Passes', p.after.detail) : pairCard('On the candidate', 'no', 'Not recorded', p.after.detail)) + '</div>' +
          '<h4>Skill behind it</h4><p>' + ui.skillChip(v.skills.filter(function (x) { return x.id === 'test-first'; })[0]) + ' <span class="mut">' + esc(v.skills.filter(function (x) { return x.id === 'test-first'; })[0].did) + '</span></p><h4>What a traveler would see</h4><p class="mut">' + esc(b.request) + '</p><div class="c20-pair">' + pairCard(b.before.label, 'stop', b.before.headline, b.before.lines.join(' ')) +
          (b.after ? pairCard(b.after.label, 'ok', b.after.headline, b.after.lines.join(' ')) : pairCard('On the candidate', 'no', 'Not recorded', b.afterNote)) + '</div>';
      }
      if (id === 'review') {
        var rv = e.review;
        return '<div class="c20-pair">' + pairCard('Writer', 'plain', v.models.active.name, 'Writes run ' + v.run.num + '. Changing the model applies from the next run.') + pairCard('Reviewer', s.st, v.models.reviewer.name, v.models.reviewerRule) + '</div>' +
          '<h4>Verdict: ' + esc(ready ? rv.statusLabel : (run ? rv.statusLabel : 'Not reached')) + '</h4>' + (rv.caveat ? '<div class="c20-quote"><b>Caveat.</b> ' + esc(rv.caveat) + '</div><p class="mut">Findings recorded: none. The caveat is advice, not a blocker.</p>' : '<p>' + (run ? 'Review is not started. It begins at step 6, once the checks have a result.' : 'Review was not reached. The run stopped at step 5 before the review could start.') + '</p><p class="mut">No findings are recorded. Absence of findings here means no review, not a clean review.</p>') + skillNote(v, ['minimal-diff'], 'Skill that shapes this review');
      }
      if (id === 'scope') {
        var files = v.diff.files, pl = v.diff.planned;
        if (!scopeFile || !files.some(function (f) { return f.path === scopeFile; })) scopeFile = files[0] ? files[0].path : '';
        var cur = files.filter(function (f) { return f.path === scopeFile; })[0];
        return '<p>' + esc(v.diff.note) + (sc === 'interrupted' ? ' Not verified: the plan was checked against scope at step 2, but the written files were never rechecked.' : '') + '</p><div class="c20-cols"><div class="c20-fl2" role="group" aria-label="Files in scope">' + files.map(function (f) {
          return '<button type="button" class="c20-fb" data-c20="file" data-path="' + esc(f.path) + '" aria-pressed="' + (f.path === scopeFile) + '"><code title="' + esc(f.path) + '">' + fileName(f.path) + '</code><span class="a">+' + f.add + '</span><span class="d">−' + f.del + '</span></button>';
        }).join('') + pl.map(function (f) { return '<div class="c20-fb"><code title="' + esc(f.path) + '">' + fileName(f.path) + '</code><span class="pl">planned</span></div>'; }).join('') + '</div><div>' + (cur ? ui.diff(cur, { why: true, view: v }) : '') + '</div></div>';
      }
      if (id === 'safety') {
        var mc = v.metrics.filter(function (m) { return m.key === 'modelCalls'; })[0], sk = v.skills.filter(function (x) { return x.id === 'no-side-effects'; })[0], nt = v.files.filter(function (f) { return f.note; })[0];
        var none = run ? 'None so far' : (ready ? '0 recorded' : 'None recorded'), why = run ? 'The run is still writing, so this can still change.' : (ready ? 'Nothing beyond the model calls.' : 'Not verified. The run stopped before its checks and review.');
        return '<div class="c20-trio">' + pairCard('Network calls', s.st, none, why) + pairCard('Live-data writes', s.st, none, 'Waitlist events are held in memory only.') + pairCard('Messages to travelers', s.st, none, nt ? nt.path + ' is stubbed in every run.' : 'Notifications stay stubbed.') + '</div>' +
          '<p>The only network action allowed is the model call itself' + (mc ? ' (' + esc(mc.value) + ' calls' + (run ? ' so far' : '') + ').' : '.') + '</p>' + (nt ? '<p class="mut"><code>' + esc(nt.path) + '</code>: ' + esc(nt.note) + '</p>' : '') +
          (sk ? '<h4>Skill that enforces it</h4><p>' + ui.skillChip(sk) + '</p><p class="mut">' + esc(sk.did) + '</p>' : '');
      }
      var cm = v.run.commit, ok = isAccepted(v), base = v.project.baseCommit, stop = sc === 'interrupted';
      var now = ok ? pairCard('Main after accepting', 'ok', cm, 'Simulated. Nothing was merged or pushed.')
        : (ready ? pairCard('Main now', 'ok', base, 'Unchanged. No one has moved main during this run.')
          : (run ? pairCard('Main now', 'part', base, 'Unchanged so far. It is checked again at the moment you accept.') : pairCard('Main now', 'no', 'Not rechecked', 'Nothing has looked at main since the run stopped. It is checked again when you accept.')));
      return '<div class="c20-pair">' + pairCard('Main when run ' + v.run.num + ' began', 'plain', base, v.project.baseSubject) + now + '</div>' +
        '<p>Candidate branch <code>' + esc(v.run.branch) + '</code>' + (ready ? ' at <code>' + esc(cm) + '</code>.' : (stop ? ' holds 6 written files. No final commit was cut.' : ' is not final yet. The commit is cut at step 7.')) + '</p>' +
        '<p class="mut">' + (ok ? 'Accepted (simulated). In the real product main would now move from ' + esc(base) + ' to ' + esc(cm) + '. Here nothing changed.' : ready ? 'Accepting would move main from ' + esc(base) + ' to ' + esc(cm) + '. Simulated here.' : 'Nothing can move main until every gate is verified and you pull the lever.') + '</p>' +
        '<div class="c20-skn"><b>If main moves first</b><p class="w">If anyone else changes main before you accept, this gate closes and the lever locks again, so accepting can never overwrite newer work.</p></div>';
    }
    function olderBody(v) {
      var o = v.older, dd = o.diff, q = v.decisions.filter(function (x) { return x.id === 'resume-41'; })[0];
      var df = '<div class="rf-diff" data-rf="diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(dd.path) + '</code><span class="rf-diff-stat"><b class="a">+' + dd.add + '</b> <b class="d">−' + dd.del + '</b></span><span class="rf-diff-partial">unfinished</span></div>' +
        dd.lines.map(function (l) { var k = l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx'); return '<div class="rf-dl ' + k + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>';
      return '<div class="c20-pair">' + pairCard('Stopped', 'stop', 'Step 3 of 7, ' + o.elapsedText, o.cause) + pairCard('Last recorded', 'no', 'Checks never reached', o.lastRecorded) + '</div>' +
        '<div class="c20-log"><div><h4>Half a change</h4>' + df + '<p class="mut">' + esc(o.evidence) + ' Written by ' + esc(o.model.name) + '.</p>' +
        (q ? '<h4>What to do with it</h4><p class="mut">' + esc(q.question) + '</p><div data-grp="older-q">' + (q.answered ? '<p>' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + q.id + '">Undo</button></p>' : q.options.map(function (op) { return '<button type="button" class="c20-btn' + (op.recommended ? ' rec' : '') + '" data-act="answer" data-decision="' + q.id + '" data-option="' + esc(op.id) + '" title="' + esc(op.hint) + '">' + esc(op.label) + '</button> '; }).join('')) + '</div>' : '') + '</div>' +
        '<div><h4>Recorded events</h4><ul class="c20-evl">' + o.events.map(function (e) { return '<li style="grid-template-columns:46px minmax(0,1fr)"><time>' + RF.fmt.clock(e.t * 1000) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul></div></div>';
    }
    function renderDeck(v, inf) {
      var mode = sel ? 'gate' : 'sheet', head, body, key = sel + '|' + deckTab;
      deck.setAttribute('data-mode', sel === 'older' ? 'older' : mode);
      if (!sel) {
        head = '<button type="button" class="tab" role="tab" data-c20="tab" data-id="sheet" aria-selected="' + (deckTab === 'sheet') + '">Gate sheet</button><button type="button" class="tab" role="tab" data-c20="tab" data-id="log" aria-selected="' + (deckTab === 'log') + '">Run log</button>' +
          '<span class="ds">' + (deckTab === 'sheet' ? 'Click a gate, or press 1 to 6.' : 'What run ' + esc(v.run.num) + ' recorded, newest first.') + '</span><span class="sp"></span><button type="button" class="ac key" data-c20="evidence">' + icon('evidence', 15) + 'Back to evidence</button>';
        body = deckTab === 'sheet' ? sheetHtml(v, inf) : logHtml(v);
      } else if (sel === 'older') {
        head = '<span class="dt">Run ' + esc(v.older.num) + ': ' + esc(v.older.title) + '</span><span class="ds">Older run on the siding. The current line is unchanged above.</span><span class="sp"></span><button type="button" class="ic" data-c20="close" aria-label="Close (Esc)" title="Close (Esc)">' + icon('x', 16) + '</button>';
        body = '<div class="c20-ev">' + olderBody(v) + '</div>';
      } else {
        var i = GATES.map(function (g) { return g.id; }).indexOf(sel), g = GATES[i], s = inf[i];
        head = lamp(s.st) + '<span class="dt">Gate ' + (i + 1) + ' of 6 · ' + esc(g.name) + '</span><span class="ds">' + esc(s.head + '. ' + s.det).replace(/(step) (\d)/g, '$1\u00a0$2') + '</span><span class="sp"></span>' +
          '<button type="button" class="ac" data-c20="ask" title="Ask at this gate" aria-label="Ask at this gate">' + icon('chat', 14) + '<span class="al">Ask at this gate</span></button><button type="button" class="ic" data-c20="prev" aria-label="Previous gate" title="Previous gate (left arrow)"' + (i === 0 ? ' disabled style="opacity:.35"' : '') + '>' + icon('chevron-left', 16) + '</button><button type="button" class="ic" data-c20="next" aria-label="Next gate" title="Next gate (right arrow)"' + (i === 5 ? ' disabled style="opacity:.35"' : '') + '>' + icon('chevron-right', 16) + '</button><button type="button" class="ic" data-c20="close" aria-label="Back to the gate sheet (Esc)" title="Back to the gate sheet (Esc)">' + icon('x', 16) + '</button>';
        body = '<div class="c20-ev"><p class="c20-rule"><b>The rule.</b> ' + esc(g.rule) + '</p>' + gateBody(v, inf, sel) + askCard(g) + '</div>';
      }
      setHtml(dh, head);
      if (sel) db.setAttribute('data-rf', 'evidence-view'); else db.removeAttribute('data-rf');
      var st = db.scrollTop, changed = setHtml(db, body);
      if (changed) db.scrollTop = key === lastKey ? st : 0;
      lastKey = key;
    }

    /* ---------- terminal: main, the decision, the lever, the queue ---------- */
    function renderTerm(v, inf) {
      var d = v.decision, sc = v.scenario, ci = firstClosed(inf), greens = inf.filter(function (s) { return s.st === 'ok'; }).length, acc = isAccepted(v), st = leverState(v, inf);
      setHtml($('.c20-msign'), '<b>main</b><code title="' + esc(v.project.baseSubject) + '">' + esc(acc ? v.run.commit : v.project.baseCommit) + '</code><span>' + (acc ? 'Simulated, not merged' : (sc === 'ready' ? 'Unchanged' : (sc === 'running' ? 'Unchanged so far' : 'Not rechecked since the stop'))) + '</span>');
      setHtml($('.c20-pips'), inf.map(function (s, i) { return (i ? '<i class="w"></i>' : '') + '<i class="c20-pip" data-st="' + s.st + '" title="' + esc(GATES[i].name + ': ' + s.head) + '"></i>'; }).join(''));
      setHtml($('.c20-pipnote'), '<b>' + greens + ' of 6 gates green</b>' + (ci >= 0 ? 'Held by ' + esc(GATES[ci].name) + '.' : (acc ? 'Lever down (simulated).' : (st === 'void' ? 'Lever not used.' : 'Lever is unlocked.'))));
      decEl.setAttribute('data-mode', sc === 'ready' ? 'ready' : (sc === 'interrupted' ? 'int' : 'run'));
      var short = isShort();
      setHtml(dq, (short ? '<button type="button" class="c20-wlink" data-c20="why" aria-expanded="' + whyOpen + '" aria-label="' + (whyOpen ? 'Hide why we ask this' : 'Why we ask this') + '" title="' + (whyOpen ? 'Hide why we ask this' : 'Why we ask this') + '">' + (whyOpen ? 'Hide' : 'Why?') + '</button>' : '') + '<span class="c20-dtag ' + (d.answered ? 'ok' : (d.blocking ? '' : 'soft')) + '">' + (d.answered ? 'Answered' : (d.blocking ? 'Blocking' : 'Not blocking')) + ' · ' + esc(d.due).replace(/^Before review \(step (\d)\)$/, 'Before step $1') + '</span><p class="c20-q">' + esc(d.question) + '</p>' + (!short || whyOpen ? '<p class="c20-why">' + esc(d.why) + '</p>' : ''));
      var optBtn = function (o, cls) { return '<button type="button" class="' + cls + (d.answered === o.id ? ' on' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" aria-pressed="' + (d.answered === o.id) + '"><b>' + esc(o.label) + '</b>' + (o.recommended ? '<em>recommended</em>' : '') + '<span>' + esc(o.hint) + '</span></button>'; };
      setHtml(dopts, (sc === 'ready' ? '' : d.options.map(function (o) { return optBtn(o, 'c20-opt' + (o.recommended ? ' rec' : '')); }).join('')) + (d.answered && sc !== 'ready' ? '<p class="c20-ans">' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>' : ''));
      var side = '';
      if (st === 'locked') side = '<p class="c20-lc">Accept into main is locked by <button type="button" class="lk" data-c20="blocker">' + esc(GATES[ci].name) + '</button>. ' + esc(inf[ci].block) + '</p>';
      else if (st === 'free') side = d.options.filter(function (o) { return o.id !== 'accept'; }).map(function (o) { return optBtn(o, 'c20-side'); }).join('') + '<p class="c20-lc"><b>Every gate is green</b>Press Accept into main above, or pull the lever. <span class="x">' + esc(d.options.filter(function (o) { return o.id === 'accept'; })[0].hint) + ' Simulated.</span></p>';
      else if (st === 'done') side = '<p class="c20-lc"><b>Accepted (simulated)</b>' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>';
      else if (st === 'void') side = '<p class="c20-lc"><b>Lever not used</b>You chose "' + esc(d.answeredOption.label) + '". ' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>';
      setHtml(lside, side);
      leverEl.setAttribute('data-st', st); lvr.setAttribute('data-st', st);
      /* the plain Accept control mirrors the lever's state in words; locked always names the gate that holds it */
      var blocker = ci >= 0 ? GATES[ci].name : '', ab = { st: st === 'hidden' ? 'locked' : st };
      if (ab.st === 'locked') { ab.t = 'Locked by ' + blocker; ab.ic = 'lock'; ab.tip = 'Accept into main. Locked by ' + blocker + '. ' + inf[ci].block + ' Press to open that gate.'; }
      else if (ab.st === 'free') { ab.t = 'Press to accept'; ab.ic = 'check'; ab.tip = 'Accept into main. Every gate is green. Press to accept the candidate (simulated).'; }
      else if (ab.st === 'done') { ab.t = 'Accepted (simulated)'; ab.ic = 'check'; ab.tip = 'Accept into main. Accepted (simulated). Undo it from the decision card.'; }
      else { ab.t = 'Not used: you chose ' + d.answeredOption.label; ab.ic = 'minus'; ab.tip = 'Accept into main. Not used, because you chose ' + d.answeredOption.label + '. Undo that choice to use Accept.'; }
      accBtn.setAttribute('data-st', ab.st); accBtn.setAttribute('aria-label', ab.tip); accBtn.title = ab.tip;
      setHtml(accBtn.querySelector('.as'), icon(ab.ic, 13) + '<span>' + esc(ab.t) + '</span>');
      qlock.setAttribute('stroke', st === 'locked' ? 'url(#c20-hz)' : (st === 'free' || st === 'done' ? '#27ae60' : '#9aa8b3'));
      knob.setAttribute('aria-label', 'Accept lever. ' + (st === 'locked' ? 'Locked by ' + GATES[ci].name + '. Press to try it.' : (st === 'free' ? 'Free. Press Enter to accept into main (simulated).' : (st === 'done' ? 'Accepted (simulated).' : 'Not used.'))));
      if (!dragging && !bumping) setA(st === 'done' ? MAXA : MINA);
      var rest = v.decisions.slice(1), waiting = rest.filter(function (q) { return !q.answered; }).length;
      qShown = queueUser === null ? !isShort() : queueUser;
      setHtml(queueEl, '<button type="button" class="c20-qh" data-c20="qall" aria-expanded="' + qShown + '"><span>Also in the queue (' + waiting + ' waiting)</span>' + icon(qShown ? 'chevron-up' : 'chevron-down', 14) + '</button>' + (!qShown ? '' : rest.map(function (q) {
        var open = queueOpen === q.id;
        return '<div class="c20-qi" data-grp="q-' + esc(q.id) + '"><button type="button" class="c20-qb' + (q.answered ? ' ans' : '') + '" data-c20="queue" data-id="' + esc(q.id) + '" aria-expanded="' + open + '" title="' + esc(q.question) + '"><span class="tag">' + (q.answered ? 'Answered' : 'Later') + '</span><span class="qt">' + esc(q.question) + '</span>' + icon(open ? 'chevron-up' : 'chevron-down', 14) + '</button>' +
          (open ? '<div class="c20-qo">' + esc(q.why) + '<div>' + (q.answered ? esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button>' : q.options.map(function (o) { return '<button type="button" class="c20-btn' + (o.recommended ? ' rec' : '') + '" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('')) + '</div></div>' : '') + '</div>';
      }).join('')));
    }

    /* ---------- drawer and chat ---------- */
    function renderDrawer(v) {
      setText(drawer.querySelector('.dh span'), 'main ' + v.project.baseCommit + ', ' + v.project.baseChecks + ' checks pass');
      var st = drawerDb.scrollTop;
      if (setHtml(drawerDb, '<p class="lead">' + esc(v.brief.request) + '</p><p>' + esc(v.brief.goal) + '</p>' +
        '<h4>Constraints</h4><ul>' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><h4>Done means</h4><ul>' + v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' +
        '<h4>Project notes</h4>' + v.notes.map(function (n) { return '<div class="c20-note"><span class="c20-kind ' + n.kind + '">' + esc(n.kind) + '</span>' + esc(n.text) + '<small>' + esc(n.source) + '</small></div>'; }).join('') +
        '<h4>Files this run touches</h4>' + v.files.filter(function (f) { return f.status; }).map(function (f) { return '<div class="c20-fl"><code>' + esc(f.path) + '</code><span>' + (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : '+' + f.add + ' −' + f.del)) + '</span></div>'; }).join(''))) drawerDb.scrollTop = st;
    }
    function renderChat(v) {
      var t = chatBody.querySelector('.rf-thread'), atEnd = !t || chatBody.scrollTop + chatBody.clientHeight >= chatBody.scrollHeight - 30;
      if (setHtml(chatBody, ui.chatThread(v)) && atEnd) chatBody.scrollTop = chatBody.scrollHeight;
      setText(chatEl.querySelector('.ch span'), chatAbout ? 'About the ' + chatAbout + ' gate' : 'Ask about this run');
      setText(pill.querySelector('i'), String(v.chat.messages.length));
    }

    /* ---------- positions: marker and notch ---------- */
    function place() {
      var v = ctx.view(), inf = info(v), b = passedPrefix(inf), acc = isAccepted(v), tr = ctx.rectOf(trackEl), th = ctx.rectOf(thead), x;
      if (!tr.w) return;
      if (acc) x = ctx.rectOf(bufEl).x - 46; else if (b >= 6) x = th.x + 8; else x = ctx.rectOf(gateEls[b]).x + 8;
      var y = ctx.rectOf(railEl).y - 20;
      if (!placed) { marker.style.transition = 'none'; marker.style.left = x + 'px'; marker.style.top = y + 'px'; void marker.offsetWidth; marker.style.transition = ''; placed = true; }
      else { marker.style.left = x + 'px'; marker.style.top = y + 'px'; }
      marker.setAttribute('data-done', String(acc));
      var gi = GATES.map(function (g) { return g.id; }).indexOf(sel);
      var nx = null;
      if (gi >= 0) { var bar = ctx.rectOf(gateEls[gi].querySelector('.c20-bar')), dr = ctx.rectOf(deck); nx = (bar.x + bar.w / 2 - dr.x) + 'px'; }
      else if (sel === 'older') { var oc = ctx.rectOf(old), dk = ctx.rectOf(deck); nx = (oc.x + 30 - dk.x) + 'px'; }
      if (nx) {
        var notch = deck.querySelector('.c20-notch');
        if (!notchPlaced) { notch.style.transition = 'none'; deck.style.setProperty('--nx', nx); void notch.offsetWidth; notch.style.transition = ''; notchPlaced = true; }
        else deck.style.setProperty('--nx', nx);
      }
    }

    /* ---------- keyboard focus survives re-rendering ----------
       The deck, the decision options and the queue are rebuilt with innerHTML, which destroys the control that was just used.
       Remember it before a render and put focus on its twin afterwards, so Esc, 0 to 7 and the arrow keys keep working. */
    var FKEYS = ['data-c20', 'data-id', 'data-act', 'data-decision', 'data-option', 'data-skill', 'data-path'];
    function regions() { return [top, skillsEl, depot, dh, db, dq, dopts, lside, queueEl, drawer]; }
    function sig(el) { return FKEYS.map(function (k) { return el.getAttribute(k) || ''; }).join('|'); }
    function activeIn() { var rn = root.getRootNode ? root.getRootNode() : null, a = rn && rn.activeElement; return a && a !== root && root.contains(a) ? a : null; }
    function focusKey() {
      var a = activeIn(); if (!a) return null;
      var regs = regions(), r = -1;
      for (var i = 0; i < regs.length; i++) if (regs[i].contains(a)) { r = i; break; }
      if (r < 0) return null;
      var g = a.closest ? a.closest('[data-grp]') : null;
      return { el: a, r: r, sig: sig(a), grp: g ? g.getAttribute('data-grp') : '', inDeck: dh.contains(a) || db.contains(a) };
    }
    function restoreFocus(fk) {
      if (!fk || ctx.static || fk.el.isConnected || activeIn()) return;
      var t = null, cands = regions()[fk.r].querySelectorAll('button');
      if (/[^|]/.test(fk.sig)) for (var i = 0; i < cands.length; i++) if (!cands[i].disabled && sig(cands[i]) === fk.sig) { t = cands[i]; break; }
      if (!t && fk.grp) { var g = root.querySelector('[data-grp="' + fk.grp + '"]'); if (g) t = g.querySelector('button:not([disabled])'); }
      if (!t && focusReturn && focusReturn.isConnected) t = focusReturn;
      if (!t && fk.inDeck) t = dh.querySelector('[data-c20="close"]');
      if (t) t.focus({ preventScroll: true }); else ctx.focus();
    }

    /* a bar under a scroll area appears only while there is more below it. It sits in the layout, so it never covers text. */
    var cueOf = { deck: db, term: tl, drawer: drawerDb };
    function updCues() {
      cueBtns.forEach(function (b) {
        var sc = cueOf[b.getAttribute('data-for')], more = sc.scrollHeight - sc.clientHeight - sc.scrollTop > 3;
        if (b.hidden === more) {
          var had = !more && activeIn() === b;
          b.hidden = !more;
          if (had && !ctx.static) sc.focus({ preventScroll: true });
        }
      });
    }
    [db, tl, drawerDb].forEach(function (el) { el.addEventListener('scroll', updCues); });
    db.tabIndex = 0; db.setAttribute('aria-label', 'Evidence for the open gate'); drawerDb.tabIndex = 0; drawerDb.setAttribute('aria-label', 'Project brief text');

    function targetId(inf) { var i = firstClosed(inf); return GATES[i < 0 ? 2 : i].id; }   /* the gate holding the lever, or the review caveat when all are green */
    function isShort() { return ctx.size().h <= 780; }
    function render(v) {
      var inf = info(v), fk = focusKey();
      if (selAuto) sel = targetId(inf);   /* until you open or close a gate yourself, the deck shows the gate that needs you most */
      else if (sel && sel !== 'older' && GATES.every(function (g) { return g.id !== sel; })) sel = null;
      if (v.scenario !== lastScenario) { lastScenario = v.scenario; whyOpen = false; chatAbout = ''; }
      renderTop(v); renderLine(v, inf); renderDeck(v, inf); renderTerm(v, inf); renderDrawer(v); renderChat(v);
      place();
      restoreFocus(fk);
      updCues();
    }

    /* ---------- actions ---------- */
    function openGate(id) { selAuto = false; sel = id; if (id && id !== 'older') chatAbout = chatAbout && chatOpen ? GATES[GATES.map(function (g) { return g.id; }).indexOf(id)].name : chatAbout; render(ctx.view()); }
    function closeDeck() {
      var gi = GATES.map(function (g) { return g.id; }).indexOf(sel);
      focusReturn = sel === 'older' ? old : (gi >= 0 ? gateEls[gi] : null);
      selAuto = false; sel = null; render(ctx.view()); focusReturn = null;
    }
    function stepGate(d) { var i = GATES.map(function (g) { return g.id; }).indexOf(sel); if (i < 0) return; var n = i + d; if (n >= 0 && n < GATES.length) openGate(GATES[n].id); }
    function setDrawer(on) {
      var had = !!activeIn() && drawer.contains(activeIn());
      drawerOpen = on; drawer.setAttribute('data-open', String(on)); briefBtn.setAttribute('aria-expanded', String(on)); briefBtn.title = on ? 'Close the project brief (B or Esc)' : 'Open the project brief (B)';
      if (ctx.static) return;
      if (on) { var cb = drawer.querySelector('.dh button'); if (cb) cb.focus({ preventScroll: true }); updCues(); } else if (had) briefBtn.focus({ preventScroll: true });
    }
    function setChat(on) {
      var had = !!activeIn() && chatEl.contains(activeIn());
      chatOpen = on; chatEl.setAttribute('data-open', String(on)); pill.setAttribute('aria-expanded', String(on));
      if (ctx.static) return;
      if (on) { var i = chatEl.querySelector('input'); if (i) i.focus({ preventScroll: true }); } else if (had) pill.focus({ preventScroll: true });
    }
    function focusDecision() {
      var t = dopts.querySelector('button:not([disabled])') || (accBtn.getAttribute('data-st') === 'free' ? accBtn : lside.querySelector('button:not([disabled])')) || accBtn;
      t.focus({ preventScroll: true }); tl.scrollTop = 0;
    }
    function evidenceTarget() { return targetId(info(ctx.view())); }

    root.addEventListener('click', function (e) {
      if (drawerOpen && e.target.closest && !e.target.closest('.c20-drawer') && !e.target.closest('.c20-brief')) setDrawer(false);
      if (e.target.closest && e.target.closest('[data-act]')) return;
      var t = e.target.closest ? e.target.closest('[data-c20]') : null; if (!t) return;
      var a = t.getAttribute('data-c20'), id = t.getAttribute('data-id');
      if (a === 'gate') openGate(sel === id ? null : id);
      else if (a === 'older') openGate(sel === 'older' ? null : 'older');
      else if (a === 'evidence') openGate(evidenceTarget());
      else if (a === 'close') closeDeck();
      else if (a === 'prev') stepGate(-1); else if (a === 'next') stepGate(1);
      else if (a === 'tab') { deckTab = id; render(ctx.view()); }
      else if (a === 'file') { scopeFile = t.getAttribute('data-path'); render(ctx.view()); }
      else if (a === 'drawer') setDrawer(!drawerOpen);
      else if (a === 'chat') setChat(!chatOpen);
      else if (a === 'ask') { var gi = GATES.map(function (g) { return g.id; }).indexOf(sel); chatAbout = gi >= 0 ? GATES[gi].name : ''; renderChat(ctx.view()); setChat(true); var inp = chatEl.querySelector('input'); if (inp && gi >= 0 && !inp.value) inp.value = 'About the ' + GATES[gi].name + ' gate: '; }
      else if (a === 'qall') { queueUser = !qShown; render(ctx.view()); }
      else if (a === 'queue') { queueOpen = queueOpen === id ? '' : id; render(ctx.view()); }
      else if (a === 'accept') attempt(true);
      else if (a === 'why') { whyOpen = !whyOpen; render(ctx.view()); }
      else if (a === 'log') { selAuto = false; sel = null; deckTab = 'log'; render(ctx.view()); }
      else if (a === 'more') { var msc = cueOf[t.getAttribute('data-for')]; msc.scrollTop += Math.max(60, Math.round(msc.clientHeight * 0.8)); updCues(); }
      else if (a === 'blocker') { var ci = firstClosed(info(ctx.view())); if (ci >= 0) openGate(GATES[ci].id); }
      else if (a === 'jump') { dq.scrollIntoView({ block: 'nearest' }); decEl.parentNode.animate && decEl.parentNode.animate([{ boxShadow: '0 0 0 0 #ffc400' }, { boxShadow: '0 0 0 6px #ffc400' }, { boxShadow: '0 0 0 0 #ffc400' }], { duration: 700 }); ctx.toast('The question for step 4 is in the terminal, at the end of the line.'); }
    });

    /* ---------- the lever ---------- */
    function setA(a) { leverA = a; leverEl.style.setProperty('--a', a + 'deg'); }
    function angleAt(x, y) { var r = ctx.rectOf(leverEl), k = r.w / 150 || 1; return Math.atan2(x - (r.x + 75 * k), (r.y + 106 * k) - y) * 180 / Math.PI; }
    function bounce(v, openIt) {
      var inf = info(v), ci = firstClosed(inf); if (ci < 0) return;
      if (leverState(v, inf) === 'locked') { bumping = true; leverEl.classList.add('is-bump'); setA(LOCKA); ctx.after(380, function () { bumping = false; leverEl.classList.remove('is-bump'); setA(MINA); }); }
      ctx.toast('Accept into main is locked by ' + GATES[ci].name + '. ' + inf[ci].block, 'warn');
      var el = gateEls[ci]; el.classList.remove('is-flag'); void el.offsetWidth; el.classList.add('is-flag');
      ctx.after(1700, function () { el.classList.remove('is-flag'); });
      if (openIt) openGate(GATES[ci].id);
    }
    function attempt(fromButton) {
      var v = ctx.view(), st = leverState(v, info(v));
      if (st === 'free') { var r = store.answer(v.decision.id, 'accept'); ctx.toast(r.reason, r.ok ? '' : 'warn'); }
      else if (st === 'locked' || st === 'hidden') bounce(v, fromButton);
      else if (st === 'done') ctx.toast('Already accepted (simulated). Use Undo in the decision card to take it back.');
      else if (st === 'void') ctx.toast('You chose another option, so Accept is not in use. Undo that choice first.');
    }
    ctx.drag(leverEl, {
      selector: '.c20-knob',
      start: function () { var v = ctx.view(), st = leverState(v, info(v)); if (st !== 'free' && st !== 'locked') return false; dragging = true; leverEl.classList.add('is-drag'); },
      move: function (m) { var v = ctx.view(), locked = leverState(v, info(v)) === 'locked', a = angleAt(m.x, m.y); setA(Math.max(MINA, Math.min(locked ? LOCKA : MAXA, a))); leverEl.classList.toggle('is-bump', locked && a > LOCKA + 4); },
      end: function (o) {
        dragging = false; leverEl.classList.remove('is-drag', 'is-bump'); if (!o.moved) return;
        justDragged = true; ctx.after(60, function () { justDragged = false; });
        var v = ctx.view(), st = leverState(v, info(v));
        if (st === 'free' && leverA >= 22) attempt(false); else if (st === 'locked' && leverA > LOCKA - 3) bounce(v, false); else setA(MINA);
      }
    });
    knob.addEventListener('click', function () { if (justDragged) return; attempt(false); });

    ctx.onKey(function (e) {
      var tag = e.target && e.target.tagName ? e.target.tagName : '';
      if (/input|textarea|select/i.test(tag)) { if (e.key === 'Escape' && chatOpen) setChat(false); return; }
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      var k = e.key;
      if (k === 'Escape') { if (chatOpen) setChat(false); else if (drawerOpen) setDrawer(false); else if (sel) closeDeck(); }
      else if (/^[1-6]$/.test(k)) openGate(GATES[parseInt(k, 10) - 1].id);
      else if (k === '7') openGate('older');
      else if (k === 'b' || k === 'B') setDrawer(!drawerOpen);
      else if (k === 'd' || k === 'D') focusDecision();
      else if (k === '0') closeDeck();
      else if (k === 'ArrowRight' && sel && sel !== 'older') { e.preventDefault(); stepGate(1); }
      else if (k === 'ArrowLeft' && sel && sel !== 'older') { e.preventDefault(); stepGate(-1); }
    });

    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { if (isShort() !== wasShort) { wasShort = isShort(); render(ctx.view()); } place(); ctx.after(0, updCues); }); ro.observe(root); ctx.onDispose(function () { ro.disconnect(); }); }
    ctx.subscribe(render);
    ctx.after(60, function () { place(); updCues(); });
  }
});
