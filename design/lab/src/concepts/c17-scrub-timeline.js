/* c17 Scrub Timeline. Family 4, Run and review desks.
   Primary interaction: drag the playhead (or click the ruler, or use the arrow keys) and the detail pane rebuilds what run #42 had written,
   checked and known at that moment. Live follows the clock while Running; the playhead can never pass the end of the record.
   Way back: the Live / Jump to end button, End, Esc, or the Back to now button. */
RF.register({
  id: 'c17', n: 17, family: 'desk', name: 'Scrub Timeline',
  oneLine: 'Drag a playhead along the run and the detail pane rebuilds what it had written, checked and known at that moment.',
  howItWorks: 'The top of the screen is a video-editor timeline: seven step clips, a tick for every recorded event, a lane for run #41 and a lane for your chat. Drag the orange playhead and the pane below rebuilds the run as it stood then: the step, the event, the diff written so far, which checks and reviews existed. While Running the playhead rides the live edge; Interrupted and Ready end where the record ends.',
  tryThis: ['Drag the orange playhead left from the end. Watch the diff un-write itself hunk by hunk and the step strip step back.', 'Press the left and right arrow keys to jump between recorded events. Shift moves 10 seconds, Home and End go to the ends, Esc returns to now.', 'Switch on Show older run #41, then scrub past 03:12 to see run #41 hit its break mark while #42 carries on.', 'Open Evidence at this moment and scrub back before 02:21: the proof of fix un-records. Click a recorded time to jump to it.', 'Click the amber flag at the end of the timeline to jump to the decision and answer it.'],
  bestFor: 'Seeing how a run got here, and what it knew at any moment, without reading a log.',
  tradeoff: 'Time is the only way in, so reaching one file or one decision means finding its moment on the timeline first.',
  visual: 'Editing suite: slate ground, dusty clip colours, an orange-red playhead and a pale reading pane for the detail.',
  accent: '#ff5a36',
  modules: {
    chat: 'A one-line dock under the detail pane, closed by default. Sent messages appear as ticks on the You lane.',
    model: 'Chip in the header opens the model picker. The Run lane label names the writer; the review card names the reviewer.',
    skills: 'Monogram chips in the header, and on the step clips where a skill shaped a hunk. The Skills in play card shows each one at the playhead.',
    project: 'A Brief button in the header (it previews the request) drops down the request, constraints, definition of done, project notes and the base commit.',
    run: 'The whole timeline: step clips, event ticks, live edge or stop marker, and the playhead that rebuilds the detail pane.',
    evidence: 'The "Evidence at this moment" tab shows proof, checks and review as they stood at the playhead. Each item links to when it was recorded.',
    decisions: 'A full-height panel on the right that always shows the current decision with its evidence, and the other waiting decisions under it. An amber flag at the end of the timeline jumps to it.'
  },
  css: `
.rf-root { --rf-bg: #262b38; --rf-surface: #ffffff; --rf-wash: #f1f3f7; --rf-wash2: #e2e6ef; --rf-fg: #1d2230; --rf-muted: #566073; --rf-line: #cfd5e1; --rf-accent: #34508a; --rf-on-accent: #fff; --rf-live: #2f5fb8;
  --rf-ok: #1f7a46; --rf-bad: #b3321f; --rf-warn: #8a5a00;
  --rf-font: Inter, "Segoe UI", system-ui, -apple-system, sans-serif; --rf-mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.c17-app { position: absolute; inset: 0; display: flex; flex-direction: column; background: #262b38; color: #e8ebf2; font-variant-numeric: tabular-nums; }
.c17-dark { --rf-fg: #e8ebf2; --rf-muted: #a9b2c6; --rf-line: #475069; --rf-surface: #3a4259; --rf-wash: #2b3040; --rf-wash2: #3a4259; --rf-accent: #9db9ea; --rf-focus: #ffb199; }
.c17-dark .rf-status.t-live { color: #8fb8ff; } .c17-dark .rf-status.t-ok { color: #7fd6a0; } .c17-dark .rf-status.t-stop { color: #ff8e7c; }
.c17-dark .rf-dot.t-live { background: #8fb8ff; } .c17-dark .rf-dot.t-ok { background: #7fd6a0; } .c17-dark .rf-dot.t-stop { background: #ff8e7c; }
.k-blue { --k: #8fb0e6; --kd: #2c5799; } .k-amber { --k: #e3bf6e; --kd: #7a5600; } .k-olive { --k: #b4c27a; --kd: #4d5c1f; } .k-green { --k: #86d3a1; --kd: #1c6a3b; } .k-mauve { --k: #c9a1d6; --kd: #6a3b7a; } .k-grey { --k: #8a93a8; --kd: #4b5468; }

/* header: one row. The Brief button (it previews the request) drops down the request, constraints, done list and project notes. */
.c17-head { flex: none; height: 52px; display: flex; align-items: center; gap: 14px; padding: 0 18px; position: relative; z-index: 31; }
.c17-brand { display: flex; flex-direction: column; align-items: flex-start; line-height: 1.2; flex: none; color: #e8ebf2; } .c17-brand b { font-size: 16px; font-weight: 700; letter-spacing: -.005em; white-space: nowrap; } .c17-brand small { font-size: 12px; color: #a9b2c6; white-space: nowrap; }
.c17-briefbtn { flex: 0 1 300px; min-width: 0; display: flex; align-items: center; gap: 9px; height: 40px; padding: 0 9px 0 11px; border: 1px solid #5a6685; border-radius: 8px; background: #343b4e; color: #e8ebf2; text-align: left; font-size: 12.5px; line-height: 1.25; } .c17-briefbtn:hover, .c17-briefbtn[aria-expanded="true"] { border-color: #9db9ea; background: #3d4660; } .c17-briefbtn > .rf-ic { flex: none; color: #9db9ea; } .c17-bt { flex: 1; min-width: 0; color: #cfd5e3; } .c17-bt > b { color: #9db9ea; font-weight: 700; font-size: 13px; } .c17-clamp { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; } .c17-cv { transition: transform .2s; } .c17-briefbtn[aria-expanded="true"] .c17-cv { transform: rotate(180deg); }

.c17-run { flex: 1 0 auto; min-width: 0; display: flex; flex-direction: column; gap: 3px; padding-left: 18px; border-left: 1px solid #3d455c; }
.c17-rtitle { font-size: 14px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c17-rtitle b { color: #ffb199; font-weight: 700; margin-right: 4px; }
.c17-rstat { display: flex; align-items: center; gap: 14px; font-size: 13px; white-space: nowrap; } .c17-rstat > * { flex: none; } .c17-rstat > .c17-rstep { flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; color: #cfd5e3; }
.c17-rsc { display: none; } .c17-rclock { font: 700 13px var(--rf-mono); color: #fff; padding: 1px 7px; border-radius: 4px; background: #1c202b; }
.c17-modelbox { display: flex; flex-direction: column; align-items: flex-start; gap: 1px; flex: none; } .c17-modelbox .rf-model { padding: 2px 10px; } .c17-modelbox small { font-size: 12px; line-height: 1.15; color: var(--rf-muted); padding-left: 2px; }
.c17-dark .rf-model { background: #303646; border-color: #4a5471; color: #e8ebf2; } .c17-dark .rf-model:hover { border-color: #9db9ea; }
.c17-skills { flex: none; display: flex; align-items: center; gap: 6px; } .c17-skills > .c17-mono { width: 26px; height: 26px; } .c17-skcap { font-size: 12px; color: var(--rf-muted); margin: 0 2px; white-space: nowrap; }
.c17-sep { width: 1px; height: 26px; background: #4a5471; margin: 0 6px; }
.c17-mono { display: inline-grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; font: 700 12px/1 var(--rf-font); letter-spacing: .01em; background: #e8ebf2; color: #14171f; transition: transform .12s; }
.c17-mono:hover { transform: translateY(-1px); background: #fff; } .c17-mono.off { background: transparent; color: #cfd5e3; box-shadow: inset 0 0 0 1.5px #6a7490; border-radius: 50%; } .c17-mono.off:hover { box-shadow: inset 0 0 0 1.5px #c3cce0; }
.c17-bp { position: absolute; left: 0; right: 0; top: 52px; z-index: 30; display: none; grid-template-columns: 1.1fr 1fr 1.5fr; gap: 28px; padding: 18px 22px 20px; max-height: calc(100cqh - 84px); overflow: auto; background: #2d3342; border-bottom: 3px solid #ff5a36; box-shadow: 0 20px 40px rgba(0, 0, 0, .45); font-size: 13px; line-height: 1.5; }
.c17-bp.is-open { display: grid; } .c17-bp h3 { font-size: 12.5px; font-weight: 700; color: #ffb199; margin: 0 0 5px; } .c17-bp h3:not(:first-child) { margin-top: 14px; } .c17-bp p { margin: 0 0 6px; color: #e8ebf2; } .c17-bp li { margin: 0 0 4px; padding-left: 12px; position: relative; } .c17-bp li::before { content: ""; position: absolute; left: 0; top: .6em; width: 5px; height: 5px; border-radius: 1px; background: #6a7490; }
.c17-bp code { font: 12.5px var(--rf-mono); color: #cfd5e3; }
.c17-nk { display: inline-block; font-size: 12px; font-weight: 700; padding: 0 6px; margin-right: 7px; border-radius: 4px; background: #3a4259; color: #cfd5e3; } .c17-nk.n-fact { background: #264a37; color: #9be0b6; } .c17-nk.n-hypothesis { background: #5a4513; color: #f2d27c; } .c17-nk.n-rejected { background: #5a2a24; color: #ffae9f; }

/* timeline */
.c17-tl { flex: none; color: #e8ebf2; background: #303646; border-bottom: 1px solid #171a22; display: flex; flex-direction: column; }
.c17-bar { flex: none; height: 40px; display: flex; align-items: center; gap: 12px; padding: 0 16px; background: #303646; border-top: 1px solid #3f4760; border-bottom: 1px solid #3d455c; position: relative; z-index: 2; }
.c17-tgrp { display: flex; gap: 6px; }
.c17-tb { display: inline-flex; align-items: center; gap: 5px; height: 28px; padding: 0 11px; border-radius: 6px; background: #3b4359; color: #e8ebf2; font-size: 13px; font-weight: 600; white-space: nowrap; } .c17-tb:hover { background: #4a5472; }
.c17-tb.c17-end { background: #e8ebf2; color: #14171f; } .c17-tb.c17-end:hover { background: #fff; } .c17-tb.c17-end.is-live { background: #2f5fb8; color: #fff; } .c17-livedot { width: 8px; height: 8px; border-radius: 50%; background: #8fb8ff; box-shadow: 0 0 0 2px rgba(143, 184, 255, .35); } .is-live .c17-livedot { background: #fff; }
.c17-tcw { display: flex; align-items: baseline; gap: 8px; margin-left: 8px; white-space: nowrap; flex: none; } .c17-tc { font: 700 24px/1 var(--rf-mono); color: #ff7656; letter-spacing: .01em; } .c17-tcof { font: 13px var(--rf-mono); color: var(--rf-muted); }
.c17-key { display: inline-flex; align-items: center; gap: 0 12px; margin-left: 10px; font-size: 12px; color: var(--rf-muted); white-space: nowrap; } .c17-key > span { display: inline-flex; align-items: center; gap: 5px; } .c17-key i { width: 4px; height: 14px; border-radius: 2px; background: var(--k); } .c17-key .c { display: none; }
.c17-sp { flex: 1; }
.c17-sw { display: inline-flex; align-items: center; gap: 9px; height: 28px; white-space: nowrap; flex: none; padding: 0 10px 0 6px; border-radius: 6px; font-size: 13px; font-weight: 600; color: #e8ebf2; } .c17-sw:hover { background: #3b4359; }
.c17-swt { width: 32px; height: 18px; border-radius: 9px; background: #4a5471; position: relative; transition: background .18s; flex: none; } .c17-swk { position: absolute; left: 2px; top: 2px; width: 14px; height: 14px; border-radius: 50%; background: #e8ebf2; transition: transform .18s; }
.c17-sw[aria-checked="true"] .c17-swt { background: #c19a4a; } .c17-sw[aria-checked="true"] .c17-swk { transform: translateX(14px); background: #14171f; }
.c17-hint { font-size: 12px; color: var(--rf-muted); white-space: nowrap; } .c17-hint kbd { font: 600 12px var(--rf-mono); padding: 1px 5px; border-radius: 4px; background: #262b38; color: #cfd5e3; border: 1px solid #475069; }
.c17-grid { --rh: 30px; --gp: 8px; --lw: 112px; --rw: 28px; position: relative; display: flex; flex-direction: column; padding-bottom: var(--gp); user-select: none; -webkit-user-select: none; cursor: ew-resize; touch-action: none; }
.c17-grid.is-scrub { cursor: grabbing; }
.c17-row { flex: none; display: grid; grid-template-columns: var(--lw) 1fr var(--rw); position: relative; }
.c17-lab { display: flex; flex-direction: column; justify-content: center; padding: 0 10px 0 16px; border-right: 1px solid #3d455c; cursor: default; line-height: 1.2; overflow: hidden; } .c17-lab b { font-size: 13px; font-weight: 700; white-space: nowrap; } .c17-lab span { font-size: 12px; color: var(--rf-muted); white-space: nowrap; }
.c17-trk { position: relative; background-color: rgba(15, 18, 26, .22); background-image: linear-gradient(90deg, rgba(255, 255, 255, .07) 1px, transparent 1px); background-size: var(--mw, 6.667%) 100%; border-bottom: 1px solid #3a4259; }
.c17-row[data-lane="ruler"] { height: var(--rh); } .c17-row[data-lane="ruler"] .c17-trk { background-image: none; background-color: #262b38; border-bottom: 1px solid #4a5471; }
.c17-row[data-lane="dec"] { height: 34px; } .c17-row[data-lane="run"] { height: clamp(96px, 12.2cqh, 110px); --cap: 17px; --tk: 22px; --tb: 6px; --nodew: 108px; } .c17-row[data-lane="you"] { height: 34px; }
.c17-row[data-lane="old"] { height: 0; overflow: hidden; transition: height .22s ease; } .c17-tl[data-older="1"] .c17-row[data-lane="old"] { height: 42px; }
.c17-row > i { background: rgba(15, 18, 26, .22); border-bottom: 1px solid #3a4259; } .c17-row[data-lane="ruler"] > i { background: #262b38; border-bottom-color: #4a5471; }
.c17-rt { position: absolute; bottom: 0; width: 1px; height: 6px; background: #5d6785; } .c17-rt.maj { height: 12px; background: #8a93a8; }
.c17-rl { position: absolute; top: 3px; transform: translateX(-50%); font: 12px var(--rf-mono); color: #b4bccf; transition: opacity .1s; } .c17-rl.is-under { opacity: 0; }

/* playhead overlay */
.c17-area { position: absolute; left: var(--lw); right: var(--rw); top: 0; bottom: 0; pointer-events: none; }
.c17-veil { position: absolute; top: var(--rh); bottom: var(--gp); right: 0; z-index: 1; background: rgba(22, 25, 34, .28); }
.c17-edge { position: absolute; top: var(--rh); bottom: var(--gp); z-index: 1; width: 0; border-left: 2px dashed #8fb8ff; opacity: .9; } .c17-edge.e-stop { border-color: #ff8e7c; border-left-style: solid; } .c17-edge.e-ok { border-color: #7fd6a0; }
.c17-ph { position: absolute; top: 0; bottom: var(--gp); width: 0; z-index: 5; } .c17-ph::before { content: ""; position: absolute; left: -1px; top: 18px; bottom: 0; width: 2px; background: #ff5a36; box-shadow: 0 0 0 1px rgba(255, 90, 54, .25); }
.c17-handle { pointer-events: auto; position: absolute; left: -35px; top: 2px; width: 70px; height: 22px; display: grid; place-items: center; border-radius: 4px 4px 11px 11px; background: #ff5a36; color: #14171f; font: 700 13px/1 var(--rf-mono); cursor: grab; touch-action: none; box-shadow: 0 2px 6px rgba(0, 0, 0, .35); }
.c17-hv { font: 700 13px/1 var(--rf-mono); }
.c17-handle::after { content: ""; position: absolute; left: 50%; bottom: -5px; margin-left: -5px; border: 5px solid transparent; border-top-color: #ff5a36; border-bottom: 0; }
.c17-handle i { position: absolute; top: 50%; width: 7px; height: 7px; margin-top: -3.5px; border: solid rgba(20, 23, 31, .7); border-width: 0 2px 2px 0; } .c17-handle i.l { left: 8px; transform: rotate(135deg); } .c17-handle i.r { right: 8px; transform: rotate(-45deg); } .c17-grid.is-scrub .c17-handle { cursor: grabbing; background: #ff7656; }

/* lanes */
.c17-clips { position: absolute; left: 0; right: 0; top: 8px; bottom: calc(var(--tb) + var(--tk) + 3px); }
.c17-cw { position: absolute; top: 0; bottom: 0; z-index: 2; container-type: inline-size; container-name: c17clip; }
.c17-clip { position: absolute; left: 0; right: 0; top: 0; bottom: var(--cap); display: flex; align-items: center; gap: 7px; padding: 0 8px; border-radius: 5px; color: #080b11; overflow: hidden; white-space: nowrap; isolation: isolate; font-size: 12px; }
.c17-clip::before { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; background: var(--c); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .35), inset 0 -3px 0 rgba(0, 0, 0, .16); transition: opacity .15s; }
.c17-clip > b { flex: none; display: inline-grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; background: rgba(20, 23, 31, .86); color: #fff; font-size: 12px; }
.c17-cw.is-future .c17-clip { color: #f1f3f9; } .c17-cw.is-future .c17-clip::before { opacity: .42; }
.c17-cw.is-current .c17-clip::after { content: ""; position: absolute; right: 0; top: 0; bottom: 0; width: 4px; background: #fff; opacity: .92; }
.c17-cw.is-stopped .c17-clip::before { background-image: repeating-linear-gradient(135deg, rgba(0, 0, 0, 0) 0 7px, rgba(150, 25, 15, .5) 7px 11px); box-shadow: inset -4px 0 0 #ff5b47, inset 0 1px 0 rgba(255, 255, 255, .3); }
.c17-cn { min-width: 0; flex: 1; display: flex; flex-direction: column; line-height: 1.25; } .c17-cn strong { font-size: 13px; font-weight: 700; } .c17-cn em { font-style: normal; font-size: 12px; opacity: .92; overflow: hidden; text-overflow: ellipsis; }
.c17-cm { flex: none; display: flex; gap: 3px; } .c17-cm .c17-mono { width: 22px; height: 22px; font-size: 12px; background: rgba(20, 23, 31, .86); color: #fff; } .c17-cm .c17-mono:hover { background: #14171f; }
.c17-cap { display: none; position: absolute; left: 0; bottom: 0; height: var(--cap); line-height: var(--cap); padding: 0 2px; font-size: 12px; font-weight: 650; color: #cfd5e3; white-space: nowrap; } .c17-cw.is-stopped .c17-cap { color: #ffb1a4; } .c17-cw.is-node .c17-cap, .c17-cw.is-stopped .c17-cap { left: auto; right: 7px; }
@container c17clip (max-width: 71px) { .c17-cn { display: none; } .c17-clip { padding: 0; justify-content: center; } .c17-cap { display: block; } }
@container c17clip (max-width: 29px) { .c17-cw:not(.is-stopped) .c17-cap { display: none; } }
@container c17clip (max-width: 189px) { .c17-cm { display: none; } }
@container c17clip (max-width: 199px) { .c17-cn em { display: none; } }
@container c17clip (max-width: 339px) { .c17-cw.has-m .c17-cn em { display: none; } }
.c17-stopmark { position: absolute; top: calc((100% - var(--cap)) / 2); width: 26px; height: 26px; margin: -13px 0 0 3px; border-radius: 50%; background: #ff5b47; color: #fff; display: grid; place-items: center; box-shadow: 0 0 0 3px #303646; z-index: 4; }
.c17-after { position: absolute; top: 0; bottom: var(--cap); right: 0; z-index: 3; display: flex; align-items: center; padding-left: 40px; font-size: 12.5px; color: #b4bccf; border-radius: 0 5px 5px 0; background-image: repeating-linear-gradient(135deg, rgba(255, 255, 255, .06) 0 5px, rgba(255, 255, 255, 0) 5px 10px); white-space: nowrap; overflow: hidden; }
.c17-after.stop { color: #ffb1a4; font-weight: 600; }
.c17-ticks { position: absolute; left: 0; right: 0; bottom: var(--tb); height: var(--tk); }
.c17-tick { position: absolute; bottom: 0; width: 13px; height: 22px; margin-left: -6.5px; display: grid; align-items: end; justify-items: center; cursor: pointer; } .c17-tick::after { content: ""; width: 3px; height: 14px; border-radius: 1.5px; background: var(--k); transition: opacity .15s; }
.c17-tick.is-future::after { opacity: .38; } .c17-tick.is-cur::after { width: 5px; height: 22px; box-shadow: 0 0 0 1.5px #fff; opacity: 1; } .c17-tick:hover::after { height: 22px; }
.c17-flag { position: absolute; top: 4px; bottom: 4px; z-index: 6; display: inline-flex; align-items: center; gap: 7px; padding: 0 12px 0 9px; border-radius: 5px 0 0 5px; border-right: 4px solid var(--fc); background: var(--fb); color: #14171f; font-size: 13px; font-weight: 700; white-space: nowrap; pointer-events: auto; cursor: pointer; transition: filter .12s; }
.c17-flag:hover { filter: brightness(1.1); } .c17-flag.f-now { --fb: #f0b13a; --fc: #ffd98a; } .c17-flag.f-soon { --fb: #d9c08a; --fc: #f2e2b8; } .c17-flag.f-done { --fb: #86d3a1; --fc: #c5f0d4; }
.c17-oclip { position: absolute; top: 6px; bottom: 6px; z-index: 2; display: flex; align-items: center; gap: 6px; padding: 0 7px; border-radius: 4px; border: 1.5px dashed var(--c); color: #e8ebf2; background: rgba(255, 255, 255, .05); font-size: 12px; font-weight: 600; white-space: nowrap; overflow: hidden; container-type: inline-size; container-name: c17clip; }
.c17-oclip b { flex: none; display: inline-grid; place-items: center; width: 18px; height: 18px; border-radius: 50%; background: var(--c); color: #14171f; font-size: 12px; }
.c17-oclip.is-stopped { border-right-color: #ff5b47; background-image: repeating-linear-gradient(135deg, rgba(0, 0, 0, 0) 0 7px, rgba(150, 25, 15, .38) 7px 11px); }
.c17-brk { position: absolute; top: 4px; width: 14px; height: 34px; margin-left: -4px; color: #ff5b47; z-index: 2; } .c17-olabel { position: absolute; top: 50%; transform: translateY(-50%); z-index: 6; padding: 1px 8px; border-radius: 4px; background: rgba(38, 43, 56, .94); font-size: 12.5px; font-weight: 600; color: #ffb1a4; white-space: nowrap; margin-left: 14px; }
.c17-otick { position: absolute; bottom: 3px; width: 3px; height: 5px; margin-left: -1px; background: #8a93a8; border-radius: 1px; }
.c17-ctick { position: absolute; top: 50%; z-index: 2; width: 12px; height: 12px; margin: -6px 0 0 -6px; border-radius: 50%; border: 2px solid #e8ebf2; background: #e8ebf2; pointer-events: auto; cursor: pointer; } .c17-ctick::before { content: ""; position: absolute; inset: -6px; } .c17-ctick.rf { background: transparent; border-color: #9db9ea; } .c17-ctick:hover { transform: scale(1.25); }
.c17-ctick.is-after { border-style: dashed; }

/* the timeline column is narrower than the frame (the decision rail takes the right edge), so it gets its own breakpoint */
@container c17col (max-width: 900px) { .c17-grid { --lw: 92px; --rw: 20px; } .c17-rl.o { display: none; } .c17-oclip { padding: 0 4px; gap: 5px; } }

/* detail */
.c17-detail { flex: 1; min-height: 0; display: flex; background: #f1f3f7; color: #1d2230; position: relative; }
.c17-lcol { flex: 1 1 0; min-width: 0; display: flex; flex-direction: column; container-type: inline-size; container-name: c17col; }
.c17-dmain { flex: 1; min-height: 0; display: flex; flex-direction: column; background: #f1f3f7; border-top: 4px solid #171a22; transition: border-color .2s; } .c17-detail[data-past="1"] .c17-dmain { border-top-color: #ff5a36; }
.c17-dtabs { flex: none; height: 42px; display: flex; align-items: flex-end; gap: 3px; padding: 0 18px; background: #e3e7f0; border-bottom: 1px solid #cdd3df; }
.c17-tab { flex: none; white-space: nowrap; height: 34px; padding: 0 16px; border-radius: 8px 8px 0 0; font-size: 14px; font-weight: 650; color: #4a5367; display: inline-flex; align-items: center; gap: 8px; } .c17-tab:hover { background: #eceff5; } .c17-tab[aria-selected="true"] { background: #f1f3f7; color: #1d2230; box-shadow: inset 0 3px 0 #34508a, 0 1px 0 #f1f3f7; }
.c17-tab small { white-space: nowrap; font-size: 12px; font-weight: 600; color: #566073; background: #d5dbe7; padding: 0 6px; border-radius: 9px; } .c17-tab kbd { font: 600 12px var(--rf-mono); color: #6a7385; }
.c17-replay { margin-left: auto; align-self: center; display: flex; align-items: center; gap: 10px; font-size: 13px; padding-bottom: 2px; }
.c17-rp-txt { white-space: nowrap; padding: 3px 10px; border-radius: 999px; background: #d9efe1; color: #14502e; font-weight: 650; } .c17-rp-txt.tn-live { background: #2f5fb8; color: #fff; } .c17-rp-txt.tn-stop { background: #fbd9d3; color: #8f2312; } .c17-rp-txt.tn-past { background: #ffd9cd; color: #8a2a10; }
.c17-rp-btn { white-space: nowrap; padding: 4px 11px; border-radius: 6px; background: #1d2230; color: #fff; font-size: 13px; font-weight: 600; } .c17-rp-btn:hover { background: #34508a; } .c17-rp-btn[hidden] { display: none; }
.c17-bwrap, .c17-dwrap { position: relative; flex: 1; min-height: 0; display: flex; flex-direction: column; }
.c17-dbody { flex: 1; min-height: 0; overflow: auto; padding: 12px 22px 14px; font-size: 14px; }
/* The "More below" cue is a strip of its own under the scroller (the scroller shrinks to make room), so it can never sit on top of text. */
.c17-cue { flex: none; display: none; align-items: center; justify-content: center; height: 28px; border-top: 1px solid #cdd3df; background: linear-gradient(to bottom, #dde2ec, #f1f3f7); } .c17-cue.on-dec { background: linear-gradient(to bottom, #d3d9e5, #e3e7f0); }
.c17-has-more > .c17-cue { display: flex; }
.c17-more { display: inline-flex; align-items: center; gap: 5px; padding: 2px 12px 2px 10px; border-radius: 999px; background: #1d2230; color: #fff; font-size: 12px; font-weight: 650; } .c17-more:hover { background: #34508a; }
.c17-dbody h3 { font-size: 13px; font-weight: 700; margin: 0 0 8px; color: #1d2230; } .c17-sub { color: #566073; font-size: 13px; }

.c17-wgrid { display: grid; grid-template-columns: minmax(0, 1fr) 330px; gap: 22px; align-items: start; } .c17-wl, .c17-wr { min-width: 0; }
.c17-mrow { display: flex; align-items: center; gap: 14px; margin: 0 0 10px; } .c17-bigtc { font: 700 32px/1 var(--rf-mono); color: #1d2230; letter-spacing: -.01em; }
.c17-mstep { display: flex; flex-direction: column; line-height: 1.25; padding-left: 14px; border-left: 2px solid #cfd5e1; } .c17-mstep b { font-size: 15px; } .c17-mstep span { font-size: 13.5px; color: #3a4357; }
.c17-msub { margin-left: auto; font-size: 13px; color: #566073; font-weight: 600; }
.c17-sn { display: flex; margin: 0 0 10px; } .c17-sn li { flex: 1; min-width: 0; position: relative; display: flex; flex-direction: column; align-items: center; gap: 4px; font-size: 12px; color: #566073; text-align: center; }
.c17-sn li + li::before { content: ""; position: absolute; left: -50%; right: 50%; top: 11px; height: 3px; background: #cfd5e1; } .c17-sn li.st-done + li::before, .c17-sn li.st-done + li.st-current::before, .c17-sn li.st-done + li.st-stopped::before { background: #5a6a8c; }
.c17-sn i { position: relative; z-index: 1; display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; font: 700 12px/1 var(--rf-font); font-style: normal; background: #f1f3f7; border: 2px dashed #aab2c3; color: #566073; }
.c17-sn li.st-done i { background: var(--c); border: 2px solid var(--c); color: #14171f; } .c17-sn li.st-current i { background: var(--c); border: 2px solid #1d2230; color: #14171f; box-shadow: 0 0 0 3px #f1f3f7, 0 0 0 5px #1d2230; } .c17-sn li.st-stopped i { background: #b3321f; border: 2px solid #b3321f; color: #fff; }
.c17-sn li.st-current, .c17-sn li.st-stopped { color: #1d2230; font-weight: 700; } .c17-sn li.st-stopped { color: #b3321f; }
.c17-sline { display: flex; align-items: baseline; gap: 10px; margin: 0 0 12px; font-size: 14px; } .c17-sline b { font-size: 15px; } .c17-st { font-size: 12.5px; font-weight: 700; padding: 1px 8px; border-radius: 999px; background: #e2e6ef; color: #3a4357; } .c17-st.st-current { background: #d8e4fb; color: #1e4690; } .c17-st.st-stopped { background: #fbd9d3; color: #8f2312; } .c17-st.st-done { background: #d9efe1; color: #14502e; }
.c17-evt { margin: 0; padding: 10px 16px 11px; border-left: 5px solid var(--k); background: #fff; border-radius: 0 8px 8px 0; box-shadow: 0 1px 0 #cfd5e1, 0 0 0 1px #e2e6ef; }
.c17-evt figcaption { display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; font-size: 13px; color: #566073; margin-bottom: 4px; } .c17-kind { font-weight: 700; color: var(--kd); font-size: 13px; } .c17-evt time { font: 600 13px var(--rf-mono); color: #1d2230; }
.c17-evt p { font-size: 19px; line-height: 1.35; font-weight: 600; max-width: 62ch; color: #1d2230; } .c17-gap { margin-left: auto; font-size: 12.5px; color: #566073; }
.c17-halt { margin-top: 8px; padding: 8px 14px; border-radius: 8px; background: #fbe3df; border: 1px solid #e9aaa0; color: #6d1d10; font-size: 13.5px; line-height: 1.45; } .c17-halt b { color: #8f2312; }
.c17-live { margin-top: 10px; padding: 8px 12px; border-radius: 8px; background: #dfe9fb; color: #1b3f80; font-size: 13px; }
.c17-around { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 22px; margin: 10px 0 0; } .c17-around h3 { margin-bottom: 4px; }
.c17-ar { display: block; position: relative; text-align: left; width: 100%; padding: 4px 6px 4px 24px; margin-left: -6px; border-radius: 6px; font-size: 13px; line-height: 1.4; } .c17-ar:hover { background: #e6eaf3; }
.c17-ar i { position: absolute; left: 8px; top: 9px; width: 9px; height: 9px; border-radius: 2px; background: var(--k); } .c17-ar time { font: 600 12.5px var(--rf-mono); color: #566073; margin-right: 8px; } .c17-ar span { overflow-wrap: anywhere; } .c17-none { color: #566073; font-size: 13px; padding: 4px 0; }
.c17-card { background: #fff; border: 1px solid #d3d9e4; border-radius: 9px; padding: 12px 14px 12px; min-width: 0; } .c17-card.older { border-style: dashed; background: #f8f9fc; } .c17-card p { overflow-wrap: anywhere; } .c17-app code { font-size: 12.5px; } .c17-card h3 { display: flex; justify-content: space-between; gap: 8px; } .c17-card h3 span { font-weight: 500; color: #566073; font-size: 12.5px; white-space: nowrap; }
.c17-sk { display: grid; grid-template-columns: 28px 1fr; gap: 9px; align-items: center; width: 100%; padding: 4px 4px; margin-left: -4px; border-radius: 7px; text-align: left; } .c17-sk:hover { background: #eef1f7; }
.c17-sk .c17-mono { background: #34508a; color: #fff; } .c17-sk b { display: block; font-size: 13.5px; font-weight: 650; line-height: 1.25; } .c17-sk small { display: block; font-size: 12.5px; color: #566073; line-height: 1.3; } .c17-sk.is-wait .c17-mono { background: transparent; color: #566073; box-shadow: inset 0 0 0 1.5px #aab2c3; }
.c17-avail { display: flex; align-items: center; gap: 6px; margin-top: 8px; padding-top: 8px; border-top: 1px dashed #cfd5e1; font-size: 12.5px; color: #566073; } .c17-avail .c17-mono { background: transparent; color: #566073; box-shadow: inset 0 0 0 1.5px #aab2c3; } .c17-avail .c17-mono:hover { box-shadow: inset 0 0 0 1.5px #34508a; color: #34508a; }
.c17-wr .c17-card + .c17-card { margin-top: 12px; } .c17-skd { display: flex; flex-wrap: wrap; gap: 7px 9px; padding: 4px 0 2px; } .c17-skc { position: relative; display: inline-grid; } .c17-skc i { position: absolute; top: -6px; right: -7px; min-width: 17px; height: 17px; padding: 0 3px; border-radius: 9px; background: #1d2230; color: #fff; font: 700 12px/17px var(--rf-mono); font-style: normal; text-align: center; } .c17-skc .c17-mono { background: #34508a; color: #fff; } .c17-skc.is-wait .c17-mono { background: transparent; color: #566073; box-shadow: inset 0 0 0 1.5px #aab2c3; } .c17-skn { margin: 6px 0 0; font-size: 12px; }
.c17-strip { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; margin-top: 10px; }
.c17-tile { display: flex; flex-direction: column; gap: 2px; padding: 8px 12px 9px; background: #fff; border: 1px solid #d3d9e4; border-radius: 8px; min-width: 0; } .c17-tile.is-na { background: #f7f8fb; border-style: dashed; display: grid; grid-template-columns: 1fr auto; align-content: start; gap: 2px 6px; align-items: center; } .c17-tile.is-na small { grid-column: 1 / -1; }
.c17-tl-l { font-size: 12.5px; font-weight: 650; color: #566073; } .c17-tl-v { font: 700 20px/1.2 var(--rf-mono); color: #1d2230; } .c17-tile small { font-size: 12px; line-height: 1.3; color: #566073; } .c17-tile .rf-na { margin: 0; }
.c17-dsum { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 14px; margin: 0 0 12px; font-size: 14px; } .c17-dsum b { font-weight: 700; } .c17-fchips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 12px; align-items: center; } .c17-fchips > span { font-size: 12.5px; color: #566073; margin-right: 2px; }
.c17-fchips .rf-skill { background: #fff; } .c17-fchips .rf-skill[aria-pressed="true"] { border-color: #34508a; box-shadow: 0 0 0 2px rgba(52, 80, 138, .3); }
.c17-dbody .rf-skill-mono, .c17-dbody .rf-diff-status, .c17-dbody .rf-diff-partial, .c17-dbody .rf-tag, .c17-dbody .rf-test-n, .c17-dbody .rf-diff-head code, .c17-nyet code, .c17-dec .rf-opt-l em { font-size: 12px; }
.c17-ht { float: right; font: 600 12px var(--rf-font); color: #1d2230; background: #e2e6ef; padding: 0 7px; border-radius: 9px; } .c17-ht.is-new { background: #ff5a36; color: #14171f; }
.rf-hunk.c17-new { box-shadow: inset 4px 0 0 #ff5a36; }
.c17-nyet { margin: 0 0 10px; padding: 9px 12px; border: 1.5px dashed #aab2c3; border-radius: 7px; color: #566073; font-size: 13px; line-height: 1.45; } .c17-nyet code { color: #1d2230; }
.c17-ehead { display: flex; align-items: baseline; gap: 12px; margin: 0 0 14px; flex-wrap: wrap; } .c17-ehead b { font-size: 17px; } .c17-vd { font-size: 13.5px; font-weight: 650; padding: 2px 10px; border-radius: 999px; background: #e2e6ef; }
.c17-vd.tone-ok { background: #d9efe1; color: #14502e; } .c17-vd.tone-stop { background: #fbd9d3; color: #8f2312; } .c17-vd.tone-live { background: #d8e4fb; color: #1e4690; }
.c17-egrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }
.c17-ec { background: #fff; border: 1px solid #d3d9e4; border-radius: 9px; padding: 12px 14px; min-width: 0; } .c17-ec.wide { grid-column: 1 / -1; } .c17-ec code { overflow-wrap: anywhere; } .c17-ec h3 { display: flex; align-items: center; justify-content: space-between; gap: 8px; } .c17-ec p { margin: 0 0 6px; font-size: 13.5px; line-height: 1.45; } .c17-ec p:last-child { margin-bottom: 0; }
.c17-pill { font-size: 12px; font-weight: 700; padding: 1px 9px; border-radius: 999px; background: #e2e6ef; color: #3a4357; white-space: nowrap; } .c17-pill.ok { background: #d9efe1; color: #14502e; } .c17-pill.bad { background: #fbd9d3; color: #8f2312; } .c17-pill.mid { background: #fdeabf; color: #5e4300; } .c17-pill.no { background: #fff; color: #566073; border: 1px dashed #8a93a8; }
.c17-half { display: grid; grid-template-columns: 74px 1fr; gap: 4px 10px; align-items: baseline; padding: 6px 0; border-top: 1px solid #eef0f5; font-size: 13.5px; line-height: 1.4; } .c17-half:first-of-type { border-top: 0; } .c17-half > b { font-size: 12.5px; color: #566073; }
.c17-seek { font: 600 12.5px var(--rf-mono); color: #a8300f; text-decoration: underline; text-underline-offset: 2px; margin-left: 6px; } .c17-seek:hover { color: #ff5a36; }
.c17-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } .c17-bx { border: 1px solid #d3d9e4; border-radius: 8px; padding: 9px 11px; font-size: 13px; line-height: 1.4; } .c17-bx b { display: block; margin-bottom: 3px; } .c17-bx.bad { background: #fdf1ef; border-color: #e3a59d; } .c17-bx.good { background: #eef8f1; border-color: #9fd2b1; } .c17-bx.none { border-style: dashed; color: #566073; }
.c17-tw { margin-top: 14px; } .c17-tw .rf-test { background: #fff; padding: 4px 8px; } .c17-tw .rf-test.is-proof { background: #fff5d6; }
.c17-chat { flex: none; position: relative; background: #e3e7f0; border-top: 1px solid #cdd3df; } .c17-thread { display: none; position: absolute; left: 0; right: 0; bottom: 100%; z-index: 4; max-height: min(230px, 30cqh); overflow: auto; padding: 10px 18px 6px; background: #e3e7f0; border-top: 1px solid #cdd3df; box-shadow: 0 -10px 22px rgba(20, 24, 36, .16); } .c17-chat.is-open .c17-thread { display: block; }
.c17-chatline { display: flex; align-items: center; gap: 12px; height: 42px; padding: 0 18px; }
.c17-chattog { display: inline-flex; align-items: center; gap: 7px; height: 30px; padding: 0 10px; border-radius: 6px; font-size: 13px; font-weight: 650; color: #1d2230; flex: none; } .c17-chattog:hover { background: #d3d9e6; } .c17-chattog em { font-style: normal; font-size: 12px; background: #34508a; color: #fff; padding: 0 6px; border-radius: 9px; } .c17-chattog .rf-ic.c17-cc { transition: transform .2s; } .c17-chat.is-open .c17-cc { transform: rotate(180deg); }
.c17-thread .rf-msg-w { font-size: 12px; } .c17-chatline .rf-chatform { flex: 1; } .c17-chatline .rf-chatform input { height: 30px; padding: 0 11px; } .c17-chatline .rf-sendbtn { width: 38px; height: 30px; }

/* decision */
.c17-dec { flex: none; width: 376px; min-height: 0; display: flex; flex-direction: column; background: #e3e7f0; border-left: 1px solid #cdd3df; position: relative; }
.c17-dnote { display: none; flex: none; gap: 10px; align-items: center; justify-content: space-between; padding: 5px 12px 5px 12px; background: #ffd9cb; color: #5c1d0b; font-size: 13px; line-height: 1.3; border-bottom: 1px solid #f2b9a6; border-left: 5px solid #ff5a36; } .c17-detail[data-past="1"] .c17-dnote { display: flex; } .c17-dnote b { font: 700 13px var(--rf-mono); }
.c17-dnote button { flex: none; padding: 3px 10px; border-radius: 6px; background: #1d2230; color: #fff; font-size: 13px; font-weight: 650; white-space: nowrap; } .c17-dnote button:hover { background: #34508a; }
.c17-dwrap { position: relative; flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; }
.c17-dinner { flex: 1 1 0; min-height: 0; overflow: auto; padding: 14px 18px 16px; font-size: 13.5px; }
.c17-dec.c17-flash { animation: c17-flash 1.1s ease-out; } @keyframes c17-flash { 0% { box-shadow: inset 0 0 0 4px #ff5a36; } 100% { box-shadow: inset 0 0 0 4px rgba(255, 90, 54, 0); } }
.c17-dh { display: flex; flex-wrap: wrap; align-items: center; gap: 3px 10px; margin-bottom: 8px; } .c17-pri { font-size: 12.5px; font-weight: 800; padding: 2px 10px; border-radius: 999px; background: #f0b13a; color: #14171f; } .c17-pri.p-soon { background: #e6d3a2; } .c17-pri.p-done { background: #86d3a1; } .c17-pri.p-later { background: #cfd5e1; } .c17-due { font-size: 12.5px; color: #566073; }
.c17-dq { font-size: 18px; line-height: 1.3; font-weight: 700; margin: 0 0 2px; letter-spacing: -.005em; }
.c17-dec .rf-opt { background: #fff; padding: 7px 12px 8px; } .c17-dec .rf-opt.is-chosen { background: #34508a; } .c17-dec .rf-options { margin-top: 8px; gap: 5px; }
.c17-why { margin: 10px 0 0; color: #3a4357; font-size: 13px; line-height: 1.4; } .c17-dec .rf-checklist { margin: 8px 0 0; padding: 8px 12px; gap: 3px; background: #fff; border-radius: 8px; border: 1px solid #d3d9e4; } .c17-dec .rf-checklist li { display: block; position: relative; padding-left: 21px; font-size: 12.5px; line-height: 1.35; }
.c17-dec .rf-checklist li .rf-ic { position: absolute; left: 0; top: 2px; } .c17-dec .rf-checklist li span { margin-left: 5px; }
.c17-nowlbl { display: none; font-weight: 800; color: #8a2a10; } .c17-detail[data-past="1"] .c17-nowlbl { display: inline; } .c17-detail[data-past="1"] .c17-dec .rf-checklist { border-style: dashed; border-color: #ff5a36; }
.c17-also { margin-top: 14px; padding-top: 10px; border-top: 1px solid #b7bfd0; } .c17-also h3 { display: flex; align-items: center; gap: 8px; margin: 0 0 4px; font-size: 13px; font-weight: 700; } .c17-also h3 em { font-style: normal; font-size: 12px; font-weight: 700; min-width: 20px; padding: 0 6px; text-align: center; border-radius: 9px; background: #34508a; color: #fff; } .c17-also h3 em.is-0 { background: #cfd5e1; color: #3a4357; }
.c17-q { padding: 8px 0; border-top: 1px dashed #aab2c3; font-size: 13px; line-height: 1.4; } .c17-q:nth-of-type(1) { border-top: 0; padding-top: 4px; } .c17-q b { display: block; font-weight: 650; margin-bottom: 5px; } .c17-q .rf-pop-btn { margin: 0 6px 4px 0; background: #fff; } .c17-q p { color: #3a4357; margin: 0; }
.c17-simnote { margin: 8px 0 0; font-size: 12px; color: #566073; line-height: 1.35; }

@media (prefers-reduced-motion: reduce) { .c17-dec.c17-flash { animation: none; } }
@container rf (max-width: 1250px) {
  .c17-rp-b { display: none; } .c17-tl[data-older="1"] .c17-row[data-lane="old"] { height: 32px; }
  .c17-head { height: 46px; gap: 10px; padding: 0 12px; } .c17-skills { gap: 5px; } .c17-sep { margin: 0 3px; } .c17-rtitle { font-size: 13.5px; } .c17-brand small .w { display: none; } .c17-briefbtn { flex: none; height: 32px; padding: 0 8px 0 9px; gap: 7px; } .c17-bt .req { display: none; } .c17-run { padding-left: 10px; } .c17-rstat { gap: 10px; } .c17-rsw { display: none; } .c17-rsc { display: inline; } .c17-hint { display: none; }
  .c17-bp { top: 46px; max-height: calc(100cqh - 78px); grid-template-columns: 1fr 1fr; }
  .c17-bar { gap: 8px; padding: 0 12px; height: 34px; } .c17-tb { height: 26px; padding: 0 9px; } .c17-sw { height: 26px; } .c17-tc { font-size: 22px; } .c17-key { margin-left: 4px; gap: 0 9px; } .c17-key .w { display: none; } .c17-key .c { display: inline; }
  .c17-grid { --rh: 24px; --gp: 6px; } .c17-rt { height: 4px; } .c17-rt.maj { height: 7px; } .c17-rl { top: 2px; } .c17-row[data-lane="dec"] .c17-lab span, .c17-row[data-lane="you"] .c17-lab span { display: none; } .c17-lab { padding-left: 12px; }
  .c17-row[data-lane="dec"], .c17-row[data-lane="you"] { height: 25px; } .c17-row[data-lane="run"] { height: 76px; --cap: 14px; --tb: 4px; --nodew: 44px; } .c17-clips { top: 4px; }
  .c17-cn em { display: none; }
  .c17-dec { width: 344px; } .c17-dinner { padding: 10px 14px 8px; } .c17-dq { font-size: 16px; line-height: 1.25; } .c17-dec .rf-opt { padding: 4px 10px 5px; } .c17-dec .rf-options { gap: 4px; margin-top: 6px; } .c17-dh { flex-wrap: nowrap; align-items: flex-start; gap: 6px; margin-bottom: 5px; } .c17-pri { flex: none; padding: 2px 8px; } .c17-due { font-size: 12px; line-height: 1.3; padding-top: 2px; } .c17-why { margin-top: 6px; font-size: 12.5px; line-height: 1.35; } .c17-simnote { margin-top: 6px; } .c17-dec .rf-checklist { margin-top: 6px; padding: 5px 10px; gap: 2px; } .c17-also { margin-top: 10px; padding-top: 8px; } .c17-also h3 { margin-bottom: 2px; } .c17-q { padding: 6px 0; font-size: 12.5px; line-height: 1.35; } .c17-q b { margin-bottom: 4px; } .c17-q .rf-pop-btn { margin: 0 5px 3px 0; padding: 3px 8px; font-size: 12px; }
  .c17-dbody { padding: 6px 16px 6px; } .c17-wgrid { grid-template-columns: minmax(0, 1fr) 232px; gap: 14px; } .c17-mrow { flex-wrap: wrap; gap: 6px 14px; } .c17-bigtc { font-size: 26px; } .c17-msub { display: none; } .c17-mstep { flex-direction: row; align-items: baseline; gap: 8px; }
  .c17-strip { grid-template-columns: .85fr .85fr 1.1fr 1.1fr 1.1fr; gap: 8px; margin-top: 6px; } .c17-tile.t-el { display: none; } .c17-tile { padding: 5px 8px 6px; } .c17-tl-v { font-size: 18px; } .c17-tl-l { white-space: nowrap; }
  .c17-dtabs { height: 32px; padding: 0 12px; } .c17-tab { height: 27px; padding: 0 11px; font-size: 13.5px; } .c17-tab kbd { display: none; } .c17-chatline { height: 32px; padding: 0 14px; } .c17-chattog { height: 26px; } .c17-chatline .rf-chatform input { height: 26px; } .c17-chatline .rf-sendbtn { height: 26px; }
  .c17-evt { padding: 7px 14px 8px; } .c17-evt p { font-size: 16px; } .c17-egrid { grid-template-columns: 1fr 1fr; } .c17-around { gap: 4px 16px; margin-top: 6px; } .c17-ar { padding: 3px 6px 3px 24px; } .c17-ar i { top: 8px; }
  .c17-mrow, .c17-sn { margin-bottom: 6px; } .c17-halt { margin-top: 6px; padding: 6px 12px; font-size: 13px; line-height: 1.4; } .c17-live { margin-top: 6px; padding: 5px 12px; }
  .c17-card { padding: 8px 12px 9px; } .c17-card h3 { margin-bottom: 5px; } .c17-sk { padding: 1px 4px; } .c17-sk .c17-mono { width: 26px; height: 26px; } .c17-sk { grid-template-columns: 26px 1fr; } .c17-avail { margin-top: 5px; padding-top: 5px; white-space: nowrap; }
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, clock = ctx.fmt.clock;
    var KIND = { run: ['Run', 'blue'], read: ['Read', 'blue'], plan: ['Plan', 'blue'], skill: ['Skills', 'blue'], test: ['Test', 'amber'], check: ['Check', 'amber'], edit: ['Edit', 'olive'], file: ['New file', 'olive'], step: ['Step', 'green'], beat: ['Heartbeat', 'grey'], review: ['Review', 'mauve'], proof: ['Proof', 'mauve'], ready: ['Ready', 'green'] };
    var STEP_COL = ['#6f93c4', '#5a7fb5', '#a883b4', '#8c9a5b', '#c19a4a', '#c8808c', '#5e9a94'];
    /* UI-only times, read off the recorded events: when each hunk was written, and when run #41 moved between steps. */
    var HUNK_T = { 'trebook-1': 118, 'rebook-0': 168, 'rebook-1': 233, 'rebook-2': 310, 'waitlist-1': 372, 'waitlist-2': 455, 'events-1': 455, 'docs-1': 502, 'twait-1': 502 };
    var OLD_START = [0, 58, 151];
    var T_SKILLS = 62, T_PROOF_B = 141, T_CHK_A = 548, T_CHK_B = 640, T_REV_A = 702, T_REV_B = 776, T_PROOF_A = 812;
    var SPAN = 900;                       // ruler length in seconds; grows only if the live run outlasts 14:30
    var tab = 'what', t = 0, live = false, older = false, briefOpen = false, chatOpen = false, curSc = '', chatT = {}, lastChatLen = -1, lastKey = '', skillFocus = '', rpLast = '', holding = 0, rLabels = [];

    root.innerHTML =
      '<div class="c17-app">' +
      '<header class="c17-head c17-dark"></header>' +
      '<div class="c17-bp c17-dark" role="region" aria-label="Project brief"></div>' +
      '<div class="c17-bar c17-dark"></div>' +
      '<section class="c17-detail" data-past="0">' +
        '<div class="c17-lcol">' +
          '<section class="c17-tl c17-dark" data-older="0" aria-label="Run timeline">' +
            '<div class="c17-grid">' +
              ['ruler', 'dec', 'run', 'old', 'you'].map(function (l) { return '<div class="c17-row" data-lane="' + l + '"><div class="c17-lab"></div><div class="c17-trk"></div><i></i></div>'; }).join('') +
              '<div class="c17-area"><div class="c17-veil"></div><div class="c17-edge"></div><div class="c17-ph"><button type="button" class="c17-handle" role="slider" aria-label="Playhead. Left and right arrows jump between events." aria-valuemin="0"><i class="l"></i><b class="c17-hv">00:00</b><i class="r"></i></button></div></div>' +
            '</div></section>' +
          '<div class="c17-dmain"><div class="c17-dtabs" role="tablist" aria-label="Detail at the playhead">' +
            '<button type="button" role="tab" id="c17-tab-what" aria-controls="c17-panel" class="c17-tab" data-c17="tab" data-v="what">What happened <kbd>1</kbd></button>' +
            '<button type="button" role="tab" id="c17-tab-diff" aria-controls="c17-panel" class="c17-tab" data-c17="tab" data-v="diff">Diff <small></small> <kbd>2</kbd></button>' +
            '<button type="button" role="tab" id="c17-tab-evidence" aria-controls="c17-panel" class="c17-tab" data-c17="tab" data-v="evidence" data-rf-open="evidence">Evidence at this moment <kbd>3</kbd></button>' +
            '<div class="c17-replay"><span class="c17-rp-txt"></span><button type="button" class="c17-rp-btn" data-c17="end">Back to now</button></div></div>' +
            '<div class="c17-bwrap"><div class="c17-dbody" id="c17-panel" role="tabpanel" tabindex="-1"></div><div class="c17-cue" aria-hidden="true"><button type="button" class="c17-more" data-c17="more" data-v="body" tabindex="-1">' + icon('chevron-down', 13) + 'More below</button></div></div>' +
            '<div class="c17-chat"><div class="c17-thread"></div><div class="c17-chatline"><button type="button" class="c17-chattog" data-c17="chat" aria-expanded="false">' + icon('chat', 15) + 'Chat <em></em>' + icon('chevron-up', 14, 'c17-cc') + '</button>' + ui.chatForm('Ask RockFlow about this run') + '</div></div></div>' +
        '</div>' +
        '<aside class="c17-dec" data-rf="decision" aria-label="Decision waiting for you"><div class="c17-dnote"><span>Open now, not at <b data-c17-tc2></b></span><button type="button" data-c17="end">Go to now</button></div><div class="c17-dwrap"><div class="c17-dinner"></div><div class="c17-cue on-dec" aria-hidden="true"><button type="button" class="c17-more" data-c17="more" data-v="dec" tabindex="-1">' + icon('chevron-down', 13) + 'More below</button></div></div></aside>' +
      '</section></div>';

    function q(s) { return root.querySelector(s); }
    var head = q('.c17-head'), bp = q('.c17-bp'), tl = q('.c17-tl'), bar = q('.c17-bar'), grid = q('.c17-grid'), area = q('.c17-area'), veil = q('.c17-veil'), edge = q('.c17-edge'), ph = q('.c17-ph'), handle = q('.c17-handle'), hv = q('.c17-hv'),
      detail = q('.c17-detail'), body = q('.c17-dbody'), bwrap = q('.c17-bwrap'), dwrap = q('.c17-dwrap'), decAside = q('.c17-dec'), decIn = q('.c17-dinner'), chat = q('.c17-chat'), thread = q('.c17-thread'), tabs = root.querySelectorAll('.c17-tab'),
      rpTxt = q('.c17-rp-txt'), rpBtn = q('.c17-rp-btn');
    var LAB = { ruler: ['Elapsed', ''], dec: ["Decision", "needs you"], run: ['Run #42', ''], old: ['Run #41', '2 days ago'], you: ['You', 'chat'] };
    var lane = {}, labRun = q('.c17-row[data-lane="run"] .c17-lab');
    ['ruler', 'dec', 'run', 'old', 'you'].forEach(function (l) { var r = q('.c17-row[data-lane="' + l + '"]'); lane[l] = r.querySelector('.c17-trk'); r.querySelector('.c17-lab').innerHTML = '<b>' + LAB[l][0] + '</b>' + (LAB[l][1] ? '<span>' + LAB[l][1] + '</span>' : ''); });

    /* ---------- time helpers ---------- */
    function endOf(v) { return Math.floor(v.run.elapsedMs / 1000); }
    function tc(s) { return clock(Math.max(0, s) * 1000); }
    function pc(x) { return (x / SPAN * 100).toFixed(3) + '%'; }
    function evAt(v, tt) { var r = v.run.events[0]; v.run.events.forEach(function (e) { if (e.t <= tt) r = e; }); return r; }
    function evNext(v, tt) { for (var i = 0; i < v.run.events.length; i++) if (v.run.events[i].t > tt) return v.run.events[i]; return null; }
    function evTimes(v) { var a = v.run.events.map(function (e) { return e.t; }), end = endOf(v); if (a.indexOf(end) < 0) a.push(end); return a; }
    function kindOf(k) { return KIND[k] || ['Event', 'grey']; }
    function stepSpans(v, end) {
      var starts = {}, out = [];
      v.run.events.forEach(function (e) { if (starts[e.step] === undefined) starts[e.step] = e.t; });
      for (var n = 1; n <= 7; n++) if (starts[n] !== undefined) {
        var nx = null; for (var m = n + 1; m <= 7; m++) if (starts[m] !== undefined) { nx = starts[m]; break; }
        out.push({ n: n, a: starts[n], b: nx === null ? end : nx });
      }
      return out;
    }
    function stepsAt(v, tt) {
      if (tt >= endOf(v)) return v.steps.map(function (s) { return s.state; });
      var cur = evAt(v, tt).step;
      return v.steps.map(function (s) { return s.n < cur ? 'done' : (s.n === cur ? 'current' : 'pending'); });
    }
    function hunkT(h) { return HUNK_T[h.id] || 0; }
    function diffAt(v, tt) {
      var files = [], notYet = [], written = 0, newest = null, newestT = -1;
      v.diff.files.forEach(function (f) {
        var hs = f.hunks.filter(function (h) { return hunkT(h) <= tt; });
        if (!hs.length) { notYet.push(f); return; }
        hs.forEach(function (h) { written++; if (hunkT(h) >= newestT) { newestT = hunkT(h); newest = h.id; } });
        files.push(Object.assign({}, f, { hunks: hs, add: hs.reduce(function (n, h) { return n + h.add; }, 0), del: hs.reduce(function (n, h) { return n + h.del; }, 0), complete: f.complete && hs.length === f.hunks.length }));
      });
      return { files: files, notYet: notYet, written: written, add: files.reduce(function (n, f) { return n + f.add; }, 0), del: files.reduce(function (n, f) { return n + f.del; }, 0), newest: newest, total: files.length + notYet.length + v.diff.planned.length };
    }
    function hunksSkill(v, tt, id) { var n = 0; v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { if (hunkT(h) <= tt && h.skills.indexOf(id) >= 0) n++; }); }); return n; }
    function oldAt(v, tt) {
      var o = v.older, endO = Math.floor(o.elapsedMs / 1000), i = 0, ev = null;
      OLD_START.forEach(function (s, k) { if (tt >= s) i = k; });
      o.events.forEach(function (e) { if (e.t <= tt) ev = e; });
      return { endO: endO, stopped: tt >= endO, step: o.steps[i], ev: ev };
    }
    function fitSpan(end) { var s = Math.max(900, Math.ceil((end + 30) / 60) * 60); if (s !== SPAN) { SPAN = s; buildRuler(); } }
    function buildRuler() {
      grid.style.setProperty('--mw', (60 / SPAN * 100).toFixed(3) + '%');
      var h = '', major = SPAN > 1200 ? 120 : 60;
      for (var s = 0; s <= SPAN; s += 15) {
        var isMaj = s % major === 0;
        h += '<i class="c17-rt' + (isMaj ? ' maj' : '') + '" style="left:' + pc(s) + '"></i>' + (isMaj ? '<span class="c17-rl' + ((s / major) % 2 ? ' o' : '') + '" data-s="' + s + '" style="left:' + pc(s) + '">' + tc(s) + '</span>' : '');
      }
      lane.ruler.innerHTML = h; rLabels = lane.ruler.querySelectorAll('.c17-rl');
    }

    /* ---------- header, brief, transport ---------- */
    function headHtml(v) {
      function mono(s) { return '<button type="button" class="c17-mono ' + (s.applied ? 'on' : 'off') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + (s.applied ? ', applied' : ', available') + '" title="' + esc(s.name) + '">' + esc(s.mono) + '</button>'; }
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      var stepTxt = (v.scenario === 'interrupted' ? 'Stopped at step ' + v.run.stepNo + ' of 7' : 'Step ' + v.run.stepNo + ' of 7'), stepNm = ': ' + v.run.step.short;
      var first = (v.brief.request.match(/^[^.!?]*[.!?]/) || [v.brief.request])[0];
      return '<div class="c17-brand"><b>' + esc(v.project.name) + '</b><small><span class="w">RockFlow, </span>' + esc(v.project.baseBranch) + ' ' + esc(v.project.baseCommit) + '</small></div>' +
        '<button type="button" class="c17-briefbtn" data-c17="brief" aria-expanded="' + briefOpen + '" aria-label="Brief and notes: ' + esc(first) + '" title="Brief and notes: request, constraints, definition of done and project notes">' + icon('project', 17) + '<span class="c17-bt c17-clamp"><b>Brief<span class="req">:</span></b><span class="req"> ' + esc(first) + '</span></span>' + icon('chevron-down', 14, 'c17-cv') + '</button>' +
        '<div class="c17-run' + (v.run.statusLabel.length > 17 ? ' is-long' : '') + '"><div class="c17-rtitle"><b>' + esc(v.run.num) + '</b>' + esc(v.run.title) + '</div><div class="c17-rstat">' + ui.statusChip(v) + '<span class="c17-rstep" data-rf="step"><span class="c17-rsw">' + esc(stepTxt) + '<span class="c17-rsn">' + esc(stepNm) + '</span></span><span class="c17-rsc">Step ' + v.run.stepNo + ' of 7</span></span><span class="c17-rclock" data-rf="elapsed">' + esc(v.run.elapsedText) + '</span></div></div>' +
        '<div class="c17-modelbox">' + ui.modelChip(v) + '<small>' + esc(v.models.reviewer.name) + ' reviews</small></div>' +
        '<div class="c17-skills"><span class="c17-skcap">' + ap.length + ' applied</span>' + ap.map(mono).join('') + '<i class="c17-sep"></i><span class="c17-skcap">' + av.length + ' available</span>' + av.map(mono).join('') + '</div>';
    }
    var NOTE_KIND = { fact: 'Fact', hypothesis: 'Hypothesis, not verified', rejected: 'Rejected', preference: 'Preference', issue: 'Known issue' };
    function briefPanel(v) {
      var b = v.brief;
      return '<div><h3>Request</h3><p>' + esc(b.request) + '</p><h3>Base</h3><p>RockFlow works from <code>' + esc(v.project.baseBranch) + ' ' + esc(v.project.baseCommit) + '</code>. ' + esc(v.project.tagline) + '.</p><h3>Goal</h3><p>' + esc(b.goal) + '</p><h3>Conventions</h3><ul>' + b.conventions.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        '<div><h3>Constraints</h3><ul>' + b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><h3>Done means</h3><ul>' + b.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        '<div><h3>Project notes</h3>' + v.notes.map(function (n) { return '<p><span class="c17-nk n-' + n.kind + '">' + esc(NOTE_KIND[n.kind] || n.kind) + '</span>' + esc(n.text) + '</p>'; }).join('') + '</div>';
    }
    function barHtml(v) {
      var run = v.scenario === 'running';
      var endLabel = run ? (live ? 'Live' : 'Back to live') : 'Jump to end';
      return '<div class="c17-tgrp"><button type="button" class="c17-tb" data-c17="start" title="Start of the run (Home)">' + icon('chevron-left', 14) + 'Start</button>' +
        '<button type="button" class="c17-tb" data-c17="prev" title="Previous event (Left arrow)">' + icon('chevron-left', 14) + 'Prev event</button>' +
        '<button type="button" class="c17-tb" data-c17="next" title="Next event (Right arrow)">Next event' + icon('chevron-right', 14) + '</button>' +
        '<button type="button" class="c17-tb c17-end' + (run && live ? ' is-live' : '') + '" data-c17="end" title="' + (run ? 'Follow the live edge (End)' : 'End of the record (End)') + '">' + (run ? '<i class="c17-livedot"></i>' : '') + '<span class="c17-endl">' + endLabel + '</span></button></div>' +
        '<div class="c17-tcw"><span class="c17-tc" data-c17-tc>' + tc(t) + '</span><span class="c17-tcof">of <span data-c17-end>' + tc(endOf(v)) + '</span></span></div>' +
        '<span class="c17-key" role="note" aria-label="Tick colours on the Run lane: blue read and plan, amber test and check, olive edit, mauve review"><span class="k-blue"><i></i><span class="w">read, plan</span><span class="c">read</span></span><span class="k-amber"><i></i><span class="w">test, check</span><span class="c">test</span></span><span class="k-olive"><i></i>edit</span><span class="k-mauve"><i></i>review</span></span><span class="c17-sp"></span>' +
        '<button type="button" class="c17-sw" role="switch" aria-checked="' + older + '" data-c17="older"><span class="c17-swt"><i class="c17-swk"></i></span>Show older run #41</button>' +
        '<span class="c17-hint"><kbd>←</kbd> <kbd>→</kbd> events &nbsp;<kbd>Shift</kbd> 10 s &nbsp;<kbd>Esc</kbd> now</span>';
    }

    /* ---------- lanes ---------- */
    function skillMonos(v, a, b, end) {
      var seen = {}, out = '';
      v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { var ht = hunkT(h); if (ht >= a && (ht < b || (b >= end && ht <= end))) h.skills.forEach(function (id) { seen[id] = true; }); }); });
      v.skills.forEach(function (s) { if (seen[s.id]) out += '<button type="button" class="c17-mono" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + ' shaped changes here" title="' + esc(s.name) + ' shaped changes in this step">' + esc(s.mono) + '</button>'; });
      return out;
    }
    function decLane(v, end) {
      var d = v.decision, tone = d.answered ? 'done' : (d.blocking ? 'now' : 'soon');
      var txt = d.answered ? 'Answered: ' + d.answeredOption.label : (d.blocking ? 'Decision waits here' : 'Question open, not blocking');
      return '<button type="button" class="c17-flag f-' + tone + '" data-c17="flag" style="right:calc(100% - ' + pc(end) + ')" title="Jump to the end of the record and open the decision">' + icon('decision', 14) + '<span>' + esc(txt) + '</span></button>';
    }
    function runLane(v, end) {
      var run = v.scenario === 'running', h = '<div class="c17-clips">';
      var spans = stepSpans(v, end), last = spans.length - 1, nodeLast = last >= 0 && spans[last].b - spans[last].a <= 0;
      spans.forEach(function (s, idx) {
        var st = v.steps[s.n - 1], zero = s.b - s.a <= 0, monos = skillMonos(v, s.a, s.b, end), left, width;
        var cls = 'c17-cw' + (st.state === 'current' ? ' is-current' : '') + (st.state === 'stopped' ? ' is-stopped' : '') + (zero ? ' is-node' : '') + (run && idx === last ? ' is-live' : '') + (monos ? ' has-m' : '') + (t < s.a ? ' is-future' : '');
        if (zero) { left = 'calc(' + pc(s.a) + ' - var(--nodew))'; width = 'var(--nodew)'; }
        else { left = pc(s.a); width = 'calc(' + pc(s.b - s.a) + ' - 2px' + (nodeLast && idx === last - 1 ? ' - var(--nodew) - 2px' : '') + ')'; }
        var tip = 'Step ' + s.n + ', ' + st.label + '. ' + st.note + (zero ? ' No duration is recorded for this step: the candidate was ready at the last record.' : '');
        h += '<div class="' + cls + '" data-a="' + s.a + '" style="left:' + left + ';width:' + width + ';--c:' + STEP_COL[s.n - 1] + '" title="' + esc(tip) + '"><div class="c17-clip"><b>' + s.n + '</b><span class="c17-cn"><strong>' + esc(st.short) + '</strong><em>' + esc(st.state === 'stopped' ? 'Stopped. ' + st.note : st.note) + '</em></span><span class="c17-cm">' + monos + '</span></div><span class="c17-cap">' + esc(st.short) + '</span></div>';
      });
      if (v.scenario === 'interrupted') h += '<div class="c17-stopmark" style="left:' + pc(end) + '" title="The run stopped here">' + icon('x', 15) + '</div>';
      h += '<div class="c17-after' + (v.scenario === 'interrupted' ? ' stop' : '') + '" style="left:' + pc(end) + '">' + (v.scenario === 'interrupted' ? 'No record after this' : (run ? 'Not recorded yet' : '')) + '</div></div><div class="c17-ticks">';
      v.run.events.forEach(function (e) { var k = kindOf(e.kind); h += '<button type="button" tabindex="-1" class="c17-tick k-' + k[1] + '" data-t="' + e.t + '" style="left:' + pc(e.t) + '" aria-label="' + esc(tc(e.t) + ', ' + k[0] + ': ' + e.text) + '" title="' + esc(tc(e.t) + '  ' + e.text) + '"></button>'; });
      return h + '</div>';
    }
    function oldLane(v) {
      var o = v.older, endO = Math.floor(o.elapsedMs / 1000), b = OLD_START.concat([endO]), h = '';
      o.steps.slice(0, 3).forEach(function (s, i) {
        h += '<div class="c17-oclip' + (s.state === 'stopped' ? ' is-stopped' : '') + '" style="left:' + pc(b[i]) + ';width:calc(' + pc(b[i + 1] - b[i]) + ' - 2px);--c:' + STEP_COL[i] + '" title="' + esc('Run #41, step ' + s.n + ', ' + s.label) + '"><b>' + s.n + '</b><span class="c17-cn" style="flex-direction:row">' + esc(s.short) + '</span></div>';
      });
      o.events.forEach(function (e) { h += '<i class="c17-otick" style="left:' + pc(e.t) + '"></i>'; });
      h += '<svg class="c17-brk" style="left:' + pc(endO) + '" viewBox="0 0 14 34" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 1l8 8-8 8 8 8-8 8"/></svg>';
      return h + '<span class="c17-olabel" style="left:' + pc(endO) + '">Stopped at ' + tc(endO) + ': rate limit, retry time not recorded</span>';
    }
    function chatTimes(v) {
      var prev = -10, k = 0, end = endOf(v), run = v.scenario === 'running';
      return v.chat.messages.map(function (m, i) {
        var clockMsg = /^\d\d:\d\d$/.test(m.at);
        if (chatT[i] === undefined) {
          var tt;
          if (clockMsg) { var p = m.at.split(':'); tt = (parseInt(p[0], 10) * 60 + parseInt(p[1], 10) - 842) * 60; tt = Math.min(SPAN - 3, Math.max(0, tt)); if (tt < prev + 12) tt = Math.min(SPAN - 3, prev + 12); }
          else tt = run ? end : end + 1 + k;       // sent now: at the live edge while Running, otherwise after the record has ended
          chatT[i] = tt;
        }
        if (!clockMsg) k++;
        if (chatT[i] <= end) prev = chatT[i];
        return { i: i, t: chatT[i], m: m, after: chatT[i] > end };
      });
    }
    /* Messages sent after the run stopped or finished are not part of the record. They sit at its last position (the furthest the
       playhead can reach), stacked leftwards in order, with a dashed ring and a title that says so. */
    function youLane(v) {
      var end = endOf(v), cs = chatTimes(v), n = cs.filter(function (c) { return c.after; }).length, j = 0;
      return cs.map(function (c) {
        var who = c.m.who === 'you' ? 'You' : 'RockFlow', pos = pc(c.t), when = 'at ' + tc(c.t);
        if (c.after) { pos = 'calc(' + pc(end) + ' - ' + ((n - 1 - j++) * 9) + 'px)'; when = 'after the record ended (shown at its last position)'; }
        return '<button type="button" class="c17-ctick' + (c.m.who === 'you' ? '' : ' rf') + (c.after ? ' is-after' : '') + '" data-c17="ctick" data-v="' + Math.min(c.t, end) + '" style="left:' + pos + '" aria-label="' + esc(who + ' ' + when + ': ' + c.m.text) + '" title="' + esc(who + ', ' + when + ': ' + c.m.text) + '"></button>';
      }).join('');
    }
    function paintTicks(v) {
      var cur = evAt(v, t).t, ts = grid.querySelectorAll('.c17-tick');
      for (var i = 0; i < ts.length; i++) { var et = +ts[i].getAttribute('data-t'); ts[i].classList.toggle('is-future', et > t); ts[i].classList.toggle('is-cur', et === cur); }
    }
    function renderLanes(v) {
      var end = endOf(v); fitSpan(end);
      labRun.innerHTML = '<b>Run #42</b><span>' + esc(v.models.active.name) + '</span>';
      lane.dec.innerHTML = decLane(v, end); lane.run.innerHTML = runLane(v, end); lane.old.innerHTML = oldLane(v); lane.you.innerHTML = youLane(v);
      edge.style.left = pc(end); edge.className = 'c17-edge e-' + v.tone;
    }
    /* The once-a-second tick while Running. The lanes are patched in place (width of the live clip, the live edge, the flag), so a focused
       button keeps focus, native tooltips can open and a click is never aimed at a node that is about to be replaced. */
    function tickLanes(v) {
      var end = endOf(v), prev = SPAN; fitSpan(end);
      var lc = lane.run.querySelector('.c17-cw.is-live'), af = lane.run.querySelector('.c17-after'), fl = lane.dec.querySelector('.c17-flag');
      if (SPAN !== prev || !lc || !af || !fl) { holdFocus(function () { renderLanes(v); }); return; }
      lc.style.width = 'calc(' + pc(end - (+lc.getAttribute('data-a'))) + ' - 2px)';
      af.style.left = pc(end); fl.style.right = 'calc(100% - ' + pc(end) + ')'; edge.style.left = pc(end);
    }

    /* ---------- focus and small in-place updates ---------- */
    function setTxt(el, x) { if (el && el.textContent !== x) el.textContent = x; }
    function setAll(sel, x) { var l = root.querySelectorAll(sel); for (var i = 0; i < l.length; i++) setTxt(l[i], x); }
    function sigOf(el) {
      var o = el.tagName.toLowerCase();
      ['data-c17', 'data-v', 'data-act', 'data-decision', 'data-option', 'data-skill', 'data-rf', 'data-t'].forEach(function (a) { var x = el.getAttribute(a); if (x !== null) o += '[' + a + '="' + String(x).replace(/"/g, '\\"') + '"]'; });
      return o;
    }
    /* Any re-render that replaces nodes must not drop keyboard focus (the shortcuts only work while focus is inside the concept).
       Remember what had focus and where; afterwards focus the matching new node, or the playhead handle when it has no twin. */
    function holdFocus(fn) {
      if (holding || ctx.static) { fn(); return; }
      var act = root.getRootNode().activeElement, reg = null, sel = '', at = 0;
      try {
        if (act && act !== handle && root.contains(act) && !/^(input|textarea|select)$/i.test(act.tagName)) {
          var regs = [head, bp, bar, lane.dec, lane.run, lane.old, lane.you, body, decIn, thread];
          for (var i = 0; i < regs.length; i++) if (regs[i].contains(act)) { reg = regs[i]; break; }
          if (reg) { sel = sigOf(act); at = Array.prototype.indexOf.call(reg.querySelectorAll(sel), act); }
        }
      } catch (er) { reg = null; }
      holding++; try { fn(); } finally { holding--; }
      if (reg && !act.isConnected) { try { var c = reg.querySelectorAll(sel), n = c[at] || c[0] || handle; n.focus({ preventScroll: true }); } catch (er2) { try { handle.focus({ preventScroll: true }); } catch (er3) { /* ignore */ } } }
    }
    /* "More below" cue for the two scroll areas. The cue is a strip of its own and the scroller shrinks to make room for it, so the
       test is made against the height the scroller has WITHOUT the strip (clientHeight plus the strip while it is showing). Measuring the
       shrunken scroller would keep the strip on for content that fits (a stuck cue after a scenario switch). */
    function cue(sc, wrap) {
      var on = wrap.classList.contains('c17-has-more'), cu = wrap.querySelector('.c17-cue'), full = sc.clientHeight + (on && cu ? cu.offsetHeight : 0);
      var more = sc.scrollHeight - sc.scrollTop - full > 6;
      if (on !== more) wrap.classList.toggle('c17-has-more', more);
    }
    function cues() { cue(body, bwrap); cue(decIn, dwrap); }
    body.addEventListener('scroll', cues); decIn.addEventListener('scroll', cues);
    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(cues); ro.observe(body); ro.observe(decIn); ro.observe(detail); ctx.onDispose(function () { ro.disconnect(); }); }
    function paintEnd(v) {
      var b = bar.querySelector('.c17-end'); if (!b) return; var run = v.scenario === 'running';
      b.classList.toggle('is-live', run && live); setTxt(b.querySelector('.c17-endl'), run ? (live ? 'Live' : 'Back to live') : 'Jump to end');
    }

    /* ---------- the playhead ---------- */
    function place(v) {
      var end = endOf(v), p = pc(t), ev = evAt(v, t), past = t < end, i;
      ph.style.left = p; veil.style.left = p; setTxt(hv, tc(t));
      handle.setAttribute('aria-valuemax', end); handle.setAttribute('aria-valuenow', t); handle.setAttribute('aria-valuetext', tc(t) + ', step ' + ev.step + ' of 7');
      paintTicks(v);
      if (detail.getAttribute('data-past') !== (past ? '1' : '0')) detail.setAttribute('data-past', past ? '1' : '0');
      setAll('[data-c17-tc]', tc(t)); setAll('[data-c17-tc2]', tc(t)); setAll('[data-c17-end]', tc(end)); setAll('[data-c17-togo]', tc(end - t));
      setAll('[data-c17-gap]', tc(t - ev.t)); setAll('[data-c17-gapn]', String(t - ev.t));
      /* the pill beside the tabs says where the playhead is, in the tone of the run */
      var txt, cls;
      if (past) { txt = 'Replaying ' + tc(t) + '<span class="c17-rp-b">, ' + tc(end - t) + ' before the end</span>'; cls = 'tn-past'; }
      else if (v.scenario === 'running') { txt = live ? 'Live' : 'At the live edge'; cls = 'tn-live'; }
      else if (v.scenario === 'interrupted') { txt = 'Stopped here, end of the record'; cls = 'tn-stop'; }
      else { txt = 'End of the record'; cls = 'tn-ok'; }
      if (rpLast !== cls + txt) { rpLast = cls + txt; rpTxt.className = 'c17-rp-txt ' + cls; rpTxt.innerHTML = txt; }
      rpBtn.hidden = !past;
      /* clips that start after the playhead dim their fill only; their names stay at full strength */
      var cws = lane.run.querySelectorAll('.c17-cw');
      for (i = 0; i < cws.length; i++) cws[i].classList.toggle('is-future', t < +cws[i].getAttribute('data-a'));
      /* a ruler label under the handle fades out instead of being half hidden by it */
      if (rLabels.length) { var aw = ctx.rectOf(area).w, px = t / SPAN * aw; for (i = 0; i < rLabels.length; i++) rLabels[i].classList.toggle('is-under', Math.abs(+rLabels[i].getAttribute('data-s') / SPAN * aw - px) < 56); }
    }
    function setT(nt, user) {
      var v = ctx.view(), end = endOf(v);
      nt = Math.max(0, Math.min(end, Math.round(nt)));
      if (user && v.scenario === 'running') live = nt >= end;
      paintEnd(v);
      if (nt === t && lastKey) { place(v); return; }
      t = nt; place(v); renderDetail(v, false);
    }
    function scrub(x, noSnap, grab, snapEl) {
      var v = ctx.view(), r = ctx.rectOf(area), s = (x - grab - r.x) / r.w * SPAN, tk = snapEl && snapEl.closest ? snapEl.closest('.c17-tick') : null;
      if (tk) s = +tk.getAttribute('data-t');
      else if (!noSnap) evTimes(v).forEach(function (et) { if (Math.abs(et - s) / SPAN * r.w <= 4) s = et; });
      setT(s, true);
    }
    var grab = 0;
    ctx.drag(grid, {
      start: function (e, pt) {
        var b = e.target.closest ? e.target.closest('button, a, input, form') : null;
        if (b && !b.classList.contains('c17-handle') && !b.classList.contains('c17-tick')) return false;
        var r = ctx.rectOf(area);
        if (!b && (pt.x < r.x - 2 || pt.x > r.x + r.w + 24)) return false;
        grab = b && b.classList.contains('c17-handle') ? pt.x - (r.x + t / SPAN * r.w) : 0;
        grid.classList.add('is-scrub');
        scrub(pt.x, e.shiftKey, grab, e.target);
      },
      move: function (m) { scrub(m.x, m.e.shiftKey, grab, null); },
      end: function () { grid.classList.remove('is-scrub'); }
    });

    /* ---------- detail pane ---------- */
    function whatHtml(v, tt) {
      var end = endOf(v), ev = evAt(v, tt), st = stepsAt(v, tt), atEnd = tt >= end, run = v.scenario === 'running';
      var k = kindOf(ev.kind), cur = ev.step, curSt = st[cur - 1], gap = tt - ev.t;
      var stl = { done: 'Done', current: 'In progress', stopped: 'Stopped', pending: 'Not started' }[curSt] || '';
      var h = '<div class="c17-wgrid"><div class="c17-wl"><div class="c17-mrow"><span class="c17-bigtc" data-c17-tc>' + tc(tt) + '</span><div class="c17-mstep"><b>Step ' + cur + ' of 7</b><span>' + esc(v.steps[cur - 1].label) + '</span></div><span class="c17-st st-' + curSt + '">' + stl + '</span>' +
        '<span class="c17-msub">' + (atEnd ? (run ? 'Live edge' : 'End of the record') : '<span data-c17-togo>' + tc(end - tt) + '</span> before the end') + '</span></div>';
      h += '<ol class="c17-sn">' + v.steps.map(function (s, i) { return '<li class="st-' + st[i] + '" style="--c:' + STEP_COL[i] + '"><i>' + (st[i] === 'stopped' ? '×' : s.n) + '</i><span>' + esc(s.short) + '</span></li>'; }).join('') + '</ol>';
      h += '<figure class="c17-evt k-' + k[1] + '"><figcaption><span class="c17-kind">' + esc(k[0]) + '</span><time>' + tc(ev.t) + '</time><span>Step ' + ev.step + '</span>' + (gap > 0 ? '<span class="c17-gap" title="Nothing newer was recorded before this moment">Newest record here, <span data-c17-gap>' + tc(gap) + '</span> old</span>' : '') + '</figcaption><p>' + esc(ev.text) + '</p></figure>';
      if (atEnd && v.scenario === 'interrupted') h += '<div class="c17-halt"><b>Stopped here at ' + tc(end) + '.</b> ' + esc(v.run.cause) + ' No check result was recorded.</div>';
      if (atEnd && run) h += '<div class="c17-live">Live edge. ' + (gap > 0 ? 'The newest record is <span data-c17-gapn>' + gap + '</span> s old.' : 'The newest record has just arrived.') + ' The clock keeps counting; nothing newer has been recorded.</div>';
      var before = v.run.events.filter(function (e) { return e.t < ev.t; }).slice(-1), after = v.run.events.filter(function (e) { return e.t > tt; }).slice(0, 1);
      function ar(e) { var kk = kindOf(e.kind); return '<button type="button" class="c17-ar k-' + kk[1] + '" data-c17="seek" data-v="' + e.t + '"><i></i><time>' + tc(e.t) + '</time><span>' + esc(e.text) + '</span></button>'; }
      h += '<div class="c17-around"><div><h3>Just before</h3>' + (before.length ? before.map(ar).join('') : '<p class="c17-none">Nothing earlier. This is the start of the run.</p>') + '</div><div><h3>Next in the record</h3>' + (after.length ? after.map(ar).join('') : '<p class="c17-none">' + (run ? 'Nothing recorded after this yet.' : (v.scenario === 'interrupted' ? 'Nothing. The record ends here.' : 'Nothing. This is the last record.')) + '</p>') + '</div></div></div>';
      /* right column: run #41 at the same time (when switched on), then the skills in play. With #41 on, the skills collapse to one chip each
         (monogram and hunk count) so the column does not grow taller than the left one and the pane keeps fitting. */
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; }), wait = tt < T_SKILLS;
      function skSub(n) { return wait ? 'Not applied yet' : (n ? 'Shaped ' + n + (n === 1 ? ' hunk' : ' hunks') + ' so far' : 'Applied. No hunk yet.'); }
      function skAttrs(s) { return 'data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '"'; }
      h += '<div class="c17-wr">';
      if (older) {
        var o = oldAt(v, tt), ol = v.older;
        h += '<div class="c17-card older"><h3>Run ' + esc(ol.num) + ' at ' + tc(tt) + '<span>' + esc(ol.model.name) + '</span></h3>' + (o.stopped
          ? '<p><b>Run #41 had stopped</b> at ' + tc(o.endO) + ', in step ' + ol.stepNo + '.</p><p class="c17-sub">' + esc(ol.cause) + '</p>'
          : '<p><b>Step ' + o.step.n + ': ' + esc(o.step.label) + '</b></p><p class="c17-sub">' + (o.ev ? tc(o.ev.t) + '  ' + esc(o.ev.text) : 'Nothing recorded yet.') + ' It stops at ' + tc(o.endO) + '.</p>') + '</div>';
      }
      h += '<div class="c17-card"><h3>Skills in play<span>' + (older ? 'n = hunks shaped' : (wait ? 'applied at ' + tc(T_SKILLS) : ap.length + ' applied')) + '</span></h3>' + (older
        ? '<div class="c17-skd">' + ap.map(function (s) { var n = hunksSkill(v, tt, s.id); return '<button type="button" class="c17-skc' + (wait ? ' is-wait' : '') + '" ' + skAttrs(s) + ' aria-label="' + esc(s.name + ': ' + skSub(n)) + '" title="' + esc(s.name + ': ' + skSub(n)) + '"><span class="c17-mono">' + esc(s.mono) + '</span>' + (n && !wait ? '<i>' + n + '</i>' : '') + '</button>'; }).join('') + '</div>'
        : ap.map(function (s) {
          var n = hunksSkill(v, tt, s.id);
          return '<button type="button" class="c17-sk' + (wait ? ' is-wait' : '') + '" ' + skAttrs(s) + '><span class="c17-mono">' + esc(s.mono) + '</span><span><b>' + esc(s.name) + '</b><small>' + skSub(n) + '</small></span></button>';
        }).join('')) + '<div class="c17-avail">Not applied' + av.map(function (s) { return '<button type="button" class="c17-mono" ' + skAttrs(s) + ' aria-label="' + esc(s.name) + ', available" title="' + esc(s.name) + '">' + esc(s.mono) + '</button>'; }).join('') + '</div></div></div></div>';
      /* numbers at this moment: a strip of tiles. Unavailable ones say so and why. */
      var d = diffAt(v, tt), mc = v.metrics.filter(function (m) { return m.key === 'modelCalls'; })[0];
      function tile(label, val, sub, na, xc) { return '<div class="c17-tile' + (na ? ' is-na' : '') + (xc || '') + '"><span class="c17-tl-l">' + label + '</span>' + val + '<small>' + sub + '</small></div>'; }
      function mv(x) { return '<span class="c17-tl-v">' + x + '</span>'; }
      function nm(key) { var m = v.metrics.filter(function (x) { return x.key === key; })[0]; return tile(esc(m.label), ui.metricValue(m), esc(m.reason), true); }
      h += '<div class="c17-strip" aria-label="Numbers at ' + tc(tt) + '">' + tile('Elapsed', '<span class="c17-tl-v" data-c17-tc>' + tc(tt) + '</span>', atEnd ? 'The latest figure for the run' : 'of <span data-c17-end>' + tc(end) + '</span> in total', false, ' t-el') +
        (atEnd ? tile('Model calls', mv(esc(mc.value)), 'Total for the run') : tile('Model calls', ui.metricValue({ key: 'modelCalls', available: false, reason: 'Recorded as a total only, not over time.' }), 'Only the total is recorded (' + esc(mc.value) + ' by <span data-c17-end>' + tc(end) + '</span>)', true)) +
        tile('Files changed', mv(d.files.length + ' of ' + d.total), ctx.fmt.signed(d.add, d.del) + ' lines') + nm('tokens') + nm('cost') + nm('coverage') + '</div>';
      return h;
    }
    function diffHtml(v, tt) {
      var d = diffAt(v, tt), h = '<div class="c17-dsum"><span><b>' + d.files.length + ' of ' + d.total + ' files</b> have changes at <span data-c17-tc>' + tc(tt) + '</span></span><span>' + ctx.fmt.signed(d.add, d.del) + '</span><span class="c17-sub">' + d.written + ' hunks written</span></div>';
      h += '<div class="c17-fchips"><span>See what each skill shaped:</span>' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="rf-skill is-applied" data-c17="focus" data-v="' + esc(s.id) + '" aria-pressed="' + (skillFocus === s.id) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span><span class="rf-skill-name">' + esc(s.name) + '</span></button>'; }).join('') + '</div>';
      h += d.files.map(function (f) { return ui.diff(f, { view: v, why: true, highlight: skillFocus }); }).join('');
      var later = d.notYet.map(function (f) { return f.path; }).concat(v.diff.planned.map(function (p) { return p.path; }));
      if (!d.files.length) h += '<div class="c17-nyet">Nothing is written at <span data-c17-tc>' + tc(tt) + '</span>. The first hunk arrives at ' + tc(Math.min.apply(null, Object.keys(HUNK_T).map(function (k2) { return HUNK_T[k2]; }))) + '.</div>';
      if (later.length) h += '<div class="c17-nyet" data-rf="diff-planned">Not written yet at <span data-c17-tc>' + tc(tt) + '</span>: ' + later.map(function (p) { return '<code>' + esc(p) + '</code>'; }).join(', ') + '.' + (v.scenario === 'running' ? ' The run is still writing.' : '') + '</div>';
      return h;
    }
    function decorateDiff(v, tt) {
      var d = diffAt(v, tt), hs = body.querySelectorAll('.rf-hunk');
      for (var i = 0; i < hs.length; i++) {
        var id = hs[i].getAttribute('data-hunk'), hd = hs[i].querySelector('.rf-hunk-head'), isNew = id === d.newest;
        if (hd) hd.insertAdjacentHTML('beforeend', '<span class="c17-ht' + (isNew ? ' is-new' : '') + '">' + (isNew ? 'newest, ' : '') + 'written ' + tc(HUNK_T[id] || 0) + '</span>');
        if (isNew) hs[i].classList.add('c17-new');
      }
    }
    function evidenceHtml(v, tt) {
      var e = v.evidence, end = endOf(v), sc = v.scenario, ready = sc === 'ready';
      function seek(sec) { return sec <= end ? '<button type="button" class="c17-seek" data-c17="seek" data-v="' + sec + '">' + tc(sec) + '</button>' : ''; }
      function half(l, pill, txt) { return '<div class="c17-half"><b>' + l + '</b><span>' + pill + ' ' + txt + '</span></div>'; }
      var rec = '<span class="c17-pill ok">Recorded</span>', no = '<span class="c17-pill no">Not recorded</span>';
      var bef = tt >= T_PROOF_B ? half('On main', rec, esc(e.proof.before.detail) + seek(T_PROOF_B)) : half('On main', no, tt >= 118 ? 'The new test is written but has not been run against main yet.' : 'There is no test yet.');
      var aft = ready ? (tt >= T_PROOF_A ? half('Candidate', rec, esc(e.proof.after.detail) + seek(T_PROOF_A)) : half('Candidate', '<span class="c17-pill no">Not yet</span>', 'Recorded later, at' + seek(T_PROOF_A))) : half('Candidate', no, sc === 'interrupted' && tt >= T_CHK_A ? 'The candidate was never checked against the test.' : 'Not recorded yet.');
      var proofState = ready && tt >= T_PROOF_A ? ['ok', 'Demonstrated'] : (tt >= T_PROOF_B ? ['mid', 'Half recorded'] : ['no', 'Not started']);
      var chk, chkPill;
      if (ready) { if (tt >= T_CHK_B) { chk = esc(e.checks.candidate.label) + seek(T_CHK_B); chkPill = ['ok', 'Pass']; } else if (tt >= T_CHK_A) { chk = 'Running the 52 checks, started at ' + tc(T_CHK_A) + '. No result yet at this moment.'; chkPill = ['mid', 'Running']; } else { chk = 'Not run yet. Checks start at step 5.'; chkPill = ['no', 'Not run yet']; } }
      else if (sc === 'interrupted' && tt >= T_CHK_A) { chk = 'Started at ' + tc(T_CHK_A) + '. No result recorded; the run stopped.'; chkPill = ['bad', 'No result']; }
      else { chk = 'Not run yet. Checks start at step 5.'; chkPill = ['no', 'Not run yet']; }
      var rev, revPill;
      if (ready && tt >= T_REV_B) { rev = '<b>' + esc(e.review.reviewer) + ':</b> ' + esc(e.review.caveat) + seek(T_REV_B); revPill = ['mid', e.review.statusLabel]; }
      else if (ready && tt >= T_REV_A) { rev = 'Requested from ' + esc(e.review.reviewer) + ' at ' + tc(T_REV_A) + '. No verdict yet at this moment.'; revPill = ['mid', 'In review']; }
      else { rev = ready ? 'Not started yet. Review is step 6 and begins at' + seek(T_REV_A) + '.' : (sc === 'interrupted' && tt >= end ? 'Never started. The run stopped before step 6.' : 'Not started yet. Review is step 6.'); revPill = ['no', 'Not started']; }
      var tests = e.tests.map(function (r) {
        var bs = tt >= T_PROOF_B ? (r.base === 'na' ? 'did not exist' : (r.base === 'pass' ? 'Pass' : 'Fail')) : 'not run', cs = 'Not run yet', cc = '';
        if (ready) { if (tt >= T_CHK_B) { cs = 'Pass'; cc = ' s-pass'; } else if (tt >= T_CHK_A) cs = 'Running'; } else if (sc === 'interrupted' && tt >= T_CHK_A) cs = 'No result recorded';
        return '<div class="rf-test' + (r.proof ? ' is-proof' : '') + '"><code class="rf-test-n">' + esc(r.name) + '</code>' + (r.isNew ? '<span class="rf-tag">new</span>' : '') + '<span class="rf-test-b' + (bs === 'Fail' ? ' s-fail' : '') + '" title="' + esc(r.baseMessage) + '">main: ' + bs + '</span><span class="rf-test-c' + cc + '">candidate: ' + cs + '</span></div>';
      }).join('');
      var bh = e.behavior, beh = (tt >= T_PROOF_B ? '<div class="c17-bx bad"><b>On main: ' + esc(bh.before.headline) + '</b>' + bh.before.lines.map(esc).join('<br>') + '</div>' : '<div class="c17-bx none"><b>On main</b>Not recorded at this moment.</div>') +
        (ready && tt >= T_PROOF_A ? '<div class="c17-bx good"><b>On the candidate: ' + esc(bh.after.headline) + '</b>' + bh.after.lines.map(esc).join('<br>') + '</div>' : '<div class="c17-bx none"><b>On the candidate</b>' + (ready ? 'Not recorded at this moment.' : esc(bh.afterNote)) + '</div>');
      var vd = tt >= end ? e.verdict : { tone: 'live', text: 'In progress. There is nothing to accept yet.' };
      return '<div><div class="c17-ehead"><b>Evidence at <span data-c17-tc>' + tc(tt) + '</span></b><span class="c17-vd tone-' + vd.tone + '">' + esc(vd.text) + '</span></div><div class="c17-egrid">' +
        '<div class="c17-ec"><h3>Proof of fix<span class="c17-pill ' + proofState[0] + '">' + proofState[1] + '</span></h3><p class="c17-sub"><code>' + esc(e.proof.test) + '</code></p>' + bef + aft + '</div>' +
        '<div class="c17-ec"><h3>Checks<span class="c17-pill ' + chkPill[0] + '">' + chkPill[1] + '</span></h3>' + half('On main', rec, esc(e.checks.base.label) + ' (known before the run)') + half('Candidate', chkPill[0] === 'ok' ? rec : no, chk) + '</div>' +
        '<div class="c17-ec"><h3>Independent review<span class="c17-pill ' + revPill[0] + '">' + esc(revPill[1]) + '</span></h3><p>' + rev + '</p></div>' +
        '<div class="c17-ec wide"><h3>What a traveler sees</h3><div class="c17-ba">' + beh + '</div></div></div>' +
        '<div class="c17-tw"><h3>The checks that matter for this change</h3><div class="rf-tests" data-rf="tests">' + tests + '</div><p class="c17-sub" style="margin-top:8px">8 of the 52 checks are shown. Safety: ' + esc(e.safety.label) + '. Tests that did not exist on main say so.</p></div></div>';
    }
    /* When to rebuild the pane. At the live edge of a running run the figures that move every second (clock, "newest record is N s old")
       carry data-c17-* hooks and are patched in place by place(), so the key does not include the time. */
    function detailKey(v, tt) {
      var end = endOf(v), edge = tt >= end, run = v.scenario === 'running';
      if (tab === 'diff') { var d = diffAt(v, tt); return ['d', v.version, d.written, d.newest, skillFocus, edge].join('|'); }
      var gap = tt - evAt(v, tt).t;
      return [tab, v.version, run && edge ? 'L' + (gap > 0 ? 'g' : '0') : tt, older, edge ? (run ? 'E' : 'E' + end) : 'p'].join('|');
    }
    function renderDetail(v, force) {
      var k = detailKey(v, t); if (!force && k === lastKey) return; lastKey = k;
      holdFocus(function () {
        var st = body.scrollTop;
        body.innerHTML = tab === 'what' ? whatHtml(v, t) : (tab === 'diff' ? diffHtml(v, t) : evidenceHtml(v, t));
        if (tab === 'diff') decorateDiff(v, t);
        if (tab === 'evidence') body.setAttribute('data-rf', 'evidence-view'); else body.removeAttribute('data-rf');
        body.setAttribute('aria-labelledby', 'c17-tab-' + tab);
        body.scrollTop = st;
        for (var i = 0; i < tabs.length; i++) { var on = tabs[i].getAttribute('data-v') === tab; tabs[i].setAttribute('aria-selected', String(on)); tabs[i].setAttribute('tabindex', on ? '0' : '-1'); }
        var sm = q('.c17-tab small'); if (sm) { var nf = diffAt(v, t).files.length; sm.textContent = nf + (nf === 1 ? ' file' : ' files'); }
      });
      cues();
    }
    function decHtml(v) {
      var d = v.decision, tag = d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon');
      return '<div class="c17-dh"><span class="c17-pri p-' + (d.answered ? 'done' : d.priority) + '">' + tag + '</span><span class="c17-due">' + (d.blocking ? 'Blocks the run. ' : 'Does not block the run. ') + esc(d.due) + '</span></div>' +
        '<h2 class="c17-dq">' + esc(d.question) + '</h2>' + ui.options(d) + '<p class="c17-simnote">' + esc(ctx.copy.sim) + '</p>' + (d.checklist ? ui.checklist(d) : '') + '<p class="c17-why"><span class="c17-nowlbl">Now: </span>' + esc(d.why) + '</p>';
    }
    /* The other pending decisions are listed inline under the primary one, always visible (no tray to open). */
    function alsoHtml(v) {
      var rest = v.decisions.slice(1), n = rest.filter(function (x) { return x.pending; }).length;
      return '<section class="c17-also" aria-label="Also waiting"><h3>Also waiting <em class="' + (n ? '' : 'is-0') + '">' + n + '</em></h3>' + rest.map(function (x) {
        return '<div class="c17-q"><b>' + esc(x.question) + '</b>' + (x.answered ? '<p>' + esc(x.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(x.id) + '">Undo</button></p>' : x.options.map(function (o) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="' + esc(x.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('')) + '</div>';
      }).join('') + '</section>';
    }
    function renderChat(v) {
      var n = v.chat.messages.length;
      if (lastChatLen >= 0 && n > lastChatLen && v.scenario === curSc) chatOpen = true;
      lastChatLen = n;
      chat.classList.toggle('is-open', chatOpen); q('.c17-chattog').setAttribute('aria-expanded', String(chatOpen)); q('.c17-chattog em').textContent = n;
      var st = thread.scrollTop; thread.innerHTML = ui.chatThread(v); thread.scrollTop = chatOpen ? thread.scrollHeight : st;
    }

    /* ---------- render and events ---------- */
    function render(v) {
      holdFocus(function () {
        var end = endOf(v);
        if (v.scenario !== curSc) { var first = curSc === ''; curSc = v.scenario; live = v.scenario === 'running'; t = end; chatT = {}; lastChatLen = -1; lastKey = ''; chatOpen = false; if (!first) ctx.closePop(); }
        else if (live && v.scenario === 'running') t = end; else t = Math.min(t, end);
        head.innerHTML = headHtml(v); bp.innerHTML = briefPanel(v); bp.classList.toggle('is-open', briefOpen);
        tl.setAttribute('data-older', older ? '1' : '0'); bar.innerHTML = barHtml(v);
        renderLanes(v); if (!lane.ruler.firstChild) buildRuler();
        var dst = decIn.scrollTop; decIn.innerHTML = decHtml(v) + alsoHtml(v); decIn.scrollTop = dst; renderChat(v);
        place(v); renderDetail(v, true);
      });
      cues();
    }
    function flash() { decAside.classList.remove('c17-flash'); void decAside.offsetWidth; decAside.classList.add('c17-flash'); }
    function setBrief(b) { briefOpen = b; bp.classList.toggle('is-open', b); var bt = q('.c17-briefbtn'); if (bt) bt.setAttribute('aria-expanded', String(b)); }
    function setTab(n) { tab = n; lastKey = ''; renderDetail(ctx.view(), true); }
    function openChat(b) { chatOpen = b; chat.classList.toggle('is-open', b); q('.c17-chattog').setAttribute('aria-expanded', String(b)); if (b) thread.scrollTop = thread.scrollHeight; }

    root.addEventListener('click', function (e) {
      var el = e.target.closest ? e.target.closest('[data-c17]') : null;
      if (!el || (e.target.closest('[data-act]') && el.getAttribute('data-c17') !== 'x')) return;
      var a = el.getAttribute('data-c17'), v = ctx.view(), end = endOf(v), val = el.getAttribute('data-v');
      if (a === 'tab') { setTab(val); if (e.detail > 0) handle.focus({ preventScroll: true }); }   // a mouse click hands the arrow keys back to the playhead
      else if (a === 'more') { var sc = val === 'dec' ? decIn : body; sc.scrollTop += Math.round(sc.clientHeight * 0.8); }
      else if (a === 'seek') setT(+val, true);
      else if (a === 'start') setT(0, true);
      else if (a === 'end') setT(end, true);
      else if (a === 'prev' || a === 'next') stepEvent(a === 'next' ? 1 : -1);
      else if (a === 'older') { older = !older; el.setAttribute('aria-checked', String(older)); tl.setAttribute('data-older', older ? '1' : '0'); lastKey = ''; renderDetail(v, true); }
      else if (a === 'brief') setBrief(!briefOpen);
      else if (a === 'chat') openChat(!chatOpen);
      else if (a === 'focus') { skillFocus = skillFocus === val ? '' : val; lastKey = ''; renderDetail(v, true); }
      else if (a === 'flag') { setT(end, true); flash(); }
      else if (a === 'ctick') { setT(+val, true); openChat(true); }
    });
    root.addEventListener('pointerdown', function (e) { if (briefOpen && e.target.closest && !e.target.closest('.c17-bp') && !e.target.closest('.c17-briefbtn')) setBrief(false); });
    function stepEvent(dir) {
      var v = ctx.view(), ts = evTimes(v), end = endOf(v), n;
      if (dir > 0) { for (var i = 0; i < ts.length; i++) if (ts[i] > t) { n = ts[i]; break; } setT(n === undefined ? end : n, true); }
      else { for (var j = ts.length - 1; j >= 0; j--) if (ts[j] < t) { n = ts[j]; break; } setT(n === undefined ? 0 : n, true); }
    }
    ctx.onKey(function (e) {
      if (e.target && /input|textarea|select/i.test(e.target.tagName)) return;
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      var k = e.key, v = ctx.view(), end = endOf(v), used = true;
      if ((k === 'ArrowLeft' || k === 'ArrowRight') && e.target && e.target.classList && e.target.classList.contains('c17-tab')) {
        /* on a tab the arrows move between tabs, as a tablist should; the playhead keeps them everywhere else */
        var order = ['what', 'diff', 'evidence'], ni = (order.indexOf(e.target.getAttribute('data-v')) + (k === 'ArrowRight' ? 1 : 2)) % 3;
        setTab(order[ni]); tabs[ni].focus({ preventScroll: true });
      }
      else if (k === 'ArrowLeft' || k === 'ArrowRight') { var dir = k === 'ArrowRight' ? 1 : -1; if (e.shiftKey) setT(t + dir * 10, true); else stepEvent(dir); }
      else if (k === 'Home') setT(0, true);
      else if (k === 'End') setT(end, true);
      else if (k === 'Escape') { if (briefOpen) setBrief(false); else if (t < end) setT(end, true); else used = false; }
      else if (k === '1') setTab('what'); else if (k === '2') setTab('diff'); else if (k === '3') setTab('evidence');
      else used = false;
      if (used) e.preventDefault();
    });
    ctx.every(1000, function () {
      var v = ctx.view(); if (v.scenario !== 'running') return;
      tickLanes(v); if (live) t = endOf(v); place(v); renderDetail(v, false); cues();
    });
    ctx.subscribe(render);
  }
});
