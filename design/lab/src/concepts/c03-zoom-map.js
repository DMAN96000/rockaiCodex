/* c03 Zoom Map. Family 1, Expandable workspaces.
   Rule: the modules are islands on one chart. Click an island and the camera glides in, the island swaps from a big-type summary to its full detail,
   and every neighbour stays on the chart as a dimmed shape with a travel label at the edge of the frame.
   Return: Esc, the Overview button, scroll down, a click on empty sea, or a click on the minimap. Travel: click a neighbour, arrow keys, or 1 to 6. */
RF.register({
  id: 'c03', n: 3, family: 'expand', name: 'Zoom Map',
  oneLine: 'The modules are islands on a chart. Click one and the camera flies in to its detail while neighbours stay visible at the edges.',
  howItWorks: 'The whole project is one chart with an island per module, each showing a big-type summary. Click an island and the camera glides in: the island swaps to its full detail while the other islands stay as dimmed shapes with travel labels at the frame edge. You can hop sideways to a neighbour without returning, or zoom out with Esc, scroll, the minimap or empty sea.',
  tryThis: [
    'Click the Evidence island. The camera glides in and the one-line summary swaps for the real checks, diff and proof tabs.',
    'While zoomed in, click the dimmed island at the frame edge (or its travel label). The camera hops sideways without going back to the overview.',
    'Zoom out with Esc, by scrolling down, by clicking empty sea, or by clicking the minimap. Arrow keys travel to the nearest island; 1 to 6 jump straight to one.',
    'Click a monogram islet in the Skills lagoon: its description opens without leaving the overview. Zoom into Skills to queue one for the next run.',
    'Zoom into Active run and open Run #41 (or click the small islet below it). The older run opens while the top bar keeps showing the live clock of run #42.'
  ],
  bestFor: 'Seeing where everything stands at a glance, then diving into one module and hopping to its neighbour.',
  tradeoff: 'Every dive is a camera trip, and only one module is ever readable at full size, so comparing two means flying back and forth.',
  visual: 'Nautical chart: pale sea-blue paper, sage, ochre and rose islands, ink-navy type, italic serif place names and coral pins.',
  accent: '#e0614f',
  modules: {
    chat: 'A buoy button at the lower left (or key C) opens a small floating chat panel. Closed by default.',
    model: 'Compass and model chip in the top bar, plus the Model island at the upper left with the full list.',
    skills: 'A lagoon of monogram islets at the top. Click one for its description, or use the Open Skills pin to zoom in for the full list and the next-run toggles.',
    project: 'The large Project island at the left: request, constraints, files and notes when zoomed in.',
    run: 'Active run island at the centre with a seven-harbour route. Step and clock stay in the top bar.',
    evidence: 'Evidence island at the right. Zoom in for the Checks, Diff and Proof tabs.',
    decisions: 'Flag-marked Decisions island at the lower right, plus a coral Needs you button in the top bar.'
  },
  css: `
.rf-root { --rf-bg: #dcebef; --rf-surface: #fcfaf2; --rf-wash: #f2eedd; --rf-wash2: #e7e1ca; --rf-fg: #1d2f44; --rf-muted: #485b70; --rf-line: #c3bda5;
  --rf-accent: #1d2f44; --rf-on-accent: #fcfaf2; --rf-focus: #c8452f; --rf-ok: #2b7549; --rf-warn: #8a5712; --rf-bad: #b3382a; --rf-live: #1f5f9c;
  --rf-add: #dcefd6; --rf-del: #f6dad4; --rf-warn-bg: #f7e8b8; --rf-warn-fg: #5b3f08;
  --rf-font: "Avenir Next", "Segoe UI", Inter, system-ui, sans-serif; --c03-serif: Charter, "Iowan Old Style", "Palatino Linotype", Georgia, serif; --c03-ink: #1d2f44; --c03-coral: #e0614f; --c03-coral-d: #c8452f; }

/* ---------- stage, world, sea ---------- */
.c03-stage { position: absolute; left: 0; right: 0; top: 56px; bottom: 0; overflow: hidden; overflow: clip; background: #dcebef; cursor: default; }
.c03-world { position: absolute; left: 0; top: 0; width: 3120px; height: 1700px; transform-origin: 0 0; transition: transform .5s cubic-bezier(.5, .05, .2, 1); }
.c03-sea { position: absolute; left: 0; top: 0; pointer-events: none; }
.c03-grat line { stroke: #b4d0d9; stroke-width: 2; opacity: .55; }
.c03-loops path { fill: none; stroke: #a9c7d1; stroke-width: 2.5; opacity: .8; }
.c03-waves path { fill: none; stroke: #6f8fa0; stroke-width: 3; stroke-linecap: round; opacity: .5; }
.c03-sh3 { fill: none; stroke: #e4f1f4; stroke-width: 150; stroke-linejoin: round; } .c03-sh2 { fill: none; stroke: #edf6f8; stroke-width: 96; stroke-linejoin: round; } .c03-sh1 { fill: none; stroke: #f6fbfb; stroke-width: 44; stroke-linejoin: round; }
.c03-comp circle { fill: none; stroke: #5d7b8d; stroke-width: 2.5; } .c03-comp .k1 { fill: #1d2f44; } .c03-comp .k2 { fill: #f4efe0; stroke: #1d2f44; stroke-width: 2; stroke-linejoin: round; } .c03-comp .k3 { fill: #e0614f; }
.c03-comp text { font: italic 600 40px var(--c03-serif); fill: #1d2f44; text-anchor: middle; }
.c03-comp { transition: opacity .35s; } .c03-world.has-focus .c03-comp { opacity: .22; }
.c03-rock { fill: #e8dcc0; stroke: #8a8f86; stroke-width: 2.5; }

/* ---------- islands ---------- */
.c03-isle { position: absolute; transition: opacity .35s; --u: calc(1px * var(--c03-k, 1)); }   /* --u = 1px x max(1, 1 / camera scale): small detail type keeps its intended on-screen size */
.c03-shape { position: absolute; left: 0; top: 0; overflow: visible; pointer-events: none; }
.c03-fill { fill: var(--fill); stroke: #4d6a79; stroke-width: 3.5; stroke-linejoin: round; transition: fill .25s; }
.c03-isle[data-isle="skills"] .c03-fill, .c03-isle[data-isle="run41"] .c03-fill { stroke-dasharray: 3 11; stroke-linecap: round; }
.c03-isle[data-isle="run41"] .c03-fill { stroke-dasharray: 16 10; }
.c03-cont { fill: none; stroke: #1d2f44; stroke-width: 2; opacity: .1; }
.c03-isle:not(.is-focus):hover .c03-fill { fill: color-mix(in srgb, var(--fill) 70%, #fff); }
.c03-hit { position: absolute; inset: -6px; z-index: 1; border-radius: 160px; cursor: zoom-in; }
.c03-hit:focus-visible { outline: 5px solid var(--rf-focus); outline-offset: -4px; }
.c03-isle.is-focus .c03-hit { display: none; }
.c03-world.has-focus .c03-isle:not(.is-focus) { opacity: .5; } .c03-world.has-focus .c03-isle:not(.is-focus) .c03-hit { cursor: pointer; }
.c03-world.has-focus .c03-isle:not(.is-focus):hover { opacity: .78; }
.c03-world.has-focus .c03-isle:not(.is-focus) .c03-sum > * { opacity: 0; visibility: hidden; pointer-events: none; transition: opacity .2s, visibility 0s .2s; }
.c03-isle[data-isle="run"] .c03-sum { padding: 44px 84px 34px; gap: 8px; } .c03-isle[data-isle="run41"] .c03-sum { padding: 34px 72px 26px; gap: 6px; } .c03-isle[data-isle="run41"] .c03-name { font-size: 54px; }
.c03-sum, .c03-det { position: absolute; inset: 0; }
.c03-sum { z-index: 2; pointer-events: none; padding: 58px 84px 50px; display: flex; flex-direction: column; gap: 12px; transition: opacity .25s .12s; }
.c03-sum > * { transition: opacity .2s; } .c03-sum .c03-i { pointer-events: auto; }
.c03-isle.is-focus .c03-sum { opacity: 0; visibility: hidden; transition: opacity .18s, visibility 0s .18s; }
.c03-det { z-index: 3; opacity: 0; visibility: hidden; padding: 32px 64px 30px; display: flex; flex-direction: column; font-size: calc(15 * var(--u)); line-height: 1.45; transition: opacity .2s, visibility 0s .2s; }
.c03-isle.is-focus .c03-det { opacity: 1; visibility: visible; transition: opacity .32s .22s, visibility 0s; }

/* summary level of detail: type is big so it stays legible when the world is scaled down */
.c03-name { font: italic 500 64px/1.05 var(--c03-serif); letter-spacing: .02em; color: var(--c03-ink); }
.c03-big { font-weight: 800; font-size: 62px; line-height: 1.08; letter-spacing: -.01em; }
.c03-sub { font-size: 36px; line-height: 1.25; color: var(--rf-muted); } .c03-sub b { color: var(--c03-ink); }
.c03-fact { font-size: 42px; line-height: 1.2; } .c03-fact b { font-weight: 800; }
.c03-goal { font: italic 400 36px/1.25 var(--c03-serif); color: var(--c03-ink); margin-top: auto; }
.c03-tiles { display: flex; gap: 14px; margin: 6px 0 2px; } .c03-tiles i { width: 70px; height: 50px; border-radius: 12px 18px 12px 20px; border: 3px solid var(--c03-ink); background: var(--c03-ink); }
.c03-tiles i.half { background: repeating-linear-gradient(135deg, var(--c03-ink) 0 7px, #f4efe0 7px 14px); } .c03-tiles i.off { background: transparent; border-style: dashed; border-color: #5d7f90; }
.c03-rows { display: grid; gap: 16px; margin: 10px 0 4px; } .c03-rows li { display: grid; grid-template-columns: 50px 1fr; align-items: baseline; font-size: 40px; line-height: 1.2; } .c03-rows li b { font-weight: 700; }
.c03-rows li span { color: var(--rf-muted); } .c03-rows .rf-ic { width: 38px; height: 38px; align-self: center; }
.c03-pin { align-self: flex-start; display: inline-flex; align-items: center; gap: 12px; margin-top: auto; padding: 12px 28px 12px 20px; border-radius: 40px 40px 40px 6px; background: var(--c03-coral-d); color: #fff; font-weight: 700; font-size: 36px; }
.c03-pin:hover { background: #b23a26; } .c03-pin .rf-ic { width: 32px; height: 32px; }
.c03-routebox { margin: 6px -14px 0; } .c03-routebox svg { display: block; overflow: visible; }
.c03-clockrow { display: flex; align-items: baseline; gap: 28px; margin-top: 4px; } .c03-clockrow .c03-big { font-size: 50px; }
.c03-clk { font-size: 72px; font-weight: 800; font-variant-numeric: tabular-nums; letter-spacing: -.01em; line-height: 1; }
.c03-live { color: var(--rf-live); } .c03-stop { color: var(--rf-bad); } .c03-okc { color: var(--rf-ok); }
.c03-flagrow { display: flex; gap: 40px; } .c03-flagrow > div { min-width: 0; } .c03-flagrow .c03-sub { font-size: 40px; } .c03-flag { flex: none; margin-top: -4px; }
.c03-q { font: italic 500 44px/1.2 var(--c03-serif); } .c03-tag { display: inline-block; justify-self: start; align-self: flex-start; padding: 2px 20px; border-radius: 30px; font-weight: 700; font-size: 36px; background: #fcfaf2; border: 3px solid var(--c03-ink); }
.c03-tag.now { background: var(--c03-coral-d); color: #fff; border-color: var(--c03-coral-d); } .c03-tag.ans { background: #cfe5d3; border-color: #2b7549; color: #12402a; }
.c03-cap { position: absolute; font: italic 500 36px/1.1 var(--c03-serif); color: var(--c03-ink); } .c03-abs { position: absolute; margin: 0; }
.c03-clamp { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.c03-islet { position: absolute; z-index: 3; display: grid; place-items: center; border: 3px solid var(--c03-ink); background: #cfe3c4; border-radius: 52% 48% 55% 45% / 48% 54% 46% 52%; box-shadow: 0 0 0 12px rgba(255, 255, 255, .5), 0 0 0 13px rgba(77, 106, 121, .3);
  font: 800 40px/1 var(--rf-font); color: var(--c03-ink); transition: transform .15s; }
.c03-islet:nth-of-type(odd) { border-radius: 46% 54% 48% 52% / 55% 45% 55% 45%; } .c03-islet:hover { transform: scale(1.1); background: #bcd9ae; }
.c03-islet.is-available { background: #eef6f7; border-style: dashed; border-color: #4d6a79; color: #3f566a; box-shadow: 0 0 0 12px rgba(255, 255, 255, .35); } .c03-islet.is-available:hover { background: #fff; }
.c03-islet.is-queued { border-style: solid; background: #d8ead0; color: var(--c03-ink); }
.c03-islet.c03-sm { position: static; width: 40px; height: 33px; font-size: 16px; border-width: 2px; box-shadow: 0 0 0 4px rgba(255, 255, 255, .5); }


/* route of seven harbours */
.c03-route .rt-on { fill: none; stroke: #1d2f44; stroke-width: 6; stroke-linecap: round; } .c03-route .rt-pend { fill: none; stroke: #1d2f44; stroke-width: 5; stroke-dasharray: 2 13; stroke-linecap: round; opacity: .75; } .c03-route .rt-off { fill: none; stroke: #4d6a79; stroke-width: 4; stroke-dasharray: 2 13; stroke-linecap: round; opacity: .4; }
.c03-route .rt-s circle { stroke: #1d2f44; stroke-width: 3.5; } .c03-route .rt-n { font-family: var(--rf-font); font-weight: 800; text-anchor: middle; fill: #1d2f44; }
.c03-route .rt-done circle { fill: #1d2f44; } .c03-route .rt-done .rt-n { fill: #f4efe0; } .c03-route .rt-current circle { fill: #e0614f; } .c03-route .rt-stopped circle { fill: #b3382a; } .c03-route .rt-x { fill: none; stroke: #fff; stroke-width: 5; stroke-linecap: round; }
.c03-route .rt-pending circle { fill: #f4efe0; stroke-dasharray: 7 6; } .c03-route .rt-notreached circle { fill: none; stroke: #4d6a79; stroke-dasharray: 3 7; opacity: .6; } .c03-route .rt-notreached .rt-n { fill: #4d6a79; opacity: .75; }
.c03-route .rt-l { font: 700 calc(15 * var(--u)) var(--rf-font); text-anchor: middle; fill: #1d2f44; } .c03-route .rt-l.dim { fill: #485b70; font-weight: 600; }
.c03-route .rt-ship path { fill: #e0614f; stroke: #1d2f44; stroke-width: 3; stroke-linejoin: round; } .c03-route .rt-ship .cab { fill: #fcfaf2; } .c03-route .rt-flag path { fill: #2b7549; stroke: #1d2f44; stroke-width: 3; stroke-linejoin: round; } .c03-route .rt-flag path:first-child { fill: none; stroke-linecap: round; }

/* ---------- top bar ---------- */
.c03-bar { position: absolute; left: 0; right: 0; top: 0; height: 56px; z-index: 6; display: flex; align-items: center; gap: 20px; padding: 0 16px 0 18px; background: #1d2f44; color: #f4efe0; box-shadow: 0 2px 0 #0e1b2a; }
.c03-brand { display: flex; align-items: center; gap: 10px; flex: none; } .c03-place { display: block; font: italic 600 22px/1.05 var(--c03-serif); letter-spacing: .02em; } .c03-brand small { display: block; font-size: 12.5px; color: #a9bccb; }
.c03-cmp { flex: none; color: #f4efe0; }
.c03-bar .rf-status { font-size: 14px; padding: 4px 12px 4px 10px; border-radius: 20px; background: rgba(244, 239, 224, .12); } .c03-bar .rf-status.t-live, .c03-bar .rf-status.t-ok, .c03-bar .rf-status.t-stop { color: #f4efe0; }
.c03-bar .rf-dot { margin-right: 8px; } .c03-bar .rf-dot.t-live { background: #8fc7ff; } .c03-bar .rf-dot.t-ok { background: #7fdc9f; } .c03-bar .rf-dot.t-stop { background: #ff9d8d; }
.c03-stp { font-size: 14px; white-space: nowrap; } .c03-stp b { font-weight: 700; } .c03-stp span { color: #c5d3de; margin-left: 6px; }
.c03-clock { display: flex; flex-direction: column; line-height: 1.05; } .c03-clock b { font-size: 21px; font-weight: 800; font-variant-numeric: tabular-nums; letter-spacing: .01em; } .c03-clock small { font-size: 12px; color: #a9bccb; }
.c03-sp { flex: 1; min-width: 0; }
.c03-mdl { display: flex; align-items: center; gap: 8px; flex: none; } .c03-bar .rf-model { background: rgba(244, 239, 224, .1); border-color: rgba(244, 239, 224, .35); color: #f4efe0; padding: 5px 12px; font-size: 14px; } .c03-bar .rf-model:hover { background: rgba(244, 239, 224, .2); border-color: #f4efe0; } .c03-bar .rf-model-r { color: #b9cad7; font-size: 12.5px; }
.c03-need { display: flex; align-items: center; gap: 10px; flex: none; max-width: 470px; padding: 5px 14px 5px 12px; border-radius: 22px 22px 22px 5px; background: var(--c03-coral-d); color: #fff; text-align: left; line-height: 1.2; }
.c03-need:hover { background: #b23a26; } .c03-need.soon { background: #94601a; } .c03-need.done { background: #2b7549; } .c03-need .rf-ic { width: 22px; height: 22px; }
.c03-need b { display: block; font-size: 12.5px; font-weight: 700; } .c03-need span { display: block; font-size: 13px; max-width: 360px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c03-need em { font-style: normal; font-weight: 800; font-size: 13px; min-width: 24px; height: 24px; padding: 0 6px; border-radius: 12px; display: grid; place-items: center; background: #fff; color: var(--c03-coral-d); } .c03-need.soon em { color: #94601a; } .c03-need.done em { color: #2b7549; }

/* ---------- floating HUD: neatline, tags, minimap, camera row, chat ---------- */
.c03-neat { position: absolute; left: 8px; right: 8px; top: 64px; bottom: 8px; z-index: 4; pointer-events: none; border: 1.5px solid rgba(29, 47, 68, .55); box-shadow: inset 0 0 0 4px rgba(220, 235, 239, .0), 0 0 0 4px rgba(29, 47, 68, .0); }
.c03-neat::after { content: ""; position: absolute; inset: 4px; border: 1px solid rgba(29, 47, 68, .28); }
.c03-tags { position: absolute; left: 0; right: 0; top: 0; bottom: 0; z-index: 5; pointer-events: none; }
.c03-tag-b { position: absolute; transform: translate(-50%, -50%); pointer-events: auto; display: inline-flex; align-items: center; gap: 4px; padding: 5px 12px 5px 8px; border-radius: 20px; background: #fcfaf2; border: 1.5px solid var(--c03-ink); color: var(--c03-ink); font-weight: 700; font-size: 14px; box-shadow: 0 3px 10px rgba(29, 47, 68, .22); white-space: nowrap; transition: opacity .2s .25s; }
.c03-tag-b.far { background: rgba(252, 250, 242, .88); border-style: dashed; } .c03-tag-b:hover { background: #fff; border-color: var(--c03-coral-d); } .c03-tag-b .rf-ic { width: 16px; height: 16px; }
.c03-tags.is-moving .c03-tag-b { opacity: 0; transition: none; pointer-events: none; }
.c03-mini { position: absolute; right: 16px; bottom: 16px; z-index: 7; width: 224px; padding: 6px; border-radius: 8px; background: rgba(252, 250, 242, .94); border: 1.5px solid rgba(29, 47, 68, .65); box-shadow: 0 6px 18px rgba(29, 47, 68, .25); }
.c03-mm { position: relative; width: 100%; overflow: hidden; background: #dcebef; border-radius: 4px; cursor: pointer; }
.c03-mm-c { position: absolute; display: grid; place-items: center; border-radius: 9px 12px 9px 13px; border: 1px solid rgba(29, 47, 68, .6); background: var(--fill); font-size: 12px; font-weight: 700; color: var(--c03-ink); line-height: 1; overflow: hidden; padding: 0; text-align: center; }
.c03-mm-c .mi { display: none; } .c03-mm-c .mi .rf-ic { display: block; }
.c03-mm-c:hover { background: #fff; } .c03-mm-c.is-here { outline: 2px solid var(--c03-coral-d); outline-offset: 0; z-index: 1; } .c03-mm-c[data-isle="skills"], .c03-mm-c[data-isle="run41"] { border-style: dashed; }
.c03-mm-v { opacity: 0; position: absolute; border: 2px solid var(--c03-coral-d); background: rgba(224, 97, 79, .1); pointer-events: none; z-index: 2; transition: opacity .3s, left .5s cubic-bezier(.5, .05, .2, 1), top .5s cubic-bezier(.5, .05, .2, 1), width .5s cubic-bezier(.5, .05, .2, 1), height .5s cubic-bezier(.5, .05, .2, 1); }
.c03-camrow { position: absolute; left: 50%; bottom: 14px; transform: translateX(-50%); z-index: 7; display: flex; align-items: center; gap: 10px; padding: 6px 8px 6px 16px; border-radius: 24px; background: rgba(252, 250, 242, .96); border: 1.5px solid rgba(29, 47, 68, .65); box-shadow: 0 6px 18px rgba(29, 47, 68, .22); font-size: 13.5px; white-space: nowrap; }
.c03-camrow i { font-family: var(--c03-serif); font-weight: 600; } .c03-camrow .c03-where { color: var(--rf-muted); }
.c03-btn, .c03-out { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; border-radius: 16px; background: var(--c03-ink); color: #f4efe0; font-size: 13.5px; font-weight: 600; } .c03-btn:hover, .c03-out:hover { background: #2c4663; }
.c03-btn.ghost { background: transparent; color: var(--c03-ink); box-shadow: inset 0 0 0 1.5px var(--c03-ink); } .c03-btn.ghost:hover { background: rgba(29, 47, 68, .08); }
.c03-camrow kbd { font: 600 12px var(--rf-font); padding: 0 6px; border-radius: 4px; background: rgba(244, 239, 224, .2); }
.c03-chatbtn { position: absolute; left: 16px; bottom: 16px; z-index: 8; display: flex; align-items: center; gap: 10px; padding: 5px 16px 5px 6px; border-radius: 30px; background: #fcfaf2; border: 1.5px solid rgba(29, 47, 68, .65); box-shadow: 0 6px 18px rgba(29, 47, 68, .22); font-weight: 700; font-size: 14px; }
.c03-chatbtn:hover { background: #fff; } .c03-chatbtn[aria-expanded="true"] { background: var(--c03-ink); color: #f4efe0; }
.c03-buoy { width: 36px; height: 36px; border-radius: 50%; border: 3px solid var(--c03-ink); background: conic-gradient(#e0614f 0 25%, #fcfaf2 0 50%, #e0614f 0 75%, #fcfaf2 0); position: relative; flex: none; } .c03-buoy::after { content: ""; position: absolute; inset: 7px; border-radius: 50%; background: #fcfaf2; border: 3px solid var(--c03-ink); }
.c03-chatbtn small { font-size: 12px; font-weight: 700; padding: 0 7px; border-radius: 10px; background: rgba(29, 47, 68, .12); } .c03-chatbtn[aria-expanded="true"] small { background: rgba(244, 239, 224, .22); }
.c03-chat { position: absolute; left: 16px; bottom: 68px; z-index: 8; width: 340px; height: 430px; display: none; flex-direction: column; border-radius: 12px; background: #fcfaf2; border: 1.5px solid rgba(29, 47, 68, .7); box-shadow: 0 14px 40px rgba(29, 47, 68, .32); overflow: hidden; }
.c03-chat.is-open { display: flex; } .c03-chat-h { display: flex; align-items: center; gap: 8px; padding: 9px 10px 9px 14px; background: var(--c03-ink); color: #f4efe0; } .c03-chat-h i { font: italic 600 18px var(--c03-serif); flex: 1; }
.c03-chat-h button { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 6px; } .c03-chat-h button:hover { background: rgba(244, 239, 224, .2); }
.c03-chat-b { flex: 1; min-height: 0; overflow: auto; padding: 12px; } .c03-chat .rf-chatform { padding: 10px; border-top: 1px solid var(--rf-line); }
.c03-chat-n { padding: 0 12px 10px; font-size: 12.5px; color: var(--rf-muted); }

/* ---------- detail level ---------- */
/* Type here is written as calc(N * var(--u)): --u is 1px times max(1, 1 / camera scale), set on the focused island, so a fitted-down island never shrinks its text below N px on screen. */
.c03-dh { flex: none; display: flex; align-items: flex-end; gap: 16px; margin-bottom: 10px; padding-bottom: 8px; border-bottom: 2px solid rgba(29, 47, 68, .35); }
.c03-det .c03-name { font-size: 38px; } .c03-dsub { flex: 1; min-width: 0; font-size: calc(15 * var(--u)); line-height: 1.35; color: var(--rf-muted); padding-bottom: 4px; } .c03-dsub b { color: var(--c03-ink); }
.c03-dx { margin-left: auto; display: flex; align-items: center; gap: 8px; padding-bottom: 3px; }
.c03-body { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 9px; }
.c03-scroll { overflow: auto; min-height: 0; padding-right: 8px; scrollbar-width: thin; scrollbar-color: rgba(29, 47, 68, .5) transparent; }
.c03-scroll.has-more { -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 40px), transparent); mask-image: linear-gradient(to bottom, #000 calc(100% - 40px), transparent); }   /* more below: the last line fades out instead of being cut */
.c03-scroll.has-less { -webkit-mask-image: linear-gradient(to bottom, transparent, #000 26px); mask-image: linear-gradient(to bottom, transparent, #000 26px); }   /* scrolled: the first line fades in */
.c03-scroll.has-more.has-less { -webkit-mask-image: linear-gradient(to bottom, transparent, #000 26px, #000 calc(100% - 40px), transparent); mask-image: linear-gradient(to bottom, transparent, #000 26px, #000 calc(100% - 40px), transparent); }
.c03-cols { flex: 1; min-height: 0; display: grid; grid-template-columns: minmax(0, 1.12fr) minmax(0, 1fr); gap: 30px; } .c03-cols > * { min-height: 0; }
.c03-det h3 { font-size: calc(15 * var(--u)); font-weight: 800; margin: 0 0 6px; color: var(--c03-ink); } .c03-det h3 + h3, .c03-det .c03-scroll > * + h3 { margin-top: 14px; }
.c03-lead { font: italic 400 22px/1.32 var(--c03-serif); margin-bottom: 8px; } .c03-det p { margin: 0 0 7px; } .c03-muted { color: var(--rf-muted); }
.c03-list { display: grid; gap: 6px; } .c03-list li { position: relative; padding-left: 20px; } .c03-list li::before { content: ""; position: absolute; left: 3px; top: .5em; width: 8px; height: 8px; border-radius: 50%; background: var(--c03-coral); }
.c03-list.done li::before { background: transparent; border: 2px solid var(--c03-ink); width: 10px; height: 10px; top: .42em; left: 2px; }
.c03-files { display: grid; gap: 1px; margin-bottom: 4px; } .c03-file { display: grid; grid-template-columns: 18px minmax(0, 1fr) auto auto; gap: 8px; align-items: center; font-size: calc(14 * var(--u)); padding: 1px 0; line-height: 1.3; border-bottom: 1px dotted rgba(29, 47, 68, .3); }
.c03-file code { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: calc(13.5 * var(--u)); } .c03-file em { font-style: normal; font-size: calc(13 * var(--u)); padding: 0 7px; border-radius: 4px; background: rgba(29, 47, 68, .1); } .c03-file.planned { color: var(--rf-muted); } .c03-file.planned em { background: transparent; box-shadow: inset 0 0 0 1px var(--rf-muted); }
.c03-add { color: var(--rf-ok); font-weight: 700; font-size: calc(13.5 * var(--u)); } .c03-del { color: var(--rf-bad); font-weight: 700; font-size: calc(13.5 * var(--u)); }
.c03-notes { display: grid; gap: 6px; } .c03-note { padding: 5px 10px 6px; border-radius: 4px 12px 12px 4px; background: rgba(252, 250, 242, .72); border-left: 4px solid #5c8a5f; font-size: calc(14 * var(--u)); line-height: 1.35; }
.c03-note b { display: inline-block; font-size: calc(13 * var(--u)); margin-right: 6px; } .c03-note small { font-size: calc(13 * var(--u)); color: var(--rf-muted); margin-left: 4px; }
.c03-note.k-hypothesis { border-left: 4px dashed #9a7a1f; background: rgba(247, 232, 184, .55); } .c03-note.k-rejected { border-left-color: var(--rf-bad); } .c03-note.k-preference { border-left-color: #4d6a79; } .c03-note.k-issue { border-left-color: #8a5712; }
.c03-seg { display: flex; gap: 0; margin-left: auto; } .c03-seg button { padding: 4px 14px; font-weight: 700; font-size: calc(14 * var(--u)); border: 1.5px solid var(--c03-ink); line-height: 1.2; text-align: center; } .c03-seg button + button { border-left: 0; }
.c03-seg button:first-child { border-radius: 16px 0 0 16px; } .c03-seg button:last-child { border-radius: 0 16px 16px 0; } .c03-seg small { display: block; font-size: calc(13 * var(--u)); font-weight: 500; opacity: .85; }
.c03-seg button[aria-selected="true"] { background: var(--c03-ink); color: #f4efe0; } .c03-seg button:not([aria-selected="true"]):hover { background: rgba(29, 47, 68, .09); }
.c03-cart { display: grid; grid-template-columns: minmax(0, 1fr); gap: 3px; padding: 6px 16px 7px; border-radius: 10px; background: rgba(252, 250, 242, .78); border: 1.5px solid rgba(29, 47, 68, .45); }
.c03-crow { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 8px; } .c03-crow b + .c03-cl { margin-left: 22px; } .c03-crow .c03-cl, .c03-cart p .c03-cl { display: inline; } .c03-cart p .c03-cl { margin-right: 6px; }
.c03-cwide { grid-column: 1 / -1; } .c03-cart b { font-size: calc(16.5 * var(--u)); font-weight: 800; font-variant-numeric: tabular-nums; line-height: 1.3; } .c03-cl { display: block; font-size: calc(13 * var(--u)); color: var(--rf-muted); font-weight: 600; } .c03-cart p { margin: 0; font-size: calc(14 * var(--u)); line-height: 1.35; }
.c03-ev { display: grid; gap: 1px; } .c03-ev li { display: grid; grid-template-columns: 50px minmax(0, 1fr); gap: 10px; padding: 3px 0; border-bottom: 1px dotted rgba(29, 47, 68, .3); font-size: calc(14 * var(--u)); line-height: 1.35; } .c03-ev time { font-variant-numeric: tabular-nums; color: var(--rf-muted); font-weight: 600; }
.c03-chiprow { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; } .c03-chiprow .rf-skill { background: rgba(252, 250, 242, .85); }
.c03-nums { display: grid; grid-template-columns: 1fr 1fr; gap: 0 18px; align-content: start; margin-top: 6px; padding-top: 2px; border-top: 2px solid rgba(29, 47, 68, .3); } .c03-nm { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 8px; align-items: baseline; padding: 3px 0 4px; border-bottom: 1px dotted rgba(29, 47, 68, .3); font-size: calc(14 * var(--u)); }
.c03-nm .rf-mv { font-weight: 800; font-variant-numeric: tabular-nums; } .c03-nm .rf-na { font-size: calc(13 * var(--u)); } .c03-nm .c03-why { grid-column: 1 / -1; font-size: calc(13 * var(--u)); line-height: 1.3; color: var(--rf-muted); }
.c03-det .rf-skill { font-size: calc(13.5 * var(--u)); } .c03-det .rf-skill-mono { font-size: calc(12.5 * var(--u)); min-width: calc(24 * var(--u)); height: calc(24 * var(--u)); } .c03-det .rf-metric { font-size: calc(14 * var(--u)); padding: 2px 0; } .c03-det .rf-metric-why, .c03-det .rf-na { font-size: calc(13 * var(--u)); }
.c03-det .rf-diff { font-size: calc(13.5 * var(--u)); } .c03-det .rf-diff-head, .c03-det .rf-hunk-why { font-size: calc(13.5 * var(--u)); } .c03-det .rf-hunk-head { font-size: calc(13 * var(--u)); } .c03-det .rf-diff-status, .c03-det .rf-diff-partial, .c03-det .rf-tag, .c03-det .rf-opt-l em { font-size: calc(13 * var(--u)); }
.c03-det .rf-test { font-size: calc(14 * var(--u)); padding: 2px 0; } .c03-det .rf-test-n { font-size: calc(13.5 * var(--u)); } .c03-sheet p code { overflow-wrap: anywhere; } .c03-sheet .rf-dl code, .c03-scroll .rf-dl code { white-space: pre-wrap; overflow-wrap: anywhere; } .c03-det .rf-test-b, .c03-det .rf-test-c { font-size: calc(13.5 * var(--u)); } .c03-det .rf-diff-planned { font-size: calc(13.5 * var(--u)); } .c03-det .rf-diff-stat, .c03-det .rf-diff-head code { font-size: calc(13.5 * var(--u)); }
.c03-det .rf-opt-l { font-size: calc(15.5 * var(--u)); } .c03-det .rf-opt-h { font-size: calc(13.5 * var(--u)); } .c03-det .rf-checklist li { font-size: calc(14 * var(--u)); } .c03-det .rf-answered { font-size: calc(13.5 * var(--u)); } .c03-det .rf-pop-btn { font-size: calc(13.5 * var(--u)); }
.c03-det .rf-opt.is-rec { border-color: var(--c03-coral-d); } .c03-det .rf-opt.is-chosen { background: var(--c03-ink); }
.c03-tabs { display: flex; gap: 6px; flex: none; } .c03-tabs button { padding: 5px 16px; border-radius: 16px 16px 4px 4px; font-weight: 700; font-size: calc(14.5 * var(--u)); color: var(--rf-muted); background: rgba(29, 47, 68, .07); }
.c03-tabs button[aria-selected="true"] { background: var(--rf-surface); color: var(--c03-ink); box-shadow: inset 0 3px 0 var(--c03-coral); } .c03-tabs button:hover:not([aria-selected="true"]) { background: rgba(29, 47, 68, .14); }
.c03-sheet { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 10px; background: var(--rf-surface); border-radius: 4px 12px 12px 12px; padding: 12px 14px 8px 16px; border: 1px solid var(--rf-line); margin-top: -12px; }
.c03-verdict { flex: none; display: flex; gap: 10px; align-items: center; padding: 7px 14px; border-radius: 10px; font-weight: 700; font-size: calc(15 * var(--u)); border: 1.5px solid; } .c03-verdict .rf-ic { flex: none; }
.c03-verdict.live { background: #dbe9f6; border-color: #1f5f9c; color: #123e68; } .c03-verdict.stop { background: #f6dad4; border-color: #b3382a; color: #7d2216; } .c03-verdict.ok { background: #d6ecd9; border-color: #2b7549; color: #14472b; }
.c03-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; } .c03-stat { padding: 7px 12px; border-radius: 8px; background: var(--rf-wash); border: 1px solid var(--rf-line); } .c03-stat b { font-size: calc(16 * var(--u)); line-height: 1.3; display: block; }
.c03-stat.pass { background: #e1f0e0; border-color: #8fc29a; } .c03-stat.pending, .c03-stat.not_run { background: transparent; border-style: dashed; border-color: var(--rf-muted); }
.c03-ba { display: grid; gap: 10px; } .c03-ba > div { border-radius: 10px; padding: 10px 12px; border: 1.5px solid; font-size: calc(14 * var(--u)); } .c03-ba b { display: block; font-size: calc(15 * var(--u)); margin-bottom: 3px; }
.c03-ba .bad { background: #f9e2dd; border-color: #d99a90; } .c03-ba .good { background: #e1f0e0; border-color: #8fc29a; } .c03-ba .none { background: transparent; border-style: dashed; border-color: var(--rf-muted); color: var(--rf-muted); }
.c03-pf { display: grid; gap: 5px; margin: 4px 0 8px; font-size: calc(14 * var(--u)); } .c03-pf div { display: grid; grid-template-columns: 18px 1fr; gap: 7px; align-items: baseline; } .c03-pf .rf-ic { align-self: center; }
.c03-queue { display: grid; gap: 8px; align-content: start; } .c03-qc { padding: 8px 12px; border-radius: 10px; background: rgba(252, 250, 242, .72); border: 1.5px solid rgba(29, 47, 68, .4); font-size: calc(14 * var(--u)); } .c03-qc b { display: block; margin-bottom: 3px; line-height: 1.3; } .c03-qc .rf-pop-btn { margin: 6px 6px 0 0; }
.c03-pri { display: inline-flex; gap: 8px; align-items: center; margin-bottom: 5px; font-size: calc(14 * var(--u)); font-weight: 700; } .c03-pri em { font-style: normal; padding: 1px 10px; border-radius: 12px; color: #fff; background: var(--c03-coral-d); } .c03-pri em.soon { background: #94601a; }
.c03-dq { font: italic 500 22px/1.2 var(--c03-serif); margin-bottom: 5px; } .c03-det .rf-opt { padding: 6px 12px; } .c03-det .rf-options { gap: 5px; margin-top: 6px; }
.c03-mgrid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } .c03-mrow { display: flex; flex-direction: column; gap: 5px; padding: 8px 13px 10px; border-radius: 10px; background: rgba(252, 250, 242, .7); border: 1.5px solid rgba(29, 47, 68, .3); } .c03-mrow > div { flex: 1; } .c03-mrow .c03-btn { justify-content: center; } .c03-bar2 { font-size: calc(14 * var(--u)); color: var(--c03-ink); margin: 0; } .c03-mrow.is-next { border-color: var(--c03-ink); background: #fcfaf2; }
.c03-mrow b { font-size: calc(16 * var(--u)); } .c03-mrow em { font-style: normal; font-size: calc(13 * var(--u)); font-weight: 700; padding: 0 8px; margin-left: 6px; border-radius: 10px; background: var(--c03-ink); color: #f4efe0; } .c03-mrow em.alt { background: rgba(29, 47, 68, .14); color: var(--c03-ink); }
.c03-mrow p { margin: 1px 0 0; font-size: calc(14 * var(--u)); color: var(--rf-muted); } .c03-mrow .rf-bars { vertical-align: 0; } .c03-mrow .rf-bars i { width: 6px; height: 11px; }
.c03-ro { display: flex; align-items: center; justify-content: center; gap: 6px; padding: 4px 11px; font-size: calc(13.5 * var(--u)); font-weight: 600; color: var(--rf-muted); } .c03-ro .rf-ic { flex: none; }
.c03-srow { display: grid; grid-template-columns: 46px minmax(0, 1fr) auto; gap: 2px 12px; align-items: center; padding: 5px 0; border-bottom: 1px dotted rgba(29, 47, 68, .35); } .c03-srow .c03-islet { position: static; width: 44px; height: 38px; font-size: 18px; border-width: 2px; box-shadow: 0 0 0 4px rgba(255, 255, 255, .45); }
.c03-srow .c03-name2 { font-weight: 800; font-size: calc(15 * var(--u)); text-decoration: underline; text-underline-offset: 3px; text-decoration-color: rgba(29, 47, 68, .4); text-align: left; } .c03-srow p { grid-column: 2 / 4; margin: 0; font-size: calc(14 * var(--u)); color: var(--rf-muted); line-height: 1.3; }
.c03-srow .c03-btn { padding: 3px 11px; font-size: calc(13.5 * var(--u)); } .c03-srow .c03-btn .rf-ic { flex: none; }
.c03-det .c03-btn { font-size: calc(13.5 * var(--u)); }
@container rf (max-width: 1250px) { .c03-mini { width: 150px; padding: 5px; } .c03-mm-c .mt { display: none; } .c03-mm-c .mi { display: block; } .c03-bar { gap: 14px; padding: 0 12px; } .c03-brand small { display: none; } .c03-need { max-width: 330px; } .c03-need span { max-width: 190px; } .c03-stp span { display: none; } .c03-bar .rf-model-r { display: none; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, fmt = ctx.fmt;
    var W = 3120, H = 1700, BAR = 56;
    var ISLES = {
      model: { x: 120, y: 100, w: 720, h: 560, label: 'Model', seed: 11, fill: '#d9e8e2' },
      skills: { x: 890, y: 90, w: 860, h: 560, label: 'Skills', seed: 23, fill: '#e9f3f5' },
      project: { x: 120, y: 700, w: 980, h: 620, label: 'Project', seed: 37, fill: '#e4eedf' },
      run: { x: 1150, y: 700, w: 980, h: 620, label: 'Active run', seed: 41, fill: '#e8d9b0' },
      evidence: { x: 2180, y: 100, w: 840, h: 660, label: 'Evidence', seed: 53, fill: '#f3eddb' },
      decisions: { x: 2180, y: 810, w: 840, h: 560, label: 'Decisions', seed: 67, fill: '#ecd3d0' },
      run41: { x: 1250, y: 1370, w: 780, h: 230, label: 'Run #41', seed: 71, fill: '#eadfbd', as: 'run' }
    };
    var ORDER = ['model', 'skills', 'project', 'run', 'evidence', 'decisions', 'run41'];
    var MM = { model: ['Model', 'model'], skills: ['Skills', 'skill'], project: ['Project', 'project'], run: ['Run', 'play'], evidence: ['Evid.', 'evidence'], decisions: ['Decis.', 'decision'], run41: ['#41', ''] };   // minimap cell: short label, or icon in small windows
    var NAV = ['project', 'run', 'evidence', 'decisions', 'model', 'skills'];
    var focus = null, runTab = 'current', evTab = 'checks', skFocus = '', chatOpen = false, cam = null, lastTravel = 0;
    var PATHS = {};

    /* ---------- chart drawing: coastlines, sea, compass ---------- */
    function rng(seed) { var s = seed % 2147483647; return function () { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; }
    function f1(n) { return Math.round(n * 10) / 10; }
    function smooth(p) {
      var n = p.length, d = 'M' + f1(p[0][0]) + ' ' + f1(p[0][1]);
      for (var i = 0; i < n; i++) {
        var a = p[(i - 1 + n) % n], b = p[i], c = p[(i + 1) % n], e = p[(i + 2) % n];
        d += 'C' + f1(b[0] + (c[0] - a[0]) / 6) + ' ' + f1(b[1] + (c[1] - a[1]) / 6) + ' ' + f1(c[0] - (e[0] - b[0]) / 6) + ' ' + f1(c[1] - (e[1] - b[1]) / 6) + ' ' + f1(c[0]) + ' ' + f1(c[1]);
      }
      return d + 'Z';
    }
    function blob(w, h, seed, amp) {
      var r = rng(seed), N = 28, a = w / 2 - 4, b = h / 2 - 4, p1 = r() * 6.28, p2 = r() * 6.28, pts = [];
      for (var i = 0; i < N; i++) {
        var t = i / N * Math.PI * 2, c = Math.cos(t), s = Math.sin(t);
        var x = (c < 0 ? -1 : 1) * Math.pow(Math.abs(c), 2 / 7), y = (s < 0 ? -1 : 1) * Math.pow(Math.abs(s), 2 / 7);
        var k = 1 + amp * (0.5 + 0.5 * Math.sin(2 * t + p1)) * 0.7 + amp * 0.5 * (0.5 + 0.5 * Math.sin(3 * t + p2)) + amp * 0.35 * r();
        pts.push([w / 2 + x * a * k, h / 2 + y * b * k]);
      }
      return pts;
    }
    function loop(cx, cy, rx, ry, seed) {
      var r = rng(seed), pts = [];
      for (var i = 0; i < 18; i++) { var t = i / 18 * Math.PI * 2, k = 1 + (r() - 0.5) * 0.22; pts.push([cx + Math.cos(t) * rx * k, cy + Math.sin(t) * ry * k]); }
      return smooth(pts);
    }
    ORDER.forEach(function (id) { var o = ISLES[id]; PATHS[id] = smooth(blob(o.w, o.h, o.seed, 0.035)); });
    function compass(cx, cy, r) {
      function kite(len, rot, wid, dark) { return '<g transform="rotate(' + rot + ')"><path class="' + (dark ? 'k1' : 'k2') + '" d="M0 ' + (-len) + ' L' + wid + ' ' + (-wid) + ' L0 0Z"/><path class="' + (dark ? 'k2' : 'k1') + '" d="M0 ' + (-len) + ' L' + (-wid) + ' ' + (-wid) + ' L0 0Z"/></g>'; }
      return '<g class="c03-comp" transform="translate(' + cx + ' ' + cy + ')"><circle r="' + r + '"/><circle r="' + (r * 0.84) + '" stroke-dasharray="3 9"/>' + kite(r * 0.62, 45, r * 0.12, true) + kite(r * 0.62, 135, r * 0.12, true) + kite(r * 0.62, 225, r * 0.12, true) + kite(r * 0.62, 315, r * 0.12, true) +
        kite(r * 1.02, 90, r * 0.17, true) + kite(r * 1.02, 180, r * 0.17, true) + kite(r * 1.02, 270, r * 0.17, true) + '<g transform="rotate(0)"><path class="k3" d="M0 ' + (-r * 1.02) + ' L' + r * 0.17 + ' ' + (-r * 0.17) + ' L0 0Z"/><path class="k2" d="M0 ' + (-r * 1.02) + ' L' + (-r * 0.17) + ' ' + (-r * 0.17) + ' L0 0Z"/></g>' +
        '<text y="' + (-r - 20) + '">N</text><text y="' + (r + 52) + '">S</text><text x="' + (r + 40) + '" y="14">E</text><text x="' + (-r - 40) + '" y="14">W</text></g>';
    }
    function seaSvg() {
      var g = '', i, x, y, o, id;
      for (x = 400; x < W; x += 400) g += '<line x1="' + x + '" y1="0" x2="' + x + '" y2="' + H + '"/>';
      for (y = 400; y < H; y += 400) g += '<line x1="0" y1="' + y + '" x2="' + W + '" y2="' + y + '"/>';
      var loops = '';
      [[620, 1520, [170, 280, 400], [56, 100, 146], 5], [2560, 1520, [110, 190, 280], [50, 92, 134], 9]].forEach(function (L) {
        for (i = 0; i < L[2].length; i++) if (L[2][i]) loops += '<path d="' + loop(L[0], L[1], L[2][i], L[3][i], L[4] + i) + '"/>';
      });
      var waves = '';
      [[430, 1400], [880, 1630], [1120, 1420], [2230, 1450], [2180, 1620], [1790, 700], [2120, 1360], [2760, 1450], [1900, 690]].forEach(function (p) { waves += '<path d="M' + p[0] + ' ' + p[1] + ' q18 -16 36 0 t36 0 t36 0"/>'; });
      var shallows = '';
      for (id in ISLES) { o = ISLES[id]; shallows += '<g transform="translate(' + o.x + ' ' + o.y + ')"><path class="c03-sh3" d="' + PATHS[id] + '"/><path class="c03-sh2" d="' + PATHS[id] + '"/><path class="c03-sh1" d="' + PATHS[id] + '"/></g>'; }
      var rocks = '<g class="c03-rocks"><ellipse class="c03-rock" cx="1010" cy="1480" rx="44" ry="28"/><ellipse class="c03-rock" cx="1090" cy="1512" rx="22" ry="14"/><ellipse class="c03-rock" cx="2330" cy="1500" rx="34" ry="22"/></g>';
      return '<svg class="c03-sea" width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" aria-hidden="true"><g class="c03-grat">' + g + '</g><g class="c03-loops">' + loops + '</g>' + shallows + '<g class="c03-waves">' + waves + '</g>' + rocks + compass(1966, 380, 118) + '</svg>';
    }
    function shapeSvg(id) {
      var o = ISLES[id], d = PATHS[id], cx = o.w / 2, cy = o.h / 2;
      return '<svg class="c03-shape" width="' + o.w + '" height="' + o.h + '" viewBox="0 0 ' + o.w + ' ' + o.h + '" aria-hidden="true"><path class="c03-fill" d="' + d + '"/><path class="c03-cont" d="' + d + '" transform="translate(' + cx + ' ' + cy + ') scale(.93) translate(' + (-cx) + ' ' + (-cy) + ')"/><path class="c03-cont" d="' + d + '" transform="translate(' + cx + ' ' + cy + ') scale(.86) translate(' + (-cx) + ' ' + (-cy) + ')"/></svg>';
    }
    function compassMini(sz) {
      return '<svg class="c03-cmp" width="' + sz + '" height="' + sz + '" viewBox="-20 -20 40 40" aria-hidden="true"><circle r="16.5" fill="none" stroke="currentColor" stroke-width="1.3" opacity=".65"/><path d="M0 -18 L5 -5 L0 0Z" fill="#e0614f"/><path d="M0 -18 L-5 -5 L0 0Z" fill="#fcfaf2"/><path d="M18 0 L5 5 L0 0Z" fill="#fcfaf2"/><path d="M18 0 L5 -5 L0 0Z" fill="#a9bccb"/><path d="M0 18 L5 5 L0 0Z" fill="#a9bccb"/><path d="M0 18 L-5 5 L0 0Z" fill="#fcfaf2"/><path d="M-18 0 L-5 5 L0 0Z" fill="#a9bccb"/><path d="M-18 0 L-5 -5 L0 0Z" fill="#fcfaf2"/></svg>';
    }

    /* ---------- the seven-harbour route ---------- */
    function route(steps, o) {
      var n = steps.length, pad = o.r + 14, dx = (o.w - 2 * pad) / (n - 1), offs = [0.5, -0.7, 0.6, -0.55, 0.7, -0.6, 0.35], pts = steps.map(function (s, i) { return { x: pad + i * dx, y: o.cy + offs[i] * o.amp }; }), seg = '', sta = '', i;
      for (i = 0; i < n - 1; i++) {
        var a = pts[i], b = pts[i + 1], reached = ['done', 'current', 'stopped'].indexOf(steps[i + 1].state) >= 0, h = dx * 0.5;
        seg += '<path class="' + (reached ? 'rt-on' : (steps[i + 1].state === 'pending' ? 'rt-pend' : 'rt-off')) + '" d="M' + f1(a.x) + ' ' + f1(a.y) + 'C' + f1(a.x + h) + ' ' + f1(a.y) + ' ' + f1(b.x - h) + ' ' + f1(b.y) + ' ' + f1(b.x) + ' ' + f1(b.y) + '"/>';
      }
      steps.forEach(function (s, i) {
        var p = pts[i], st = s.state, mark = '<text x="' + f1(p.x) + '" y="' + f1(p.y + o.r * 0.43) + '" class="rt-n" style="font-size:' + f1(o.r * 1.25) + 'px">' + s.n + '</text>';
        if (st === 'stopped') mark = '<path d="M' + f1(p.x - o.r * 0.38) + ' ' + f1(p.y - o.r * 0.38) + 'l' + f1(o.r * 0.76) + ' ' + f1(o.r * 0.76) + 'm0 ' + f1(-o.r * 0.76) + 'l' + f1(-o.r * 0.76) + ' ' + f1(o.r * 0.76) + '" class="rt-x"/>';
        sta += '<g class="rt-s rt-' + st + '"><circle cx="' + f1(p.x) + '" cy="' + f1(p.y) + '" r="' + o.r + '"/>' + mark + '</g>';
        if (o.labels) sta += '<text class="rt-l' + (st === 'notreached' || st === 'pending' ? ' dim' : '') + '" x="' + f1(p.x) + '" y="' + f1(p.y + o.r + 22) + '">' + esc(s.short) + '</text>';
        var sz = o.r * 0.78;
        if (st === 'current') sta += '<g transform="translate(' + f1(p.x) + ' ' + f1(p.y - o.r - sz * 0.9) + ')" class="rt-ship"><path d="M' + (-sz) + ' 0 L' + sz + ' 0 L' + f1(sz * 0.7) + ' ' + f1(sz * 0.62) + ' L' + f1(-sz * 0.7) + ' ' + f1(sz * 0.62) + 'Z"/><path d="M' + f1(-sz * 0.55) + ' 0 V' + f1(-sz * 0.5) + ' H' + f1(sz * 0.55) + ' V0Z" class="cab"/><path d="M' + f1(-sz * 0.1) + ' ' + f1(-sz * 0.5) + ' V' + f1(-sz * 0.95) + ' H' + f1(sz * 0.2) + ' V' + f1(-sz * 0.5) + 'Z" class="cab"/></g>';
        if (st === 'done' && i === n - 1) sta += '<g transform="translate(' + f1(p.x) + ' ' + f1(p.y - o.r - 6) + ')" class="rt-flag"><path d="M0 0 V' + f1(-sz * 1.5) + '"/><path d="M0 ' + f1(-sz * 1.5) + ' H' + f1(sz * 1.1) + ' L' + f1(sz * 0.7) + ' ' + f1(-sz * 1.1) + ' L' + f1(sz * 1.1) + ' ' + f1(-sz * 0.7) + ' H0Z"/></g>';
      });
      return '<svg class="c03-route" width="' + o.w + '" height="' + o.h + '" viewBox="0 0 ' + o.w + ' ' + o.h + '" role="img" aria-label="Route of ' + n + ' steps">' + seg + sta + '</svg>';
    }

    /* ---------- derived wording ---------- */
    function candLine(v) { var c = v.evidence.checks.candidate; return c.status === 'pass' ? c.passed + ' of ' + c.total + ' checks pass' : (c.status === 'pending' ? 'Checks not run yet' : 'Checks never finished'); }
    function stepText(v) { var r = v.run; return 'Step ' + r.stepNo + ' of 7: ' + r.step.short + (r.step.state === 'stopped' ? ' (stopped)' : ''); }
    function filesFact(v) {
      var total = v.diff.files.length + v.diff.planned.length, done = v.diff.files.filter(function (f) { return f.complete; }).length, part = v.diff.files.length - done;
      return '<b>' + done + ' of ' + total + '</b> files written' + (part ? ', ' + part + ' in progress' : '');
    }
    function rowIc(state) { return state === 'ok' ? icon('check', 38) : (state === 'half' ? icon('clock', 38) : icon('dashed', 38)); }
    function firstSentence(t) { var i = t.indexOf('. '); return i > 0 ? t.slice(0, i + 1) : t; }
    function clockNote(v) { return v.scenario === 'running' ? 'still counting' : (v.scenario === 'interrupted' ? 'clock stopped' : 'final time'); }

    /* ---------- summary level of detail (one per island) ---------- */
    function islet(s, x, y, sz) {
      return '<button type="button" class="c03-islet c03-i ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-label="' + esc(s.name + (s.applied ? ', applied to this run' : ', available')) + '" title="' + esc(s.name) + '" style="left:' + x + 'px;top:' + y + 'px;width:' + sz + 'px;height:' + Math.round(sz * 0.86) + 'px">' + esc(s.mono) + '</button>';
    }
    function sumHtml(id, v) {
      var r = v.run, e = v.evidence, d = v.decision, h, i;
      if (id === 'project') {
        var tiles = v.diff.files.map(function (f) { return '<i class="' + (f.complete ? '' : 'half') + '"></i>'; }).join('') + v.diff.planned.map(function () { return '<i class="off"></i>'; }).join('');
        return '<div class="c03-name">Project</div><div class="c03-big">' + esc(v.project.name) + '</div><p class="c03-sub">' + esc(v.project.tagline) + '</p><div class="c03-tiles" aria-hidden="true">' + tiles + '</div><p class="c03-fact">' + filesFact(v) + '</p><p class="c03-sub">Base: main ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass</p><p class="c03-goal">' + esc(v.brief.goal) + '</p>';
      }
      if (id === 'run') {
        var tone = r.tone === 'live' ? 'c03-live' : (r.tone === 'stop' ? 'c03-stop' : 'c03-okc');
        return '<div class="c03-name">Active run</div><div class="c03-big" style="font-size:42px">' + esc(r.num + ' ' + r.title) + '</div><div class="c03-routebox">' + route(v.steps, { w: 812, h: 128, cy: 74, amp: 30, r: 30, labels: false }) + '</div>' +
          '<div class="c03-clockrow"><div class="c03-big ' + tone + '" data-rf="step" style="font-size:46px">' + esc(stepText(v)) + '</div></div><div class="c03-clockrow"><span class="c03-clk" data-rf="elapsed">' + esc(r.elapsedText) + '</span><span class="c03-sub">' + esc(clockNote(v)) + '</span></div><p class="c03-sub c03-clamp">Last: ' + esc(firstSentence(r.lastRecorded.text)) + '</p>';
      }
      if (id === 'evidence') {
        var chk = e.checks.candidate.status === 'pass' ? 'ok' : 'none', prf = e.proof.status === 'demonstrated' ? 'ok' : 'half', rev = e.review.status === 'pass_caveat' ? 'ok' : 'none', dif = !v.diff.partial && e.checks.candidate.status === 'pass' ? 'ok' : 'half';
        return '<div class="c03-name">Evidence</div><div class="c03-big">' + esc(candLine(v)) + '</div><ul class="c03-rows"><li>' + rowIc(chk) + '<div><b>Checks</b> <span>' + (e.checks.candidate.status === 'pass' ? 'Pass' : (e.checks.candidate.status === 'pending' ? 'Not run yet' : 'Not run')) + '</span></div></li><li>' + rowIc(prf) + '<div><b>Proof of fix</b> <span>' + esc(e.proof.statusLabel) + '</span></div></li><li>' + rowIc(rev) + '<div><b>Review</b> <span>' + esc(e.review.statusLabel) + '</span></div></li><li>' + rowIc(dif) + '<div><b>Diff</b> <span>' + v.diff.totals.files + ' of ' + (v.diff.files.length + v.diff.planned.length) + ' files' + (v.diff.partial ? ', partial' : (e.checks.candidate.status === 'pass' ? '' : ', unverified')) + '</span></div></li></ul>' +
          '<button type="button" class="c03-pin c03-i" data-rf-open="evidence" data-c03-go="evidence">' + icon('evidence', 32) + 'Open evidence</button>';
      }
      if (id === 'decisions') {
        var ans = !!d.answered, flagc = ans ? '#5f9e6e' : '#e0614f';
        return '<div class="c03-flagrow"><svg class="c03-flag" width="104" height="190" viewBox="0 0 104 190" aria-hidden="true"><path d="M16 178 V10" stroke="#1d2f44" stroke-width="6" stroke-linecap="round"/><path d="M20 12 H98 L80 46 L98 80 H20Z" fill="' + flagc + '" stroke="#1d2f44" stroke-width="3.5" stroke-linejoin="round"/><circle cx="16" cy="182" r="9" fill="#1d2f44"/></svg><div style="display:grid;gap:10px"><div class="c03-name">Decisions</div>' +
          (ans ? '<span class="c03-tag ans">Answered: ' + esc(d.answeredOption.label) + '</span>' : '<span class="c03-tag ' + (d.priority === 'now' ? 'now' : '') + '">' + (d.blocking ? 'Blocking' : 'Not blocking') + '</span>') + '<p class="c03-q">' + esc(d.question) + '</p><p class="c03-sub"><b>' + v.pendingCount + ' waiting</b> for you</p></div></div>';
      }
      if (id === 'model') {
        var m = v.models;
        return '<div class="c03-name">Model</div><div class="c03-big" style="font-size:78px">' + esc(m.active.name) + '</div><p class="c03-sub">writes run ' + esc(r.num) + '</p><p class="c03-fact"><b>' + esc(m.reviewer.name) + '</b> reviews</p><p class="c03-sub">' + (m.changed ? 'Next run: ' + esc(m.next.name) : 'Always a different model') + '</p>';
      }
      if (id === 'skills') {
        var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
        h = '<div class="c03-name c03-abs" style="left:76px;top:44px">Skills</div><p class="c03-sub c03-abs" style="left:76px;top:116px"><b>' + ap.length + ' applied</b> to run ' + esc(r.num) + ', ' + av.length + ' available</p><p class="c03-cap" style="left:76px;top:176px">Applied</p><button type="button" class="c03-pin c03-abs c03-i" data-c03-go="skills" style="right:84px;top:44px">' + icon('skill', 32) + 'Open Skills</button>';
        var ay = [232, 258, 224, 262, 230], vy = [436, 452, 434];
        ap.forEach(function (s, k) { h += islet(s, 76 + k * 154, ay[k], 110); });
        h += '<p class="c03-cap" style="left:76px;top:372px">Available, not applied</p>';
        av.forEach(function (s, k) { h += islet(s, 100 + k * 176, vy[k], 90); });
        return h;
      }
      if (id === 'run41') {
        var o = v.older;
        return '<div class="c03-name">Run ' + esc(o.num) + '</div><p class="c03-fact" style="font-size:36px"><b>Interrupted</b> ' + esc(o.stoppedAgo) + ', step ' + o.stepNo + ' of 7</p><p class="c03-sub" style="font-size:36px">' + esc(o.title) + '</p>';
      }
      return '';
    }

    /* ---------- detail level of detail ---------- */
    function dh(title, sub, extra) { return '<div class="c03-dh"><h2 class="c03-name">' + title + '</h2>' + (sub ? '<p class="c03-dsub">' + sub + '</p>' : '<span style="flex:1"></span>') + '<span class="c03-dx">' + (extra || '') + '<button type="button" class="c03-btn" data-c03-out>' + icon('collapse', 15) + ' Overview</button></span></div>'; }
    var KIND = { fact: 'Fact', hypothesis: 'Not verified', rejected: 'Rejected approach', preference: 'Preference', issue: 'Known issue' };
    function detProject(v) {
      var files = v.files.filter(function (f) { return f.status; }).map(function (f) {
        var tag = f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : (f.isNew ? 'new' : 'edited')), stat = (f.status === 'M' || f.status === 'A') ? '<span><span class="c03-add">+' + f.add + '</span> <span class="c03-del">−' + f.del + '</span></span>' : '<span></span>';
        return '<li class="c03-file ' + (f.status === 'planned' ? 'planned' : '') + '">' + icon('file', 15) + '<code>' + esc(f.path) + '</code><em>' + tag + '</em>' + stat + '</li>';
      }).join('');
      var order = ['fact', 'hypothesis', 'rejected', 'preference', 'issue'];
      var notes = v.notes.slice().sort(function (a, b) { return order.indexOf(a.kind) - order.indexOf(b.kind); }).map(function (n) { return '<li class="c03-note k-' + n.kind + '"><b>' + KIND[n.kind] + '</b>' + esc(n.text) + '<small>' + esc(n.source) + '</small></li>'; }).join('');
      return dh('Project', '<b>' + esc(v.project.name) + '</b>, ' + esc(v.project.tagline.toLowerCase()) + '. Base main ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass.') +
        '<div class="c03-cols"><div class="c03-scroll"><h3>What was asked</h3><p class="c03-lead">' + esc(v.brief.request) + '</p><h3>Constraints</h3><ul class="c03-list">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><h3>Done when</h3><ul class="c03-list done">' + v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
        '<div class="c03-scroll"><h3>Files this run touches</h3><ul class="c03-files">' + files + '</ul><h3>Project notes</h3><ul class="c03-notes">' + notes + '</ul></div></div>';
    }
    function evList(list) { return '<ol class="c03-ev">' + list.slice(-7).reverse().map(function (e) { return '<li><time>' + esc(e.at || fmt.clock(e.t * 1000)) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ol>'; }
    function numbers(v) {   // the three metrics this runner cannot report come first, each with its reason
      return '<div class="c03-nums">' + ['tokens', 'cost', 'coverage', 'modelCalls', 'files', 'lines', 'checkTime'].map(function (k) {
        var m = v.metrics.filter(function (x) { return x.key === k; })[0];
        if (!m) return '';
        return '<div class="c03-nm' + (m.available ? '' : ' is-na') + '" data-rf="metric" data-key="' + esc(k) + '"><span class="c03-cl">' + esc(m.label) + '</span>' + ui.metricValue(m) + (m.available ? '' : '<span class="c03-why">' + esc(m.reason) + '</span>') + '</div>';
      }).join('') + '</div>';
    }
    function detRun(v) {
      var r = v.run, o = v.older, older = runTab === 'older', body;
      var seg = '<div class="c03-seg" role="tablist" aria-label="Which run"><button type="button" role="tab" data-c03-runtab="current" aria-selected="' + !older + '">Run ' + esc(r.num) + '<small>this run</small></button><button type="button" role="tab" data-c03-runtab="older" aria-selected="' + older + '">Run ' + esc(o.num) + '<small>' + esc(o.stoppedAgo) + '</small></button></div>';
      var rt = '<div class="c03-routebox" style="margin:0 -6px">' + route(older ? o.steps : v.steps, { w: 856, h: 96, cy: 43, amp: 9, r: 19, labels: true }) + '</div>';
      if (!older) {
        var skills = v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="c03-islet c03-sm is-applied" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-label="' + esc(s.name) + '" title="' + esc(s.name) + '">' + esc(s.mono) + '</button>'; }).join('');
        body = rt + '<div class="c03-cart"><div class="c03-crow"><span class="c03-cl">Now at</span><b data-rf="step">' + esc(stepText(v)) + '</b><span class="c03-cl">Elapsed, ' + esc(clockNote(v)) + '</span><b data-rf="elapsed">' + esc(r.elapsedText) + '</b></div><p><span class="c03-cl">Last recorded at ' + esc(r.lastRecorded.at) + '.</span>' + esc(r.lastRecorded.text) + (r.cause ? ' ' + esc(r.cause) : '') + '</p></div>' +
          '<div class="c03-cols" style="grid-template-columns:minmax(0,1.1fr) minmax(0,1fr)"><div class="c03-scroll"><h3>What the run recorded, newest first</h3>' + evList(r.events) + '</div><div class="c03-scroll"><h3>' + esc(r.model.name) + ' writes, ' + esc(r.reviewer.name) + ' reviews</h3><div class="c03-chiprow" style="gap:9px;margin:0 0 4px">' + skills + '<span class="c03-muted">applied</span></div>' + numbers(v) + '</div></div>';
      } else {
        var dl = o.diff.lines.map(function (l) { return '<div class="rf-dl ' + (l[0] === '+' ? 'add' : (l[0] === '-' ? 'del' : 'ctx')) + '"><i></i><b>' + (l[0] === ' ' ? '' : l[0]) + '</b><code>' + esc(l[1]) + '</code></div>'; }).join('');
        body = rt + '<div class="c03-cart"><div class="c03-crow"><span class="c03-cl">Interrupted ' + esc(o.stoppedAgo) + '</span><b>Step ' + o.stepNo + ' of 7</b><span class="c03-cl">Elapsed, clock stopped</span><b>' + esc(o.elapsedText) + '</b></div><p><span class="c03-cl">Last recorded.</span>' + esc(o.lastRecorded) + '. ' + esc(o.cause) + '</p></div>' +
          '<div class="c03-cols" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)"><div class="c03-scroll"><h3>What it recorded</h3><ol class="c03-ev">' + o.events.slice().reverse().map(function (e) { return '<li><time>' + fmt.clock(e.t * 1000) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ol></div><div class="c03-scroll"><h3>Half a change to ' + esc(o.diff.path) + '</h3><div class="rf-diff" style="margin:0 0 8px"><div class="rf-hunk">' + dl + '</div></div><p class="c03-muted">' + esc(o.evidence) + ' Written by ' + esc(o.model.name) + '.</p></div></div>';
      }
      var sub = older ? esc(o.num + ' ' + o.title) + '. ' + esc(r.num) + ' stays in the top bar.' : esc(r.num + ' ' + r.title);
      return dh('Active run', sub, seg) + '<div class="c03-body">' + body + '</div>';
    }
    function detEvidence(v) {
      var e = v.evidence, vt = e.verdict, cand = e.checks.candidate, total = v.diff.files.length + v.diff.planned.length, body, cov = v.metrics.filter(function (m) { return m.key === 'coverage'; })[0];
      var tabs = [['checks', 'Checks'], ['diff', 'Diff, ' + v.diff.totals.files + ' of ' + total + ' files'], ['proof', 'Proof and review']];
      if (evTab === 'checks') body = '<div class="c03-stats"><div class="c03-stat pass"><span class="c03-cl">On main</span><b>' + esc(e.checks.base.label) + '</b></div><div class="c03-stat ' + cand.status + '"><span class="c03-cl">On the candidate</span><b>' + esc(cand.label) + '</b></div></div>' + ui.testRows(v) + '<p class="c03-muted" style="margin-top:6px">Showing the 8 checks that matter for this change. ' + cand.total + ' run in full. Test coverage: ' + ui.unavailable(cov.reason) + ' ' + esc(cov.reason) + '</p>';
      else if (evTab === 'diff') body = '<p class="c03-muted">' + esc(v.diff.note) + ' Pick a skill to see the hunks it shaped.</p><div class="c03-chiprow">' + v.skills.filter(function (s) { return s.applied; }).map(function (s) { return '<button type="button" class="rf-skill is-applied" data-c03-skfocus="' + esc(s.id) + '" aria-pressed="' + (skFocus === s.id) + '" style="' + (skFocus === s.id ? 'outline:2px solid var(--c03-coral-d)' : '') + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>'; }).join('') + '</div>' + ui.diffAll(v, { why: true, highlight: skFocus });
      else {
        var b = e.behavior, pf = e.proof;
        body = '<div class="c03-cols" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)"><div><h3>Proof of fix: ' + esc(pf.statusLabel) + '</h3><p><code>' + esc(pf.test) + '</code></p><div class="c03-pf"><div>' + icon('x', 15) + '<span><b>On main:</b> ' + esc(pf.before.detail) + '</span></div><div>' + icon(pf.after.recorded ? 'check' : 'dashed', 15) + '<span><b>On the candidate:</b> ' + esc(pf.after.detail) + '</span></div></div><h3>Independent review: ' + esc(e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'No review has run. ' + esc(e.review.reviewer) + ' reviews at step 6.') + '</p><h3>Scope and safety</h3><p>' + esc(e.scope.label) + '.</p><p>' + esc(e.safety.label) + '.</p></div>' +
          '<div><h3>What a traveler sees</h3><p class="c03-muted">' + esc(b.request) + '</p><div class="c03-ba"><div class="bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(esc).join('<br>') + '</div>' + (b.after ? '<div class="good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(esc).join('<br>') + '</div>' : '<div class="none"><b>On the candidate: not recorded</b>' + esc(b.afterNote) + '</div>') + '</div></div></div>';
      }
      return dh('Evidence', 'Results for run ' + esc(v.run.num) + ' against main ' + esc(v.project.baseCommit) + '. Anything not produced yet says so.', '') + '<div class="c03-body" data-rf="evidence-view"><div class="c03-verdict ' + vt.tone + '">' + icon(vt.tone === 'ok' ? 'check' : (vt.tone === 'stop' ? 'alert' : 'clock'), 18) + esc(vt.text) + '</div><div class="c03-tabs" role="tablist">' + tabs.map(function (t) { return '<button type="button" role="tab" data-c03-evtab="' + t[0] + '" aria-selected="' + (evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div><div class="c03-sheet"><div class="c03-scroll" style="flex:1">' + body + '</div></div></div>';
    }
    function detDecisions(v) {
      var d = v.decision, ans = !!d.answered;
      var left = '<div class="c03-scroll"><div class="c03-pri"><em class="' + (d.priority === 'soon' ? 'soon' : '') + '">' + (d.blocking ? 'Blocking' : 'Not blocking') + '</em><span>' + esc(d.due) + '</span></div><p class="c03-dq">' + esc(d.question) + '</p>' + (ans ? '' : '<p class="c03-muted">' + esc(d.why) + '</p>') + ui.options(d) + '</div>';
      var q = v.decisions.slice(1).map(function (x) {
        return '<div class="c03-qc"><b>' + esc(x.question) + '</b><span class="c03-muted">' + esc(x.why) + '</span>' + (x.answered ? '<p style="margin:6px 0 0">' + esc(x.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(x.id) + '">Undo</button></p>' : '<div>' + x.options.map(function (o) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="' + esc(x.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>';
      }).join('');
      return dh('Decisions', ans ? 'Answered for now. ' + (v.pendingCount ? v.pendingCount + ' more waiting.' : 'Nothing else is waiting.') : '<b>' + v.pendingCount + ' waiting</b> for you. Every answer here is a simulation.') + '<div class="c03-cols" style="grid-template-columns:minmax(0,1.2fr) minmax(0,1fr)" data-rf="decision-full">' + left + '<div class="c03-scroll">' + (d.checklist ? '<h3>What this rests on</h3>' + ui.checklist(d) : '') + '<h3>Also waiting</h3><div class="c03-queue">' + q + '</div></div></div>';
    }
    function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars" aria-label="' + n + ' of 5">' + o + '</span>'; }
    function detModel(v) {
      var m = v.models;
      return dh('Model', esc(m.note)) + '<div class="c03-body"><div class="c03-scroll" style="flex:1"><div class="c03-mgrid">' + m.list.map(function (x) {
        var next = x.id === m.next.id, canWrite = x.roles.indexOf('implement') >= 0;
        return '<div class="c03-mrow' + (next ? ' is-next' : '') + '"><div><b>' + esc(x.name) + '</b>' + (x.id === m.active.id ? '<em>writes run ' + esc(v.run.num) + '</em>' : '') + (x.id === m.reviewer.id ? '<em class="alt">reviews</em>' : '') + '<p>' + esc(x.blurb) + '</p></div><p class="c03-bar2">Speed ' + bars(x.speed) + ' Depth ' + bars(x.depth) + '</p>' + (canWrite ? '<button type="button" class="c03-btn ' + (next ? '' : 'ghost') + '" data-act="model-pick" data-model="' + esc(x.id) + '" aria-pressed="' + next + '">' + (next ? icon('check', 14) + ' Next run uses this' : 'Use for next run') + '</button>' : '<span class="c03-ro">' + icon('lock', 14) + 'Review only, never writes</span>') + '</div>';
      }).join('') + '</div><p class="c03-muted" style="margin:10px 0 0">' + esc(m.reviewerRule) + ' Token use and cost: ' + ui.unavailable('This runner does not report token usage.') + ' This runner does not report them.</p></div></div>';
    }
    function detSkills(v) {
      function row(s) {
        return '<div class="c03-srow"><button type="button" class="c03-islet ' + (s.applied ? 'is-applied' : 'is-available') + (s.queued && !s.applied ? ' is-queued' : '') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="Describe ' + esc(s.name) + '">' + esc(s.mono) + '</button><button type="button" class="c03-name2" data-act="skill-info" data-skill="' + esc(s.id) + '">' + esc(s.name) + '</button>' +
          '<button type="button" class="c03-btn' + (s.queued ? '' : ' ghost') + '" data-act="skill-queue" data-skill="' + esc(s.id) + '" aria-pressed="' + !!s.queued + '" title="Include ' + esc(s.name) + ' in the next run">' + (s.queued ? icon('check', 14) + ' Next run: on' : 'Next run: off') + '</button><p>' + esc(s.short) + '</p></div>';
      }
      var ap = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      return dh('Skills', '<b>' + ap.length + ' applied</b> to run ' + esc(v.run.num) + ', ' + av.length + ' available. Click a name for what it contributes.') + '<div class="c03-cols" style="grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)"><div class="c03-scroll"><h3>Applied to this run</h3>' + ap.map(row).join('') + '</div><div class="c03-scroll"><h3>Available</h3>' + av.map(row).join('') + '<p class="c03-muted" style="margin-top:12px">Changes here apply from the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with.</p></div></div>';
    }
    function detHtml(id, v) { return { project: detProject, run: detRun, evidence: detEvidence, decisions: detDecisions, model: detModel, skills: detSkills }[id](v); }

    /* ---------- shell (built once) ---------- */
    root.innerHTML = '<div class="c03-stage"><div class="c03-world">' + seaSvg() + ORDER.map(function (id) {
      var o = ISLES[id];
      return '<section class="c03-isle" data-isle="' + id + '" style="left:' + o.x + 'px;top:' + o.y + 'px;width:' + o.w + 'px;height:' + o.h + 'px;--fill:' + o.fill + '">' + shapeSvg(id) + '<button type="button" class="c03-hit" data-c03-go="' + id + '" aria-label="' + (id === 'run41' ? 'Open older run 41' : 'Zoom to ' + o.label) + '"></button><div class="c03-sum"></div>' + (o.as ? '' : '<div class="c03-det" role="region" aria-label="' + o.label + '"></div>') + '</section>';
    }).join('') + '</div></div><div class="c03-neat"></div><header class="c03-bar"></header><div class="c03-tags"></div>' +
      '<div class="c03-mini" aria-label="Minimap"><div class="c03-mm">' + ORDER.map(function (id) { var o = ISLES[id], m = MM[id]; return '<button type="button" class="c03-mm-c" data-isle="' + id + '" data-c03-go="' + id + '" aria-label="Travel to ' + o.label + '" title="' + o.label + '" style="--fill:' + o.fill + '"><span class="mt">' + m[0] + '</span>' + (m[1] ? '<span class="mi">' + icon(m[1], 14) + '</span>' : '') + '</button>'; }).join('') + '<div class="c03-mm-v"></div></div></div>' +
      '<div class="c03-camrow"></div><button type="button" class="c03-chatbtn" data-c03-chat aria-expanded="false" aria-controls="c03-chat"></button>' +
      '<section class="c03-chat" id="c03-chat" aria-label="Chat"><div class="c03-chat-h"><i>Chat with RockFlow</i><button type="button" data-c03-chat aria-label="Close chat">' + icon('x', 14) + '</button></div><div class="c03-chat-b"></div><p class="c03-chat-n">Replies are simulated. No model is called.</p>' + ui.chatForm('Ask about this run') + '</section>';
    var $ = function (s) { return root.querySelector(s); };
    var stage = $('.c03-stage'), world = $('.c03-world'), bar = $('.c03-bar'), tagsEl = $('.c03-tags'), mm = $('.c03-mm'), mmv = $('.c03-mm-v'), camrow = $('.c03-camrow'), chatBtn = $('.c03-chatbtn'), chatEl = $('.c03-chat'), chatBody = $('.c03-chat-b');
    var EL = {}; ORDER.forEach(function (id) { var s = root.querySelector('.c03-isle[data-isle="' + id + '"]'); EL[id] = { isle: s, sum: s.querySelector('.c03-sum'), det: s.querySelector('.c03-det') }; });

    /* ---------- camera ---------- */
    function stageBox() { var z = ctx.size(); return { w: z.w || 1440, h: (z.h || 900) - BAR }; }
    function hudSize(b) { var sm = b.w <= 1250, w = sm ? 150 : 224, pad = sm ? 13 : 15; return { w: w, h: (w - pad) * H / W + pad }; }   // minimap box, mirrors the CSS
    function camFor(id) {
      var b = stageBox();
      if (!id) { var s0 = Math.min(b.w / W, b.h / H); return { s: s0, tx: (b.w - W * s0) / 2, ty: (b.h - H * s0) / 2 }; }
      var r = ISLES[id], small = b.w <= 1250, hf = small ? (id === 'evidence' ? 0.86 : 0.82) : ({ evidence: 0.7, decisions: 0.72, project: 0.72 }[id] || 0.75);   // height share of the stage: tall islands leave more sea so their neighbours show
      var s = Math.min(b.w * (small ? 0.78 : 0.74) / r.w, b.h * hf / r.h, 1.4), tx = b.w / 2 - (r.x + r.w / 2) * s, ty = b.h / 2 - (r.y + r.h / 2) * s;
      /* keep the minimap off the island's detail content: slide the camera (never shrink it) until the content corner clears the map */
      var hud = hudSize(b), hx = b.w - 16 - hud.w - 12, hy = b.h - 16 - hud.h - 8, cx1 = tx + (r.x + r.w) * s - 60 * s, cy1 = ty + (r.y + r.h) * s - 40 * s;
      if (cx1 > hx && cy1 > hy) {
        var dx = Math.max(0, Math.min(cx1 - hx, tx + r.x * s - 22)); tx -= dx; cx1 -= dx;
        if (cx1 > hx) ty -= Math.max(0, Math.min(cy1 - hy, ty + r.y * s - 14));
      }
      return { s: s, tx: tx, ty: ty };
    }
    function fadeOf(n) { var over = n.scrollHeight - n.clientHeight > 3; n.classList.toggle('has-more', over && n.scrollTop + n.clientHeight < n.scrollHeight - 3); n.classList.toggle('has-less', over && n.scrollTop > 3); }
    function updateFades() {   // an inner scroll area that continues below its fold fades out instead of cutting a line in half
      [].forEach.call(root.querySelectorAll('.c03-scroll'), fadeOf);
    }
    function applyCam(animate) {
      var c = camFor(focus), dur = 0;
      if (animate && cam) { var dx = (c.tx - cam.tx), dy = (c.ty - cam.ty); dur = Math.round(Math.max(440, Math.min(820, 400 + Math.sqrt(dx * dx + dy * dy) * 0.16 + Math.abs(Math.log(c.s / cam.s)) * 160))); }
      world.style.transitionDuration = dur + 'ms'; mmv.style.transitionDuration = dur + 'ms';
      world.style.transform = 'translate(' + f1(c.tx) + 'px,' + f1(c.ty) + 'px) scale(' + c.s.toFixed(4) + ')';
      cam = c; lastTravel = Date.now();
      world.classList.toggle('has-focus', !!focus);
      if (focus) EL[focus].isle.style.setProperty('--c03-k', Math.max(1, 1 / c.s).toFixed(3));   // detail type is sized in screen pixels: bigger in world units when the island is fitted smaller
      ORDER.forEach(function (id) { EL[id].isle.classList.toggle('is-focus', ISLES[id].as ? false : id === focus); });
      tagsEl.classList.add('is-moving');
      ctx.after(dur + 40, function () { tagsEl.classList.remove('is-moving'); updateFades(); });
      updateMini(); updateTags(); updateFades();
    }
    function updateMini() {
      var k = (mm.clientWidth || 212) / W, b = stageBox(), vx = -cam.tx / cam.s, vy = -cam.ty / cam.s, vw = b.w / cam.s, vh = b.h / cam.s;
      mmv.style.opacity = focus ? 1 : 0; mmv.style.left = f1(vx * k) + 'px'; mmv.style.top = f1(vy * k) + 'px'; mmv.style.width = f1(vw * k) + 'px'; mmv.style.height = f1(vh * k) + 'px';
      mm.style.height = f1(H * k) + 'px';
      [].forEach.call(mm.querySelectorAll('.c03-mm-c'), function (c) { var id = c.getAttribute('data-isle'), o = ISLES[id]; c.style.left = f1(o.x * k) + 'px'; c.style.top = f1(o.y * k) + 'px'; c.style.width = f1(o.w * k) + 'px'; c.style.height = f1(o.h * k) + 'px'; c.classList.toggle('is-here', id === focus || (id === 'run41' && focus === 'run' && runTab === 'older')); });
    }
    function updateTags() {
      if (!focus) { tagsEl.innerHTML = ''; return; }
      var b = stageBox(), out = '', boxes = [], F = ISLES[focus], fx = F.x + F.w / 2, fy = F.y + F.h / 2, cand = [], shown = 0, top = BAR + 22, bot = BAR + b.h - 22, bot2 = BAR + b.h, here = { x: b.w / 2, y: BAR + b.h / 2 }, hud = hudSize(b);
      var cs = cam.s;
      /* things a tag must never sit on: the compass (art, not a control), the chat button and panel, the camera row, the minimap. Each tag takes the nearest free slot along its edge. */
      boxes.push({ x: cam.tx + 1966 * cs, y: BAR + cam.ty + 380 * cs, w: 372 * cs, h: 350 * cs });
      boxes.push({ x: 16 + 72, y: bot2 - 16 - 24, w: 148, h: 52 }, { x: b.w / 2, y: bot2 - 14 - 20, w: 390, h: 46 }, { x: b.w - 16 - hud.w / 2, y: bot2 - 16 - hud.h / 2, w: hud.w + 10, h: hud.h + 10 });
      if (chatOpen) boxes.push({ x: 16 + 170, y: bot2 - 68 - 215, w: 350, h: 440 });
      ORDER.forEach(function (id) {
        var o = ISLES[id]; if (id === focus || (id === 'run41' && focus === 'run' && runTab === 'older')) return;
        var x0 = cam.tx + o.x * cam.s, y0 = BAR + cam.ty + o.y * cam.s, x1 = x0 + o.w * cam.s, y1 = y0 + o.h * cam.s;
        var vx0 = Math.max(x0, 20), vx1 = Math.min(x1, b.w - 20), vy0 = Math.max(y0, top), vy1 = Math.min(y1, bot), seen = vx1 - vx0 >= 26 && vy1 - vy0 >= 26;
        var d = Math.sqrt(Math.pow(o.x + o.w / 2 - fx, 2) + Math.pow(o.y + o.h / 2 - fy, 2));
        cand.push({ id: id, o: o, seen: seen, d: d, x: seen ? (vx0 + vx1) / 2 : (x0 + x1) / 2, y: seen ? (vy0 + vy1) / 2 : (y0 + y1) / 2 });
      });
      cand.sort(function (p, q) { return p.d - q.d; });
      cand.forEach(function (c) {
        if (!c.seen) { if (shown >= 4 || c.id === 'run41') return; }   // far, unseen islands get an edge label only while there are fewer than four labels
        shown++;
        var ex = c.x - here.x, ey = c.y - here.y, left = c.x, topy = c.y, mx = 56;
        if (!c.seen) { var k = Math.max(Math.abs(ex) / (b.w / 2 - mx), Math.abs(ey) / (b.h / 2 - 22)) || 1; left = here.x + ex / k; topy = here.y + ey / k; }
        var dir = Math.abs(ex) * 0.75 > Math.abs(ey) ? (ex < 0 ? 'chevron-left' : 'chevron-right') : (ey < 0 ? 'chevron-up' : 'chevron-down');
        var lab = c.id === 'run41' ? 'Run #41' : c.o.label, tw = 44 + lab.length * 8, lo = 16 + tw / 2, hi = b.w - 16 - tw / 2;   // keep the whole tag inside the neatline
        left = Math.max(lo, Math.min(hi, left));
        var side = Math.min(left, b.w - left) < 140, inward = side ? (topy < here.y ? 1 : -1) : (left < here.x ? 1 : -1), i, d, L, T;
        var clash = function (l, t) { return boxes.some(function (p) { return Math.abs(p.x - l) < (p.w + tw) / 2 + 6 && Math.abs(p.y - t) < ((p.h || 34) + 34) / 2 + 3; }); };
        for (i = 0; i < 30 && clash(left, topy); i++) {   // 0, +1, -1, +2, -2 ... slots of 38px along the frame edge, inward first
          d = Math.ceil(i / 2) * 38 * (i % 2 ? inward : -inward);
          L = side ? left : Math.max(lo, Math.min(hi, left + d)); T = side ? Math.max(top, Math.min(bot, topy + d)) : topy;
          if (!clash(L, T)) { left = L; topy = T; break; }
        }
        boxes.push({ x: left, y: topy, w: tw });
        out += '<button type="button" class="c03-tag-b' + (c.seen ? '' : ' far') + '" data-c03-go="' + c.id + '" style="left:' + f1(left) + 'px;top:' + f1(topy) + 'px" aria-label="Travel to ' + esc(c.o.label) + '">' + icon(dir, 16) + esc(lab) + '</button>';
      });
      tagsEl.innerHTML = out;
    }
    function go(id, o) {
      o = o || {};
      if (id === 'run41') { runTab = 'older'; id = 'run'; } else if (id === 'run' && !o.keepTab) runTab = 'current';
      if (!ISLES[id]) return;
      ctx.closePop();
      var same = focus === id; focus = id;
      render(ctx.view()); applyCam(true);
      var sc = EL[id].det.querySelector('.c03-scroll'); if (sc && !same) sc.scrollTop = 0;
      if (!ctx.static) ctx.focus();
    }
    function zoomOut() { if (!focus) return; focus = null; ctx.closePop(); applyCam(true); render(ctx.view()); if (!ctx.static) ctx.focus(); }
    function nextIn(dir) {
      var from = focus ? ISLES[focus] : null; if (!from) return 'run';
      var cx = from.x + from.w / 2, cy = from.y + from.h / 2, best = null, bs = 1e9;
      ORDER.forEach(function (id) {
        var o = ISLES[id]; if (o.as || id === focus) return;
        var dx = o.x + o.w / 2 - cx, dy = o.y + o.h / 2 - cy, along = dir === 'right' ? dx : (dir === 'left' ? -dx : (dir === 'down' ? dy : -dy)), across = (dir === 'left' || dir === 'right') ? Math.abs(dy) : Math.abs(dx);
        if (along <= 40) return; var sc = along + across * 1.4; if (sc < bs) { bs = sc; best = id; }
      });
      return best;
    }

    /* ---------- rendering from the view ---------- */
    function barHtml(v) {
      var d = v.decision, r = v.run, ans = !!d.answered, tone = ans ? 'done' : (d.priority === 'soon' ? 'soon' : '');
      return '<div class="c03-brand"><div><i class="c03-place">' + esc(v.project.name) + '</i><small>Run ' + esc(r.num) + ' on main ' + esc(v.project.baseCommit) + '</small></div></div>' + ui.statusChip(v) +
        '<span class="c03-stp" data-rf="step"><b>Step ' + r.stepNo + ' of 7</b><span>' + esc(r.step.short) + (r.step.state === 'stopped' ? ' (stopped)' : '') + '</span></span><span class="c03-clock"><b data-rf="elapsed">' + esc(r.elapsedText) + '</b><small>' + esc(clockNote(v)) + '</small></span><span class="c03-sp"></span>' +
        '<span class="c03-mdl">' + compassMini(34) + ui.modelChip(v) + '</span><button type="button" class="c03-need ' + tone + '" data-rf="decision" data-c03-go="decisions">' + icon('decision', 22) + '<span style="max-width:none"><b>' + (ans ? 'Answered (simulated): ' + esc(d.answeredOption.label) : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</b><span>' + esc(d.question) + '</span></span><em title="Decisions waiting">' + v.pendingCount + '</em></button>';
    }
    function camHtml() {
      if (!focus) return '<span>Click an island to fly there. Arrows travel, 1 to 6 jump, scroll zooms.</span>';
      var label = ISLES[focus].label + (focus === 'run' && runTab === 'older' ? ', run #41' : '');
      return '<span class="c03-where">You are at</span><i>' + esc(label) + '</i><button type="button" class="c03-out" data-c03-out>' + icon('collapse', 14) + ' Zoom out <kbd>Esc</kbd></button>';
    }
    function sigOf(el) {
      var o = ''; ['data-act', 'data-decision', 'data-option', 'data-skill', 'data-model', 'data-c03-evtab', 'data-c03-runtab', 'data-c03-skfocus', 'data-c03-go'].forEach(function (a) { if (el.hasAttribute(a)) o += '[' + a + '="' + el.getAttribute(a) + '"]'; });
      return o;
    }
    function renderDetail(id, v) {
      if (!id || !EL[id].det) return;
      var det = EL[id].det, ae = root.getRootNode().activeElement, sig = ae && det.contains(ae) ? sigOf(ae) : '';
      var st = [].map.call(det.querySelectorAll('.c03-scroll'), function (n) { return n.scrollTop; });
      det.innerHTML = detHtml(id, v);
      [].forEach.call(det.querySelectorAll('.c03-scroll'), function (n, i) { if (st[i]) n.scrollTop = st[i]; });
      if (sig) { var nn = det.querySelector(sig); if (nn && nn.focus) nn.focus({ preventScroll: true }); else if (!ctx.static) ctx.focus(); }
    }
    function render(v) {
      bar.innerHTML = barHtml(v);
      ORDER.forEach(function (id) { EL[id].sum.innerHTML = sumHtml(id, v); });
      renderDetail(focus, v);
      camrow.innerHTML = camHtml();
      chatBtn.innerHTML = '<span class="c03-buoy"></span>Chat<small>' + v.chat.messages.length + '</small>';
      chatBody.innerHTML = ui.chatThread(v); chatBody.scrollTop = chatBody.scrollHeight;
      revealAnswer(v); updateFades();
      if (cam) { updateMini(); updateTags(); }
    }
    var answeredSeen = '';
    function revealAnswer(v) {   // a just-given answer shows its confirmation and Undo even when the options fill the column
      var cur = v.decision.answered || '', fresh = cur && cur !== answeredSeen; answeredSeen = cur;
      if (!fresh || focus !== 'decisions') return;
      var sc = EL.decisions.det.querySelector('.c03-scroll'), an = EL.decisions.det.querySelector('.rf-answered'); if (!sc || !an) return;
      var rs = sc.getBoundingClientRect(), ra = an.getBoundingClientRect(), z = (rs.height / (sc.clientHeight || 1)) || 1, d = (ra.bottom - rs.bottom) / z + 12;
      if (d > 0) sc.scrollTop += d;
    }
    function setChat(open) {
      chatOpen = open; chatEl.classList.toggle('is-open', open); chatBtn.setAttribute('aria-expanded', String(open));
      if (cam) updateTags();
      if (open) { chatBody.scrollTop = chatBody.scrollHeight; if (!ctx.static) { var i = chatEl.querySelector('input'); if (i) i.focus({ preventScroll: true }); } } else if (!ctx.static) ctx.focus();
    }

    /* ---------- input ---------- */
    root.addEventListener('click', function (e) {
      var t = e.target; if (!t.closest) return;
      if (t.closest('[data-act]')) return;   // kernel actions (skill popover, answers, model pick) must not also travel the camera
      var el = t.closest('[data-c03-go],[data-c03-out],[data-c03-runtab],[data-c03-evtab],[data-c03-skfocus],[data-c03-chat]');
      if (el) {
        if (el.hasAttribute('data-c03-go')) { var id = el.getAttribute('data-c03-go'); if (id === 'run41' && focus === 'run') { runTab = 'older'; render(ctx.view()); updateMini(); updateTags(); } else go(id); }
        else if (el.hasAttribute('data-c03-out')) zoomOut();
        else if (el.hasAttribute('data-c03-runtab')) { runTab = el.getAttribute('data-c03-runtab'); render(ctx.view()); updateMini(); updateTags(); }
        else if (el.hasAttribute('data-c03-evtab')) { evTab = el.getAttribute('data-c03-evtab'); render(ctx.view()); }
        else if (el.hasAttribute('data-c03-skfocus')) { var k = el.getAttribute('data-c03-skfocus'); skFocus = skFocus === k ? '' : k; render(ctx.view()); }
        else if (el.hasAttribute('data-c03-chat')) setChat(!chatOpen);
        return;
      }
      if (focus && (t === stage || t === world || (t.classList && t.classList.contains('c03-mm')))) zoomOut();   // empty sea (or empty minimap water) is the way back
    });
    var scrolledAt = 0;
    root.addEventListener('wheel', function (e) {
      if (Math.abs(e.deltaY) < 4) return;
      var path = e.composedPath ? e.composedPath() : [], sc = null, isle = null, i, now = Date.now();
      for (i = 0; i < path.length; i++) { var n = path[i]; if (n.classList && n.classList.contains('c03-scroll') && !sc) sc = n; if (n.classList && n.classList.contains('c03-isle') && !isle) isle = n; if (n === chatEl) return; }
      if (sc && sc.scrollHeight > sc.clientHeight + 2) {   // a scrolling area keeps the wheel until it hits the bottom and has been still for a moment
        var atEnd = e.deltaY > 0 ? sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 2 : sc.scrollTop <= 0;
        if (!atEnd) { scrolledAt = now; return; }
        if (e.deltaY < 0 || now - scrolledAt < 450) { scrolledAt = now; return; }
      }
      if (now - lastTravel < 750) return;
      if (e.deltaY > 0 && focus) zoomOut();
      else if (e.deltaY < 0 && !focus && isle) go(isle.getAttribute('data-isle'));
    }, { passive: true });
    ctx.onKey(function (e) {
      var inInput = e.target && /input|textarea/i.test(e.target.tagName);
      if (e.key === 'Escape') { if (chatOpen && chatEl.contains(e.target)) { setChat(false); return; } if (focus) zoomOut(); else if (chatOpen) setChat(false); return; }
      if (inInput || e.ctrlKey || e.metaKey || e.altKey) return;
      if (/^[1-6]$/.test(e.key)) { e.preventDefault(); go(NAV[parseInt(e.key, 10) - 1]); }
      else if (e.key === '0') { e.preventDefault(); zoomOut(); }
      else if (e.key === 'c' || e.key === 'C') { e.preventDefault(); setChat(!chatOpen); }   // preventDefault: opening the chat focuses its input, and the keystroke must not land in it
      else if (/^Arrow(Left|Right|Up|Down)$/.test(e.key)) { var tgt = nextIn(e.key.slice(5).toLowerCase()); if (tgt) { e.preventDefault(); go(tgt); } }
    });
    var popAnchor = '';
    root.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-act="skill-info"],[data-act="model-info"]'); if (a) popAnchor = sigOf(a); }, true);
    if (!ctx.static && typeof MutationObserver !== 'undefined' && ctx.layer) {   // when a skill or model popover goes away with focus lost, return focus to what opened it (or the chart), so Esc, 1 to 6 and the arrows keep working
      var mo = new MutationObserver(function () {
        if (ctx.layer.querySelector('.rf-pop')) return;
        var ae = root.getRootNode().activeElement; if (ae && ae !== root.ownerDocument.body && !(ae.classList && ae.classList.contains('rf-pop-x'))) return;
        var cands = popAnchor ? root.querySelectorAll(popAnchor) : [], i;
        for (i = 0; i < cands.length; i++) { cands[i].focus({ preventScroll: true }); if (root.getRootNode().activeElement === cands[i]) return; }
        ctx.focus();
      });
      mo.observe(ctx.layer, { childList: true }); ctx.onDispose(function () { mo.disconnect(); });
    }
    root.addEventListener('scroll', function (e) { var n = e.target; if (n && n.classList && n.classList.contains('c03-scroll')) fadeOf(n); }, true);
    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { if (cam) { applyCam(false); } }); ro.observe(root); ctx.onDispose(function () { ro.disconnect(); }); }
    ctx.subscribe(function (v) { if (!cam) { cam = camFor(null); applyCam(false); } render(v); });
  }
});
