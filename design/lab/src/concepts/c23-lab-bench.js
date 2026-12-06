/* c23 Lab Bench. Family 5, Wildcards.
   Metaphor: a working bench. Skills are vials in a rack: drag one into the run's flask to queue it for the next run (run #42 keeps what it has).
   The flask's liquid level is the run's progress. The model is a rotary dial that picks the NEXT run's model. Evidence is five glass slides you
   slide under a microscope, and a focus knob moves between coarse, medium and fine. The decision is a notebook page you tick and then sign.
   Way back: Esc (sheet, wide microscope, older flask), drag a vial back to the rack, the Undo link on a signed page, the Coarse detent. */
RF.register({
  id: 'c23', n: 23, family: 'wild', name: 'Lab Bench',
  oneLine: 'Skills are vials you drag into the run’s flask, the model is a dial, evidence is slides under a focus-knob microscope.',
  howItWorks: 'The run is a flask whose liquid level is its progress, with each applied skill a coloured layer. Drag a vial from the rack into the flask to queue it for the next run, or turn the dial to choose the next model. Slides slide under the microscope, and the focus knob moves from a summary to per-check and per-hunk detail. The decision is a notebook page: tick a protocol, then sign it.',
  tryThis: [
    'Drag the Release note vial from the rack into the flask. The flask glows, the vial is marked queued, and run #42 keeps its five layers.',
    'Click the cracked flask on the back shelf: run #41 comes forward while run #42 stays on the shelf and in the top rail. Esc puts it back.',
    'Click the Diff slide, then drag the Focus knob (or press the + key) from Coarse to Fine. It blurs between detents, then snaps into focus.',
    'Drag the brass dial toward Ember-XL, then toward Quill-M and watch the dial refuse a reviewer-only model. Then tick a protocol in the notebook and sign it.'
  ],
  bestFor: 'Shaping the next run by hand (skills, model) while examining evidence at exactly the depth you want.',
  tradeoff: 'The metaphor spends room on glassware, so long diffs and the step list get less space than in a plain panel layout.',
  visual: 'Pale sage bench, stainless frames, tinted glassware, black label tape, brass dial, graph-paper notebook. Gill Sans type.',
  accent: '#2aa7a0',
  modules: {
    chat: 'The notebook’s Margin notes tab. Closed by default; the tab shows the message count.',
    model: 'The brass dial at the front left. Its readout names the writer and the reviewer; click the readout for details.',
    skills: 'Vial rack on the left. Click any vial for its label card; drag one into the flask to queue it.',
    project: 'Clipboard on the back shelf. Click it to pull the full project sheet (brief, notes, files) over the bench.',
    run: 'The flask in the centre (level is progress), the rail on top (status, step, clock) and a hanging tag.',
    evidence: 'Microscope on the right: five slides, a focus knob, and Widen the view for a bigger look.',
    decisions: 'The notebook along the bottom. Tick a protocol, then sign. The Queue tab holds the other decisions.'
  },
  css: `
.rf-root { --rf-bg: #d9e3dc; --rf-surface: #fbfcfa; --rf-wash: #eef3ef; --rf-wash2: #dfe8e2; --rf-fg: #18262a; --rf-muted: #4a5d58; --rf-line: #b3c2bb; --rf-accent: #17736e; --rf-on-accent: #fff;
  --rf-ok: #2a7a49; --rf-warn: #94600a; --rf-bad: #b0392c; --rf-live: #1c6aa8; --rf-pop-bg: #fcfdfb;
  --rf-font: "Gill Sans", "Gill Sans MT", Calibri, Carlito, sans-serif; --rf-mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --c23-ink: #18262a; --c23-steel: #c8ced3; --c23-brass: #b8893b; --c23-teal: #2aa7a0; --c23-tape: #1b1d20; }
.rf-app { display: grid; grid-template-columns: 300px minmax(0, 1fr) 560px; grid-template-rows: 46px minmax(0, 1fr) 270px; gap: 10px; padding: 0 10px 10px;
  background: radial-gradient(ellipse 70% 60% at 48% 32%, #e9f0ea 0%, #d9e3dc 60%, #ced9d1 100%); font-size: 14px; }
.rf-app > * { min-width: 0; min-height: 0; }
.c23-tape { display: inline-block; background: var(--c23-tape); color: #fff; font: 600 12px/1 var(--rf-mono); padding: 5px 8px 5px; border-radius: 2px; letter-spacing: .01em; white-space: nowrap; }
.c23-sub { font-size: 12.5px; color: var(--rf-muted); } .c23-wbtn { margin-left: auto; display: flex; }
.c23-head { display: flex; align-items: center; gap: 10px; min-height: 26px; }
.c23-panel { position: relative; border-radius: 12px; background: rgba(255, 255, 255, .42); box-shadow: inset 0 0 0 2px #bfc8cd, 0 1px 0 rgba(255, 255, 255, .7); padding: 10px 12px; }

/* top rail */
.c23-bar { grid-column: 1 / -1; margin: 0 -10px; padding: 0 16px; display: flex; align-items: center; gap: 22px; background: linear-gradient(#d9dee1, #c6ccd1); border-bottom: 1px solid #a3adb3; box-shadow: 0 1px 0 rgba(255, 255, 255, .6) inset; }
.c23-brand { display: flex; align-items: baseline; gap: 10px; white-space: nowrap; } .c23-brand b { font-size: 17px; letter-spacing: .01em; } .c23-brand span { font-weight: 600; } .c23-brand code { font-size: 12px; color: var(--rf-muted); }
.c23-ticker { flex: 1 1 auto; display: flex; align-items: center; gap: 14px; justify-content: center; white-space: nowrap; min-width: 0; overflow: hidden; }
.c23-bar .rf-status { background: #fff; padding: 3px 11px 3px 9px; border-radius: 999px; box-shadow: inset 0 0 0 1.5px currentColor; font-size: 13.5px; }
.c23-bar .rf-status.t-live { color: #1c6aa8; } .c23-bar .rf-status.t-ok { color: #1f6e3f; } .c23-bar .rf-status.t-stop { color: #a3321f; }
.c23-clk { display: inline-flex; align-items: baseline; gap: 7px; font-size: 12.5px; color: var(--rf-muted); } .c23-clk b { font: 700 19px/1 var(--rf-font); color: var(--c23-ink); font-variant-numeric: tabular-nums; letter-spacing: .02em; }
.c23-simtag { flex: 0 1 auto; min-width: 0; font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; text-align: right; overflow: hidden; text-overflow: ellipsis; }

/* skill rack */
.c23-rack { grid-column: 1; grid-row: 2; display: flex; flex-direction: column; gap: 4px; padding: 10px 10px 8px; overflow: hidden; }
.c23-rack.is-drop { box-shadow: inset 0 0 0 3px var(--c23-teal), 0 0 0 4px rgba(42, 167, 160, .25); }
.c23-grp { display: flex; align-items: center; gap: 8px; margin: 6px 0 2px; font-size: 12.5px; font-weight: 700; color: var(--rf-muted); } .c23-grp::after { content: ''; flex: 1; height: 0; border-top: 2px dotted #9bb0a8; }
.c23-vials { display: grid; gap: 3px; }
.c23-vial { display: grid; grid-template-columns: 64px minmax(0, 1fr) 14px; gap: 0 8px; align-items: center; width: 100%; height: 45px; padding: 0 8px; border-radius: 9px; background: rgba(255, 255, 255, .5); cursor: grab; touch-action: none; transition: background .15s, opacity .15s, box-shadow .15s; }
.c23-vial:hover { background: #fff; box-shadow: 0 0 0 1.5px var(--vc); } .c23-vial.is-lifted { opacity: .35; }
.c23-vial > span:not(.c23-tube) { display: block; min-width: 0; line-height: 1.2; }
.c23-grip { color: #8da39b; opacity: .85; } .c23-vial:hover .c23-grip { color: var(--c23-ink); }
.c23-vname, .c23-vcap { display: block; } .c23-vname { font-weight: 700; font-size: 13.2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c23-vcap { font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c23-vial.st-queued .c23-vcap, .c23-vial.st-leaving .c23-vcap { color: #7a4d00; font-weight: 700; }
.c23-tube { position: relative; display: block; width: 64px; height: 26px; border: 2px solid rgba(37, 66, 59, .6); border-left-width: 6px; border-left-color: #2a3633; border-radius: 3px 13px 13px 3px; background: rgba(255, 255, 255, .6); overflow: hidden; }
.c23-tube::after { content: ''; position: absolute; left: 6px; right: 12px; top: 3px; height: 3px; border-radius: 2px; background: rgba(255, 255, 255, .8); }
.c23-fill { position: absolute; right: 0; top: 0; bottom: 0; width: 80%; background: var(--vc); transition: width .5s cubic-bezier(.3, .8, .2, 1); }
.c23-tube em { position: absolute; left: 18px; top: -1px; bottom: -1px; width: 28px; display: grid; place-items: center; background: var(--c23-tape); color: #fff; font: 600 12px/1 var(--rf-mono); }
.st-flask .c23-fill { width: 12%; opacity: .85; } .st-queued .c23-tube, .st-leaving .c23-tube { border-style: dashed; border-left-style: solid; } .st-leaving .c23-fill { width: 38%; opacity: .6; }
.st-queued { box-shadow: inset 0 0 0 2px var(--vc); background: #fff; }
.c23-rackfoot { margin-top: auto; padding-top: 6px; font-size: 12.5px; line-height: 1.35; color: var(--rf-muted); border-top: 2px dotted #9bb0a8; }
.c23-ghost { position: absolute; left: 0; top: 0; z-index: 50; pointer-events: none; display: flex; align-items: center; gap: 8px; padding: 5px 10px 5px 6px; border-radius: 10px; background: #fff; box-shadow: 0 10px 26px rgba(24, 38, 42, .35), 0 0 0 2px var(--vc); font-weight: 700; font-size: 13.5px; transform: translate(-999px, -999px); }
.c23-ghost .c23-tube { width: 60px; }

/* model dial */
.c23-dialbox { grid-column: 1; grid-row: 3; display: flex; flex-direction: column; gap: 6px; padding: 10px 10px 10px; }
.c23-dialwrap { display: grid; grid-template-columns: minmax(0, 1fr) 112px minmax(0, 1fr); grid-template-rows: 1fr 1fr; height: 126px; align-items: center; column-gap: 4px; }
.c23-stop b { white-space: nowrap; } .c23-stop { display: grid; gap: 0; padding: 3px 6px; border-radius: 6px; line-height: 1.2; font-size: 12.5px; color: var(--rf-fg); } .c23-stop b { font-size: 13px; } .c23-stop small { font-size: 12px; color: var(--rf-muted); }
.c23-stop.l { text-align: right; justify-items: end; } .c23-stop:hover { background: rgba(255, 255, 255, .7); }
.c23-stop.is-next { background: var(--c23-tape); color: #fff; } .c23-stop.is-next small { color: #cfe3de; } .c23-stop.is-near { box-shadow: 0 0 0 2px var(--c23-brass); }
.c23-stop[aria-disabled="true"] b { font-weight: 600; }
.c23-knob { grid-column: 2; grid-row: 1 / 3; width: 112px; height: 112px; align-self: center; border-radius: 50%; cursor: grab; touch-action: none; position: relative; } .c23-knob:active { cursor: grabbing; }
.c23-knob svg { display: block; width: 112px; height: 112px; overflow: visible; }
.c23-needle { transition: transform .45s cubic-bezier(.3, 1.5, .5, 1); } .c23-knob.is-drag .c23-needle { transition: none; }
.c23-knob.shake { animation: c23-shake .4s; } @keyframes c23-shake { 20% { transform: translateX(-4px); } 40% { transform: translateX(4px); } 60% { transform: translateX(-3px); } 80% { transform: translateX(2px); } }
.c23-readout { display: grid; gap: 1px; padding: 6px 10px; border-radius: 4px; background: var(--c23-tape); color: #fff; font: 600 12px/1.5 var(--rf-mono); text-align: left; } .c23-readout:hover { background: #2c3033; }
.c23-readout span { display: flex; gap: 8px; } .c23-readout i { font-style: normal; color: #9fb7b1; min-width: 78px; font-weight: 400; } .c23-readout b { color: #fff; }
.c23-readout .nx b { color: #ffd98a; }

/* flask zone */
.c23-zone { grid-column: 2; grid-row: 2; position: relative; display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 8px; border-radius: 12px; transition: box-shadow .2s, background .2s; }
.c23-zone.is-drop { background: rgba(42, 167, 160, .14); box-shadow: 0 0 0 3px var(--c23-teal); }
.c23-shelf { display: flex; gap: 10px; height: 76px; position: relative; padding-bottom: 6px; } .c23-shelf::after { content: ''; position: absolute; left: 0; right: 0; bottom: 0; height: 6px; border-radius: 3px; background: linear-gradient(#b9c2c7, #9aa5ac); }
.c23-clip { flex: 0 0 262px; display: grid; align-content: center; gap: 2px; padding: 6px 12px 4px 14px; text-align: left; border-radius: 6px 6px 0 0; background: #f7f6ee; box-shadow: inset 0 0 0 1.5px #b9b49a; position: relative; min-width: 0; }
.c23-cl-h { display: flex; align-items: center; gap: 8px; min-width: 0; }
.c23-clip::before { content: ''; position: absolute; left: 50%; top: -4px; width: 46px; height: 10px; margin-left: -23px; border-radius: 3px; background: linear-gradient(#bfc6cb, #8d979e); }
.c23-clip { line-height: 1.3; } .c23-clip b { font-size: 14.5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c23-cl-g { font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c23-clip u, .c23-back u { font-size: 12.5px; color: var(--rf-accent); font-weight: 700; white-space: nowrap; text-underline-offset: 3px; } .c23-clip:hover u, .c23-back:hover u { color: #0d4f4b; }
.c23-clip:hover { background: #fff; }
.c23-back { flex: 1; display: flex; align-items: center; gap: 10px; padding: 0 12px 0 8px; text-align: left; border-radius: 6px 6px 0 0; min-width: 0; align-self: stretch; } .c23-back:hover { background: rgba(255, 255, 255, .55); }
.c23-back > span:not(.c23-mini) { display: grid; min-width: 0; line-height: 1.25; flex: 1; } .c23-back .sh { display: none; } .c23-back b { font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c23-back small { font-size: 12.5px; color: var(--rf-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } 
.c23-mini { width: 38px; height: 50px; flex: none; }
.c23-stage { position: relative; min-height: 0; padding: 4px 34px 0 108px; display: flex; justify-content: center; }
.c23-stage > .c23-tape { position: absolute; left: 4px; top: 6px; }
.c23-flask { --lvl: .5; position: relative; height: 100%; aspect-ratio: 360 / 470; max-width: 100%; }
.c23-svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
.c23-led { fill: #8d9ca0; transition: fill .4s; } .c23-flask[data-st="running"] .c23-led { fill: #3b8fd9; } .c23-flask[data-st="ready"] .c23-led, .c23-flask[data-st="accepted"] .c23-led { fill: #2fae6a; } .c23-flask[data-st="stopped"] .c23-led { fill: #d9503e; }
.c23-glass { fill: none; stroke: #55736b; stroke-width: 3; stroke-linejoin: round; } .c23-shine { fill: none; stroke: #fff; stroke-width: 6; stroke-linecap: round; opacity: .55; }
.c23-leader { stroke: #8da39b; stroke-width: 1.5; stroke-dasharray: 2 4; fill: none; } .c23-tick { stroke: #3a5750; stroke-width: 2; fill: none; }
.c23-liq { transform-origin: 0 420px; transform: scaleY(var(--lvl)); transition: transform 1s cubic-bezier(.3, .8, .2, 1); } .c23-band { transition: fill .6s; }
.c23-wavey { transform: translateY(calc(150px + (1 - var(--lvl)) * 270px)); transition: transform 1s cubic-bezier(.3, .8, .2, 1); } .c23-wave { transition: fill .6s; animation: c23-wv 3.4s linear infinite; animation-play-state: paused; }
@keyframes c23-wv { to { transform: translateX(-120px); } }
.c23-flask[data-st="running"] .c23-wave, .c23-flask[data-st="running"] .c23-bub { animation-play-state: running; }
.c23-bubbles { opacity: 0; transition: opacity .4s; } .c23-flask[data-st="running"] .c23-bubbles { opacity: 1; }
.c23-bub { fill: rgba(255, 255, 255, .6); animation: c23-rise 2.8s ease-in infinite; animation-play-state: paused; animation-delay: var(--d, 0s); }
@keyframes c23-rise { 0% { transform: translateY(0); opacity: 0; } 15% { opacity: .85; } 100% { transform: translateY(calc(var(--lvl) * -230px)); opacity: 0; } }
.c23-flask[data-st="stopped"] .c23-liq, .c23-flask[data-st="stopped"] .c23-wavey { filter: saturate(.5) brightness(.96); }
.c23-crack { fill: none; stroke: #1b1d20; stroke-width: 3.4; stroke-linecap: round; stroke-linejoin: round; opacity: 0; transition: opacity .5s; } .c23-flask[data-st="stopped"] .c23-crack, .c23-flask[data-old] .c23-crack { opacity: .85; }
.c23-stopper { opacity: 0; transform: translateY(-44px); transition: transform .6s cubic-bezier(.3, 1.3, .5, 1), opacity .3s; } .c23-flask[data-st="ready"] .c23-stopper, .c23-flask[data-st="accepted"] .c23-stopper { opacity: 1; transform: translateY(0); }
.c23-steps { position: absolute; inset: 0; pointer-events: none; }
.c23-steps li { position: absolute; right: calc(100% + 14px); top: var(--y); transform: translateY(-50%); display: flex; align-items: center; gap: 6px; font-size: 13px; white-space: nowrap; color: var(--rf-muted); }
.c23-steps i { width: 10px; height: 10px; border-radius: 50%; border: 2px solid #8da39b; flex: none; } .c23-steps b { font-weight: 700; margin-right: 2px; }
.c23-steps .s-done { color: var(--c23-ink); } .c23-steps .s-done i { background: #1f9a93; border-color: #1f9a93; }
.c23-steps .s-current { color: var(--c23-ink); font-weight: 700; } .c23-steps .s-current i { background: #fff; border-color: #1c6aa8; box-shadow: 0 0 0 3px rgba(28, 106, 168, .3); }
.c23-steps .s-stopped { color: #a3321f; font-weight: 700; } .c23-steps .s-stopped i { background: #b0392c; border-color: #b0392c; }
.c23-tapes { position: absolute; inset: 0; pointer-events: none; }
.c23-ltape { position: absolute; left: calc(50% + var(--z, 0) * var(--zs, 0px)); top: calc((420 - var(--lvl) * 270 * (var(--i) + .5) / var(--n)) / 470 * 100%); transform: translate(-50%, -50%); transition: top 1s cubic-bezier(.3, .8, .2, 1); pointer-events: auto;
  background: var(--c23-tape); color: #fff; font: 600 12px/1 var(--rf-mono); padding: 5px 9px; border-radius: 2px; box-shadow: 0 0 0 2px var(--vc); cursor: pointer; }
.c23-qd { top: calc((420 - var(--lvl) * 270 - 22 - var(--j) * 28) / 470 * 100%); background: #fff; color: var(--c23-ink); box-shadow: none; border: 2px dashed var(--vc); padding: 3px 8px; animation: c23-bob 2.4s ease-in-out infinite; } @keyframes c23-bob { 50% { margin-top: -3px; } } .c23-qd:hover { background: #fff; }
.c23-ltape:hover { background: #000; } span.c23-ltape { box-shadow: none; background: rgba(27, 29, 32, .85); font-weight: 400; cursor: default; white-space: nowrap; }
.c23-tag { position: absolute; left: 60%; top: 5%; width: 172px; padding: 9px 12px 10px; border-radius: 4px 12px 4px 4px; background: #fffef6; box-shadow: 0 6px 16px rgba(24, 38, 42, .22), 0 0 0 1.5px #c8c3a8; transform: rotate(1.6deg); display: grid; gap: 4px; line-height: 1.3; z-index: 3; }
.c23-tag::before { content: ''; position: absolute; left: 10px; top: 7px; width: 8px; height: 8px; border-radius: 50%; background: #cbd3d0; box-shadow: inset 0 0 0 1.5px #8e9a96; } .c23-tag .c23-tape { justify-self: start; margin-left: 16px; }
.c23-tag b { font-size: 15px; line-height: 1.2; } .c23-tag p { font-size: 12.5px; color: #2f403b; } .c23-tag small { display: block; font-size: 12px; color: var(--rf-muted); }
.c23-tag .cause { color: #8c2b1c; } .c23-flask[data-old] .c23-tag { width: 200px; left: 54%; background: #f6f3ee; } .c23-tag .nw { white-space: nowrap; } .c23-tag .c { display: none; }
.c23-stamp { position: absolute; left: 50%; top: 56%; transform: translate(-50%, -50%) rotate(-9deg); padding: 6px 14px; border: 3px solid #1f6e3f; color: #1f6e3f; background: rgba(255, 255, 255, .88); border-radius: 6px; font-weight: 800; font-size: 17px; letter-spacing: .02em; display: none; text-align: center; line-height: 1.2; z-index: 4; }
.c23-flask[data-st="accepted"] .c23-stamp { display: block; } .c23-stamp small { display: block; font-size: 12px; font-weight: 600; }
.c23-droptip { position: absolute; left: 50%; bottom: 7%; transform: translateX(-50%); display: none; background: var(--c23-tape); color: #fff; padding: 7px 12px; border-radius: 3px; font-size: 13px; font-weight: 600; white-space: nowrap; z-index: 6; }
.c23-zone.is-drop .c23-droptip { display: block; }
.c23-plate { padding: 8px 10px 8px; border-radius: 8px; background: linear-gradient(#dfe3e6, #cfd5d9); box-shadow: inset 0 0 0 1.5px #b4bdc3, 0 1px 0 #fff inset; display: grid; gap: 6px; }
.c23-ms { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; }
.c23-m { display: grid; gap: 1px; padding: 4px 8px 5px; border-radius: 5px; background: rgba(255, 255, 255, .62); line-height: 1.3; } .c23-m small { font-size: 12px; color: var(--rf-muted); } .c23-m .v { display: flex; align-items: baseline; gap: 3px 6px; flex-wrap: wrap; } .c23-m .rf-mv { font-size: 15px; font-weight: 700; }
.c23-m em { font-style: normal; font-size: 12px; color: var(--rf-muted); } .c23-m.na { background: transparent; box-shadow: inset 0 0 0 1.5px #aab5ba; }
.c23-next { font-size: 12.5px; color: #2f403b; line-height: 1.3; } .c23-next b { color: #7a4d00; }

/* microscope */
.c23-scope { grid-column: 3; grid-row: 2; display: flex; flex-direction: column; gap: 8px; padding: 10px 12px 10px; background: linear-gradient(#e8ecee, #d3d9dd); box-shadow: inset 0 0 0 2px #b4bdc3, 0 1px 0 #fff inset; z-index: 4; min-height: 0; }
.c23-peek { display: none; align-items: center; gap: 12px; padding: 7px 8px 7px 12px; border-radius: 8px; background: #fdfefb; box-shadow: inset 0 0 0 1.5px #b9c4be; } .c23-peek b { flex: 1; min-width: 0; font-size: 14px; line-height: 1.25; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; } .c23-peek .c23-sbtn { margin-left: 0; flex: none; } .c23-scope.is-wide .c23-peek { display: flex; } .rf-app.is-wide .c23-zone, .rf-app.is-wide .c23-nb { visibility: hidden; }
.c23-scope.is-wide { grid-column: 2 / 4; grid-row: 2 / 4; animation: c23-grow .3s cubic-bezier(.3, .8, .2, 1); } @keyframes c23-grow { from { opacity: .3; transform: scale(.97); } }
.c23-sbtn { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; padding: 5px 12px; border-radius: 6px; background: var(--c23-tape); color: #fff; font-weight: 700; font-size: 13px; } .c23-sbtn:hover { background: #000; }
.c23-tray { display: flex; gap: 6px; padding-top: 6px; overflow-x: auto; overflow-y: hidden; }
.c23-slide { position: relative; flex: 1 1 0; min-width: 86px; display: grid; align-content: center; gap: 1px; height: 58px; padding: 4px 6px 4px 17px; border-radius: 3px; text-align: left; background: linear-gradient(#f9fdfc, #e0eeec); box-shadow: inset 0 0 0 1.5px rgba(52, 86, 80, .38), 0 2px 0 rgba(40, 60, 55, .3); transition: transform .25s cubic-bezier(.3, 1.3, .5, 1), box-shadow .2s; }
.c23-slide::before { content: ''; position: absolute; left: 0; top: 0; bottom: 0; width: 11px; background: var(--c23-tape); } .c23-slide:hover { transform: translateY(-2px); }
.c23-slide.is-on { transform: translateY(-6px); box-shadow: inset 0 0 0 2px var(--c23-brass), 0 5px 0 rgba(40, 60, 55, .25); background: #fff; } .c23-slide.is-on::before { background: var(--c23-teal); }
.c23-slide b { font-size: 13.5px; white-space: nowrap; } .c23-slide span { display: flex; align-items: flex-start; gap: 5px; font-size: 12px; color: var(--rf-muted); line-height: 1.15; } .c23-slide span i { margin-top: 3px; } .c23-slide span i { width: 8px; height: 8px; border-radius: 50%; flex: none; background: #aab5ba; }
.c23-tray.is-six .c23-slide { flex: 1 1 auto; min-width: 0; padding-right: 5px; }
.tone-ok span i { background: #2a7a49; } .tone-stop span i { background: #b0392c; } .tone-wait span i { background: #c18a1a; }
.c23-vpwrap { flex: 1; min-height: 0; position: relative; border-radius: 14px; padding: 9px; background: #27302d; box-shadow: inset 0 0 0 2px #4a5752, 0 0 0 3px var(--c23-brass); }
.c23-vp { position: relative; height: 100%; border-radius: 8px; overflow: hidden; background: #f8fbf9; }
.c23-vp::after { content: ''; position: absolute; inset: 8px; pointer-events: none; background: linear-gradient(#aebfb9, #aebfb9) left top / 14px 2px no-repeat, linear-gradient(#aebfb9, #aebfb9) left top / 2px 14px no-repeat, linear-gradient(#aebfb9, #aebfb9) right top / 14px 2px no-repeat, linear-gradient(#aebfb9, #aebfb9) right top / 2px 14px no-repeat, linear-gradient(#aebfb9, #aebfb9) left bottom / 14px 2px no-repeat, linear-gradient(#aebfb9, #aebfb9) left bottom / 2px 14px no-repeat, linear-gradient(#aebfb9, #aebfb9) right bottom / 14px 2px no-repeat, linear-gradient(#aebfb9, #aebfb9) right bottom / 2px 14px no-repeat; }
.c23-vpbody { position: absolute; inset: 0; overflow: auto; padding: 16px 20px 18px; transition: filter .15s; display: flex; flex-direction: column; } .c23-vpin { flex: none; } .c23-vpbody .c23-nxt { flex: none; margin: auto 0 0; padding-top: 10px; border-top: 1px dotted #9bb0a8; font-size: 13px; line-height: 1.4; color: var(--rf-muted); } .c23-vpbody .c23-nxt b { color: var(--c23-ink); } .c23-vpbody.is-poster .c23-vpin { margin: auto 0; } .c23-vpbody.is-poster .c23-nxt { margin-top: 0; } .c23-vpbody.c23-slidein { animation: c23-sl .32s cubic-bezier(.3, .8, .2, 1); } @keyframes c23-sl { from { opacity: 0; transform: translateX(-26px); } }
.c23-lvlbadge { position: absolute; right: 12px; top: 8px; font-size: 12px; font-weight: 700; color: var(--rf-muted); z-index: 2; background: rgba(248, 251, 249, .9); padding: 1px 6px; border-radius: 3px; }
.c23-focus { display: grid; grid-template-columns: auto 1fr; gap: 0 14px; align-items: center; padding-top: 2px; }
.c23-fr { display: grid; } .c23-fr input { -webkit-appearance: none; appearance: none; width: 100%; height: 30px; background: transparent; margin: 0; cursor: pointer; }
.c23-fr input::-webkit-slider-runnable-track { height: 8px; border-radius: 4px; background: linear-gradient(90deg, #2d3733 0 2px, transparent 2px calc(50% - 1px), #2d3733 calc(50% - 1px) calc(50% + 1px), transparent calc(50% + 1px) calc(100% - 2px), #2d3733 calc(100% - 2px)), #8d9ca0; box-shadow: inset 0 1px 2px rgba(0, 0, 0, .35); }
.c23-fr input::-moz-range-track { height: 8px; border-radius: 4px; background: #8d9ca0; }
.c23-fr input::-webkit-slider-thumb { -webkit-appearance: none; width: 30px; height: 30px; margin-top: -11px; border-radius: 50%; border: 0; background: repeating-conic-gradient(#b8893b 0 9deg, #9d7430 9deg 18deg); box-shadow: 0 0 0 4px #f4f1e6, 0 0 0 5.5px #8e6a28, 0 3px 8px rgba(0, 0, 0, .35); }
.c23-fr input::-moz-range-thumb { width: 26px; height: 26px; border-radius: 50%; border: 0; background: #b8893b; box-shadow: 0 0 0 4px #f4f1e6, 0 0 0 5.5px #8e6a28; }
.c23-dets { display: flex; justify-content: space-between; margin-top: 4px; } .c23-dets button { font-size: 12.5px; font-weight: 600; color: var(--rf-muted); padding: 1px 6px; border-radius: 4px; } .c23-dets button[aria-pressed="true"] { color: var(--c23-ink); font-weight: 800; text-decoration: underline; text-decoration-color: var(--c23-brass); text-decoration-thickness: 3px; text-underline-offset: 3px; }
.c23-keys { grid-column: 1 / -1; font-size: 12px; color: var(--rf-muted); margin-top: 1px; }

/* viewport content */
.c23-big { display: grid; gap: 2px; margin-bottom: 12px; } .c23-big b { font-size: 40px; line-height: 1.05; font-weight: 700; } .c23-big span { font-size: 15px; color: #2f403b; } .c23-big.ok b { color: #1f6e3f; } .c23-big.na b { color: #7a4d00; } .c23-big.stop b { color: #a3321f; }
.c23-dish { display: flex; gap: 8px; margin: 10px 0 8px; } .c23-dish i { width: 30px; height: 30px; border-radius: 50%; background: #2a9d60; box-shadow: inset 0 0 0 3px #e4f3e8, 0 0 0 1.5px #2a7a49; } .c23-dish i.na { background: transparent; box-shadow: inset 0 0 0 2px #aab5ba; border: 2px dashed #8b9aa0; } .c23-dish i.proof { outline: 3px solid var(--c23-brass); outline-offset: 2px; }
.c23-note { font-size: 13px; color: var(--rf-muted); margin: 6px 0; max-width: 62ch; } .c23-vpbody h3 { font-size: 14px; margin: 14px 0 6px; } .c23-vpin > h3:first-child { margin-top: 0; } .c23-vpbody p { margin: 0 0 7px; font-size: 14px; max-width: 70ch; }
.c23-frow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 12px; align-items: center; padding: 7px 0; border-bottom: 1px solid #d3dfd9; font-size: 13.5px; } .c23-frow code { font-weight: 600; word-break: break-all; } .c23-frow .pl { color: var(--rf-muted); }
.c23-frow .st { font-size: 12.5px; color: var(--rf-muted); } .c23-bar2 { display: inline-flex; gap: 2px; height: 8px; vertical-align: middle; margin-right: 8px; } .c23-bar2 i { background: #2a9d60; border-radius: 1px; } .c23-bar2 b { background: #c9503f; border-radius: 1px; }
.c23-hrow { padding: 8px 0; border-bottom: 1px solid #d3dfd9; } .c23-hrow b { font-size: 13.5px; } .c23-hrow code { color: var(--rf-muted); font-size: 12.5px; } .c23-hrow p { margin: 2px 0 0; font-size: 13px; color: #2f403b; } .c23-pips { display: inline-flex; gap: 4px; margin-left: 8px; vertical-align: 1px; } .c23-pips i { font: 600 12px/1 var(--rf-mono); font-style: normal; background: var(--c23-tape); color: #fff; padding: 2px 4px; border-radius: 2px; }
.c23-trow { padding: 8px 0; border-bottom: 1px solid #d3dfd9; display: grid; gap: 2px; } .c23-trow code { font-weight: 700; font-size: 13px; word-break: break-all; } .c23-trow .f { font-size: 12.5px; color: var(--rf-muted); } .c23-trow .cols { display: flex; gap: 16px; font-size: 13px; flex-wrap: wrap; } .c23-trow .msg { font-size: 12.5px; color: #a3321f; font-family: var(--rf-mono); margin: 0; }
.c23-duotop { margin-top: 14px; } .c23-vpbody .c23-verd { margin-top: 12px; }
.c23-duo { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; } .c23-card { padding: 11px 14px; border-radius: 8px; border: 2px solid #d3dfd9; background: #fff; display: grid; gap: 2px; align-content: start; } .c23-card b { font-size: 15px; } .c23-card small { font-size: 12.5px; color: var(--rf-muted); font-weight: 600; } .c23-card p { font-size: 13px; margin: 2px 0 0; }
.c23-card.bad { border-color: #e1a79e; background: #fdf3f1; } .c23-card.good { border-color: #9fd2b1; background: #eff9f2; } .c23-card.na { border-style: dashed; border-color: #aab5ba; background: transparent; }
.c23-vpbody .rf-diff { font-size: 12.5px; } .c23-vpbody .rf-dl code, .c23-vpbody .rf-sl code { white-space: pre-wrap; overflow: visible; overflow-wrap: anywhere; } .c23-vpbody code { overflow-wrap: anywhere; }
.c23-vpbody .rf-diff-status, .c23-vpbody .rf-diff-partial, .c23-vpbody .rf-diff-head code, .c23-vpbody .rf-diff-planned code, .c23-vpbody .rf-skill-mono, .c23-vpbody .rf-tag, .c23-pg .rf-msg-w { font-size: 12px; } .c23-files code { font-size: 12.5px; }

/* notebook */
.c23-nb { grid-column: 2 / 4; grid-row: 3; display: grid; grid-template-columns: minmax(0, 1fr) 118px; min-height: 0; }
.c23-book { position: relative; display: grid; grid-template-columns: minmax(0, 1fr) 30px minmax(0, 1fr); border-radius: 8px 0 0 8px; background: #fdfefb; box-shadow: 0 6px 18px rgba(24, 38, 42, .2), inset 0 0 0 1.5px #c9d4cf; overflow: hidden; }
.c23-pg { position: relative; padding: 14px 20px 12px; overflow: auto; min-height: 0; background-image: linear-gradient(rgba(42, 167, 160, .12) 1px, transparent 1px), linear-gradient(90deg, rgba(42, 167, 160, .12) 1px, transparent 1px); background-size: 24px 24px; background-position: 0 6px; }
.c23-gut { position: relative; background: linear-gradient(90deg, rgba(0, 0, 0, .10), rgba(0, 0, 0, .0) 40%, rgba(0, 0, 0, .0) 60%, rgba(0, 0, 0, .10)); } .c23-gut::before { content: ''; position: absolute; left: -9px; right: -9px; top: 0; bottom: 0; background: repeating-linear-gradient(180deg, transparent 0 7px, #9aa4aa 7px 10px, #dfe3e6 10px 12px, #9aa4aa 12px 15px, transparent 15px 26px); border-radius: 6px; }
.c23-tabs { display: grid; align-content: start; gap: 4px; padding-top: 22px; } .c23-ntab { position: relative; padding: 9px 10px 9px 14px; border-radius: 0 8px 8px 0; text-align: left; font-weight: 700; font-size: 13.5px; background: #b7c8c1; color: #26403a; box-shadow: inset 0 0 0 1.5px rgba(38, 64, 58, .25); line-height: 1.2; transition: transform .2s, background .2s; margin-left: -2px; }
.c23-ntab:hover { background: #cfddd7; } .c23-ntab[aria-selected="true"] { background: #fdfefb; transform: translateX(-6px); padding-right: 16px; box-shadow: inset 0 0 0 1.5px #c9d4cf; } .c23-ntab small { display: block; font-size: 12px; font-weight: 600; color: #4a5d58; }
.c23-ntab .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: #c0392b; margin-right: 5px; vertical-align: 0; }
.c23-due { display: flex; align-items: center; gap: 10px; font-size: 12.5px; color: var(--rf-muted); margin-bottom: 4px; } .c23-flag { display: inline-block; padding: 2px 9px; border-radius: 3px; font-weight: 800; font-size: 12.5px; color: #fff; background: #b0392c; } .c23-flag.soft { background: #8a6410; } .c23-flag.ok { background: #1f6e3f; }
.c23-q { font-size: 21px; line-height: 1.2; font-weight: 700; margin: 2px 0 6px; max-width: 34ch; } .c23-why { font-size: 13.5px; line-height: 1.4; max-width: 62ch; color: #2f403b; }
.c23-chk { display: flex; flex-wrap: wrap; gap: 3px 7px; margin-top: 6px; } .c23-chk > span { display: inline-flex; align-items: center; gap: 4px; padding: 1px 8px 1px 5px; border-radius: 12px; background: #e4f3e8; color: #1f5a37; font-size: 12.5px; font-weight: 500; } .c23-chk b { font-weight: 700; } .c23-chk i.d { font-style: normal; }
.c23-ph { font-size: 13px; font-weight: 700; color: var(--rf-muted); margin: 0 0 5px; }
.c23-opts { display: grid; gap: 4px; }
.c23-opt { display: grid; grid-template-columns: 22px minmax(0, 1fr); gap: 0 10px; align-items: start; padding: 6px 10px 6px 8px; border-radius: 6px; background: rgba(255, 255, 255, .72); text-align: left; transition: background .15s; } .c23-opt:hover { background: #fff; box-shadow: inset 0 0 0 1.5px #8fb3ac; }
.c23-box { width: 20px; height: 20px; margin-top: 2px; border-radius: 3px; border: 2px solid #26403a; background: #fff; display: grid; place-items: center; color: #fff; } .c23-opt[aria-checked="true"] .c23-box { background: #17736e; border-color: #17736e; } .c23-opt[aria-checked="true"] { background: #fff; box-shadow: inset 0 0 0 2px #17736e; }
.c23-opt b { font-size: 14.5px; line-height: 1.25; } .c23-opt em { font-style: normal; font-size: 12px; font-weight: 700; color: #17736e; margin-left: 8px; } .c23-opt small { display: block; grid-column: 2; font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; }
.c23-sign { display: flex; align-items: flex-end; gap: 10px; margin-top: 10px; min-height: 40px; } .c23-sign > i { font-style: normal; font-size: 22px; font-weight: 700; padding-bottom: 5px; }
.c23-signbtn { flex: 1; text-align: left; padding: 8px 4px 5px; border-bottom: 2px solid var(--c23-tape); font-size: 14px; font-weight: 700; color: var(--c23-ink); min-height: 38px; transition: background .15s; } .c23-signbtn:hover { background: rgba(255, 255, 255, .8); }
.c23-signbtn[aria-disabled="true"] { color: var(--rf-muted); font-weight: 600; cursor: not-allowed; } .c23-signbtn.is-ready { background: #fff8dc; box-shadow: inset 0 -3px 0 var(--c23-brass); }
.c23-signed { display: grid; grid-template-columns: auto 1fr; gap: 0 14px; align-items: center; margin-top: 10px; padding-top: 4px; border-top: 2px solid var(--c23-tape); } .c23-signed svg { width: 150px; height: 40px; } .c23-signed p { font-size: 13px; line-height: 1.35; color: #2f403b; grid-column: 1 / -1; margin-top: 4px; }
.c23-qitem { padding-bottom: 8px; } .c23-qitem h3 { font-size: 15.5px; line-height: 1.25; margin: 2px 0 3px; } .c23-qitem p { font-size: 13px; color: #2f403b; line-height: 1.35; margin: 0 0 6px; } .c23-qrow { display: flex; flex-wrap: wrap; gap: 6px; }
.c23-qbtn { padding: 5px 11px; border-radius: 5px; background: #fff; box-shadow: inset 0 0 0 1.5px #26403a; font-size: 13px; font-weight: 700; } .c23-qbtn:hover { background: #e7f3f0; } .c23-qbtn em { font-style: normal; font-size: 12px; color: #17736e; margin-left: 5px; }
.c23-qdone { font-size: 13px; color: #1f5a37; font-weight: 600; } .c23-qdone .rf-linkbtn { font-weight: 700; }
.c23-mthread { display: grid; gap: 8px; align-content: start; } .c23-pg .rf-msg p { font-size: 13.5px; }
.c23-pg form { margin-top: 6px; } .c23-honest { font-size: 12.5px; color: var(--rf-muted); margin-top: 10px; line-height: 1.4; }
.c23-empty { color: var(--rf-muted); font-size: 13.5px; }

/* project sheet */
.c23-sheet { grid-column: 2 / 4; grid-row: 2; z-index: 8; display: none; padding: 14px 12px 10px; border-radius: 12px; background: #cfdad3; box-shadow: inset 0 0 0 2px #b0bfb7; } .c23-sheet.is-on { display: block; animation: c23-grow .3s cubic-bezier(.3, .8, .2, 1); }
.c23-sh { position: relative; height: 100%; display: flex; flex-direction: column; background: #f7f6ee; border-radius: 10px; box-shadow: 0 14px 40px rgba(24, 38, 42, .35), inset 0 0 0 2px #b9b49a; } .c23-sh::before { content: ''; position: absolute; left: 50%; top: -8px; width: 70px; height: 16px; margin-left: -35px; border-radius: 4px; background: linear-gradient(#c3cacf, #8a949b); }
.c23-sh-h { display: flex; align-items: center; gap: 12px; padding: 18px 22px 6px; } .c23-sh-h b { font-size: 20px; } .c23-sh-h span.s { color: var(--rf-muted); font-size: 13.5px; flex: 1; }
.c23-sh-more { position: absolute; left: 2px; right: 2px; bottom: 2px; height: 46px; display: flex; align-items: flex-end; justify-content: center; padding-bottom: 8px; border-radius: 0 0 8px 8px; background: linear-gradient(rgba(247, 246, 238, 0), #f7f6ee 78%); pointer-events: none; } .c23-sh-more[hidden] { display: none; } .c23-sh-more span { padding: 3px 12px; border-radius: 999px; background: var(--c23-tape); color: #fff; font-size: 12.5px; font-weight: 700; }
.c23-sh-b { flex: 1; min-height: 0; overflow: auto; display: grid; grid-template-columns: 1fr 1.3fr .9fr; gap: 6px 30px; padding: 0 22px 18px; align-content: start; } .c23-sh-b h3 { font-size: 14px; margin: 12px 0 4px; } .c23-sh-b p, .c23-sh-b li { font-size: 13.5px; line-height: 1.4; } .c23-sh-b ul { display: grid; gap: 3px; list-style: disc; padding-left: 18px; }
.c23-sh-b .req { font-size: 16px; line-height: 1.35; font-weight: 600; grid-column: 1 / -1; max-width: 80ch; }
.c23-note-i { padding: 5px 10px; border-radius: 6px; background: #fff; margin-bottom: 4px; font-size: 13px; line-height: 1.32; box-shadow: inset 3px 0 0 var(--nk, #2a7a49); } .c23-note-i.hyp { border: 1.5px dashed #b58a1d; box-shadow: none; background: #fffaf0; } .c23-note-i small { display: block; font-size: 12px; color: var(--rf-muted); } .c23-note-i i { font-style: normal; font-weight: 800; font-size: 12px; margin-right: 6px; color: var(--nk, #2a7a49); }
.c23-files { display: grid; gap: 2px; } .c23-files div { display: grid; gap: 0; font-size: 13px; padding: 3px 0; border-bottom: 1px dotted #c8c3a8; } .c23-files span { color: var(--rf-muted); white-space: nowrap; }

@container rf (max-width: 1250px) {
  .rf-app { grid-template-columns: 250px minmax(0, 1fr) 430px; grid-template-rows: 44px minmax(0, 1fr) 238px; gap: 8px; padding: 0 8px 8px; }
  .c23-bar { margin: 0 -8px; gap: 14px; padding: 0 12px; } .c23-brand code { display: none; } .c23-brand { gap: 8px; } .c23-brand b { font-size: 16px; } .c23-ticker { flex: 0 0 auto; gap: 10px; justify-content: flex-start; overflow: visible; } .c23-simtag { flex: 1 1 0; }
  .c23-rack { padding: 8px 8px 6px; gap: 2px; } .c23-vial { height: 40px; grid-template-columns: 50px minmax(0, 1fr) 10px; gap: 0 6px; padding: 0 5px; } .c23-tube { width: 48px; height: 22px; } .c23-tube em { left: 11px; width: 26px; font-size: 12px; } .c23-vname { font-size: 12.6px; letter-spacing: -.1px; } .c23-vcap { font-size: 12px; }
  .c23-grp { margin: 3px 0 1px; } .c23-rackfoot { display: none; } .c23-vials { gap: 1px; }
  .c23-dialbox { padding: 6px 8px 8px; gap: 4px; } .c23-dialwrap { height: 104px; grid-template-columns: minmax(0, 1fr) 84px minmax(0, 1fr); } .c23-knob, .c23-knob svg { width: 84px; height: 84px; } .c23-stop b { font-size: 12px; } .c23-stop { padding: 2px 4px; } .c23-stop b { font-size: 12.5px; } .c23-stop small { display: none; }
  .c23-readout { padding: 4px 8px; font-size: 12px; line-height: 1.4; } .c23-readout i { min-width: 54px; }
  .c23-shelf { height: 54px; } .c23-cl-g, .c23-back small { display: none; } .c23-mini { width: 30px; height: 40px; } .c23-clip { flex-basis: 190px; } .c23-tag .t-b, .c23-chk .d { display: none; } .c23-tag p { margin: 0; }
  .c23-stage { padding: 2px 8px 0 78px; } .c23-steps li { font-size: 12.5px; right: calc(100% + 10px); } .c23-tag { left: 56%; width: 142px; padding: 7px 9px 8px; } .c23-tag b { font-size: 13.5px; } .c23-tag p, .c23-tag small { font-size: 12px; } .c23-flask[data-old] .c23-tag { width: 156px; }
  .c23-plate { padding: 6px 8px; gap: 4px; } .c23-m { padding: 3px 6px 4px; } .c23-m .rf-mv { font-size: 14px; } .c23-ms { grid-template-columns: repeat(auto-fit, minmax(60px, 1fr)); gap: 4px; } .c23-m.opt { display: none; } .c23-next { font-size: 12px; }
  .c23-scope { padding: 8px 10px; gap: 5px; } .c23-slide { min-width: 64px; height: 52px; padding-left: 12px; } .c23-slide::before { width: 7px; } .c23-slide b { font-size: 13px; } .c23-vpwrap { padding: 7px; } .c23-vpbody { padding: 12px 14px; } .c23-big b { font-size: 32px; } .c23-dets { margin-top: 0; }
  .c23-tray.is-six .c23-slide { height: 40px; padding: 4px 3px 4px 12px; } .c23-tray.is-six .c23-slide b { font-size: 12.5px; } .c23-tray.is-six .c23-slide .st { position: absolute; top: 5px; right: 5px; width: 8px; height: 8px; display: block; } .c23-tray.is-six .c23-slide .st i { display: block; margin: 0; } .c23-tray.is-six .c23-slide .tx { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  .c23-keynote { display: none; } .c23-dish { margin: 6px 0; } .c23-dish i { width: 26px; height: 26px; } .c23-big { margin-bottom: 6px; } .c23-duotop { margin-top: 4px; } .c23-vpbody .c23-verd { margin-top: 8px; } .c23-card { padding: 7px 12px; }
  .c23-ltape { --zs: 14px; font-size: 12px; padding: 3px 4px; box-shadow: 0 0 0 1.5px var(--vc); }
  .c23-focus { grid-template-columns: auto 1fr; } .c23-keys { display: none; }
  .c23-book { grid-template-columns: minmax(0, 1fr) 26px minmax(0, 1fr); } .c23-pg { padding: 8px 14px 6px; } .c23-ph { margin-bottom: 3px; } .c23-opts { gap: 3px; } .c23-back .lg { display: none; } .c23-back .sh { display: inline; } .c23-nb { grid-template-columns: minmax(0, 1fr) 98px; } .c23-ntab { font-size: 13px; padding: 7px 8px 7px 12px; }
  .c23-q { font-size: 17px; margin-bottom: 5px; } .c23-why { font-size: 13px; line-height: 1.35; } .c23-opt { padding: 4px 8px 4px 6px; } .c23-opt b { font-size: 14px; } .c23-opt small { font-size: 12px; line-height: 1.25; } .c23-chk { margin-top: 6px; } .c23-sign { margin-top: 6px; min-height: 34px; } .c23-signbtn { min-height: 32px; padding-top: 5px; }
  .c23-sheet { padding: 12px 10px 8px; } .c23-sh-h { padding: 14px 16px 4px; gap: 10px; } .c23-sh-h b { font-size: 18px; } .c23-sh-h span.s { font-size: 12.5px; } .c23-sh-b { gap: 2px 16px; padding: 0 16px 14px; grid-template-columns: 1fr 1.25fr 1fr; } .c23-sh-b .req { font-size: 14.5px; } .c23-sh-b h3 { margin: 8px 0 3px; } .c23-sh-b p, .c23-sh-b li { font-size: 13px; line-height: 1.35; } .c23-note-i { padding: 4px 8px; margin-bottom: 3px; }
  .c23-tag .w { display: none; } .c23-tag .c { display: inline; } .c23-flask[data-old] span.c23-ltape { display: none; }
}
@media (prefers-reduced-motion: reduce) { .c23-liq, .c23-wavey, .c23-ltape, .c23-needle, .c23-slide, .c23-scope.is-wide, .c23-sheet.is-on { transition: none !important; animation: none !important; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store;
    var COL = { 'minimal-diff': '#2aa7a0', 'test-first': '#e0a030', 'minor-units': '#8b6bd0', 'no-side-effects': '#dc6a52', 'docs-sync': '#4f8fd6', 'release-note': '#86b04a', 'type-hints': '#d0649a', 'query-budget': '#7f95a0' };
    var SLIDES = [['checks', 'Checks'], ['diff', 'Diff'], ['proof', 'Proof'], ['behavior', 'Behaviour'], ['review', 'Review']];
    var LEVELS = ['Coarse', 'Medium', 'Fine'];
    var ARC = [{ id: 'meridian-s', a: -130, note: 'quick and light' }, { id: 'meridian-l', a: -50, note: 'careful' }, { id: 'ember-xl', a: 50, note: 'whole repository' }, { id: 'quill-m', a: 130, note: 'reviews only' }];
    var FLASK = 'M148 16 H212 V132 L334 388 Q344 420 312 420 H48 Q16 420 26 388 L148 132 Z';
    var CRACK = 'M112 196 L150 232 L128 268 L168 302 L148 342 M150 232 L186 226 M128 268 L100 286';
    var ST = { front: '42', slide: 'checks', prevSlide: 'checks', level: 0, wide: false, sheet: false, tab: 'decision', pick: '', pickFor: '', tabBuilt: '', suppressAt: -1e9 };
    var lastVp = '', lastTape = '', dragging = null;
    function xl(y) { return 148 - (y - 132) * 122 / 256; }

    /* ---------- skeleton (built once) ---------- */
    var ticks = '', bandsSvg = '', bubs = '', i;
    for (i = 1; i <= 7; i++) { var yc = 420 - (i - .5) * 270 / 7, yb = 420 - i * 270 / 7; ticks += '<path class="c23-leader" d="M-12 ' + yc.toFixed(1) + ' H' + (xl(yc) - 3).toFixed(1) + '"/><path class="c23-tick" d="M' + xl(yb).toFixed(1) + ' ' + yb.toFixed(1) + ' h14"/>'; }
    for (i = 0; i < 5; i++) bandsSvg += '<rect class="c23-band" x="0" y="' + (420 - 54 * (i + 1)) + '" width="360" height="54.5" fill="#2aa7a0"/>';
    [[96, 392, 4, 0], [150, 370, 3, .5], [205, 396, 5, 1.1], [250, 350, 3.5, 1.7], [120, 332, 3, 2.1], [180, 318, 4.5, .8], [232, 372, 3, 2.4]].forEach(function (b) { bubs += '<circle class="c23-bub" cx="' + b[0] + '" cy="' + b[1] + '" r="' + b[2] + '" style="--d:-' + b[3] + 's"/>'; });
    var wave = 'M-120 0 q30 -7 60 0' + ' t60 0'.repeat(11) + ' V16 H-120 Z';
    var flaskSvg = '<svg class="c23-svg" viewBox="0 0 360 470" aria-hidden="true"><defs><clipPath id="c23-cl"><path d="' + FLASK + '"/></clipPath></defs>' +
      '<rect x="14" y="418" width="332" height="30" rx="10" fill="#bfc7cc" stroke="#a0abb2" stroke-width="2"/><rect x="18" y="421" width="324" height="7" rx="3.5" fill="rgba(255,255,255,.55)"/><circle class="c23-led" cx="318" cy="435" r="5"/><circle cx="46" cy="435" r="8.5" fill="#b8893b" stroke="#8e6a28" stroke-width="2"/><path d="M46 429 V435" stroke="#fff6e0" stroke-width="2.4" stroke-linecap="round"/><ellipse cx="180" cy="458" rx="150" ry="7" fill="rgba(30,50,45,.16)"/><path d="' + FLASK + '" fill="rgba(255,255,255,.46)"/>' +
      '<g clip-path="url(#c23-cl)"><g class="c23-liq">' + bandsSvg + '</g><g class="c23-wavey"><path class="c23-wave" d="' + wave + '"/></g><g class="c23-bubbles">' + bubs + '</g></g>' +
      '<path class="c23-shine" d="M54 372 L100 262"/><path class="c23-glass" d="' + FLASK + '"/><path class="c23-glass" d="M144 16 H216" stroke-width="5" stroke-linecap="round"/>' + ticks +
      '<g class="c23-crack"><path d="' + CRACK + '" stroke="#fff" stroke-width="7" opacity=".7"/><path d="' + CRACK + '"/></g>' +
      '<g class="c23-stopper"><path d="M146 -4 H214 L208 42 H152 Z" fill="#1b1d20"/><path d="M156 4 H170 L168 36 H158 Z" fill="rgba(255,255,255,.22)"/></g></svg>';
    root.innerHTML =
      '<header class="c23-bar"><div class="c23-brand"><b>RockFlow</b><span>Tideline Ferry</span><code></code></div><div class="c23-ticker"></div><div class="c23-simtag">' + esc(ctx.copy.simShort) + ' bench. Nothing is merged or sent.</div></header>' +
      '<aside class="c23-rack c23-panel" data-zone="rack" aria-describedby="c23-rackfoot"><div class="c23-head"><span class="c23-tape">Skills</span><span class="c23-sub">vial rack</span></div><div class="c23-vials"></div><p class="c23-rackfoot" id="c23-rackfoot"></p></aside>' +
      '<section class="c23-dialbox c23-panel"><div class="c23-head"><span class="c23-tape">Model</span><span class="c23-sub">dial: picks the next run’s writer</span></div>' +
      '<div class="c23-dialwrap"><div class="c23-knob" tabindex="0" role="slider" aria-label="Model for the next run" aria-valuemin="0" aria-valuemax="3"><svg viewBox="-60 -60 120 120" aria-hidden="true"><circle r="57" fill="#dfe4e7" stroke="#a5afb5" stroke-width="3"/>' +
      ARC.map(function (a) { var r = a.a * Math.PI / 180; return '<path d="M' + (Math.sin(r) * 48).toFixed(1) + ' ' + (-Math.cos(r) * 48).toFixed(1) + ' L' + (Math.sin(r) * 57).toFixed(1) + ' ' + (-Math.cos(r) * 57).toFixed(1) + '" stroke="#1b1d20" stroke-width="3.5" stroke-linecap="round"/>'; }).join('') +
      '<g class="c23-needle"><circle r="40" fill="#b8893b" stroke="#8e6a28" stroke-width="2"/><circle r="40" fill="none" stroke="#8e6a28" stroke-width="5" stroke-dasharray="2 4.5" opacity=".55"/><circle r="31" fill="#c79a4a" stroke="#8e6a28" stroke-width="1.5"/><path d="M0 -6 L0 -36" stroke="#fff6e0" stroke-width="5" stroke-linecap="round"/><circle r="8" fill="#8e6a28"/></g></svg></div></div>' +
      '<button type="button" class="c23-readout" data-rf="model" data-act="model-info" aria-haspopup="dialog"></button></section>' +
      '<section class="c23-zone" data-zone="flask"><div class="c23-shelf"><button type="button" class="c23-clip" data-c23="sheet"></button><button type="button" class="c23-back" data-c23="swap"></button></div>' +
      '<div class="c23-stage"><span class="c23-tape c23-stagetape">Active run</span><div class="c23-flask" data-st="running">' + flaskSvg + '<ol class="c23-steps"></ol><div class="c23-tapes"></div><div class="c23-tag"></div><div class="c23-stamp"></div><div class="c23-droptip">Drop to queue it for the next run</div></div></div>' +
      '<div class="c23-plate"><div class="c23-ms"></div><p class="c23-next"></p></div></section>' +
      '<section class="c23-scope c23-panel"><div class="c23-head"><span class="c23-tape">Evidence</span><span class="c23-sub c23-which"></span><span class="c23-wbtn"></span></div><div class="c23-tray" role="group" aria-label="Slides"></div>' +
      '<div class="c23-vpwrap"><span class="c23-lvlbadge"></span><div class="c23-vp" data-rf="evidence-view"><div class="c23-vpbody" tabindex="0"></div></div></div>' +
      '<div class="c23-focus"><span class="c23-tape">Focus</span><div class="c23-fr"><input type="range" min="0" max="2" step="0.01" value="0" aria-label="Focus: coarse, medium or fine"><div class="c23-dets">' +
      LEVELS.map(function (l, k) { return '<button type="button" data-c23="level" data-v="' + k + '" aria-pressed="false">' + l + '</button>'; }).join('') + '</div></div><p class="c23-keys">Keys: 1 to 5 pick a slide, + and − turn the focus, W widens, Esc goes back.</p></div><div class="c23-peek" data-rf="decision"></div></section>' +
      '<section class="c23-nb"><div class="c23-book"><div class="c23-pg c23-pl"></div><div class="c23-gut"></div><div class="c23-pg c23-pr"></div></div><nav class="c23-tabs" role="tablist" aria-label="Notebook"></nav></section>' +
      '<div class="c23-sheet"></div>';
    var $ = function (s) { return root.querySelector(s); };
    var el = { stagetape: $('.c23-stagetape'), peek: $('.c23-peek'), ticker: $('.c23-ticker'), brandCode: $('.c23-brand code'), rack: $('.c23-rack'), vials: $('.c23-vials'), foot: $('.c23-rackfoot'), knob: $('.c23-knob'), needle: $('.c23-needle'), dialwrap: $('.c23-dialwrap'),
      readout: $('.c23-readout'), zone: $('.c23-zone'), clip: $('.c23-clip'), back: $('.c23-back'), flask: $('.c23-flask'), steps: $('.c23-steps'), tapes: $('.c23-tapes'), tag: $('.c23-tag'), stamp: $('.c23-stamp'),
      ms: $('.c23-ms'), next: $('.c23-next'), scope: $('.c23-scope'), which: $('.c23-which'), wbtn: $('.c23-wbtn'), tray: $('.c23-tray'), vp: $('.c23-vpbody'), badge: $('.c23-lvlbadge'), range: $('.c23-fr input'),
      dets: root.querySelectorAll('.c23-dets button'), pl: $('.c23-pl'), pr: $('.c23-pr'), tabs: $('.c23-tabs'), sheet: $('.c23-sheet'), wave: $('.c23-wave'), bands: root.querySelectorAll('.c23-band') };
    el.dialwrap.insertAdjacentHTML('afterbegin', ARC.map(function (a, k) {
      var left = k < 2, row = (k === 1 || k === 2) ? 1 : 2;
      return '<button type="button" class="c23-stop ' + (left ? 'l' : 'r') + '" data-stop="' + a.id + '" data-act="model-pick" data-model="' + a.id + '" style="grid-column:' + (left ? 1 : 3) + ';grid-row:' + row + '"></button>';
    }).join(''));

    /* ---------- helpers ---------- */
    function stepText(v) { var r = v.run; return v.scenario === 'ready' ? (r.status === 'accepted' ? 'All 7 steps done' : 'Step 7 of 7: Candidate') : (v.scenario === 'interrupted' ? 'Stopped at step ' : 'Step ') + r.stepNo + ' of 7: ' + r.step.short; }
    function olderStep(o) { return 'Stopped at step ' + o.stepNo + ' of 7'; }
    function skillById(v, id) { return v.skills.filter(function (s) { return s.id === id; })[0]; }
    function tubeHtml(s, st) { return '<span class="c23-tube"><i class="c23-fill"></i><em>' + esc(s.mono) + '</em></span>'; }
    var MLAB = { modelCalls: 'Model calls', checkTime: 'Check time', tokens: 'Tokens', cost: 'Cost', coverage: 'Coverage' };
    function nextRunLine(v) {
      var c = []; if (v.models.changed) c.push(v.models.next.name + ' writes');
      v.skills.forEach(function (s) { if (!s.applied && s.queued) c.push('adds ' + s.name); if (s.applied && !s.queued) c.push('drops ' + s.name); });
      return c.length ? '<b>Next run:</b> ' + esc(c.join(', ')) + '. Run #42 is not affected.' : 'Next run: same model and skills as run #42.';
    }

    /* ---------- renderers ---------- */
    function renderBar(v) {
      var r = v.run, t = v.tone;
      el.brandCode.textContent = 'main ' + v.project.baseCommit;
      el.ticker.innerHTML = '<span class="c23-tape">Run ' + esc(r.num) + '</span>' + ui.statusChip(v) + '<span data-rf="step">' + esc(stepText(v)) + '</span><span class="c23-clk">' + (v.scenario === 'running' ? 'Elapsed' : (v.scenario === 'interrupted' ? 'Clock stopped at' : 'Took')) + ' <b data-rf="elapsed">' + esc(r.elapsedText) + '</b></span>';
    }
    function renderRack(v) {
      function vial(s) {
        var st = s.applied ? (s.queued ? 'flask' : 'leaving') : (s.queued ? 'queued' : 'shelf');
        var cap = { flask: 'In the flask, run #42', leaving: 'Left out of the next run', queued: 'Queued for the next run', shelf: 'On the shelf' }[st];
        return '<button type="button" class="c23-vial st-' + st + '" style="--vc:' + COL[s.id] + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" data-in="' + (s.queued ? 1 : 0) + '" aria-haspopup="dialog">' + tubeHtml(s) + '<span><span class="c23-vname">' + esc(s.name) + '</span><span class="c23-vcap">' + cap + '</span></span><span class="c23-grip">' + icon('grip', 14) + '</span></button>';
      }
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      el.vials.innerHTML = '<div class="c23-grp">In the flask (' + ap.length + ')</div>' + ap.map(vial).join('') + '<div class="c23-grp">On the shelf (' + av.length + ')</div>' + av.map(vial).join('');
      el.foot.innerHTML = 'Drag a shelf vial into the flask to queue it for the next run. Run #42 keeps the skills it started with.<br>Keyboard: Enter on a vial, then Add to next run.';
    }
    function renderDial(v) {
      var m = v.models, nextIdx = 0;
      ARC.forEach(function (a, k) { if (a.id === m.next.id) nextIdx = k; });
      if (!dragging) el.needle.style.transform = 'rotate(' + ARC[nextIdx].a + 'deg)';
      [].forEach.call(root.querySelectorAll('.c23-stop'), function (b, k) {
        var a = ARC[k], mod = m.list.filter(function (x) { return x.id === a.id; })[0], canWrite = mod.roles.indexOf('implement') >= 0;
        var sub = a.id === m.active.id ? 'writes run #42' : (a.id === m.reviewer.id ? 'reviews #42 only' : a.note);
        b.className = 'c23-stop ' + (k < 2 ? 'l' : 'r') + (a.id === m.next.id ? ' is-next' : '');
        b.setAttribute('aria-disabled', canWrite ? 'false' : 'true'); b.setAttribute('aria-label', mod.name + (canWrite ? ', ' + sub : ', reviewer only') + (a.id === m.next.id ? ', chosen for the next run' : ''));
        b.innerHTML = '<b>' + esc(mod.name) + '</b><small>' + esc(sub) + '</small>';
      });
      el.knob.setAttribute('aria-valuenow', nextIdx); el.knob.setAttribute('aria-valuetext', 'Next run: ' + m.next.name);
      el.readout.innerHTML = '<span><i>Writes run #42</i><b>' + esc(m.active.name) + '</b></span><span><i>Reviews it</i><b>' + esc(m.reviewer.name) + '</b></span><span class="nx"><i>Next run</i><b>' + esc(m.next.name) + (m.changed ? ' (changed)' : '') + '</b></span>';
    }
    function flaskModel(v) {
      if (ST.front === '41') { var o = v.older; return { st: 'stopped', old: true, level: 2.3 / 7, cols: ['#8fa39d', '#8fa39d', '#8fa39d', '#8fa39d', '#8fa39d'], steps: o.steps }; }
      var ap = v.skills.filter(function (s) { return s.applied; });
      return { st: v.run.status === 'accepted' ? 'accepted' : (v.scenario === 'running' ? 'running' : (v.scenario === 'interrupted' ? 'stopped' : 'ready')), old: false, level: v.run.progress, skills: ap, cols: ap.map(function (s) { return COL[s.id]; }), steps: v.steps };
    }
    function renderFlask(v) {
      var f = flaskModel(v), r = v.run, o = v.older;
      el.flask.setAttribute('data-st', f.st); if (f.old) el.flask.setAttribute('data-old', ''); else el.flask.removeAttribute('data-old');
      el.flask.style.setProperty('--lvl', f.level.toFixed(4)); el.stagetape.textContent = f.old ? 'Older run' : 'Active run';
      [].forEach.call(el.bands, function (b, k) { b.style.fill = f.cols[k] || f.cols[f.cols.length - 1]; });
      el.wave.style.fill = f.cols[f.cols.length - 1];
      el.steps.innerHTML = f.steps.map(function (s) { return '<li class="s-' + s.state + '" style="--y:' + ((420 - (s.n - .5) * 270 / 7) / 470 * 100).toFixed(2) + '%"><i></i><span><b>' + s.n + '</b> ' + esc(s.short) + '</span></li>'; }).join('');
      var qs = f.old ? [] : v.skills.filter(function (s) { return !s.applied && s.queued; });
      var key = (f.old ? 'old' : f.skills.map(function (s) { return s.id; }).join(',')) + '|' + qs.map(function (s) { return s.id; }).join(',');
      if (key !== lastTape) {
        lastTape = key;
        el.tapes.innerHTML = f.old ? '<span class="c23-ltape" style="--i:2;--n:5;--vc:#8fa39d">Skills not recorded</span>' :
          f.skills.map(function (s, k) { return '<button type="button" tabindex="-1" class="c23-ltape" style="--i:' + k + ';--z:' + (k % 2 ? 1 : -1) + ';--n:' + f.skills.length + ';--vc:' + COL[s.id] + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" title="' + esc(s.name) + '" aria-label="' + esc(s.name) + ', a layer in the flask">' + esc(s.mono) + '</button>'; }).join('') +
          qs.map(function (s, k) { return '<button type="button" tabindex="-1" class="c23-ltape c23-qd" style="--j:' + k + ';--vc:' + COL[s.id] + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" title="' + esc(s.name) + ' (queued)" aria-label="' + esc(s.name) + ', queued for the next run, floating above the liquid">' + esc(s.mono) + '</button>'; }).join('');
      }
      if (f.old) {
        el.tag.innerHTML = '<span class="c23-tape">Run ' + esc(o.num) + '</span><b>' + esc(o.title) + '</b><p><small>' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + '</small><span class="w">' + esc(olderStep(o)) + ' with <span class="nw">' + esc(o.model.name) + '</span>. Clock stopped at ' + esc(o.elapsedText) + '.</span><span class="c">Model: <span class="nw">' + esc(o.model.name) + '</span>. Skills not recorded.</span></p><p class="cause">' + esc(o.cause) + '</p><p class="t-b"><small>Last recorded</small>' + esc(o.lastRecorded) + '</p>';
      } else {
        el.tag.innerHTML = '<span class="c23-tape">Run ' + esc(r.num) + '</span><b>' + esc(r.title) + '</b><p class="t-b"><small>Last recorded ' + esc(r.lastRecorded.at) + '</small>' + esc(r.lastRecorded.text) + '</p>' + (r.cause ? '<p class="cause">' + esc(r.cause) + '</p>' : '');
      }
      el.stamp.innerHTML = 'Accepted (simulated)<small>Nothing was merged</small>';
    }
    function miniFlask(level, col, cracked, id) {
      return '<svg class="c23-mini" viewBox="0 0 360 470" aria-hidden="true"><defs><clipPath id="' + id + '"><path d="' + FLASK + '"/></clipPath></defs><path d="' + FLASK + '" fill="rgba(255,255,255,.5)"/><g clip-path="url(#' + id + ')"><rect x="0" width="360" y="' + (420 - level * 270).toFixed(1) + '" height="' + (level * 270 + 6).toFixed(1) + '" fill="' + col + '"/></g><path d="' + FLASK + '" fill="none" stroke="#55736b" stroke-width="14" stroke-linejoin="round"/>' + (cracked ? '<path d="' + CRACK + '" fill="none" stroke="#1b1d20" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>' : '') + '</svg>';
    }
    function renderShelf(v) {
      var b = v.brief, o = v.older, r = v.run;
      el.clip.innerHTML = '<span class="c23-cl-h"><span class="c23-tape">Project</span><b>' + esc(v.project.name) + '</b></span><span class="c23-cl-g">' + esc(b.goal) + '</span><u>Open the project sheet</u>';
      el.clip.setAttribute('aria-label', 'Open the project sheet for ' + v.project.name);
      if (ST.front === '42') {
        el.back.innerHTML = miniFlask(2.3 / 7, '#8fa39d', true, 'c23-m1') + '<span><b>Run ' + esc(o.num) + ' ' + esc(o.statusLabel).toLowerCase() + '</b><small>' + esc(o.stoppedAgo) + ', at step ' + o.stepNo + '</small><u>Bring it forward</u></span>';
        el.back.setAttribute('aria-label', 'Bring older run ' + o.num + ', ' + o.title + ', forward. Run #42 stays on the shelf.'); el.back.title = o.title;
      } else {
        el.back.innerHTML = miniFlask(r.progress, '#2aa7a0', v.scenario === 'interrupted', 'c23-m2') + '<span><b>Run ' + esc(r.num) + ' <span class="lg">' + esc(r.statusLabel).toLowerCase() + '</span><span class="sh">' + esc(r.statusLabel === 'Candidate ready' ? 'ready' : r.statusLabel).toLowerCase() + '</span></b><small>Step ' + r.stepNo + ' of 7, clock ' + (v.scenario === 'running' ? 'running' : 'stopped') + '</small><u>Put it back (Esc)</u></span>';
        el.back.setAttribute('aria-label', 'Put run #42 back in front');
      }
    }
    function renderPlate(v) {
      var keys = ['modelCalls', 'checkTime', 'tokens', 'cost', 'coverage'];
      var short = { tokens: 'not reported', cost: 'needs tokens', coverage: 'no tool set up', checkTime: v.scenario === 'running' ? 'not run yet' : 'never finished' };
      if (ST.front === '41') { function na(l, r) { return '<div class="c23-m na"><small>' + l + '</small><span class="v"><span class="rf-na">n/a</span><em>' + r + '</em></span></div>'; }
        el.ms.innerHTML = '<div class="c23-m"><small>Elapsed</small><span class="v"><span class="rf-mv">' + esc(v.older.elapsedText) + '</span></span></div>' + na('Check time', 'never started') + na('Tokens', 'not reported') + na('Cost', 'needs tokens') + na('Coverage', 'no tool set up'); el.next.innerHTML = nextRunLine(v); return; }
      el.ms.innerHTML = v.metrics.filter(function (m) { return keys.indexOf(m.key) >= 0; }).map(function (m) {
        return '<div class="c23-m' + (m.available ? '' : ' na') + '"><small>' + esc(MLAB[m.key] || m.label) + '</small><span class="v">' + ui.metricValue(m) + (m.available ? '' : '<em>' + esc(short[m.key] || m.reason) + '</em>') + '</span></div>'; 
      }).join('');
      el.next.innerHTML = nextRunLine(v);
    }

    /* ---------- microscope ---------- */
    function slideInfo(v, id) {
      var e = v.evidence, c = e.checks.candidate, rdy = v.scenario === 'ready';
      if (id === 'checks') return { t: c.status === 'pass' ? '52 of 52 pass' : (c.status === 'not_run' ? 'Not finished' : 'Not run yet'), tone: c.status === 'pass' ? 'ok' : (c.status === 'not_run' ? 'stop' : 'wait') };
      if (id === 'diff') return { t: v.diff.totals.files + ' of 6 files', tone: rdy ? 'ok' : 'wait' };
      if (id === 'proof') return { t: e.proof.status === 'demonstrated' ? 'Proven' : 'Half done', tone: e.proof.status === 'demonstrated' ? 'ok' : 'wait' };
      if (id === 'behavior') return { t: e.behavior.after ? 'Before, after' : 'Before only', tone: e.behavior.after ? 'ok' : 'wait' };
      if (id === 'review') return { t: rdy ? 'One caveat' : 'Not started', tone: rdy ? 'ok' : 'wait' };
      return { t: v.older.diff.path.split('/').pop(), tone: 'stop' };
    }
    function diffStat(f) { return '<b style="color:#2a7a49">+' + f.add + '</b> <b style="color:#b0392c">\u2212' + f.del + '</b>'; }
    var CAND = { pass: 'Pass', fail: 'Fail', pending: 'Not run yet', not_run: 'Not run' };
    function scopeBody(v, id, lv) {
      var e = v.evidence, c = e.checks.candidate, ok = c.status === 'pass', h = '';
      if (id === 'checks') {
        if (lv === 0) return '<div class="c23-big ' + (ok ? 'ok' : (c.status === 'not_run' ? 'stop' : 'na')) + '"><b>' + (ok ? '52 of 52' : 'Not run') + '</b><span>' + (ok ? 'checks pass on the candidate' : esc(c.label.replace(/^Not run( yet)?\.\s*/, ''))) + '</span></div><div class="c23-dish" aria-label="The eight key checks">' + e.tests.map(function (t) { return '<i class="' + (t.candidate === 'pass' ? '' : 'na') + (t.proof ? ' proof' : '') + '" title="' + esc(t.name) + '"></i>'; }).join('') + '</div><p class="c23-note c23-keynote">Eight key checks shown. The ringed one is the proof test.</p><div class="c23-duo c23-duotop"><div class="c23-card good"><small>On main</small><b>' + e.checks.base.passed + ' of ' + e.checks.base.total + ' pass</b></div>' + (ok ? '<div class="c23-card good"><small>On the candidate</small><b>52 of 52 pass</b></div>' : '<div class="c23-card na"><small>On the candidate</small><b>Not run</b></div>') + '</div><p class="c23-note c23-verd"><b>' + esc(e.verdict.text) + '</b></p>';
        if (lv === 1) return ui.testRows(v) + '<p class="c23-note">The eight checks that matter for this change. ' + c.total + ' run in full.</p>';
        return '<p class="c23-note">' + esc(e.verdict.text) + ' Main: ' + esc(e.checks.base.label) + '.</p>' + e.tests.map(function (t) { return '<div class="c23-trow"><code>' + esc(t.name) + (t.isNew ? '</code> <span class="rf-tag">new</span>' : '</code>') + '<span class="f">' + esc(t.file) + '</span><div class="cols"><span>On main: <b>' + (t.base === 'na' ? 'did not exist' : CAND[t.base]) + '</b></span><span>On the candidate: <b>' + CAND[t.candidate] + '</b></span></div>' + (t.baseMessage ? '<p class="msg">' + esc(t.baseMessage) + '</p>' : '') + '</div>'; }).join('');
      }
      if (id === 'diff') {
        if (lv === 0) return '<p class="c23-note" style="margin-top:0">' + esc(v.diff.note) + '</p>' + v.diff.files.map(function (f) { return '<div class="c23-frow"><code>' + esc(f.path) + '</code><span><span class="c23-bar2"><i style="width:' + Math.min(70, f.add * 4) + 'px"></i><b style="width:' + Math.min(40, f.del * 4) + 'px"></b></span>' + diffStat(f) + '</span><span class="st">' + (f.status === 'A' ? 'new file' : 'edited') + '</span><span class="st" style="text-align:right">' + (f.complete ? '' : 'unfinished') + '</span></div>'; }).join('') + v.diff.planned.map(function (p) { return '<div class="c23-frow"><code class="pl">' + esc(p.path) + '</code><span class="st">planned, not written yet</span></div>'; }).join('');
        if (lv === 1) return v.diff.files.map(function (f) { return f.hunks.map(function (hk) { return '<div class="c23-hrow"><b>' + esc(f.path) + '</b> <code>line ' + hk.start + ', ' + esc(hk.header) + '</code><span class="c23-pips">' + hk.skills.map(function (k) { var s = skillById(v, k); return '<i style="box-shadow:0 0 0 2px ' + COL[k] + '">' + esc(s ? s.mono : k) + '</i>'; }).join('') + '</span><p>' + esc(hk.why) + '</p></div>'; }).join(''); }).join('') + (v.diff.planned.length ? '<p class="c23-note">Not written yet: ' + v.diff.planned.map(function (p) { return esc(p.path); }).join(', ') + '</p>' : '');
        return ui.diffAll(v, { why: true, split: ST.wide && ctx.size().w > 1250 });
      }
      if (id === 'proof') {
        var pa = e.proof.after;
        if (lv === 0) return '<div class="c23-duo"><div class="c23-card bad"><small>On main</small><b>Fails</b><p>The new test catches the bug.</p></div>' + (pa.recorded ? '<div class="c23-card good"><small>On the candidate</small><b>Passes</b><p>Same test, same inputs.</p></div>' : '<div class="c23-card na"><small>On the candidate</small><b>Not recorded</b><p>' + esc(pa.detail) + '</p></div>') + '</div><p class="c23-note">Proof of fix: <b>' + esc(e.proof.statusLabel) + '</b>. A fix counts as proven only when one test fails on main and passes on the candidate.</p>';
        h = '<h3>' + esc(e.proof.statusLabel) + '</h3><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + (pa.recorded ? '' : '<span class="rf-na">n/a</span> ') + esc(pa.detail) + '</p>';
        if (lv === 2) { var tf = v.diff.files.filter(function (f) { return f.path === 'tests/test_rebook.py'; })[0]; if (tf) h += '<h3>The test, as written</h3>' + ui.diff(tf, { only: 'trebook-1' }); }
        return h;
      }
      if (id === 'behavior') {
        var b = e.behavior, bf = b.before, af = b.after;
        h = (lv === 2 ? '<p class="c23-note" style="margin-top:0">' + esc(b.request) + '</p>' : '') + '<div class="c23-duo"><div class="c23-card bad"><small>' + esc(bf.label) + '</small><b>' + esc(bf.headline) + '</b>' + (lv ? bf.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') : '') + '</div>' +
          (af ? '<div class="c23-card good"><small>' + esc(af.label) + '</small><b>' + esc(af.headline) + '</b>' + (lv ? af.lines.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') : '') + '</div>' : '<div class="c23-card na"><small>On the candidate</small><b>Not recorded</b><p>' + esc(b.afterNote) + '</p></div>') + '</div>';
        return h + (lv === 0 ? '<p class="c23-note">What the traveler sees, before and after. Open Medium for the lines.</p>' : '');
      }
      if (id === 'review') {
        var rv = e.review;
        h = '<div class="c23-big ' + (rv.status === 'not_started' ? 'na' : 'ok') + '"><b style="font-size:' + (lv === 0 ? 34 : 26) + 'px">' + esc(rv.statusLabel) + '</b><span>' + esc(v.models.reviewer.name) + ' reviews. It is never the model that wrote the change (' + esc(v.models.active.name) + ').</span></div>';
        if (lv >= 1) h += '<h3>Reviewer’s caveat</h3><p>' + (rv.caveat ? esc(rv.caveat) : '<span class="rf-na">n/a</span> Review has not started, so there is no caveat to read.') + '</p>';
        if (lv === 2) h += '<h3>Safety and scope</h3><p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p><p class="c23-note">' + esc(v.models.reviewerRule) + '</p>';
        return h;
      }
      var od = v.older.diff;   /* the older run's half change */
      var file = { path: od.path, status: 'M', add: od.add, del: od.del, complete: false, hunks: [{ id: 'old-1', start: 1, header: 'round_fare, unfinished', skills: [], why: '', lines: od.lines, add: od.add, del: od.del }] };
      if (lv === 0) return '<div class="c23-big na"><b style="font-size:30px">Half a change</b><span>' + esc(od.path) + ', +' + od.add + ' −' + od.del + '. Stopped at step ' + v.older.stepNo + '.</span></div><p class="c23-note">' + esc(v.older.evidence) + '</p>';
      return ui.diff(file, {}) + '<p class="c23-note">' + esc(v.older.evidence) + '</p>';
    }
    ui.diffStat = ui.diffStat || function (f) { return '<b style="color:#2a7a49">+' + f.add + '</b> <b style="color:#b0392c">−' + f.del + '</b>'; };
    /* what the next detent gives you, so a coarse view never looks finished when it is not */
    var HINT = {
      checks: ['<b>Turn to Medium:</b> the eight checks that matter, on main and on the candidate.', '<b>Turn to Fine:</b> adds the file and the failure message behind each check.'],
      diff: ['<b>Turn to Medium:</b> every change, with the reason and the skills behind it.', '<b>Turn to Fine:</b> the code, line by line. Widen the view for a side-by-side.'],
      proof: ['<b>Turn to Medium:</b> the proof test and what happened on main and on the candidate.', '<b>Turn to Fine:</b> the test as it is written.'],
      behavior: ['<b>Turn to Medium:</b> the lines a traveler would see, before and after.', '<b>Turn to Fine:</b> adds the request this change answers.'],
      review: ['<b>Turn to Medium:</b> the reviewer’s caveat, or a plain note that there is none yet.', '<b>Turn to Fine:</b> adds the safety and scope notes.'],
      old: ['<b>Turn to Medium:</b> the half-finished change this run left in the file.', '']
    };
    function renderScope(v) {
      var slides = SLIDES.slice(); if (ST.front === '41') slides.push(['old', 'Run #41']);
      if (ST.front !== '41' && ST.slide === 'old') ST.slide = ST.prevSlide;
      var tl = el.tray.scrollLeft;
      el.tray.classList.toggle('is-six', slides.length > 5);
      el.tray.innerHTML = slides.map(function (s) { var inf = slideInfo(v, s[0]), lab = s[1] + ': ' + inf.t; return '<button type="button" class="c23-slide tone-' + inf.tone + (ST.slide === s[0] ? ' is-on' : '') + '" data-c23="slide" data-v="' + s[0] + '" aria-pressed="' + (ST.slide === s[0]) + '" aria-label="' + esc(lab) + '" title="' + esc(lab) + '"><b>' + s[1] + '</b><span class="st"><i></i><span class="tx">' + esc(inf.t) + '</span></span></button>'; }).join('');
      el.tray.scrollLeft = tl;
      var on = el.tray.querySelector('.is-on');
      if (on && el.tray.scrollWidth > el.tray.clientWidth + 1) { var tr = ctx.rectOf(el.tray), rr = ctx.rectOf(on); if (rr.x < tr.x) el.tray.scrollLeft -= tr.x - rr.x; else if (rr.x + rr.w > tr.x + tr.w) el.tray.scrollLeft += rr.x + rr.w - (tr.x + tr.w); }
      var nm = (slides.filter(function (s) { return s[0] === ST.slide; })[0] || slides[0])[1];
      el.which.textContent = 'Slide under the lens: ' + nm;
      el.wbtn.innerHTML = ST.wide ? '<button type="button" class="c23-sbtn" data-c23="narrow">' + icon('collapse', 14) + ' Back to the bench</button>' : '<button type="button" class="c23-sbtn" data-rf-open="evidence" data-c23="widen">' + icon('expand', 14) + ' Examine evidence</button>';
      el.scope.classList.toggle('is-wide', ST.wide); root.classList.toggle('is-wide', ST.wide);
      var hint = (HINT[ST.slide] || [])[ST.level];
      var html = '<div class="c23-vpin">' + scopeBody(v, ST.slide, ST.level) + '</div>' + (hint ? '<p class="c23-nxt">' + hint + '</p>' : '');
      if (html !== lastVp) { el.vp.innerHTML = html; lastVp = html; }
      el.vp.classList.toggle('is-poster', ST.level === 0 && ST.slide !== 'diff');
      var nx = el.vp.querySelector('.c23-nxt'); if (nx) { nx.hidden = false; if (el.vp.scrollHeight > el.vp.clientHeight + 1) nx.hidden = true; }   /* the hint only fills spare room, it never makes a view scroll */
      var d = v.decision;
      el.peek.innerHTML = '<span class="c23-flag' + (d.answered ? ' ok' : (d.blocking ? '' : ' soft')) + '">' + (d.answered ? 'Signed (simulated)' : (d.blocking ? 'Blocking' : 'Not blocking')) + '</span><b title="' + esc(d.question) + '">' + esc(d.question) + '</b><button type="button" class="c23-sbtn" data-c23="narrow" data-v="peek">' + (d.answered ? 'Back to the bench' : 'Answer it on the bench') + '</button>';
      el.badge.textContent = LEVELS[ST.level] + ' focus';
      if (!ST.focusDrag) el.range.value = ST.level;
      [].forEach.call(el.dets, function (b, k) { b.setAttribute('aria-pressed', k === ST.level); });
      el.range.setAttribute('aria-valuetext', LEVELS[ST.level]);
    }
    function scopeRefresh(to, fb) { keepFocus(function () { renderScope(ctx.view()); }, to, fb); }
    function reseat(anim) { lastVp = ''; el.vp.scrollTop = 0; scopeRefresh(); if (anim) { el.vp.classList.remove('c23-slidein'); void el.vp.offsetWidth; el.vp.classList.add('c23-slidein'); } }
    function setSlide(id) { if (id === 'old' && ST.front !== '41') return; if (ST.slide !== 'old') ST.prevSlide = ST.slide; ST.slide = id; reseat(true); }
    function setLevel(n) { ST.level = RF.clamp(n, 0, 2); el.vp.style.filter = ''; reseat(false); }
    function setWide(on, to, fb) { ST.wide = on; lastVp = ''; scopeRefresh(to, fb); }

    /* ---------- notebook ---------- */
    function renderNb(v) {
      var d = v.decision, others = v.decisions.slice(1), pend = others.filter(function (x) { return x.pending; }).length;
      if (ST.pickFor !== d.id) { ST.pickFor = d.id; ST.pick = d.answered || ''; }
      if (d.answered) ST.pick = d.answered;
      el.tabs.innerHTML = [['decision', 'Decision', d.pending ? '<span class="dot"></span>' : '', d.pending ? 'needs you' : 'signed'], ['queue', 'Queue', '', pend + ' waiting'], ['margin', 'Margin notes', '', v.chat.messages.length + ' notes']].map(function (t) {
        return '<button type="button" role="tab" class="c23-ntab" data-c23="tab" data-v="' + t[0] + '" aria-selected="' + (ST.tab === t[0]) + '" tabindex="' + (ST.tab === t[0] ? 0 : -1) + '">' + t[2] + t[1] + '<small>' + t[3] + '</small></button>'; }).join('');
      if (ST.tab === 'decision') {
        ST.tabBuilt = '';
        var flag = d.answered ? '<span class="c23-flag ok">Signed (simulated)</span>' : '<span class="c23-flag' + (d.blocking ? '' : ' soft') + '">' + (d.blocking ? 'Blocking' : 'Not blocking') + '</span>';
        el.pl.innerHTML = '<div data-rf="decision"><div class="c23-due">' + flag + (d.answered ? '' : '<span>' + esc(d.due) + '</span>') + '</div><h2 class="c23-q">' + esc(d.question) + '</h2><p class="c23-why">' + esc(d.why) + '</p>' +
          (d.checklist ? '<div class="c23-chk" data-rf="checklist">' + d.checklist.map(function (c) { return '<span title="' + esc(c.detail) + '">' + icon('check', 13) + '<span><b>' + esc(c.label) + '</b><i class="d">: ' + esc(c.detail) + '</i></span></span>'; }).join('') + '</div>' : '') + '</div>';
        var pk = ST.pick, po = d.options.filter(function (o) { return o.id === pk; })[0], tabOpt = po ? po.id : d.options[0].id;
        el.pr.innerHTML = '<p class="c23-ph">' + (d.answered ? 'Protocol you signed (the others were not taken)' : 'Protocol: tick one, then sign') + '</p><div class="c23-opts" role="radiogroup" aria-label="Protocol options">' + d.options.filter(function (o) { return !d.answered || o.id === d.answered; }).map(function (o) {
          return '<button type="button" class="c23-opt" role="radio" data-c23="opt" data-v="' + esc(o.id) + '" aria-checked="' + (pk === o.id) + '" tabindex="' + (tabOpt === o.id ? 0 : -1) + '"' + (d.answered ? ' aria-disabled="true"' : '') + '><span class="c23-box">' + (pk === o.id ? icon('check', 14) : '') + '</span><b>' + esc(o.label) + (o.recommended ? '<em>recommended</em>' : '') + '</b><small>' + esc(o.hint) + '</small></button>'; }).join('') + '</div>' +
          (d.answered ? '<div class="c23-signed"><svg viewBox="0 0 150 40" aria-hidden="true"><path d="M6 30 C14 6 22 34 32 16 S50 8 56 26 S76 30 84 14 S104 26 118 12 S134 22 144 10" fill="none" stroke="#1d3c8a" stroke-width="2.6" stroke-linecap="round"/></svg><span><b>Recorded in this demo only.</b> <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></span><p>' + esc(d.answeredOption.consequence) + '</p></div>'
            : '<div class="c23-sign"><i>×</i><button type="button" class="c23-signbtn' + (po ? ' is-ready' : '') + '" data-c23="sign"' + (po ? '' : ' aria-disabled="true"') + '>' + (po ? 'Sign here to record: ' + esc(po.label) : 'Tick a protocol, then sign here') + '</button></div>');
      } else if (ST.tab === 'queue') {
        ST.tabBuilt = '';
        function qi(q) { return '<div class="c23-qitem"><span class="c23-flag soft">' + (q.priority === 'later' ? 'Later' : 'Soon') + '</span><h3>' + esc(q.question) + '</h3><p>' + esc(q.why) + '</p>' + (q.answered ? '<p class="c23-qdone">' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></p>' : '<div class="c23-qrow">' + q.options.map(function (o) { return '<button type="button" class="c23-qbtn" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + (o.recommended ? '<em>recommended</em>' : '') + '</button>'; }).join('') + '</div>') + '</div>'; }
        el.pl.innerHTML = others[0] ? qi(others[0]) : ''; el.pr.innerHTML = others[1] ? qi(others[1]) : '<p class="c23-empty">That is everything in the queue.</p>';
      } else {
        if (ST.tabBuilt !== 'margin') { ST.tabBuilt = 'margin'; el.pl.innerHTML = '<div class="c23-mthread"></div>'; el.pr.innerHTML = '<p class="c23-ph">Write a margin note</p>' + ui.chatForm('Ask about this run') + '<p class="c23-honest">Margin notes are simulated: no model is called and nothing in the project changes. The decision stays on the Decision tab.</p>'; }
        var th = el.pl.querySelector('.c23-mthread'), atEnd = el.pl.scrollTop + el.pl.clientHeight >= el.pl.scrollHeight - 30;
        th.innerHTML = ui.chatThread(v); if (atEnd) el.pl.scrollTop = el.pl.scrollHeight;
      }
    }

    /* ---------- project sheet ---------- */
    function renderSheet(v) {
      el.sheet.classList.toggle('is-on', ST.sheet);
      if (!ST.sheet) { el.sheet.innerHTML = ''; return; }
      var prevB = el.sheet.querySelector('.c23-sh-b'), keepTop = prevB ? prevB.scrollTop : 0;
      var b = v.brief, KN = { fact: ['Fact', '#2a7a49'], hypothesis: ['Hypothesis, not verified', '#94600a'], rejected: ['Rejected approach', '#b0392c'], preference: ['Preference', '#1c6aa8'], issue: ['Known issue', '#6b4c9a'] };
      var li = function (arr) { return '<ul>' + arr.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; };
      el.sheet.innerHTML = '<div class="c23-sh" role="dialog" aria-label="Project sheet"><div class="c23-sh-h"><span class="c23-tape">Project</span><b>' + esc(v.project.name) + '</b><span class="s">' + esc(v.project.tagline) + '. Base: main ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass.</span><button type="button" class="c23-sbtn" data-c23="sheet-close" style="margin-left:0">' + icon('x', 14) + ' Hang it back</button></div>' +
        '<div class="c23-sh-b" tabindex="0" aria-label="Project sheet contents"><p class="req">' + esc(b.request) + '</p>' +
        '<div><h3>Goal</h3><p>' + esc(b.goal) + '</p><h3>Constraints</h3>' + li(b.constraints) + '<h3>Done means</h3>' + li(b.done) + '</div>' +
        '<div><h3>Project notes</h3>' + v.notes.map(function (n) { var k = KN[n.kind] || [n.kind, '#2a7a49']; return '<div class="c23-note-i' + (n.kind === 'hypothesis' ? ' hyp' : '') + '" style="--nk:' + k[1] + '"><i>' + k[0] + '</i>' + esc(n.text) + '<small>' + esc(n.source) + '</small></div>'; }).join('') + '</div>' +
        '<div><h3>Files this run touches</h3><div class="c23-files">' + v.files.filter(function (f) { return f.status; }).map(function (f) { return '<div><code>' + esc(f.path) + '</code><span>' + (f.status === 'planned' ? 'planned, not written' : (f.status === 'older' ? 'half-edited by run #41' : '+' + f.add + ' \u2212' + f.del)) + '</span></div>'; }).join('') + '</div></div></div><div class="c23-sh-more" hidden aria-hidden="true"><span>More below, scroll to read on</span></div></div>';
      var sb = el.sheet.querySelector('.c23-sh-b'), mr = el.sheet.querySelector('.c23-sh-more');
      var more = function () { mr.hidden = !(sb.scrollTop + sb.clientHeight < sb.scrollHeight - 6); };
      sb.addEventListener('scroll', more); sb.scrollTop = keepTop; more();
    }

    /* Focus survives every re-render. Buttons that get rebuilt are found again by a stable selector. Candidates, in order:
       `to` (where focus should go after this action), the same control again, `fb` (a fall-back when the control went away).
       If none can take focus the root itself does, so Esc and the number keys keep working after a mouse click. */
    function focusSels(a) {
      var out = [], k = a.getAttribute && a.getAttribute('data-c23'), act = a.getAttribute && a.getAttribute('data-act'), dec = a.getAttribute && a.getAttribute('data-decision');
      if (a.classList.contains('c23-vial')) out.push('.c23-vial[data-skill="' + a.getAttribute('data-skill') + '"]');
      else if (k) {
        out.push('[data-c23="' + k + '"]' + (a.getAttribute('data-v') !== null ? '[data-v="' + a.getAttribute('data-v') + '"]' : ''));
        if (k === 'sign') out.push('[data-c23="tab"][data-v="decision"]');
      } else if (act === 'answer') out.push('[data-act="answer"][data-decision="' + dec + '"][data-option="' + a.getAttribute('data-option') + '"]', '[data-act="unanswer"][data-decision="' + dec + '"]');
      else if (act === 'unanswer') out.push('[data-act="unanswer"][data-decision="' + dec + '"]', '.c23-qbtn[data-decision="' + dec + '"]', '.c23-opt');
      return out;
    }
    function keepFocus(fn, to, fb) {
      var rn = root.getRootNode(), a = rn.activeElement, had = !!(a && a !== root && root.contains(a)), cands = [];
      if (had) cands = focusSels(a);
      fn();
      if (ctx.static) return;
      cands = (to ? [to] : []).concat(cands, had && fb ? [fb] : []);
      for (var i = 0; i < cands.length; i++) {
        var n = root.querySelector(cands[i]); if (!n || !n.getClientRects().length || root.ownerDocument.defaultView.getComputedStyle(n).visibility === 'hidden') continue;
        if (rn.activeElement === n) return;
        try { n.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
        if (rn.activeElement === n) return;
      }
      if ((had || to) && !(rn.activeElement && root.contains(rn.activeElement))) ctx.focus();
    }
    function render(v) { keepFocus(function () { renderAll(v); }); }
    function renderAll(v) {
      renderBar(v); renderRack(v); renderDial(v); renderFlask(v); renderShelf(v); renderPlate(v); renderScope(v); renderNb(v); renderSheet(v);
    }
    function renderSheetKeep(to) { keepFocus(function () { renderSheet(ctx.view()); }, to); }
    function renderNbKeep(to) { keepFocus(function () { renderNb(ctx.view()); }, to); }

    /* ---------- interactions ---------- */
    root.addEventListener('click', function (e) {
      if (performance.now() - ST.suppressAt < 350) { ST.suppressAt = -1e9; e.preventDefault(); e.stopPropagation(); return; }
      var t = e.target.closest ? e.target.closest('[data-c23]') : null; if (!t) return;
      var a = t.getAttribute('data-c23'), val = t.getAttribute('data-v'), v = ctx.view();
      if (a === 'swap') { ST.front = ST.front === '42' ? '41' : '42'; if (ST.front === '41') { ST.prevSlide = ST.slide === 'old' ? ST.prevSlide : ST.slide; ST.slide = 'old'; } else if (ST.slide === 'old') ST.slide = ST.prevSlide; lastVp = ''; render(v); el.vp.classList.remove('c23-slidein'); void el.vp.offsetWidth; el.vp.classList.add('c23-slidein'); }
      else if (a === 'slide') setSlide(val);
      else if (a === 'level') setLevel(parseInt(val, 10));
      else if (a === 'widen') setWide(true, '[data-c23="narrow"]');
      else if (a === 'narrow') setWide(false, '[data-c23="widen"]');
      else if (a === 'sheet') { ST.sheet = true; renderSheetKeep('[data-c23="sheet-close"]'); }
      else if (a === 'sheet-close') { ST.sheet = false; renderSheetKeep('[data-c23="sheet"]'); }
      else if (a === 'tab') { ST.tab = val; ST.tabBuilt = ''; renderNbKeep(); }
      else if (a === 'opt') { if (!v.decision.answered) { ST.pick = val; renderNbKeep(); } }
      else if (a === 'sign') { if (!ST.pick) { ctx.toast('Tick a protocol first, then sign.', 'warn'); return; } var r = store.answer(v.decision.id, ST.pick); ctx.toast(r.reason, r.ok ? '' : 'warn'); }
    }, true);
    function back() {
      var fb;
      if (ST.sheet) { ST.sheet = false; fb = '[data-c23="sheet"]'; }
      else if (ST.wide) { ST.wide = false; lastVp = ''; fb = '[data-c23="widen"]'; }
      else if (ST.front === '41') { ST.front = '42'; if (ST.slide === 'old') ST.slide = ST.prevSlide; lastVp = ''; fb = '[data-c23="swap"]'; }
      else return false;
      keepFocus(function () { renderAll(ctx.view()); }, null, fb); return true;
    }
    /* arrow keys inside the two groups that are really single controls: the protocol options (radio) and the notebook tabs */
    function arrowGroup(e, group, sel) {
      var items = [].slice.call(group.querySelectorAll(sel)), i = items.indexOf(e.target); if (i < 0) return false;
      var fwd = e.key === 'ArrowDown' || e.key === 'ArrowRight';
      var n = items[(i + (fwd ? 1 : items.length - 1)) % items.length]; e.preventDefault();
      return n;
    }
    ctx.onKey(function (e) {
      if (e.key === 'Escape') { if (back()) e.preventDefault(); return; }
      var tg = (e.target && e.target.tagName || '').toLowerCase(), cl = e.target && e.target.classList;
      if (cl && /^Arrow(Up|Down|Left|Right)$/.test(e.key)) {
        if (cl.contains('c23-opt') && !ctx.view().decision.answered) { var o = arrowGroup(e, el.pr, '.c23-opt'); if (o) { ST.pick = o.getAttribute('data-v'); renderNbKeep('[data-c23="opt"][data-v="' + ST.pick + '"]'); } return; }
        if (cl.contains('c23-ntab') && /Up|Down/.test(e.key)) { var n = arrowGroup(e, el.tabs, '.c23-ntab'); if (n) { ST.tab = n.getAttribute('data-v'); ST.tabBuilt = ''; renderNbKeep('[data-c23="tab"][data-v="' + ST.tab + '"]'); } return; }
      }
      if (/input|textarea/.test(tg) && e.target.type !== 'range') return;
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (/^[1-5]$/.test(e.key)) setSlide(SLIDES[parseInt(e.key, 10) - 1][0]);
      else if (e.key === '+' || e.key === '=') setLevel(ST.level + 1);
      else if (e.key === '-' || e.key === '−') setLevel(ST.level - 1);
      else if (e.key === 'w' || e.key === 'W') setWide(!ST.wide, null, ST.wide ? '[data-c23="widen"]' : '[data-c23="narrow"]');
    });

    /* focus knob: blur between the detents, snap on release */
    el.range.addEventListener('input', function () {
      var x = parseFloat(el.range.value), n = Math.round(x), dist = Math.abs(x - n); ST.focusDrag = true;
      el.vp.style.filter = dist > .04 ? 'blur(' + (dist * 9).toFixed(1) + 'px)' : '';
      if (n !== ST.level) { ST.level = n; lastVp = ''; var keep = ST.focusDrag; renderScope(ctx.view()); }
    });
    el.range.addEventListener('change', function () { ST.focusDrag = false; el.vp.style.filter = ''; el.range.value = ST.level; renderScope(ctx.view()); });
    el.range.addEventListener('keydown', function (e) {
      var k = e.key; if (k === 'ArrowLeft' || k === 'ArrowDown') { e.preventDefault(); setLevel(ST.level - 1); } else if (k === 'ArrowRight' || k === 'ArrowUp') { e.preventDefault(); setLevel(ST.level + 1); }
    });

    /* model dial: drag the knob around, or press arrows. The reviewer-only stop refuses with the store's own reason. */
    function nearestStop(a) { var best = 0; ARC.forEach(function (s, k) { if (Math.abs(s.a - a) < Math.abs(ARC[best].a - a)) best = k; }); return best; }
    function pickStop(k) {
      var r = store.pickModel(ARC[k].id); ctx.toast(r.reason, r.ok ? '' : 'warn');
      if (!r.ok) { el.knob.classList.add('shake'); ctx.after(450, function () { el.knob.classList.remove('shake'); }); }
      renderDial(ctx.view());
    }
    ctx.drag(el.knob, {
      start: function () { el.knob.focus({ preventScroll: true }); dragging = true; el.knob.classList.add('is-drag'); },
      move: function (m) {
        var r = ctx.rectOf(el.knob), cx = r.x + r.w / 2, cy = r.y + r.h / 2, a = Math.atan2(m.x - cx, -(m.y - cy)) * 180 / Math.PI; a = RF.clamp(a, -140, 140);
        el.needle.style.transform = 'rotate(' + a.toFixed(1) + 'deg)'; var near = nearestStop(a);
        [].forEach.call(root.querySelectorAll('.c23-stop'), function (b, k) { b.classList.toggle('is-near', k === near); }); dragging = near;
      },
      end: function (o) { var near = dragging; dragging = null; el.knob.classList.remove('is-drag'); [].forEach.call(root.querySelectorAll('.c23-stop'), function (b) { b.classList.remove('is-near'); }); if (o.moved && typeof near === 'number') pickStop(near); else renderDial(ctx.view()); }
    });
    el.knob.addEventListener('keydown', function (e) {
      var v = ctx.view(), cur = 0; ARC.forEach(function (s, k) { if (s.id === v.models.next.id) cur = k; });
      if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { e.preventDefault(); if (cur < 3) pickStop(cur + 1); }
      else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { e.preventDefault(); if (cur > 0) pickStop(cur - 1); }
    });

    /* vials: drag a shelf vial into the flask to queue it. A vial already in the next run leaves it only when it is carried well clear of where it
       started and released back on the rack. A press that wobbles a few pixels is still a plain click (it opens the label card and changes nothing). */
    var DRAG_MIN = 14, LEAVE_MIN = 44, ghost = null, from = { x: 0, y: 0 };
    function dropAt(x, y) {
      var z = ctx.rectOf(el.zone), r = ctx.rectOf(el.rack);
      return { zone: !ST.wide && x >= z.x && x <= z.x + z.w && y >= z.y && y <= z.y + z.h, rack: x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h };
    }
    function dist(x, y) { return Math.sqrt((x - from.x) * (x - from.x) + (y - from.y) * (y - from.y)); }
    ctx.drag(el.rack, {
      selector: '.c23-vial',
      start: function (e, p0) { from = { x: p0.x, y: p0.y }; },
      move: function (m) {
        var inNext = m.target.getAttribute('data-in') === '1', far = dist(m.x, m.y);
        if (!ghost) {
          if (far < DRAG_MIN) return;
          var s = skillById(ctx.view(), m.target.getAttribute('data-skill'));
          ghost = root.ownerDocument.createElement('div'); ghost.className = 'c23-ghost'; ghost.style.setProperty('--vc', COL[s.id]); ghost.innerHTML = tubeHtml(s) + esc(s.name); root.appendChild(ghost);
          m.target.classList.add('is-lifted');
        }
        ghost.style.transform = 'translate(' + (m.x - 40) + 'px,' + (m.y - 20) + 'px)';
        var d = dropAt(m.x, m.y);
        el.zone.classList.toggle('is-drop', !inNext && d.zone); el.rack.classList.toggle('is-drop', inNext && d.rack && far >= LEAVE_MIN);
      },
      end: function (o) {
        var t = o.target, inNext = t.getAttribute('data-in') === '1', id = t.getAttribute('data-skill'), real = !!ghost;
        if (ghost) { ghost.parentNode.removeChild(ghost); ghost = null; }
        t.classList.remove('is-lifted'); el.zone.classList.remove('is-drop'); el.rack.classList.remove('is-drop');
        if (!real) return;   /* under the drag distance: an ordinary click, let it open the label card */
        ST.suppressAt = performance.now();
        var p = ctx.point(o.e), d = dropAt(p.x, p.y), far = dist(p.x, p.y), s = skillById(ctx.view(), id);
        if (!inNext && d.zone) { var r = store.toggleSkill(id); ctx.toast(r.reason); }
        else if (inNext && d.rack && far >= LEAVE_MIN) { var r2 = store.toggleSkill(id); ctx.toast(r2.reason); }
        else if (inNext && d.rack) ctx.toast('Nothing changed. To leave ' + s.name + ' out of the next run, carry it further and let go on the rack.');
        else if (inNext && d.zone) ctx.toast(s.name + ' is already in the next run. Drag it back onto the rack to leave it out.');
        else if (ST.wide && !inNext) ctx.toast('The flask is behind the wide view. Press Esc, then drag ' + s.name + ' again.', 'warn');
        else ctx.toast(inNext ? 'Dropped outside the rack, so ' + s.name + ' stays in the next run.' : 'Dropped outside the flask. ' + s.name + ' stays on the shelf.', 'warn');
      }
    });

    ctx.subscribe(render);
  }
});
