/* c21 Control Tower. Family 5, Wildcards.
   Metaphor: an air-traffic desk. Runs are paper flight strips in bays (Arrivals, Holding, Cleared, Go around). You drag strips between bays;
   the bays say what a drop would do, refuse the unsafe ones with a plain reason, and every state change asks for a readback first.
   Radar scope = the seven steps as rings on an approach to runway MAIN. Clearance request panel = the decision. Radio = chat (closed by default).
   Way back: Esc cancels a readback, a lifted strip, an open page; Cancel on the readback sends the strip home. */
RF.register({
  id: 'c21', n: 21, family: 'wild', name: 'Control Tower',
  oneLine: 'Runs are flight strips. Drag one between Arrivals, Holding and Cleared, and every move needs a readback before it counts.',
  howItWorks: 'Each run is a paper flight strip in a rack of bays. Drag a strip to resume it, hold it or accept it: while you drag, every bay says what a drop would do and refuses the unsafe ones with a plain reason. Nothing changes until the tower asks for a readback and you confirm. The radar scope shows where the run is on its seven-ring approach to runway MAIN, and an amber clearance request holds the decision.',
  tryThis: [
    'Switch to Ready, then drag the RF042 strip into Cleared. Read the readback, confirm it, and watch the blip land on runway MAIN.',
    'Switch to Interrupted and drag RF042 from Holding to Arrivals to resume it. Then try dragging it into Cleared and read why the tower refuses.',
    'Move a strip with the keyboard: Tab to its grip, press Enter, use the arrow keys, Enter to drop, Esc to cancel.',
    'Click the RF041 blip circling in its holding pattern, then open its data block. Click a skill flag on a strip to read what it contributes.'
  ],
  bestFor: 'Seeing every run’s state at a glance and making a consequential decision as a deliberate, confirmed gesture.',
  tradeoff: 'The metaphor costs a vocabulary: jargon is always paired with plain words, but every option is read twice.',
  visual: 'Dark operations console, a cyan radar scope, amber alerts, and pale paper flight strips set in thin black rules.',
  accent: '#ffb02e',
  modules: {
    chat: 'Radio at the bottom right. Closed to a Standby strip by default; click it or press R to read the log and transmit.',
    model: 'The writer channel field on the strip and the chip in the top bar. Click either to read or change the next run’s model.',
    skills: 'Boxed monogram flags on each strip: solid when applied, dashed when available. Click a flag for what it contributes.',
    project: 'The ATIS card at the bottom left, and a full ATIS sheet (brief, notes, files) on the centre screen.',
    run: 'The strip itself, the blip on the radar’s seven rings, and the status, fix and clock in the top bar.',
    evidence: 'The Data block button on a strip opens checks, diff, proof and review as a paper sheet on the centre screen.',
    decisions: 'The amber clearance request on the right, with the other requests queued under it. Answering always asks for a readback.'
  },
  css: `
.rf-root { --rf-bg: #17232f; --rf-surface: #1d2d3b; --rf-wash: #223445; --rf-wash2: #2b4258; --rf-fg: #e4edf4; --rf-muted: #9fb3c3; --rf-line: #35506a;
  --rf-accent: #6fd6e8; --rf-on-accent: #06222a; --rf-focus: #ffb02e; --rf-ok: #7fe0a4; --rf-warn: #ffb02e; --rf-bad: #ff8a7a; --rf-live: #6fd6e8;
  --rf-warn-bg: #3a2d10; --rf-warn-fg: #ffd58a; --rf-add: #1b3b2e; --rf-del: #44232a; --rf-pop-bg: #0f1a24;
  --rf-font: Inter, "Segoe UI", system-ui, -apple-system, sans-serif; --rf-mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --c21-cond: "Avenir Next Condensed", "Arial Narrow", "Roboto Condensed", Inter, system-ui, sans-serif;
  --c21-pb: #d7e8f5; --c21-py: #f6ecc0; --c21-pp: #f4d9dc; --c21-ink: #0d1319; --c21-amber: #ffb02e; --c21-cyan: #6fd6e8; --c21-panel: #1c2c3a; --c21-edge: #2d4357; }
.c21-top { white-space: nowrap; position: absolute; left: 0; right: 0; top: 0; height: 56px; display: flex; align-items: center; gap: 26px; padding: 0 18px; background: #0e1821; border-bottom: 2px solid var(--c21-edge); }
.c21-brand { display: flex; align-items: center; gap: 11px; min-width: 0; } .c21-brand .c21-fm { display: inline; } .c21-brand b { display: block; font: 700 17px/1.1 var(--c21-cond); letter-spacing: .04em; } .c21-brand span { display: block; font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; }
.c21-hud { display: flex; align-items: center; gap: 22px; font-size: 14px; } .c21-hud .rf-status { font: 700 14px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; padding: 4px 11px; border: 1.5px solid currentColor; border-radius: 3px; }
.c21-hud .rf-dot { margin-right: 8px; } .c21-hudf { display: flex; flex-direction: column; line-height: 1.15; font-size: 13.5px; } .c21-hudf i, .c21-f i, .c21-cap { font-style: normal; font: 600 12px/1.2 var(--c21-cond); letter-spacing: .07em; text-transform: uppercase; color: var(--rf-muted); }
.c21-clock { font: 700 19px/1.1 var(--rf-mono); font-variant-numeric: tabular-nums; color: #fff; }
.c21-topr { display: flex; align-items: center; gap: 16px; }
.c21-sim { margin-left: auto; display: flex; align-items: center; gap: 8px; padding-left: 14px; border-left: 1.5px solid var(--c21-edge); color: var(--rf-muted); min-width: 0; } .c21-sim b { display: block; font: 600 12.5px/1.25 var(--rf-font); color: #c2d1dc; white-space: nowrap; } .c21-sim .c21-shrt { display: none; } .c21-sim i { display: block; font: 12px/1.25 var(--rf-font); font-style: normal; white-space: nowrap; }
.c21-mchip { display: flex; align-items: center; gap: 12px; text-align: left; padding: 5px 12px; border: 1.5px solid var(--c21-edge); border-radius: 4px; background: #0b141c; } .c21-mchip > .rf-ic { flex: none; color: var(--c21-cyan); }
.c21-mchip:hover { border-color: var(--c21-cyan); } .c21-mseg i { display: block; font: 600 12px/1.2 var(--c21-cond); font-style: normal; letter-spacing: .07em; text-transform: uppercase; color: var(--rf-muted); white-space: nowrap; } .c21-mseg b { display: block; font: 700 15px/1.2 var(--rf-font); color: #fff; white-space: nowrap; } .c21-mrev { padding-left: 12px; border-left: 1px solid var(--c21-edge); }
.c21-pendn { font: 700 13px var(--c21-cond); letter-spacing: .04em; color: #1a1205; background: var(--c21-amber); padding: 4px 10px; border-radius: 3px; }
.c21-main { position: absolute; left: 0; right: 0; top: 56px; bottom: 0; display: grid; grid-template-columns: 412px minmax(0, 1fr) 392px; gap: 14px; padding: 14px; }
.c21-rack { position: relative; z-index: 6; display: flex; flex-direction: column; gap: 10px; min-width: 0; min-height: 0; }
.c21-bays { display: flex; flex-direction: column; gap: 8px; flex: none; }
.c21-bay { position: relative; padding: 7px 8px 8px; border: 1.5px solid var(--c21-edge); border-radius: 4px; background: repeating-linear-gradient(0deg, #182735 0 7px, #1a2a38 7px 8px); transition: border-color .2s, background-color .2s; }
.c21-bayh { display: flex; align-items: baseline; gap: 10px; margin-bottom: 6px; min-height: 22px; } .c21-bayh b { font: 700 16px/1.1 var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; color: #fff; }
.c21-bayc { font-size: 12.5px; line-height: 1.3; color: var(--rf-muted); min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c21-tower { position: relative; z-index: 31; flex: none; min-height: 52px; padding: 6px 10px; border-left: 4px solid var(--c21-amber); background: #0e1821; font-size: 12.5px; line-height: 1.38; color: var(--rf-muted); } .c21-tower b { color: #fff; }
.c21-tower[data-k="ok"] { border-color: var(--c21-cyan); color: #d5f4fa; } .c21-tower[data-k="no"] { border-color: #e0695a; color: #ffcbc3; } .c21-tower[data-k="pend"] { border-color: var(--c21-amber); color: #ffe2a8; } .c21-tower[data-k="same"] { border-color: #6a8296; } .c21-kbd { display: none; font: 700 12px var(--rf-mono); border: 1px solid var(--rf-muted); border-radius: 3px; padding: 0 5px; color: var(--rf-muted); }
.c21-slots { display: grid; gap: 8px; } .c21-empty { padding: 11px 10px; border: 1.5px dashed #3d5a72; border-radius: 3px; color: var(--rf-muted); font-size: 12.5px; line-height: 1.35; }
.c21-bay[data-bay="goaround"] .c21-bayh { margin-bottom: 0; } .c21-bay[data-bay="goaround"] .c21-empty { display: none; } .c21-bay[data-bay="goaround"] { padding-bottom: 7px; }
.c21-bayc .ce { display: none; }
.c21-rack[data-aim] .c21-kbd { display: inline-block; }
.c21-rack[data-aim] .c21-bay, .c21-rack[data-drag] .c21-bay { border-style: dashed; }
.c21-bay[data-v="ok"] { border-color: var(--c21-cyan); background-color: #123341; } .c21-bay[data-v="ok"] .c21-bayc { color: #a8ecf7; font-weight: 700; }
.c21-bay[data-v="no"] { border-color: #c4584b; background: repeating-linear-gradient(135deg, #2c1d22 0 8px, #321f25 8px 16px); } .c21-bay[data-v="no"] .c21-bayc { color: #ffb4a8; font-weight: 700; }
.c21-bay[data-v="same"] .c21-bayc { color: var(--rf-muted); } .c21-bay.is-hot { box-shadow: 0 0 0 3px rgba(111, 214, 232, .35); } .c21-bay[data-v="no"].is-hot { box-shadow: 0 0 0 3px rgba(255, 138, 122, .32); }
.c21-bay.is-unable { border-color: #c4584b; } .c21-bay.is-unable .c21-bayc { color: #ffb4a8; font-weight: 700; }
.c21-rack[data-drag] .c21-bayc { position: absolute; right: 8px; top: 6px; z-index: 40; max-width: 60%; padding: 1px 9px; border: 1.5px solid currentColor; border-radius: 3px; background: #0e1821; font-weight: 700; }
.c21-strip { position: relative; display: flex; min-width: 0; background: var(--sp, var(--c21-pb)); color: var(--c21-ink); border: 1px solid #05090d; border-radius: 2px; box-shadow: 0 2px 0 rgba(0, 0, 0, .45); font-family: var(--rf-mono);
  cursor: grab; touch-action: none; transition: transform .32s cubic-bezier(.2, .8, .2, 1), box-shadow .2s, outline-color .2s; outline: 2px solid transparent; outline-offset: 2px; }
.c21-strip[data-tone="hold"] { --sp: var(--c21-py); } .c21-strip[data-tone="void"] { --sp: var(--c21-pp); cursor: default; } .c21-strip[data-tone="void"] .c21-sbody { opacity: .72; }
.c21-strip.is-sel { outline-color: var(--c21-cyan); } .c21-strip.is-drag { transition: none; z-index: 30; cursor: grabbing; opacity: .93; box-shadow: 0 18px 34px rgba(0, 0, 0, .6); } .c21-strip.is-lift { outline-color: var(--c21-amber); box-shadow: 0 8px 18px rgba(0, 0, 0, .5); }
.c21-strip.is-pend { outline: 2px dashed var(--c21-amber); outline-offset: 3px; }
.c21-grip { flex: none; width: 24px; display: flex; align-items: center; background: rgba(13, 19, 25, .16); border-right: 1px solid rgba(13, 19, 25, .55); color: rgba(13, 19, 25, .7); cursor: grab; border-radius: 1px 0 0 1px; }
.c21-grip:hover { background: rgba(13, 19, 25, .28); } .c21-strip :focus-visible, .c21-sheet :focus-visible, .c21-ropen:focus-visible { outline: 2px solid #0d1319; outline-offset: -3px; } .c21-strip.is-lift .c21-grip { background: var(--c21-amber); color: #1a1205; }
.c21-sbody { flex: 1; min-width: 0; display: grid; } .c21-r { display: flex; min-width: 0; border-top: 1px solid rgba(13, 19, 25, .7); } .c21-r:first-child { border-top: 0; }
.c21-f { display: flex; flex-direction: column; justify-content: center; padding: 3px 8px 3px 7px; min-width: 0; border-left: 1px solid rgba(13, 19, 25, .7); text-align: left; } .c21-f:first-child { border-left: 0; }
.c21-strip .c21-f i { color: rgba(13, 19, 25, .66); } .c21-f b { font: 700 14px/1.2 var(--rf-mono); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c21-cs { flex: none; } .c21-cs b { font-size: 21px; letter-spacing: .02em; } .c21-r1 { min-height: 42px; }
.c21-freq { flex: none; cursor: pointer; } button.c21-freq:hover { background: rgba(13, 19, 25, .1); } .c21-freq i { white-space: nowrap; } .c21-freq .c21-shrt { display: none; }
.c21-dbtn { flex: 1; align-self: stretch; display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 0 8px; border-left: 1px solid rgba(13, 19, 25, .7); font: 700 12.5px var(--c21-cond); letter-spacing: .04em; text-transform: uppercase; background: rgba(13, 19, 25, .08); white-space: nowrap; }
.c21-dbtn:hover { background: #0d1319; color: #fff; }
.c21-r2 { padding: 4px 9px 4px 7px; gap: 8px; font: 600 13px/1.3 var(--rf-font); min-height: 26px; align-items: center; } .c21-r2 span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c21-r2 em { flex: none; font: 700 12px/1.45 var(--rf-mono); font-style: normal; padding: 0 5px; border: 1px solid rgba(13, 19, 25, .75); letter-spacing: .04em; }
.c21-r3 .c21-f { flex: 0 1 auto; } .c21-r3 .c21-st { flex: 1 1 0; } .c21-st b { font-family: var(--rf-font); font-weight: 700; font-size: 13px; }
.c21-r4 { flex-direction: column; align-items: stretch; justify-content: center; gap: 4px; padding: 4px 8px; min-height: 36px; } .c21-grp { display: flex; align-items: center; gap: 5px; min-width: 0; } .c21-r4 .c21-cap { flex: none; width: 88px; color: rgba(13, 19, 25, .72); white-space: nowrap; } .c21-r4 .c21-cap b { font: 800 12px var(--rf-mono); }
.c21-flag { flex: 0 1 26px; min-width: 21px; height: 26px; display: grid; place-items: center; border: 2px solid var(--c21-ink); background: rgba(255, 255, 255, .6); font: 800 12px/1 var(--rf-mono); color: var(--c21-ink); cursor: pointer; }
.c21-flag:hover { background: var(--c21-ink); color: #fff; } .c21-flag.is-avail { border-style: dashed; background: transparent; color: rgba(13, 19, 25, .72); } .c21-flag.is-avail:hover { color: #fff; }
.c21-flag:focus-visible { outline: 2px solid #0d1319; outline-offset: 2px; } .c21-note { font: 600 12.5px var(--rf-font); color: rgba(13, 19, 25, .72); }
.c21-r5 { align-items: center; flex-wrap: wrap; gap: 4px 9px; padding: 4px 9px; min-height: 30px; font: 12.5px/1.3 var(--rf-font); color: rgba(13, 19, 25, .85); } .c21-r5 .c21-sm { display: none; }
.c21-grip { flex-direction: column; justify-content: flex-start; gap: 6px; padding-top: 7px; } .c21-grip[data-need="blk"], .c21-strip[data-need="blk"] .c21-grip { background: #b0352b; color: #fff; border-right-color: #05090d; } .c21-strip[data-need="adv"] .c21-grip { background: #c98a1f; color: #1a1205; }
.c21-stub { writing-mode: vertical-rl; transform: rotate(180deg); font: 800 12.5px/1 var(--c21-cond); letter-spacing: .08em; text-transform: uppercase; white-space: nowrap; }
.c21-stamp { flex: none; transform: rotate(-2.5deg); padding: 0 8px; border: 2px solid #0b4a8f; color: #0b4a8f; font: 800 12.5px/1.45 var(--c21-cond); letter-spacing: .07em; text-transform: uppercase; background: rgba(255, 255, 255, .4); }
.c21-stamp.red { border-color: #a3262f; color: #a3262f; } .c21-stamp.amb { border-color: #8a5a12; color: #6b4300; border-style: dashed; }
.c21-atis { flex: 1 1 0; min-height: 56px; overflow: hidden; display: flex; flex-direction: column; gap: 6px; padding: 10px 12px; border: 1.5px solid var(--c21-edge); border-radius: 4px; background: var(--c21-panel); }
.c21-atis h3 { display: flex; align-items: center; gap: 8px; font: 700 15px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; } .c21-atis h3 button { margin-left: auto; font: 700 12.5px var(--c21-cond); letter-spacing: .04em; color: var(--c21-cyan); text-transform: uppercase; }
.c21-atis h3 button:hover { text-decoration: underline; } .c21-atisb { flex: 1 1 0; min-height: 0; overflow-y: auto; overflow-x: hidden; padding-right: 4px; } .c21-atisb [hidden] { display: none; } .c21-atism { color: var(--rf-muted); font-size: 12.5px !important; margin: 2px 0 0; } .c21-atisb p { font-size: 13px; line-height: 1.4; margin-bottom: 8px; }
.c21-atisb .c21-cap { display: block; margin: 4px 0 2px; } .c21-atisb ul { margin-bottom: 6px; } .c21-atisb li { font-size: 12.5px; line-height: 1.4; color: #c2d1dc; padding-left: 12px; position: relative; } .c21-atisb li::before { content: ""; position: absolute; left: 0; top: 8px; width: 5px; height: 1.5px; background: var(--rf-muted); }
.c21-center { position: relative; display: flex; flex-direction: column; min-width: 0; min-height: 0; gap: 8px; }
.c21-tabs { flex: none; display: flex; align-items: flex-end; gap: 4px; border-bottom: 2px solid var(--c21-edge); } .c21-tabs button { white-space: nowrap; display: inline-flex; align-items: center; gap: 7px; padding: 7px 14px; font: 700 14px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; color: var(--rf-muted); border-radius: 3px 3px 0 0; margin-bottom: -2px; border: 2px solid transparent; border-bottom: 0; }
.c21-tabs button:hover { color: #fff; } .c21-tabs button[aria-selected="true"] { color: #fff; background: #0b141c; border-color: var(--c21-edge); } .c21-tabs .trk { margin-left: auto; align-self: center; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 13px; color: var(--rf-muted); padding-bottom: 4px; } .c21-tabs .trk b { color: var(--c21-cyan); font-family: var(--rf-mono); }
.c21-pages { position: relative; flex: 1 1 0; min-height: 0; } .c21-page { position: absolute; inset: 0; display: none; } .c21-center[data-page="scope"] .c21-page-scope, .c21-center[data-page="data"] .c21-page-data, .c21-center[data-page="atis"] .c21-page-atis { display: flex; flex-direction: column; }
.c21-keys { flex: none; font-size: 12.5px; color: var(--rf-muted); display: flex; gap: 16px; flex-wrap: wrap; } .c21-keys kbd { font: 700 12px var(--rf-mono); border: 1px solid var(--c21-edge); border-bottom-width: 2px; border-radius: 3px; padding: 0 5px; color: var(--rf-fg); background: #0e1821; margin-right: 4px; }
.c21-scopewrap { position: relative; flex: 1 1 0; min-height: 0; container-type: size; display: grid; place-items: center; }
.c21-scope { position: relative; width: min(100cqw, 100cqh); height: min(100cqw, 100cqh); }
.c21-disc { position: absolute; inset: 1.5%; border-radius: 50%; border: 2px solid rgba(111, 214, 232, .55); background: radial-gradient(circle at 50% 50%, #14394b 0%, #0f2634 55%, #0a1822 100%); box-shadow: inset 0 0 60px rgba(0, 0, 0, .55), 0 0 0 5px #0e1821; overflow: hidden; }
.c21-sweep { position: absolute; inset: 0; border-radius: 50%; transform: rotate(118deg); background: conic-gradient(from 0deg, rgba(111, 214, 232, 0) 0deg, rgba(111, 214, 232, 0) 292deg, rgba(111, 214, 232, .3) 359deg, rgba(111, 214, 232, .55) 360deg); animation: c21-sweep 7s linear infinite; }
@keyframes c21-sweep { from { transform: rotate(118deg); } to { transform: rotate(478deg); } }
.c21-svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; pointer-events: none; } .c21-svg * { vector-effect: non-scaling-stroke; }
.c21-ring { fill: none; stroke: rgba(111, 214, 232, .34); stroke-width: 1; stroke-dasharray: 3 6; } .c21-ring.s-current, .c21-ring.s-stopped { stroke: rgba(111, 214, 232, .75); stroke-dasharray: none; stroke-width: 1.4; } .c21-ring.s-stopped { stroke: rgba(255, 176, 46, .85); }
.c21-axis { stroke: rgba(111, 214, 232, .12); stroke-width: 1; } .c21-tick { stroke: rgba(111, 214, 232, .5); stroke-width: 1; }
.c21-flown { stroke: var(--c21-cyan); stroke-width: 2.2; filter: drop-shadow(0 0 3px rgba(111, 214, 232, .8)); } .c21-flown.is-stop { stroke: var(--c21-amber); filter: drop-shadow(0 0 3px rgba(255, 176, 46, .7)); } .c21-flown.is-void { stroke: #7e8f9d; filter: none; stroke-dasharray: 3 4; } .c21-flown.is-ok { stroke: #7fe0a4; filter: drop-shadow(0 0 3px rgba(127, 224, 164, .7)); }
.c21-ahead { stroke: rgba(111, 214, 232, .55); stroke-width: 1.3; stroke-dasharray: 5 6; } .c21-fix { fill: #0f2634; stroke: rgba(111, 214, 232, .6); stroke-width: 1.4; } .c21-fix.s-done { fill: var(--c21-cyan); stroke: var(--c21-cyan); } .c21-fix.s-current { fill: #0f2634; stroke: #fff; stroke-width: 2; } .c21-fix.s-stopped { fill: #0f2634; stroke: var(--c21-amber); stroke-width: 2; }
.c21-rwy { fill: #0a1822; stroke: #9fb3c3; stroke-width: 1.4; } .c21-rwy.is-lit { stroke: #7fe0a4; filter: drop-shadow(0 0 4px rgba(127, 224, 164, .9)); } .c21-rwyl { stroke: #e4edf4; stroke-width: 1; stroke-dasharray: 3 3; }
.c21-fx { position: absolute; transform: translateY(-50%); display: inline-flex; align-items: center; gap: 6px; font: 700 12.5px/1 var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; white-space: nowrap; color: #7e98ad; padding: 2px 6px 2px 2px; border-radius: 3px; background: rgba(8, 20, 29, .86); }
.c21-fx i { font: 700 12px var(--rf-mono); font-style: normal; width: 17px; height: 17px; border-radius: 50%; display: grid; place-items: center; border: 1.5px solid currentColor; } .c21-fx em { font: 600 12px var(--rf-font); font-style: normal; text-transform: none; letter-spacing: 0; }
.c21-fx.s-done { color: #8fd7e4; } .c21-fx.s-current { color: #fff; background: #12495a; } .c21-fx.s-stopped { color: #1a1205; background: var(--c21-amber); } .c21-fx.s-stopped i { border-color: #1a1205; }
.c21-blip { position: absolute; width: 34px; height: 34px; margin: -17px 0 0 -17px; display: grid; place-items: center; border-radius: 50%; transition: left .9s cubic-bezier(.3, .7, .2, 1), top .9s cubic-bezier(.3, .7, .2, 1); z-index: 4; }
.c21-blip i { width: 15px; height: 15px; transform: rotate(45deg); background: var(--bc, var(--c21-cyan)); border: 2px solid #fff; box-shadow: 0 0 10px var(--bc, var(--c21-cyan)); } .c21-blip.is-stop { --bc: var(--c21-amber); } .c21-blip.is-stop i { transform: none; border-radius: 2px; } .c21-blip.is-ok { --bc: #7fe0a4; } .c21-blip.is-void { --bc: #7e8f9d; } .c21-blip.is-void i { background: transparent; }
.c21-blip::after { content: ""; position: absolute; inset: 3px; border-radius: 50%; border: 2px solid var(--bc, var(--c21-cyan)); opacity: 0; } .c21-blip.is-live::after { animation: c21-ping 2.2s ease-out infinite; } .c21-blip.is-ok::after { animation: c21-ping 3s ease-out infinite; }
@keyframes c21-ping { 0% { transform: scale(.5); opacity: .9; } 100% { transform: scale(2.1); opacity: 0; } }
.c21-blip.is-sel, .c21-hold.is-sel { outline: 2px solid #fff; outline-offset: -2px; border-radius: 50%; } .c21-hold.is-sel { box-shadow: 0 0 0 3px rgba(255, 255, 255, .18); }
.c21-tag { position: absolute; z-index: 3; padding: 4px 7px; border: 1px solid rgba(111, 214, 232, .3); border-left: 3px solid var(--c21-cyan); background: #08121a; box-shadow: 0 0 0 3px rgba(8, 18, 26, .92); font: 12.5px/1.35 var(--rf-mono); color: #dff4f8; white-space: nowrap; width: max-content; transition: left .9s cubic-bezier(.3, .7, .2, 1), top .9s cubic-bezier(.3, .7, .2, 1); }
.c21-tx2 { margin-left: 8px; color: #b3cad8; } .c21-scope.is-short .c21-tx2 { display: none; } .c21-page-scope.is-tiny .c21-ropen { padding: 5px 10px; } .c21-page-scope.is-tiny .c21-ropen .rf-ic:last-child { display: none; } .c21-page-scope.is-tiny .c21-rohead { gap: 8px; padding-left: 10px; }
.c21-ld { stroke: rgba(228, 240, 247, .72); stroke-width: 1.3; animation: c21-ldin .3s .85s both; } .c21-ld.is-stop { stroke: rgba(255, 176, 46, .9); } .c21-ld.is-ok { stroke: rgba(127, 224, 164, .9); } .c21-ld.is-void { stroke: rgba(160, 176, 188, .8); stroke-dasharray: 3 3; }
@keyframes c21-ldin { from { opacity: 0; } to { opacity: 1; } }
.c21-tag b { color: #fff; } .c21-tag.is-stop { border-left-color: var(--c21-amber); } .c21-tag.is-ok { border-left-color: #7fe0a4; } .c21-tag.is-void { border-left-color: #7e8f9d; color: #9fb3c3; }
.c21-hold { position: absolute; width: 8%; height: 8%; margin: -4% 0 0 -4%; border-radius: 50%; border: 2px dashed rgba(255, 176, 46, .9); background: rgba(255, 176, 46, .08); z-index: 2; }
.c21-orbit { position: absolute; inset: -2px; animation: c21-orbit 5s linear infinite; } .c21-orbit i { position: absolute; left: 50%; top: -6px; width: 12px; height: 12px; margin-left: -6px; background: var(--c21-amber); border: 2px solid #1a1205; border-radius: 50%; box-shadow: 0 0 10px var(--c21-amber); }
.c21-brk { vertical-align: -3px; margin-right: 4px; color: var(--c21-amber); }
@keyframes c21-orbit { to { transform: rotate(360deg); } }
.c21-rwyl2 { position: absolute; transform: translateY(-50%); padding: 3px 7px 3px 6px; border-radius: 3px; background: rgba(8, 20, 29, .86); font: 700 13px/1.25 var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; color: #cfe0ec; } .c21-rwyl2 small { display: block; font: 12px var(--rf-font); letter-spacing: 0; text-transform: none; color: #8fa6b8; }
.c21-readout { flex: none; border: 1.5px solid var(--c21-edge); border-radius: 4px; background: #0e1821; }
.c21-rohead { display: flex; align-items: center; gap: 10px; padding: 5px 6px 5px 12px; border-bottom: 1px solid var(--c21-edge); font-size: 13px; color: var(--rf-muted); } .c21-rohead b { font: 700 13px var(--rf-mono); color: var(--c21-cyan); } .c21-rohead span { flex: 1; }
.c21-rogrid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); } .c21-ro { border-top: 0; }
.c21-ro { padding: 8px 12px; border-left: 1px solid var(--c21-edge); min-width: 0; } .c21-ro:first-child { border-left: 0; } .c21-ro b { font-size: 14px; line-height: 1.25; margin-top: 2px; } .c21-ro small { display: block; font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; }
.c21-nb { white-space: nowrap; } .c21-ro b { display: flex; gap: 5px; align-items: flex-start; } .c21-ro.ok b { color: #7fe0a4; } .c21-ro.no b { color: #ffcf7a; } .c21-ro.neu b { color: #fff; } .c21-ro b .rf-ic { margin-top: 2px; }
.c21-ropen { display: inline-flex; align-items: center; gap: 7px; padding: 5px 12px; background: var(--c21-cyan); color: #06222a; font: 700 13.5px/1.2 var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; border-radius: 3px; } .c21-ropen:hover { background: #a8ecf7; }
.c21-sheet { --rf-surface: #f7fbfe; --rf-wash: #e6f0f8; --rf-wash2: #cfe0ee; --rf-fg: #0d1319; --rf-muted: #405566; --rf-line: #9db7ca; --rf-accent: #0b5d70; --rf-on-accent: #fff; --rf-ok: #17643e; --rf-bad: #a3262f; --rf-warn: #8a5a00; --rf-add: #d3f0df; --rf-del: #f9d7da; --rf-warn-bg: #fdecc0; --rf-warn-fg: #5a3d00;
  flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; background: var(--c21-pb); color: var(--rf-fg); border: 1px solid #05090d; border-radius: 2px; box-shadow: 0 2px 0 rgba(0, 0, 0, .45); font-size: 14px; }
.c21-sh { flex: none; display: flex; align-items: center; gap: 12px; padding: 9px 14px; border-bottom: 1px solid rgba(13, 19, 25, .7); } .c21-sh h2 { flex: none; font: 800 21px/1.1 var(--rf-mono); letter-spacing: .02em; } .c21-sh p { font: 600 13.5px var(--rf-font); flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c21-sh button { flex: none; white-space: nowrap; display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border: 1.5px solid var(--c21-ink); font: 700 12.5px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; background: rgba(255, 255, 255, .5); } .c21-sh button:hover { background: var(--c21-ink); color: #fff; }
.c21-sht { flex: none; display: flex; gap: 0; border-bottom: 1px solid rgba(13, 19, 25, .7); } .c21-sht button { white-space: nowrap; padding: 7px 16px; font: 700 13px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; border-right: 1px solid rgba(13, 19, 25, .7); color: #2d4151; } .c21-sht button[aria-selected="true"] { background: var(--c21-ink); color: #fff; } .c21-sht button:hover:not([aria-selected="true"]) { background: rgba(13, 19, 25, .1); }
.c21-sb { flex: 1; min-height: 0; overflow: auto; padding: 14px 16px 18px; } .c21-sb h4 { font: 700 13px var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; margin: 16px 0 6px; color: #1d3447; } .c21-sb h4:first-child { margin-top: 0; } .c21-sb p { margin: 0 0 8px; max-width: 74ch; line-height: 1.45; }
.c21-verdict { font: 700 16px/1.35 var(--rf-font); padding: 8px 12px; border-left: 5px solid #0b5d70; background: rgba(255, 255, 255, .55); } .c21-verdict.t-ok { border-color: #17643e; } .c21-verdict.t-stop { border-color: #a3262f; } .c21-verdict.t-live { border-color: #8a5a00; }
.c21-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 12px 0; } .c21-pair > div { border: 1px solid rgba(13, 19, 25, .55); padding: 7px 10px; background: rgba(255, 255, 255, .5); } .c21-pair i { font-style: normal; font: 600 12px var(--c21-cond); letter-spacing: .07em; text-transform: uppercase; color: var(--rf-muted); display: block; } .c21-pair b { font-size: 14px; }
.c21-sb .rf-diff { margin-bottom: 8px; } .c21-sb .rf-diff-head { background: #dcebf6; } .c21-flags { display: flex; gap: 6px; flex-wrap: wrap; margin: 6px 0 12px; align-items: center; } .c21-flags .c21-flag[aria-pressed="true"] { background: var(--c21-ink); color: #fff; }
.c21-two { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 26px; } .c21-two > div { min-width: 0; overflow-wrap: anywhere; } .c21-ba { border: 1px solid rgba(13, 19, 25, .55); padding: 9px 11px; margin-bottom: 8px; background: rgba(255, 255, 255, .5); font-size: 13.5px; line-height: 1.4; } .c21-ba b { display: block; } .c21-ba.bad { background: #f6dcd7; } .c21-ba.good { background: #d3f0df; }
.c21-sb ul.dots { list-style: disc; padding-left: 20px; margin: 0 0 8px; } .c21-sb ul.dots li { margin: 2px 0; line-height: 1.4; } .c21-lead { font: 700 17px/1.35 var(--rf-font); margin-bottom: 10px; max-width: 58ch; } .c21-two.skew { grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); }
.c21-sb :not(.rf-dl) > code, .c21-sb p, .c21-sb li { overflow-wrap: anywhere; } .c21-sb :not(.rf-dl) > code { white-space: normal; }
.c21-sb .rf-test-n, .c21-sb .rf-tag, .c21-sb .rf-diff-status, .c21-sb .rf-diff-partial, .c21-sb .rf-diff-head code { font-size: 12px; }
.c21-sb .rf-diff-head { flex-wrap: wrap; gap: 4px 8px; } .c21-sb .rf-diff-head > span { white-space: nowrap; overflow-wrap: normal; }
.c21-sb .rf-dl, .c21-sb .rf-dl code { white-space: pre-wrap; } .c21-sb .rf-dl code { overflow: visible; overflow-wrap: anywhere; min-width: 0; }
.c21-sht .c21-shrt, .c21-sh .c21-shrt { display: none; } .c21-sh .c21-sfx { font-weight: 400; color: #2d4151; }
.c21-flog.nost li { grid-template-columns: 50px minmax(0, 1fr); } .c21-lognote { margin-top: 8px; color: var(--rf-muted); font-size: 12.5px; }
.c21-note-row > div { min-width: 0; overflow-wrap: anywhere; } .c21-note-row { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 10px; padding: 7px 0; border-top: 1px solid rgba(13, 19, 25, .35); font-size: 13.5px; line-height: 1.4; } .c21-note-row p { margin: 0; color: var(--rf-muted); font-size: 12.5px; }
.c21-kind { align-self: start; padding: 0 7px; white-space: nowrap; border: 1.5px solid var(--c21-ink); font: 700 12px/1.5 var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; background: rgba(255, 255, 255, .5); } .c21-kind.hypothesis { border-style: dashed; background: #fdecc0; } .c21-kind.rejected { background: #f4d9dc; }
.c21-frow { display: grid; grid-template-columns: 1fr auto; gap: 10px; padding: 3px 0; font-size: 13px; border-top: 1px solid rgba(13, 19, 25, .2); } .c21-frow span { color: var(--rf-muted); font-family: var(--rf-mono); font-size: 12px; white-space: nowrap; }
.c21-flog { display: grid; grid-template-columns: minmax(0, 1fr); margin: 0; } .c21-flog li { display: grid; grid-template-columns: 50px 22px minmax(0, 1fr); gap: 8px; padding: 5px 0; border-top: 1px solid rgba(13, 19, 25, .2); font-size: 13.5px; line-height: 1.4; } .c21-flog time { font: 600 12.5px/1.6 var(--rf-mono); color: var(--rf-muted); } .c21-flog .st { font: 700 12px/1.8 var(--rf-mono); color: var(--rf-muted); } .c21-flog li.is-last { background: rgba(255, 255, 255, .55); font-weight: 600; } .c21-flog em { font: 700 12px var(--c21-cond); font-style: normal; letter-spacing: .05em; text-transform: uppercase; margin-left: 6px; padding: 0 6px; border: 1.5px solid var(--c21-ink); }
.c21-steps { display: grid; gap: 3px; margin: 4px 0 10px; } .c21-steps li { display: grid; grid-template-columns: 22px 1fr; gap: 0 8px; font-size: 13.5px; } .c21-steps li span:last-child { color: var(--rf-muted); font-size: 12.5px; grid-column: 2; }
.c21-right { display: flex; flex-direction: column; gap: 10px; min-width: 0; min-height: 0; }
.c21-clr { flex: 0 1 auto; min-height: 0; overflow: auto; border: 2px solid var(--c21-amber); border-radius: 4px; background: #1f2a2f; padding: 12px 14px 14px; animation: c21-flash 2.8s ease-in-out infinite; }
.c21-clr.is-adv { border-color: #b6852c; animation: none; } .c21-clr.is-done { border-color: #5aa77c; animation: none; } .c21-clr.is-done .c21-clrb { color: #9fe0b8; border-color: #3d7a58; } .c21-clr.is-done .c21-clrt { color: #9fe0b8; }
@keyframes c21-flash { 0%, 100% { box-shadow: 0 0 0 0 rgba(255, 176, 46, 0); border-color: rgba(255, 176, 46, .85); } 50% { box-shadow: 0 0 22px 2px rgba(255, 176, 46, .3); border-color: #ffb02e; } }
.c21-clrh { display: flex; align-items: center; gap: 10px; margin-bottom: 8px; } .c21-clrt { font: 800 16px var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; color: var(--c21-amber); } .c21-clrb { white-space: nowrap; margin-left: auto; font: 700 12px var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; padding: 1px 8px; border-radius: 2px; background: var(--c21-amber); color: #1a1205; } .c21-clrb.adv { background: transparent; color: #e6c27a; border: 1.5px solid #8a6a25; }
.c21-from { font-size: 12.5px; color: var(--rf-muted); } .c21-from b { font: 700 13px var(--rf-mono); color: #fff; } .c21-q { margin: 5px 0 6px; font: 700 18px/1.3 var(--rf-font); color: #fff; } .c21-why { font-size: 13px; line-height: 1.45; color: #c2d1dc; margin-bottom: 8px; }
.c21-clr .rf-checklist { margin: 6px 0 8px; gap: 3px; } .c21-clr .rf-checklist li { font-size: 12.5px; grid-template-columns: 16px auto 1fr; } .c21-opts { display: grid; gap: 7px; }
/* The clearance panel keeps itself whole: fitClr() adds f1..f4 until nothing scrolls. f1 drops the explanations, f2 folds the checklist into a line, f3 tightens the spacing (and, once answered, folds the checklist away), f4 puts the later requests behind one button. */
.c21-clr.f1 .c21-opt .c21-hint, .c21-clr.f1 .c21-why { display: none; }
.c21-clr.f2 .rf-checklist { display: flex; flex-wrap: wrap; gap: 3px 14px; } .c21-clr.f2 .rf-checklist li { display: flex; align-items: center; gap: 5px; } .c21-clr.f2 .rf-checklist li:not(.keep) span { display: none; }
.c21-clr.f2 .rf-checklist li.keep { order: 9; flex: 1 1 100%; flex-wrap: wrap; } .c21-clr.f2 .rf-checklist li.keep span { flex: 1 1 100%; padding-left: 19px; font-size: 12.5px; line-height: 1.3; }
.c21-clr.f3 { padding: 9px 12px 11px; } .c21-clr.f3 .c21-clrh { margin-bottom: 5px; } .c21-clr.f3 .c21-q { margin: 3px 0 6px; } .c21-clr.f3 .c21-opts { gap: 6px; } .c21-clr.f3 .c21-opt { padding: 6px 10px 6px 8px; } .c21-clr.f3 .c21-queue { margin-top: 8px; padding-top: 6px; } .c21-clr.f3 .c21-qh { padding: 5px 0; gap: 2px 9px; } .c21-clr.f3 .c21-qb { padding-bottom: 8px; } .c21-clr.f3.is-done .rf-checklist { display: none; }
.c21-qhd { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; } .c21-qtoggle { display: none; margin-left: auto; align-items: center; gap: 5px; font: 700 12.5px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; color: var(--c21-cyan); } .c21-qtoggle:hover { text-decoration: underline; }
.c21-clr.f4 .c21-qtoggle { display: inline-flex; } .c21-clr.f4 .c21-queue:not(.is-open) .c21-qrow { display: none; } .c21-clr.f4 .c21-queue:not(.is-open) .c21-qhd { margin-bottom: 0; }
.c21-opt { position: relative; display: grid; grid-template-columns: 24px 1fr; column-gap: 8px; padding: 8px 12px 8px 8px; border: 1.5px solid #4a6378; border-radius: 3px; background: #14212b; text-align: left; } .c21-opt:hover { border-color: var(--c21-amber); background: #1c2c38; }
.c21-opt kbd { grid-row: 1 / 4; align-self: center; font: 700 12px var(--rf-mono); width: 22px; height: 22px; display: grid; place-items: center; border: 1.5px solid #6a8296; border-radius: 3px; color: #c2d1dc; }
.c21-opt .c21-rad { grid-row: 1 / 4; align-self: center; justify-self: center; width: 14px; height: 14px; border: 2px solid #6a8296; border-radius: 50%; } .c21-opt.is-chosen .c21-rad { border-color: #7fe0a4; background: radial-gradient(#7fe0a4 0 4px, transparent 5px); } .c21-opt.is-pend .c21-rad { border-color: var(--c21-amber); }
.c21-more { display: none; position: sticky; bottom: 0; height: 30px; margin: -30px -14px 0; align-items: flex-end; justify-content: center; padding-bottom: 3px; pointer-events: none; color: var(--c21-amber); background: linear-gradient(to top, #1f2a2f 20%, rgba(31, 42, 47, 0)); } .c21-clr.can-scroll .c21-more { display: flex; } .c21-clr.is-done .c21-more { color: #9fe0b8; }
.c21-say { font: 800 13px/1.2 var(--c21-cond); letter-spacing: .07em; text-transform: uppercase; color: var(--c21-amber); } .c21-plain { font: 700 15px/1.3 var(--rf-font); color: #fff; } .c21-plain em { font: 600 12px var(--rf-font); font-style: normal; margin-left: 8px; color: #a8ecf7; } .c21-hint { font-size: 12.5px; line-height: 1.35; color: #a9bccb; }
.c21-opt.is-rec { border-color: #8a6a25; } .c21-opt.is-chosen { background: #263a2f; border-color: #7fe0a4; } .c21-opt.is-pend { background: #3a2d10; border-color: var(--c21-amber); }
.c21-ans { margin-top: 8px; font-size: 13px; line-height: 1.4; color: #bfe9cc; } .c21-ans button { color: var(--c21-cyan); text-decoration: underline; text-underline-offset: 2px; margin-left: 6px; }
.c21-queue { margin-top: 12px; border-top: 1px solid #4a6378; padding-top: 8px; } .c21-qrow { border-top: 1px solid #2d4357; } .c21-qhd + .c21-qrow { border-top: 0; }
.c21-qh { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 9px; align-items: center; width: 100%; padding: 7px 0; text-align: left; } .c21-qh .c21-qtag { grid-column: 1; grid-row: 1; justify-self: start; } .c21-qh .rf-ic { grid-column: 2; grid-row: 1 / 3; } .c21-qh:hover .c21-qq { color: #fff; } .c21-qtag { font: 700 12px var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; padding: 0 7px; border: 1px solid #6a8296; border-radius: 2px; color: #c2d1dc; }
.c21-qq { grid-column: 1; grid-row: 2; font-size: 13px; line-height: 1.35; color: #d8e4ed; } .c21-qb { padding: 0 0 10px; } .c21-qb p { font-size: 12.5px; color: #a9bccb; margin-bottom: 7px; line-height: 1.4; }
.c21-radio { flex: none; margin-top: auto; display: flex; flex-direction: column; border: 1.5px solid var(--c21-edge); border-radius: 4px; background: #0e1821; overflow: hidden; }
.c21-radioh { display: flex; align-items: center; gap: 9px; padding: 0 12px; height: 44px; width: 100%; } .c21-radioh:hover { background: #14222d; } .c21-radioh b { font: 800 14px var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; } .c21-radioh span { flex: 1; font-size: 12.5px; color: var(--rf-muted); } .c21-radioh .led { width: 9px; height: 9px; border-radius: 50%; background: #55697a; } .c21-radio.is-open .led { background: #7fe0a4; box-shadow: 0 0 8px #7fe0a4; }
.c21-radiob { display: none; flex-direction: column; gap: 8px; padding: 0 12px 12px; height: 236px; }
.c21-radio.is-open .c21-radiob { display: flex; }
.c21-log { flex: 1; min-height: 0; overflow: auto; display: grid; gap: 8px; align-content: start; font-size: 13px; } .c21-log.is-scrolled { -webkit-mask-image: linear-gradient(to bottom, transparent 0, #000 18px); mask-image: linear-gradient(to bottom, transparent 0, #000 18px); } .c21-tx { display: grid; gap: 1px; line-height: 1.4; } .c21-tx b { font: 700 12px var(--rf-mono); color: var(--c21-cyan); } .c21-tx.me b { color: var(--c21-amber); } .c21-tx time { font: 12px var(--rf-mono); color: var(--rf-muted); margin-left: 8px; font-weight: 400; } .c21-tx p { color: #d8e4ed; }
.c21-radiob .rf-chatform input { background: #0b141c; border-color: #3d5a72; color: #fff; font-size: 13px; } .c21-radiob .rf-chatform input::placeholder { color: #7f95a6; } .c21-radiob .rf-sendbtn { width: auto; padding: 0 12px; display: inline-flex; align-items: center; gap: 6px; font: 700 12.5px var(--c21-cond); letter-spacing: .05em; text-transform: uppercase; }
.c21-rb { position: absolute; left: 50%; top: 150px; transform: translateX(-50%); z-index: 50; width: min(520px, calc(100% - 40px)); padding: 14px 16px 14px; background: #101a22; border: 2px solid var(--c21-amber); border-radius: 4px; box-shadow: 0 22px 60px rgba(0, 0, 0, .6); }
.c21-rb[hidden] { display: none; } .c21-rb h3 { font: 800 14px var(--c21-cond); letter-spacing: .08em; text-transform: uppercase; color: var(--c21-amber); } .c21-rb .say { margin: 6px 0 2px; font: 700 16px/1.3 var(--rf-mono); color: #fff; } .c21-rb .plain { font: 700 21px/1.25 var(--rf-font); color: #fff; } .c21-rb .hint { margin-top: 6px; font-size: 13.5px; line-height: 1.45; color: #c2d1dc; } .c21-rb .sim { margin-top: 6px; font-size: 12.5px; color: var(--rf-muted); }
.c21-rb .btns { display: flex; gap: 10px; margin-top: 14px; } .c21-rb button { white-space: nowrap; padding: 8px 14px; font: 800 14px var(--c21-cond); letter-spacing: .06em; text-transform: uppercase; border-radius: 3px; } .c21-rb .go { background: var(--c21-amber); color: #1a1205; } .c21-rb .go:hover { background: #ffc766; } .c21-rb .back { border: 1.5px solid #6a8296; color: #dce8f1; } .c21-rb .back:hover { border-color: #fff; }
.c21-rb kbd { font: 700 12px var(--rf-mono); border: 1px solid currentColor; border-radius: 3px; padding: 0 4px; margin-left: 8px; opacity: .75; text-transform: none; letter-spacing: 0; }
@container rf (max-width: 1500px) {
  .c21-top { gap: 18px; } .c21-hud { gap: 16px; } .c21-brand .c21-fm { display: none; } .c21-sim .c21-lgl { display: none; } .c21-sim .c21-shrt { display: inline; }
}
@container rf (max-width: 1400px) {
  .c21-mrev { display: none; } .c21-brand span { display: none; }
  .c21-main { grid-template-columns: 346px minmax(0, 1fr) 320px; gap: 10px; padding: 10px; }
  .c21-f { padding: 3px 6px; } .c21-cs b { font-size: 19px; } .c21-bayc { font-size: 12px; } .c21-radiob { height: 210px; } .c21-tabs button { padding: 7px 10px; } .c21-q { font-size: 16.5px; }
  .c21-clrt .x { display: none; } .c21-r3 .c21-f b { font-size: 13px; } .c21-st b { font-size: 12.5px; white-space: normal; overflow: visible; text-overflow: clip; line-height: 1.2; } .c21-dbtn { font-size: 12px; letter-spacing: 0; padding: 0 6px; gap: 4px; }
  .c21-freq .c21-lgl { display: none; } .c21-freq .c21-shrt { display: inline; } .c21-r5 .c21-lg { display: none; } .c21-r5 .c21-sm { display: inline; }
  .c21-flag { width: 24px; height: 24px; font-size: 12px; } .c21-r4 .c21-cap { width: 84px; } .c21-tower { min-height: 48px; }
}
@container rf (max-width: 1250px) {
  .c21-pendn .c21-lgl { display: none; }
  .c21-top { gap: 10px; padding: 0 10px; } .c21-topr { gap: 10px; } .c21-sim { padding-left: 10px; } .c21-sim .rf-ic { display: none; } .c21-hud { gap: 10px; } .c21-mchip { padding: 5px 10px; gap: 10px; } .c21-ro { padding: 7px 8px; } .c21-two, .c21-two.skew { grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .c21-tabs .trk { display: none; } .c21-rogrid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .c21-ro:nth-child(n+3) { border-top: 1px solid var(--c21-edge); } .c21-ro:nth-child(3) { border-left: 0; } .c21-keys { gap: 12px; }
  .c21-sh { gap: 8px; padding: 8px 10px; } .c21-sh p { white-space: normal; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; line-height: 1.25; font-size: 13px; } .c21-sh .c21-sfx, .c21-sht .c21-lgl, .c21-sh .c21-lgl { display: none; }
  .c21-sht .c21-shrt, .c21-sh .c21-shrt { display: inline; } .c21-sht button { flex: 1 1 0; padding: 7px 4px; text-align: center; } .c21-sb { padding: 12px 12px 16px; }
}
@container rf (max-height: 780px) {
  .c21-r1 { min-height: 38px; } .c21-r4 { min-height: 32px; padding: 3px 8px; } .c21-r2 { min-height: 24px; padding: 2px 9px; }
  .c21-rb { top: 90px; } .c21-radiob { height: 170px; } .c21-bay { padding: 5px 7px 6px; } .c21-bayh { margin-bottom: 4px; min-height: 20px; } .c21-strip[data-cs="RF041"] .c21-r4 { display: none; } .c21-empty { padding: 6px 10px; } .c21-rack { gap: 8px; } .c21-bays { gap: 6px; }
  .c21-atis { padding: 8px 10px; }
}
@container rf (max-height: 900px) {
  .c21-bay[data-empty] .c21-empty { display: none; } .c21-bay[data-empty] .c21-bayh { margin-bottom: 0; } .c21-bay[data-empty] .c21-bayc .cp { display: none; } .c21-bay[data-empty] .c21-bayc .ce { display: inline; }
}
@media (prefers-reduced-motion: reduce) { .c21-sweep, .c21-orbit, .c21-clr, .c21-blip::after, .c21-ld { animation: none !important; } .c21-strip, .c21-blip, .c21-tag { transition: none !important; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store || RF.store;
    var BAYS = [
      { id: 'arrivals', name: 'Arrivals', cap: 'Active runs', empty: 'Nothing flying. Resume a run here.' },
      { id: 'holding', name: 'Holding', cap: 'Stopped or held', empty: 'Nothing held.' },
      { id: 'cleared', name: 'Cleared', cap: 'Accepted into main', empty: 'Nothing accepted. Nothing merged.' },
      { id: 'goaround', name: 'Go around', cap: 'Reject a candidate', empty: '' }
    ];
    var PH = {
      'confirm-waitlist': { waitlist: 'Continue as filed', refund: 'Amend the flight plan', ask: 'Report at review' },
      'resume-or-restart': { resume: 'Resume approach', restart: 'Re-enter the pattern', discard: 'Cancel flight plan' },
      'accept-candidate': { accept: 'Cleared to land', changes: 'Hold position', reject: 'Go around' },
      'resume-41': { park: 'Hold in the stack', resume: 'Sequence behind RF042', discard: 'Cancel flight plan' },
      'save-note': { save: 'File the note', skip: 'Disregard' }
    };
    var CALL = { 'confirm-waitlist': 'RF042', 'resume-or-restart': 'RF042', 'accept-candidate': 'RF042', 'resume-41': 'RF041', 'save-note': 'NOTES' };
    var DEST = {
      'confirm-waitlist': { waitlist: { bay: 'arrivals' }, refund: { bay: 'arrivals' }, ask: { bay: 'arrivals' } },
      'resume-or-restart': { resume: { bay: 'arrivals' }, restart: { bay: 'arrivals' }, discard: { bay: 'holding', voided: true } },
      'accept-candidate': { accept: { bay: 'cleared' }, changes: { bay: 'holding' }, reject: { bay: 'goaround', voided: true } },
      'resume-41': { park: { bay: 'holding' }, resume: { bay: 'arrivals' }, discard: { bay: 'holding', voided: true } }
    };
    var UX = -0.26, UY = -0.966, RK = [46, 40.2, 34.3, 28.5, 22.7, 16.8, 11];

    var selected = 'RF042', page = 'scope', evTab = 'checks', skillFocus = '', qOpen = '', radioOpen = false;
    var pend = null, unable = null, lift = null, drag = null, lastSc = '', carry = null, stripEls = {}, stripHtmlCache = {}, lastTags = null, qAll = false, caps = {}, tiny = false;

    root.innerHTML = '<div class="c21-top"></div><div class="c21-main">' +
      '<aside class="c21-rack" aria-label="Flight strip bays"><div class="c21-tower" role="status"></div><div class="c21-bays">' + BAYS.map(function (b) {
        return '<section class="c21-bay" data-bay="' + b.id + '" aria-label="' + b.name + ' bay"><div class="c21-bayh"><b>' + b.name + '</b><kbd class="c21-kbd"></kbd><span class="c21-bayc"></span></div><div class="c21-slots"></div><div class="c21-empty">' + esc(b.empty) + '</div></section>';
      }).join('') + '</div><section class="c21-atis" aria-label="ATIS, the project brief"></section><div class="rf-sr" aria-live="polite" data-live></div></aside>' +
      '<section class="c21-center" data-page="scope"><div class="c21-tabs" role="tablist"></div><div class="c21-pages">' +
        '<div class="c21-page c21-page-scope"><div class="c21-scopewrap"><div class="c21-scope"><div class="c21-disc"><div class="c21-sweep"></div></div>' +
          '<svg class="c21-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><g class="c21-axes"></g><g class="c21-dyn"></g></svg><div class="c21-fixes"></div>' +
          '<div class="c21-rwyl2"></div><button type="button" class="c21-hold" data-c21-sel="RF041"></button><div class="c21-tag c21-tag41"></div><div class="c21-tag c21-tag42"></div><button type="button" class="c21-blip" data-c21-sel="RF042"><i></i></button></div></div><div class="c21-readout"></div></div>' +
        '<div class="c21-page c21-page-data" data-rf="evidence-view"></div><div class="c21-page c21-page-atis"></div></div>' +
        '<div class="c21-keys"><span><kbd>1</kbd>–<kbd>3</kbd> answer</span><span><kbd>S</kbd><kbd>D</kbd><kbd>A</kbd> pages</span><span><kbd>R</kbd> radio</span><span><kbd>Esc</kbd> back</span></div></section>' +
      '<aside class="c21-right"><section class="c21-clr" aria-label="Clearance request"></section><section class="c21-radio"><button type="button" class="c21-radioh" aria-expanded="false"></button><div class="c21-radiob"><div class="c21-log" data-rf="chat-thread"></div>' + ui.chatForm('Transmit to RF042').replace('rf-sendbtn" aria-label="Send">' + icon('send', 15), 'rf-sendbtn" aria-label="Transmit">' + icon('send', 15) + 'Transmit') + '</div></section></aside></div>' +
      '<div class="c21-rb" role="alertdialog" aria-label="Readback" hidden></div>';

    function q(sel, el) { return (el || root).querySelector(sel); }
    var top = q('.c21-top'), rack = q('.c21-rack'), center = q('.c21-center'), tabsEl = q('.c21-tabs'), scopeEl = q('.c21-scope'), svgDyn = q('.c21-dyn'), fixesEl = q('.c21-fixes'), rwyLbl = q('.c21-rwyl2');
    var towerEl = q('.c21-tower'), holdEl = q('.c21-hold'), tag41 = q('.c21-tag41'), tag42 = q('.c21-tag42'), blip = q('.c21-blip'), readout = q('.c21-readout'), dataEl = q('.c21-page-data'), atisPg = q('.c21-page-atis');
    var pageScope = q('.c21-page-scope'), atisEl = q('.c21-atis'), clr = q('.c21-clr'), radio = q('.c21-radio'), radioH = q('.c21-radioh'), logEl = q('.c21-log'), rb = q('.c21-rb'), live = q('[data-live]');
    var bayEls = {}; BAYS.forEach(function (b) { bayEls[b.id] = q('.c21-bay[data-bay="' + b.id + '"]'); });
    function by(arr, id) { for (var i = 0; i < arr.length; i++) if (arr[i].id === id) return arr[i]; return null; }
    function bayName(id) { return by(BAYS, id).name; }
    function say(t) { live.textContent = t; }

    /* static scope furniture: axes, compass ticks */
    (function () {
      var s = '<line class="c21-axis" x1="50" y1="3" x2="50" y2="97"/><line class="c21-axis" x1="3" y1="50" x2="97" y2="50"/>';
      for (var a = 0; a < 360; a += 10) { var r = a % 90 === 0 ? 3.2 : 1.6, rad = a * Math.PI / 180; s += '<line class="c21-tick" x1="' + (50 + 46.6 * Math.sin(rad)).toFixed(2) + '" y1="' + (50 - 46.6 * Math.cos(rad)).toFixed(2) + '" x2="' + (50 + (46.6 - r) * Math.sin(rad)).toFixed(2) + '" y2="' + (50 - (46.6 - r) * Math.cos(rad)).toFixed(2) + '"/>'; }
      q('.c21-axes').innerHTML = s;
    })();
    function R_at(t) { if (t <= 0) return RK[0]; if (t >= 6) return Math.max(0, RK[6] * (1 - (t - 6))); var i = Math.floor(t), f = t - i; return RK[i] + (RK[i + 1] - RK[i]) * f; }
    function pos(R) { return { x: 50 + R * UX, y: 50 + R * UY }; }

    /* ---------- the model of the strips ---------- */
    function items(v, noPend) {
      var d41 = by(v.decisions, 'resume-41');
      function mk(cs, d, base) {
        var dest = d.answered ? DEST[d.id][d.answered] : null;
        var it = { cs: cs, d: d, base: base, bay: dest ? dest.bay : base, voided: !!(dest && dest.voided), pending: false };
        if (!noPend && pend && pend.cs === cs) {
          it.pending = true;
          if (pend.withdraw) { it.bay = base; it.voided = false; } else { it.bay = DEST[pend.dec][pend.opt].bay; it.voided = false; }
        }
        return it;
      }
      return { RF042: mk('RF042', v.decision, v.scenario === 'interrupted' ? 'holding' : 'arrivals'), RF041: mk('RF041', d41, 'holding') };
    }
    function verdict(cs, bay, v) {
      var it = items(v, true)[cs], d = it.d, sc = v.scenario;
      if (it.voided) return { k: 'no', text: cs + ' is voided (simulated). Use Undo in the clearance panel first.' };
      if (bay === it.bay) return { k: 'same', text: 'Already here.' };
      if (d.answered) {
        if (bay === it.base) return { k: 'ok', withdraw: true, dec: d.id, text: 'Withdraw your answer and move it back.' };
        return { k: 'no', text: 'Already answered. Drop it back in ' + bayName(it.base) + ' to withdraw that answer first.' };
      }
      function ok(opt) { return { k: 'ok', dec: d.id, opt: opt, text: PH[d.id][opt] + ' = ' + by(d.options, opt).label + '.' }; }
      if (cs === 'RF041') {
        if (bay === 'arrivals') return ok('resume');
        if (bay === 'cleared') return { k: 'no', text: 'RF041 stopped at step 3. It has no candidate to accept.' };
        return { k: 'no', text: 'RF041 has no candidate to reject. Use Cancel flight plan in its request to discard it.' };
      }
      if (sc === 'running') {
        if (bay === 'holding') return { k: 'no', text: 'A live run cannot be held in this demo. Answer the request to steer it.' };
        if (bay === 'cleared') return { k: 'no', text: 'Nothing to accept yet. Checks and review have not run.' };
        return { k: 'no', text: 'There is no candidate to reject yet.' };
      }
      if (sc === 'interrupted') {
        if (bay === 'arrivals') return ok('resume');
        if (bay === 'cleared') return { k: 'no', text: 'Checks never finished. An unverified candidate cannot be accepted.' };
        return { k: 'no', text: 'There is no finished candidate to reject. Use Cancel flight plan to discard the run.' };
      }
      return bay === 'cleared' ? ok('accept') : (bay === 'holding' ? ok('changes') : ok('reject'));
    }

    /* ---------- strips ---------- */
    function flagBtn(s) { return '<button type="button" class="c21-flag ' + (s.applied ? 'is-applied' : 'is-avail') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + (s.applied ? ', applied' : ', available') + '" title="' + esc(s.name) + (s.applied ? ' (applied)' : ' (available, not applied)') + '">' + esc(s.mono) + '</button>'; }
    function stripHtml(v, it) {
      var is42 = it.cs === 'RF042', r = v.run, o = v.older, d = it.d;
      var title = is42 ? r.title : o.title, mdl = is42 ? v.models.active : o.model;
      var needs = is42 && !d.answered && !it.pending, ans = d.answered && !it.pending ? by(d.options, d.answered) : null;
      var stateTxt = is42 ? r.statusLabel : 'Interrupted ' + o.stoppedAgo;
      var rem = '';
      function two(lg, sm) { return '<span><span class="c21-lg">' + esc(lg) + '</span><span class="c21-sm">' + esc(sm) + '</span></span>'; }   // the narrow rack keeps the stamp and its note on one line
      if (it.pending) rem = '<span class="c21-stamp amb">Awaiting readback</span>' + two('Nothing has changed yet.', 'Not changed yet.');
      else if (it.voided) rem = '<span class="c21-stamp red">Void</span>' + two(PH[d.id][d.answered] + '. Simulated.', 'Simulated.');
      else if (ans) rem = '<span class="c21-stamp">' + esc(PH[d.id][d.answered]) + '</span>' + two('Simulated. Nothing was saved or merged.', 'Simulated.');
      else if (it.cs === 'RF041' && d.answered === 'resume') rem = '<span class="c21-stamp">Queued</span>' + two('Behind RF042. Simulated.', 'Simulated.');
      var h = '<button type="button" class="c21-grip" data-c21-grip="' + it.cs + '" aria-label="Move ' + it.cs + ' to another bay. Press Enter to pick it up."' + (it.voided ? ' tabindex="-1"' : '') + '>' + icon('grip', 16) + (needs ? '<span class="c21-stub" aria-hidden="true">' + (d.blocking ? 'Needs you' : 'Request') + '</span>' : '') + '</button><div class="c21-sbody">';
      h += '<div class="c21-r c21-r1"><div class="c21-f c21-cs"><i>Callsign</i><b>' + it.cs + '</b></div>';
      h += is42 ? '<button type="button" class="c21-f c21-freq" data-rf="model" data-act="model-info" aria-haspopup="dialog" aria-label="Writer channel: ' + esc(mdl.name) + '. Open model details."><i><span class="c21-lgl">Writer channel</span><span class="c21-shrt">Writer</span></i><b>' + esc(mdl.name) + '</b></button>'
        : '<div class="c21-f c21-freq"><i><span class="c21-lgl">Writer channel</span><span class="c21-shrt">Writer</span></i><b>' + esc(mdl.name) + '</b></div>';
      h += '<button type="button" class="c21-dbtn" data-rf-open="evidence" data-c21-data="' + it.cs + '">' + icon('evidence', 15) + 'Data block</button></div>';
      h += '<div class="c21-r c21-r2"><em>IMPL</em><span>' + esc(title) + '</span></div>';
      h += '<div class="c21-r c21-r3"><div class="c21-f"><i>Fix</i><b' + (is42 ? ' data-rf="step"' : '') + '>' + (is42 ? r.stepNo : o.stepNo) + '/7 ' + esc(is42 ? r.step.short : o.steps[o.stepNo - 1].short) + '</b></div>' +
        '<div class="c21-f"><i>Elapsed</i><b' + (is42 ? ' data-rf="elapsed"' : '') + '>' + esc(is42 ? r.elapsedText : o.elapsedText) + '</b></div><div class="c21-f c21-st"><i>State</i><b title="' + esc(stateTxt) + '">' + esc(stateTxt) + '</b></div></div>';
      if (is42) {
        var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
        h += '<div class="c21-r c21-r4"><span class="c21-grp"><span class="c21-cap">Applied <b>' + ap.length + '</b></span>' + ap.map(flagBtn).join('') + '</span><span class="c21-grp"><span class="c21-cap">Available <b>' + av.length + '</b></span>' + av.map(flagBtn).join('') + '</span></div>';
      } else h += '<div class="c21-r c21-r4"><span class="c21-grp"><span class="c21-cap">Skills</span><span class="c21-note">Not recorded for this run.</span></span></div>';
      if (rem) h += '<div class="c21-r c21-r5">' + rem + '</div>';
      h += '</div>';
      return h;
    }
    function placeStrips(v) {
      var its = items(v), firsts = {}, order = ['RF042', 'RF041'];
      order.forEach(function (cs) {
        if (!stripEls[cs]) { var el = ctx.doc.createElement('article'); el.className = 'c21-strip'; el.setAttribute('data-cs', cs); el.setAttribute('role', 'group'); stripEls[cs] = el; }
        firsts[cs] = (carry && carry.cs === cs) ? carry.rect : (stripEls[cs].parentNode ? stripEls[cs].getBoundingClientRect() : null);
      });
      carry = null;
      var counts = {};
      order.forEach(function (cs) {
        var it = its[cs], el = stripEls[cs], html = stripHtml(v, it);
        var ae = root.getRootNode().activeElement, fk = ae && el.contains(ae) ? (ae.getAttribute('data-c21-grip') ? 'grip' : ae.getAttribute('data-skill') ? 'skill:' + ae.getAttribute('data-skill') : ae.getAttribute('data-c21-data') ? 'data' : '') : '';
        if (stripHtmlCache[cs] !== html) { el.innerHTML = html; stripHtmlCache[cs] = html; }
        el.setAttribute('data-tone', it.voided ? 'void' : (it.bay === 'holding' ? 'hold' : 'arr'));
        el.setAttribute('data-need', cs === 'RF042' && !it.d.answered && !it.pending ? (it.d.blocking ? 'blk' : 'adv') : '');
        el.classList.toggle('is-sel', selected === cs); el.classList.toggle('is-pend', it.pending); el.classList.toggle('is-lift', !!(lift && lift.cs === cs));
        el.setAttribute('aria-label', cs + ', ' + (cs === 'RF042' ? v.run.title : v.older.title) + ', in ' + bayName(it.bay) + (it.voided ? ', voided' : ''));
        var slot = q('.c21-slots', bayEls[it.bay]), idx = counts[it.bay] || 0; counts[it.bay] = idx + 1;
        if (slot.children[idx] !== el) slot.insertBefore(el, slot.children[idx] || null);
        if (fk && !ctx.static) { var tgt = fk === 'grip' ? q('.c21-grip', el) : fk === 'data' ? q('.c21-dbtn', el) : q('[data-skill="' + fk.slice(6) + '"]', el); if (tgt) tgt.focus({ preventScroll: true }); }
      });
      // FLIP: strips that moved glide to their new bay
      order.forEach(function (cs) {
        var el = stripEls[cs], f = firsts[cs]; if (!f) return;
        var l = el.getBoundingClientRect(), s = ctx.scale() || 1, dx = (f.left - l.left) / s, dy = (f.top - l.top) / s;
        if (Math.abs(dx) + Math.abs(dy) < 3) return;
        el.style.transition = 'none'; el.style.transform = 'translate(' + dx + 'px,' + dy + 'px)'; void el.offsetWidth; el.style.transition = ''; el.style.transform = '';
      });
      BAYS.forEach(function (b) { var none = !(counts[b.id] || 0); q('.c21-empty', bayEls[b.id]).hidden = !none || !b.empty; bayEls[b.id].toggleAttribute('data-empty', none && !!b.empty); });
    }
    function paintBays(v) {
      var cs = drag ? drag.cs : (lift ? lift.cs : null), hotId = drag ? drag.hot : (lift ? lift.bay : null), tk = 'idle', tx = '';
      rack.toggleAttribute('data-drag', !!drag); rack.toggleAttribute('data-aim', !!lift);
      BAYS.forEach(function (b, i) {
        var el = bayEls[b.id], cap = q('.c21-bayc', el), kb = q('.c21-kbd', el), vd = cs ? verdict(cs, b.id, v) : null, text = b.cap, vk = '';
        kb.textContent = String(i + 1);
        if (vd) { vk = vd.k; text = vd.k === 'no' ? 'Unable' : (vd.k === 'same' ? 'Here now' : 'Release here'); }
        else if (unable && unable.bay === b.id) text = 'Unable';
        if (vd || (unable && unable.bay === b.id)) cap.textContent = text; else cap.innerHTML = '<span class="cp">' + esc(b.cap) + '</span><span class="ce">' + esc(b.empty) + '</span>';
        el.setAttribute('data-v', vk);
        el.classList.toggle('is-hot', !!(cs && hotId === b.id));
        el.classList.toggle('is-unable', !!(!cs && unable && unable.bay === b.id));
      });
      if (pend) { tk = 'pend'; tx = '<b>Readback pending.</b> Nothing has changed yet. Confirm it, or say again to send the strip back.'; }
      else if (cs) {
        var hv = hotId ? verdict(cs, hotId, v) : null;
        tk = hv ? hv.k : 'idle';
        if (lift) tx = '<b>' + cs + ' picked up.</b> Arrow keys choose a bay, Enter drops it, Esc cancels. ' + (hv ? '<b>' + bayName(hotId) + ':</b> ' + (hv.k === 'no' ? 'Unable. ' : '') + esc(hv.text) : '');
        else tx = hv ? (hv.k === 'no' ? '<b>Unable.</b> ' : (hv.k === 'ok' ? '<b>Drop in ' + bayName(hotId) + ':</b> ' : '')) + esc(hv.text) : '<b>Dragging ' + cs + '.</b> Move over a bay to see what a drop would do.';
      } else if (unable) { tk = 'no'; tx = '<b>Unable.</b> ' + esc(unable.text); }
      else tx = '<b>Tower.</b> Drag a strip into a bay to resume, hold or accept it. Every move asks for a readback first.';
      towerEl.innerHTML = tx; towerEl.setAttribute('data-k', tk);
    }

    /* ---------- scope ---------- */
    function scopeRender(v) {
      var r = v.run, sc = v.scenario, its = items(v), accepted = r.status === 'accepted', hold = its.RF041;
      var ans = items(v, true).RF042.d.answered, held = sc === 'ready' && ans === 'changes';   // committed answer only, never the readback preview
      var t = accepted ? 7 : (sc === 'running' ? 3.4 : (sc === 'interrupted' ? 4.15 : 6)), R = R_at(t), p = pos(R), p1 = pos(RK[0]);
      var tone = held ? 'stop' : (accepted || sc === 'ready' ? 'ok' : (sc === 'interrupted' ? 'stop' : 'live')), svg = '', fx = '', void42 = its.RF042.voided;
      if (void42) tone = 'void';
      v.steps.forEach(function (s, k) { svg += '<circle class="c21-ring s-' + s.state + '" cx="50" cy="50" r="' + RK[k] + '"/>'; });
      svg += '<line class="c21-flown is-' + (tone === 'live' ? 'live' : tone) + '" x1="' + p1.x.toFixed(2) + '" y1="' + p1.y.toFixed(2) + '" x2="' + p.x.toFixed(2) + '" y2="' + p.y.toFixed(2) + '"/>';
      if (!accepted) svg += '<line class="c21-ahead" x1="' + p.x.toFixed(2) + '" y1="' + p.y.toFixed(2) + '" x2="50" y2="50"/>';
      var ang = Math.atan2(UY, UX) * 180 / Math.PI;
      svg += '<g transform="rotate(' + ang.toFixed(1) + ' 50 50)"><rect class="c21-rwy' + (accepted || (sc === 'ready' && !ans) ? ' is-lit' : '') + '" x="42.5" y="48.6" width="15" height="2.8" rx=".4"/><line class="c21-rwyl" x1="44" y1="50" x2="56" y2="50"/></g>';
      var holdOn = !hold.voided;
      v.steps.forEach(function (s, k) {
        var P = pos(RK[k]); svg += '<polygon class="c21-fix s-' + s.state + '" points="' + P.x.toFixed(2) + ',' + (P.y - 1.3).toFixed(2) + ' ' + (P.x + 1.15).toFixed(2) + ',' + (P.y + .9).toFixed(2) + ' ' + (P.x - 1.15).toFixed(2) + ',' + (P.y + .9).toFixed(2) + '"/>';
        var off = 4.6, note = s.state === 'current' ? ' <em>now</em>' : (s.state === 'stopped' ? ' <em>stopped</em>' : '');
        fx += '<span class="c21-fx s-' + s.state + '" style="left:' + (P.x + off).toFixed(2) + '%;top:' + P.y.toFixed(2) + '%"><i>' + s.n + '</i>' + esc(s.short) + note + '</span>';
      });
      svgDyn.innerHTML = svg; fixesEl.innerHTML = fx;
      var rl = pos(0); rwyLbl.style.left = '56%'; rwyLbl.style.top = '50.5%';
      rwyLbl.innerHTML = 'Runway MAIN<small>' + esc(v.project.baseCommit) + ' · ' + v.project.baseChecks + ' checks pass</small>';
      blip.className = 'c21-blip is-' + (tone === 'live' ? 'live' : tone) + (selected === 'RF042' ? ' is-sel' : '');
      blip.style.left = p.x + '%'; blip.style.top = p.y + '%'; blip.setAttribute('aria-label', 'RF042 ' + r.statusLabel + ', fix ' + r.stepNo + ' of 7. Select its strip.');
      tag42.className = 'c21-tag c21-tag42 is-' + (tone === 'live' ? 'live' : tone);
      var l3 = void42 ? (sc === 'ready' ? 'go-around (simulated)' : 'cancelled (simulated)') : accepted ? 'landed (simulated)' : held ? 'held (simulated)' :
        (sc === 'running' ? 'writing waitlist.py' : (sc === 'interrupted' ? (ans === 'resume' || ans === 'restart' ? ans + ' (simulated)' : 'stopped at ' + r.lastRecorded.at) : 'on final approach'));
      caps.RF042 = l3; caps.RF041 = hold.d.answered === 'resume' ? 'queued behind RF042' : 'rate limit, ' + v.older.stoppedAgo;
      tag42.innerHTML = '<b>RF042</b><span class="c21-tx2"><span data-rf="elapsed">' + esc(r.elapsedText) + '</span></span>';
      var hp = { x: 50 - RK[2] * 0.74, y: 50 + RK[2] * 0.67 }; holdEl.hidden = tag41.hidden = !holdOn;
      holdEl.style.left = hp.x + '%'; holdEl.style.top = hp.y + '%'; holdEl.className = 'c21-hold' + (selected === 'RF041' ? ' is-sel' : '');
      holdEl.setAttribute('aria-label', 'RF041 holding on the ring of fix 3, stopped ' + v.older.stoppedAgo + '. Select its strip.');
      holdEl.innerHTML = '<div class="c21-orbit"><i></i></div>';
      tag41.className = 'c21-tag c21-tag41 is-stop';
      tag41.innerHTML = '<svg class="c21-brk" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12h5l3-7 4 14 3-7h5"/></svg><b>RF041</b><span class="c21-tx2">holding</span>';
      var S0 = scopeEl.offsetWidth; if (S0) { if (S0 < 470) tiny = true; else if (S0 > 490) tiny = false; pageScope.classList.toggle('is-tiny', tiny); }   // a small scope gets the callsign-only chip and a tighter data block header (the margin stops it flipping while resizing)
      lastTags = { v: v, p: p, p1: p1, hp: hp, tone: tone, accepted: accepted, holdOn: holdOn }; placeTags(lastTags);
    }
    /* The rings are part of the picture, so a callout plate cannot dodge all of them. Each plate is put (by scoring a grid of real pixel positions) where it hides no current or stopped ring,
       has no ring running tangent to an edge, stays clear of the rim, covers no fix label, runway or blip, and rarely sits on the route; a leader line joins it to its blip. */
    function placeTags(g) {
      var S = scopeEl.offsetWidth; if (!S) return;
      var cx = S / 2, cy = S / 2, rim = S * 0.485 - 14, rings = RK.map(function (k) { return k * S / 100; }), hi = [], labels = [], blips = [], route = [];
      g.v.steps.forEach(function (s, k) { if (s.state === 'current' || s.state === 'stopped') hi.push(k); });
      function box(e) { return { x: e.offsetLeft, y: e.offsetTop - e.offsetHeight / 2, w: e.offsetWidth, h: e.offsetHeight }; }
      [].forEach.call(fixesEl.children, function (e) { labels.push(box(e)); }); labels.push(box(rwyLbl)); labels.push({ x: cx - S * 0.04, y: cy - S * 0.085, w: S * 0.08, h: S * 0.17 });
      var b = { x: g.p.x * S / 100, y: g.p.y * S / 100 }, a = { x: g.p1.x * S / 100, y: g.p1.y * S / 100 }, hc = { x: g.hp.x * S / 100, y: g.hp.y * S / 100 }, hr = S * 0.04 + 5;
      var pts = rings.map(function (R) { var a2 = []; for (var t = 0; t < 90; t++) a2.push(cx + R * Math.cos(t / 90 * 6.2832), cy + R * Math.sin(t / 90 * 6.2832)); return a2; });
      blips.push({ x: b.x - 19, y: b.y - 19, w: 38, h: 38 }); RK.forEach(function (k) { var fp = pos(k); blips.push({ x: fp.x * S / 100 - 8, y: fp.y * S / 100 - 8, w: 16, h: 16 }); });   // the fix triangles on the route if (g.holdOn) blips.push({ x: hc.x - hr, y: hc.y - hr, w: hr * 2, h: hr * 2 });
      for (var i = 0; i <= 30; i++) { route.push({ x: a.x + (b.x - a.x) * i / 30, y: a.y + (b.y - a.y) * i / 30 }); if (!g.accepted) route.push({ x: b.x + (cx - b.x) * i / 30, y: b.y + (cy - b.y) * i / 30 }); }
      function hits(r, list, pad) { for (var j = 0; j < list.length; j++) { var o = list[j]; if (r.x < o.x + o.w + pad && r.x + r.w + pad > o.x && r.y < o.y + o.h + pad && r.y + r.h + pad > o.y) return true; } return false; }
      function near(r, pt) { return { x: Math.max(r.x, Math.min(pt.x, r.x + r.w)), y: Math.max(r.y, Math.min(pt.y, r.y + r.h)) }; }
      function put(tag, anchor, r0, cls) {
        var w = tag.offsetWidth, h = tag.offsetHeight, best = null, bc = 1e9, bhb = 0; if (!w) return 0;
        for (var y = 4; y + h <= S - 4; y += 6) for (var x = 4; x + w <= S - 4; x += 6) {
          var r = { x: x, y: y, w: w, h: h }, fx = Math.max(Math.abs(x - cx), Math.abs(x + w - cx)), fy = Math.max(Math.abs(y - cy), Math.abs(y + h - cy)), mx = Math.hypot(fx, fy);
          if (mx > rim || hits(r, labels, 8) || hits(r, blips, 6)) continue;
          var mn = Math.hypot(Math.max(x - cx, 0, cx - (x + w)), Math.max(y - cy, 0, cy - (y + h))), c = 0, hb = 0, nr = near(r, anchor), d = Math.hypot(nr.x - anchor.x, nr.y - anchor.y);
          rings.forEach(function (R, k) {
            var on = hi.indexOf(k) >= 0;
            if ((R >= mn && R <= mx && (R - mn < 9 || mx - R < 9)) || (!(R >= mn && R <= mx) && (Math.abs(R - mn) < 8 || Math.abs(R - mx) < 8)) || (on && R >= mn && R <= mx)) hb += on ? 10 : 1;   // a ring grazing an edge, or the current/stopped ring hidden at all
            if (R >= mn && R <= mx) {   // the ring runs behind the plate: charge for how much of it is hidden, much more for the current or stopped ring, and for a ring that only grazes an edge
              var n = 0, arr = pts[k]; for (var u = 0; u < arr.length; u += 2) if (arr[u] > x - 2 && arr[u] < x + w + 2 && arr[u + 1] > y - 2 && arr[u + 1] < y + h + 2) n++;
              c += (on ? 60 : 4) + n * 2 * Math.PI * R / 90 * (on ? 2.4 : 0.12); if (R - mn < 9 || mx - R < 9) c += on ? 120 : 60;
            } else if (Math.abs(R - mn) < 8 || Math.abs(R - mx) < 8) c += on ? 60 : 55;
          });
          for (var q2 = 0; q2 < route.length; q2++) if (route[q2].x > x - 5 && route[q2].x < x + w + 5 && route[q2].y > y - 5 && route[q2].y < y + h + 5) c += 10;
          for (var s2 = 1; s2 <= 8; s2++) { var lp = { x: anchor.x + (nr.x - anchor.x) * s2 / 8, y: anchor.y + (nr.y - anchor.y) * s2 / 8 }; if (hits({ x: lp.x, y: lp.y, w: 0, h: 0 }, labels, 3) && !(lp.x >= x && lp.x <= x + w && lp.y >= y && lp.y <= y + h)) c += 35; }
          c += Math.max(0, d - 24) * 1.1; if (c < bc) { bc = c; best = r; bhb = hb; }
        }
        if (!best) return 1;
        tag.style.left = best.x + 'px'; tag.style.top = best.y + 'px'; labels.push(best);
        var e = near(best, anchor), L = Math.hypot(e.x - anchor.x, e.y - anchor.y);
        if (L > r0 + 6) { var sx = anchor.x + (e.x - anchor.x) * r0 / L, sy = anchor.y + (e.y - anchor.y) * r0 / L; svgDyn.insertAdjacentHTML('beforeend', '<line class="c21-ld ' + cls + '" x1="' + (sx / S * 100).toFixed(2) + '" y1="' + (sy / S * 100).toFixed(2) + '" x2="' + (e.x / S * 100).toFixed(2) + '" y2="' + (e.y / S * 100).toFixed(2) + '"/>'); }
        return bhb;
      }
      var base = labels.length;
      function pass(short) {   // the full chip carries the clock; if it cannot keep clear of the current or stopped ring, the callsign-only chip is tried
        scopeEl.classList.toggle('is-short', short); labels.length = base; [].forEach.call(svgDyn.querySelectorAll('.c21-ld'), function (e) { e.parentNode.removeChild(e); });
        return put(tag42, b, 17, g.tone === 'live' ? '' : 'is-' + g.tone) + (g.holdOn ? put(tag41, hc, hr - 3, 'is-stop') : 0);
      }
      var short0 = tiny, bad = pass(short0);
      if (!short0 && bad) { var bad2 = pass(true); if (bad2 >= bad) pass(false); }
    }
    function readoutRender(v) {
      var e = v.evidence, cells, is42 = selected === 'RF042', o = v.older;
      function ico(ok) { return icon(ok ? 'check' : 'dashed', 14); }
      if (is42) {
        var cs = e.checks.candidate, rv = e.review;
        cells = [
          { k: 'Checks', v: cs.status === 'pass' ? cs.passed + ' of ' + cs.total + ' pass' : (cs.status === 'pending' ? 'Not run yet' : 'Never finished'), s: cs.status === 'pass' ? '41 of 41 pass on main' : (cs.status === 'pending' ? 'Start at step 5' : 'Stopped at step 5'), ok: cs.status === 'pass' },
          { k: 'Proof of fix', v: e.proof.statusLabel, s: e.proof.after.recorded ? 'Fails on main, passes here' : 'Fails on main. After: ' + (sc() === 'interrupted' ? 'not recorded' : 'not yet'), ok: e.proof.status === 'demonstrated' },
          { k: 'Review', v: rv.statusLabel, s: rv.status === 'not_started' ? v.models.reviewer.name + ' reviews, not asked yet' : 'Reviewed by ' + v.models.reviewer.name, ok: rv.status !== 'not_started' },
          { k: 'Diff', v: v.diff.totals.files + ' of 6 files', s: v.diff.partial ? 'Partial, still writing' : RF.fmt.signed(v.diff.totals.add, v.diff.totals.del) + (rv.status === 'not_started' ? ', not yet reviewed' : ', reviewed by ' + rv.reviewer), ok: false, neutral: true }
        ];
      } else {
        cells = [{ k: 'Checks', v: 'None recorded', s: 'Stopped before step 5', ok: false }, { k: 'Proof of fix', v: 'Not recorded', s: 'Stopped at step 3', ok: false }, { k: 'Review', v: 'Not reached', s: 'Step 6 never started', ok: false },
          { k: 'Diff', v: 'Half a change', s: o.diff.path + ' ' + RF.fmt.signed(o.diff.add, o.diff.del), ok: false }];
      }
      readout.innerHTML = '<div class="c21-rohead"><span><b>' + selected + '</b> · ' + esc(caps[selected] || '') + '</span><button type="button" class="c21-ropen" data-rf-open="evidence" data-c21-data="' + selected + '">' + icon('evidence', 15) + 'Open data block' + icon('chevron-right', 14) + '</button></div><div class="c21-rogrid">' + cells.map(function (c) { return '<div class="c21-ro ' + (c.ok ? 'ok' : (c.neutral ? 'neu' : 'no')) + '"><span class="c21-cap">' + c.k + '</span><b>' + (c.ok ? ico(true) : '') + '<span>' + esc(c.v) + '</span></b><small>' + nb(c.s) + '</small></div>'; }).join('') + '</div>';
    }
    function sc() { return ctx.view().scenario; }
    /* escapes a sentence and keeps the model names in it from breaking at their hyphen */
    function nb(t) { var v = ctx.view(), h = esc(t); [v.models.active.name, v.models.reviewer.name].forEach(function (n) { h = h.split(esc(n)).join('<span class="c21-nb">' + esc(n) + '</span>'); }); return h; }

    /* ---------- centre pages ---------- */
    function tabsRender(v) {
      var T = [['scope', 'Scope', 'play'], ['data', 'Data block', 'evidence'], ['atis', 'ATIS', 'project']];
      tabsEl.innerHTML = T.map(function (t) { return '<button type="button" role="tab" data-c21-page="' + t[0] + '" aria-selected="' + (page === t[0]) + '"' + (t[0] === 'data' ? ' data-rf-open="evidence"' : '') + '>' + icon(t[2], 15) + t[1] + '</button>'; }).join('') +
        '<span class="trk">' + (page === 'scope' ? 'Each ring is one of the seven steps' : 'Tracking <b>' + selected + '</b>') + '</span>';
      center.setAttribute('data-page', page);
    }
    function evHtml(v) {
      var is42 = selected === 'RF042', e = v.evidence, o = v.older, h = '', body = '';
      h += '<div class="c21-sh"><h2>' + selected + '</h2><p>' + esc(is42 ? v.run.title : o.title) + '<span class="c21-sfx"> · data block</span></p><button type="button" data-c21-page="scope" aria-label="Back to scope">' + icon('chevron-left', 14) + '<span class="c21-lgl">Back to scope</span><span class="c21-shrt">Scope</span></button></div>';
      if (!is42) {
        body = '<p class="c21-verdict t-stop">' + esc(o.evidence) + '</p><div class="c21-two skew"><div><h4>Last recorded</h4><p>' + esc(o.lastRecorded) + '</p><h4>Cause</h4><p>' + esc(o.cause) + '</p><h4>Steps</h4><ol class="c21-steps">' + o.steps.map(function (s) {
          return '<li><span>' + s.n + ' ' + esc(s.short) + (s.state === 'done' ? ', done' : (s.state === 'stopped' ? ', stopped here' : ', not reached')) + '</span></li>'; }).join('') + '</ol></div><div><h4>Half a change: ' + esc(o.diff.path) + '</h4><div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(o.diff.path) + '</code><span class="rf-diff-stat"><b class="a">+' + o.diff.add + '</b> <b class="d">−' + o.diff.del + '</b></span><span class="rf-diff-partial">unfinished</span></div>' +
          o.diff.lines.map(function (l) { var k = l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx'); return '<div class="rf-dl ' + k + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div><p>Line numbers were not recorded for this run.</p></div></div>' +
          '<h4>Flight log</h4><ol class="c21-flog nost">' + o.events.map(function (ev, i, a) { return '<li' + (i === a.length - 1 ? ' class="is-last"' : '') + '><time>' + RF.fmt.clock(ev.t * 1000) + '</time><span>' + esc(ev.text) + '</span></li>'; }).join('') + '</ol>';
        return h + '<div class="c21-sb">' + body + '</div>';
      }
      h += '<div class="c21-sht" role="tablist">' + [['checks', 'Checks', 'Checks'], ['diff', 'Diff (' + v.diff.totals.files + ' of 6 files)', 'Diff'], ['proof', 'Proof and review', 'Proof'], ['log', 'Flight log', 'Log']].map(function (t) { return '<button type="button" role="tab" data-c21-ev="' + t[0] + '" aria-label="' + esc(t[1]) + '" aria-selected="' + (evTab === t[0]) + '"><span class="c21-lgl">' + esc(t[1]) + '</span><span class="c21-shrt">' + t[2] + '</span></button>'; }).join('') + '</div>';
      if (evTab === 'checks') body = '<p class="c21-verdict t-' + e.verdict.tone + '">' + esc(e.verdict.text) + '</p><div class="c21-pair"><div><i>On main</i><b>' + esc(e.checks.base.label) + '</b></div><div><i>On the candidate</i><b>' + esc(e.checks.candidate.label) + '</b></div></div>' + ui.testRows(v) + '<p style="margin-top:8px;color:var(--rf-muted);font-size:12.5px">Showing the 8 checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p><h4>Numbers</h4>' + ui.metrics(v);
      else if (evTab === 'log') body = '<p class="c21-verdict t-' + v.tone + '">' + esc(v.run.sentence) + '</p><ol class="c21-flog">' + v.run.events.map(function (ev, i, a) { var last = i === a.length - 1; return '<li' + (last ? ' class="is-last"' : '') + '><time>' + esc(ev.at) + '</time><span class="st">' + ev.step + '</span><span>' + esc(ev.text) + (last ? ' <em>Last recorded</em>' : '') + '</span></li>'; }).join('') + '</ol><p style="margin-top:8px;color:var(--rf-muted);font-size:12.5px">Times are elapsed time since the run started.</p>';
      else if (evTab === 'diff') body = '<p>' + esc(v.diff.note) + ' Pick a skill flag to see which hunks it shaped.</p><div class="c21-flags"><span class="c21-cap">Shaped by</span>' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="c21-flag" data-c21-focus="' + esc(s.id) + '" aria-pressed="' + (skillFocus === s.id) + '" title="' + esc(s.name) + '">' + esc(s.mono) + '</button>'; }).join('') + (skillFocus ? '<span class="c21-note">' + esc(by(v.skills, skillFocus).name) + '</span>' : '') + '</div>' + ui.diffAll(v, { why: true, highlight: skillFocus });
      else {
        var b = e.behavior;
        body = '<div class="c21-two"><div><h4>Proof of fix · ' + esc(e.proof.statusLabel) + '</h4><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p><h4>Independent review · ' + esc(e.review.statusLabel) + '</h4><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started. ' + nb(v.models.reviewer.name) + ' has not been asked yet.') + '</p><h4>Safety and scope</h4><p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p></div>' +
          '<div><h4>What a traveler sees</h4><p>' + esc(b.request) + '</p><div class="c21-ba bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
          (b.after ? '<div class="c21-ba good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div class="c21-ba"><b>On the candidate: not recorded</b>' + esc(b.afterNote) + '</div>') + '</div></div>';
      }
      return h + '<div class="c21-sb">' + body + '</div>';
    }
    function atisHtml(v) {
      var b = v.brief, fl = v.files.filter(function (f) { return f.status; });
      return '<div class="c21-sheet"><div class="c21-sh"><h2>ATIS</h2><p>' + esc(v.project.name) + ' · ' + esc(v.project.tagline) + ' · main ' + esc(v.project.baseCommit) + '</p><button type="button" data-c21-page="scope">' + icon('chevron-left', 14) + 'Back to scope</button></div><div class="c21-sb">' +
        '<p class="c21-lead">' + esc(b.request) + '</p><div class="c21-two"><div><h4>Goal</h4><p>' + esc(b.goal) + '</p><h4>Constraints</h4><ul class="dots">' + b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><h4>Done when</h4><ul class="dots">' + b.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        '<div><h4>Notes</h4>' + v.notes.map(function (n) { return '<div class="c21-note-row"><span class="c21-kind ' + n.kind + '">' + (n.kind === 'issue' ? 'known issue' : n.kind) + '</span><div>' + esc(n.text) + '<p>' + esc(n.source) + '</p></div></div>'; }).join('') +
        '<h4>Files this run touches</h4>' + fl.map(function (f) { return '<div class="c21-frow"><code>' + esc(f.path) + '</code><span>' + (f.status === 'planned' ? 'planned, not written' : (f.status === 'older' ? 'run #41, half a change' : (f.isNew ? 'new ' : '') + '+' + f.add + ' −' + f.del)) + '</span></div>'; }).join('') + '</div></div></div></div>';
    }
    /* A re-render keeps the reader's place only while the content is the same page (same run, tab and scenario). A different page opens at the top. */
    function keepScroll(el, html, key) {
      var s = el.querySelector('.c21-sb'), st = s && el.getAttribute('data-ck') === key ? s.scrollTop : 0;
      el.innerHTML = html; el.setAttribute('data-ck', key);
      var n = el.querySelector('.c21-sb'); if (n) n.scrollTop = st;
    }
    function atisCardRender(v) {
      var b = v.brief, nr = b.constraints.length + ' rules', nd = b.done.length + ' done-when checks';
      atisEl.innerHTML = '<h3>' + icon('project', 16) + 'ATIS<span style="font:600 12.5px var(--rf-font);letter-spacing:0;text-transform:none;color:var(--rf-muted)">' + esc(v.project.name) + '</span><button type="button" data-c21-page="atis">Open brief</button></h3>' +
        '<div class="c21-atisb"><p class="c21-atisreq">' + esc(b.request) + '</p><div data-drop="2" data-label="' + esc(nr) + '"><span class="c21-cap">Rules of the field</span><ul>' + b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        '<div data-drop="1" data-label="' + esc(nd) + '"><span class="c21-cap">Done when</span><ul>' + b.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><p class="c21-atism" hidden></p></div>';
      fitAtis();
    }
    /* The card shows as much of the brief as its box can hold, whole sections only: Done when goes first, then the rules, then the request itself; a line says what moved to the full brief. Nothing is ever cut mid-line. */
    function fitAtis() {
      var body = q('.c21-atisb', atisEl); if (!body || !body.clientHeight) return;
      var more = q('.c21-atism', body), req = q('.c21-atisreq', body), parts = [].slice.call(body.querySelectorAll('[data-drop]')).sort(function (a, c) { return a.getAttribute('data-drop') - c.getAttribute('data-drop'); });
      function fits() { return body.scrollHeight <= body.clientHeight + 1; }
      function labels(n) { return parts.slice(0, n).map(function (x) { return x.getAttribute('data-label'); }).reverse(); }
      function state(n, note, noReq) {
        req.hidden = !!noReq; parts.forEach(function (x, i) { x.hidden = i < n; }); req.style.marginBottom = (n >= parts.length && !note) ? '0' : '';
        more.hidden = !(note && (n || noReq)); if (!more.hidden) more.textContent = (noReq ? ['The request'].concat(labels(n)) : labels(n)).join(', ').replace(/, ([^,]*)$/, ' and $1') + ' are in the brief.';
        return fits();
      }
      for (var n = 0; n <= parts.length; n++) { if (state(n, true) || (n && state(n, false))) return; }
      if (state(parts.length, true, true) || state(parts.length, false, true)) return;
      more.hidden = true;   // a card too short for even the pointer keeps its heading and the Open brief button
    }

    /* ---------- clearance request ---------- */
    function optBtn(d, o, idx) {
      var chosen = d.answered === o.id, pd = pend && pend.dec === d.id && pend.opt === o.id && !pend.withdraw;
      return '<button type="button" class="c21-opt' + (o.recommended ? ' is-rec' : '') + (chosen ? ' is-chosen' : '') + (pd ? ' is-pend' : '') + '" data-rf="option" data-k="o-' + d.id + o.id + '" data-c21-opt="' + esc(o.id) + '" data-decision="' + esc(d.id) + '" aria-pressed="' + chosen + '">' +
        (idx !== undefined ? '<kbd>' + (idx + 1) + '</kbd>' : '<span class="c21-rad" aria-hidden="true"></span>') + '<span class="c21-say">' + esc(PH[d.id][o.id]) + '</span><span class="c21-plain">' + esc(o.label) + (o.recommended ? '<em>recommended</em>' : '') + '</span><span class="c21-hint">' + esc(o.hint) + '</span></button>';
    }
    /* Same markup as ui.checklist, plus a .keep mark on the review row: at compact height its value (the caveat) stays visible. */
    function checklistHtml(d) {
      if (!d.checklist) return '';
      return '<ul class="rf-checklist" data-rf="checklist">' + d.checklist.map(function (c) {
        return '<li class="' + (c.ok ? 'ok' : 'no') + (/review/i.test(c.label) ? ' keep' : '') + '">' + icon(c.ok ? 'check' : 'x', 14) + '<b>' + esc(c.label) + '</b><span>' + esc(c.detail) + '</span></li>';
      }).join('') + '</ul>';
    }
    /* Fit the clearance panel to the room it has: add f1..f4 (see the CSS) one at a time until nothing scrolls. Works at any size, with or without the radio open. */
    function fitClr() {
      if (!clr.clientHeight && !clr.scrollHeight) return;
      var base = clr.className.replace(/\s*\bf[1-4]\b/g, ''), lv = 0;
      for (; lv <= 4; lv++) { clr.className = base + (lv ? ' f' + [1, 2, 3, 4].slice(0, lv).join(' f') : ''); if (clr.scrollHeight <= clr.clientHeight + 1) break; }
      moreCue();
    }
    function moreCue() { if (!clr.clientHeight) return; clr.classList.toggle('can-scroll', clr.scrollHeight - clr.clientHeight - clr.scrollTop > 6); }
    function revealQueue() {   // an opened queue block scrolls fully into the clearance panel, but never pushes its own row out of view
      var qb = q('.c21-qb', clr); if (!qb) return;
      var a = ctx.rectOf(qb), c = ctx.rectOf(clr), over = (a.y + a.h) - (c.y + c.h) + 18, room = (a.y - c.y) - 46;
      if (over > 0 && room > 0) clr.scrollTop += Math.min(over, room);
      moreCue();
    }
    function ansLine(d) { return d.answered ? '<p class="c21-ans" data-rf="answered">' + esc(d.answeredOption.consequence) + ' <button type="button" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>' : ''; }
    function clrRender(v) {
      var d = v.decision, ae = root.getRootNode().activeElement, fk = ae && clr.contains(ae) ? ae.getAttribute('data-k') : '';
      var st = clr.scrollTop;
      clr.className = 'c21-clr' + (d.answered ? ' is-done' : (d.blocking ? '' : ' is-adv'));
      var h = '<header class="c21-clrh"><span class="c21-clrt">' + (d.answered ? 'Request answered' : 'Clearance<span class="x"> request</span>') + '</span><span class="c21-clrb' + (d.blocking && !d.answered ? '' : ' adv') + '">' + (d.answered ? 'Answered' : d.blocking ? 'Blocking' : 'Not blocking') + '</span></header>';
      h += '<div data-rf="decision" data-decision="' + esc(d.id) + '"><div class="c21-from"><b>RF042</b> requests · ' + esc(d.due) + '</div><p class="c21-q">' + esc(d.question) + '</p>' + (d.checklist ? '' : '<p class="c21-why">' + esc(d.why) + '</p>') + checklistHtml(d) +
        '<div class="c21-opts" role="group" aria-label="Options">' + d.options.map(function (o, i) { return optBtn(d, o, i); }).join('') + '</div>' + ansLine(d) + '</div>';
      var rest = v.decisions.slice(1);
      var qs = !!(qAll || qOpen);
      h += '<div class="c21-queue' + (qs ? ' is-open' : '') + '"><div class="c21-qhd"><span class="c21-cap">Also waiting · ' + rest.filter(function (x) { return !x.answered; }).length + '</span><button type="button" class="c21-qtoggle" data-c21-qall aria-expanded="' + qs + '">' + (qs ? 'Hide' : 'Show') + icon(qs ? 'chevron-up' : 'chevron-down', 14) + '</button></div>' + rest.map(function (x) {
        var open = qOpen === x.id;
        return '<div class="c21-qrow" data-decision="' + esc(x.id) + '"><button type="button" class="c21-qh" data-c21-q="' + esc(x.id) + '" data-k="q-' + esc(x.id) + '" aria-expanded="' + open + '"><span class="c21-qtag">' + (x.answered ? 'Answered' : 'Later') + '</span><span class="c21-qq">' + esc(x.question) + '</span>' + icon(open ? 'chevron-up' : 'chevron-down', 14) + '</button>' +
          (open ? '<div class="c21-qb"><p>' + esc(x.why) + '</p><div class="c21-opts">' + x.options.map(function (o) { return optBtn(x, o); }).join('') + '</div>' + ansLine(x) + '</div>' : '') + '</div>';
      }).join('') + '</div>';
      h += '<div class="c21-more" aria-hidden="true">' + icon('chevron-down', 18) + '</div>';
      clr.innerHTML = h; clr.scrollTop = st; fitClr();
      if (fk && !ctx.static) { var t = q('[data-k="' + fk + '"]', clr); if (t) t.focus({ preventScroll: true }); }
    }

    /* ---------- radio ---------- */
    function logFade() { logEl.classList.toggle('is-scrolled', logEl.scrollTop > 2); }   // older lines fade out at the top instead of being cut mid-line
    function radioRender(v) {
      var n = v.chat.messages.length;
      radio.classList.toggle('is-open', radioOpen); q('.c21-right').classList.toggle('radio-open', radioOpen); radioH.setAttribute('aria-expanded', radioOpen);
      radioH.innerHTML = '<i class="led"></i>' + icon('chat', 16) + '<b>Radio</b><span>' + (radioOpen ? 'Open. Tower to RF042.' : 'Standby. ' + n + ' in the log.') + '</span>' + icon(radioOpen ? 'chevron-down' : 'chevron-up', 15);
      logEl.innerHTML = v.chat.messages.map(function (m) {
        var me = m.who === 'you';
        return '<div class="c21-tx ' + (me ? 'me' : '') + '"><b>' + (me ? 'TOWER &gt; RF042' : 'RF042 &gt; TOWER') + '<time>' + esc(m.at) + (m.simulated ? ' · simulated' : '') + '</time></b><p>' + esc(m.text) + '</p></div>';
      }).join('');
      if (radioOpen) logEl.scrollTop = logEl.scrollHeight;
      logFade(); fitClr();
    }

    /* ---------- top bar ---------- */
    function topRender(v) {
      var r = v.run, m = v.models, st = r.step.state === 'stopped' ? ' · stopped' : '';
      top.innerHTML = '<div class="c21-brand"><svg width="30" height="30" viewBox="0 0 30 30" fill="none" stroke="#6fd6e8" stroke-width="1.8" aria-hidden="true"><circle cx="15" cy="15" r="12.5"/><circle cx="15" cy="15" r="7" stroke-dasharray="2 3"/><path d="M15 15L24 8" stroke="#ffb02e" stroke-width="2.2" stroke-linecap="round"/><circle cx="15" cy="15" r="1.6" fill="#6fd6e8"/></svg><div><b>RockFlow Tower</b><span>' + esc(v.project.name) + '<span class="c21-fm"> · field main ' + esc(v.project.baseCommit) + '</span></span></div></div>' +
        '<div class="c21-hud">' + ui.statusChip(v) + '<span class="c21-hudf"><i>Fix</i><span data-rf="step">' + r.stepNo + ' of 7 · ' + esc(r.step.short) + st + '</span></span><span class="c21-hudf"><i>Elapsed</i><b class="c21-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</b></span></div>' +
        '<div class="c21-sim" role="note">' + icon('info', 15) + '<span><b>Simulation only</b><i><span class="c21-lgl">Nothing merged, saved or sent.</span><span class="c21-shrt">Nothing merged or sent.</span></i></span></div>' +
        '<div class="c21-topr"><button type="button" class="c21-mchip" data-rf="model" data-act="model-info" aria-haspopup="dialog" aria-label="Writer channel: ' + esc(m.active.name) + '. Reviewer channel: ' + esc(m.reviewer.name) + '. Open model details.">' + icon('model', 18) + '<span class="c21-mseg"><i>Writer channel</i><b>' + esc(m.active.name) + '</b></span><span class="c21-mseg c21-mrev"><i>Reviewer channel</i><b>' + esc(m.reviewer.name) + '</b></span></button><span class="c21-pendn" aria-label="' + v.pendingCount + ' requests waiting">' + v.pendingCount + ' requests<span class="c21-lgl"> waiting</span></span></div>';
    }

    /* ---------- readback ---------- */
    function rbRender(v) {
      if (!pend) { rb.hidden = true; rb.innerHTML = ''; return; }
      var d = by(v.decisions, pend.dec), o = pend.withdraw ? null : by(d.options, pend.opt), call = CALL[pend.dec];
      var sayT = pend.withdraw ? 'Withdraw the clearance' : PH[pend.dec][pend.opt], plain = pend.withdraw ? 'Undo your answer?' : o.label + '?';
      var hint = pend.withdraw ? 'The strip goes back where it was and the request is open again. ' + d.question : o.hint;
      var was = rb.hidden; rb.hidden = false;
      rb.innerHTML = '<h3>Readback · ' + esc(call) + '</h3><p class="say">' + esc(call) + ', ' + esc(sayT.toLowerCase()) + '.</p><p class="plain">' + esc(plain) + '</p><p class="hint">' + esc(hint) + '</p><p class="sim">' + esc(RF.copy.sim) + '</p>' +
        '<div class="btns"><button type="button" class="go" data-c21-rb="go">Confirm readback<kbd>Enter</kbd></button><button type="button" class="back" data-c21-rb="no">Say again<kbd>Esc</kbd></button></div>';
      if (was && !ctx.static) q('.go', rb).focus({ preventScroll: true });
    }
    function askReadback(p) { pend = p; unable = null; lift = null; var v = ctx.view(); say('Readback: ' + CALL[p.dec] + ', ' + (p.withdraw ? 'withdraw' : PH[p.dec][p.opt]) + '. Press Enter to confirm or Escape to cancel.'); render(v); }
    function refocus(cs) { if (cs && !ctx.static && stripEls[cs]) { var g = q('.c21-grip', stripEls[cs]); if (g) g.focus({ preventScroll: true }); } }
    function confirmPend() {
      var p = pend; if (!p) return; pend = null;
      var r; if (p.withdraw) { store.clearAnswer(p.dec); r = { ok: true, reason: 'Withdrawn. The answer was undone.' }; } else r = store.answer(p.dec, p.opt);
      ctx.toast(r.reason, r.ok ? '' : 'warn'); say(r.reason); render(ctx.view()); refocus(p.cs);
    }
    function cancelPend() { if (!pend) return; var cs = pend.cs; pend = null; say('Cancelled. Nothing changed.'); render(ctx.view()); refocus(cs); }

    /* ---------- render ---------- */
    function render(v) {
      if (v.scenario !== lastSc) {
        if (lastSc) { pend = null; lift = null; drag = null; unable = null; Object.keys(stripEls).forEach(function (k) { stripEls[k].classList.remove('is-drag'); stripEls[k].style.transform = ''; }); }
        lastSc = v.scenario;
      }
      topRender(v); placeStrips(v); paintBays(v); tabsRender(v); scopeRender(v); readoutRender(v); atisCardRender(v);
      keepScroll(dataEl, '<div class="c21-sheet">' + evHtml(v) + '</div>', selected + '|' + evTab + '|' + v.scenario); keepScroll(atisPg, atisHtml(v), v.scenario);
      clrRender(v); radioRender(v); rbRender(v);
    }

    /* ---------- pointer: drag strips between bays ---------- */
    function hotBay(pt) { var best = null; BAYS.forEach(function (b) { var r = ctx.rectOf(bayEls[b.id]); if (pt.x >= r.x && pt.x <= r.x + r.w && pt.y >= r.y - 4 && pt.y <= r.y + r.h + 4) best = b.id; }); return best; }
    ctx.drag(rack, {
      selector: '.c21-strip',
      start: function (e, p0, el) {
        if (pend || el.getAttribute('data-tone') === 'void') return false;
        var btn = e.target.closest && e.target.closest('button'); if (btn && !btn.classList.contains('c21-grip')) return false;
        var er = ctx.rectOf(el); el.style.transformOrigin = Math.round(p0.x - er.x) + 'px ' + Math.round(p0.y - er.y) + 'px';
        drag = { cs: el.getAttribute('data-cs'), hot: null }; unable = null; lift = null; el.classList.add('is-drag'); paintBays(ctx.view());
      },
      move: function (m) {
        if (!drag) return;
        m.target.style.transform = 'translate(' + m.dx + 'px,' + m.dy + 'px) rotate(-1.5deg) scale(.95)';
        var h = hotBay({ x: m.x, y: m.y }); if (h !== drag.hot) { drag.hot = h; paintBays(ctx.view()); }
      },
      end: function (m) {
        var el = m.target, v = ctx.view();
        if (!drag) { el.classList.remove('is-drag'); el.style.transform = ''; return; }
        var cs = drag.cs, bay = drag.hot; drag = null;
        if (!m.moved) { el.classList.remove('is-drag'); selected = cs; render(v); return; }
        var rect = el.getBoundingClientRect(), vd = bay ? verdict(cs, bay, v) : null;
        el.classList.remove('is-drag'); el.style.transform = '';
        if (vd && vd.k === 'ok') { carry = { cs: cs, rect: rect }; askReadback({ cs: items(v)[cs].cs, bay: bay, dec: vd.dec, opt: vd.opt, withdraw: !!vd.withdraw }); return; }
        if (vd && vd.k === 'no') { unable = { bay: bay, text: vd.text }; say('Unable. ' + vd.text); }
        paintBays(v);
      }
    });

    /* ---------- clicks ---------- */
    root.addEventListener('click', function (e) {
      var T = e.target.closest ? e.target : null; if (!T) return;
      var b;
      if ((b = T.closest('[data-c21-rb]'))) { if (b.getAttribute('data-c21-rb') === 'go') confirmPend(); else cancelPend(); return; }
      if (T.closest('.c21-rb')) return;
      if ((b = T.closest('[data-c21-opt]'))) {
        var dec = b.getAttribute('data-decision'), opt = b.getAttribute('data-c21-opt'), cs = CALL[dec] === 'NOTES' ? null : CALL[dec];
        if (pend) pend = null; lift = null; unable = null; askReadback({ cs: cs, dec: dec, opt: opt, withdraw: false }); return;
      }
      if (T.closest('[data-c21-qall]')) { qAll = !(qAll || qOpen); if (!qAll) qOpen = ''; clrRender(ctx.view()); if (qAll) revealQueue(); return; }
      if ((b = T.closest('[data-c21-q]'))) { var id = b.getAttribute('data-c21-q'); qOpen = qOpen === id ? '' : id; clrRender(ctx.view()); if (qOpen) revealQueue(); return; }
      if (T.closest('[data-act]')) return;      // kernel actions (skill and model popovers, undo) are handled for us
      if ((b = T.closest('[data-c21-data]'))) { selected = b.getAttribute('data-c21-data'); page = 'data'; render(ctx.view()); return; }
      if ((b = T.closest('[data-c21-page]'))) { page = b.getAttribute('data-c21-page'); render(ctx.view()); return; }
      if ((b = T.closest('[data-c21-ev]'))) { evTab = b.getAttribute('data-c21-ev'); render(ctx.view()); return; }
      if ((b = T.closest('[data-c21-focus]'))) { var f = b.getAttribute('data-c21-focus'); skillFocus = skillFocus === f ? '' : f; render(ctx.view()); return; }
      if ((b = T.closest('[data-c21-sel]'))) { selected = b.getAttribute('data-c21-sel'); render(ctx.view()); return; }
      if (T.closest('.c21-radioh')) { radioOpen = !radioOpen; radioRender(ctx.view()); if (radioOpen && !ctx.static) { var inp = q('.c21-radiob input'); if (inp) inp.focus({ preventScroll: true }); } return; }
    });

    /* ---------- keyboard ---------- */
    function aim(delta, abs) {
      var i = BAYS.map(function (b) { return b.id; }).indexOf(lift.bay); i = abs !== undefined ? abs : (i + delta + BAYS.length) % BAYS.length;
      lift.bay = BAYS[i].id; paintBays(ctx.view()); var vd = verdict(lift.cs, lift.bay, ctx.view()); say(bayName(lift.bay) + '. ' + (vd.k === 'no' ? 'Unable. ' : '') + vd.text);
    }
    function dropLift() {
      var cs = lift.cs, bay = lift.bay, v = ctx.view(), vd = verdict(cs, bay, v);
      if (vd.k === 'same') { lift = null; say('Dropped where it was.'); render(v); return; }
      if (vd.k === 'no') { unable = { bay: bay, text: vd.text }; say('Unable. ' + vd.text); paintBays(v); return; }
      lift = null; askReadback({ cs: cs, bay: bay, dec: vd.dec, opt: vd.opt, withdraw: !!vd.withdraw });
    }
    ctx.onKey(function (e) {
      var t = e.target, typing = t && /input|textarea/i.test(t.tagName), isBtn = t && t.tagName === 'BUTTON', v = ctx.view();
      if (e.key === 'Escape') {
        if (pend) { cancelPend(); e.preventDefault(); } else if (lift) { lift = null; say('Cancelled.'); render(v); e.preventDefault(); } else if (page !== 'scope') { page = 'scope'; render(v); e.preventDefault(); } else if (radioOpen) { radioOpen = false; radioRender(v); e.preventDefault(); }
        return;
      }
      if (typing) return;
      if (pend) { if (e.key === 'Enter' && !isBtn) { confirmPend(); e.preventDefault(); } return; }
      var g = t && t.getAttribute && t.getAttribute('data-c21-grip');
      if (g && (e.key === 'Enter' || e.key === ' ')) {
        e.preventDefault(); selected = g;
        if (!lift) { if (stripEls[g].getAttribute('data-tone') === 'void') { ctx.toast('Voided (simulated). Use Undo in the clearance panel first.', 'warn'); return; } lift = { cs: g, bay: items(v)[g].bay }; unable = null; render(v); say('Picked up ' + g + '. Arrow keys choose a bay, Enter drops it, Escape cancels.'); var gr = q('.c21-grip', stripEls[g]); if (gr) gr.focus({ preventScroll: true }); }
        else dropLift();
        return;
      }
      if (lift) {
        if (/^Arrow(Right|Down)$/.test(e.key)) { aim(1); e.preventDefault(); } else if (/^Arrow(Left|Up)$/.test(e.key)) { aim(-1); e.preventDefault(); }
        else if (/^[1-4]$/.test(e.key)) { aim(0, parseInt(e.key, 10) - 1); e.preventDefault(); }
        return;
      }
      if (isBtn && (e.key === 'Enter' || e.key === ' ')) return;
      var k = e.key.toLowerCase();
      if (/^[1-3]$/.test(k)) { var o = v.decision.options[parseInt(k, 10) - 1]; if (o) { askReadback({ cs: 'RF042', dec: v.decision.id, opt: o.id, withdraw: false }); e.preventDefault(); } }
      else if (k === 's') { page = 'scope'; render(v); } else if (k === 'd') { page = 'data'; render(v); } else if (k === 'a') { page = 'atis'; render(v); }
      else if (k === 'r') { radioOpen = !radioOpen; radioRender(v); if (radioOpen && !ctx.static) { var inp = q('.c21-radiob input'); if (inp) inp.focus({ preventScroll: true }); } e.preventDefault(); }
    });
    clr.addEventListener('scroll', moreCue); logEl.addEventListener('scroll', logFade);
    if (typeof ResizeObserver !== 'undefined' && !ctx.static) {
      var right = q('.c21-right'), ro = new ResizeObserver(function (es) {
        es.forEach(function (en) { if (en.target === right) fitClr(); else if (en.target === atisEl) fitAtis(); else if (en.target === scopeEl && lastTags) scopeRender(ctx.view()); });
      });
      ro.observe(right); ro.observe(atisEl); ro.observe(scopeEl); ctx.onDispose(function () { ro.disconnect(); });
    }
    ctx.subscribe(render);
  }
});
