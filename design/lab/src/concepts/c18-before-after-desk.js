/* c18 Before and After Desk. Family 4, Run and review desks.
   One framed stage holds two versions of the same thing: main on one side, the candidate on the other, split by a swipe divider.
   Drag it, click the stage to jump it, nudge it with the arrow keys, snap it to either side. Three lenses (Behaviour, Code, Checks)
   change what is under the divider. The run is a film strip, the decision is pinned at the bottom, the brief and the older run are drawers.
   Return: the snap buttons, Esc (closes overlays, then recentres the divider). */
RF.register({
  id: 'c18', n: 18, family: 'desk', name: 'Before and After Desk',
  oneLine: 'One framed stage with a swipe divider: sweep it to reveal what main does and what the candidate does, in behaviour, code and checks.',
  howItWorks: 'The stage is split by a black divider. Left shows main, right shows the candidate, and three lenses decide what is under the line: the traveller screen, the code diff, or the grid of checks. Sweeping the divider flips each line of code and each check dot from its old result to its new one, and where the candidate has nothing yet, the right side says so in hatching.',
  tryThis: ['Drag the black handle across the traveller screen: the error turns into a waitlist message mid-card.', 'Press 2, then sweep over a changed line: old code on one side, new code on the other. Press f to flip sides.', 'Press 3 and sweep the checks: the red proof test turns green and the new tests fill in. Click a step in the film strip to jump to the lens it produced.'],
  bestFor: 'Judging a change by looking at the same thing before and after.',
  tradeoff: 'Only one lens is under the divider at a time, so you cannot see the code and the checks together.',
  visual: 'Gallery wall: a white framed stage on warm grey, serif plaques in red and green, a black film strip for the run.',
  accent: '#c4372a',
  modules: {
    chat: 'A collapsed caption box under the stage, "Ask about this change". It opens a small thread above it.',
    model: 'Chip in the second header row ("Meridian-L writes"), with the reviewer named beside it. Click for the picker.',
    skills: 'Applied skills as chips in the header, available ones dashed beside them. Click any chip for what it contributes.',
    project: 'A drawer from the left edge (key b): request, constraints, notes and the files the run touches. Files open in the Code lens.',
    run: 'Status, step and clock in the header. The film strip under the stage shows all seven steps. The older run #41 is a drawer on the left edge (key r).',
    evidence: 'The stage itself. Behaviour, Code and Checks lenses sit under one swipe divider. The Compare tabs open it.',
    decisions: 'A pinned bar at the bottom with the question, the checklist and the options. Two more wait in a tray.'
  },
  css: `
.rf-root { --rf-bg: #e8e8e5; --rf-surface: #fff; --rf-wash: #f3f3f0; --rf-wash2: #e3e3df; --rf-fg: #111; --rf-muted: #5a5b5e; --rf-line: #cfcfca; --rf-accent: #111; --rf-on-accent: #fff;
  --rf-ok: #1f8a4c; --rf-bad: #c4372a; --rf-live: #1f5fbf; --rf-warn: #8f5600; --rf-add: #dff2e5; --rf-del: #fbe2de;
  --rf-font: "Helvetica Neue", Helvetica, Arial, Inter, sans-serif; --c18-serif: Charter, "Bitstream Charter", Georgia, serif; --c18-red: #c4372a; --c18-green: #1f8a4c; font-size: 13px; }
.rf-root .rf-skill-mono { font-size: 12px; } .c18-wall code { font-size: 12px; }
.c18-wall { position: absolute; inset: 0; display: flex; flex-direction: column; background: var(--rf-bg); }
.c18-mast { flex: none; padding: 0 28px; position: relative; z-index: 40; }
.c18-m1 { height: 44px; display: flex; align-items: center; gap: 20px; border-bottom: 1px solid #b9b9b3; }
.c18-m2 { height: 38px; display: flex; align-items: center; gap: 10px; white-space: nowrap; }
.c18-proj { display: flex; align-items: baseline; gap: 8px; flex: none; } .c18-proj b { font-size: 15px; font-weight: 700; } .c18-base { color: var(--rf-muted); }
.c18-runt { flex: 1; min-width: 0; display: flex; gap: 8px; align-items: baseline; overflow: hidden; white-space: nowrap; } .c18-runt span { overflow: hidden; text-overflow: ellipsis; color: var(--rf-muted); }
.c18-runt b { flex: none; }
.c18-stepx { font-weight: 600; flex: none; }
.c18-clk { display: inline-flex; align-items: baseline; gap: 6px; flex: none; } .c18-clk small { font-size: 12px; color: var(--rf-muted); } .c18-clk b { font-size: 19px; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: .01em; }
.c18-lbl { color: var(--rf-muted); font-size: 12.5px; flex: none; } .c18-sep { width: 1px; height: 18px; background: #b9b9b3; margin: 0 6px; flex: none; }
.c18-m2 .rf-skill { flex: none; background: #fff; } .c18-m2 .rf-skill.is-available .rf-skill-name { display: none; } .c18-m2 .rf-skill.is-available { padding-right: 4px; border-color: #8d8e90; color: #44454a; } .c18-m2 .rf-skill.is-available .rf-skill-mono { color: #44454a; box-shadow: inset 0 0 0 1.5px #8d8e90; } .c18-m2 .rf-skill.is-applied { border-color: #111; } .c18-m2 .rf-skill.is-available { background: transparent; }
.c18-m2 .rf-model { flex: none; border-color: #111; background: #fff; border-radius: 4px; padding: 3px 10px; } .c18-rev { flex: none; }
.c18-next { flex: none; color: var(--rf-warn); font-weight: 600; font-size: 12.5px; }
.c18-m2 .rf-skill { position: relative; } .c18-m2 .rf-skill::after { content: attr(data-tip); display: none; position: absolute; top: calc(100% + 7px); left: 50%; transform: translateX(-50%); z-index: 50; padding: 4px 10px; background: #111; color: #fff; font: 600 12px/1.3 var(--rf-font); white-space: nowrap; pointer-events: none; }
.c18-m2 .rf-skill.is-available:hover::after, .c18-m2 .rf-skill.is-available:focus-visible::after, .c18-m2.is-tight .rf-skill:hover::after, .c18-m2.is-tight .rf-skill:focus-visible::after { display: block; }
.c18-m2.is-tight .rf-skill-name { display: none; } .c18-m2.is-tight .rf-skill.is-applied { padding-right: 4px; }
.c18-main { flex: 1; min-height: 0; display: flex; position: relative; }
.c18-rail { flex: none; width: 88px; display: flex; flex-direction: column; gap: 8px; padding: 12px 0 8px 8px; }
.c18-tab { display: flex; flex-direction: column; align-items: flex-start; gap: 1px; width: 78px; padding: 7px 8px 8px; border: 1.5px solid #111; font-weight: 600; font-size: 12.5px; line-height: 1.25; text-align: left; background: transparent; }
.c18-tab:hover { background: #fff; } .c18-tab.is-on { background: #111; color: #fff; }
.c18-tabt { display: flex; align-items: center; justify-content: space-between; width: 100%; margin-bottom: 4px; } .c18-tabt kbd { font: 600 12px var(--rf-mono); opacity: .6; }
.c18-tab.is-na { margin-top: auto; border-style: dashed; border-color: #5a5b5e; } .c18-tab.is-na:hover, .c18-tab.is-na.is-on { border-style: solid; }
.c18-plq { width: 78px; font-size: 12px; line-height: 1.35; color: var(--rf-muted); } .c18-plq b { display: block; color: #3d3e41; font-weight: 700; margin-bottom: 2px; }
.c18-room { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 10px; padding: 12px 28px 10px 8px; }
.c18-frame { flex: 1; min-height: 0; display: flex; flex-direction: column; background: #fff; border: 2px solid #111; box-shadow: 0 26px 28px -28px rgba(0, 0, 0, .55); }
.c18-fbar { flex: none; display: flex; align-items: center; gap: 6px; min-height: 42px; padding: 0 12px 0 16px; border-bottom: 1px solid var(--rf-line); overflow: hidden; white-space: nowrap; }
.c18-fbar-t { font-weight: 700; margin-right: 6px; } .c18-fbar-h { color: var(--rf-muted); } .c18-sln { display: none; } .c18-fbar-r { margin-left: auto; display: flex; gap: 14px; color: var(--rf-muted); font-size: 12.5px; align-items: center; }
.c18-ft { display: inline-flex; gap: 7px; align-items: baseline; padding: 6px 11px; border: 1px solid transparent; font-weight: 600; flex: none; } .c18-ft:hover { border-color: #111; }
.c18-ft.is-on { background: #111; color: #fff; } .c18-ft.is-plan { border: 1px dashed #8d8e90; color: var(--rf-muted); font-weight: 500; } .c18-ft.is-plan.is-on { background: #111; color: #fff; border-color: #111; }
.c18-fa { color: #1c7a43; font-weight: 600; } .c18-fd { color: var(--c18-red); font-weight: 600; } .c18-fp { font-size: 12px; } .c18-ft.is-on .c18-fa { color: #8fe0ab; } .c18-ft.is-on .c18-fd { color: #ffaba1; }
.c18-surface { position: relative; flex: 1; min-height: 0; overflow: hidden; cursor: ew-resize; touch-action: none; --x: 50%; }
.c18-layer { position: absolute; inset: 0; display: flex; flex-direction: column; background: #fff; --side: var(--c18-red); }
.c18-layer[data-kind="cand"] { --side: var(--c18-green); }
.c18-layer::before { content: ""; position: absolute; top: 0; bottom: 0; width: 5px; background: var(--side); z-index: 2; } .c18-la::before { left: 0; } .c18-lb::before { right: 0; }
.c18-lb { clip-path: inset(0 0 0 var(--x)); }
.c18-cap { flex: none; padding: 12px 32px 6px; } .c18-la .c18-cap { text-align: left; } .c18-lb .c18-cap { text-align: right; }
.c18-capt { font: 400 22px/1.15 var(--c18-serif); color: var(--side); } .c18-caps { margin-top: 3px; font-size: 12.5px; color: var(--rf-muted); }
.c18-scroll { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; scrollbar-gutter: stable; padding: 6px 30px 14px; container: c18s / size; }
.c18-scroll:focus-visible { outline: 2px solid #111; outline-offset: -3px; } .c18-scroll.is-checks { scrollbar-gutter: stable both-edges; } .c18-scroll.is-beh { padding-bottom: 8px; }
.c18-cue { position: absolute; left: 0; right: 0; bottom: 0; height: 40px; z-index: 4; display: none; align-items: flex-end; justify-content: flex-end; padding: 0 30px 8px 0; pointer-events: none; }
.c18-surface.is-codelens .c18-cue { background: linear-gradient(to bottom, rgba(255, 255, 255, 0), #fff 78%); }
.c18-surface.has-more .c18-cue { display: flex; } .c18-cue span { display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px 2px 8px; background: #111; color: #fff; font-size: 12px; font-weight: 600; line-height: 18px; white-space: nowrap; }
.c18-line { position: absolute; top: 0; bottom: 0; left: var(--x); width: 0; z-index: 5; pointer-events: none; }
.c18-line::before { content: ""; position: absolute; top: 0; bottom: 0; left: -1.5px; width: 3px; background: #111; box-shadow: 0 0 0 1.5px #fff; }
.c18-knob { position: absolute; top: 50%; left: clamp(18px, var(--x), calc(100% - 18px)); transform: translate(-50%, -50%); width: 30px; height: 58px; border-radius: 15px; background: #111; color: #fff; border: 2px solid #fff;
  box-shadow: 0 0 0 1.5px #111, 0 8px 16px -4px rgba(0, 0, 0, .45); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px; z-index: 6; cursor: ew-resize; touch-action: none; }
.c18-knob span { display: flex; } .c18-knob i { width: 12px; height: 2px; background: #fff; box-shadow: 0 4px 0 #fff, 0 -4px 0 #fff; margin: 0; }
.c18-read { position: absolute; top: calc(50% + 42px); left: clamp(70px, var(--x), calc(100% - 70px)); transform: translateX(-50%); z-index: 6; padding: 3px 10px; background: #111; color: #fff; font-size: 12px; font-weight: 600; white-space: nowrap; opacity: 0; pointer-events: none; transition: opacity .15s; font-variant-numeric: tabular-nums; }
.c18-surface.is-read .c18-read { opacity: 1; }
.c18-knob:hover, .c18-surface.is-drag .c18-knob { transform: translate(-50%, -50%) scale(1.07); }
.c18-surface.is-snap .c18-lb { transition: clip-path .42s cubic-bezier(.3, .8, .2, 1); } .c18-surface.is-snap .c18-line, .c18-surface.is-snap .c18-knob { transition: left .42s cubic-bezier(.3, .8, .2, 1); }
.c18-flabel { flex: none; display: flex; align-items: center; gap: 14px; min-height: 42px; padding: 6px 18px; border-top: 1px solid var(--rf-line); background: #fafaf8; color: var(--rf-muted); font-size: 12.5px; line-height: 1.4; }
.c18-flabel b, .c18-flabel code { color: var(--rf-fg); } .c18-flabel code { font-size: 12px; } .c18-flabel .grow { flex: 1 1 200px; min-width: 0; }
.c18-flabel .rf-na { background: #fff; } .c18-nas { flex: none; display: flex; gap: 16px; padding: 1px 6px; margin: -1px -6px; border: 1px solid transparent; text-align: left; color: inherit; } .c18-nas:hover, .c18-nas.is-on { border-color: #111; background: #fff; } .c18-nam { white-space: nowrap; } .c18-nam small { font-size: 12px; color: var(--rf-muted); }
.c18-hatch { background: repeating-linear-gradient(135deg, #fff 0 6px, #e6e6e2 6px 7px); }
/* behaviour: each side's message sits at its own edge, so both read at the default split */
.c18-card { width: min(940px, 100%); margin: 4px auto 0; border: 1px solid #b4b4ae; background: #fff; border-radius: 8px; overflow: hidden; }
.c18-url em { margin-left: auto; font-style: normal; } .c18-fake { user-select: none; }
.c18-url { height: 30px; display: flex; align-items: center; gap: 8px; padding: 0 12px; background: #f0f0ed; border-bottom: 1px solid #d6d6d1; color: var(--rf-muted); font-size: 12px; }
.c18-chead { display: flex; align-items: center; gap: 22px; padding: 7px 18px; border-bottom: 1px solid #e1e1dd; color: var(--rf-muted); } .c18-brand { font: 400 17px var(--c18-serif); color: #111; margin-right: auto; }
.c18-facts { display: grid; grid-template-columns: repeat(3, 1fr); border-bottom: 1px solid #e1e1dd; } .c18-facts > div { padding: 9px 18px; border-right: 1px solid #e1e1dd; line-height: 1.35; } .c18-facts > div:last-child { border-right: 0; }
.c18-facts small { display: block; font-size: 12px; color: var(--rf-muted); }
/* both versions of the result box are drawn in each layer, the other one invisible, so the two layers always have the same box height */
.c18-ress { display: grid; margin: 10px 18px 12px; } .c18-ress > .c18-res { grid-area: 1 / 1; }
.c18-res { display: flex; gap: 18px; align-items: flex-start; padding: 14px 22px; min-height: 150px; border: 2px solid; border-radius: 6px; }
.c18-res.pr { flex-direction: row-reverse; text-align: right; } .c18-res > div:last-child { width: 42%; } .c18-res.is-twin { visibility: hidden; pointer-events: none; }
.c18-res.bad { border-color: var(--c18-red); background: #fdf1ef; } .c18-res.good { border-color: var(--c18-green); background: #ecf7f0; } .c18-res.none { border: 2px dashed #8d8e90; }
.c18-rico { flex: none; width: 46px; height: 46px; border-radius: 50%; display: grid; place-items: center; color: #fff; } .bad .c18-rico { background: var(--c18-red); } .good .c18-rico { background: var(--c18-green); } .none .c18-rico { background: #fff; color: #5a5b5e; border: 2px dashed #8d8e90; }
.c18-res h4 { font: 700 26px/1.15 var(--rf-font); margin-bottom: 5px; } .c18-res p { font-size: 14.5px; line-height: 1.45; text-wrap: balance; }
.c18-err { display: inline-block; margin: 2px 0; padding: 0 7px; background: #fff; border: 1px solid #e1b0a9; font-family: var(--rf-mono); font-size: 13px !important; }
.c18-fake { display: inline-block; margin-top: 10px; padding: 6px 15px; border-radius: 4px; font-weight: 600; font-size: 13px; } .bad .c18-fake { background: #d8d8d4; color: #6b6c6e; } .good .c18-fake { background: #111; color: #fff; }
.c18-res.none h4, .c18-res.none p { background: #fff; padding: 0 5px; }
/* code: a split diff whose gutter is the divider. The old side is anchored left, the new side starts at the divider. */
.c18-scroll.is-code { padding: 6px 0 26px; }
.c18-plate { position: relative; width: 100%; font: 12.5px/19px var(--rf-mono); }
.c18-hunk { border-top: 1px solid var(--rf-line); border-bottom: 1px solid var(--rf-line); margin-bottom: 14px; background: #fff; } .c18-hh { padding: 1px 16px; background: #f0f0ed; color: var(--rf-muted); font: 12px/20px var(--rf-mono); border-bottom: 1px solid var(--rf-line); white-space: nowrap; overflow: hidden; }
.c18-r { display: grid; grid-template-columns: 44px 18px minmax(0, 1fr); height: 19px; white-space: pre; margin-left: 10px; } .c18-lb .c18-r, .c18-lb .c18-unw { margin-left: calc(var(--x) + 8px); } .c18-r i { font-style: normal; color: #85868a; text-align: right; padding-right: 8px; user-select: none; }
.c18-r b { font-weight: 400; color: var(--rf-muted); } .c18-r code { font: inherit; overflow: hidden; text-overflow: ellipsis; } .c18-la .c18-r code { max-width: max(48px, calc(var(--xp, 9999px) - 86px)); }
.c18-r.k-del { background: var(--rf-del); } .c18-r.k-add { background: var(--rf-add); } .c18-r.k-gap { background: repeating-linear-gradient(135deg, #fff 0 5px, #e9e9e5 5px 6px); }
.c18-why { display: flex; align-items: center; gap: 10px; padding: 6px 16px; border-top: 1px dashed var(--rf-line); font: 12.5px/1.4 var(--rf-font); color: var(--rf-muted); background: #fafaf8; height: 36px; } .c18-why > span:first-child { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c18-why .rf-skill-mono { width: 22px; min-width: 22px; }
.c18-unw { height: 56px; margin: 0 0 14px 10px; border: 1px dashed #8d8e90; display: grid; place-items: center; font: 13px var(--rf-font); color: var(--rf-muted); }
.c18-onlbl { position: absolute; left: 70px; top: 90px; padding: 8px 16px; background: #fff; border: 1.5px solid #111; font: 600 14px var(--rf-font); z-index: 3; } .c18-lb .c18-onlbl { left: calc(var(--x) + 70px); }
.c18-empty { margin: 30px 0 0 32px; } .c18-lb .c18-empty { margin-left: calc(var(--x) + 32px); } .c18-emptyb { max-width: 340px; padding: 16px 20px; background: #fff; border: 1.5px dashed #8d8e90; } .c18-emptyb h4 { font: 400 20px var(--c18-serif); margin-bottom: 4px; } .c18-emptyb p { color: var(--rf-muted); font-size: 13px; }
/* checks: squares flip in place, text and pills sit at their own side. The summary is one screen tall; the named checks start on the next one */
.c18-cp { width: min(900px, 100%); margin: 0 auto; --ts: 34px; }
.c18-sum { min-height: calc(100cqh + 20px); display: grid; align-content: start; gap: 12px; }
.c18-big { display: flex; align-items: baseline; gap: 12px; height: 48px; } .c18-lb .c18-big { justify-content: flex-end; } .c18-big b { font: 400 46px/1 var(--c18-serif); } .c18-big b.na { font-size: 32px; font-style: italic; color: #5a5b5e; } .c18-big span { font-size: 14px; color: var(--rf-muted); }
.c18-sd { width: 46%; } .c18-sd.c18-rvw { width: 50%; } .c18-lb .c18-sd { margin-left: auto; } .c18-proof { height: 38px; font-size: 13.5px; line-height: 1.4; overflow: hidden; } .c18-proof b { margin-right: 6px; }
.c18-gl { display: flex; gap: 8px; align-items: baseline; margin: 0 0 6px; font-weight: 700; font-size: 13px; white-space: nowrap; } .c18-gl span { font-weight: 400; color: var(--rf-muted); }
.c18-tiles { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; } .c18-clw { width: fit-content; flex: none; } .c18-cl { display: grid; gap: 5px; grid-template-columns: repeat(var(--cols), var(--ts)); }
.c18-t { width: var(--ts); height: var(--ts); display: grid; place-items: center; border: 1.5px solid transparent; border-radius: 3px; color: #fff; font-size: 13px; line-height: 1; }
.c18-t.t-pass { border-color: var(--c18-green); color: var(--c18-green); } .c18-t.t-cpass { background: var(--c18-green); } .c18-t.t-fail { background: var(--c18-red); }
.c18-t.t-na { border: 1.5px dashed #85868a; color: #5a5b5e; } .c18-t.t-unrec, .c18-t.t-pend, .c18-t.t-notrun { border-color: #bdbdb7; background: repeating-linear-gradient(135deg, #fff 0 4px, #dcdcd7 4px 5px); }
.c18-small { --ts: 24px; --cols: 14; }
.c18-t.is-proof { outline: 2.5px solid #111; outline-offset: 2px; }
.c18-names { padding-top: 6px; }
.c18-kcs { display: grid; gap: 0; } .c18-kc { display: grid; grid-template-columns: 1fr 1fr; align-items: center; height: 26px; border-bottom: 1px solid #e4e4e0; font-size: 12.5px; } .c18-kn { display: flex; align-items: baseline; gap: 8px; min-width: 0; padding-right: 10px; justify-content: space-between; }
.c18-kn > span:first-child { display: flex; gap: 8px; align-items: baseline; min-width: 0; flex: 1; } .c18-kc code { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; } .c18-kc.is-proof code { font-weight: 700; } .c18-kc em { font-style: normal; font-size: 12px; padding: 0 5px; border: 1px solid #111; flex: none; }
.c18-kp { padding-left: 10px; }
.c18-pill { display: inline-block; padding: 0 7px; font-size: 12px; font-weight: 600; border: 1.5px solid; white-space: nowrap; } .c18-pill.p-pass { color: var(--c18-green); border-color: var(--c18-green); } .c18-pill.p-cpass { background: var(--c18-green); border-color: var(--c18-green); color: #fff; }
.c18-pill.p-fail { background: var(--c18-red); border-color: var(--c18-red); color: #fff; } .c18-pill.p-na, .c18-pill.p-pend, .c18-pill.p-notrun { border-style: dashed; border-color: #85868a; color: #4d4e51; font-weight: 500; background: #fff; }
.c18-rvs { display: grid; } .c18-rvs > .c18-rv { grid-area: 1 / 1; min-width: 0; } .c18-rvo { visibility: hidden; }
.c18-rv { padding: 8px 14px; border: 1.5px solid #111; font-size: 13px; line-height: 1.4; } .c18-rv b { display: block; } .c18-rv p { color: var(--rf-muted); }
.c18-rv.hatch { border: 1.5px dashed #85868a; background: repeating-linear-gradient(135deg, #fff 0 6px, #e6e6e2 6px 7px); } .c18-rv.hatch b, .c18-rv.hatch p { background: #fff; display: inline-block; padding: 0 4px; }
/* controls row */
.c18-ctl { flex: none; display: flex; align-items: center; gap: 18px; min-height: 36px; }
.c18-grp { display: inline-flex; align-items: center; } .c18-grp > .c18-lbl { margin-right: 10px; font-weight: 600; color: #111; }
.c18-seg { display: inline-flex; border: 1.5px solid #111; background: #fff; } .c18-seg > button { padding: 7px 13px; font-weight: 600; display: inline-flex; gap: 8px; align-items: baseline; border-right: 1px solid #111; white-space: nowrap; } .c18-seg > button:last-child { border-right: 0; }
.c18-seg > button:hover:not(.is-on) { background: #f0f0ed; } .c18-seg > button.is-on { background: #111; color: #fff; }
.c18-seg kbd { font: 600 12px var(--rf-mono); opacity: .6; } .c18-seg .is-pulse { animation: c18-pulse .9s ease-out 1; }
@keyframes c18-pulse { 0% { box-shadow: 0 0 0 0 rgba(196, 55, 42, .7); } 100% { box-shadow: 0 0 0 12px rgba(196, 55, 42, 0); } }
@media (prefers-reduced-motion: reduce) { .c18-seg .is-pulse { animation: none; } .c18-surface.is-snap .c18-lb, .c18-surface.is-snap .c18-line, .c18-surface.is-snap .c18-knob { transition: none; } }
.c18-hint { color: var(--rf-muted); font-size: 12.5px; white-space: nowrap; }
.c18-ask { margin-left: auto; white-space: nowrap; display: inline-flex; align-items: center; gap: 8px; width: 270px; min-width: 0; flex: 0 1 auto; padding: 6px 4px 6px 2px; border-bottom: 1.5px solid #111; color: var(--rf-muted); } .c18-ask:hover { color: #111; } .c18-ask b { margin-left: auto; color: var(--rf-muted); font-weight: 400; font-size: 12.5px; }
.c18-ask.is-on { color: #111; }
/* film strip */
.c18-film { flex: none; height: 66px; display: flex; align-items: stretch; background: #111; color: #f3f3f0; position: relative; padding: 0 28px; gap: 16px; }
.c18-film::before, .c18-film::after { content: ""; position: absolute; left: 0; right: 0; height: 5px; background: repeating-linear-gradient(90deg, #3b3b3b 0 9px, transparent 9px 19px); } .c18-film::before { top: 3px; } .c18-film::after { bottom: 3px; }
.c18-fl { flex: none; width: 372px; display: flex; flex-direction: column; justify-content: center; line-height: 1.3; min-width: 0; } .c18-fl b { font-size: 12px; color: #b4b4b0; font-weight: 500; }
.c18-nb { white-space: nowrap; } .c18-flt { display: block; font-size: 12.5px; line-height: 1.3; } .c18-flt time { font-weight: 700; font-variant-numeric: tabular-nums; margin-right: 6px; }
.c18-frs { flex: 1; min-width: 0; display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 6px; padding: 10px 0; }
.c18-fr { position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr); grid-template-rows: auto auto; align-content: center; align-items: center; column-gap: 9px; padding: 0 9px; background: #1f1f1f; min-width: 0; text-align: left; box-shadow: inset 0 -3px 0 var(--sc, #444); } .c18-fr:hover { background: #2b2b2b; }
.c18-fr.s-done { --sc: #3fb26e; } .c18-fr.s-current { --sc: #6ea8ff; background: #26303f; } .c18-fr.s-stopped { --sc: #ff7a68; background: #3a2220; } .c18-fr.s-pending, .c18-fr.s-notreached { --sc: #4a4a48; color: #b4b4b0; }
.c18-fr.is-sel { outline: 2px solid #fff; outline-offset: -2px; } .c18-film .c18-fr:focus-visible { outline: 2px solid #fff; outline-offset: 0; }
.c18-frn { grid-row: 1 / span 2; grid-column: 1; font: 400 22px/1 var(--c18-serif); width: 16px; text-align: center; } .c18-frb { display: contents; } .c18-frb b { grid-column: 2; grid-row: 1; align-self: end; font-size: 13px; line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c18-frb small { grid-column: 2; grid-row: 2; align-self: start; font-size: 12px; line-height: 1.25; color: #b4b4b0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c18-stepcard { position: absolute; z-index: 30; width: 350px; padding: 12px 14px; background: #fff; border: 1.5px solid #111; box-shadow: 0 14px 30px -8px rgba(0, 0, 0, .45); visibility: hidden; opacity: 0; transition: opacity .15s; }
.c18-stepcard.is-open { visibility: visible; opacity: 1; } .c18-stepcard h5 { font: 400 18px/1.2 var(--c18-serif); margin-bottom: 4px; } .c18-stepcard p { margin-top: 5px; line-height: 1.4; } .c18-stepcard .m { color: var(--rf-muted); }
.c18-stepcard .c18-x { position: absolute; right: 6px; top: 6px; }
/* decision bar */
.c18-dec { flex: none; min-height: 128px; background: #fff; border-top: 3px solid #111; padding: 10px 28px 12px; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 700px); gap: 8px 30px; align-items: start; }
.c18-dec.has-chk { grid-template-columns: minmax(0, 1fr) minmax(0, 760px); } .c18-dl { grid-column: 1; grid-row: 1; min-width: 0; display: grid; gap: 4px; } .c18-dh { display: flex; align-items: center; gap: 10px; min-width: 0; }
.c18-tag { flex: none; padding: 1px 9px; font-weight: 700; font-size: 12px; color: #fff; background: var(--c18-red); } .c18-tag.soon { background: #8f5600; } .c18-tag.done { background: var(--c18-green); }
.c18-due { color: var(--rf-muted); font-size: 12.5px; line-height: 1.3; margin-right: auto; min-width: 0; }
.c18-more { flex: none; font-size: 12.5px; font-weight: 600; padding: 2px 8px; border: 1.5px solid #111; display: inline-flex; gap: 5px; align-items: center; } .c18-more:hover, .c18-more[aria-expanded="true"] { background: #111; color: #fff; }
.c18-dq { font: 700 15.5px/1.28 var(--rf-font); }
.c18-dw { color: var(--rf-muted); font-size: 12.5px; line-height: 1.4; } .c18-dw .rf-linkbtn { color: #111; font-weight: 600; }
.c18-chk { grid-column: 1 / -1; grid-row: 2; display: flex; flex-wrap: wrap; gap: 5px 6px; } .c18-chk li { min-width: 0; } .c18-chk li > * { display: inline-flex; gap: 6px; align-items: baseline; max-width: 100%; padding: 2px 9px 2px 6px; border: 1px solid var(--rf-line); font-size: 12.5px; line-height: 1.35; background: #fafaf8; text-align: left; } .c18-chk .rf-ic { flex: none; align-self: center; color: var(--c18-green); }
.c18-chk button:hover { border-color: #111; background: #fff; } .c18-chk b { font-weight: 700; flex: none; } .c18-chk em { font-style: normal; color: #3d3e41; min-width: 0; }
.c18-chk .is-caveat { border-color: #8f5600; background: #fff8e8; } .c18-chk .is-caveat .rf-ic { color: #8f5600; } .c18-chk .is-caveat em { color: #4a3300; }
.c18-opts { grid-column: 2; grid-row: 1; padding-top: 6px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; } .c18-opt { position: relative; display: grid; gap: 2px; align-content: start; padding: 7px 11px 8px; border: 1.5px solid #111; background: #fff; }
.c18-opt:hover { background: #f0f0ed; } .c18-opt b { font-size: 14px; line-height: 1.25; } .c18-opt em { position: absolute; top: -9px; right: 8px; padding: 0 5px; background: #fff; font-style: normal; font-weight: 600; font-size: 12px; color: var(--c18-green); } .c18-opt small { font-size: 12px; line-height: 1.35; color: var(--rf-muted); }
.c18-opt.is-chosen { background: #111; color: #fff; } .c18-opt.is-chosen small { color: #dcdcd8; } .c18-opt.is-chosen em { background: #111; color: #8fe0ab; }
.c18-tray { position: absolute; right: 28px; z-index: 30; width: 540px; background: #fff; border: 1.5px solid #111; box-shadow: 0 14px 30px -8px rgba(0, 0, 0, .45); padding: 12px 14px; visibility: hidden; opacity: 0; transition: opacity .15s; }
.c18-tray.is-open { visibility: visible; opacity: 1; } .c18-tray h5 { font: 400 18px var(--c18-serif); margin-bottom: 4px; } .c18-tq { padding: 9px 0; border-top: 1px solid var(--rf-line); } .c18-tq p { margin: 2px 0 6px; } .c18-tq .m { color: var(--rf-muted); font-size: 12.5px; }
.c18-tq .c18-tb { display: flex; gap: 6px; flex-wrap: wrap; } .c18-tq .c18-tb button { padding: 4px 10px; border: 1.5px solid #111; font-weight: 600; font-size: 12.5px; } .c18-tq .c18-tb button:hover { background: #f0f0ed; } .c18-tq .c18-tb button.is-chosen { background: #111; color: #fff; }
.c18-napop { position: absolute; z-index: 30; left: 96px; width: 380px; background: #fff; border: 1.5px solid #111; box-shadow: 0 14px 30px -8px rgba(0, 0, 0, .45); padding: 12px 16px 12px; visibility: hidden; opacity: 0; transition: opacity .15s; }
.c18-napop.is-open { visibility: visible; opacity: 1; } .c18-napop h5 { font: 400 18px var(--c18-serif); margin-bottom: 2px; padding-right: 28px; } .c18-napop .m { color: var(--rf-muted); font-size: 12.5px; } .c18-napop .rf-metric { padding: 6px 0; border-top: 1px solid var(--rf-line); margin-top: 6px; font-size: 13px; } .c18-napop .rf-metric-why { font-size: 12.5px; } .c18-napop .rf-metric-l { color: #111; font-weight: 600; }
.c18-napop .c18-x { position: absolute; right: 8px; top: 8px; } .c18-napop .c18-simline { margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--rf-line); font-size: 12.5px; color: var(--rf-muted); } .c18-napop .c18-simline b { color: #111; }
/* drawers and chat */
.c18-drawer { position: absolute; left: 88px; top: 8px; bottom: 8px; width: 408px; z-index: 20; background: #fff; border: 1.5px solid #111; box-shadow: 0 20px 36px -12px rgba(0, 0, 0, .5); overflow: auto; padding: 16px 20px 20px; transform: translateX(-16px); opacity: 0; visibility: hidden; transition: transform .26s cubic-bezier(.3, .8, .2, 1), opacity .2s, visibility .26s; }
.c18-drawer.is-open { transform: none; opacity: 1; visibility: visible; } .c18-drawer h3 { font: 400 24px/1.15 var(--c18-serif); margin-bottom: 10px; padding-right: 30px; } .c18-drawer h4 { font-size: 13px; font-weight: 700; margin: 16px 0 5px; }
.c18-drawer p, .c18-drawer li { line-height: 1.45; } .c18-drawer ul { list-style: disc; padding-left: 18px; } .c18-drawer .m { color: var(--rf-muted); } .c18-x { position: absolute; right: 10px; top: 10px; width: 26px; height: 26px; display: grid; place-items: center; } .c18-x:hover { background: var(--rf-wash2); }
.c18-lead { font: 400 17px/1.4 var(--c18-serif); } .c18-nt { display: grid; grid-template-columns: 78px 1fr; gap: 8px; padding: 5px 0; border-top: 1px solid #e4e4e0; } .c18-nk { font-size: 12px; font-weight: 700; padding: 1px 6px; align-self: start; text-align: center; background: var(--rf-wash2); }
.c18-nk.fact { background: #dff2e5; color: #17582f; } .c18-nk.hypothesis { background: repeating-linear-gradient(135deg, #fff1cc 0 5px, #fbe7a8 5px 6px); color: #5e4300; } .c18-nk.rejected { background: #fbe2de; color: #7b2118; }
.c18-fl2 { display: flex; width: 100%; gap: 8px; align-items: baseline; padding: 4px 0; border-top: 1px solid #e4e4e0; text-align: left; } .c18-fl2 code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .c18-fl2 span { color: var(--rf-muted); font-size: 12.5px; } button.c18-fl2:hover { background: var(--rf-wash); }
.c18-mini { display: flex; gap: 3px; margin: 8px 0; } .c18-mini i { flex: 1; height: 8px; background: #d8d8d3; } .c18-mini i.done { background: var(--c18-green); } .c18-mini i.stopped { background: var(--c18-red); }
.c18-ml { font: 12.5px/19px var(--rf-mono); white-space: pre; padding: 0 8px; overflow: hidden; } .c18-ml.a { background: var(--rf-add); } .c18-ml.d { background: var(--rf-del); } .c18-evl { display: grid; grid-template-columns: 44px 1fr; gap: 8px; padding: 2px 0; font-size: 12.5px; } .c18-evl time { font-variant-numeric: tabular-nums; color: var(--rf-muted); }
.c18-chat { position: absolute; right: 28px; z-index: 30; width: 440px; background: #fff; border: 1.5px solid #111; box-shadow: 0 14px 30px -8px rgba(0, 0, 0, .45); display: none; flex-direction: column; max-height: 330px; } .c18-chat.is-open { display: flex; }
.c18-chat-h { display: flex; align-items: center; padding: 8px 10px 8px 14px; border-bottom: 1px solid var(--rf-line); } .c18-chat-h b { font: 400 17px var(--c18-serif); flex: 1; } .c18-chat-h .c18-x { position: static; }
.c18-chat-t { flex: 1; min-height: 0; overflow: auto; padding: 10px 14px; } .c18-chat .rf-chatform { padding: 8px 10px 10px; border-top: 1px solid var(--rf-line); }
.c18-chat .rf-msg.from-you p, .c18-chat .rf-sendbtn { background: #111; } .c18-chat .rf-msg p { border-radius: 0; font-size: 13px; }
@container rf (max-width: 1250px) {
  .c18-slw { display: none; } .c18-sln { display: inline; } .c18-m1 { gap: 14px; } .c18-m2 .rf-skill-name, .c18-lbl.opt, .c18-hint { display: none; } .c18-m2 .rf-skill:hover::after, .c18-m2 .rf-skill:focus-visible::after { display: block; } .c18-room { padding-right: 20px; } .c18-mast { padding: 0 20px; }
  .c18-film { padding: 0 20px; gap: 12px; } .c18-fl { width: 320px; } .c18-res > div:last-child { width: 40%; } .c18-fr { column-gap: 6px; padding: 0 7px; } .c18-frn { grid-row: 1; font-size: 16px; width: auto; } .c18-frb b { font-size: 12.5px; } .c18-frb small { grid-column: 1 / -1; }
  .c18-dec { padding: 8px 20px 10px; grid-template-columns: minmax(0, 1fr) minmax(0, 540px); gap: 6px 20px; } .c18-dec.has-chk { grid-template-columns: minmax(0, 1fr) minmax(0, 610px); } .c18-dq { font-size: 15px; } .c18-opts { gap: 6px; } .c18-opt { padding: 6px 8px 7px; } .c18-opt b { font-size: 13px; } .c18-chk li > * { font-size: 12px; padding: 2px 8px 2px 5px; } .c18-ask { width: auto; } .c18-mw { display: none; } .c18-ctl { gap: 12px; } .c18-seg > button { padding: 7px 10px; }
  .c18-cp { --ts: 30px; } .c18-small { --cols: 21; --ts: 17px; gap: 3px; } .c18-scroll { padding-left: 22px; padding-right: 22px; } .c18-cap { padding-left: 24px; padding-right: 24px; } .c18-ft { padding: 6px 6px; gap: 4px; } .c18-fbar { gap: 3px; padding-left: 10px; padding-right: 8px; } .c18-kcs { column-gap: 18px; } .c18-nam small { display: none; } .c18-cue { padding-right: 22px; }
}
@container rf (max-height: 800px) {
  .c18-m1 { height: 42px; } .c18-m2 { height: 36px; } .c18-film { height: 58px; } .c18-cap { padding-top: 6px; padding-bottom: 2px; } .c18-capt { font-size: 20px; }
  .c18-dec { min-height: 120px; padding-top: 8px; padding-bottom: 8px; } .c18-opt { min-height: 70px; } .c18-room { padding-top: 8px; padding-bottom: 6px; gap: 8px; }
  .c18-fbar { min-height: 36px; } .c18-flabel { min-height: 32px; padding-top: 3px; padding-bottom: 3px; }
  .c18-caps { margin-top: 1px; } .c18-scroll { padding-bottom: 10px; } .c18-scroll.is-code { padding-bottom: 10px; }
  .c18-big { height: 32px; } .c18-big b { font-size: 30px; } .c18-big b.na { font-size: 26px; } .c18-sum { gap: 6px; } .c18-proof { height: 35px; } .c18-rv { padding: 4px 12px; line-height: 1.35; } .c18-kc { height: 24px; } .c18-gl { margin-bottom: 3px; } .c18-scroll.is-checks { padding-top: 3px; }
  .c18-cp { --ts: 26px; } .c18-small { --ts: 17px; gap: 3px; } .c18-small .c18-t { font-size: 12px; } .c18-small .c18-t svg { width: 12px; height: 12px; } .c18-ctl { min-height: 34px; } .c18-seg > button { padding: 5px 10px; }
}
/* the traveller card shrinks by dropping chrome, never by scrolling: the sizes below follow the height of the scroll area itself */
@container c18s (max-height: 340px) { .c18-chead { display: none; } .c18-ress { margin: 10px 16px 12px; } .c18-res { min-height: 0; padding: 12px 20px; } .c18-res h4 { font-size: 25px; } .c18-res p { font-size: 14.5px; } .c18-fake { margin-top: 8px; } }
@container c18s (max-height: 300px) { .c18-url { display: none; } .c18-card { margin-top: 0; } .c18-facts > div { padding: 5px 16px; } .c18-ress { margin: 8px 14px 8px; } .c18-res { padding: 9px 16px; gap: 14px; } .c18-res h4 { font-size: 22px; margin-bottom: 3px; } .c18-res p { font-size: 13.5px; line-height: 1.4; } .c18-fake { margin-top: 5px; padding: 3px 12px; } .c18-rico { width: 38px; height: 38px; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var LENSES = [['behaviour', 'Behaviour', '1'], ['code', 'Code', '2'], ['checks', 'Checks', '3']];
    var LENS_NAME = { behaviour: 'Behaviour', code: 'Code', checks: 'Checks' };
    /* which lens each step produced, and what it contributed */
    var STEP_LENS = { 1: '', 2: 'code', 3: 'checks', 4: 'code', 5: 'checks', 6: 'checks', 7: 'behaviour' };
    var STEP_TEXT = {
      1: 'Reading only. Nothing is written, so there is nothing to compare.',
      2: 'The plan named the files. The Code lens marks the ones not written yet with dashed tabs.',
      3: 'The new failing test. It fails on main, which is the "before" half of the proof. See it in Checks.',
      4: 'The change itself. The Code lens sweeps from the old lines to the new ones.',
      5: 'The project checks, run on the candidate and set against main. See the Checks lens.',
      6: 'The independent review. Its verdict is in the Checks lens, under the dots.',
      7: 'The candidate branch is ready. The Behaviour lens shows what a traveller sees.'
    };
    var STATE_TXT = { done: 'Done', current: 'In progress', stopped: 'Stopped here', pending: 'Waiting', notreached: 'Not reached' };
    var lens = 'behaviour', f = 0.5, flipped = false, filePath = '', drawer = '', tray = false, chatOpen = false, stepSel = 0, pulse = '', reveal = '', naOpen = false, naFrom = 'rail';

    root.innerHTML =
      '<div class="c18-wall">' +
        '<header class="c18-mast"><div class="c18-m1"></div><div class="c18-m2"></div></header>' +
        '<div class="c18-main">' +
          '<nav class="c18-rail" aria-label="Drawers"></nav>' +
          '<section class="c18-room">' +
            '<div class="c18-frame" data-rf="evidence-view">' +
              '<div class="c18-fbar"></div>' +
              '<div class="c18-surface">' +
                '<div class="c18-layer c18-la"><div class="c18-cap"></div><div class="c18-scroll"></div></div>' +
                '<div class="c18-layer c18-lb"><div class="c18-cap"></div><div class="c18-scroll"></div></div>' +
                '<div class="c18-cue" aria-hidden="true"></div><div class="c18-line"></div>' +
                '<div class="c18-knob" role="slider" tabindex="0" aria-label="Comparison divider" aria-valuemin="0" aria-valuemax="100" data-fk="knob">' + '<span>' + icon('chevron-left', 12) + icon('chevron-right', 12) + '</span><i></i></div><div class="c18-read" aria-hidden="true"></div>' +
              '</div>' +
              '<div class="c18-flabel"></div>' +
            '</div>' +
            '<div class="c18-ctl"></div>' +
          '</section>' +
          '<aside class="c18-drawer" aria-label="Drawer"></aside>' +
        '</div>' +
        '<footer class="c18-film"></footer>' +
        '<div class="c18-dec" data-rf="decision"></div>' +
        '<div class="c18-stepcard" role="dialog" aria-label="Step"></div>' +
        '<div class="c18-tray" role="dialog" aria-label="More decisions"></div>' +
        '<div class="c18-napop" role="dialog" aria-label="Not available"></div>' +
        '<div class="c18-chat" role="dialog" aria-label="Ask about this change"><div class="c18-chat-h"><b>Ask about this change</b><button type="button" class="c18-x" data-c18-chatx aria-label="Close chat">' + icon('x', 14) + '</button></div><div class="c18-chat-t"></div>' + ui.chatForm('Ask about this change') + '</div>' +
      '</div>';

    var $ = function (s) { return root.querySelector(s); };
    var M1 = $('.c18-m1'), M2 = $('.c18-m2'), rail = $('.c18-rail'), frame = $('.c18-frame'), fbar = $('.c18-fbar'), surface = $('.c18-surface'), la = $('.c18-la'), lb = $('.c18-lb');
    var cueEl = $('.c18-cue'), readEl = $('.c18-read'), readTick = 0, knob = $('.c18-knob'), flabel = $('.c18-flabel'), ctl = $('.c18-ctl'), drawerEl = $('.c18-drawer'), film = $('.c18-film'), dec = $('.c18-dec'), stepcard = $('.c18-stepcard'), trayEl = $('.c18-tray'), naEl = $('.c18-napop'), chatEl = $('.c18-chat'), chatT = $('.c18-chat-t');
    var scA = la.querySelector('.c18-scroll'), scB = lb.querySelector('.c18-scroll');
    var clamp = function (n, a, b) { return Math.max(a, Math.min(b, n)); };

    /* ---------- the divider ---------- */
    function sides() { return flipped ? ['cand', 'main'] : ['main', 'cand']; }
    function applyX() {
      surface.style.setProperty('--x', (f * 100).toFixed(2) + '%');
      surface.style.setProperty('--xp', Math.round(f * surface.clientWidth) + 'px');
      var s = sides(), left = Math.round(f * 100), nm = { main: 'On main', cand: 'On the candidate' };
      knob.setAttribute('aria-valuenow', String(left));
      knob.setAttribute('aria-valuetext', left + ' percent ' + nm[s[0]] + ', ' + (100 - left) + ' percent ' + nm[s[1]]);
    }
    /* the snap buttons are updated in place: rebuilding the controls row would drop keyboard focus */
    function snapState() { var mf = flipped ? 1 - f : f; return { main: mf > 0.97, cand: mf < 0.03, split: Math.abs(f - 0.5) < 0.02 }; }
    function syncSnap() {
      var on = snapState(), bs = ctl.querySelectorAll('[data-c18-snap]');
      for (var i = 0; i < bs.length; i++) { var k = bs[i].getAttribute('data-c18-snap'); bs[i].classList.toggle('is-on', !!on[k]); bs[i].setAttribute('aria-pressed', String(!!on[k])); }
    }
    function showRead() {
      var s = sides(), L = Math.round(f * 100), nm = { main: 'main', cand: 'candidate' };
      readEl.textContent = L + '% ' + nm[s[0]] + '  |  ' + (100 - L) + '% ' + nm[s[1]];
      surface.classList.add('is-read'); var t = ++readTick;
      ctx.after(1100, function () { if (t === readTick && !surface.classList.contains('is-drag')) surface.classList.remove('is-read'); });
    }
    function setFromX(x) { var r = ctx.rectOf(surface); f = clamp((x - r.x) / r.w, 0, 1); applyX(); showRead(); syncSnap(); }
    function glide(to) {
      f = clamp(to, 0, 1); surface.classList.add('is-snap'); applyX(); showRead(); syncSnap();
      ctx.after(460, function () { surface.classList.remove('is-snap'); });
    }
    function snapTo(kind) { var mainLeft = !flipped; glide(kind === 'split' ? 0.5 : (kind === 'main' ? (mainLeft ? 1 : 0) : (mainLeft ? 0 : 1))); }
    function nudge(d) { f = clamp(f + d, 0, 1); applyX(); showRead(); syncSnap(); }
    ctx.drag(surface, {
      start: function (e, p0) {
        if (e.target.closest && e.target.closest('button,[data-act],input,a')) return false;
        if (p0.x > ctx.rectOf(surface).x + scA.clientWidth) return false;
        surface.classList.remove('is-snap'); surface.classList.add('is-drag'); setFromX(p0.x);
        if (!ctx.static) { try { knob.focus({ preventScroll: true }); } catch (er) { /* ignore */ } }
      },
      move: function (m) { setFromX(m.x); },
      end: function () { surface.classList.remove('is-drag'); showRead(); }
    });
    function syncScroll(a, b) { var lock = false; a.addEventListener('scroll', function () { if (lock) { lock = false; return; } if (b.scrollTop !== a.scrollTop) { lock = true; b.scrollTop = a.scrollTop; } }); }
    syncScroll(scA, scB); syncScroll(scB, scA);
    scA.addEventListener('scroll', function () { syncCue(); });
    if (typeof ResizeObserver !== 'undefined' && !ctx.static) { var ro = new ResizeObserver(function () { applyX(); syncCue(); }); ro.observe(surface); ctx.onDispose(function () { ro.disconnect(); }); }

    /* ---------- helpers ---------- */
    function fileList(v) {
      return v.diff.files.map(function (x) { return { path: x.path, status: x.status, written: true, file: x }; })
        .concat(v.diff.planned.map(function (p) { return { path: p.path, status: p.status, written: false }; }));
    }
    function skillMono(v, id, pos) {
      var s = v.skills.filter(function (x) { return x.id === id; })[0];
      return s ? '<button type="button" class="rf-skill is-applied sm" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '"' + (pos === 'l' ? ' tabindex="-1"' : '') + ' aria-label="' + esc(s.name) + '" title="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>' : '';
    }
    function rowsOf(lines) {
      var rows = [], i = 0;
      while (i < lines.length) {
        if (lines[i][0] === ' ') { rows.push([lines[i], lines[i]]); i++; continue; }
        var d = [], a = [];
        while (i < lines.length && lines[i][0] === '-') { d.push(lines[i]); i++; }
        while (i < lines.length && lines[i][0] === '+') { a.push(lines[i]); i++; }
        for (var j = 0; j < Math.max(d.length, a.length); j++) rows.push([d[j] || null, a[j] || null]);
      }
      return rows;
    }
    function candSub(v) {
      var r = v.run;
      /* the words that carry the honesty (where the run is, whether it is verified) come first; the branch name is the part an ellipsis may cut */
      if (r.status === 'accepted') return 'Accepted into main (simulated). Branch ' + r.branch + '.';
      return { running: 'Still being written, step ' + r.stepNo + ' of 7. Branch ' + r.branch + '.', interrupted: 'Stopped at step ' + r.stepNo + ' of 7, unverified. Branch ' + r.branch + '.', ready: 'Branch ' + r.branch + ' at ' + r.commit + '.' }[v.scenario];
    }
    function capHtml(kind, v) {
      var sub = kind === 'main' ? 'main at ' + v.project.baseCommit + '. ' + v.evidence.checks.base.passed + ' of ' + v.evidence.checks.base.total + ' checks pass.' : candSub(v);
      return '<div class="c18-capt">' + (kind === 'main' ? 'On main' : 'On the candidate') + '</div><div class="c18-caps" title="' + esc(sub) + '">' + esc(sub) + '</div>';
    }

    /* ---------- lens bodies (each is drawn twice, once per side, with identical geometry) ---------- */
    function resHtml(kind, v, pos, twin) {
      var b = v.evidence.behavior, cls = 'c18-res ' + (kind === 'main' ? 'bad' : (b.after ? 'good' : 'none c18-hatch')) + (pos === 'r' ? ' pr' : '') + (twin ? ' is-twin" aria-hidden="true' : ''), inner;
      if (kind === 'main') {
        inner = '<div class="c18-rico">' + icon('x', 24) + '</div><div><h4>' + esc(b.before.headline) + '</h4>' + b.before.lines.map(function (l, i) { return '<p' + (i === 1 ? ' class="c18-err"' : '') + '>' + esc(l) + '</p>'; }).join('') + '<span class="c18-fake" aria-hidden="true">Try again</span></div>';
      } else if (b.after) {
        inner = '<div class="c18-rico">' + icon('clock', 24) + '</div><div><h4>' + esc(b.after.headline) + '</h4>' + b.after.lines.map(function (l) { return '<p>' + esc(l) + '</p>'; }).join('') + '<span class="c18-fake" aria-hidden="true">View booking</span></div>';
      } else {
        var rest = String(b.afterNote || '').replace(/^Not recorded( yet)?\.\s*/i, '');
        inner = '<div class="c18-rico">' + icon('dashed', 24) + '</div><div><h4>' + (v.scenario === 'running' ? 'Not recorded yet' : 'Not recorded') + '</h4>' + (rest ? '<p>' + esc(rest) + '</p>' : '') + '<p class="c18-why-n">' +
          (v.scenario === 'running' ? 'This fills in once the candidate is exercised. The run is at step ' + v.run.stepNo + ' (' + esc(v.run.step.short) + ').' : 'The run stopped at step ' + v.run.stepNo + ' (' + esc(v.run.step.short) + ') before anything was exercised.') + '</p></div>';
      }
      return '<div class="' + cls + '">' + inner + '</div>';
    }
    function bodyBehaviour(kind, v, pos) {
      var other = kind === 'main' ? 'cand' : 'main', opos = pos === 'l' ? 'r' : 'l';
      return '<div class="c18-card"><div class="c18-url">' + icon('lock', 12) + ' tideline.example/rebook/TL-2291<em>Drawn sample in a simulation, buttons do nothing</em></div><div class="c18-chead"><span class="c18-brand">Tideline Ferry</span><span>My bookings</span><span>Help</span></div>' +
        '<div class="c18-facts"><div><small>Booking</small>TL-2291, party of 2</div><div><small>Your sailing</small>14:30, cancelled</div><div><small>Next sailing</small>15:45, 1 standard seat free</div></div>' +
        '<div class="c18-ress">' + resHtml(kind, v, pos, false) + resHtml(other, v, opos, true) + '</div></div>';
    }
    function hunkHtml(h, file, kind, v, pos) {
      var o = h.start, n = h.start, out = '<div class="c18-hunk"><div class="c18-hh">@@ line ' + h.start + ' · ' + esc(h.header) + '</div>';
      rowsOf(h.lines).forEach(function (r) {
        var a = r[0], b = r[1], on = a ? (file.status === 'A' ? '' : o++) : '', nn = b ? n++ : '';
        var it = kind === 'main' ? a : b, num = kind === 'main' ? on : nn;
        var k = !it ? 'gap' : (it[0] === '-' ? 'del' : (it[0] === '+' ? 'add' : 'ctx'));
        out += '<div class="c18-r k-' + k + '"><i>' + num + '</i><b>' + (it && it[0] === '-' ? '−' : (it && it[0] === '+' ? '+' : '')) + '</b><code' + (it && it[1].length > 30 ? ' title="' + esc(it[1]) + '"' : '') + '>' + (it ? esc(it[1]) : '') + '</code></div>';
      });
      return out + '<div class="c18-why"><span title="' + esc(h.why) + '">' + esc(h.why) + '</span>' + h.skills.map(function (id) { return skillMono(v, id, pos); }).join('') + '</div></div>';
    }
    function bodyCode(kind, v, pos) {
      var all = fileList(v), sel = all.filter(function (p) { return p.path === filePath; })[0] || all[0], main = kind === 'main';
      if (!sel.written) {
        return '<div class="c18-empty"><div class="c18-emptyb c18-hatch"><h4>' + (main ? (sel.status === 'A' ? 'Does not exist on main' : 'Unchanged on main') : 'Not written yet') + '</h4><p>' +
          (main ? (sel.status === 'A' ? 'This is a new file in the plan.' : 'The candidate has not touched it yet.') : 'The plan includes this file. The run has not reached it.') + '</p></div></div>';
      }
      var fl = sel.file, out = '<div class="c18-plate">';
      fl.hunks.forEach(function (h) { out += hunkHtml(h, fl, kind, v, pos); });
      if (!fl.complete) out += '<div class="c18-unw c18-hatch"><span>' + (main ? '' : 'The rest of this file is not written yet.') + '</span></div>';
      if (main && fl.status === 'A') out += '<div class="c18-onlbl">Does not exist on main</div>';
      return out + '</div>';
    }
    function bodyChecks(kind, v, pos) {
      var ev = v.evidence, tests = ev.tests, main = kind === 'main', base = v.project.baseChecks, total = ev.checks.candidate.total, nNew = total - base;
      var olds = tests.filter(function (t) { return !t.isNew; }), news = tests.filter(function (t) { return t.isNew; });
      var candState = v.scenario === 'ready' ? 'cpass' : (v.scenario === 'interrupted' ? 'notrun' : 'pend');
      function tile(t, isNew) {
        var st = main ? (!isNew ? 'pass' : (t ? t.base : 'unrec')) : candState;
        var label = t ? t.name : (isNew ? 'One of the new checks. Its name is not listed here.' : 'One of the ' + base + ' checks that already existed.');
        var say = { pass: 'passes', cpass: 'passes', fail: 'fails', na: 'cannot run, the code it tests does not exist', unrec: 'result not recorded', pend: 'not run yet', notrun: 'not run' }[st];
        var g = (st === 'pass' || st === 'cpass') ? icon('check', 14) : (st === 'fail' ? icon('x', 14) : (st === 'na' ? '–' : ''));
        return '<span class="c18-t t-' + st + (t && t.proof ? ' is-proof' : '') + '" title="' + esc(label + ': ' + say + (main && t && t.baseMessage ? '. ' + t.baseMessage : '')) + '">' + g + '</span>';
      }
      var oldT = '', newT = '', i;
      for (i = 0; i < base; i++) oldT += tile(olds[i] || null, false);
      for (i = 0; i < nNew; i++) newT += tile(news[i] || null, true);
      var big, proof;
      if (main) { big = '<b>' + ev.checks.base.passed + '</b><span>of ' + ev.checks.base.total + ' checks pass on main</span>'; proof = '<b>Proof of fix, before.</b>' + esc(ev.proof.before.detail); }
      else if (v.scenario === 'ready') { big = '<b>' + ev.checks.candidate.passed + '</b><span>of ' + ev.checks.candidate.total + ' checks pass on the candidate</span>'; proof = '<b>Proof of fix, after.</b>' + esc(ev.proof.after.detail) + '. ' + esc(ev.proof.statusLabel) + '.'; }
      else { var parts = ev.checks.candidate.label.split('. '); big = '<b class="na">' + esc(parts[0]) + '</b><span>' + esc(parts.slice(1).join('. ')) + '</span>'; proof = '<b>Proof of fix, after.</b>' + esc(ev.proof.after.detail) + ' Half recorded.'; }
      /* the pill is drawn in both layers and hidden in the one that does not own it, so the two line boxes match and nothing jags at the divider */
      var rows = tests.filter(function (t) { return t.isNew; }).map(function (t) {
        var st = main ? t.base : (t.candidate === 'pass' ? 'cpass' : (t.candidate === 'pending' ? 'pend' : 'notrun'));
        var lab = { pass: 'Pass', cpass: 'Pass', fail: 'Fail', na: 'Did not exist', pend: 'Not run yet', notrun: 'Not run' }[st];
        var pill = '<span class="c18-pill p-' + st + '">' + lab + '</span>', ghost = '<span class="c18-pill p-' + st + '" style="visibility:hidden" aria-hidden="true">' + lab + '</span>';
        return '<div class="c18-kc' + (t.proof ? ' is-proof' : '') + '"><div class="c18-kn"><span><code title="' + esc(t.name) + '">' + esc(t.name) + '</code>' + (t.proof ? '<em>proof</em>' : '') + '</span>' + (pos === 'l' ? pill : ghost) + '</div><div class="c18-kp">' + (pos === 'l' ? ghost : pill) + '</div></div>';
      }).join('');
      /* the review is drawn twice per layer (the other side's text is an invisible twin) so both layers are the same height whatever the text length */
      function rvBlock(k) {
        if (k === 'main') return '<div class="c18-rv"><b>Independent review</b><p>Reviews are only run on candidates, so main has none.</p></div>';
        if (ev.review.status === 'not_started') return '<div class="c18-rv hatch"><b>Independent review: Not started.</b> <p>' + (v.scenario === 'running' ? 'It starts at step 6, after the checks.' : 'The run stopped before step 6.') + '</p></div>';
        return '<div class="c18-rv"><b>Independent review by ' + esc(ev.review.reviewer) + ': ' + esc(ev.review.statusLabel) + '.</b><p>' + esc(ev.review.caveat) + '</p></div>';
      }
      var rv = '<div class="c18-rvs" data-c18-rv>' + rvBlock(kind) + rvBlock(main ? 'cand' : 'main').replace('<div class="c18-rv', '<div aria-hidden="true" class="c18-rvo c18-rv') + '</div>';
      return '<div class="c18-cp"><div class="c18-sum"><div><div class="c18-big">' + big + '</div><p class="c18-sd c18-proof">' + proof + '</p></div>' +
        '<div class="c18-tiles"><div class="c18-clw"><div class="c18-gl">New checks <span>' + nNew + ' written for this change</span></div><div class="c18-cl" style="--cols:' + nNew + '">' + newT + '</div></div>' +
        '<div class="c18-clw"><div class="c18-gl">Already existed <span>' + base + '</span></div><div class="c18-cl c18-small">' + oldT + '</div></div></div>' +
        '<div class="c18-sd c18-rvw">' + rv + '</div></div>' +
        '<div class="c18-names"><div class="c18-gl">The new checks we can name <span>' + news.length + ' of ' + nNew + '</span></div><div class="c18-kcs">' + rows + '</div></div></div>';
    }

    /* ---------- render: stage ---------- */
    function fbarHtml(v) {
      if (lens === 'code') {
        return fileList(v).map(function (p) {
          var nm = p.path.split('/').pop();
          return '<button type="button" class="c18-ft' + (p.path === filePath ? ' is-on' : '') + (p.written ? '' : ' is-plan') + '" data-c18-file="' + esc(p.path) + '" data-fk="ft-' + esc(nm) + '" title="' + esc(p.path + (p.written ? '' : ' (planned, not written yet)')) + '">' + esc(nm) +
            (p.written ? '<span class="c18-fa">+' + p.file.add + '</span><span class="c18-fd">−' + p.file.del + '</span>' : '<span class="c18-fp">planned</span>') + '</button>';
        }).join('') + '<span class="c18-fbar-r"><span class="c18-slw">The new code starts at the divider and slides with it</span><span class="c18-sln" title="The new code starts at the divider and slides with it">New code slides</span></span>';
      }
      if (lens === 'behaviour') return '<span class="c18-fbar-t">What a traveller sees</span><span class="c18-fbar-h">Same booking, same screen, two versions of the code. A drawn sample in a simulation, not a live page.</span>';
      return '<span class="c18-fbar-t">Every square is one check</span><span class="c18-fbar-r"><span>Outlined: result on main</span><span>Filled: result on the candidate</span><span>Hatched: not recorded or not run</span></span>';
    }
    function flabelHtml(v) {
      var e = v.evidence;
      if (lens === 'behaviour') return '<span class="grow"><b>The scenario.</b> ' + esc(e.behavior.request) + '</span>';
      if (lens === 'code') {
        var all = fileList(v), sel = all.filter(function (p) { return p.path === filePath; })[0] || all[0];
        return '<span class="grow"><code>' + esc(sel.path) + '</code>. ' + esc(v.diff.note) + (v.scenario === 'ready' ? '' : ' ' + esc(e.verdict.text)) + '</span><span>' + esc(ctx.fmt.signed(v.diff.totals.add, v.diff.totals.del)) + ' in ' + v.diff.totals.files + ' files</span>';
      }
      var NA_WHY = { tokens: 'runner does not report it', cost: 'needs token use', coverage: 'no coverage tool' };
      var na = v.metrics.filter(function (m) { return !m.available && m.key !== 'checkTime'; }).map(function (m) { return '<span class="c18-nam">' + esc(m.label) + ' ' + ui.metricValue(m) + ' <small>' + esc(NA_WHY[m.key] || m.reason) + '</small></span>'; }).join('');
      return '<span class="grow"><b>' + esc(e.verdict.text) + '</b> ' + esc(e.safety.label) + '.</span><button type="button" class="c18-nas' + (naOpen && naFrom === 'flabel' ? ' is-on' : '') + '" data-c18-na data-fk="nas" aria-expanded="' + (naOpen && naFrom === 'flabel') + '" title="Not available, and why: tokens (the runner does not report them), cost (needs token use), test coverage (no coverage tool is configured). Click for details.">' + na + '</button>';
    }
    function renderFrame(v) {
      var s = sides();
      var all = fileList(v); if (!all.some(function (p) { return p.path === filePath; })) filePath = all[0].path;
      fbar.innerHTML = fbarHtml(v);
      flabel.innerHTML = flabelHtml(v);
      var body = lens === 'behaviour' ? bodyBehaviour : (lens === 'code' ? bodyCode : bodyChecks);
      [[la, s[0], scA, 'l'], [lb, s[1], scB, 'r']].forEach(function (x) {
        x[0].setAttribute('data-kind', x[1]);
        x[0].querySelector('.c18-cap').innerHTML = capHtml(x[1], v);
        x[2].classList.toggle('is-code', lens === 'code'); x[2].classList.toggle('is-beh', lens === 'behaviour'); x[2].classList.toggle('is-checks', lens === 'checks');
        x[2].innerHTML = body(x[1], v, x[3]);
      });
      applyX(); syncCue();
    }
    /* a quiet cue when the lens has more below the fold: the layers are cut at the frame edge, so say so */
    var CUE_TXT = { behaviour: '', code: 'More code below', checks: 'Scroll for the named checks' };
    function syncCue() {
      var more = scA.scrollHeight - scA.clientHeight - scA.scrollTop > 4, scrollable = scA.scrollHeight - scA.clientHeight > 4;
      surface.classList.toggle('has-more', more); surface.classList.toggle('is-codelens', lens === 'code');
      if (scrollable) { scA.setAttribute('tabindex', '0'); scA.setAttribute('role', 'region'); scA.setAttribute('aria-label', 'Comparison, scrollable'); } else { scA.removeAttribute('tabindex'); scA.removeAttribute('role'); scA.removeAttribute('aria-label'); }
      if (more) cueEl.innerHTML = '<span>' + (CUE_TXT[lens] || 'More below') + ' ' + icon('chevron-down', 12) + '</span>';
    }
    function resetScroll() { scA.scrollTop = 0; scB.scrollTop = 0; }
    /* arriving from the review chip or step 6: scroll both layers together until the independent review is on screen */
    function showReview() {
      var el = scA.querySelector('[data-c18-rv]'); if (!el) return;
      var vis = ctx.rectOf(scA), r = ctx.rectOf(el), top = r.y - vis.y + scA.scrollTop;
      if (r.y >= vis.y && r.y + r.h <= vis.y + vis.h) return;
      var to = clamp(top - 12, 0, Math.max(0, scA.scrollHeight - scA.clientHeight));
      scA.scrollTop = to; scB.scrollTop = to;
    }

    /* ---------- render: header, controls, film, decision, drawers ---------- */
    function renderMast(v) {
      var r = v.run, m = v.models, lblClock = v.scenario === 'running' ? 'elapsed' : (v.scenario === 'interrupted' ? 'stopped at' : 'total');
      M1.innerHTML = '<div class="c18-proj"><b>' + esc(v.project.name) + '</b><span class="c18-base">main <code>' + esc(v.project.baseCommit) + '</code></span></div>' +
        '<div class="c18-runt"><b>Run ' + esc(r.num) + '</b><span>' + esc(r.title) + '</span></div>' + ui.statusChip(v) +
        '<span class="c18-stepx" data-rf="step">Step ' + r.stepNo + ' of 7: ' + esc(r.step.short) + (v.scenario === 'interrupted' ? ' (stopped)' : '') + '</span>' +
        '<span class="c18-clk"><small>' + lblClock + '</small><b data-rf="elapsed">' + esc(r.elapsedText) + '</b></span>';
      function chip(s) {
        var tip = s.name + (s.applied ? ' (applied)' : ' (available)');
        return '<button type="button" class="rf-skill ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-label="' + esc(tip) + '" data-tip="' + esc(tip) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span><span class="rf-skill-name">' + esc(s.name) + '</span></button>';
      }
      var nAvail = v.skills.filter(function (s) { return !s.applied; }).length;
      /* when the model picked for the next run differs, row 2 gets a longer label: applied chips drop to initials (names stay on hover and focus) so no chip is pushed off the edge */
      M2.classList.toggle('is-tight', !!m.changed);
      M2.innerHTML = ui.modelChip(v) + (m.changed ? '<span class="c18-next">Next run: ' + esc(m.next.name) + '</span>' : '') + '<span class="c18-rev"><span class="c18-lbl">reviewed by </span><b>' + esc(m.reviewer.name) + '</b></span><span class="c18-sep"></span>' +
        '<span class="c18-lbl">Skills applied</span>' + v.skills.filter(function (s) { return s.applied; }).map(chip).join('') + '<span class="c18-sep"></span><span class="c18-lbl" title="Skills you can add to the next run. Hover or focus a chip for its name.">' + nAvail + ' available</span>' + v.skills.filter(function (s) { return !s.applied; }).map(chip).join('');
      function dtab(name, l1, l2, ic, key, full) {
        return '<button type="button" class="c18-tab' + (drawer === name ? ' is-on' : '') + '" data-c18-drawer="' + name + '" data-fk="tab-' + name + '" aria-expanded="' + (drawer === name) + '" aria-label="' + esc(full) + '" title="' + esc(full + ' (key ' + key + ')') + '"><span class="c18-tabt">' + icon(ic, 15) + '<kbd>' + key + '</kbd></span><span>' + esc(l1) + '</span><span>' + esc(l2) + '</span></button>';
      }
      var sim = String((ctx.copy || RF.copy).sim).split(/\.\s+/);
      rail.innerHTML = dtab('brief', 'Project', 'brief', 'project', 'b', 'Project brief') + dtab('older', 'Older', 'run ' + v.older.num, 'history', 'r', 'Older run ' + v.older.num) +
        '<button type="button" class="c18-tab is-na' + (naOpen && naFrom === 'rail' ? ' is-on' : '') + '" data-c18-na data-fk="tab-na" aria-expanded="' + (naOpen && naFrom === 'rail') + '" title="Tokens, cost and test coverage are not available. Click for the reasons."><span class="c18-tabt">' + icon('info', 15) + '</span><span>Not</span><span>available</span></button>' +
        '<div class="c18-plq" role="note"><b>' + esc(sim[0]) + '</b>' + esc(sim.slice(1).join('. ')) + '</div>';
    }
    function renderCtl(v) {
      var nMsg = v.chat.messages.length, on = snapState();
      ctl.innerHTML = '<div class="c18-grp"><span class="c18-lbl">Compare</span><div class="c18-seg" role="tablist" aria-label="Lens">' + LENSES.map(function (l) {
        return '<button type="button" role="tab" class="' + (lens === l[0] ? 'is-on' : '') + (pulse === l[0] ? ' is-pulse' : '') + '" data-rf-open="evidence" data-c18-lens="' + l[0] + '" data-fk="lt-' + l[0] + '" aria-selected="' + (lens === l[0]) + '">' + l[1] + '<kbd>' + l[2] + '</kbd></button>'; }).join('') + '</div></div>' +
        '<div class="c18-grp"><div class="c18-seg" role="group" aria-label="Divider position">' + [['main', 'On main', 'm'], ['split', 'Split', 's'], ['cand', 'On candidate', 'c']].map(function (b) {
          return '<button type="button" class="' + (on[b[0]] ? 'is-on' : '') + '" data-c18-snap="' + b[0] + '" data-fk="sn-' + b[0] + '" aria-pressed="' + on[b[0]] + '">' + b[1] + '<kbd>' + b[2] + '</kbd></button>'; }).join('') + '</div></div>' +
        '<div class="c18-grp"><div class="c18-seg"><button type="button" data-c18-flip data-fk="flip" aria-pressed="' + flipped + '" title="Swap which side main is on">' + icon('refresh', 13) + ' Flip sides<kbd>f</kbd></button></div></div>' +
        '<span class="c18-hint">Drag the divider, or press ← →</span>' +
        '<button type="button" class="c18-ask' + (chatOpen ? ' is-on' : '') + '" data-c18-chat data-fk="ask" title="' + nMsg + (nMsg === 1 ? ' message' : ' messages') + '" aria-expanded="' + chatOpen + '">' + icon('chat', 15) + 'Ask about this change<b>' + nMsg + '<span class="c18-mw">' + (nMsg === 1 ? ' message' : ' messages') + '</span></b></button>';
    }
    /* a few words per step for the strip: how it ended, not the long note (that stays in the tooltip and the step card) */
    function stepResult(s, v) {
      var ev = v.evidence, nFiles = v.diff.files.length + v.diff.planned.length;
      if (s.state === 'pending') return s.n === 7 ? 'not reached' : 'waiting';
      if (s.state === 'notreached') return 'not reached';
      if (s.id === 'read') return 'done';
      if (s.id === 'plan') return nFiles + ' files';
      if (s.id === 'test') return 'fails on main';
      if (s.id === 'implement') return s.state === 'current' ? v.diff.files.length + ' of ' + nFiles + ' files' : v.diff.totals.files + ' written';
      if (s.id === 'checks') return s.state === 'stopped' ? 'no result' : ev.checks.candidate.passed + '/' + ev.checks.candidate.total + ' pass';
      if (s.id === 'review') return ev.review.status === 'pass_caveat' ? 'one caveat' : (ev.review.status === 'pass' ? 'passed' : s.state);
      if (s.id === 'candidate') return 'ready';
      return STATE_TXT[s.state].toLowerCase();
    }
    function renderFilm(v) {
      var r = v.run;
      film.innerHTML = '<div class="c18-fl"><b>Last recorded</b><span class="c18-flt" title="' + esc(r.lastRecorded.text) + '"><time>' + esc(r.lastRecorded.at) + '</time>' + esc(r.lastRecorded.text).replace(/(\S*\/\S*)/g, '<span class="c18-nb">$1</span>') + '</span></div><div class="c18-frs">' + v.steps.map(function (s) {
        return '<button type="button" class="c18-fr s-' + s.state + (stepSel === s.n ? ' is-sel' : '') + '" data-c18-step="' + s.n + '" data-fk="fr' + s.n + '" aria-pressed="' + (stepSel === s.n) + '" title="' + esc('Step ' + s.n + ': ' + s.label + '. ' + s.note) + '"><span class="c18-frn">' + s.n + '</span><span class="c18-frb"><b>' + esc(s.short) + '</b><small>' + esc(stepResult(s, v)) + '</small></span></button>'; }).join('') + '</div>';
    }
    function renderStepCard(v) {
      if (!stepSel) { stepcard.classList.remove('is-open'); return; }
      var s = v.steps[stepSel - 1], btn = film.querySelector('[data-c18-step="' + stepSel + '"]'), sz = ctx.size(), rc = ctx.rectOf(btn), lz = STEP_LENS[stepSel];
      stepcard.innerHTML = '<button type="button" class="c18-x" data-c18-stepx aria-label="Close">' + icon('x', 14) + '</button><h5>Step ' + s.n + ' of 7: ' + esc(s.label) + '</h5><p><b>' + STATE_TXT[s.state] + '.</b> ' + esc(s.note) + '</p><p class="m">' + esc(STEP_TEXT[s.n]) + '</p>' +
        '<p>' + (lz ? 'Shown in the <b>' + LENS_NAME[lz] + '</b> lens.' : 'No lens: nothing to compare yet.') + '</p>';
      stepcard.style.left = clamp(rc.x, 8, sz.w - 350 - 8) + 'px'; stepcard.style.bottom = (sz.h - rc.y + 8) + 'px'; stepcard.classList.add('is-open');
    }
    var CHK_LENS = { 'Checks': 'checks', 'Proof of fix': 'checks', 'Independent review': 'checks', 'Scope': 'code' };
    function renderDec(v) {
      var d = v.decision, others = v.decisions.slice(1).filter(function (x) { return x.pending; });
      var tag = d.answered ? '<span class="c18-tag done">Answered</span>' : '<span class="c18-tag ' + d.priority + '">' + (d.priority === 'now' ? 'Needs you now' : 'Needs you soon') + '</span>';
      var rvCav = v.evidence.review.status === 'pass_caveat';
      var chk = d.checklist ? '<ul class="c18-chk" data-rf="checklist">' + d.checklist.map(function (c) {
        var cav = rvCav && c.label === 'Independent review' && c.ok, lz = CHK_LENS[c.label], cls = cav ? ' class="is-caveat"' : '';
        var inner = icon(cav ? 'alert' : (c.ok ? 'check' : 'x'), 13) + '<b>' + esc(c.label) + '</b><em>' + esc(c.detail) + '</em>';
        return '<li>' + (lz ? '<button type="button"' + cls + ' data-c18-lens="' + lz + '"' + (c.label === 'Independent review' ? ' data-c18-reveal="review"' : '') + ' data-fk="ck-' + esc(c.label) + '" title="' + esc('Show it in the ' + LENS_NAME[lz] + ' lens') + '">' + inner + '</button>' : '<span' + cls + '>' + inner + '</span>') + '</li>'; }).join('') + '</ul>' : '';
      var why = d.answered ? '<p class="c18-dw" data-rf="answered">' + esc(d.answeredOption.consequence) + '</p>' : (d.checklist ? '' : '<p class="c18-dw">' + esc(d.why) + '</p>');
      dec.classList.toggle('is-ans', !!d.answered); dec.classList.toggle('has-chk', !!d.checklist);
      dec.innerHTML = '<div class="c18-dl"><div class="c18-dh">' + tag + '<span class="c18-due">' + (d.blocking ? 'Blocking: ' : 'Not blocking: ') + esc(d.due) + '</span>' +
        (d.answered ? '<button type="button" class="c18-more c18-undo" data-act="unanswer" data-decision="' + esc(d.id) + '" data-fk="undo">Undo answer</button>' : '') + (others.length ? '<button type="button" class="c18-more c18-mo" data-c18-tray data-fk="more" aria-expanded="' + tray + '">' + others.length + ' more waiting' + icon(tray ? 'chevron-down' : 'chevron-up', 13) + '</button>' : '') + '</div>' +
        '<p class="c18-dq">' + esc(d.question) + '</p>' + why + '</div>' +
        '<div class="c18-opts" role="group" aria-label="Options">' + d.options.map(function (o) {
          var ch = d.answered === o.id;
          return '<button type="button" class="c18-opt' + (ch ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" data-fk="opt-' + esc(o.id) + '" aria-pressed="' + ch + '">' + (o.recommended ? '<em>recommended</em>' : '') + '<b>' + esc(o.label) + '</b><small>' + esc(o.hint) + '</small></button>'; }).join('') + '</div>' + chk;
    }
    function renderTray(v) {
      var others = v.decisions.slice(1), decH = dec.offsetHeight;
      trayEl.innerHTML = '<h5>Also waiting for you</h5>' + others.map(function (q) {
        return '<div class="c18-tq"><b>' + esc(q.question) + '</b><p class="m">' + esc(q.why) + '</p>' + (q.answered ? '<p>' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></p>' :
          '<div class="c18-tb">' + q.options.map(function (o) { return '<button type="button" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>'; }).join('');
      trayEl.style.bottom = (decH + 8 + film.offsetHeight) + 'px'; trayEl.classList.toggle('is-open', tray);
    }
    /* tokens, cost and coverage: reachable from every lens, each with its own reason, never a number */
    function renderNa(v) {
      var btn = (naFrom === 'flabel' ? flabel : rail).querySelector('[data-c18-na]'), sz = ctx.size(), rc = btn ? ctx.rectOf(btn) : null, sim = String((ctx.copy || RF.copy).sim).split(/\.\s+/);
      naEl.innerHTML = '<button type="button" class="c18-x" data-c18-nax aria-label="Close">' + icon('x', 14) + '</button><h5>Not available</h5><p class="m">Shown as not available, never as zero.</p>' +
        ui.metrics(v, ['tokens', 'cost', 'coverage']) + '<p class="c18-simline"><b>' + esc(sim[0]) + '.</b> ' + esc(sim.slice(1).join('. ')) + '</p>';
      if (rc && naFrom === 'flabel') { naEl.style.left = clamp(rc.x + rc.w - 380, 8, sz.w - 388) + 'px'; naEl.style.bottom = (sz.h - rc.y + 8) + 'px'; }
      else if (rc) { naEl.style.left = (rc.x + rc.w + 8) + 'px'; naEl.style.bottom = Math.max(8, sz.h - rc.y - rc.h) + 'px'; }
      naEl.classList.toggle('is-open', naOpen);
    }
    function renderChat(v) {
      chatT.innerHTML = ui.chatThread(v, { last: 4 }); chatEl.classList.toggle('is-open', chatOpen); chatEl.style.bottom = (dec.offsetHeight + film.offsetHeight + 54) + 'px';
      chatT.scrollTop = chatT.scrollHeight;
    }
    function renderDrawer(v) {
      drawerEl.classList.toggle('is-open', !!drawer);
      if (!drawer) return;
      var x = '<button type="button" class="c18-x" data-c18-drawer="' + drawer + '" aria-label="Close drawer">' + icon('x', 14) + '</button>', b = v.brief, out;
      if (drawer === 'brief') {
        var KIND = { fact: 'Fact', hypothesis: 'Hypothesis', rejected: 'Rejected', preference: 'Preference', issue: 'Known issue' };
        out = x + '<h3>' + esc(v.project.name) + '</h3><p class="m">' + esc(v.project.tagline) + '. Base: main at ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass.</p>' +
          '<h4>The request</h4><p class="c18-lead">' + esc(b.request) + '</p><h4>Constraints</h4><ul>' + b.constraints.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' +
          '<h4>Done when</h4><ul>' + b.done.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' +
          '<h4>Files this run touches</h4>' + v.files.filter(function (fl) { return fl.status && fl.status !== 'older'; }).map(function (fl) {
            var info = fl.status === 'planned' ? 'planned' : (fl.status === 'A' ? 'new +' + fl.add : '+' + fl.add + ' −' + fl.del);
            return '<button type="button" class="c18-fl2" data-c18-file="' + esc(fl.path) + '" title="Open in the Code lens"><code>' + esc(fl.path) + '</code><span>' + info + '</span></button>'; }).join('') +
          '<h4>Notes, facts apart from guesses</h4>' + v.notes.map(function (n) { return '<div class="c18-nt"><span class="c18-nk ' + n.kind + '">' + KIND[n.kind] + '</span><div>' + esc(n.text) + '<div class="m">' + esc(n.source) + '</div></div></div>'; }).join('');
      } else {
        var o = v.older, q41 = v.decisions.filter(function (d) { return d.id === 'resume-41'; })[0];
        out = x + '<h3>Run ' + esc(o.num) + ': ' + esc(o.title) + '</h3><p><b>' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + '</b> at step ' + o.stepNo + ' of 7. ' + esc(o.elapsedText) + ' elapsed. Written by ' + esc(o.model.name) + '.</p>' +
          '<div class="c18-mini" aria-hidden="true">' + o.steps.map(function (s) { return '<i class="' + (s.state === 'done' ? 'done' : (s.state === 'stopped' ? 'stopped' : '')) + '"></i>'; }).join('') + '</div>' +
          '<p class="m">' + esc(o.cause) + '</p><h4>Last recorded</h4><p>' + esc(o.lastRecorded) + '</p><h4>Recorded events</h4>' + o.events.map(function (e) { return '<div class="c18-evl"><time>' + ctx.fmt.clock(e.t * 1000) + '</time><span>' + esc(e.text) + '</span></div>'; }).join('') +
          '<h4>Half a change to ' + esc(o.diff.path) + '</h4>' + o.diff.lines.map(function (l) { return '<div class="c18-ml ' + (l[0] === '+' ? 'a' : (l[0] === '-' ? 'd' : '')) + '">' + esc(l[0] === ' ' ? '  ' : l[0] + ' ') + esc(l[1]) + '</div>'; }).join('') +
          '<h4>Evidence</h4><p>' + esc(o.evidence) + '</p>' + (q41 ? '<h4>What to do with it</h4>' + (q41.answered ? '<p>' + esc(q41.answeredOption.consequence) + '</p>' : '<p>It is one of your waiting decisions. <button type="button" class="rf-linkbtn" data-c18-tray data-fk="more2">Open the list</button></p>') : '');
      }
      var st = drawerEl.scrollTop; drawerEl.innerHTML = out; drawerEl.scrollTop = st;
    }

    /* ---------- one render, focus kept ---------- */
    function render(v) {
      var sr = root.getRootNode(), a = sr.activeElement, k = a && a.getAttribute ? a.getAttribute('data-fk') : null;
      renderMast(v); renderFrame(v); renderCtl(v); renderFilm(v); renderDec(v); renderDrawer(v); renderTray(v); renderNa(v); renderChat(v); renderStepCard(v);
      if (reveal) { var want = reveal; reveal = ''; if (want === 'review' && lens === 'checks') showReview(); }
      if (ctx.static) return;
      var n = k ? root.querySelector('[data-fk="' + k + '"]') : null;
      if (n && sr.activeElement !== n) { try { n.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
      else if (!k && a && !a.isConnected) ctx.focus();
    }
    function refresh() { render(ctx.view()); }
    function setLens(l, fromStep) {
      if (lens !== l) { lens = l; resetScroll(); }
      drawer = ''; naOpen = false; if (!fromStep) { pulse = ''; }
      refresh();
    }
    function closeOverlays() {
      var any = !!(drawer || tray || chatOpen || stepSel || naOpen);
      drawer = ''; tray = false; chatOpen = false; stepSel = 0; naOpen = false; if (any) refresh();
      return any;
    }

    /* ---------- events ---------- */
    root.addEventListener('click', function (e) {
      var ans = e.target.closest ? e.target.closest('[data-act="answer"]') : null;
      if (ans) {
        /* the decision bar already says what the answer does; a toast would cover it, so the kernel's toast is skipped (errors still show) */
        e.preventDefault();
        var rr = (ctx.store || RF.store).answer(ans.getAttribute('data-decision'), ans.getAttribute('data-option'));
        if (rr && !rr.ok) ctx.toast(rr.reason, 'warn');
        return;
      }
      var t = e.target.closest ? e.target.closest('[data-c18-lens],[data-c18-snap],[data-c18-flip],[data-c18-file],[data-c18-step],[data-c18-stepx],[data-c18-drawer],[data-c18-tray],[data-c18-chat],[data-c18-chatx],[data-c18-na],[data-c18-nax]') : null;
      if (!t) return;
      var wasNa = naOpen; naOpen = false;
      if (t.hasAttribute('data-c18-lens')) { tray = false; stepSel = 0; if (t.getAttribute('data-c18-reveal') === 'review') reveal = 'review'; setLens(t.getAttribute('data-c18-lens')); }
      else if (t.hasAttribute('data-c18-snap')) snapTo(t.getAttribute('data-c18-snap'));
      else if (t.hasAttribute('data-c18-flip')) { flipped = !flipped; f = 1 - f; refresh(); }
      else if (t.hasAttribute('data-c18-file')) { filePath = t.getAttribute('data-c18-file'); lens = 'code'; drawer = ''; resetScroll(); refresh(); }
      else if (t.hasAttribute('data-c18-step')) {
        var n = parseInt(t.getAttribute('data-c18-step'), 10);
        if (stepSel === n) stepSel = 0;
        else { stepSel = n; tray = false; chatOpen = false; var lz = STEP_LENS[n]; if (n === 6) reveal = 'review'; if (lz) { if (lens !== lz) resetScroll(); lens = lz; pulse = lz; drawer = ''; ctx.after(1000, function () { if (pulse) { pulse = ''; var ps = ctl.querySelectorAll('.is-pulse'); for (var q = 0; q < ps.length; q++) ps[q].classList.remove('is-pulse'); } }); } }
        refresh();
      }
      else if (t.hasAttribute('data-c18-stepx')) { stepSel = 0; refresh(); }
      else if (t.hasAttribute('data-c18-drawer')) { var dname = t.getAttribute('data-c18-drawer'); drawer = drawer === dname ? '' : dname; stepSel = 0; tray = false; refresh(); }
      else if (t.hasAttribute('data-c18-tray')) { tray = !tray; stepSel = 0; if (tray) chatOpen = false; refresh(); }
      else if (t.hasAttribute('data-c18-chat')) { chatOpen = !chatOpen; if (chatOpen) { tray = false; stepSel = 0; } refresh(); if (chatOpen && !ctx.static) { var inp = chatEl.querySelector('input'); if (inp) inp.focus({ preventScroll: true }); } }
      else if (t.hasAttribute('data-c18-chatx')) { chatOpen = false; refresh(); }
      else if (t.hasAttribute('data-c18-na')) { var nf = t.classList.contains('c18-nas') ? 'flabel' : 'rail'; naOpen = !(wasNa && naFrom === nf); naFrom = nf; if (naOpen) { drawer = ''; tray = false; chatOpen = false; stepSel = 0; } refresh(); }
      else if (t.hasAttribute('data-c18-nax')) { refresh(); }
    });
    root.addEventListener('pointerdown', function (e) {
      var inside = function (sel) { return e.target.closest && e.target.closest(sel); };
      if (tray && !inside('.c18-tray') && !inside('[data-c18-tray]') && !inside('.rf-pop')) { tray = false; trayEl.classList.remove('is-open'); var mo = dec.querySelector('.c18-mo'); if (mo) { mo.setAttribute('aria-expanded', 'false'); mo.innerHTML = mo.textContent + icon('chevron-up', 13); } }
      if (naOpen && !inside('.c18-napop') && !inside('[data-c18-na]')) { naOpen = false; naEl.classList.remove('is-open'); var nbs = root.querySelectorAll('[data-c18-na]'); for (var ni = 0; ni < nbs.length; ni++) { nbs[ni].classList.remove('is-on'); nbs[ni].setAttribute('aria-expanded', 'false'); } }
      if (stepSel && !inside('.c18-stepcard') && !inside('[data-c18-step]')) { stepSel = 0; renderStepCard(ctx.view()); renderFilm(ctx.view()); }
    });
    knob.addEventListener('keydown', function (e) {
      var big = e.shiftKey ? 0.1 : 0.02;
      if (e.key === 'ArrowLeft') { nudge(-big); e.preventDefault(); e.stopPropagation(); }
      else if (e.key === 'ArrowRight') { nudge(big); e.preventDefault(); e.stopPropagation(); }
      else if (e.key === 'Home') { glide(0); e.preventDefault(); e.stopPropagation(); }
      else if (e.key === 'End') { glide(1); e.preventDefault(); e.stopPropagation(); }
    });
    ctx.onKey(function (e) {
      var tg = e.target;
      if (tg && /^(input|textarea|select)$/i.test(tg.tagName)) { if (e.key === 'Escape') closeOverlays(); return; }
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      var k = e.key, v = ctx.view();
      if (k === 'Escape') { if (!closeOverlays() && Math.abs(f - 0.5) > 0.005) glide(0.5); return; }
      if (k === '1' || k === '2' || k === '3') { tray = false; stepSel = 0; setLens(LENSES[parseInt(k, 10) - 1][0]); }
      else if (k === 'm') snapTo('main'); else if (k === 's') snapTo('split'); else if (k === 'c') snapTo('cand');
      else if (k === 'f') { flipped = !flipped; f = 1 - f; refresh(); }
      else if (k === 'ArrowLeft') { nudge(e.shiftKey ? -0.1 : -0.02); e.preventDefault(); }
      else if (k === 'ArrowRight') { nudge(e.shiftKey ? 0.1 : 0.02); e.preventDefault(); }
      else if (k === 'b' || k === 'r') { var dn = k === 'b' ? 'brief' : 'older'; drawer = drawer === dn ? '' : dn; stepSel = 0; tray = false; naOpen = false; refresh(); }
      else if (k === 'n' || k === 'p') {
        var all = fileList(v), i = 0; all.forEach(function (p, ix) { if (p.path === filePath) i = ix; });
        filePath = all[(i + (k === 'n' ? 1 : all.length - 1)) % all.length].path; if (lens !== 'code') lens = 'code'; resetScroll(); refresh();
      }
    });
    ctx.subscribe(render);
  }
});
