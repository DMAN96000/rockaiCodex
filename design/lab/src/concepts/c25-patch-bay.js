/* c25 Patch Bay. Family 5, Wildcards.
   Metaphor: a vintage modular synth. Every module is a rack panel with jacks. Signals are cables.
   Primary interaction: drag a cable from a jack to a lit jack. Skills and the writer model are wired into the Run for the NEXT run,
   evidence is probed on the Scope, and the Gate's Accept switch only wakes up when Result, Verdict and Proof all carry a live signal.
   Return: drag a skill plug off (or press Delete on it) to unplug; Esc puts a carried cable down; click the same jack again to clear the Scope.
   The Scope can be pulled out wide over the middle of the rack to read a diff or a result at size; Esc or "Slide back" returns it.
   Confirmations (wired, unplugged, next-run model) go to the status line in the top rail; ctx.toast is kept for refusals. */
RF.register({
  id: 'c25', n: 25, family: 'wild', name: 'Patch Bay',
  oneLine: 'Modules are rack panels with jacks. Drag cables to wire skills into a run; Accept only wakes when Result, Verdict and Proof carry a signal.',
  howItWorks: 'Seven modules become rack panels. Outputs sit on the right edge of a panel, inputs on the left, and cables show what depends on what. Drag a plug from a jack to a lit jack to patch it, click any jack or cable to read its signal on the Scope, and watch the Gate: its Ready lamp lights only when all three evidence cables carry a signal.',
  tryThis: [
    'Drag the yellow plug from "Release note" to the Run panel\'s Skills jack, then drag a wired skill plug into empty space to unplug it. Run #42 keeps its own skills.',
    'Drag the Review output (Quill-M) onto the Run\'s Model jack and read why the bay refuses. Then turn the dial on the Model panel.',
    'Switch to Ready: the Gate\'s lamp lights and the Accept switch unlocks. Flip it. Then switch to Running and see the dotted "no signal" cables.',
    'Press Scope on the Checks panel, then click any cable or jack to read its signal. Press the expand button on the Scope to pull it out wide over the middle of the rack; Esc slides it back.',
    'Keyboard: focus a jack, press Space to carry its cable, arrows move between lit jacks, Enter plugs in, Esc puts it down.'
  ],
  bestFor: 'Seeing at a glance what a run depends on, and what is still missing before you can accept.',
  tradeoff: 'Cables explain dependencies well but cost screen space, and most patches are fixed, so dragging is more ceremony than a plain toggle.',
  visual: 'Vintage modular synth: sage-olive panels, brass-ringed jacks, coloured cables with sag, LCD readouts and a dark phosphor Scope.',
  accent: '#b8893b',
  modules: {
    chat: 'Operator strip along the bottom edge: a headset jack opens the line. Closed by default; the one-line input is always there.',
    model: 'Model panel, top left: a rotary dial picks the writer for the next run; Implement and Review are output jacks.',
    skills: 'Skills panel: eight jacks. Five are wired into the Run, three sit on the shelf. Click a name for what it contributes.',
    project: 'Project panel: Brief and Scope outputs, patched into the Run.',
    run: 'Run panel with status lamp, LCD clock, step LEDs and four input jacks. Run #41 sits below with a dead Candidate output.',
    evidence: 'Checks, Proof and Review panels each have a Scope button. The Scope panel shows what is on any jack or cable and can be pulled out wide.',
    decisions: 'Gate panel, top right: three evidence inputs, a Ready lamp, the question, and the Accept switch.'
  },
  css: `
.rf-root { --rf-bg: #1f221b; --rf-surface: #f1efe3; --rf-wash: #e6e5d6; --rf-wash2: #d9d9c6; --rf-fg: #1d2218; --rf-muted: #565d4b; --rf-line: #c4c6b2; --rf-accent: #4d5a43; --rf-on-accent: #f7f5ea;
  --rf-focus: #fff3b0; --rf-ok: #1f7a45; --rf-bad: #b8392b; --rf-live: #2f5fb8; --rf-warn: #8f5a00; --rf-add: #dcebd8; --rf-del: #f2dcd6;
  --rf-font: "Futura", "Century Gothic", "Avenir Next", Inter, system-ui, sans-serif; --rf-mono: ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --c25-panel: #62705a; --c25-ink: #f6f3e6; --c25-brass: #b8893b; --c25-t2: #f4f6ea; --c25-none: #ffeedd; }
.rf-pop { --rf-focus: #4d5a43; }
/* kernel toasts: sit above the Operator strip and replace each other (see the observer in mount) */
.rf-toast { bottom: 58px; max-width: min(520px, 86%); }
.c25 { position: absolute; inset: 0; display: flex; flex-direction: column; background: #1f221b; color: var(--c25-ink); font: 13px/1.3 var(--rf-font); }
.c25 button { cursor: pointer; }
.c25 code { font-family: var(--rf-mono); font-size: 12px; }
.c25 :focus-visible { outline: 2px solid #fff; outline-offset: 2px; box-shadow: 0 0 0 4px #14160f; border-radius: 4px; }
.c25 .c25-jack:focus-visible, .c25 .c25-knob:focus-visible, .c25 .c25-lamp:focus-visible { border-radius: 50%; } .c25 .c25-switch:focus-visible { border-radius: 8px; }

/* top rail */
.c25-top { flex: none; height: 46px; display: flex; align-items: center; gap: 18px; padding: 0 30px; background: #12140e; border-bottom: 2px solid #070805; }
.c25-brand { display: flex; align-items: baseline; gap: 10px; white-space: nowrap; } .c25-brand b { font-size: 16px; letter-spacing: .02em; } .c25-brand span { color: var(--c25-brass); font-weight: 600; font-size: 14px; }
.c25-proj { color: #c4cab2; white-space: nowrap; font-size: 13px; } .c25-proj i { font-style: normal; font-family: var(--rf-mono); font-size: 12px; margin-left: 8px; color: #98a086; }
.c25-msg { flex: 1; min-width: 0; text-align: center; color: #c4cab2; font-size: 12.5px; line-height: 1.2; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c25-msg.is-note { color: #fff; font-weight: 600; }
.c25-msg.is-armed { color: #1b1606; background: #f2c230; border-radius: 4px; padding: 3px 10px; font-weight: 600; flex: 0 1 auto; margin: 0 auto; }
.c25-key { display: flex; gap: 14px; font-size: 12px; color: #c4cab2; white-space: nowrap; } .c25-key li { display: flex; align-items: center; gap: 6px; }
.c25-key i { width: 18px; height: 5px; border-radius: 3px; background: var(--cc); box-shadow: 0 1px 0 rgba(0,0,0,.6); } .c25-key i.thin { height: 2px; }

/* rack */
.c25-rack { position: relative; flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr) minmax(0, 1fr) minmax(0, 1.32fr); column-gap: 66px; padding: 12px 34px; background: #272a21; }
.c25-rack::before, .c25-rack::after { content: ""; position: absolute; top: 0; bottom: 0; width: 14px; background: radial-gradient(circle, #0a0b07 2.2px, transparent 2.7px) 50% 0 / 14px 24px, #3e4337; box-shadow: inset 0 0 0 1px #14160f; }
.c25-rack::before { left: 8px; } .c25-rack::after { right: 8px; }
.c25-col { display: flex; flex-direction: column; gap: 12px; min-height: 0; min-width: 0; }
.c25-panel { position: relative; flex: none; padding: 10px 14px 12px; border-radius: 4px; background: linear-gradient(180deg, #6a7a63 0, var(--c25-panel) 28px, #5b6851 100%); border: 1px solid #333c2c;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.32), inset 0 -1px 0 rgba(0,0,0,.25), 0 2px 0 #12140e, 0 8px 16px rgba(0,0,0,.4); }
.c25-panel::before, .c25-panel::after { content: ""; position: absolute; bottom: 5px; width: 7px; height: 7px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #d8dccb, #5b6351 65%); box-shadow: 0 1px 0 rgba(0,0,0,.4); }
.c25-panel::before { left: 5px; } .c25-panel::after { right: 5px; }
.c25-blank { flex: 1 1 0; min-height: 0; border-radius: 4px; border: 1px solid #2c3326; background: repeating-linear-gradient(0deg, #333a2d 0 5px, #2b3125 5px 9px); box-shadow: inset 0 1px 0 rgba(255,255,255,.1), 0 2px 0 #12140e; opacity: .8; overflow: hidden; }
.c25-ph { display: flex; align-items: center; gap: 8px; height: 28px; margin-bottom: 4px; }
.c25-ph h2 { color: #fff; font-size: 13.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; text-shadow: 0 1px 0 rgba(0,0,0,.35); white-space: nowrap; }
.c25-ph .c25-rule { flex: 1; height: 0; border-top: 1px solid rgba(255,255,255,.45); box-shadow: 0 1px 0 rgba(0,0,0,.22); min-width: 8px; }
.c25-ph .c25-sub { font-size: 12px; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
.c25-sph { height: 34px; margin: -3px 0 2px; }

/* ports and jacks */
.c25-port { display: flex; align-items: center; gap: 8px; min-height: 44px; position: relative; }
.c25-port.out { justify-content: flex-end; text-align: right; } .c25-pl { display: grid; line-height: 1.15; min-width: 0; }
.c25-pl b { font-weight: 600; font-size: 13px; text-shadow: 0 1px 0 rgba(0,0,0,.35); white-space: nowrap; }
.c25-pl i { font-style: normal; font-size: 12px; color: var(--c25-t2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c25-pl i.is-none { color: var(--c25-none); } .c25-pl i.wrap2 { white-space: normal; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; line-height: 1.2; }
.c25-jack { position: relative; z-index: 6; flex: none; width: 26px; height: 26px; padding: 0; border-radius: 50%; border: 3px solid var(--c25-brass); background: #0a0b08; cursor: grab;
  box-shadow: inset 0 2px 3px #000, 0 1px 0 rgba(255,255,255,.3), 0 0 0 1px #3b2d0e; transition: box-shadow .12s; }
.c25-jack.in { cursor: pointer; }
.c25-jack::after { content: ""; position: absolute; inset: 3px; border-radius: 50%; background: var(--cc); opacity: 0; transform: scale(.4); transition: opacity .15s, transform .15s; box-shadow: 0 0 0 2px rgba(0,0,0,.5), inset 0 0 0 2px rgba(255,255,255,.28); }
.c25-jack.is-plugged::after { opacity: 1; transform: none; }
.c25-jack.is-dead { background: repeating-linear-gradient(45deg, #0a0b08 0 3px, #2a2d24 3px 5px); }
.c25-jack.is-probed { box-shadow: 0 0 0 3px #fff7c2, 0 0 12px 5px rgba(255,247,194,.65), inset 0 2px 3px #000; }
.c25-jack.is-target { box-shadow: 0 0 0 3px #fff, 0 0 16px 8px var(--cc), inset 0 2px 3px #000; } .c25-jack.is-target::after { opacity: .55; transform: scale(.8); }
.c25-jack.is-hover { box-shadow: 0 0 0 4px #fff, 0 0 22px 11px var(--cc), inset 0 2px 3px #000; } .c25-jack.is-hover::after { opacity: 1; transform: none; }
.c25-jack.is-held { box-shadow: 0 0 0 3px #fff, inset 0 2px 3px #000; }
.c25-jack.multi { width: 30px; height: 30px; border-width: 4px; } .c25-jack.multi::after { inset: 3px; }
.c25.is-patching .c25-jack.in:not(.is-target) { opacity: .5; } .c25.is-dragging, .c25.is-dragging * { cursor: grabbing !important; }
.c25-lamp { flex: none; width: 10px; height: 10px; border-radius: 50%; background: #2b3024; box-shadow: inset 0 1px 2px #000, 0 0 0 1px rgba(0,0,0,.45), 0 1px 0 rgba(255,255,255,.25); }
.c25-lamp.on { background: #46d77f; box-shadow: 0 0 7px 2px rgba(70,215,127,.6), 0 0 0 1px rgba(0,0,0,.45); } .c25-lamp.amber.on { background: #f2b134; box-shadow: 0 0 7px 2px rgba(242,177,52,.6), 0 0 0 1px rgba(0,0,0,.45); }
.c25-lamp.red.on { background: #f0503f; box-shadow: 0 0 7px 2px rgba(240,80,63,.6), 0 0 0 1px rgba(0,0,0,.45); } .c25-lamp.blue.on { background: #5fa2ff; box-shadow: 0 0 7px 2px rgba(95,162,255,.6), 0 0 0 1px rgba(0,0,0,.45); }

/* LCD */
.c25-lcd { padding: 7px 9px; border-radius: 4px; background: #131a14; color: #b6f2c1; font-family: var(--rf-mono); box-shadow: inset 0 2px 6px #000, 0 1px 0 rgba(255,255,255,.3); }
.c25-lcd .rf-status { font-family: var(--rf-font); font-size: 13px; white-space: nowrap; } .c25-lcd .rf-status.t-live { color: #8fc2ff; } .c25-lcd .rf-status.t-ok { color: #7be8a2; } .c25-lcd .rf-status.t-stop { color: #ff9a8a; }
.c25-lcd .rf-dot.t-live { background: #8fc2ff; } .c25-lcd .rf-dot.t-ok { background: #7be8a2; } .c25-lcd .rf-dot.t-stop { background: #ff9a8a; }
.c25-lcd .rf-na { color: #c7d1b6; border-color: #7f8b72; }
.c25 .rf-model { white-space: nowrap; background: #131a14; border-color: #3d4a3a; color: #b6f2c1; padding: 3px 9px; font-size: 12.5px; gap: 6px; box-shadow: inset 0 1px 4px #000; } .c25 .rf-model:hover { border-color: var(--c25-brass); }
.c25 .rf-model-r { color: #8fb09a; font-size: 12px; }
.c25-btn { display: inline-flex; align-items: center; gap: 6px; padding: 4px 11px; border-radius: 4px; background: #e9e6d2; color: #1d2218; font-weight: 700; font-size: 12.5px; box-shadow: 0 2px 0 #14160f, inset 0 1px 0 #fff; }
.c25-btn:hover { background: #fff; } .c25-btn:active { transform: translateY(1px); box-shadow: 0 1px 0 #14160f; }
.c25-btn.dark { background: #2c3225; color: #eef0e0; box-shadow: 0 2px 0 #0c0d09, inset 0 1px 0 rgba(255,255,255,.18); } .c25-btn.dark:hover { background: #3a4230; }

/* model */
.c25-mbody { display: grid; grid-template-columns: 86px 1fr; grid-template-rows: 1fr 1fr; column-gap: 6px; }
.c25-dial { grid-row: 1 / 3; display: grid; justify-items: center; align-content: start; gap: 0; position: relative; }
.c25-ticks { display: flex; justify-content: space-between; width: 80px; }
.c25-tick { min-width: 24px; padding: 1px 3px; font-size: 12px; font-weight: 700; border-radius: 3px; text-align: center; color: var(--c25-t2); text-shadow: 0 1px 0 rgba(0,0,0,.4); }
.c25-tick[aria-pressed="true"] { background: #131a14; color: #b6f2c1; box-shadow: inset 0 1px 3px #000; }
.c25-tick:hover { color: #fff; }
.c25-knob { display: block; width: 54px; height: 54px; margin-top: 1px; border-radius: 50%; padding: 0; } .c25-knob svg { display: block; transition: transform .18s cubic-bezier(.3,.8,.2,1); }
.c25-knob:hover svg circle:first-child { stroke: var(--c25-brass); }
.c25-dname { display: grid; justify-items: center; line-height: 1.15; margin-top: 2px; white-space: nowrap; text-shadow: 0 1px 0 rgba(0,0,0,.35); } .c25-dname span { font-size: 12px; color: #fff; font-weight: 500; } .c25-dname b { font-size: 12.5px; font-weight: 700; }
.c25-mbody .c25-port { min-height: 0; align-self: center; }

/* skills */
.c25-sklist { display: grid; }
.c25-skrow { display: flex; align-items: center; gap: 7px; min-height: 31px; padding: 1px 0; border-top: 1px solid rgba(0,0,0,.16); } .c25-skrow:first-child { border-top: 0; }
.c25-skrow.is-shelf { border-top-style: dashed; } .c25-skrow.is-shelf + .c25-skrow.is-shelf { border-top-style: solid; }
.c25-sk { flex: 1; min-width: 0; display: flex; align-items: center; gap: 7px; text-align: left; padding: 1px 3px 1px 0; border-radius: 4px; }
.c25-sk:hover .c25-skn { text-decoration: underline; text-underline-offset: 3px; }
.c25-sk .rf-skill-mono { flex: none; font-size: 12px; min-width: 24px; height: 24px; background: var(--c25-ink); color: #3a4430; box-shadow: 0 1px 0 rgba(0,0,0,.35); }
.c25-skrow.is-shelf .rf-skill-mono { background: transparent; color: #eef0e0; box-shadow: inset 0 0 0 1.5px rgba(246,243,230,.65); }
.c25-skn { font-size: 12.5px; font-weight: 600; line-height: 1.1; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; text-shadow: 0 1px 0 rgba(0,0,0,.3); }
.c25-skrow.is-shelf .c25-skn { font-weight: 500; opacity: .92; }
.c25-foot { margin-top: 6px; font-size: 12px; color: var(--c25-t2); line-height: 1.3; }

/* project */
.c25-goal { font-size: 12.5px; color: var(--c25-t2); line-height: 1.3; margin: 0 0 2px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c25-paper { background: #e9e6d2; color: #1d2218; border-radius: 3px; padding: 4px 8px; font-size: 12.5px; line-height: 1.3; box-shadow: inset 0 1px 2px rgba(0,0,0,.25); }
.c25-clamp1 { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* run */
.c25-title { font-size: 13.5px; font-weight: 600; line-height: 1.25; margin: 0 0 4px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c25-in { display: flex; align-items: center; gap: 8px; min-height: 36px; }
.c25-in .c25-pl i b { font-weight: 700; color: var(--c25-none); }
.c25-clock { font-size: 30px; line-height: 1; font-weight: 700; letter-spacing: .04em; font-variant-numeric: tabular-nums; color: #b6f2c1; }
.c25-lcdrow { display: flex; align-items: center; justify-content: space-between; gap: 8px; } .c25-lcdl { font-size: 12px; color: #a9c9b3; line-height: 1.15; }
.c25-clk { display: flex; align-items: center; justify-content: space-between; gap: 8px; } .c25-clk .c25-lcdl { display: grid; text-align: right; }
.c25-step { font: 12.5px/1.25 var(--rf-font); margin-top: 3px; color: #d8f3de; } .c25-last { font-family: var(--rf-font); font-size: 12px; color: #b9d7c2; margin-top: 3px; line-height: 1.28; }
.c25-steps { display: grid; grid-auto-flow: column; grid-template-rows: repeat(4, auto); column-gap: 14px; margin: 4px 0 2px; }
.c25-st { display: grid; grid-template-columns: 12px 1fr auto; align-items: center; gap: 4px 7px; min-height: 22px; font-size: 12.5px; }
.c25-st .c25-n { font-family: var(--rf-mono); font-size: 12px; color: var(--c25-t2); } .c25-st .c25-sw { font-size: 12px; color: var(--c25-t2); }
.c25-st { color: var(--c25-t2); } .c25-st.is-current, .c25-st.is-stopped { color: #fff; font-weight: 700; }
.c25-st .c25-lamp { grid-column: 1; grid-row: 1; } .c25-st .c25-sl { display: flex; gap: 6px; align-items: baseline; }
.c25-io { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; align-items: center; margin-top: 2px; } .c25-io .c25-port { min-height: 36px; }
.c25-meters { display: grid; gap: 4px; padding: 5px 7px; border-radius: 4px; background: #131a14; box-shadow: inset 0 2px 5px #000; }
.c25-meter { display: flex; align-items: center; justify-content: space-between; gap: 6px; } .c25-meter span { font-size: 12px; color: #b9d7c2; } .c25-meter .rf-na { padding: 0 6px; line-height: 1.35; }
.c25-nopower { font-size: 12px; color: var(--c25-t2); margin: 5px 0 0; line-height: 1.28; }
.c25-old { padding-bottom: 10px; } .c25-old .c25-title { font-size: 13px; margin-bottom: 2px; } .c25-old .c25-ph { height: 30px; margin-bottom: 0; } .c25-old .c25-ph .c25-pl b { font-size: 13px; } .c25-old .c25-oldmeta { margin: 0; }
.c25-oldmeta { font-size: 12px; color: var(--c25-t2); line-height: 1.3; } .c25-oldmeta b { font-weight: 700; color: var(--c25-none); }
.c25-hsm { display: inline; } .c25-split { justify-content: space-between; } .c25-inl { display: flex; align-items: center; gap: 8px; min-width: 0; } .c25-split .c25-port { min-height: 0; margin-left: auto; } .c25-in .c25-pl i { white-space: normal; }
.c25-cause { margin-top: 2px; }
.c25-ledstrip { display: flex; gap: 4px; margin: 4px 0 4px; } .c25-ledstrip .c25-lamp { width: 12px; height: 8px; border-radius: 2px; }

/* checks, review, proof */
.c25-big { font-size: 20px; font-weight: 700; line-height: 1.1; } .c25-big small { font-size: 12px; font-weight: 500; color: #a9c9b3; font-family: var(--rf-font); margin-left: 4px; }
.c25-lcd .c25-sm { font-family: var(--rf-font); font-size: 12px; color: #a9c9b3; line-height: 1.3; margin-top: 2px; }
.c25-lamps { display: flex; gap: 10px; align-items: center; font-size: 12px; margin-top: 5px; color: #eef0e0; } .c25-lamps span { display: inline-flex; align-items: center; gap: 5px; }
.c25-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 6px; min-height: 36px; }
.c25-pairs { display: grid; gap: 3px; font-size: 12px; margin-top: 2px; } .c25-pairs div { display: grid; grid-template-columns: auto 1fr; gap: 6px; align-items: center; }

/* gate */
.c25-ready { display: inline-flex; align-items: center; gap: 7px; font-size: 12.5px; font-weight: 700; padding: 2px 9px 2px 7px; border-radius: 12px; background: #131a14; color: #b9d7c2; box-shadow: inset 0 1px 3px #000; white-space: nowrap; } .c25-ready.on { color: #b6f2c1; }
.c25-gin { display: flex; align-items: center; gap: 8px; min-height: 30px; } .c25-gin .c25-pl { flex: 1; display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; } .c25-gin .c25-pl i { white-space: normal; line-height: 1.2; }
.c25-cav { display: block; margin: -3px 0 3px 34px; padding: 1px 0; font-size: 12px; font-weight: 600; color: #ffe9a8; text-align: left; text-decoration: underline; text-underline-offset: 2px; } .c25-cav:hover { color: #fff; }
.c25-dec { margin-top: 5px; padding-top: 6px; border-top: 1px solid rgba(255,255,255,.4); }
.c25-dtag { display: inline-block; max-width: 100%; font-size: 12px; font-weight: 700; padding: 1px 8px; border-radius: 3px; background: #131a14; color: #ffe3c8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; vertical-align: top; }
.c25-dtag.soon { color: #f6dc9b; } .c25-dtag.done { color: #b6f2c1; }
.c25-q { font-size: 14px; font-weight: 600; line-height: 1.26; margin: 4px 0 6px; }
.c25-opts { display: grid; gap: 5px; }
.c25-opt { display: grid; gap: 0; text-align: left; padding: 3px 10px 4px; border-radius: 4px; background: #e9e6d2; color: #1d2218; box-shadow: 0 2px 0 #14160f, inset 0 1px 0 #fff; }
.c25-opt:hover { background: #fff; } .c25-ol { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; } .c25-opt b { font-size: 13px; } .c25-rec { font-style: normal; font-weight: 700; font-size: 12px; color: #3b4a31; padding: 0 6px; border-radius: 8px; background: #cfd8b8; white-space: nowrap; } .c25-opt small { font-size: 12px; color: #4a5240; line-height: 1.25; }
.c25-opt.is-chosen { background: #131a14; color: #b6f2c1; box-shadow: inset 0 2px 5px #000; } .c25-opt.is-chosen small { color: #b9d7c2; } .c25-opt.is-chosen .c25-rec { background: #2a3a2b; color: #b6f2c1; }
.c25-acc { display: flex; align-items: center; gap: 12px; padding: 5px 8px; border-radius: 4px; background: rgba(0,0,0,.2); box-shadow: inset 0 1px 3px rgba(0,0,0,.4); margin-bottom: 6px; }
.c25-acc .c25-at { display: grid; line-height: 1.2; min-width: 0; } .c25-acc .c25-at b { font-size: 14px; } .c25-acc .c25-at span { font-size: 12px; color: var(--c25-t2); }
.c25-switch { position: relative; flex: none; width: 72px; height: 40px; border-radius: 8px; background: #14160f; box-shadow: inset 0 2px 6px #000, 0 1px 0 rgba(255,255,255,.3); padding: 0; }
.c25-switch::before { content: ""; position: absolute; top: 4px; left: 4px; width: 32px; height: 32px; border-radius: 6px; background: linear-gradient(180deg, #f4f1e6, #bdbaa6); box-shadow: 0 2px 0 #050604, 0 0 0 1px #050604; transition: transform .18s cubic-bezier(.3,.8,.2,1), background .18s; }
.c25-switch[aria-pressed="true"]::before { transform: translateX(32px); background: linear-gradient(180deg, #b6f2c1, #4fbf7b); }
.c25-acc.is-locked { gap: 9px; padding: 4px 8px; } .c25-acc.is-locked .c25-switch { width: 46px; height: 26px; border-radius: 6px; } .c25-acc.is-locked .c25-switch::before { top: 3px; left: 3px; width: 20px; height: 20px; border-radius: 4px; } .c25-acc.is-locked .c25-at b { font-size: 13px; }
.c25-switch:disabled { cursor: not-allowed; } .c25-switch:disabled::before { background: linear-gradient(180deg, #8c9080, #6f7364); box-shadow: 0 1px 0 #050604; }
.c25-switch:not(:disabled):hover::before { filter: brightness(1.08); }
.c25-answered { font-size: 12px; margin: 5px 0 0; color: var(--c25-t2); line-height: 1.3; } .c25-answered button { color: #ffe9a8; text-decoration: underline; text-underline-offset: 2px; }
.c25-qwrap { position: relative; margin-top: 7px; }
.c25-qhead { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; font-size: 12.5px; font-weight: 600; padding: 4px 8px; border-radius: 4px; background: rgba(0,0,0,.24); } .c25-qhead svg { transition: transform .15s; } .c25-qwrap.is-open .c25-qhead svg { transform: rotate(180deg); }
.c25-qlist { display: none; position: absolute; z-index: 15; left: -6px; right: -6px; top: calc(100% + 4px); overflow: auto; padding: 2px 12px 8px; border-radius: 5px; background: #46533e; border: 1px solid #1d2418; box-shadow: 0 12px 28px rgba(0,0,0,.6), inset 0 1px 0 rgba(255,255,255,.22); }
.c25-qwrap.is-open .c25-qlist { display: block; }
.c25-qrow { padding: 7px 0 6px; border-top: 1px dashed rgba(255,255,255,.4); font-size: 12.5px; } .c25-qrow:first-child { border-top: 0; } .c25-qrow p { margin: 0 0 5px; line-height: 1.25; } .c25-qrow p.is-done { color: var(--c25-t2); font-size: 12px; } .c25-qbtns { display: flex; flex-wrap: wrap; gap: 5px; }
.c25-qbtns .c25-btn { padding: 3px 9px; font-size: 12px; } .c25-qbtns .c25-btn.is-chosen { background: #131a14; color: #b6f2c1; }
.c25-qfoot { margin: 4px 0 0; font-size: 12px; color: var(--c25-t2); }

/* scope */
.c25-scope { flex: 1 1 0; min-height: 236px; display: flex; flex-direction: column; padding-bottom: 12px; }
.c25-pull { display: inline-grid; place-items: center; grid-auto-flow: column; gap: 5px; flex: none; height: 24px; min-width: 26px; padding: 0 6px; border-radius: 4px; background: #2c3225; color: #fff; font-size: 12px; font-weight: 700; box-shadow: 0 2px 0 #0c0d09, inset 0 1px 0 rgba(255,255,255,.18); } .c25-pull:hover:not(:disabled) { background: #3a4230; } .c25-pull:disabled { opacity: .5; cursor: not-allowed; } .c25-pull .c25-pt { display: none; }
.c25-slot { display: none; flex: 1 1 0; min-height: 236px; align-items: center; justify-content: center; flex-direction: column; gap: 10px; padding: 14px; text-align: center; font-size: 12.5px; color: var(--c25-t2); border-radius: 4px; border: 1px dashed #4a5342; background: repeating-linear-gradient(0deg, #333a2d 0 5px, #2b3125 5px 9px); box-shadow: inset 0 1px 0 rgba(255,255,255,.1); }
.c25-rack.is-out .c25-slot { display: flex; }
.c25-scope.is-wide { position: absolute; z-index: 20; padding: 10px 16px 14px; box-shadow: inset 0 1px 0 rgba(255,255,255,.32), 0 0 0 1px #070805, 0 24px 40px -14px rgba(0,0,0,.75); }
.c25-wmeta { margin: 0 0 6px; font-size: 12px; color: var(--c25-t2); }
.c25-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.c25-chan { display: flex; gap: 5px; margin: 0 0 6px; } .c25-chan button { flex: 1; padding: 3px 2px; border-radius: 3px; background: #2c3225; color: #eef0e0; font-size: 12px; font-weight: 600; box-shadow: 0 2px 0 #0c0d09, inset 0 1px 0 rgba(255,255,255,.16); text-align: center; }
.c25-chan button[aria-pressed="true"] { background: #b6f2c1; color: #10200f; box-shadow: 0 1px 0 #0c0d09; transform: translateY(1px); } .c25-chan button:hover:not([aria-pressed="true"]) { background: #3a4230; }
.c25-screen { position: relative; flex: 1; min-height: 0; overflow: auto; border-radius: 6px; padding: 8px 10px 10px; background: #0f1a13; color: #d8efdd; box-shadow: inset 0 2px 10px #000, 0 1px 0 rgba(255,255,255,.3); font-size: 12.5px; line-height: 1.35;
  --rf-fg: #d8efdd; --rf-muted: #9bbca6; --rf-line: #2f4a3a; --rf-surface: #13221a; --rf-wash: #1a2e23; --rf-wash2: #233a2d; --rf-add: #1e4a2f; --rf-del: #552b25; --rf-ok: #6fe0a0; --rf-bad: #ff9a8a; --rf-warn: #f2c46a; --rf-warn-bg: #4a3b12; --rf-warn-fg: #ffe2a0; --rf-live: #8cc0ff; --rf-accent: #8fe0b0; }
.c25-screen h3 { font-size: 13.5px; margin: 0 0 1px; color: #b6f2c1; display: flex; align-items: center; gap: 8px; } .c25-screen h3 .c25-lamp, .c25-screen .c25-big2 .c25-lamp { width: 9px; height: 9px; } .c25-screen .c25-big2 .c25-lamp { display: inline-block; margin-right: 7px; vertical-align: 1px; } .c25-scope.is-wide .c25-big2 .c25-lamp { display: none; }
.c25-scope:not(.is-wide) .c25-screen h3 { display: none; } .c25-screen h3 .c25-ns { margin-left: auto; font-size: 12px; font-weight: 600; color: #ffc9a8; }
.c25-screen p { margin: 0 0 6px; } .c25-screen .c25-sn { color: #9bbca6; } .c25-screen .c25-big2 { font-size: 14px; font-weight: 700; color: #b6f2c1; line-height: 1.25; } .c25-screen .c25-big2.is-none { color: #ffc9a8; }
.c25-screen code { color: #c7f0d1; overflow-wrap: anywhere; } .c25-screen .rf-tag { font-size: 12px; background: #233a2d; color: #9bbca6; }
.c25-trace { height: 26px; margin: 4px 0 6px; border-radius: 3px; background: repeating-linear-gradient(90deg, rgba(143,224,176,.12) 0 1px, transparent 1px 22px), repeating-linear-gradient(0deg, rgba(143,224,176,.12) 0 1px, transparent 1px 18px); position: relative; }
.c25-trace::after { content: ""; position: absolute; left: 0; right: 0; top: 50%; border-top: 2px solid #6fe0a0; box-shadow: 0 0 8px #6fe0a0; }
.c25-files { display: grid; gap: 2px; margin: 4px 0 6px; } .c25-files button, .c25-files li > div { display: flex; align-items: center; gap: 7px; width: 100%; padding: 3px 6px; border-radius: 3px; font-size: 12.5px; text-align: left; }
.c25-files button:hover { background: #1a2e23; } .c25-files button[aria-expanded="true"] { background: #233a2d; } .c25-files code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c25-files .st { font-family: var(--rf-mono); font-weight: 700; color: #8cc0ff; } .c25-files .pl { color: #9bbca6; } .c25-files .ad { color: #6fe0a0; } .c25-files .de { color: #ff9a8a; }
.c25-screen .rf-diff { margin: 4px 0 8px; line-height: 1.4; } .c25-screen .rf-diff-head { font-size: 12px; flex-wrap: wrap; gap: 2px 8px; } .c25-screen .rf-diff-status, .c25-screen .rf-diff-partial { font-size: 12px; } .c25-screen .rf-hunk-head { line-height: 1.35; }
.c25-screen .rf-dl { grid-template-columns: 30px 14px 1fr; white-space: pre-wrap; } .c25-screen .rf-dl code { white-space: pre-wrap; overflow-wrap: anywhere; overflow: visible; } .c25-screen .rf-dl i { padding-right: 6px; }
.c25-fstep { display: flex; align-items: center; gap: 8px; margin: 2px 0 4px; font-size: 12.5px; } .c25-fstep button { display: grid; place-items: center; width: 28px; height: 24px; border-radius: 4px; background: #1d3a2a; color: #d8efdd; } .c25-fstep button:hover { background: #2a5039; } .c25-fstep .c25-fn { flex: 1; color: #9bbca6; }
.c25-scope.is-wide .c25-fstep { display: none; } .c25-scope:not(.is-wide) .c25-files.is-pick { display: none; }
.c25-trows { display: grid; gap: 1px; margin: 4px 0 6px; padding: 0; list-style: none; } .c25-tr { display: flex; align-items: center; gap: 4px; padding: 2px 4px; border-radius: 3px; font-size: 12px; min-width: 0; } .c25-tr.is-proof { background: #1d3a2a; box-shadow: inset 3px 0 0 #6fe0a0; font-weight: 700; }
.c25-tc { flex: none; display: grid; place-items: center; width: 18px; height: 16px; border-radius: 3px; background: #1a2e23; color: #9bbca6; font-size: 12px; font-weight: 700; } .c25-tc.s-pass { background: #1e4a2f; color: #6fe0a0; } .c25-tc.s-fail { background: #552b25; color: #ffb4a6; }
.c25-tn { flex: 1; min-width: 0; font-family: var(--rf-mono); overflow-wrap: anywhere; margin-left: 4px; line-height: 1.25; }
.c25-scope:not(.is-wide) .c25-hs { display: none; }
.c25-scope.is-wide .c25-trows { grid-template-columns: 1fr 1fr; column-gap: 18px; } .c25-scope.is-wide .c25-files { grid-template-columns: 1fr 1fr; column-gap: 12px; }
.c25-scope.is-wide .c25-pull .c25-pt { display: inline; }
.c25-sph .c25-rule { min-width: 4px; }
.c25-screen .c25-ba { display: grid; gap: 6px; margin: 4px 0; } .c25-screen .c25-ba div { padding: 5px 8px; border-radius: 4px; background: #1a2e23; border-left: 3px solid #6fe0a0; } .c25-screen .c25-ba div.bad { border-color: #ff9a8a; } .c25-screen .c25-ba div.none { border-color: #9bbca6; border-left-style: dashed; }
.c25-screen .c25-ba b { display: block; font-size: 12.5px; color: #d8efdd; }
.c25-screen .rf-bars i { background: #2f4a3a; } .c25-screen .rf-bars i.on { background: #6fe0a0; }
.c25-ev { display: grid; gap: 3px; margin: 4px 0 8px; padding: 0; } .c25-ev li { display: grid; grid-template-columns: 44px 1fr; gap: 8px; font-size: 12.5px; } .c25-ev time { font-family: var(--rf-mono); color: #9bbca6; font-size: 12px; }
.c25-screen ul.c25-dots { list-style: disc; padding-left: 18px; margin: 0 0 6px; } .c25-screen ul.c25-dots li { margin: 1px 0; }

/* operator */
.c25-op { position: relative; flex: none; height: 46px; display: flex; align-items: center; gap: 12px; padding: 0 34px; background: #12140e; border-top: 2px solid #070805; }
.c25-op .c25-lbl { font-size: 13px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--c25-brass); }
.c25-head { display: flex; align-items: center; gap: 8px; padding: 3px 10px 3px 4px; border-radius: 4px; font-size: 12.5px; color: #dfe4cf; } .c25-head:hover { background: #23271c; } .c25-head[aria-pressed="true"] { color: #ffe9a8; }
.c25-head .c25-jack { cursor: pointer; pointer-events: none; }
.c25-head[aria-pressed="true"] .c25-jack::after { opacity: 1; transform: none; background: #e6e0c8; }
.c25-op .rf-chatform { flex: 1; max-width: 560px; } .c25-op .rf-chatform input { background: #1d2018; border-color: #3d4333; color: #f1efe3; padding: 5px 10px; font-size: 13px; } .c25-op .rf-chatform input::placeholder { color: #98a086; }
.c25-op .rf-sendbtn { background: var(--c25-brass); color: #1b1606; width: 34px; border-radius: 4px; }
.c25-op .c25-sp { flex: 1; } .c25-op .c25-rs { color: #aab29a; font-size: 12px; } .c25-op .c25-rs:hover { color: #fff; }
.c25-drawer { position: absolute; left: 34px; bottom: 52px; width: 500px; max-height: 280px; z-index: 30; display: none; flex-direction: column; border-radius: 6px; background: #181b13; border: 1px solid #3d4333; box-shadow: 0 14px 40px rgba(0,0,0,.6); }
.c25-drawer.is-open { display: flex; }
.c25-dh { flex: none; display: flex; align-items: center; gap: 10px; padding: 7px 10px; border-bottom: 1px solid #2c3225; font-size: 12.5px; color: #c4cab2; } .c25-dh b { color: var(--c25-brass); letter-spacing: .08em; text-transform: uppercase; } .c25-dh button { margin-left: auto; display: grid; place-items: center; width: 24px; height: 24px; border-radius: 4px; color: #c4cab2; } .c25-dh button:hover { background: #2c3225; }
.c25-dt { flex: 1; min-height: 0; overflow: auto; padding: 10px; --rf-wash: #2a2e23; --rf-muted: #aab29a; --rf-accent: #b8893b; --rf-on-accent: #1b1606; color: #f1efe3; }
.c25-dt .rf-msg p { background: #2a2e23; color: #f1efe3; } .c25-dt .rf-msg.from-you p { background: #b8893b; color: #1b1606; }

/* wires */
.c25-wires { position: absolute; inset: 0; width: 100%; height: 100%; z-index: 4; pointer-events: none; overflow: visible; }
.c25-wires path { fill: none; stroke-linecap: round; }
.c25-w-sh { stroke: rgba(0,0,0,.45); stroke-width: 6; transform: translateY(3px); }
.c25-w-body { stroke: var(--cc); stroke-width: 5; }
.c25-w-hi { stroke: rgba(255,255,255,.38); stroke-width: 1.4; transform: translateY(-1px); }
.c25-w-hit { stroke: transparent; stroke-width: 16; pointer-events: stroke; cursor: pointer; }
.c25-cable.is-fixed .c25-w-body { stroke-width: 3; } .c25-cable.is-fixed .c25-w-sh { stroke-width: 5; } .c25-cable.is-fixed .c25-w-hi { stroke-width: 1; }
.c25-cable:hover .c25-w-body { stroke-width: 6; } .c25-cable.is-fixed:hover .c25-w-body { stroke-width: 4; } .c25-cable.is-probed .c25-w-body { stroke-width: 6; } .c25-cable.is-fixed.is-probed .c25-w-body { stroke-width: 4.2; } .c25-cable.is-probed .c25-w-sh { stroke: #fff7c2; stroke-width: 11; transform: none; opacity: .85; }
.c25-cable.is-queued .c25-w-body { stroke-dasharray: 11 7; } .c25-cable.is-queued .c25-w-sh { stroke-dasharray: 11 7; } .c25-cable.is-queued .c25-w-hi { stroke-dasharray: 11 7; }
.c25-cable.is-lifted { opacity: 0; } .c25-cable.is-new { animation: c25-pop .45s ease-out; }
@keyframes c25-pop { from { opacity: .2; stroke-width: 10; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .c25-cable.is-new { animation: none; } .c25-knob svg, .c25-switch::before { transition: none; } }
.c25-w-dots { stroke: #c9cdb8; stroke-width: 3; stroke-dasharray: 0.1 7; } .c25-stub:hover .c25-w-dots, .c25-stub.is-probed .c25-w-dots { stroke: #fff7c2; }
.c25-cap { fill: #1d211a; stroke: #c9cdb8; stroke-width: 1.5; } .c25-capx { stroke: #f0503f; stroke-width: 2; fill: none; }
.c25-nosig { font: 600 12px var(--rf-font); fill: #eef0e0; text-anchor: middle; paint-order: stroke; stroke: #14160f; stroke-width: 3.2px; stroke-linejoin: round; }
.c25-ghost .c25-plug { fill: var(--cc); stroke: var(--c25-brass); stroke-width: 3; }
.c25-hint { position: absolute; z-index: 30; display: none; max-width: 300px; padding: 5px 10px; border-radius: 4px; background: #fff7c2; color: #1b1606; font-size: 12.5px; font-weight: 600; line-height: 1.3; box-shadow: 0 4px 12px rgba(0,0,0,.5); pointer-events: none; }
.c25-hint.no { background: #ffd9d2; color: #5a140a; }

@container rf (min-width: 1251px) { .c25-pull .c25-pt { display: inline; } }
@container rf (max-width: 1250px) {
  .c25-top { gap: 12px; padding: 0 24px; } .c25-proj { display: none; } .c25-key { gap: 10px; } .c25-msg { font-size: 12px; }
  .c25-rack { column-gap: 46px; padding: 10px 28px; } .c25-panel { padding: 8px 11px 11px; } .c25-op { padding: 0 28px; } .c25-drawer { left: 28px; }
  .c25 .rf-model-r { display: none; } .c25-mbody { grid-template-columns: 82px 1fr; column-gap: 2px; } .c25-clock { font-size: 26px; }
  .c25-scope.is-wide .c25-trows, .c25-scope.is-wide .c25-files { grid-template-columns: 1fr; }
  .c25-pl i.wrap2 { -webkit-line-clamp: 3; }
  .c25-switch:not(:disabled) { width: 64px; height: 36px; } .c25-switch:not(:disabled)::before { width: 28px; height: 28px; } .c25-switch[aria-pressed="true"]::before { transform: translateX(28px); }
}
@container rf (max-height: 780px) {
  .c25-top, .c25-op { height: 40px; } .c25-rack { padding-top: 8px; padding-bottom: 8px; } .c25-col { gap: 8px; } .c25-drawer { bottom: 46px; max-height: 240px; } .rf-toast { bottom: 50px; }
  .c25-ph { height: 24px; margin-bottom: 2px; } .c25-panel { padding-top: 7px; padding-bottom: 9px; }
  .c25-port { min-height: 38px; } .c25-skrow { min-height: 27px; } .c25-in { min-height: 32px; } .c25-io .c25-port { min-height: 30px; } .c25-hsm { display: none; } .c25-step { font-size: 12px; } .c25-old .c25-ph { height: 28px; } .c25-qwrap { margin-top: 5px; }
  .c25-st { min-height: 18px; } .c25-st .c25-sw { display: none; } .c25-clock { font-size: 24px; } .c25-row { margin-top: 3px; min-height: 30px; } .c25-lcd { padding: 5px 8px; } .c25-steps { margin: 2px 0; } .c25-dec { margin-top: 4px; padding-top: 5px; }
  .c25-sph { height: 28px; margin-top: -2px; } .c25-chan { margin-bottom: 4px; } .c25-scope { padding-bottom: 10px; } .c25-screen { padding: 6px 8px 8px; }
  .c25-scope:not(.is-wide) .c25-trace { display: none; } .c25-q { font-size: 13px; margin: 3px 0 4px; } .c25-opt small { display: none; } .c25-opt { padding: 3px 9px 4px; }
  .c25-gin { min-height: 27px; } .c25-foot { display: none; } .c25-acc { margin-bottom: 4px; padding: 4px 8px; } .c25-big { font-size: 17px; }
}
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store;
    var COL = { impl: '#e8702a', rev: '#e8702a', skill: '#f2c230', code: '#2f6fd6', result: '#2f9e5b', proof: '#2f9e5b', verdict: '#7b4fc9', brief: '#e6e0c8', scope: '#e6e0c8' };
    var SIGN = { impl: 'a writer model', rev: 'a reviewer model', skill: 'skills', brief: 'the brief', scope: 'the scope', code: 'the candidate code', result: 'the check result', verdict: 'the review verdict', proof: 'the proof of fix' };

    /* ---------- the port table: every jack, its direction and the signal it carries or takes ---------- */
    var PORTS = {
      'model.implement': { dir: 'out', sig: 'impl', name: 'Implement', panel: 'Model' }, 'model.review': { dir: 'out', sig: 'rev', name: 'Review', panel: 'Model' },
      'project.brief': { dir: 'out', sig: 'brief', name: 'Brief', panel: 'Project' }, 'project.scope': { dir: 'out', sig: 'scope', name: 'Scope', panel: 'Project' },
      'run.candidate': { dir: 'out', sig: 'code', name: 'Candidate', panel: 'Run #42' }, 'run41.candidate': { dir: 'out', sig: 'code', name: 'Candidate', panel: 'Run #41' },
      'checks.result': { dir: 'out', sig: 'result', name: 'Result', panel: 'Checks' }, 'review.verdict': { dir: 'out', sig: 'verdict', name: 'Verdict', panel: 'Review' }, 'proof.proof': { dir: 'out', sig: 'proof', name: 'Proof', panel: 'Proof' },
      'run.model': { dir: 'in', takes: 'impl', name: 'Model', panel: 'Run' }, 'run.skills': { dir: 'in', takes: 'skill', name: 'Skills', panel: 'Run', multi: true },
      'run.brief': { dir: 'in', takes: 'brief', name: 'Brief', panel: 'Run' }, 'run.scope': { dir: 'in', takes: 'scope', name: 'Scope', panel: 'Run' },
      'review.reviewer': { dir: 'in', takes: 'rev', name: 'Reviewer', panel: 'Review' }, 'review.candidate': { dir: 'in', takes: 'code', name: 'Candidate', panel: 'Review' },
      'checks.candidate': { dir: 'in', takes: 'code', name: 'Candidate', panel: 'Checks' }, 'proof.candidate': { dir: 'in', takes: 'code', name: 'Candidate', panel: 'Proof' },
      'proof.result': { dir: 'in', takes: 'result', name: 'Result', panel: 'Proof' }, 'gate.result': { dir: 'in', takes: 'result', name: 'Result', panel: 'Gate' },
      'gate.verdict': { dir: 'in', takes: 'verdict', name: 'Verdict', panel: 'Gate' }, 'gate.proof': { dir: 'in', takes: 'proof', name: 'Proof', panel: 'Gate' },
      'scope.probe': { dir: 'in', takes: '*', name: 'Probe', panel: 'Scope' }
    };
    ctx.data.skills.forEach(function (s) { PORTS['skill.' + s.id] = { dir: 'out', sig: 'skill', name: s.name, panel: 'Skills', skill: s.id }; });
    var FIXED = [['model.review', 'review.reviewer'], ['project.brief', 'run.brief'], ['project.scope', 'run.scope'], ['run.candidate', 'checks.candidate'], ['run.candidate', 'review.candidate'], ['run.candidate', 'proof.candidate'],
      ['checks.result', 'proof.result'], ['checks.result', 'gate.result'], ['review.verdict', 'gate.verdict'], ['proof.proof', 'gate.proof']];
    var SRC_OF = { 'run.model': 'model.implement', 'review.reviewer': 'model.review', 'run.brief': 'project.brief', 'run.scope': 'project.scope', 'checks.candidate': 'run.candidate', 'review.candidate': 'run.candidate', 'proof.candidate': 'run.candidate',
      'proof.result': 'checks.result', 'gate.result': 'checks.result', 'gate.verdict': 'review.verdict', 'gate.proof': 'proof.proof', 'run.skills': 'bus' };
    var EVID = [['run.candidate', 'Candidate'], ['checks.result', 'Result'], ['review.verdict', 'Verdict'], ['proof.proof', 'Proof']];

    /* ---------- UI-only state ---------- */
    var ST = { v: null, cables: [], dead: {}, plugged: {}, noSig: {} };
    var probe = null, scopeFile = '', armed = null, dragging = null, opOpen = false, qOpen = false, wide = false, note = '', noteSeq = 0, prevCables = {};

    function portTitle(id) { var p = PORTS[id]; return p.skill ? p.name : p.panel + ' › ' + p.name; }
    function sigLive(id, v) {
      var sc = v.scenario;
      if (id === 'run.candidate') return sc !== 'running';
      if (id === 'run41.candidate') return false;
      if (id === 'checks.result' || id === 'review.verdict' || id === 'proof.proof') return sc === 'ready';
      return true;
    }
    function whyDead(id, v) {
      var e = v.evidence, sc = v.scenario;
      if (id === 'run.candidate') return 'Still being written. ' + v.diff.note;
      if (id === 'run41.candidate') return 'Run #41 stopped at step 3, so it never produced a candidate.';
      if (id === 'checks.result') return e.checks.candidate.label;
      if (id === 'review.verdict') return 'Review: ' + e.review.statusLabel.toLowerCase() + '. ' + (sc === 'running' ? 'It starts at step 6.' : 'The run stopped before step 6.');
      if (id === 'proof.proof') return 'Proof is ' + e.proof.statusLabel.toLowerCase() + '. ' + e.proof.after.detail;
      return 'No signal.';
    }
    function gateReady(v) { return sigLive('checks.result', v) && sigLive('review.verdict', v) && sigLive('proof.proof', v); }
    function skillOf(v, id) { return v.skills.filter(function (s) { return s.id === id; })[0]; }

    function topology(v) {
      var cables = [], dead = {}, plugged = {}, noSig = {};
      function add(from, to, style) {
        if (sigLive(from, v)) { cables.push({ from: from, to: to, sig: PORTS[from].sig, style: style || 'live', fixed: true, loop: from === 'checks.result' && to === 'proof.result' }); plugged[from] = true; plugged[to] = true; }
        else { dead[from] = true; noSig[to] = true; }
      }
      add('model.implement', 'run.model', v.models.changed ? 'queued' : 'live');
      FIXED.forEach(function (c) { add(c[0], c[1]); });
      v.skills.forEach(function (s) { if (s.queued) { cables.push({ from: 'skill.' + s.id, to: 'run.skills', sig: 'skill', style: s.applied ? 'live' : 'queued' }); plugged['skill.' + s.id] = true; plugged['run.skills'] = true; } });
      dead['run41.candidate'] = true;
      return { cables: cables, dead: dead, plugged: plugged, noSig: noSig };
    }

    /* ---------- skeleton ---------- */
    root.innerHTML = '<div class="c25"><header class="c25-top"></header>' +
      '<div class="c25-rack">' +
      '<div class="c25-col"><section class="c25-panel" data-p="model"></section><section class="c25-panel" data-p="skills"></section><section class="c25-panel" data-p="project"></section><div class="c25-blank" aria-hidden="true"></div></div>' +
      '<div class="c25-col"><section class="c25-panel" data-p="run"></section><section class="c25-panel c25-old" data-p="old"></section><div class="c25-blank" aria-hidden="true"></div></div>' +
      '<div class="c25-col"><section class="c25-panel" data-p="review"></section><section class="c25-panel" data-p="checks"></section><section class="c25-panel" data-p="proof"></section><div class="c25-blank" aria-hidden="true"></div></div>' +
      '<div class="c25-col"><section class="c25-panel" data-p="gate"></section><section class="c25-panel c25-scope" data-p="scope"></section><div class="c25-slot"><span>The Scope is pulled out over the middle of the rack.</span><button type="button" class="c25-btn dark" data-c25-wide data-fk="slot">Slide it back</button></div></div></div>' +
      '<footer class="c25-op"><span class="c25-lbl">Operator</span><button type="button" class="c25-head" data-c25-head aria-pressed="false" aria-label="Plug in the headset to open the operator line"><span class="c25-jack" style="--cc:#e6e0c8"></span>Headset</button>' +
      ui.chatForm('Ask the operator about this run') + '<span class="c25-sp"></span><button type="button" class="c25-rs" data-c25-reset>Reset the bay</button></footer>' +
      '<div class="c25-drawer" role="dialog" aria-label="Operator line"><div class="c25-dh"><b>Operator line</b><span>Replies are simulated. No model is called.</span><button type="button" data-c25-head aria-label="Close the operator line">' + icon('x', 14) + '</button></div><div class="c25-dt"></div></div>' +
      '<svg class="c25-wires" aria-hidden="true"><g class="c25-cab"></g><g class="c25-ghost"></g></svg><div class="c25-hint"></div></div>';
    var app = root.querySelector('.c25'), rack = root.querySelector('.c25-rack'), cabG = root.querySelector('.c25-cab'), ghostG = root.querySelector('.c25-ghost'), hint = root.querySelector('.c25-hint');
    function panel(n) { return root.querySelector('[data-p="' + n + '"]'); }

    /* ---------- small builders ---------- */
    function hdr(t, extra) { return '<div class="c25-ph"><h2>' + t + '</h2><span class="c25-rule"></span>' + (extra || '') + '</div>'; }
    function jackBtn(id) {
      var p = PORTS[id], cls = 'c25-jack ' + p.dir + (p.multi ? ' multi' : '') + (ST.plugged[id] ? ' is-plugged' : '') + (ST.dead[id] ? ' is-dead' : '') + (probe === id ? ' is-probed' : '');
      var c = COL[p.sig || p.takes] || '#e6e0c8', what;
      if (p.dir === 'out') what = 'Output ' + portTitle(id) + (ST.dead[id] ? ', no signal.' : ', carries ' + SIGN[p.sig] + '.') + ' Enter probes it. Space picks up the cable.';
      else what = 'Input ' + portTitle(id) + (ST.noSig[id] ? ', no signal.' : (ST.plugged[id] ? ', plugged in.' : '.')) + ' Enter probes it.';
      return '<button type="button" class="' + cls + '" data-port="' + id + '" data-dir="' + p.dir + '" data-fk="j:' + id + '" style="--cc:' + c + '" aria-label="' + esc(what) + '"></button>';
    }
    function outPort(id, label, value, none, cls) { return '<div class="c25-port out"><span class="c25-pl"><b>' + esc(label) + '</b><i class="' + (none ? 'is-none ' : '') + (cls || '') + '">' + esc(value) + '</i></span>' + jackBtn(id) + '</div>'; }
    function inPort(id, label, value, none) { return '<div class="c25-port in">' + jackBtn(id) + '<span class="c25-pl"><b>' + esc(label) + '</b>' + (value ? '<i' + (none ? ' class="is-none"' : '') + '>' + esc(value) + '</i>' : '') + '</span></div>'; }
    function noSigText(id, v) { return id === 'run.candidate' ? 'no signal: unfinished' : (id === 'checks.result' ? (v.scenario === 'interrupted' ? 'no signal: never finished' : 'no signal: not run') : (id === 'review.verdict' ? 'no signal: not started' : 'no signal: ' + v.evidence.proof.statusLabel.toLowerCase())); }
    function implementers(v) { return v.models.list.filter(function (m) { return m.roles.indexOf('implement') >= 0; }); }
    function shortOf(m) { return m.name.indexOf('-') > 0 ? m.name.split('-')[1] : m.name; }

    /* ---------- panels ---------- */
    function renderTop(v) {
      var key = [['impl', 'Model'], ['skill', 'Skill'], ['code', 'Code'], ['result', 'Evidence'], ['verdict', 'Review'], ['brief', 'Project']];
      root.querySelector('.c25-top').innerHTML = '<div class="c25-brand"><b>RockFlow</b><span>Patch Bay</span></div><div class="c25-proj">' + esc(v.project.name) + '<i>main ' + esc(v.project.baseCommit) + '</i></div><div class="c25-msg" role="status"></div>' +
        '<ul class="c25-key" aria-label="Cable colours. Thin cables are fixed wiring.">' + key.map(function (k) { return '<li><i style="--cc:' + COL[k[0]] + '"></i><span>' + k[1] + '</span></li>'; }).join('') + '<li><i class="thin" style="--cc:#e6e0c8"></i><span>Thin: fixed</span></li></ul>';
      syncMsg();
    }
    function syncMsg() {
      var m = root.querySelector('.c25-msg'); if (!m) return;
      if (armed) { m.className = 'c25-msg is-armed'; m.textContent = 'Carrying ' + portTitle(armed) + '. Focus is on a lit jack: arrows move between lit jacks, Enter plugs in, Esc puts it down.'; }
      else if (note) { m.className = 'c25-msg is-note'; m.textContent = note; }
      else { m.className = 'c25-msg'; m.textContent = 'Drag a skill plug to Run Skills. Click any cable to probe it.'; }
    }
    /* Confirmations (wired, unplugged, next-run model) go to the status line, not to a toast. Refusals still use ctx.toast. */
    function say(msg) {
      note = msg; var my = ++noteSeq; syncMsg();
      if (!ctx.static && !store.frozen) ctx.after(3200, function () { if (my === noteSeq) { note = ''; syncMsg(); } });
    }
    function announce(r) { if (r.ok) say(r.reason); else ctx.toast(r.reason, 'warn'); }
    function modelChip(v) { return '<button type="button" class="rf-model" data-rf="model" data-act="model-info" aria-haspopup="dialog" title="' + esc(v.models.active.name + ' is writing run ' + v.run.num + '. A new choice applies from the next run.') + '"><span class="rf-model-n">' + esc(v.models.active.name) + '</span><span class="rf-model-r">this run</span></button>'; }
    function renderModel(v) {
      var m = v.models, imps = implementers(v), idx = Math.max(0, imps.indexOf(m.next)), ang = [-48, 0, 48][idx];
      panel('model').innerHTML = hdr('Model', modelChip(v)) + '<div class="c25-mbody"><div class="c25-dial" role="group" aria-label="Writer for the next run"><div class="c25-ticks">' + imps.map(function (x) {
        return '<button type="button" class="c25-tick" data-act="model-pick" data-model="' + esc(x.id) + '" data-fk="t:' + x.id + '" aria-pressed="' + (x.id === m.next.id) + '" aria-label="Use ' + esc(x.name) + ' for the next run">' + esc(shortOf(x)) + '</button>'; }).join('') + '</div>' +
        '<button type="button" class="c25-knob" data-c25-knob data-fk="knob" aria-label="Writer dial for the next run: ' + esc(m.next.name) + '. Press to turn to the next model."><svg viewBox="0 0 54 54" width="54" height="54" aria-hidden="true"><g style="transform-origin:27px 27px;transform:rotate(' + ang + 'deg)" class="c25-kn"><circle cx="27" cy="27" r="24" fill="#12140e" stroke="#050604" stroke-width="2"/><circle cx="27" cy="27" r="19" fill="#262a1f" stroke="#3f4436"/><rect x="25" y="5" width="4" height="14" rx="2" fill="#f6f3e6"/></g></svg></button>' +
        '<div class="c25-dname"><span>Next run</span><b>' + esc(m.next.name) + '</b></div></div>' + outPort('model.review', 'Review', m.reviewer.name) + outPort('model.implement', 'Implement', m.next.name) + '</div>';
      var kn = panel('model').querySelector('.c25-kn'); if (kn) { kn.style.transform = 'rotate(' + ang + 'deg)'; }
    }
    function renderSkills(v) {
      var ap = v.skills.filter(function (s) { return s.applied; }).length;
      panel('skills').innerHTML = hdr('Skills', '<span class="c25-sub">' + ap + ' in run · ' + (v.skills.length - ap) + ' spare</span>') + '<div class="c25-sklist">' + v.skills.map(function (s) {
        return '<div class="c25-skrow' + (s.applied ? '' : ' is-shelf') + '"><span class="c25-lamp amber' + (s.applied ? ' on' : '') + '" title="' + (s.applied ? 'In run ' + v.run.num : 'Not in run ' + v.run.num) + '"></span>' +
          '<button type="button" class="c25-sk" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" data-fk="s:' + s.id + '" aria-haspopup="dialog"><span class="rf-skill-mono">' + esc(s.mono) + '</span><span class="c25-skn">' + esc(s.name) + '</span></button>' + jackBtn('skill.' + s.id) + '</div>'; }).join('') +
        '</div><p class="c25-foot">Lit lamp: in run ' + esc(v.run.num) + '. Cable: wired for the next run.</p>';
    }
    function renderProject(v) {
      var b = v.brief;
      panel('project').innerHTML = hdr('Project', '<span class="c25-sub">' + esc(v.project.name) + '</span>') + '<p class="c25-goal">' + esc(b.goal) + '</p>' +
        outPort('project.brief', 'Brief', b.request.split('.')[0], false, 'wrap2') + outPort('project.scope', 'Scope', '6 files in booking/, tests/, docs/', false, 'wrap2');
    }
    function renderRun(v) {
      var r = v.run, m = v.models, sk = v.skills, wired = sk.filter(function (s) { return s.queued; }).length, inRun = sk.filter(function (s) { return s.applied; }).length;
      var stepTxt = 'Step ' + r.stepNo + ' of ' + r.stepsTotal + ' · ' + r.step.short + (r.step.state === 'stopped' ? ' (stopped)' : '');
      var skVal = inRun + ' in run' + (wired !== inRun || sk.some(function (s) { return s.queued !== s.applied; }) ? ' · ' + wired + ' for next' : '');
      var stLamp = { done: 'on', current: 'blue on', stopped: 'red on' }, stWord = { done: 'done', current: 'now', stopped: 'stopped', pending: 'waiting', notreached: 'not reached' };
      panel('run').innerHTML = hdr('Run ' + esc(r.num), '<span class="c25-lcd" style="padding:2px 9px">' + ui.statusChip(v) + '</span>') + '<p class="c25-title">' + esc(r.title) + '</p>' +
        '<div class="c25-in">' + jackBtn('run.model') + '<span class="c25-pl"><b>Model</b><i>' + esc(m.active.name) + (m.changed ? ' · <b>next: ' + esc(m.next.name) + '</b>' : '') + '</i></span></div>' +
        '<div class="c25-lcd"><div class="c25-clk"><div class="c25-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</div><div class="c25-lcdl"><span>Elapsed</span><span>' + (v.scenario === 'running' ? 'running' : (v.scenario === 'interrupted' ? 'stopped' : 'final')) + '</span></div></div>' +
        '<div class="c25-step" data-rf="step">' + esc(stepTxt) + '</div><div class="c25-last">Last recorded ' + esc(r.lastRecorded.at) + ': ' + esc(r.lastRecorded.text) + '</div></div>' +
        '<div class="c25-in c25-split"><span class="c25-inl">' + jackBtn('run.skills') + '<span class="c25-pl"><b>Skills</b><i>' + esc(skVal) + '</i></span></span>' + outPort('run.candidate', 'Candidate', ST.dead['run.candidate'] ? 'no signal' : '6 files', ST.dead['run.candidate']) + '</div>' +
        '<ol class="c25-steps">' + r.steps.map(function (s) { return '<li class="c25-st is-' + s.state + '" title="' + esc(s.label + ': ' + stWord[s.state]) + '"><span class="c25-lamp ' + (stLamp[s.state] || '') + '"></span><span class="c25-sl"><span class="c25-n">' + s.n + '</span>' + esc(s.short) + '</span><span class="c25-sw">' + (s.state === 'current' || s.state === 'stopped' ? stWord[s.state] : '') + '</span></li>'; }).join('') + '</ol>' +
        '<div class="c25-io"><div>' + inPort('run.brief', 'Brief', '') + inPort('run.scope', 'Scope', '') + '</div><div class="c25-meters">' + v.metrics.filter(function (x) { return !x.available && x.key !== 'checkTime'; }).map(function (x) {
          return '<div class="c25-meter" title="' + esc(x.reason) + '"><span>' + esc({ tokens: 'Tokens', cost: 'Cost', coverage: 'Coverage' }[x.key] || x.label) + '</span>' + ui.unavailable(x.reason) + '</div>'; }).join('') + '</div></div>' +
        '<p class="c25-nopower">Tokens, cost: not reported by this runner. Coverage: no tool set up.</p>';
    }
    function renderOld(v) {
      var o = v.older;
      panel('old').innerHTML = '<div class="c25-ph"><h2>Run ' + esc(o.num) + '</h2><span class="c25-rule"></span><span class="c25-pl" style="text-align:right"><b>Candidate</b></span>' + jackBtn('run41.candidate') + '</div><p class="c25-title" title="' + esc(o.title) + '">' + esc(o.title) + '</p>' +
        '<div class="c25-ledstrip" aria-hidden="true">' + o.steps.map(function (s) { return '<span class="c25-lamp ' + (s.state === 'done' ? 'on' : (s.state === 'stopped' ? 'red on' : '')) + '"></span>'; }).join('') + '</div>' +
        '<p class="c25-oldmeta"><b>Interrupted</b> at step ' + o.stepNo + ', ' + esc(o.elapsedText) + '<span class="c25-hsm"> elapsed</span><br>Stopped ' + esc(o.stoppedAgo) + '<span class="c25-hsm">, ' + esc(o.model.name) + '</span></p>' +
        '<p class="c25-oldmeta c25-cause">' + esc(o.cause) + '</p>';
    }
    function renderReview(v) {
      var e = v.evidence, live = sigLive('review.verdict', v);
      panel('review').innerHTML = hdr('Review') + inPort('review.reviewer', 'Reviewer', v.models.reviewer.name) + inPort('review.candidate', 'Candidate', ST.noSig['review.candidate'] ? 'no signal' : '', ST.noSig['review.candidate']) +
        '<div class="c25-lcd"><div class="c25-big" style="font-size:' + (live ? 15 : 14) + 'px;font-family:var(--rf-font)">' + esc(e.review.statusLabel) + '</div><div class="c25-sm">' + (live ? 'One caveat to read before you accept.' : esc(v.scenario === 'running' ? 'Starts at step 6.' : 'The run stopped before step 6.')) + '</div></div>' +
        '<div class="c25-row"><button type="button" class="c25-btn dark" data-c25-probe="review.verdict" data-fk="p:review">Scope</button>' + '<div class="c25-port out" style="min-height:0">' + '<span class="c25-pl"><b>Verdict</b></span>' + jackBtn('review.verdict') + '</div></div>';
    }
    function renderChecks(v) {
      var c = v.evidence.checks, live = sigLive('checks.result', v);
      panel('checks').innerHTML = hdr('Checks') + inPort('checks.candidate', 'Candidate', ST.noSig['checks.candidate'] ? 'no signal' : '', ST.noSig['checks.candidate']) +
        '<div class="c25-lcd"><div class="c25-big">' + (live ? c.candidate.passed + ' / ' + c.candidate.total + '<small>pass</small>' : '— / ' + c.candidate.total + '<small>not run</small>') + '</div><div class="c25-sm">' + esc(live ? 'On main: ' + c.base.label : (v.scenario === 'interrupted' ? 'Never finished. No result was recorded.' : 'Not run yet. Starts at step 5.')) + '</div></div>' +
        '<div class="c25-row"><button type="button" class="c25-btn" data-rf-open="evidence" data-c25-probe="checks.result" data-fk="p:checks">Scope</button>' + '<div class="c25-port out" style="min-height:0"><span class="c25-pl"><b>Result</b></span>' + jackBtn('checks.result') + '</div></div>';
    }
    function renderProof(v) {
      var p = v.evidence.proof, live = sigLive('proof.proof', v);
      panel('proof').innerHTML = hdr('Proof') + '<div class="c25-port" style="justify-content:space-between;min-height:38px">' + jackBtn('proof.candidate') + '<span class="c25-pl" style="flex:1"><b>Candidate</b></span><span class="c25-pl" style="text-align:right"><b>Result</b></span>' + jackBtn('proof.result') + '</div>' +
        '<div class="c25-lcd"><div class="c25-pairs"><div><span class="c25-lamp red on"></span><span>On main: fails, recorded</span></div><div><span class="c25-lamp ' + (p.after.recorded ? 'on' : '') + '"></span><span>' + (p.after.recorded ? 'On candidate: passes' : 'On candidate: not recorded') + '</span></div></div></div>' +
        '<div class="c25-row"><button type="button" class="c25-btn dark" data-c25-probe="proof.proof" data-fk="p:proof">Scope</button><div class="c25-port out" style="min-height:0"><span class="c25-pl"><b>Proof</b></span>' + jackBtn('proof.proof') + '</div></div>';
    }
    function dueShort(d) { return d.due.replace(/^Before review \(step (\d+)\)$/, 'before step $1').replace(/^./, function (c) { return c.toLowerCase(); }); }
    function renderGate(v) {
      var d = v.decision, ready = gateReady(v), e = v.evidence, ans = d.answered, sc = v.scenario, caveat = !!e.review.caveat && sigLive('review.verdict', v);
      function gin(id, label, liveTxt, deadTxt, amber) { var live = sigLive(PORTS[id].takes === 'verdict' ? 'review.verdict' : (PORTS[id].takes === 'result' ? 'checks.result' : 'proof.proof'), v);
        return '<div class="c25-gin">' + jackBtn(id) + '<span class="c25-pl"><b>' + label + '</b><i class="' + (live ? '' : 'is-none') + '">' + esc(live ? liveTxt : 'no signal: ' + deadTxt) + '</i></span><span class="c25-lamp' + (live ? (amber ? ' amber on' : ' on') : '') + '"' + (amber ? ' title="Passed with a caveat to read"' : '') + '></span></div>'; }
      var miss = []; if (!sigLive('review.verdict', v)) miss.push('Verdict'); if (!sigLive('checks.result', v)) miss.push('Result'); if (!sigLive('proof.proof', v)) miss.push('Proof');
      var tag = '<span class="c25-dtag' + (ans ? ' done' : (d.priority === 'soon' ? ' soon' : '')) + '" title="' + esc((d.blocking ? 'Blocking: ' : 'Not blocking: ') + d.due) + '">' + (ans ? 'Answered' : (d.blocking ? 'Blocking, ' : 'Not blocking, ') + esc(dueShort(d))) + '</span>';
      var accOpt = d.options.filter(function (o) { return o.id === 'accept'; })[0], body = '';
      if (ready && accOpt) {
        var on = ans === 'accept';
        body += '<div class="c25-acc"><button type="button" class="c25-switch" data-rf="option" data-act="' + (on ? 'unanswer' : 'answer') + '" data-decision="' + esc(d.id) + '" data-option="accept" data-fk="accept" aria-pressed="' + on + '" aria-label="' + (on ? 'Undo accept' : 'Accept into main') + '"></button>' +
          '<span class="c25-at"><b>' + (on ? 'Accepted (simulated)' : 'Accept into main') + '</b><span>' + (on ? 'Nothing was merged. Flip it back to undo.' : esc(accOpt.hint)) + '</span></span></div>';
      } else {
        body += '<div class="c25-acc is-locked"><button type="button" class="c25-switch" disabled aria-label="Accept into main is locked"></button><span class="c25-at"><b>Accept into main</b><span>Needs ' + (miss.length === 3 ? 'all three signals' : esc(miss.join(' and '))) + '.</span></span></div>';
      }
      body += '<div class="c25-opts">' + d.options.filter(function (o) { return !(ready && o.id === 'accept'); }).map(function (o) {
        var ch = ans === o.id; return '<button type="button" class="c25-opt' + (ch ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" data-fk="o:' + o.id + '" title="' + esc(o.hint) + '" aria-pressed="' + ch + '"><span class="c25-ol"><b>' + esc(o.label) + '</b>' + (o.recommended ? '<em class="c25-rec">recommended</em>' : '') + '</span><small>' + esc(o.hint) + '</small></button>'; }).join('') + '</div>';
      if (ans && ans !== 'accept') body += '<p class="c25-answered">' + esc(d.answeredOption.consequence) + ' <button type="button" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>';
      else if (ans === 'accept') body += '<p class="c25-answered">' + esc(d.answeredOption.consequence) + '</p>';
      var rest = v.decisions.slice(1), pend = rest.filter(function (x) { return x.pending; }).length;
      var queue = '<div class="c25-qwrap' + (qOpen ? ' is-open' : '') + '"><button type="button" class="c25-qhead" data-c25-q aria-expanded="' + qOpen + '" aria-controls="c25-qlist" data-fk="q"><span>' + pend + ' more waiting in the queue</span>' + icon('chevron-down', 14) + '</button>' +
        '<div class="c25-qlist" id="c25-qlist" role="group" aria-label="Decision queue">' + rest.map(function (x) { return '<div class="c25-qrow"><p>' + esc(x.question) + '</p>' + (x.answered ? '<p class="is-done">' + esc(x.answeredOption.consequence) + ' <button type="button" class="c25-answered" style="display:inline;margin:0" data-fk="qu:' + esc(x.id) + '" data-act="unanswer" data-decision="' + esc(x.id) + '">Undo</button></p>' :
          '<div class="c25-qbtns">' + x.options.map(function (o) { return '<button type="button" class="c25-btn" data-fk="qa:' + esc(x.id) + ':' + esc(o.id) + '" data-act="answer" data-decision="' + esc(x.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>'; }).join('') + '<p class="c25-qfoot">Esc or a click outside closes the queue.</p></div></div>';
      panel('gate').innerHTML = hdr('Gate', '<span class="c25-ready' + (ready ? ' on' : '') + '" role="status"><span class="c25-lamp' + (ready ? ' on' : '') + '"></span>' + (ready ? (caveat ? 'Ready with caveat' : 'Ready') : 'Not ready') + '</span>') +
        gin('gate.verdict', 'Verdict', e.review.statusLabel, e.review.statusLabel.toLowerCase(), caveat) + (caveat ? '<button type="button" class="c25-cav" data-c25-probe="review.verdict" data-fk="cav">One caveat: read it on the Scope</button>' : '') +
        gin('gate.result', 'Result', e.checks.candidate.passed + ' of ' + e.checks.candidate.total + ' pass', sc === 'interrupted' ? 'never finished' : 'not run yet') + gin('gate.proof', 'Proof', e.proof.statusLabel, e.proof.statusLabel.toLowerCase()) +
        '<div class="c25-dec" data-rf="decision">' + tag + '<p class="c25-q">' + esc(d.question) + '</p>' + body + '</div>' + queue;
    }

    /* ---------- the scope: what is on the probed jack ---------- */
    var TG = { pass: ['s-pass', 'check', 'pass'], fail: ['s-fail', 'x', 'fail'], na: ['', 'minus', 'did not exist'], pending: ['', '', 'not run yet'], not_run: ['', '', 'not run'] };
    function chip(k, side) { var g = TG[k] || ['', '', k]; return '<span class="c25-tc ' + g[0] + '" aria-hidden="true" title="' + side + ': ' + g[2] + '">' + (g[1] ? icon(g[1], 12) : '·') + '</span>'; }
    function testRows(v) {
      return '<ul class="c25-trows" data-rf="tests">' + v.evidence.tests.map(function (t) {
        return '<li class="c25-tr' + (t.proof ? ' is-proof' : '') + '" title="' + esc(t.name + (t.baseMessage ? ' on main: ' + t.baseMessage : '')) + '">' + chip(t.base, 'main') + chip(t.candidate, 'candidate') + '<code class="c25-tn">' + esc(t.name.replace(/^test_/, '')) + '</code>' +
          '<span class="c25-sr">main: ' + (TG[t.base] || ['', '', t.base])[2] + ', candidate: ' + (TG[t.candidate] || ['', '', t.candidate])[2] + (t.proof ? ', proof test' : '') + '</span></li>'; }).join('') + '</ul>';
    }
    function sigBox(id, v) {
      var e = v.evidence, o, i;
      if (id === 'run.candidate') {
        var d = v.diff, nF = d.files.length, paths = d.files.map(function (f) { return f.path; }), ix = Math.max(0, paths.indexOf(scopeFile)), sel = d.files[ix], total = d.totals.files + d.planned.length;
        var files = d.files.map(function (f) { return '<li><button type="button" data-c25-file="' + esc(f.path) + '" aria-expanded="' + (f.path === sel.path) + '"><span class="st">' + f.status + '</span><code>' + esc(f.path) + '</code>' + (f.complete === false ? '<span class="pl">unfinished</span>' : '') + '<span class="ad">+' + f.add + '</span><span class="de">−' + f.del + '</span></button></li>'; }).join('') +
          d.planned.map(function (f) { return '<li><div><span class="st pl">·</span><code class="pl">' + esc(f.path) + '</code><span class="pl">not written yet</span></div></li>'; }).join('');
        var stat = (d.partial ? d.totals.files + ' of ' + total + ' files written' : d.totals.files + ' files') + ', +' + d.totals.add + ' −' + d.totals.del;
        return { t: 'Candidate', s: 'Code on branch ' + v.run.branch, ev: true, live: sigLive(id, v),
          h: '<p class="' + (d.partial ? 'c25-big2 is-none' : 'c25-big2') + '">' + esc(stat) + '</p><p class="c25-sn">' + esc(d.note) + (v.scenario === 'interrupted' ? ' Unverified: the checks never finished.' : '') + '</p>' +
            '<div class="c25-fstep"><button type="button" data-c25-fstep="-1" data-fk="fprev" aria-label="Previous file">' + icon('chevron-left', 14) + '</button><span class="c25-fn" aria-live="polite">File ' + (ix + 1) + ' of ' + nF + (d.partial ? ' written' : '') + '</span><button type="button" data-c25-fstep="1" data-fk="fnext" aria-label="Next file">' + icon('chevron-right', 14) + '</button></div>' +
            '<ul class="c25-files is-pick">' + files + '</ul>' + ui.diff(sel, {}) + (d.planned.length ? '<p class="c25-sn">Not written yet: ' + d.planned.map(function (f) { return '<code>' + esc(f.path) + '</code>'; }).join(', ') + '</p>' : '') };
      }
      if (id === 'checks.result') return { t: 'Result', s: 'Checks on the candidate', ev: true, live: sigLive(id, v), h: '<p class="' + (sigLive(id, v) ? 'c25-big2' : 'c25-big2 is-none') + '">' + esc(e.checks.candidate.label) + '</p><p class="c25-sn">' + esc(e.checks.base.label) + '. Chips: main, then candidate. Lit row: the proof test.</p>' + testRows(v) + '<p class="c25-sn" style="margin-top:4px">Eight of ' + e.checks.candidate.total + ' checks shown: the ones that matter for this change.</p>' };
      if (id === 'review.verdict') return { t: 'Verdict', s: 'Independent review by ' + v.models.reviewer.name, ev: true, live: sigLive(id, v), h: '<p class="' + (sigLive(id, v) ? 'c25-big2' : 'c25-big2 is-none') + '">' + esc(e.review.statusLabel) + '</p><p>' + (e.review.caveat ? esc(e.review.caveat) : esc(v.scenario === 'running' ? 'Review has not started. It begins at step 6, after the checks.' : 'Review has not started. The run stopped at step 5, before review.')) + '</p><p class="c25-sn">The reviewer is always a different model from the writer.</p>' };
      if (id === 'proof.proof') {
        var p = e.proof, b = e.behavior;
        return { t: 'Proof', s: 'Fail on main, pass on the candidate', ev: true, live: sigLive(id, v), h: '<p class="' + (sigLive(id, v) ? 'c25-big2' : 'c25-big2 is-none') + '">' + esc(p.statusLabel) + '</p><p><code>' + esc(p.test) + '</code></p><div class="c25-ba"><div class="bad"><b>On main</b>' + esc(p.before.detail) + '</div><div class="' + (p.after.recorded ? '' : 'none') + '"><b>On the candidate</b>' + esc(p.after.detail) + '</div></div>' +
          '<p class="c25-sn" style="margin-top:6px">' + esc(b.request) + '</p><div class="c25-ba"><div class="bad"><b>Before: ' + esc(b.before.headline) + '</b>' + esc(b.before.lines.join(' ')) + '</div>' + (b.after ? '<div><b>After: ' + esc(b.after.headline) + '</b>' + esc(b.after.lines.join(' ')) + '</div>' : '<div class="none"><b>After: not recorded</b>' + esc(b.afterNote) + '</div>') + '</div>' };
      }
      if (id === 'run41.candidate') {
        var q = v.older; o = '<p class="c25-big2 is-none">No signal. Run ' + esc(q.num) + ' stopped ' + esc(q.stoppedAgo) + '.</p><p>' + esc(q.cause) + '</p><p class="c25-sn">Last recorded: ' + esc(q.lastRecorded) + '</p><ul class="c25-ev">' + q.events.map(function (x) { return '<li><time>' + RF.fmt.clock(x.t * 1000) + '</time><span>' + esc(x.text) + '</span></li>'; }).join('') + '</ul>' +
          '<div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(q.diff.path) + '</code><span class="rf-diff-stat"><b class="a">+' + q.diff.add + '</b> <b class="d">−' + q.diff.del + '</b></span><span class="rf-diff-partial">half a change</span></div>' +
          q.diff.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div>';
        return { t: 'Run #41 › Candidate', s: 'Older run, probed on the scope', ev: true, live: false, h: o };
      }
      if (id === 'model.implement' || id === 'model.review') {
        var mm = id === 'model.review' ? v.models.reviewer : v.models.next, bars = function (n) { var s = ''; for (i = 1; i <= 5; i++) s += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars">' + s + '</span>'; };
        return { t: id === 'model.review' ? 'Review' : 'Implement', s: mm.name + ' · ' + mm.size + ' · ' + mm.context, live: true, h: '<p class="c25-big2">' + esc(mm.name) + (id === 'model.implement' && v.models.changed ? ' from the next run' : '') + '</p><p>' + esc(mm.blurb) + ' ' + esc(mm.pace) + '</p><p>Speed ' + bars(mm.speed) + ' Depth ' + bars(mm.depth) + '</p><p class="c25-sn">' + esc(v.models.note) + ' ' + esc(v.models.reviewerRule) + '</p>' };
      }
      if (id === 'run.skills') {
        return { t: 'Skills bus', s: 'Wired into the Run for the next run', live: true, h: '<p class="c25-big2">' + v.skills.filter(function (s) { return s.queued; }).length + ' wired for the next run</p><ul class="c25-dots">' + v.skills.map(function (s) { return '<li><b>' + esc(s.name) + '</b>: ' + (s.applied && s.queued ? 'in run ' + esc(v.run.num) + ' and the next' : (s.applied ? 'in run ' + esc(v.run.num) + ', leaves for the next' : (s.queued ? 'joins from the next run' : 'on the shelf')) ) + '</li>'; }).join('') + '</ul><p class="c25-sn">Run ' + esc(v.run.num) + ' keeps the skills it started with.</p>' };
      }
      if (id.indexOf('skill.') === 0) {
        var sk = skillOf(v, id.slice(6));
        return { t: sk.name, s: sk.applied ? 'In run ' + v.run.num + (sk.queued ? ', wired for the next run' : ', unplugged for the next run') : (sk.queued ? 'On the shelf, wired for the next run' : 'On the shelf, not wired'), live: true, h: '<p class="c25-big2">What it contributes</p><p>' + esc(sk.contributes) + '</p><p class="c25-sn">' + esc(sk.did) + '</p>' };
      }
      if (id === 'project.brief') { var b2 = v.brief; return { t: 'Brief', s: v.project.name, live: true, h: '<p class="c25-big2">' + esc(b2.request) + '</p><p class="c25-sn">Constraints</p><ul class="c25-dots">' + b2.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><p class="c25-sn">Done means</p><ul class="c25-dots">' + b2.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' }; }
      if (id === 'project.scope') return { t: 'Scope', s: 'Where the run may write', live: true, h: '<p class="c25-big2">booking/, tests/ and docs/ only</p><ul class="c25-files">' + v.files.filter(function (f) { return f.status === 'M' || f.status === 'A' || f.status === 'planned'; }).map(function (f) { return '<li><div><span class="st">' + (f.status === 'planned' ? '·' : f.status) + '</span><code>' + esc(f.path) + '</code>' + (f.status === 'planned' ? '<span class="pl">planned</span>' : '<span class="ad">+' + f.add + '</span><span class="de">−' + f.del + '</span>') + '</div></li>'; }).join('') + '</ul><p class="c25-sn">' + esc(v.evidence.scope.label) + '. Money in minor units and no external side effects are skills, not scope.</p>' };
      return null;
    }
    function renderScope(v) {
      var el = panel('scope'), old = el.querySelector('.c25-screen'), top = old ? old.scrollTop : 0;
      var box = probe ? sigBox(probe, v) : null, body, isWide = wide && !!probe;
      var chan = '<div class="c25-chan" role="group" aria-label="Evidence channels">' + EVID.map(function (c) { return '<button type="button" data-c25-probe="' + c[0] + '" data-fk="c:' + c[0] + '" aria-pressed="' + (probe === c[0]) + '">' + c[1] + '</button>'; }).join('') + '</div>';
      if (!box) body = '<h3><span class="c25-lamp"></span>Nothing probed</h3><p class="c25-sn">Click any jack or cable, press a Scope button, or drop a plug on this panel. Then use the expand button to pull the Scope out wide.</p><div class="c25-trace"></div>' +
        '<ul class="c25-dots"><li>Dotted cable with a cap: <b>no signal</b>. The run has not produced it.</li><li>Thick cable: live, and you can patch it (skills). Thin cable: fixed wiring. Dashed: wired for the <b>next</b> run.</li></ul>';
      else body = (isWide ? '<p class="c25-wmeta">Run ' + esc(v.run.num) + ': ' + esc(v.run.statusLabel) + ', step ' + v.run.stepNo + ' of ' + v.run.stepsTotal + '. Esc slides the Scope back.</p>' : '') +
        '<h3 title="' + esc(box.s) + '"><span class="c25-lamp ' + (box.live ? 'on' : 'red on') + '"></span>' + esc(box.t) + (box.live ? '' : '<span class="c25-ns">no signal</span>') + '</h3><p class="c25-sn c25-hs">' + esc(box.s) + '</p>' +
          box.h.replace(/^<p class="(c25-big2[^"]*)">/, '<p class="$1"><span class="c25-lamp ' + (box.live ? 'on' : 'red on') + '" title="' + (box.live ? 'Signal present' : 'No signal') + '"></span>');
      el.classList.toggle('is-wide', isWide);
      el.innerHTML = '<div class="c25-ph c25-sph">' + jackBtn('scope.probe') + '<h2>Scope</h2><span class="c25-rule"></span><span class="c25-sub">' + (probe ? esc(portTitle(probe)) : 'idle') + '</span>' +
        '<button type="button" class="c25-pull" data-c25-wide data-fk="wide" aria-pressed="' + isWide + '"' + (probe ? '' : ' disabled') + ' aria-label="' + (isWide ? 'Slide the Scope back into the rack' : 'Pull the Scope out wide') + '" title="' + (isWide ? 'Slide the Scope back (Esc)' : 'Pull the Scope out wide') + '">' + icon(isWide ? 'collapse' : 'expand', 14) + '<span class="c25-pt">' + (isWide ? 'Slide back' : 'Wide') + '</span></button></div>' + chan +
        '<div class="c25-screen" tabindex="0" role="region" aria-label="Scope screen"' + (box && box.ev ? ' data-rf="evidence-view"' : '') + '>' + body + '</div>';
      var nu = el.querySelector('.c25-screen'); if (nu) nu.scrollTop = top;
    }
    function renderDrawer(v) {
      var dr = root.querySelector('.c25-drawer'), dt = dr.querySelector('.c25-dt');
      dr.classList.toggle('is-open', opOpen);
      var h = root.querySelector('.c25-head'); h.setAttribute('aria-pressed', String(opOpen));
      if (opOpen) { dt.innerHTML = ui.chatThread(v); dt.scrollTop = dt.scrollHeight; }
    }

    /* ---------- cables ---------- */
    function route(a, b, kind, lane) {
      /* 'arch' is the reviewer line: it rises through the gap, runs along the top edge of the rack (the duct), and drops through the next gap */
      if (kind === 'arch') { var L = lane == null ? 52 : lane; return 'M' + a.x + ' ' + a.y + ' C' + (a.x + 34) + ' ' + a.y + ' ' + (a.x + 50) + ' ' + L + ' ' + (a.x + 84) + ' ' + L + ' L' + (b.x - 84) + ' ' + L + ' C' + (b.x - 50) + ' ' + L + ' ' + (b.x - 34) + ' ' + b.y + ' ' + b.x + ' ' + b.y; }
      if (kind === 'loop') { var L = 38; return 'M' + a.x + ' ' + a.y + ' C' + (a.x + L) + ' ' + a.y + ' ' + (b.x + L) + ' ' + b.y + ' ' + b.x + ' ' + b.y; }
      var dx = Math.abs(b.x - a.x), k = Math.max(34, dx * 0.5), sag = Math.min(16, 6 + dx * 0.03);
      return 'M' + a.x + ' ' + a.y + ' C' + (a.x + k) + ' ' + (a.y + sag) + ' ' + (b.x - k) + ' ' + (b.y + sag) + ' ' + b.x + ' ' + b.y;
    }
    function layout(v) {
      var pos = {};
      function P(id) { if (!pos[id]) { var el = root.querySelector('.c25-jack[data-port="' + id + '"]'); if (!el) return null; var r = ctx.rectOf(el); pos[id] = { x: r.x + r.w / 2, y: r.y + r.h / 2 }; } return pos[id]; }
      var s = '', now = {}, rb0 = ctx.rectOf(rack), duct = rb0.y + (ctx.size().h < 780 ? 4.5 : 6.5);
      ST.cables.forEach(function (c) {
        var a = P(c.from), b = P(c.to); if (!a || !b) return;
        var d = route(a, b, c.loop ? 'loop' : (c.from === 'model.review' ? 'arch' : ''), duct), id = c.from + '>' + c.to; now[id] = true;
        s += '<g class="c25-cable' + (c.fixed ? ' is-fixed' : '') + (c.style === 'queued' ? ' is-queued' : '') + (probe === c.from ? ' is-probed' : '') + (dragging && dragging.picked && dragging.from === c.from ? ' is-lifted' : '') + (!prevCables[id] && Object.keys(prevCables).length ? ' is-new' : '') + '" data-from="' + c.from + '" data-to="' + c.to + '" style="--cc:' + COL[c.sig] + '">' +
          '<path class="c25-w-sh" d="' + d + '"/><path class="c25-w-body" d="' + d + '"/><path class="c25-w-hi" d="' + d + '"/><path class="c25-w-hit" d="' + d + '"><title>' + esc(portTitle(c.from) + ' to ' + portTitle(c.to) + (c.style === 'queued' ? ' (wired for the next run)' : '')) + '</title></path></g>';
      });
      var rb = ctx.rectOf(rack), floor = rb.y + rb.h - 6;
      Object.keys(ST.dead).forEach(function (id) {
        var a = P(id); if (!a) return; var x = a.x, y = a.y, u = (y + 64 > floor) ? -1 : 1, d = 'M' + x + ' ' + y + ' C' + (x + 20) + ' ' + y + ' ' + (x + 36) + ' ' + (y + 4 * u) + ' ' + (x + 38) + ' ' + (y + 26 * u);
        s += '<g class="c25-stub' + (probe === id ? ' is-probed' : '') + '" data-from="' + id + '"><path class="c25-w-sh" d="' + d + '"/><path class="c25-w-dots" d="' + d + '"/><g transform="translate(' + (x + 38) + ' ' + (y + 34 * u) + ')"><rect class="c25-cap" x="-7" y="-9" width="14" height="18" rx="4"/><path class="c25-capx" d="M-3.5 -3.5L3.5 3.5M3.5 -3.5L-3.5 3.5"/></g>' +
          '<text class="c25-nosig" x="' + (x + 38) + '" y="' + (u > 0 ? y + 58 : y - 52) + '">no signal</text><path class="c25-w-hit" d="' + d + ' L' + (x + 38) + ' ' + (y + 40 * u) + '"><title>' + esc(portTitle(id) + ': ' + whyDead(id, v)) + '</title></path></g>';
      });
      cabG.innerHTML = s; prevCables = now; drawGhost();
    }
    function drawGhost() {
      if (!dragging || !dragging.pt) { ghostG.innerHTML = ''; return; }
      var el = root.querySelector('.c25-jack[data-port="' + dragging.from + '"]'); if (!el) { ghostG.innerHTML = ''; return; }
      var r = ctx.rectOf(el), a = { x: r.x + r.w / 2, y: r.y + r.h / 2 }, d = route(a, dragging.pt), c = COL[PORTS[dragging.from].sig];
      ghostG.innerHTML = '<g style="--cc:' + c + '"><path class="c25-w-sh" d="' + d + '"/><path class="c25-w-body" d="' + d + '"/><path class="c25-w-hi" d="' + d + '"/><circle class="c25-plug" cx="' + dragging.pt.x + '" cy="' + dragging.pt.y + '" r="10"/></g>';
    }

    /* ---------- patching rules ---------- */
    function compat(from, to) {
      var s = PORTS[from], t = PORTS[to], v = ctx.view();
      if (to === 'scope.probe') return { ok: true, why: 'Release to probe ' + portTitle(from) + ' on the Scope.' };
      if (t.takes !== s.sig) {
        if (s.sig === 'impl' && t.takes === 'rev') return { ok: false, why: 'The writer cannot review its own change. The reviewer is always a different model.' };
        if (s.sig === 'rev' && t.takes === 'impl') return { ok: false, why: 'Reviewer cannot write the change. Quill-M reviews, so the reviewer stays independent.' };
        return { ok: false, why: portTitle(to) + ' takes ' + SIGN[t.takes] + '. ' + portTitle(from) + ' carries ' + SIGN[s.sig] + '.' };
      }
      if (!sigLive(from, v)) return { ok: false, why: 'No signal on ' + portTitle(from) + '. ' + whyDead(from, v) };
      if (from.indexOf('skill.') === 0) { var sk = skillOf(v, PORTS[from].skill); return { ok: true, why: sk.queued ? 'Already wired. Release to leave it.' : 'Release to wire ' + sk.name + ' into the next run.' }; }
      if (from === 'model.implement') return { ok: false, fixed: true, why: 'Implement already feeds Run › Model. Turn the dial on the Model panel to pick the next writer.' };
      return { ok: false, fixed: true, why: portTitle(from) + ' is fixed wiring: it always feeds ' + portTitle(to) + '. Drop it on the Scope to read it.' };
    }
    function resolveDrop(d, t) {
      var from = d.from, v = ctx.view();
      if (!t) { if (d.picked) announce(store.toggleSkill(PORTS[from].skill)); return; }
      if (t.id === 'scope.probe') { setProbe(from, true); say('Scope is probing ' + portTitle(from) + '.'); return; }
      var c = compat(from, t.id);
      if (!c.ok) { if (from === 'model.review' && t.id === 'run.model') ctx.toast(store.pickModel('quill-m').reason, 'warn'); else ctx.toast(c.why, 'warn'); return; }
      if (from.indexOf('skill.') === 0) { var sk = skillOf(v, PORTS[from].skill); if (sk.queued) { if (!d.picked) say(sk.name + ' is already wired into the next run.'); } else announce(store.toggleSkill(sk.id)); }
    }
    function setProbe(id, force) { probe = (!force && probe === id) ? null : id; if (!probe) wide = false; render(ctx.view()); }
    function setWide(on) { wide = !!on && !!probe; render(ctx.view()); }
    function setQ(open) {
      qOpen = !!open; var w = root.querySelector('.c25-qwrap'); if (!w) return;
      w.classList.toggle('is-open', qOpen); var h = w.querySelector('.c25-qhead'); if (h) h.setAttribute('aria-expanded', String(qOpen)); placeQ();
    }
    /* the decision queue is an overlay under the Gate: it never takes height from the Scope, and it is capped to the rack */
    function placeQ() {
      var w = root.querySelector('.c25-qwrap'), l = w && w.querySelector('.c25-qlist'); if (!l) return;
      if (!qOpen) { l.style.maxHeight = ''; return; }
      var wr = ctx.rectOf(w), rr = ctx.rectOf(rack); l.style.maxHeight = Math.max(140, Math.floor(rr.y + rr.h - (wr.y + wr.h) - 14)) + 'px';
    }
    /* the Scope pulls out over the middle two columns (Run, Review, Checks, Proof); the Gate and the left column stay put */
    function placeScope() {
      var sc = panel('scope'), on = wide && !!probe, cols = rack.children;
      rack.classList.toggle('is-out', on);
      [1, 2].forEach(function (i) { if (on) cols[i].setAttribute('inert', ''); else cols[i].removeAttribute('inert'); });
      if (!on) { sc.style.left = sc.style.top = sc.style.width = sc.style.height = ''; return; }
      var rb = ctx.rectOf(rack), a = ctx.rectOf(cols[1]), b = ctx.rectOf(cols[2]);
      sc.style.left = Math.round(a.x - rb.x - 8) + 'px'; sc.style.width = Math.round(b.x + b.w - a.x + 16) + 'px'; sc.style.top = Math.round(a.y - rb.y) + 'px'; sc.style.height = Math.round(a.h) + 'px';
    }
    function targetAt(e) {
      var el = root.getRootNode().elementFromPoint(e.clientX, e.clientY); if (!el || !el.closest) return null;
      var j = el.closest('.c25-jack.in'); if (j) return { id: j.getAttribute('data-port'), el: j };
      if (el.closest('[data-p="scope"]')) return { id: 'scope.probe', el: root.querySelector('.c25-jack[data-port="scope.probe"]') };
      return null;
    }
    function syncPatchUI() {
      var from = dragging ? dragging.from : armed;
      app.classList.toggle('is-patching', !!from); app.classList.toggle('is-dragging', !!dragging);
      Array.prototype.forEach.call(root.querySelectorAll('.c25-jack[data-port]'), function (j) {
        var id = j.getAttribute('data-port'), isIn = PORTS[id].dir === 'in';
        j.classList.toggle('is-target', !!from && isIn && compat(from, id).ok); j.classList.toggle('is-held', !!from && id === from); if (!from) j.classList.remove('is-hover');
      });
    }
    function showHint(e, t, d) {
      if (!t) { hint.className = 'c25-hint'; if (d.picked) { hint.textContent = 'Release in empty space to unplug. Run ' + ctx.view().run.num + ' keeps it.'; hint.style.display = 'block'; } else hint.style.display = 'none'; return; }
      var c = compat(d.from, t.id); hint.className = 'c25-hint' + (c.ok ? '' : ' no'); hint.textContent = c.why; hint.style.display = 'block';
    }
    function placeHint(pt) { var s = ctx.size(), w = hint.offsetWidth, h = hint.offsetHeight; hint.style.left = Math.max(6, Math.min(s.w - w - 6, pt.x + 16)) + 'px'; hint.style.top = Math.max(6, Math.min(s.h - h - 6, pt.y + 18)) + 'px'; }
    function cancelDrag() { dragging = null; hint.style.display = 'none'; ghostG.innerHTML = ''; }

    ctx.drag(rack, {
      selector: '.c25-jack.out',
      start: function (e, p0, target) {
        var id = target.getAttribute('data-port'), v = ctx.view(), sk = id.indexOf('skill.') === 0 ? skillOf(v, PORTS[id].skill) : null;
        armed = null; syncMsg(); dragging = { from: id, picked: !!(sk && sk.queued), pt: p0, moved: false }; closePopSafe(); syncPatchUI(); return true;
      },
      move: function (m) {
        if (!dragging) return; dragging.pt = { x: m.x, y: m.y }; dragging.moved = true; drawGhost();
        var t = targetAt(m.e), js = root.querySelectorAll('.c25-jack.is-hover'); Array.prototype.forEach.call(js, function (j) { j.classList.remove('is-hover'); });
        if (t && t.el && compat(dragging.from, t.id).ok) t.el.classList.add('is-hover');
        showHint(m.e, t, dragging); if (hint.style.display === 'block') placeHint(m);
        if (dragging.picked) layout(ctx.view());
      },
      end: function (o) {
        var d = dragging; cancelDrag(); syncPatchUI(); if (!d) return;
        if (!o.moved) { setProbe(d.from); return; }
        resolveDrop(d, targetAt(o.e)); layout(ctx.view());
      }
    });
    function closePopSafe() { try { ctx.closePop(); } catch (er) { /* ignore */ } }

    /* ---------- keyboard patching ---------- */
    function litTargets() { return Array.prototype.slice.call(root.querySelectorAll('.c25-jack.in.is-target')); }
    function firstTarget() { var t = litTargets(), n = t.filter(function (j) { return j.getAttribute('data-port') !== 'scope.probe'; }); return n[0] || t[0] || null; }
    function arm(id) { armed = id; syncMsg(); syncPatchUI(); var t = firstTarget(); if (t && !ctx.static) t.focus({ preventScroll: true }); }
    function disarm() { armed = null; syncMsg(); syncPatchUI(); }
    function cycle(dir) {
      var v = ctx.view(), imps = implementers(v), i = imps.indexOf(v.models.next), n = imps[(i + dir + imps.length) % imps.length];
      announce(store.pickModel(n.id));
    }
    ctx.onKey(function (e) {
      var t = e.target, jack = t && t.closest ? t.closest('.c25-jack') : null, inField = t && /input|textarea/i.test(t.tagName);
      if (e.key === 'Escape') {
        if (armed) { disarm(); e.preventDefault(); } else if (dragging) { cancelDrag(); syncPatchUI(); layout(ctx.view()); } else if (qOpen) { setQ(false); e.preventDefault(); } else if (wide) { setWide(false); e.preventDefault(); } else if (opOpen) { opOpen = false; renderDrawer(ctx.view()); } else if (probe) setProbe(probe, false);
        return;
      }
      if (inField) return;
      if (t && t.closest && t.closest('[data-c25-knob]') && /^Arrow/.test(e.key)) { e.preventDefault(); cycle(e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 1); return; }
      if (armed && /^Arrow(Left|Right|Up|Down)$/.test(e.key)) {
        e.preventDefault(); var ts = litTargets(), cur = ts.indexOf(jack), step = (e.key === 'ArrowRight' || e.key === 'ArrowDown') ? 1 : -1;
        if (ts.length) ts[cur < 0 ? (step > 0 ? 0 : ts.length - 1) : (cur + step + ts.length) % ts.length].focus({ preventScroll: true });
        return;
      }
      if (!jack) return;
      var id = jack.getAttribute('data-port'), p = PORTS[id];
      if (armed && (e.key === 'Enter' || e.key === ' ') && p.dir === 'in') { e.preventDefault(); var d = { from: armed, picked: false }; disarm(); resolveDrop(d, { id: id }); return; }
      if (p.dir === 'out' && e.key === ' ') { e.preventDefault(); arm(id); return; }
      if (p.dir === 'out' && (e.key === 'Delete' || e.key === 'Backspace') && id.indexOf('skill.') === 0) { var sk = skillOf(ctx.view(), p.skill); if (sk.queued) { e.preventDefault(); announce(store.toggleSkill(sk.id)); } else say(sk.name + ' is not wired into the next run.'); }
    });

    /* ---------- clicks ---------- */
    root.addEventListener('click', function (e) {
      var tg = e.target; if (!tg.closest) return;
      if (qOpen && !tg.closest('.c25-qwrap')) setQ(false);   /* outside click closes the queue overlay; no re-render, so the click still lands */
      var tick = tg.closest('.c25-tick[data-act="model-pick"]'); if (tick) { e.preventDefault(); announce(store.pickModel(tick.getAttribute('data-model'))); return; }
      var pr = tg.closest('[data-c25-probe]'); if (pr) { setProbe(pr.getAttribute('data-c25-probe'), pr.hasAttribute('data-rf-open') || pr.classList.contains('c25-cav')); return; }
      var cab = tg.closest('.c25-w-hit'); if (cab) { setProbe(cab.parentNode.getAttribute('data-from')); return; }
      var j = tg.closest('.c25-jack');
      if (j && j.getAttribute('data-dir') === 'in') { var id = j.getAttribute('data-port'); if (id === 'scope.probe') return; if (armed) return; var src = SRC_OF[id]; if (src) setProbe(src === 'bus' ? 'run.skills' : src); return; }
      if (j && e.detail === 0) { setProbe(j.getAttribute('data-port')); return; }
      if (tg.closest('[data-c25-knob]')) { cycle(1); return; }
      if (tg.closest('[data-c25-wide]')) { if (probe) setWide(!wide); return; }
      var fs = tg.closest('[data-c25-fstep]'); if (fs) { var fl = ctx.view().diff.files, fi = fl.map(function (f) { return f.path; }).indexOf(scopeFile); if (fl.length) scopeFile = fl[(Math.max(0, fi) + parseInt(fs.getAttribute('data-c25-fstep'), 10) + fl.length) % fl.length].path; render(ctx.view()); return; }
      var f = tg.closest('[data-c25-file]'); if (f) { scopeFile = f.getAttribute('data-c25-file'); render(ctx.view()); return; }
      if (tg.closest('[data-c25-q]')) { setQ(!qOpen); return; }
      if (tg.closest('[data-c25-head]')) { opOpen = !opOpen; renderDrawer(ctx.view()); if (opOpen && !ctx.static) { var inp = root.querySelector('.c25-op input'); if (inp) inp.focus({ preventScroll: true }); } return; }
      if (tg.closest('[data-c25-reset]')) { probe = null; wide = false; qOpen = false; scopeFile = ''; store.resetDemo(); say('Bay reset: skills, model and answers are back to the start.'); }
    });
    root.querySelector('.c25-op').addEventListener('submit', function () { opOpen = true; });

    /* ---------- render ---------- */
    function focusKey() { var ae = root.getRootNode().activeElement; return ae && ae.getAttribute ? ae.getAttribute('data-fk') : null; }
    function render(v) {
      if (dragging) cancelDrag();
      if (!probe) wide = false;
      var fk = focusKey();
      ST = topology(v); ST.v = v;
      renderTop(v); renderModel(v); renderSkills(v); renderProject(v); renderRun(v); renderOld(v); renderReview(v); renderChecks(v); renderProof(v); renderGate(v); renderScope(v); renderDrawer(v);
      syncPatchUI(); placeScope(); placeQ(); layout(v);
      if (fk && !ctx.static) {
        var el = root.querySelector('[data-fk="' + fk + '"]');
        if (!el && fk.indexOf('qa:') === 0) el = root.querySelector('[data-fk="qu:' + fk.split(':')[1] + '"]');
        if (el && el !== root.getRootNode().activeElement) el.focus({ preventScroll: true });
      }
    }
    ctx.subscribe(render);
    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { if (ST.v) { placeScope(); placeQ(); layout(ctx.view()); } }); ro.observe(root); ro.observe(rack); ctx.onDispose(function () { ro.disconnect(); }); }
    /* The kernel stacks every toast at one spot. Keep only the newest, so refusals never overprint each other. */
    if (typeof MutationObserver !== 'undefined' && ctx.layer) {
      var mo = new MutationObserver(function (list) {
        list.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) {
          if (!n.classList || !n.classList.contains('rf-toast')) return;
          Array.prototype.forEach.call(ctx.layer.querySelectorAll('.rf-toast'), function (o) { if (o !== n && o.parentNode) o.parentNode.removeChild(o); });
        }); });
      });
      mo.observe(ctx.layer, { childList: true }); ctx.onDispose(function () { mo.disconnect(); });
    }
  }
});
