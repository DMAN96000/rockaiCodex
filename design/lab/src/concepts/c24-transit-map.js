/* c24 Transit Map. Family 5, Wildcards.
   The work is a subway diagram. Main is the grey line, run #42 a blue line of seven stations, run #41 a red line that ends at buffers.
   The decision is the junction where the blue line rejoins Main. You ride the map: click a station, or use the arrow keys.
   A sign hangs above the map and shows the station you are on. Way back: Space (or Esc) returns to the train. */
RF.register({
  id: 'c24', n: 24, family: 'wild', name: 'Transit Map',
  oneLine: 'The work as a subway diagram: runs are lines, steps are stations, the decision is a junction, and you navigate by riding the map.',
  howItWorks: 'Run #42 is a blue line of seven stations that branches from Main and rejoins it at a junction. The train sits at the current step; run #41 is a red line that ends at buffers. Click a station, or ride with the arrow keys: a station sign hangs above the map with that stop\'s events, files and evidence. The junction is the decision, and its three exits light up their route on the map.',
  tryThis: [
    'Press the Right arrow a few times: you ride the blue line and the sign follows from station to station.',
    'Click the red junction (or the red button in the status board), then hover each exit to see its route on the map before you choose.',
    'Click the yellow Evidence interchange, then the Diff tab. Press Space to ride back to the train.',
    'Press Down to hop onto run #41 at the same station and stop at its buffers.',
    'Click a roundel on station 4: a skill sits where it contributed, and clicking it says what it did.'
  ],
  bestFor: 'Seeing where a run is, where it stopped and what is waiting, all in one picture you can ride.',
  tradeoff: 'Only one stop is open at a time, and the map costs a third of the screen before any detail appears.',
  visual: 'White paper with a faint grid, Beck-style 45 degree lines, white station circles, a black amber status board and Helvetica signs.',
  accent: '#0a5db8',
  modules: {
    chat: 'Intercom button at the bottom right edge. Closed by default; opens a small panel with replies labelled as simulated.',
    model: 'Train type chip in the status board at the top. Click it to see the models and pick one for the next run.',
    skills: 'Roundels sit on the stations where each skill contributed, plus a strip in the status board. Unused skills wait in the depot siding.',
    project: 'The base station at the start of the lines, called Tideline Ferry. Click it for the brief, constraints and notes.',
    run: 'The blue line with seven stations and the train, plus the status board rows for #42 and #41. Click any station for its events.',
    evidence: 'The yellow Evidence interchange below the line, linked by walkways to stations 5, 6 and 7. Stations 3, 5, 6 and 7 show proof in their own sign.',
    decisions: 'The junction where the blue line rejoins Main, with a lamp. Smaller flags sit at the Plan station and the #41 buffers.'
  },
  css: `
.rf-root { --rf-bg: #fff; --rf-surface: #fff; --rf-wash: #f2f5f9; --rf-wash2: #e3e9f0; --rf-fg: #101820; --rf-muted: #4d5a68; --rf-line: #c7d1dc; --rf-accent: #0a5db8; --rf-on-accent: #fff;
  --rf-ok: #17764a; --rf-warn: #8a5a00; --rf-bad: #b3262b; --rf-live: #0a5db8; --rf-add: #dff2e6; --rf-del: #fbe3e1;
  --rf-font: "Helvetica Neue", Helvetica, Arial, "Liberation Sans", Inter, sans-serif; --c24-cond: "Arial Narrow", "Helvetica Neue Condensed", "Roboto Condensed", "Liberation Sans Narrow", "Helvetica Neue", Arial, sans-serif; }
.rf-app { background-color: #fff; background-image: linear-gradient(#eef2f7 1px, transparent 1px), linear-gradient(90deg, #eef2f7 1px, transparent 1px); background-size: 40px 40px; }
.c24-svg { position: absolute; left: 0; top: 0; pointer-events: none; overflow: visible; }
.c24-svg .pv { stroke-dasharray: 3 14; animation: c24-march .9s linear infinite; }
@keyframes c24-march { to { stroke-dashoffset: -34; } }
/* status board */
.c24-top { position: absolute; left: 0; right: 0; top: 0; height: 76px; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; background: #0c0c0c; color: #ffb000; font-family: var(--c24-cond); z-index: 20; box-shadow: 0 2px 0 rgba(0, 0, 0, .12); }
.c24-bw { display: flex; flex-direction: column; justify-content: center; gap: 4px; padding: 0 14px 0 16px; max-width: 160px; border-right: 1px solid #2c2c2c; }
.c24-brand { display: flex; flex-direction: column; gap: 1px; text-align: left; font-family: var(--rf-font); }
.c24-brand b { font-size: 18px; letter-spacing: -.01em; color: #ffc233; } .c24-brand span { font-size: 12.5px; line-height: 1.25; color: #d9a43a; } .c24-brand:hover b { text-decoration: underline; text-underline-offset: 3px; }
.c24-keyb { align-self: flex-start; display: inline-flex; align-items: center; gap: 5px; padding: 1px 8px 1px 6px; border: 1px solid #8a6200; border-radius: 4px; background: #1b1405; color: #ffc233; font: 700 12.5px/1.35 var(--rf-font); white-space: nowrap; } .c24-keyb:hover { border-color: #ffc233; } .c24-keyb[aria-expanded="true"] { background: #ffc233; color: #0c0c0c; border-color: #ffc233; }
.c24-rows { display: grid; grid-template-rows: 1fr 1fr; min-width: 0; }
.c24-row { display: flex; align-items: center; gap: 14px; padding: 0 16px; min-width: 0; font-size: 16px; font-weight: 600; white-space: nowrap; }
.c24-row + .c24-row { border-top: 1px solid #2c2c2c; font-size: 15px; color: #d9a43a; }
.c24-pill { flex: none; min-width: 40px; padding: 3px 8px; border-radius: 5px; background: var(--lc); color: #fff; font: 800 14px/1.15 var(--rf-font); text-align: center; }
.c24-pill:hover { filter: brightness(1.15); }
/* the run title may wrap onto two lines, so it is never cut with an ellipsis */
.c24-rt { text-wrap: balance; flex: 1 1 0; min-width: 118px; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; white-space: normal; line-height: 1.1; color: #ffc233; overflow-wrap: anywhere; }
.c24-sst { display: flex; flex-direction: column; gap: 1px; flex: none; line-height: 1.1; } .c24-sst [data-rf="step"] { font-size: 13px; font-weight: 600; color: #d9a43a; }
.c24-row .rf-status { font: 700 16px/1.1 var(--c24-cond); color: #ffc233; } .c24-row .rf-dot { width: 9px; height: 9px; margin-right: 7px; } .c24-row .rf-dot.t-live { background: #4be38b; } .c24-row .rf-dot.t-ok { background: #4be38b; } .c24-row .rf-dot.t-stop { background: #ff6459; }
.c24-svc { color: #d9a43a; font-weight: 500; } .c24-clk b { font-size: 18px; color: #ffc233; font-variant-numeric: tabular-nums; letter-spacing: .02em; } .c24-clk small, .c24-tt small { font-size: 12px; font-weight: 500; color: #b98a1a; margin-left: 5px; }
.c24-clk { flex: none; } .c24-tt { display: inline-flex; align-items: center; gap: 4px; flex: none; } .c24-tt small { margin: 0 4px 0 0; }
.c24-top .rf-model { flex-direction: column; align-items: flex-start; gap: 0; background: #1b1405; border: 1px solid #8a6200; color: #ffc233; border-radius: 5px; padding: 1px 9px 2px; line-height: 1.12; font-family: var(--c24-cond); font-size: 15px; } .c24-top .rf-model:hover { border-color: #ffc233; } .c24-top .rf-model-r { color: #b98a1a; font-size: 12.5px; margin-left: 5px; }
.c24-mn { display: flex; align-items: baseline; } .c24-mrv { font: 600 12px/1.15 var(--rf-font); color: #d9a43a; }
.c24-st41 { color: #ff8b82; font-weight: 700; } .c24-sks { margin-left: auto; display: flex; align-items: center; gap: 8px; flex: none; } .c24-sks small { font-size: 12.5px; font-weight: 500; color: #b98a1a; margin-right: 2px; }
.c24-sks .c24-rd .rf-skill-mono { box-shadow: 0 0 0 2px #0c0c0c, 0 0 0 3.5px #ffc233; background: #ffc233; color: #0c0c0c; }
.c24-need { display: flex; align-items: center; gap: 11px; width: 380px; margin: 6px 12px 6px 0; padding: 0 14px 0 12px; border-radius: 6px; text-align: left; font-family: var(--rf-font); background: #d1383d; color: #fff; }
.c24-need.t-soon { background: #f5b400; color: #111; } .c24-need.t-done { background: #17764a; color: #fff; } .c24-need:hover { filter: brightness(1.08); }
.c24-lamp { flex: none; display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: #fff; color: #b3262b; } .c24-need.t-soon .c24-lamp { background: #111; color: #f5b400; } .c24-need.t-done .c24-lamp { color: #17764a; }
.c24-nt { display: flex; flex-direction: column; gap: 1px; min-width: 0; } .c24-nt b { font-size: 12.5px; font-weight: 700; line-height: 1.2; } .c24-nt span { font-size: 13px; line-height: 1.2; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
/* map nodes */
.c24-nodes { position: absolute; inset: 0; pointer-events: none; }
.c24-node { position: absolute; width: 0; height: 0; } .c24-node > * { pointer-events: auto; }
.c24-st { position: absolute; left: -14px; top: -14px; width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; padding: 0; background: #fff; border: 4px solid var(--lc); color: var(--lc); font: 800 12.5px/1 var(--rf-font); transition: transform .15s; }
.c24-st:hover { transform: scale(1.14); } .c24-node.sel > .c24-st { outline: 3px solid #101820; outline-offset: 3px; }
.c24-node[data-state="pending"] > .c24-st, .c24-node[data-state="notreached"] > .c24-st { border-color: #b4c0ce; color: #6d7a89; } .c24-node[data-state="stopped"] > .c24-st { border-color: #d1383d; color: #d1383d; }
.c24-node.x42 > .c24-st { box-shadow: none; } .c24-node.ix > .c24-st { box-shadow: 0 0 0 3.5px #f5c400, 0 0 0 5px #101820; }
.c24-node.sel.ix > .c24-st { outline: 0; box-shadow: 0 0 0 3.5px #f5c400, 0 0 0 7px #101820; } .c24-node.sel.ix > .c24-st:focus-visible { outline: 3px solid #0a5db8; outline-offset: 7px; }
/* the kernel's focus ring squares off anything it touches: a station stays a circle (main keeps its soft square, the buffers their bar) when it has the keyboard focus */
.c24-rd:focus-visible { border-radius: 50%; } .c24-node > .c24-st:focus-visible { border-radius: 50%; } .c24-node > .c24-st.k-main:focus-visible { border-radius: 6px; } .c24-node > .c24-st.k-buf:focus-visible { border-radius: 3px; }
/* where the train stands on a station the train wears the selection and focus rings, so no ring peeks out from behind it as a crescent */
.c24-node.at > .c24-st, .c24-node.at.ix > .c24-st, .c24-node.at.sel > .c24-st, .c24-node.at.sel.ix > .c24-st, .c24-node.at > .c24-st:focus-visible, .c24-node.at.sel.ix > .c24-st:focus-visible { box-shadow: none; outline: 0; }
.c24-train.sel { outline: 3px solid #101820; outline-offset: 6px; } .c24-train.foc { outline: 3px solid #0a5db8; outline-offset: 6px; } .c24-train.ix.sel, .c24-train.ix.foc { outline-offset: 9px; }
.c24-train.ix { box-shadow: 0 0 0 2px var(--tc, #0a5db8), 0 0 0 5.5px #f5c400, 0 0 0 7px #101820, 0 3px 8px rgba(0, 0, 0, .3); }
.c24-node.hold > .c24-st { box-shadow: 0 0 0 4px #f5b400, 0 0 0 7px rgba(245, 180, 0, .35); }
.c24-st.k-base { border-color: #56616d; color: #56616d; } .c24-st.k-main { border-color: #56616d; border-radius: 6px; width: 30px; } .c24-node.acc > .c24-st.k-main { border-color: #17764a; color: #17764a; }
.c24-st.k-hub { left: -19px; top: -19px; width: 38px; height: 38px; border: 6px solid #f5c400; color: #101820; box-shadow: 0 0 0 2px #101820, inset 0 0 0 2px #101820; }
.c24-node.sel > .c24-st.k-hub { outline-offset: 5px; }
.c24-st.k-junc { left: -19px; top: -19px; width: 38px; height: 38px; border: 5px solid #101820; color: #101820; background: #fff; }
.c24-st.k-buf { left: -6px; top: -20px; width: 12px; height: 40px; border-radius: 3px; background: #d1383d; border: 3px solid #d1383d; color: #fff; }
.c24-node.sel > .c24-st.k-buf { outline-offset: 4px; } .c24-st.k-ghost { left: -5px; top: -5px; width: 10px; height: 10px; border-width: 2px; border-color: #e3a3a6; pointer-events: none; }
.c24-flag { position: absolute; left: 8px; top: -26px; min-width: 18px; height: 18px; padding: 0 3px; border-radius: 9px; background: #f5b400; color: #111; border: 2px solid #fff; font: 800 12px/14px var(--rf-font); text-align: center; pointer-events: none; }
.c24-flag.ok { background: #17764a; color: #fff; } .c24-flag.now { background: #d1383d; color: #fff; } .c24-node.j .c24-flag { left: 12px; top: -30px; }
.c24-lab { position: absolute; display: flex; flex-direction: column; gap: 2px; white-space: nowrap; cursor: pointer; }
.c24-node.j .c24-lab { left: -6px !important; } .side-below .c24-lab, .side-hub .c24-lab, .side-tb .c24-lab { left: 0; top: 26px; transform: translateX(-50%); align-items: center; text-align: center; } .side-hub .c24-lab { top: 28px; }
.side-above .c24-lab { left: 0; bottom: 22px; transform: translateX(-50%); align-items: center; text-align: center; }
.c24-node.ix.side-above .c24-lab { bottom: 28px; } .c24-node.ix.side-upright .c24-lab { left: 29px; }
.side-upright .c24-lab { left: 22px; bottom: 8px; } .side-jr .c24-lab { left: 26px; bottom: 18px; } .side-ul .c24-lab { left: -84px; bottom: 56px; width: var(--c24-plw, 124px); gap: 3px; white-space: normal; align-items: flex-start; text-align: left; } .side-ul .c24-lab::after { content: ''; position: absolute; left: var(--c24-bx, 80px); bottom: -34px; height: 34px; border-left: 2px dotted #56616d; }
.c24-gl { font: 500 12.5px/1.25 var(--rf-font); color: #3a4654; text-shadow: 0 0 4px #fff, 0 0 4px #fff, 0 0 6px #fff; } .c24-gl b { font-weight: 800; color: #101820; }
.c24-nrow { display: flex; align-items: center; gap: 6px; } .c24-dl { width: var(--c24-dlw, 112px); text-align: center; white-space: normal; }
.side-r .c24-lab { left: 18px; top: -10px; cursor: default; } .side-dep .c24-lab { left: 0; top: -14px; transform: translateX(-50%); align-items: center; text-align: center; cursor: default; }
.c24-bl li { position: relative; padding-left: 14px; margin: 2px 0; } .c24-bl li::before { content: ""; position: absolute; left: 2px; top: .62em; width: 5px; height: 5px; border-radius: 50%; background: var(--hc); }
.c24-ln { font: 800 14.5px/1.15 var(--rf-font); color: #101820; text-shadow: 0 0 4px #fff, 0 0 4px #fff, 0 0 6px #fff; padding: 1px 5px; border-radius: 3px; } .c24-ls { font: 500 12.5px/1.2 var(--rf-font); color: #44505e; text-shadow: 0 0 4px #fff, 0 0 4px #fff, 0 0 6px #fff; }
.c24-node[data-state="pending"] .c24-ln, .c24-node[data-state="notreached"] .c24-ln { color: #5f6c7b; } .c24-node[data-state="stopped"] .c24-ln { color: #b3262b; } .c24-node[data-state="stopped"] .c24-ls { color: #b3262b; font-weight: 700; }
.c24-node.sel .c24-ln { background: #101820; color: #fff; text-shadow: none; }
.c24-lab.pill { flex-direction: row; } .c24-tagpill { display: inline-block; padding: 2px 8px; border-radius: 4px; background: var(--lc); color: #fff; font: 800 13px/1.2 var(--rf-font); } .c24-lab.plain { cursor: default; } .c24-lab.plain .c24-ln { color: #8a2226; font-weight: 600; font-size: 13px; }
.c24-rds { display: flex; gap: 7px; margin: 3px 0; }
.c24-rd .rf-skill-mono { width: 27px; height: 27px; background: #101820; color: #fff; font: 800 12px/1 var(--rf-font); box-shadow: 0 0 0 2px #fff, 0 0 0 3.5px #101820; transition: transform .12s; }
.c24-rd:hover .rf-skill-mono, .c24-rd.hl .rf-skill-mono { transform: scale(1.18); box-shadow: 0 0 0 2px #fff, 0 0 0 4px #0a5db8; } .c24-rd.hl .rf-skill-mono { background: #0a5db8; }
.c24-rd.ghost .rf-skill-mono { background: #fff; color: #101820; border: 2px dashed #101820; box-shadow: 0 0 0 2px #fff; }
.c24-rd.dep .rf-skill-mono { background: #fff; color: #556372; border: 2px dashed #7b8794; box-shadow: 0 0 0 2px #fff; } .c24-rd.dep.queued .rf-skill-mono { border-style: solid; border-color: #0a5db8; color: #0a5db8; }
.c24-train { position: absolute; width: 46px; height: 28px; margin: -14px 0 0 -23px; border-radius: 10px; background: var(--tc, #0a5db8); border: 3px solid #fff; box-shadow: 0 0 0 2px var(--tc, #0a5db8), 0 3px 8px rgba(0, 0, 0, .3); color: #fff; font: 800 13px/22px var(--rf-font); text-align: center; pointer-events: none; z-index: 6; }
.c24-train::before, .c24-train::after { content: ""; position: absolute; bottom: -8px; width: 8px; height: 8px; border-radius: 50%; background: #101820; border: 2px solid #fff; } .c24-train::before { left: 8px; } .c24-train::after { right: 8px; }
.c24-train.live { animation: c24-pulse 1.8s ease-out infinite; } @keyframes c24-pulse { 0% { box-shadow: 0 0 0 2px var(--tc), 0 0 0 2px rgba(10, 93, 184, .5), 0 3px 8px rgba(0, 0, 0, .3); } 100% { box-shadow: 0 0 0 2px var(--tc), 0 0 0 16px rgba(10, 93, 184, 0), 0 3px 8px rgba(0, 0, 0, .3); } }
.c24-train.stop { --tc: #d1383d; } .c24-train.ok { --tc: #17764a; } .c24-train.stop i { position: absolute; right: -32px; top: 2px; width: 18px; height: 18px; border-radius: 50%; background: #d1383d; border: 2px solid #fff; box-shadow: 0 0 0 1.5px #d1383d; }
.c24-train.stop i::after { content: ""; position: absolute; left: 3px; right: 3px; top: 6px; height: 4px; background: #fff; border-radius: 1px; }
.c24-bin { position: absolute; display: none; align-items: center; gap: 6px; transform: translate(-13px, -13px); font: 700 13px/1 var(--rf-font); color: #b3262b; pointer-events: none; } .c24-bin.on { display: flex; }
.c24-bin i { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: #fff; border: 3px solid #d1383d; } .c24-bin span { background: #fff; padding: 1px 4px; border-radius: 3px; }
/* key */
.c24-key { position: absolute; z-index: 15; top: 88px; width: 226px; padding: 10px 14px 12px; border: 1px solid var(--rf-line); border-radius: 8px; background: rgba(255, 255, 255, .96); font-size: 12.5px; line-height: 1.35; box-shadow: 0 8px 22px rgba(16, 24, 32, .16); }
.c24-key .c24-kh { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin: 0 0 8px; } .c24-key h3 { font: 800 13.5px/1.2 var(--rf-font); margin: 0; } .c24-key .c24-kx { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 5px; margin-right: -6px; } .c24-key .c24-kx:hover { background: var(--rf-wash2); } .c24-key li { display: grid; grid-template-columns: 26px 1fr; gap: 8px; align-items: center; margin: 0 0 7px; } .c24-key li b { font-weight: 700; }
.c24-key .sw { display: block; height: 7px; border-radius: 4px; } .c24-key .sw.rd { height: 22px; width: 22px; border-radius: 50%; background: #101820; color: #fff; font: 800 12px/22px var(--rf-font); text-align: center; justify-self: center; }
.c24-key .sw.ev { height: 14px; width: 14px; border-radius: 50%; border: 4px solid #f5c400; box-shadow: 0 0 0 1.5px #101820; justify-self: center; background: #fff; } .c24-key .sw.jn { height: 16px; width: 16px; border-radius: 50%; border: 4px solid #101820; justify-self: center; background: #fff; }
.c24-key p { margin: 4px 0 0; padding-top: 8px; border-top: 1px solid var(--rf-line); color: var(--rf-muted); } .c24-key kbd { font: 700 12px/1 var(--rf-font); border: 1px solid #9aa7b5; border-bottom-width: 2px; border-radius: 4px; padding: 1px 4px; background: #fff; color: var(--rf-fg); }
/* messages from the kernel (the outcome of a choice, a skill queued) wait on the bare paper just under the sign, one at a time, instead of sitting on the stations at the bottom */
.rf-toast { left: var(--c24-tx, 12px) !important; top: var(--c24-ty, 450px) !important; bottom: auto !important; transform: none !important; max-width: min(420px, 90%); } .rf-toast:has(~ .rf-toast) { display: none; }
/* the sign that hangs above the map */
.c24-board { position: absolute; z-index: 10; display: flex; flex-direction: column; background: #fff; border: 2px solid #101820; border-radius: 9px; box-shadow: 0 12px 30px rgba(16, 24, 32, .2); transition: left .34s cubic-bezier(.3, .8, .2, 1), width .3s cubic-bezier(.3, .8, .2, 1), height .26s cubic-bezier(.3, .8, .2, 1); --bc: #0a5db8; --bt: #fff; --hc: #0a5db8; }
.c24-board.big .c24-notch { display: none; } .c24-notch { position: absolute; bottom: -12px; width: 0; height: 0; border: 10px solid transparent; border-top: 11px solid #101820; border-bottom: 0; transition: left .34s cubic-bezier(.3, .8, .2, 1); }
.c24-bh { flex: none; display: flex; align-items: center; gap: 12px; padding: 0 14px; height: 50px; background: var(--bc); color: var(--bt); border-radius: 6px 6px 0 0; transition: background-color .25s; }
.c24-bullet { flex: none; display: grid; place-items: center; width: 32px; height: 32px; border-radius: 50%; background: #fff; color: var(--hc); font: 800 16px/1 var(--rf-font); border: 3px solid rgba(0, 0, 0, .18); }
.c24-bt { display: flex; flex-direction: column; min-width: 0; flex: 1; } .c24-bt h2 { font: 800 21px/1.1 var(--rf-font); letter-spacing: -.01em; white-space: nowrap; } .c24-bt span { font-size: 12.5px; opacity: .92; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.c24-tag { flex: none; padding: 4px 11px; border-radius: 999px; background: rgba(255, 255, 255, .95); color: #101820; font: 700 13px/1.1 var(--rf-font); }
.c24-bb { flex: 1; min-height: 0; display: flex; flex-direction: column; animation: c24-in .18s ease-out; } @keyframes c24-in { from { opacity: .2; } }
.c24-pin { flex: none; position: relative; padding: 0 16px 10px; }
.c24-cw { flex: 1; position: relative; min-width: 0; min-height: 0; display: flex; flex-direction: column; }
.c24-col:focus-visible { outline-offset: -3px; }
.c24-col { flex: 1; min-width: 0; min-height: 0; overflow: auto; overflow-wrap: anywhere; padding: 10px 16px 14px; font-size: 13.5px; line-height: 1.45; }
/* one scroll area per sign. When there is more below, the text fades out above a cue bar that takes its own row: the cue never sits on top of a word */
.c24-cw.snug > .c24-col { overflow-y: hidden; }
.c24-cw.more > .c24-col { -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 26px), transparent); mask-image: linear-gradient(to bottom, #000 calc(100% - 26px), transparent); }
.c24-mr { flex: none; display: flex; align-items: center; justify-content: center; gap: 5px; width: 100%; height: 26px; border-top: 1px solid var(--rf-line); background: var(--rf-wash); color: #101820; font: 700 12.5px/1 var(--rf-font); } .c24-mr[hidden] { display: none; } .c24-mr:hover { background: #101820; color: #fff; }
.c24-two2 { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } .c24-two2 > div { min-width: 0; } .c24-two2 > div:first-child { padding-right: 16px; } .c24-two2 > div:last-child { padding-left: 16px; border-left: 1px solid var(--rf-line); }
.c24-col code, .c24-two code { overflow-wrap: anywhere; word-break: break-word; font-size: 12px; } .c24-col .rf-dl code, .c24-col .rf-sl code { font-size: inherit; overflow-wrap: normal; word-break: normal; }
/* long diff lines wrap inside the sign instead of being cut off at its edge */
.c24-col .rf-dl, .c24-col .rf-sl { white-space: pre-wrap; } .c24-col .rf-dl code, .c24-col .rf-sl code { white-space: pre-wrap; overflow: visible; overflow-wrap: anywhere; }
.c24-col .rf-tag, .c24-col .rf-diff-status, .c24-col .rf-diff-partial, .c24-col .rf-skill-mono, .rf-pop .rf-skill-mono, .c24-dec .rf-opt-l em, .rf-model-row em, .c24-icp .rf-msg-w { font-size: 12px; }
.c24-col .rf-test-n { overflow-wrap: anywhere; min-width: 0; }
.c24-col h3 { font: 700 13.5px/1.3 var(--rf-font); color: var(--hc); margin: 12px 0 5px; } .c24-col h3:first-child { margin-top: 0; } .c24-col h3 em { font-style: normal; font-weight: 500; color: var(--rf-muted); margin-left: 6px; font-size: 12.5px; }
.c24-col p { margin: 0 0 6px; } .c24-keeps { color: var(--rf-fg); } .c24-lede { font-size: 15.5px; font-weight: 600; line-height: 1.3; } .c24-muted, .c24-none { color: var(--rf-muted); } .c24-last { padding: 6px 9px; background: var(--rf-wash); border-left: 3px solid var(--hc); border-radius: 3px; }
.c24-evs { display: grid; gap: 3px; } .c24-evs li { display: grid; grid-template-columns: 44px minmax(0, 1fr); gap: 8px; font-size: 13px; } .c24-evs span { overflow-wrap: anywhere; } .c24-evs time { color: var(--rf-muted); font-variant-numeric: tabular-nums; font-family: var(--rf-mono); font-size: 12.5px; }
.c24-files li { display: flex; gap: 8px; align-items: baseline; padding: 3px 0; border-bottom: 1px solid var(--rf-wash2); font-size: 12.5px; } .c24-files code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; font-size: 12px; } .c24-files span { color: var(--rf-muted); white-space: nowrap; } .c24-files .a { color: var(--rf-ok); font-weight: 700; } .c24-files .d { color: var(--rf-bad); font-weight: 700; }
.c24-sk { display: grid; gap: 7px; } .c24-sk li { display: grid; grid-template-columns: 30px 1fr; gap: 8px; align-items: start; } .c24-sk b { display: block; font-size: 13px; } .c24-sk span { color: var(--rf-muted); font-size: 12.5px; line-height: 1.35; } .c24-sk .c24-skn { display: block; text-align: left; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: #b4c0ce; } .c24-sk div > span { display: block; }
.c24-evv { border: 2px solid #f5c400; border-radius: 7px; padding: 9px 11px; background: #fffdf2; margin-bottom: 8px; } .c24-evv h3 { margin-top: 0; color: #5c4700; } .c24-evv .rf-tests { margin-top: 4px; }
.c24-ba { padding: 6px 9px; border-radius: 5px; margin: 5px 0; font-size: 13px; } .c24-ba.bad { background: var(--rf-del); } .c24-ba.good { background: var(--rf-add); } .c24-ba.none { background: var(--rf-wash2); color: var(--rf-muted); } .c24-ba b { display: block; font-size: 12.5px; }
.c24-lk { color: #0a5db8; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; font-size: 13px; } .c24-lk:hover { color: #08407f; }
.c24-q { font: 700 17px/1.27 var(--rf-font); margin: 0 0 6px; } .c24-badge { display: inline-block; padding: 2px 9px; border-radius: 4px; font: 800 12.5px/1.3 var(--rf-font); background: #101820; color: #fff; margin-bottom: 8px; } .c24-badge.soon { background: #f5b400; color: #111; } .c24-badge.ok { background: #17764a; }
.c24-dec { border: 2px solid #f5b400; border-radius: 7px; padding: 9px 11px; background: #fffaf0; margin-bottom: 9px; } .c24-dec h3 { margin-top: 0; color: #6b4a00; } .c24-dq { font-weight: 700; margin-bottom: 6px; } .c24-dec .rf-opt { display: block; padding: 5px 10px; line-height: 1.3; } .c24-dec .rf-opt-l, .c24-dec .rf-opt-h { display: inline; } .c24-dec .rf-opt-h { margin-left: 7px; } .c24-dec .rf-options { gap: 5px; margin-top: 6px; }
.c24-exits { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.c24-exit { display: grid; grid-template-columns: 38px 1fr; grid-template-rows: auto auto; gap: 4px 9px; align-items: center; padding: 6px 9px 7px 6px; border: 2px solid var(--xc); border-radius: 8px; background: #fff; text-align: left; min-width: 0; }
.c24-exit:hover, .c24-exit:focus-visible { background: color-mix(in srgb, var(--xc) 10%, #fff); } .c24-exit.go { --xc: #17764a; } .c24-exit.re { --xc: #a35f00; } .c24-exit.sc { --xc: #b3262b; }
.c24-xg { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 6px; background: var(--xc); color: #fff; } .c24-xt { display: flex; flex-direction: column; min-width: 0; line-height: 1.22; } .c24-xt i { font: 700 12.5px/1.2 var(--rf-font); color: var(--xc); font-style: normal; } .c24-xt b { font-size: 14px; } .c24-xt b em { display: block; font-style: normal; font-weight: 700; font-size: 12px; color: var(--rf-muted); }
.c24-exit { position: relative; } .c24-xh { grid-column: 1 / -1; font-size: 12.5px; line-height: 1.3; color: var(--rf-muted); }
.c24-exit.on { background: var(--xc); } .c24-exit.on .c24-xg { background: #fff; color: var(--xc); } .c24-exit.on .c24-xt i, .c24-exit.on .c24-xt b, .c24-exit.on .c24-xh, .c24-exit.on .c24-xt b em { color: #fff; }
.c24-two.jt { grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 18px; } .c24-two.jt.solo { grid-template-columns: 1fr; }
.c24-ans { margin: 0; padding: 7px 10px; border-radius: 6px; border-left: 4px solid var(--xc, #101820); background: color-mix(in srgb, var(--xc, #101820) 9%, #fff); font-size: 13.5px; line-height: 1.4; } .c24-ans .c24-lk { margin-left: 6px; white-space: nowrap; }
.c24-col .rf-checklist { gap: 2px; margin: 0; } .c24-col .rf-checklist li { line-height: 1.3; } .c24-col .rf-checklist li b { font-weight: 700; }
.c24-fine { margin: 8px 0 0; color: var(--rf-muted); font-size: 12.5px; line-height: 1.35; }
.c24-tabs { display: flex; gap: 4px; margin: -10px 0 10px; padding-top: 10px; border-bottom: 2px solid #101820; position: sticky; top: -10px; z-index: 3; background: #fff; } .c24-tabs button { padding: 5px 13px; font-weight: 700; font-size: 13px; border-radius: 6px 6px 0 0; color: var(--rf-muted); } .c24-tabs button[aria-selected="true"] { background: #f5c400; color: #101820; } .c24-tabs button:hover:not([aria-selected="true"]) { background: var(--rf-wash2); }
.c24-two { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; } .c24-two > div { min-width: 0; } .c24-kind { display: inline-block; font-size: 12px; font-weight: 700; padding: 0 6px; border-radius: 3px; background: var(--rf-wash2); margin-right: 6px; } .c24-kind.fact { background: #dcefe3; color: #17513a; } .c24-kind.hypothesis { background: #fff1cc; color: #5e4300; } .c24-kind.rejected { background: #f6dcd7; color: #7a2218; }
.c24-bf { position: relative; flex: none; display: flex; align-items: center; gap: 8px; padding: 0 12px; height: 38px; border-top: 1px solid var(--rf-line); background: var(--rf-wash); border-radius: 0 0 7px 7px; font-size: 12.5px; }
.c24-nav { white-space: nowrap; display: inline-flex; align-items: center; gap: 4px; padding: 4px 10px; border: 1.5px solid #101820; border-radius: 6px; background: #fff; font-weight: 700; font-size: 13px; } .c24-nav:hover { background: #101820; color: #fff; } .c24-nav[disabled] { opacity: .35; pointer-events: none; }
.c24-follow { white-space: nowrap; padding: 4px 11px; border-radius: 6px; background: #0a5db8; color: #fff; font-weight: 700; font-size: 13px; } .c24-follow:hover { background: #08407f; } .c24-follow.on { background: transparent; color: var(--rf-muted); font-weight: 600; pointer-events: none; }
.c24-bigb { white-space: nowrap; display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border-radius: 6px; color: #101820; font-weight: 700; font-size: 13px; background: #fff; border: 1.5px solid #8c98a6; } .c24-bigb:hover, .c24-bigb[aria-pressed="true"] { background: #101820; color: #fff; border-color: #101820; }
.c24-na3 { margin-left: auto; display: flex; align-items: center; gap: 6px; color: var(--rf-muted); font-size: 12.5px; white-space: nowrap; }
.c24-na3 button { padding: 0 7px; border: 1px dashed #56616d; border-radius: 4px; color: #44505e; font: 600 12px/1.55 var(--rf-font); }
/* the reason hangs below the sign, over bare paper, so it never covers a button or a word of the sign */
.c24-na3 button::after { content: attr(data-why); display: none; position: absolute; right: 0; top: calc(100% + 12px); width: 240px; padding: 7px 10px; border-radius: 6px; background: #101820; color: #fff; font: 500 12.5px/1.3 var(--rf-font); text-align: left; white-space: normal; box-shadow: 0 6px 18px rgba(16, 24, 32, .3); z-index: 6; }
.c24-na3 button:hover::after, .c24-na3 button:focus-visible::after { display: block; }
.c24-board.big .c24-na3 button::after { top: auto; bottom: calc(100% + 9px); }
.c24-strip { position: absolute; left: 50%; transform: translateX(-50%); bottom: 12px; z-index: 12; display: none; align-items: center; gap: 7px; padding: 8px 14px 8px 11px; border-radius: 8px; background: #101820; color: #fff; font: 700 13px/1.2 var(--rf-font); box-shadow: 0 4px 14px rgba(16, 24, 32, .3); } .c24-strip:hover { background: #0a5db8; }
.c24-big .c24-strip { display: inline-flex; }
.c24-svg, .c24-nodes, .c24-key { transition: opacity .25s; } .c24-big .c24-svg, .c24-big .c24-nodes, .c24-big .c24-key { opacity: .16; pointer-events: none; }
.c24-hint { color: var(--rf-muted); font-size: 12.5px; white-space: nowrap; }
.c24-hint kbd { font: 700 12px/1 var(--rf-font); border: 1px solid #9aa7b5; border-bottom-width: 2px; border-radius: 4px; padding: 1px 4px; background: #fff; }
/* intercom */
.c24-ic { position: absolute; right: 18px; bottom: 14px; z-index: 30; }
/* the intercom opens in the top right corner, beside the sign, over empty paper: the sign makes room for it, so no station, line or decision is ever covered */
.c24-icp { position: absolute; right: 12px; top: 88px; z-index: 30; width: 320px; height: 300px; }
.c24-icb { display: flex; align-items: center; gap: 8px; padding: 7px 14px 7px 9px; border-radius: 999px; background: #0c3d78; color: #fff; font: 700 13px/1 var(--rf-font); box-shadow: 0 2px 8px rgba(0, 0, 0, .25); } .c24-icb:hover, .c24-icb[aria-expanded="true"] { background: #0a5db8; }
.c24-icb i { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: #fff; color: #0c3d78; } .c24-icb em { font: 700 12px/1 var(--rf-font); background: #ffc233; color: #111; border-radius: 9px; padding: 2px 6px; font-style: normal; } .c24-icb em[hidden] { display: none; }
.c24-icp { display: flex; flex-direction: column; background: #fff; border: 2px solid #0c3d78; border-radius: 9px; box-shadow: 0 14px 34px rgba(16, 24, 32, .28); overflow: hidden; } .c24-icp[hidden] { display: none; }
.c24-ich { display: flex; align-items: center; gap: 8px; padding: 8px 10px 8px 12px; background: #0c3d78; color: #fff; } .c24-ich b { font-size: 14px; } .c24-ich span { flex: 1; font-size: 12px; opacity: .9; } .c24-ich button { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 6px; } .c24-ich button:hover { background: rgba(255, 255, 255, .2); }
.c24-ict { flex: 1; min-height: 0; overflow: auto; padding: 10px 12px; } .c24-icp .rf-chatform { padding: 8px 10px; border-top: 1px solid var(--rf-line); }
@container rf (max-width: 1500px) { .c24-svc { display: none; } }
@container rf (max-width: 1250px) {
  .c24-bw { padding: 0 12px; } .c24-brand span { display: none; } .c24-svc { display: none; } .c24-row { gap: 10px; padding: 0 12px; font-size: 15px; } .c24-rt { font-size: 15px; min-width: 128px; } .c24-sst [data-rf="step"] { font-size: 12.5px; } .c24-row .rf-status { font-size: 15.5px; }
  .c24-need { width: 306px; margin-right: 8px; } .c24-nt span { font-size: 12.5px; } .c24-sks small { display: none; } .c24-tt small { display: none; }
}
/* the sign is also compacted when the window is short, not only when it is narrow */
@container rf (max-width: 1250px) or (max-height: 840px) {
  .c24-key { padding: 8px 12px 8px; top: 86px; } .c24-key li { margin-bottom: 3px; } .c24-key .c24-kh { margin-bottom: 5px; } .c24-key p { padding-top: 5px; margin-top: 2px; }
  .c24-bh { height: 42px; } .c24-bt h2 { font-size: 18px; } .c24-bt span { display: none; } .c24-bullet { width: 28px; height: 28px; font-size: 14px; } .c24-col { padding: 6px 13px 6px; font-size: 13px; } .c24-bf { height: 34px; } .c24-exit { padding: 3px 8px 3px 4px; gap: 2px 8px; } .c24-xg { width: 30px; height: 30px; } .c24-exit { grid-template-columns: 30px 1fr; } .c24-q { font-size: 15px; line-height: 1.2; margin-bottom: 4px; } .c24-pin { padding: 0 13px 5px; } .c24-col .c24-muted { line-height: 1.35; } .c24-two.jt { grid-template-columns: minmax(0, .9fr) minmax(0, 1.2fr); gap: 12px; } .c24-col .rf-checklist { font-size: 12.5px; } .c24-col .rf-checklist li { line-height: 1.25; }
  .c24-nodes .c24-rd .rf-skill-mono { width: 24px; height: 24px; } .c24-rds { gap: 5px; }
  .c24-dec { padding: 6px 10px 7px; margin-bottom: 4px; } .c24-dec .rf-opt { padding: 3px 9px; } .c24-dec .rf-options { gap: 4px; margin-top: 4px; } .c24-dq { margin-bottom: 3px; }
  /* on a smaller window the exit has no room for its explanation, so while you point at it (or tab to it) the explanation takes the place of its name inside the same button: nothing is covered and nothing moves */
  .c24-xh { display: none; position: absolute; left: 44px; right: 8px; top: 0; bottom: 0; align-items: center; z-index: 2; color: var(--rf-fg); }
  .c24-exit:hover .c24-xt, .c24-exit:focus-visible .c24-xt { visibility: hidden; } .c24-exit:hover .c24-xh, .c24-exit:focus-visible .c24-xh { display: flex; }
}
@media (prefers-reduced-motion: reduce) { .c24-board, .c24-notch, .c24-svg, .c24-nodes, .c24-key { transition: none; } .c24-train.live, .c24-svg .pv { animation: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, store = ctx.store;
    var C = { blue: '#0a5db8', red: '#d1383d', grey: '#7b8794', green: '#1c9a5b', yellow: '#f5c400', ink: '#101820' };
    var DW = 1440, DH = 900, TOPH = 76, DY = 10;

    /* ---------- geometry (design space 1440 x 900, scaled uniformly so every angle stays 0 / 45 / 90) ---------- */
    var R42 = [[100, 735], [185, 650], [405, 650], [480, 575], [700, 575], [775, 500], [995, 500], [1230, 735], [1350, 735]];
    var R41 = [[100, 735], [165, 800], [455, 800]], R41G = [[455, 800], [700, 800]];
    var MAIN = [[36, 735], [1230, 735]], DEPOT = [[780, 735], [845, 800], [1150, 800]];
    var NODES = {
      b: { x: 100, y: 735, side: 'ul' }, s1: { x: 255, y: 650, side: 'below' }, s2: { x: 365, y: 650, side: 'below' }, s3: { x: 545, y: 575, side: 'below' }, s4: { x: 655, y: 575, side: 'below' },
      s5: { x: 840, y: 500, side: 'above' }, s6: { x: 950, y: 500, side: 'above' }, s7: { x: 1105, y: 610, side: 'upright' }, j: { x: 1230, y: 735, side: 'tb' }, t: { x: 1350, y: 735, side: 'above' },
      ev: { x: 950, y: 610, side: 'hub' }, o1: { x: 230, y: 800, side: 'below' }, o2: { x: 320, y: 800, side: 'below' }, o3: { x: 410, y: 800, side: 'below' }, ob: { x: 455, y: 800, side: 'r' },
      tag42: { x: 200, y: 614, side: 'r' }, tag41: { x: 190, y: 768, side: 'r' }, bl: { x: 478, y: 772, side: 'r' }, dh: { x: 872, y: 764, side: 'r' },
      d0: { x: 915, y: 800, side: 'dep' }, d1: { x: 1020, y: 800, side: 'dep' }, d2: { x: 1125, y: 800, side: 'dep' }
    };
    var SK = { 3: ['test-first'], 4: ['minimal-diff', 'minor-units', 'docs-sync', 'no-side-effects'], 5: ['no-side-effects'] };
    var ORDER = ['b', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 'j', 't'], OLD = ['b', 'o1', 'o2', 'o3', 'ob'];
    var LINEC = function (id) { return /^o/.test(id) ? C.red : (id === 'ev' ? C.yellow : (/^s/.test(id) ? C.blue : C.grey)); };
    var TAGS = { done: 'Done', current: 'In progress', stopped: 'Stopped here', pending: 'Waiting', notreached: 'Not reached' };
    function dist(a, b) { var dx = a[0] - b[0], dy = a[1] - b[1]; return Math.sqrt(dx * dx + dy * dy); }
    var LEN = [0]; for (var li = 1; li < R42.length; li++) LEN[li] = LEN[li - 1] + dist(R42[li - 1], R42[li]);
    function lenOf(x, y) {
      for (var i = 1; i < R42.length; i++) {
        var a = R42[i - 1], b = R42[i], l = dist(a, b), cr = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]);
        if (Math.abs(cr / l) < 1.5) { var t = ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / (l * l); if (t >= -0.01 && t <= 1.01) return LEN[i - 1] + t * l; }
      }
      return 0;
    }
    function ptAt(L) {
      for (var i = 1; i < R42.length; i++) if (L <= LEN[i] || i === R42.length - 1) { var a = R42[i - 1], b = R42[i], t = Math.max(0, Math.min(1, (L - LEN[i - 1]) / (LEN[i] - LEN[i - 1]))); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
      return R42[0];
    }
    function between(a, b) { var p = [ptAt(a)]; for (var i = 1; i < R42.length; i++) if (LEN[i] > a + .5 && LEN[i] < b - .5) p.push(R42[i]); p.push(ptAt(b)); return p; }
    var SL = {}; ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 'j', 't'].forEach(function (k) { SL[k] = lenOf(NODES[k].x, NODES[k].y); });
    var s = 1, ox = 0, oy = 0, W = DW, H = DH, cp = false;
    function T(p) { return [ox + p[0] * s, oy + (p[1] + DY) * s]; }
    function fp(p) { return (Math.round(p[0] * 10) / 10) + ' ' + (Math.round(p[1] * 10) / 10); }
    function rp(P, r) {
      var d = 'M' + fp(P[0]);
      for (var i = 1; i < P.length - 1; i++) {
        var a = P[i - 1], b = P[i], c = P[i + 1], l1 = dist(a, b), l2 = dist(b, c); if (l1 < .01 || l2 < .01) continue;
        var rr = Math.min(r, l1 / 2, l2 / 2);
        d += ' L' + fp([b[0] + (a[0] - b[0]) * rr / l1, b[1] + (a[1] - b[1]) * rr / l1]) + ' Q' + fp(b) + ' ' + fp([b[0] + (c[0] - b[0]) * rr / l2, b[1] + (c[1] - b[1]) * rr / l2]);
      }
      return d + ' L' + fp(P[P.length - 1]);
    }
    function pathD(pts) { return rp(pts.map(T), 24 * s); }

    /* ---------- state ---------- */
    var sel = null, lastSc = '', evTab = 'checks', preview = -1, icOpen = false, curL = -1, offAnim = null, lastSel = '', lastSig = '', vcur = null;
    var big = false, bigAuto = false, popRec = null, topCache = '', lastTid = '', seen = -1, seenSc = '', boardW = 0, boardH = 0, ELP = '\u0001';
    var keyOpen = false, keyUser = false, tipX = 0;
    var reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

    /* ---------- shell ---------- */
    root.innerHTML = '<div class="c24-top"></div><svg class="c24-svg" aria-hidden="true"></svg>' +
      '<section class="c24-board" aria-live="polite"><i class="c24-notch"></i><header class="c24-bh"></header><div class="c24-bb"></div><footer class="c24-bf"></footer></section>' +
      '<div class="c24-nodes" role="group" aria-label="Map of run 42, run 41 and main"></div>' +
      '<aside class="c24-key" aria-label="How to read the map"></aside>' +
      '<button type="button" class="c24-strip" data-c24-big="0">' + icon('collapse', 15) + 'Show the whole map</button>' +
      '<section class="c24-icp" id="c24-icp" hidden aria-label="Intercom"><header class="c24-ich"><b>Intercom</b><span>Replies are simulated</span><button type="button" data-c24-ic aria-label="Close the intercom">' + icon('x', 15) + '</button></header><div class="c24-ict"></div>' + ui.chatForm('Ask over the intercom') + '</section>' +
      '<div class="c24-ic"><button type="button" class="c24-icb" data-c24-ic aria-expanded="false" aria-controls="c24-icp"><i>' + icon('chat', 15) + '</i>Intercom<em hidden></em></button></div>';
    var svg = root.querySelector('.c24-svg'), nodesEl = root.querySelector('.c24-nodes'), top = root.querySelector('.c24-top'), board = root.querySelector('.c24-board'), notch = board.querySelector('.c24-notch');
    var bh = board.querySelector('.c24-bh'), bb = board.querySelector('.c24-bb'), bf = board.querySelector('.c24-bf');
    var key = root.querySelector('.c24-key'); key.innerHTML = '<div class="c24-kh"><h3>How to read this map</h3><button type="button" class="c24-kx" data-c24-key aria-label="Hide the map key">' + icon('x', 14) + '</button></div><ul>' +
      [['background:#7b8794', '', '<b>Main.</b> Where Accept lands.'], ['background:#0a5db8', '', '<b>Run #42.</b> Seven stations; the train is the current step.'], ['background:#d1383d', '', '<b>Run #41.</b> The older run, stopped at the buffers.'], ['', 'rd', '<b>Roundel.</b> A skill, where it contributed. Click one.'], ['', 'ev', '<b>Yellow.</b> Evidence, linked to stations 5 to 7.'], ['', 'jn', '<b>Junction.</b> The decision waiting for you. Hover an exit to light up its route.']].map(function (r) { return '<li><i class="sw ' + r[1] + '" style="' + r[0] + '">' + (r[1] === 'rd' ? 'Md' : '') + '</i><span>' + r[2] + '</span></li>'; }).join('') + '</ul><p><kbd>←</kbd> <kbd>→</kbd> ride the line, <kbd>↑</kbd> <kbd>↓</kbd> switch line, <kbd>Space</kbd> follow the train, <kbd>E</kbd> evidence, <kbd>D</kbd> decision, <kbd>Enter</kbd> step into the sign, <kbd>Esc</kbd> back.</p>';
    var icp = root.querySelector('.c24-icp'), ict = root.querySelector('.c24-ict'), icb = root.querySelector('.c24-icb'), trav, jt, pv, lead;
    var train = document.createElement('div'); train.className = 'c24-train'; nodesEl.appendChild(train);
    var bin = document.createElement('div'); bin.className = 'c24-bin'; bin.innerHTML = '<i>' + icon('x', 14) + '</i><span>Scrap</span>'; nodesEl.appendChild(bin);

    var nodeEls = {};
    function mkNode(id) {
      var d = NODES[id], el = document.createElement('div'), isS = /^s\d/.test(id), isO = /^o\d/.test(id);
      el.className = 'c24-node side-' + d.side + (isS ? ' x42' + (/^s[567]$/.test(id) ? ' ix' : '') : '') + (id === 'j' ? ' j' : '');
      el.setAttribute('data-c24-sel', id); el.setAttribute('data-c24-nid', id); el.style.setProperty('--lc', LINEC(id));
      var circle = '';
      if (isS || isO) circle = '<button type="button" class="c24-st" data-c24-id="' + id + '">' + id.slice(1) + '</button>';
      else if (id === 'b') circle = '<button type="button" class="c24-st k-base" data-c24-id="b" aria-label="Project: Tideline Ferry">' + icon('project', 14) + '</button>';
      else if (id === 'j') circle = '<button type="button" class="c24-st k-junc" data-c24-id="j" aria-label="Junction: the decision">' + icon('decision', 17) + '</button><i class="c24-flag"></i>';
      else if (id === 't') circle = '<button type="button" class="c24-st k-main" data-c24-id="t" aria-label="Main, where Accept lands">' + icon('check', 15) + '</button>';
      else if (id === 'ev') circle = '<button type="button" class="c24-st k-hub" data-c24-id="ev" data-rf-open="evidence" aria-label="Evidence interchange">' + icon('evidence', 17) + '</button>';
      else if (id === 'ob') circle = '<button type="button" class="c24-st k-buf" data-c24-id="ob" aria-label="Buffers: run 41 stops here"></button><i class="c24-flag"></i>';
      if (id === 's2') circle += '<i class="c24-flag"></i>';
      el.innerHTML = circle + '<div class="c24-lab' + (/^tag|^bl|^dh/.test(id) ? ' plain' : '') + '"></div>';
      nodesEl.appendChild(el); nodeEls[id] = el;
    }
    Object.keys(NODES).forEach(mkNode);
    nodeEls.tag42.querySelector('.c24-lab').classList.remove('plain'); nodeEls.tag42.querySelector('.c24-lab').classList.add('pill'); nodeEls.tag41.querySelector('.c24-lab').classList.add('pill');
    nodeEls.tag42.setAttribute('data-c24-sel', 'train'); nodeEls.tag41.setAttribute('data-c24-sel', 'o3'); nodeEls.tag41.style.setProperty('--lc', C.red); nodeEls.tag42.style.setProperty('--lc', C.blue);
    nodeEls.dh.removeAttribute('data-c24-sel'); nodeEls.bl.removeAttribute('data-c24-sel'); ['d0', 'd1', 'd2'].forEach(function (k) { nodeEls[k].removeAttribute('data-c24-sel'); });

    /* ---------- layout ---------- */
    function layout() {
      var z = ctx.size(); W = z.w || DW; H = z.h || DH;
      s = Math.min(W / DW, H / DH); ox = (W - DW * s) / 2; oy = H - DH * s; var wasCp = cp; cp = s < .92; root.style.setProperty('--c24-dlw', Math.max(70, Math.min(112, Math.floor(105 * s - 6))) + 'px');
      var lw = 8 + 3 * s;
      var g = '';
      function line(pts, col, w, extra) { return '<path d="' + pathD(pts) + '" fill="none" stroke="' + col + '" stroke-width="' + w + '" stroke-linecap="round" stroke-linejoin="round" ' + (extra || '') + '/>'; }
      g += line(MAIN, C.grey, lw) + line(DEPOT, '#a6b0bb', lw * .72);
      var dEnd = T([1150, 800]); g += '<path d="M' + fp([dEnd[0], dEnd[1] - 11 * s]) + ' L' + fp([dEnd[0], dEnd[1] + 11 * s]) + '" stroke="#7b8794" stroke-width="4" stroke-linecap="round"/>';
      g += line(R42.slice(0, -1), '#b9cfe9', lw, 'stroke-dasharray="' + (14 * s + 4) + ' ' + (9 * s + 3) + '" stroke-linecap="butt"');
      g += line(R41, C.red, lw) + line(R41G, '#e9a9ab', lw * .8, 'stroke-dasharray="10 9" stroke-linecap="butt"');
      [505, 565, 625, 685].forEach(function (x) { var p = T([x, 800]); g += '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="5" fill="#fff" stroke="#e3a3a6" stroke-width="2"/>'; });
      [[[840, 500], [840, 610], [950, 610]], [[950, 500], [950, 610]], [[950, 610], [1105, 610]]].forEach(function (w) {
        var d = 'M' + w.map(function (p) { return fp(T(p)); }).join(' L');
        g += '<path d="' + d + '" fill="none" stroke="#f5c400" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/><path d="' + d + '" fill="none" stroke="#101820" stroke-width="2.4" stroke-dasharray="0.1 7" stroke-linecap="round"/>';
      });
      g += '<path id="c24-jt" fill="none" stroke-width="' + lw + '" stroke-linecap="round"/><path id="c24-trav" fill="none" stroke="' + C.blue + '" stroke-width="' + lw + '" stroke-linecap="round" stroke-linejoin="round"/>';
      g += '<path id="c24-pv" class="pv" fill="none" stroke-width="' + (lw * .55) + '" stroke-linecap="round" stroke-linejoin="round" opacity="0"/><path id="c24-lead" fill="none" stroke="#101820" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round" opacity="0"/>';
      svg.setAttribute('width', W); svg.setAttribute('height', H); svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.innerHTML = g;
      trav = svg.querySelector('#c24-trav'); jt = svg.querySelector('#c24-jt'); pv = svg.querySelector('#c24-pv'); lead = svg.querySelector('#c24-lead');
      Object.keys(nodeEls).forEach(function (id) { var p = T([NODES[id].x, NODES[id].y]); nodeEls[id].style.left = p[0] + 'px'; nodeEls[id].style.top = p[1] + 'px'; });
      var bp = T([1300, 805]); bin.style.left = bp[0] + 'px'; bin.style.top = bp[1] + 'px';
      var bl = nodeEls.b.querySelector('.c24-lab'), bp0 = T([NODES.b.x, NODES.b.y]); bl.style.left = (8 - bp0[0]) + 'px';
      /* the origin plate stays left of the blue line, which leaves the base at 45 degrees: its width follows the base position */
      bl.style.setProperty('--c24-plw', Math.max(100, Math.min(150, Math.round(bp0[0] + 36))) + 'px'); bl.style.setProperty('--c24-bx', Math.round(bp0[0] - 8) + 'px');
      if (vcur) { if (wasCp !== cp) updateNodes(vcur); paintTrain(); paintDyn(vcur); paintKey(); placeBoard(); }
    }

    /* ---------- train and line ---------- */
    function trainId(v) { return v.run.status === 'accepted' ? 't' : (v.scenario === 'running' ? 's4' : (v.scenario === 'interrupted' ? 's5' : 'j')); }
    /* the station the train physically stands on (in ready it waits on the line just before the junction, not on a station) */
    function atId(v) { return v.run.status === 'accepted' ? 't' : (v.scenario === 'running' ? 's4' : (v.scenario === 'interrupted' ? 's5' : '')); }
    function ringTrain() {
      if (!vcur) return;
      var at = atId(vcur), st = at && nodeEls[at] ? nodeEls[at].querySelector('.c24-st') : null, a = root.getRootNode().activeElement, fv = false;
      try { fv = !!(st && a === st && st.matches(':focus-visible')); } catch (e) { /* ignore */ }
      train.classList.toggle('sel', !!at && sel === at); train.classList.toggle('foc', fv && sel !== at); train.classList.toggle('ix', /^s[567]$/.test(at || ''));
    }
    function trainL(v) { return v.run.status === 'accepted' ? SL.t : (v.scenario === 'running' ? SL.s4 : (v.scenario === 'interrupted' ? SL.s5 : SL.j - 62)); }
    function paintTrain() {
      if (!trav || !vcur) return;
      var pts = [R42[0]], L = Math.min(curL, SL.j);
      for (var i = 1; i < R42.length; i++) if (LEN[i] < L) pts.push(R42[i]);
      pts.push(ptAt(L)); trav.setAttribute('d', pathD(pts));
      var p = T(ptAt(curL)); train.style.left = p[0] + 'px'; train.style.top = p[1] + 'px';
    }
    function goTo(L, instant) {
      if (offAnim) { offAnim(); offAnim = null; }
      if (instant || curL < 0 || ctx.static || store.frozen || reduced || Math.abs(L - curL) < 1) { curL = L; paintTrain(); return; }
      var from = curL, steps = Math.max(12, Math.round(Math.abs(L - from) / 8)), k = 0;
      offAnim = ctx.every(16, function () {
        k++; var t = 1 - Math.pow(1 - k / steps, 3); curL = from + (L - from) * t; paintTrain();
        if (k >= steps) { offAnim(); offAnim = null; curL = L; paintTrain(); }
      });
    }
    function paintDyn(v) {
      var acc = v.run.status === 'accepted';
      jt.setAttribute('d', pathD([[1230, 735], [1350, 735]])); jt.setAttribute('stroke', acc ? C.green : '#cfd6de'); jt.setAttribute('stroke-dasharray', acc ? '' : '2 12');
      drawPreview(v); drawLead();
    }
    function drawPreview(v) {
      if (!pv) return; var i = preview, sc = v.scenario, Lt = trainL(v), d = '', col = C.green;
      bin.classList.remove('on'); Object.keys(nodeEls).forEach(function (k) { nodeEls[k].classList.remove('hold'); });
      if (i === 0) { d = pathD(between(Math.min(Lt, SL.j), SL.t)); col = C.green; if (v.run.status === 'accepted') d = ''; }
      else if (i === 1) { var tgt = sc === 'ready' ? SL.s4 : SL.s2, to = sc === 'ready' ? SL.j - 62 : Lt; d = pathD(between(tgt, Math.max(to, tgt + 10)).reverse()); col = '#e08a00'; }
      else if (i === 2) { if (sc === 'running') nodeEls.s6.classList.add('hold'); else { bin.classList.add('on'); d = 'M' + fp(T([1230, 735])) + ' L' + fp(T([1300, 805])); col = C.red; } }
      pv.setAttribute('d', d || 'M0 0'); pv.setAttribute('stroke', col); pv.setAttribute('opacity', d ? '.95' : '0');
    }
    function drawLead() {
      if (!lead || !sel) return; var n = NODES[sel]; if (big || !n || sel === 'ev' || /^tag/.test(sel)) { lead.setAttribute('opacity', 0); return; }
      /* a dotted lead from the notch of the sign down to the stop it describes. It stops above the stop's own label so it never crosses a word,
         and when the sign could not sit right above the stop it takes one 45 degree step sideways */
      var x = ox + n.x * s, y0 = TOPH + 12 + boardH + 12, el = nodeEls[sel], lab = el.querySelector('.c24-lab'), cr = ctx.rectOf(el.querySelector('.c24-st'));
      var y1 = cr.y - 10; if (lab && (n.side === 'above' || sel === 'b')) { var lr = ctx.rectOf(lab); y1 = Math.min(y1, lr.y - 5); }
      var tip = tipX, dx = Math.abs(tip - x), d = 'M' + tip + ' ' + y0 + (dx > 2 ? ' L' + x + ' ' + (y0 + dx) : '') + ' L' + x + ' ' + y1;
      if (y1 <= y0 + dx + 8) { lead.setAttribute('opacity', 0); return; }
      /* a lead that would run through another stop's label or circle is left out: the lit station and the notch already say where the sign points */
      var pts = []; for (var py = y0; py <= y1; py += 5) pts.push([py < y0 + dx ? tip + (x - tip) * ((py - y0) / (dx || 1)) : x, py]);
      var blocked = Object.keys(nodeEls).some(function (id) {
        if (id === sel) return false;
        return ['.c24-lab', '.c24-st'].some(function (q) {
          var e2 = nodeEls[id].querySelector(q); if (!e2 || !e2.offsetWidth) return false; var r2 = ctx.rectOf(e2); if (r2.w <= 1) return false;
          return pts.some(function (pt) { return pt[0] > r2.x - 4 && pt[0] < r2.x + r2.w + 4 && pt[1] > r2.y - 2 && pt[1] < r2.y + r2.h + 2; });
        });
      });
      if (blocked) { lead.setAttribute('opacity', 0); return; }
      lead.setAttribute('d', d); lead.setAttribute('opacity', .85);
    }

    /* ---------- small html helpers ---------- */
    function sk(v, id) { return v.skills.filter(function (x) { return x.id === id; })[0]; }
    function rd(v, id, ghost, dep) {
      var k = sk(v, id); if (!k) return '';
      return '<button type="button" class="rf-skill sm c24-rd' + (ghost ? ' ghost' : '') + (dep ? ' dep' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(id) + '" title="' + esc(k.name) + '" aria-label="' + esc(k.name + (ghost ? ', applied, not yet contributed' : (dep ? ', available' : ''))) + '"><span class="rf-skill-mono">' + esc(k.mono) + '</span></button>';
    }
    function skillRows(v, n) {
      var ids = SK[n]; if (!ids) return '';
      return '<h3>Skills at this station</h3><ul class="c24-sk">' + ids.map(function (id) { var k = sk(v, id); return '<li>' + rd(v, id, false) + '<div><button type="button" class="c24-skn" data-act="skill-info" data-skill="' + esc(id) + '">' + esc(k.name) + '</button><span>' + esc(k.did) + '</span></div></li>'; }).join('') + '</ul>';
    }
    function evList(list) { return list.length ? '<ol class="c24-evs">' + list.map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ol>' : ''; }
    function fileRows(v, onlyWritten) {
      var f = v.files.filter(function (x) { return x.status === 'M' || x.status === 'A' || (!onlyWritten && x.status === 'planned'); });
      return '<ul class="c24-files">' + f.map(function (x) { return '<li><code>' + esc(x.path) + '</code>' + (x.status === 'planned' ? '<span>planned, not written</span>' : '<span><b class="a">+' + x.add + '</b> <b class="d">−' + x.del + '</b>' + (x.isNew ? ' new' : '') + '</span>') + '</li>'; }).join('') + '</ul>';
    }
    /* every outcome says it is simulated, including the few the data words without it ("Confirmed.", "Parked.", "Skipped.") */
    var SIMNOTE = ' (Simulated. Nothing real changed.)';
    function sim(t) { return /simulated/i.test(t) ? t : t + SIMNOTE; }
    function decBlock(d) {
      return '<div class="c24-dec"><h3>Question for you<em>' + (d.blocking ? 'Blocking' : 'Not blocking') + ', ' + esc(d.due.toLowerCase()) + '</em></h3><p class="c24-dq">' + esc(d.question) + '</p>' + ui.options(d).replace(/data-act="answer" data-decision="([^"]+)" data-option="([^"]+)"/g, 'data-act="answer" data-decision="$1" data-option="$2" data-fk="o-$1-$2"').replace(/(<p class="rf-answered"[^>]*>)([^<]*?)( <button)/, function (m, a, t, c) { return a + sim(t) + c; }) + '</div>';
    }
    function naMetrics(v) { return v.metrics.filter(function (m) { return !m.available && /tokens|cost|coverage/.test(m.key); }); }
    var NA_SHORT = { tokens: 'Tokens', cost: 'Cost', coverage: 'Coverage' };
    function naList(v) {
      return '<h3>Not reported</h3><ul class="c24-bl">' + naMetrics(v).map(function (m) { return '<li><b>' + esc(NA_SHORT[m.key]) + ': n/a.</b> ' + esc(m.reason) + '</li>'; }).join('') + '</ul>';
    }
    function lk(attr, text) { return '<button type="button" class="c24-lk" ' + attr + '>' + text + '</button>'; }

    /* ---------- the sign: content for each stop ---------- */
    function proofView(v) {
      var p = v.evidence.proof;
      return '<div class="c24-evv" data-rf="evidence-view"><h3>Proof of fix, first half</h3><p><code>' + esc(p.test) + '</code></p><div class="c24-ba bad"><b>On main</b>' + esc(p.before.detail) + '</div><div class="c24-ba ' + (p.after.recorded ? 'good' : 'none') + '"><b>On the candidate</b>' + esc(p.after.detail) + '</div><p>' + lk('data-c24-ev="proof"', 'Open all the evidence') + '</p></div>';
    }
    function stationBoard(v, n, o) {
      var st = v.steps[n - 1], run = v.run, evs = run.events.filter(function (e) { return e.step === n; }), cur = (n === run.stepNo);
      o.bullet = n; o.title = st.short; o.kicker = st.label; o.tag = TAGS[st.state];
      o.left = '<p class="c24-lede">' + esc(st.note) + '</p>' + (cur ? '<p class="c24-last"><b>Last recorded ' + esc(run.lastRecorded.at) + '.</b> ' + esc(run.lastRecorded.text) + '</p>' : '') +
        '<h3>What was recorded</h3>' + (evs.length ? evList(evs) : '<p class="c24-none">Nothing recorded. ' + (st.state === 'notreached' ? 'The run stopped before this step.' : 'This step has not started.') + '</p>') + (n === 2 ? '<h3>Why the question is open</h3><p class="c24-muted">' + esc(v.decisions[2].why) + '</p>' : '');
      if (n === 1) o.right = '<h3>Asked for</h3><p>' + esc(v.brief.request) + '</p><p>' + lk('data-c24-sel="b"', 'Open the project brief') + '</p>';
      else if (n === 2) o.right = decBlock(v.decisions[2]) + '<h3>Files in the plan</h3>' + fileRows(v, false);
      else if (n === 3) o.right = proofView(v) + skillRows(v, 3);
      else if (n === 4) o.right = '<h3>Files <em>' + esc(v.diff.partial ? 'partial' : 'complete') + '</em></h3>' + fileRows(v, false) + '<p class="c24-muted" style="margin-top:6px">' + esc(v.diff.note) + ' ' + lk('data-c24-ev="diff"', 'Open the diff') + '</p>' + skillRows(v, 4);
      else if (n === 5) { var c = v.evidence.checks; o.right = '<div class="c24-evv" data-rf="evidence-view"><h3>Checks</h3><p><b>' + esc(c.candidate.label) + '</b></p><p class="c24-muted">' + esc(c.base.label) + '.</p>' + ui.testRows(v) + '</div>' + skillRows(v, 5); }
      else if (n === 6) { var r = v.evidence.review; o.right = '<div class="c24-evv" data-rf="evidence-view"><h3>Independent review <em>' + esc(r.statusLabel) + '</em></h3><p>' + esc(v.models.reviewer.name) + ' reviews. ' + esc(v.models.reviewerRule) + '</p><p>' + (r.caveat ? '<b>Caveat.</b> ' + esc(r.caveat) : 'Not started. There is no review result and no caveat to show yet.') + '</p></div>'; }
      else {
        var b = v.evidence.behavior, ready = v.scenario === 'ready';
        o.right = '<div class="c24-evv" data-rf="evidence-view"><h3>Candidate <em>' + (ready ? 'ready' : 'not prepared') + '</em></h3><p><code>' + esc(run.branch) + '</code>' + (ready ? ' at <code>' + esc(run.commit) + '</code>' : ' has no candidate commit yet.') + '</p><p>' + esc(v.diff.totals.files) + ' of 6 files, ' + '+' + v.diff.totals.add + ' −' + v.diff.totals.del + '.</p>' +
          '<div class="c24-ba ' + (b.after ? 'good' : 'none') + '"><b>' + (b.after ? 'What a traveler sees now' : 'On the candidate') + '</b>' + (b.after ? esc(b.after.headline) + '. ' + esc(b.after.lines[1]) : esc(b.afterNote)) + '</div><p>' + esc(v.evidence.verdict.text) + ' ' + lk('data-c24-ev="proof"', 'Open all the evidence') + '</p></div>';
      }
      return o;
    }
    function olderBoard(v, n, o) {
      var ol = v.older, st = ol.steps[n - 1], evs = ol.events.slice((n - 1) * 2, n * 2).map(function (e) { return { at: ctx.fmt.clock(e.t * 1000), text: e.text }; });
      o.bc = C.red; o.hc = '#b3262b'; o.bullet = n; o.title = st.short; o.kicker = 'Run #41: ' + ol.title; o.tag = st.state === 'stopped' ? 'Stopped here' : 'Done';
      o.left = '<p class="c24-lede">' + esc(st.label) + '</p><h3>What was recorded</h3>' + evList(evs) + (n === 3 ? '<p class="c24-last" style="--hc:#b3262b"><b>Last recorded.</b> ' + esc(ol.lastRecorded) + '</p>' : '');
      if (n === 3) {
        var d = ol.diff;
        o.right = '<h3>Why it stopped</h3><p>' + esc(ol.cause) + '</p><h3>Half a change to <code>' + esc(d.path) + '</code></h3><div class="rf-diff"><div class="rf-diff-head"><span class="rf-diff-status">Edited</span><code>' + esc(d.path) + '</code><span class="rf-diff-stat"><b class="a">+' + d.add + '</b> <b class="d">−' + d.del + '</b></span><span class="rf-diff-partial">unfinished</span></div>' +
          d.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('') + '</div><p class="c24-muted" style="margin-top:6px">' + esc(ol.evidence) + '</p>';
      } else o.right = '<h3>Model</h3><p>' + esc(ol.model.name) + ' wrote this run. ' + esc(ol.elapsedText) + ' elapsed in total.</p><p class="c24-muted">Nothing to review at this stop. Ride on to the buffers to see where it stopped.</p>';
      return o;
    }
    function buffersBoard(v, o) {
      var ol = v.older;
      o.bc = C.red; o.hc = '#b3262b'; o.bullet = '■'; o.title = 'Buffers'; o.kicker = 'Run #41 ends here'; o.tag = 'Interrupted ' + ol.stoppedAgo;
      o.left = '<p class="c24-lede">' + esc(ol.cause) + '</p><p class="c24-last" style="--hc:#b3262b"><b>Last recorded.</b> ' + esc(ol.lastRecorded) + '</p><p>Half a change to <code>' + esc(ol.diff.path) + '</code> is parked. ' + esc(ol.evidence) + '</p><h3>Why this can wait</h3><p class="c24-muted">' + esc(v.decisions[1].why) + '</p>';
      o.right = decBlock(v.decisions[1]); return o;
    }
    function projectBoard(v, o) {
      var p = v.project;
      o.bc = '#56616d'; o.hc = '#3d4854'; o.bullet = icon('project', 17); o.title = p.name; o.kicker = p.tagline; o.tag = 'main ' + p.baseCommit + ', ' + p.baseChecks + ' checks pass';
      o.left = '<p class="c24-lede">' + esc(v.brief.request) + '</p><h3>Goal</h3><p>' + esc(v.brief.goal) + '</p><h3>Done means</h3><ul class="c24-bl">' + v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><h3>Constraints</h3><ul class="c24-bl">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>';
      o.right = '<h3>Notes the project keeps</h3>' + v.notes.map(function (n) { return '<p><span class="c24-kind ' + n.kind + '">' + n.kind + '</span>' + esc(n.text) + '</p>'; }).join('') + naList(v);
      return o;
    }
    function mainBoard(v, o) {
      var acc = v.run.status === 'accepted', d = v.decisions[0];
      o.bc = '#56616d'; o.hc = '#3d4854'; o.bullet = icon(acc ? 'check' : 'branch', 17); o.title = 'Main'; o.kicker = 'Where Accept lands'; o.tag = acc ? 'Accepted (simulated)' : 'Waiting for you';
      o.left = '<p class="c24-lede">Main is at ' + esc(v.project.baseCommit) + ': ' + esc(v.project.baseSubject) + '.</p><p>' + v.project.baseChecks + ' of ' + v.project.baseChecks + ' checks pass on main. Nothing in this demo moves it.</p>';
      o.right = acc ? '<h3>Accepted (simulated)</h3><p>' + esc(d.answeredOption.consequence) + '</p><p>' + '<button type="button" class="c24-lk" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>'
        : '<h3>What would land here</h3><p>' + (v.scenario === 'ready' ? 'Candidate <code>' + esc(v.run.commit) + '</code> would move main from ' + esc(v.project.baseCommit) + '.' : esc(v.evidence.verdict.text) + ' Nothing can be accepted from this run yet.') + '</p><p>' + lk('data-c24-sel="j"', 'Go to the junction') + '</p>';
      return o;
    }
    /* Exit colour follows consequence, not position: green proceeds, amber re-plans or holds, red only for what destroys work. */
    var EXIT = { running: ['Keep going', 'Re-plan step 4', 'Hold at the signal'], interrupted: ['Rejoin the line', 'Back to the workshop', 'Scrap'], ready: ['To main', 'Back to the workshop', 'Scrap'] };
    var INTENT = { running: ['go', 're', 're'], interrupted: ['go', 're', 'sc'], ready: ['go', 're', 'sc'] };
    var INTENT_C = { go: '#17764a', re: '#a35f00', sc: '#b3262b' };
    var GLYPH = ['<path d="M4 14h18M15 7l7 7-7 7"/>', '<path d="M22 22V13a5 5 0 00-5-5H7M11 3L6 8l5 5"/>', '<path d="M7 7l14 14M21 7L7 21"/>'];
    function junctionBoard(v, o) {
      var d = v.decisions[0], sc = v.scenario, tone = d.answered ? 'ok' : (d.priority === 'now' ? 'now' : 'soon'), ints = INTENT[sc];
      o.bc = tone === 'ok' ? '#17764a' : (tone === 'now' ? '#d1383d' : '#f5b400'); o.bt = tone === 'soon' ? '#111' : '#fff'; o.hc = tone === 'ok' ? '#17764a' : (tone === 'now' ? '#b3262b' : '#7a5200');
      o.bullet = icon('decision', 17); o.title = 'Junction'; o.kicker = 'Where the blue line rejoins Main'; o.tag = d.answered ? 'Answered' : (d.blocking ? 'Blocking' : 'Not blocking');
      var caps = EXIT[sc], glyph = sc === 'running' ? [GLYPH[0], GLYPH[1], '<path d="M10 6v16M18 6v16"/>'] : GLYPH, ai = d.answered ? d.options.map(function (op) { return op.id; }).indexOf(d.answered) : -1;
      /* once answered, the confirmation (with Undo) takes the place of the explanation, so nothing grows and Undo can always be reached */
      var left = '<p class="c24-q">' + esc(d.question) + '</p>' + (d.answered
        ? '<p class="c24-ans" data-rf="answered" style="--xc:' + INTENT_C[ints[ai] || 'go'] + '">' + esc(sim(d.answeredOption.consequence)) + ' <button type="button" class="c24-lk" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>'
        : '<p class="c24-muted">' + (!d.blocking && !d.checklist ? '<b class="c24-keeps">The run keeps going while this waits.</b> ' : '') + esc(d.why) + '</p>');
      /* with no checklist to show, the explanation takes the whole width (and the note that the run keeps going joins it) */
      var right = d.checklist ? (d.blocking ? '' : '<p><b>The run keeps going while this waits.</b></p>') + ui.checklist(d) : '', solo = !right;
      o.one = '<div class="c24-two jt' + (solo ? ' solo' : '') + '"><div>' + left + '</div>' + (solo ? '' : '<div>' + right + '</div>') + '</div>';
      o.pin = '<div class="c24-exits" role="group" aria-label="Exits from the junction">' + d.options.map(function (op, i) {
        var on = d.answered === op.id;
        return '<button type="button" class="c24-exit ' + ints[i] + (on ? ' on' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(op.id) + '" data-exit="' + i + '" data-fk="x' + i + '" aria-pressed="' + on + '" aria-label="' + esc(caps[i] + ': ' + op.label + (op.recommended ? ', recommended' : '')) + '" title="' + esc(op.hint) + '"><span class="c24-xg"><svg width="24" height="24" viewBox="0 0 28 28" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + glyph[i] + '</svg></span><span class="c24-xt"><i>' + esc(caps[i]) + '</i><b>' + esc(op.label) + (op.recommended ? '<em>recommended</em>' : '') + '</b></span><span class="c24-xh">' + esc(op.hint) + '</span></button>';
      }).join('') + '</div>';
      return o;
    }
    function evidenceBoard(v, o) {
      var e = v.evidence, body = '';
      o.bc = C.yellow; o.bt = '#101820'; o.hc = '#5c4700'; o.bullet = icon('evidence', 17); o.title = 'Evidence'; o.kicker = 'Interchange for stations 3, 5, 6 and 7'; o.tag = e.verdict.text.split('.')[0];
      if (evTab === 'checks') body = '<div class="c24-two"><div><p class="c24-lede">' + esc(e.verdict.text) + '</p><p><b>Main.</b> ' + esc(e.checks.base.label) + '.</p><p><b>Candidate.</b> ' + esc(e.checks.candidate.label) + '</p><p class="c24-muted">Showing the 8 checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>' + naList(v) + '</div><div>' + ui.testRows(v) + '</div></div>';
      else if (evTab === 'diff') body = '<p class="c24-muted">' + esc(v.diff.note) + ' Click a roundel to see which skill shaped a hunk.</p>' + ui.diffAll(v, { why: true });
      else body = '<div class="c24-two"><div><h3>Proof of fix <em>' + esc(e.proof.statusLabel) + '</em></h3><p><code>' + esc(e.proof.test) + '</code></p><div class="c24-ba bad"><b>On main</b>' + esc(e.proof.before.detail) + '</div><div class="c24-ba ' + (e.proof.after.recorded ? 'good' : 'none') + '"><b>On the candidate</b>' + esc(e.proof.after.detail) + '</div><h3>Independent review <em>' + esc(e.review.statusLabel) + '</em></h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Not started. No review result exists yet.') + '</p></div>' +
        '<div><h3>What a traveler sees</h3><p class="c24-muted">' + esc(e.behavior.request) + '</p><div class="c24-ba bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(esc).join('<br>') + '</div>' + (e.behavior.after ? '<div class="c24-ba good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(esc).join('<br>') + '</div>' : '<div class="c24-ba none"><b>On the candidate</b>' + esc(e.behavior.afterNote) + '</div>') + '<h3>Safety and scope</h3><p>' + esc(e.safety.label) + '. ' + esc(e.scope.label) + '.</p></div></div>';
      o.one = '<div data-rf="evidence-view"><div class="c24-tabs" role="tablist">' + [['checks', 'Checks'], ['diff', 'Diff, ' + v.diff.totals.files + ' of 6 files'], ['proof', 'Proof and review']].map(function (t) { return '<button type="button" role="tab" data-c24-tab="' + t[0] + '" data-fk="tab-' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>' + body + '</div>';
      return o;
    }
    function boardFor(v, id) {
      var o = { bc: C.blue, bt: '#fff', hc: C.blue, bullet: '', title: '', kicker: '', tag: '', left: '', right: '', one: '', pin: '' };
      if (/^s\d$/.test(id)) return stationBoard(v, +id.slice(1), o);
      if (/^o\d$/.test(id)) return olderBoard(v, +id.slice(1), o);
      return ({ ob: buffersBoard, j: junctionBoard, t: mainBoard, ev: evidenceBoard, b: projectBoard })[id](v, o);
    }
    function nameOf(v, id) {
      if (id === 'b') return v.project.name; if (id === 'j') return 'Junction'; if (id === 't') return 'Main'; if (id === 'ev') return 'Evidence'; if (id === 'ob') return 'Buffers';
      return (/^o/.test(id) ? v.older.steps : v.steps)[+id.slice(1) - 1].short;
    }
    function neighbors(id) {
      if (id === 'ev') return ['s6', 's7']; var L = /^o|^ob/.test(id) ? OLD : ORDER, i = L.indexOf(id);
      return [i > 0 ? L[i - 1] : null, i >= 0 && i < L.length - 1 ? L[i + 1] : null];
    }

    /* ---------- render ---------- */
    function activeKey() { var a = root.getRootNode().activeElement; return a && a.getAttribute ? a.getAttribute('data-fk') : null; }
    function cw(inner) { return '<div class="c24-cw"><div class="c24-col" tabindex="0" data-fk="col" role="region" aria-label="Details of this stop">' + inner + '</div><button type="button" class="c24-mr" data-c24-more data-fk="mr" hidden></button></div>'; }
    function renderBoard(v) {
      var o = boardFor(v, sel), fk = activeKey(), ae0 = root.getRootNode().activeElement, hadFocus = !!(ae0 && board.contains(ae0)), nb = neighbors(sel), tid = trainId(v), skey = sel + '|' + v.scenario + '|' + (sel === 'ev' ? evTab : ''), same = lastSel === skey, col0 = bb.querySelector('.c24-col'), st = col0 ? col0.scrollTop : 0;
      board.setAttribute('data-sel', sel); board.style.setProperty('--bc', o.bc); board.style.setProperty('--bt', o.bt); board.style.setProperty('--hc', o.hc);
      bh.innerHTML = '<span class="c24-bullet">' + o.bullet + '</span><div class="c24-bt"><h2>' + esc(o.title) + '</h2><span>' + esc(o.kicker) + '</span></div><span class="c24-tag">' + esc(o.tag) + '</span>';
      bb.innerHTML = cw(o.one ? o.one : '<div class="c24-two2"><div>' + o.left + '</div><div>' + o.right + '</div></div>') + (o.pin ? '<div class="c24-pin">' + o.pin + '</div>' : '');
      if (same) { var c1 = bb.querySelector('.c24-col'); if (c1) c1.scrollTop = st; }
      /* unavailable metrics: the reason is a visible tooltip on a focusable chip, and plain text in the Checks tab and the project board */
      bf.innerHTML = '<button type="button" class="c24-nav" data-c24-sel="' + (nb[0] || '') + '" data-fk="prev"' + (nb[0] ? '' : ' disabled') + ' aria-label="Previous stop">' + icon('chevron-left', 14) + (nb[0] ? esc(nameOf(v, nb[0])) : 'Start') + '</button>' +
        '<button type="button" class="c24-nav" data-c24-sel="' + (nb[1] || '') + '" data-fk="next"' + (nb[1] ? '' : ' disabled') + ' aria-label="Next stop">' + (nb[1] ? esc(nameOf(v, nb[1])) : 'End') + icon('chevron-right', 14) + '</button>' +
        '<button type="button" class="c24-follow' + (sel === tid ? ' on' : '') + '" data-c24-sel="train" data-fk="follow">' + (sel === tid ? 'Train is here' : 'Follow the train') + '</button>' +
        '<button type="button" class="c24-bigb" data-c24-big="' + (big ? '0' : '1') + '" data-fk="big" aria-pressed="' + big + '" title="' + (big ? 'Shrink the sign and show the map again (Esc)' : 'Grow the sign over the map to read more at once') + '">' + icon(big ? 'collapse' : 'expand', 14) + (big ? 'Smaller sign' : 'Bigger sign') + '</button>' +
        '<span class="c24-na3">' + naMetrics(v).map(function (m) { return '<button type="button" data-why="' + esc(m.reason) + '" aria-label="' + esc(m.label + ': not reported. ' + m.reason) + '">' + esc(NA_SHORT[m.key]) + ' n/a</button>'; }).join('') + '</span>';
      /* focus stays on the control you used. If that control is gone (Undo, a tab that disappeared), it moves to the nearest sensible one instead of falling to the page */
      if (!ctx.static && (fk || hadFocus)) {
        var el = (fk && board.querySelector('[data-fk="' + fk + '"]:not([hidden]):not([disabled])')) || (hadFocus && (board.querySelector('.c24-exit[aria-pressed="true"]') || board.querySelector('.c24-exit') || board.querySelector('.c24-col')));
        if (el) try { el.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
      }
      lastSel = skey; placeBoard();
    }
    /* One scroll area per sign. When the text runs on, a cue bar takes its own row under it: "More below" until the end, then "Back to the top". */
    function flagMore() {
      Array.prototype.forEach.call(bb.querySelectorAll('.c24-cw'), function (w) {
        var c = w.querySelector('.c24-col'), m = w.querySelector('.c24-mr'), room = c.clientHeight + (m.hidden ? 0 : m.offsetHeight), pb = parseFloat(getComputedStyle(c).paddingBottom) || 3, ovf = c.scrollHeight > room + pb, end = c.scrollTop + c.clientHeight >= c.scrollHeight - 3;
        w.classList.toggle('snug', c.scrollHeight > room && !ovf); w.classList.toggle('more', ovf && !end); m.hidden = !ovf; m.setAttribute('data-c24-more', end ? 'top' : 'down');
        var lbl = end ? 'Back to the top ' + icon('chevron-up', 14) : 'More below ' + icon('chevron-down', 14); if (m.getAttribute('data-l') !== lbl) { m.innerHTML = lbl; m.setAttribute('data-l', lbl); }
      });
    }
    function keyIsOpen() { return keyUser ? keyOpen : !cp; }
    function paintKey() {
      var b = top.querySelector('[data-c24-key]'); if (b) b.setAttribute('aria-expanded', keyIsOpen() ? 'true' : 'false');
    }
    function placeBoard() {
      if (!sel) return;
      /* the intercom takes the top right corner while it is open: the sign (and the map key) make room for it */
      var icW = icOpen ? (cp ? 296 : 320) + 12 : 0, hi = W - 12 - icW;
      icp.style.width = (cp ? 296 : 320) + 'px'; icp.style.height = (cp ? 262 : 300) + 'px';
      var topY = TOPH + 12, bw, left, h, need, nx = ox + NODES[sel].x * s, kOpen = keyIsOpen() && !big && !(icOpen && cp), kw = 238, kSide = '';
      board.classList.toggle('big', big); root.classList.toggle('c24-big', big); if (big) nodesEl.setAttribute('inert', ''); else nodesEl.removeAttribute('inert');
      var labTop = 1e9;
      ['s5', 's6'].forEach(function (k) { labTop = Math.min(labTop, ctx.rectOf(nodeEls[k].querySelector('.c24-lab')).y); });
      var defH = Math.max(200, labTop - 8 - topY);
      if (big) { bw = Math.min(1000, hi - 12); left = Math.round(12 + (hi - 12 - bw) / 2); }
      else {
        /* on a smaller window the sign is wide and short, so the line below it stays in view */
        bw = Math.min(cp ? 940 : 800, hi - 12 - (kOpen && (cp || icOpen) ? kw : 0)); left = Math.max(12, Math.min(hi - bw, nx - bw * .3));
        if (kOpen) { if (left - 12 >= kw) kSide = 'l'; else if (!icOpen && W - left - bw - 12 >= kw) kSide = 'r'; else { left = 12 + kw; kSide = 'l'; } }
      }
      /* measure the sign at its natural height (no transition), then put it back where it was so the change can animate.
         Measuring lets the text area grow to its full height, which resets its scroll position, so that is saved and put back. */
      var col = bb.querySelector('.c24-col'), st0 = col ? col.scrollTop : 0;
      Array.prototype.forEach.call(bb.querySelectorAll('.c24-mr'), function (m) { m.hidden = true; });
      board.style.transition = 'none'; board.style.width = bw + 'px'; board.style.height = 'auto'; need = board.offsetHeight;
      board.style.width = (boardW || bw) + 'px'; board.style.height = (boardH || need) + 'px'; void board.offsetHeight; board.style.transition = '';
      if (big) h = Math.min(H - topY - 60, Math.max(need, defH + 90));
      else h = defH; /* the sign never grows over the labels of stations 5 and 6: what does not fit scrolls, under one cue */
      key.style.display = kOpen ? '' : 'none'; key.style.left = (kSide === 'r' ? W - 226 - 12 : 12) + 'px';
      boardW = bw; boardH = h; var shellEl = root.parentNode; if (shellEl && shellEl.style) { shellEl.style.setProperty('--c24-ty', (topY + h + 24) + 'px'); shellEl.style.setProperty('--c24-tx', (kOpen && kSide !== 'r' ? 12 + kw + 12 : 12) + 'px'); }
      board.style.width = bw + 'px'; board.style.left = left + 'px'; board.style.top = topY + 'px'; board.style.height = h + 'px';
      if (col) col.scrollTop = st0;
      var nl = Math.max(12, Math.min(bw - 36, nx - left - 10)); notch.style.left = nl + 'px'; tipX = left + nl + 10;
      drawLead(); flagMore();
    }
    function labelHtml(v, id) {
      var n = NODES[id], side = n.side, sc = v.scenario, cand = v.evidence.checks.candidate, html = '', name = '', sub = '', rds = '';
      if (/^s\d/.test(id)) {
        var k = +id.slice(1), st = v.steps[k - 1].state, ghostBase = st === 'pending' || st === 'notreached';
        name = v.steps[k - 1].short;
        sub = cp ? [null, '14 files', '6 planned', 'Red on main', sc === 'running' ? 'Writing' : '6 files', sc === 'ready' ? cand.passed + ' pass' : (sc === 'interrupted' ? 'No result' : 'Not run yet'), sc === 'ready' ? 'One caveat' : (sc === 'interrupted' ? 'Not reached' : 'Not started'), sc === 'ready' ? v.run.commit : (sc === 'interrupted' ? 'Not reached' : 'Waiting')][k]
          : [null, 'Read 14 files', '6 files planned', 'Fails on main', sc === 'running' ? 'Writing waitlist.py' : '6 files written', sc === 'ready' ? cand.passed + ' of ' + cand.total + ' pass' : (sc === 'interrupted' ? 'Stopped, no result' : 'Not run yet'), sc === 'ready' ? 'Passed, one caveat' : (sc === 'interrupted' ? 'Not reached' : 'Not started'), sc === 'ready' ? v.run.commit : (sc === 'interrupted' ? 'Not reached' : 'Waiting')][k];
        rds = (SK[k] || []).map(function (id2) { return rd(v, id2, ghostBase || (sc === 'running' && id2 === 'docs-sync')); }).join('');
      } else if (/^o\d/.test(id)) { name = v.older.steps[+id.slice(1) - 1].short; sub = (cp ? ['9 files', 'Checked', 'No result'] : ['Read 9 files', 'Plan checked', 'No result'])[+id.slice(1) - 1]; }
      else if (id === 'b') return '<span class="c24-ln">' + esc(v.project.name) + '</span><span class="c24-gl"><b>Goal:</b> ' + esc(v.brief.goal) + '</span><span class="c24-ls">main ' + esc(v.project.baseCommit) + '</span>';
      else if (id === 'j') { var d = v.decisions[0]; name = 'Junction'; sub = d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon'); }
      else if (id === 't') { name = 'main'; sub = v.run.status === 'accepted' ? 'Accepted (simulated)' : 'Accept lands here'; }
      else if (id === 'ev') { name = 'Evidence'; sub = cand.status === 'pass' ? cand.passed + ' of ' + cand.total + ' checks pass' : (cand.status === 'not_run' ? 'Checks never finished' : 'Checks not run yet'); }
      else if (id === 'tag42') return '<span class="c24-tagpill">Run #42</span>';
      else if (id === 'tag41') return '<span class="c24-tagpill">Run #41</span>';
      else if (id === 'bl') return '<span class="c24-ln">Interrupted ' + esc(v.older.stoppedAgo) + '</span>';
      else if (id === 'dh') return '<span class="c24-ln" style="color:#44505e">Depot: skills not on this run</span>';
      else if (id === 'ob') return '';
      else if (/^d\d/.test(id)) { var av = v.skills.filter(function (x) { return !x.applied; })[+id.slice(1)]; return av ? rd(v, av.id, false, true) + '<span class="c24-ls c24-dl">' + esc(av.name) + '</span>' : ''; }
      var nm = '<span class="c24-ln">' + esc(name) + '</span><span class="c24-ls">' + esc(sub) + '</span>', rr = rds ? '<span class="c24-rds">' + rds + '</span>' : '';
      if (side === 'above') return rr ? '<span class="c24-nrow"><span class="c24-ln">' + esc(name) + '</span>' + rr + '</span><span class="c24-ls">' + esc(sub) + '</span>' : nm;
      return rr + nm;
    }
    function updateNodes(v) {
      Object.keys(nodeEls).forEach(function (id) {
        var el = nodeEls[id], lab = el.querySelector('.c24-lab'), st = '';
        if (/^s\d/.test(id)) st = v.steps[+id.slice(1) - 1].state; else if (/^o\d/.test(id)) st = v.older.steps[+id.slice(1) - 1].state;
        if (st) el.setAttribute('data-state', st);
        var btn = el.querySelector('.c24-st'); if (btn && /^(s|o)\d/.test(id)) btn.setAttribute('aria-label', 'Station ' + id.slice(1) + ', ' + nameOf(v, id) + ', ' + TAGS[st].toLowerCase() + (id[0] === 'o' ? ', run 41' : ', run 42'));
        el.classList.toggle('sel', id === sel); el.classList.toggle('at', id === atId(v)); if (btn) btn.setAttribute('aria-current', id === sel ? 'true' : 'false');
        var html = labelHtml(v, id); if (lab.getAttribute('data-h') !== html) { lab.innerHTML = html; lab.setAttribute('data-h', html); }
      });
      /* depot roundels: toggle "queued" on the live button, so an open skill popover keeps its anchor */
      Array.prototype.forEach.call(root.querySelectorAll('.c24-rd.dep'), function (b) {
        var k = sk(v, b.getAttribute('data-skill')); if (!k) return; var q = !!(k.queued && !k.applied);
        b.classList.toggle('queued', q); b.setAttribute('aria-label', k.name + ', available' + (q ? ', queued for the next run' : ''));
      });
      nodeEls.t.classList.toggle('acc', v.run.status === 'accepted');
      /* main shows a tick only once the (simulated) acceptance has happened */
      var tb = nodeEls.t.querySelector('.c24-st'), tic = v.run.status === 'accepted' ? 'check' : 'branch'; if (tb.getAttribute('data-ic') !== tic) { tb.innerHTML = icon(tic, 15); tb.setAttribute('data-ic', tic); }
      function flag(id, d) { var f = nodeEls[id].querySelector('.c24-flag'); if (!f) return; f.className = 'c24-flag' + (d.answered ? ' ok' : (d.priority === 'now' ? ' now' : '')); f.textContent = d.answered ? '✓' : '!'; f.title = d.answered ? 'Answered' : 'Question waiting for you'; }
      flag('j', v.decisions[0]); flag('ob', v.decisions[1]); flag('s2', v.decisions[2]);
    }
    function topHtml(v) {
      var r = v.run, d = v.decision, o = v.older, acc = r.status === 'accepted', apps = v.skills.filter(function (x) { return x.applied; }), rv = v.models.reviewer;
      var svc = acc ? 'At main' : { running: 'Good service', interrupted: 'Service suspended', ready: 'At the junction' }[v.scenario];
      var stp = 'Step ' + r.stepNo + ' of 7 · ' + r.step.short + (r.step.state === 'stopped' ? ' (stopped)' : '');
      var tone = d.answered ? 'done' : d.priority, lead = d.answered ? 'Answered: ' + d.answeredOption.label : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon');
      /* the model chip names both models: the one that writes and the different one that reviews */
      var mchip = '<button type="button" class="rf-model" data-rf="model" data-act="model-info" aria-haspopup="dialog" aria-label="Model: ' + esc(v.models.active.name) + ' writes, ' + esc(rv.name) + ' reviews"><span class="c24-mn"><span class="rf-model-n">' + esc(v.models.active.name) + '</span><span class="rf-model-r">writes</span></span><span class="c24-mrv">' + esc(rv.name) + ' reviews</span></button>';
      return '<div class="c24-bw"><button type="button" class="c24-brand" data-c24-sel="b"><b>RockFlow</b><span>' + esc(v.project.name) + '</span></button><button type="button" class="c24-keyb" data-c24-key aria-expanded="false" title="How to read this map">' + icon('info', 13) + 'Map key</button></div>' +
        '<div class="c24-rows"><div class="c24-row" style="--lc:' + C.blue + '"><button type="button" class="c24-pill" data-c24-sel="train" title="Run #42: ' + esc(r.title) + '" aria-label="Go to the train, run #42: ' + esc(r.title) + '">#42</button><span class="c24-rt" title="' + esc(r.title) + '">' + esc(r.title) + '</span>' +
        '<span class="c24-sst">' + ui.statusChip(v) + '<span data-rf="step">' + esc(stp) + '</span></span><span class="c24-svc">' + svc + '</span>' +
        '<span class="c24-clk" title="' + (r.clockRunning ? 'Time elapsed since the run started' : (v.scenario === 'interrupted' ? 'The clock stopped at the last heartbeat' : 'Total time')) + '"><b data-rf="elapsed">' + ELP + '</b>' + (v.scenario === 'interrupted' ? '<small>stopped</small>' : '') + '</span>' +
        '<span class="c24-tt" title="The model that writes this run. ' + esc(rv.name) + ' reviews it.">' + mchip + '</span></div>' +
        '<div class="c24-row" style="--lc:' + C.red + '"><button type="button" class="c24-pill" data-c24-sel="o3" title="Run #41: ' + esc(o.title) + '" aria-label="Go to run 41: ' + esc(o.title) + '">#41</button><span class="c24-rt" title="' + esc(o.title) + '">' + esc(o.title) + '</span><span class="c24-st41">Interrupted</span><span class="c24-svc">Part suspended</span><span>' + esc(o.stoppedAgo) + ', step ' + o.stepNo + ', ' + esc(o.elapsedText) + '</span>' +
        '<span class="c24-sks" title="Skills applied to run #42"><small>Skills</small>' + apps.map(function (k) { return rd(v, k.id, false); }).join('') + '</span></div></div>' +
        '<button type="button" class="c24-need t-' + tone + '" data-rf="decision" data-c24-sel="j"><span class="c24-lamp">' + icon('decision', 14) + '</span><span class="c24-nt"><b>' + esc(lead) + (v.pendingCount > 1 ? ', ' + v.pendingCount + ' waiting' : '') + '</b><span>' + esc(d.question) + '</span></span></button>';
    }
    function intercom(v) {
      var n = v.chat.messages.length, last = v.chat.messages[n - 1], em = icb.querySelector('em');
      /* the badge counts replies you have not seen: it starts at nothing, and the open panel keeps it at nothing */
      if (seen < 0 || seenSc !== v.scenario || icOpen) { seen = n; seenSc = v.scenario; }
      var unread = Math.max(0, n - seen);
      em.textContent = unread; em.hidden = !unread; icb.setAttribute('aria-label', 'Intercom' + (unread ? ', ' + unread + ' new' : '')); icb.setAttribute('aria-expanded', icOpen ? 'true' : 'false'); icp.hidden = !icOpen;
      var sig = n + '|' + v.scenario + '|' + (last ? last.text : '');
      if (sig !== lastSig) { ict.innerHTML = ui.chatThread(v); ict.scrollTop = ict.scrollHeight; lastSig = sig; }
    }
    function render(v) {
      vcur = v;
      if (!NODES[sel || '']) sel = null;
      var tid = trainId(v);
      /* switching scenario keeps you where you are, unless you were at the train: then you ride along with it */
      var scChanged = !!lastSc && v.scenario !== lastSc;
      if (v.scenario !== lastSc) { if (!sel || sel === lastTid) sel = tid; lastSc = v.scenario; preview = -1; }
      if (!sel) sel = tid;
      lastTid = tid;
      /* the status board is rebuilt only when it changed, so a popover anchored to the model chip or a roundel keeps its anchor */
      var th = topHtml(v);
      if (th !== topCache) {
        /* if a control in the status board has the keyboard focus, the same control gets it back after the board is redrawn */
        var ae = root.getRootNode().activeElement, back = ae && top.contains(ae) ? (ae.getAttribute('data-skill') ? '[data-act="skill-info"][data-skill="' + ae.getAttribute('data-skill') + '"]' : (ae.getAttribute('data-act') ? '[data-act="' + ae.getAttribute('data-act') + '"]' : (ae.hasAttribute('data-c24-key') ? '[data-c24-key]' : (ae.getAttribute('data-rf') ? '[data-rf="' + ae.getAttribute('data-rf') + '"]' : '[data-c24-sel="' + ae.getAttribute('data-c24-sel') + '"]')))) : '';
        top.innerHTML = th.split(ELP).join(esc(v.run.elapsedText)); topCache = th;
        if (back && !ctx.static) { var nb = top.querySelector(back); if (nb) try { nb.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
      }
      var el = top.querySelector('[data-rf="elapsed"]'); if (el && el.textContent !== v.run.elapsedText) el.textContent = v.run.elapsedText;
      paintKey();
      updateNodes(v);
      var L = trainL(v); goTo(L, curL < 0);
      var tone = v.run.status === 'accepted' ? 'ok' : (v.scenario === 'interrupted' ? 'stop' : (v.scenario === 'ready' ? 'ok' : 'live'));
      train.className = 'c24-train ' + (tone === 'live' ? 'live' : tone); train.innerHTML = (tone === 'stop' ? '<i></i>' : '') + (v.run.status === 'accepted' ? '7' : v.run.stepNo); ringTrain();
      paintDyn(v); renderBoard(v); intercom(v);
      /* a popover that closed because the scenario changed can leave the keyboard on the page body: bring it back to the stop you are at */
      if (scChanged && !ctx.static) { var dd = root.ownerDocument; if (dd.activeElement === dd.body || dd.activeElement === null) refocus(true); }
      /* shared popovers re-open at the middle of the screen after an action: put an open one back beside the thing it describes */
      if (ctx.layer.querySelector('.rf-pop')) ctx.after(0, reanchor);
    }
    function popAnchor() {
      var r = popRec; if (!r) return null;
      var scope = r.host === 'top' ? top : (r.host === 'board' ? board : nodeEls[r.host]); if (!scope) return null;
      return scope.querySelector(r.act === 'model-info' ? '[data-act="model-info"]' : '[data-act="skill-info"][data-skill="' + r.skill + '"]');
    }
    function reanchor() {
      if (!popRec || !ctx.layer.querySelector('.rf-pop')) return;
      var a = popAnchor(); if (popRec.act === 'model-info') ctx.openModel(a); else ctx.openSkill(popRec.skill, a);
    }
    function setBig(b, auto) { big = !!b; bigAuto = !!(b && auto); renderBoard(ctx.view()); }
    /* focus follows the selection: the ring sits on the station the sign describes, never on the one you left */
    function refocus(byKey) {
      if (ctx.static) return;
      var a = root.getRootNode().activeElement, lost = !a || a === root.parentNode || !root.contains(a) || (big && nodesEl.contains(a)), b = nodeEls[sel] && nodeEls[sel].querySelector('.c24-st');
      try {
        if (big) { if (lost) { var t = board.querySelector('[data-c24-tab][aria-selected="true"]') || board.querySelector('.c24-bigb'); if (t) t.focus({ preventScroll: true }); } }
        else if (b && (byKey || lost)) b.focus({ preventScroll: true });
      } catch (e) { /* ignore */ }
    }
    /* open or close the intercom. The sign makes room for it at the right, so nothing on the map is covered. */
    function setIc(open, back) {
      var was = icOpen; icOpen = !!open; intercom(ctx.view()); placeBoard(); if (icOpen && !was) ict.scrollTop = ict.scrollHeight;
      if (ctx.static) return;
      if (icOpen && !was) { ict.scrollTop = ict.scrollHeight; var inp = icp.querySelector('input'); if (inp) inp.focus({ preventScroll: true }); }
      else if (!icOpen && was && (back || icp.contains(root.getRootNode().activeElement))) icb.focus({ preventScroll: true });
    }
    /* Enter on the stop you are already at moves the keyboard into its sign: the exits at the junction, the tabs in the evidence, otherwise the text */
    function enterSign() {
      var t = board.querySelector('.c24-exit[aria-pressed="true"]') || board.querySelector('.c24-exit') || board.querySelector('[data-c24-tab][aria-selected="true"]') || board.querySelector('.c24-col [data-act="answer"]') || board.querySelector('.c24-col');
      if (t) try { t.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
    function select(id, byKey) {
      var v = ctx.view(); if (id === 'train') id = trainId(v); if (!NODES[id] || id === sel) return;
      sel = id; preview = -1;
      if (id === 'ev') { if (!big) { big = true; bigAuto = true; } } else if (big && bigAuto) { big = false; bigAuto = false; }
      updateNodes(v); drawPreview(v); renderBoard(v); refocus(byKey); ringTrain();
    }

    /* ---------- interaction ---------- */
    root.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-act="skill-info"],[data-act="model-info"]') : null;
      if (t) { var nd = t.closest('.c24-node'); popRec = { act: t.getAttribute('data-act'), skill: t.getAttribute('data-skill'), host: t.closest('.c24-top') ? 'top' : (t.closest('.c24-board') ? 'board' : (nd ? nd.getAttribute('data-c24-nid') : '')) }; }
    }, true);
    root.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-c24-ic]') : null;
      if (t) { setIc(!icOpen); return; }
      if (e.target.closest && e.target.closest('[data-c24-key]')) { keyOpen = !keyIsOpen(); keyUser = true; paintKey(); placeBoard(); if (!ctx.static && !keyOpen) { var kb = top.querySelector('[data-c24-key]'); if (kb) kb.focus({ preventScroll: true }); } return; }
      if (e.target.closest && e.target.closest('[data-act]')) return;
      var more = e.target.closest ? e.target.closest('[data-c24-more]') : null;
      if (more) { var c = more.parentNode.querySelector('.c24-col'); if (more.getAttribute('data-c24-more') === 'top') c.scrollTop = 0; else c.scrollTop += Math.max(60, c.clientHeight * .8); flagMore(); return; }
      var bg = e.target.closest ? e.target.closest('[data-c24-big]') : null;
      if (bg) { setBig(bg.getAttribute('data-c24-big') === '1', false); if (!ctx.static && bg.classList.contains('c24-strip')) refocus(true); return; }
      var tab = e.target.closest ? e.target.closest('[data-c24-tab]') : null;
      if (tab) { evTab = tab.getAttribute('data-c24-tab'); renderBoard(ctx.view()); return; }
      var evb = e.target.closest ? e.target.closest('[data-c24-ev]') : null;
      if (evb) { evTab = evb.getAttribute('data-c24-ev'); sel = null; select('ev'); return; }
      var s2 = e.target.closest ? e.target.closest('[data-c24-sel]') : null;
      if (s2 && s2.getAttribute('data-c24-sel')) {
        var want = s2.getAttribute('data-c24-sel'); if (want === 'train') want = trainId(ctx.view());
        if (want === sel && !ctx.static && e.detail === 0 && e.target.closest('.c24-st')) { enterSign(); return; }
        select(want, false);
      }
    });
    function pvFrom(e) {
      var x = e.target.closest ? e.target.closest('[data-exit]') : null, i = x ? +x.getAttribute('data-exit') : -1;
      if (i !== preview) { preview = i; drawPreview(ctx.view()); }
    }
    nodesEl.addEventListener('focusin', ringTrain); nodesEl.addEventListener('focusout', function () { ctx.after(0, ringTrain); });
    bb.addEventListener('scroll', function () { flagMore(); }, true);
    board.addEventListener('transitionend', function (e) { if (e.target === board) { flagMore(); drawLead(); } });
    board.addEventListener('pointerover', pvFrom); board.addEventListener('focusin', pvFrom); board.addEventListener('pointerleave', function () { if (preview !== -1) { preview = -1; drawPreview(ctx.view()); } });
    board.addEventListener('focusout', function (e) { if (!board.contains(e.relatedTarget) && preview !== -1) { preview = -1; drawPreview(ctx.view()); } });
    root.addEventListener('pointerover', function (e) {
      var r = e.target.closest ? e.target.closest('[data-skill]') : null, id = r && r.classList.contains('c24-rd') ? r.getAttribute('data-skill') : '';
      Array.prototype.forEach.call(root.querySelectorAll('.c24-rd'), function (b) { b.classList.toggle('hl', !!id && b.getAttribute('data-skill') === id); });
    });
    ctx.onKey(function (e) {
      if (e.target && /input|textarea/i.test(e.target.tagName)) { if (e.key === 'Escape' && icOpen) { e.preventDefault(); setIc(false, true); } return; }
      if (e.target && e.target.closest && e.target.closest('.rf-pop') && e.key !== 'Escape') return;
      var v = ctx.view(), k = e.key, nb = neighbors(sel);
      /* in the sign, Up and Down scroll the text (the focused text area is a scroller); on the map they switch line */
      if ((k === 'ArrowUp' || k === 'ArrowDown') && e.target && e.target.closest && e.target.closest('.c24-col')) return;
      /* inside the evidence tabs, Left and Right move between tabs (the usual tab pattern) */
      var tb = e.target && e.target.closest ? e.target.closest('[data-c24-tab]') : null;
      if (tb && (k === 'ArrowLeft' || k === 'ArrowRight')) {
        var order = ['checks', 'diff', 'proof'], ti = order.indexOf(evTab) + (k === 'ArrowRight' ? 1 : -1);
        e.preventDefault(); if (ti >= 0 && ti < order.length) { evTab = order[ti]; renderBoard(v); var nt = board.querySelector('[data-c24-tab="' + evTab + '"]'); if (nt) nt.focus({ preventScroll: true }); }
        return;
      }
      if (k === 'ArrowLeft' && nb[0]) { e.preventDefault(); select(nb[0], true); }
      else if (k === 'ArrowRight' && nb[1]) { e.preventDefault(); select(nb[1], true); }
      else if (k === 'ArrowDown') { e.preventDefault(); if (/^s\d/.test(sel)) select('o' + Math.min(3, +sel.slice(1)), true); else if (sel !== 'ob' && !/^o/.test(sel)) select('o3', true); }
      else if (k === 'ArrowUp') { e.preventDefault(); if (/^o\d/.test(sel)) select('s' + sel.slice(1), true); else if (sel === 'ob') select('s5', true); }
      /* Space follows the train from the map; on any other button it keeps its usual job (press it) */
      else if (k === ' ' && !(e.target.closest && e.target.closest('.c24-board,.c24-icp,.c24-top,.c24-key,.c24-ic,.c24-rd,.rf-pop'))) { e.preventDefault(); select('train', true); }
      else if (k === 'Escape') {
        var inBoard = e.target.closest && e.target.closest('.c24-board');
        if (icOpen) { setIc(false, true); } else if (keyUser && keyOpen) { keyOpen = false; paintKey(); placeBoard(); } else if (big) { setBig(false); refocus(true); }
        else if (inBoard) { var sb = nodeEls[sel] && nodeEls[sel].querySelector('.c24-st'); if (sb) sb.focus({ preventScroll: true }); }
        else if (sel !== trainId(v)) select('train', true);
      }
      else if (/^[1-7]$/.test(k)) select('s' + k, true);
      else if (k === 'e' || k === 'E') select('ev', true); else if (k === 'd' || k === 'D' || k === 'Enter' && sel === 'j') select('j', true); else if (k === 'p' || k === 'P') select('b', true);
    });
    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { layout(); }); ro.observe(root); ctx.onDispose(function () { ro.disconnect(); }); }
    layout();
    ctx.subscribe(render);
    if (!ctx.static && !ctx.popup) ctx.after(0, function () { ctx.focus(); });
  }
});
