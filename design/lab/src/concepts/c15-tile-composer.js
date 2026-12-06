/* c15 Tile Composer. Family 3, Project workbenches.
   The board is yours to arrange. Every module is a tile with three sizes (S headline fact, M summary, L full view) on a 12-column grid.
   Arrange: tiles wiggle, drag reorders around a dashed ghost slot, S M L resizes, the X sends a tile to the tray. Presets rebuild the board.
   Way back: Done or Esc leaves Arrange; the collapse icon (or Esc) shrinks an expanded tile and scrolls back to where you were; the arrangement you leave is the arrangement you keep. */
RF.register({
  id: 'c15', n: 15, family: 'workbench', name: 'Tile Composer',
  oneLine: 'Arrange the board like a home screen: tiles wiggle, resize S, M or L, drag to reorder, and presets rebuild it to watch, review or decide.',
  howItWorks: 'Every module is a tile with three sizes: S shows one headline fact, M a summary, L the full view. Press Arrange and the tiles wiggle: drag one to reorder (the others slide around a dashed ghost slot), switch S, M or L, or send it to the tray. Tiles stretch sideways into free columns, so the board never has holes. Three presets rebuild the whole board, and outside Arrange a tile\'s expand icon grows it to L in its own slot while the rest reflow.',
  tryThis: [
    'Press Arrange, then drag Evidence onto the top-left slot and watch the other tiles slide around the dashed ghost.',
    'In Arrange, click L on Skills, then S on Run: the same module shows a different amount at each size.',
    'Click Review the result, then Decide: the board rebuilds around the evidence, then around the decision.',
    'Click Add chat in the tray, or press Arrange and drag Chat from the tray into the grid.',
    'Keyboard: in Arrange, Tab to a tile\'s grip, press Space to lift, arrows to move, Space to drop. E toggles Arrange and 1, 2, 3 apply the presets.'
  ],
  bestFor: 'Setting the board up for the job in hand (watching, reviewing, deciding) and keeping that arrangement.',
  tradeoff: 'The board is only as good as the arrangement you leave it in: a tile sent to the tray, or left at S, can hide what needs you.',
  visual: 'Playful hardware: flat saturated keycap tiles with 22px corners and a hard under-edge, on a warm grey ground, in heavy rounded type.',
  accent: '#2f5bea',
  modules: {
    chat: 'In the tray, closed by default. Add chat puts it on the board at M, wide enough to read and type in; S and L are one click away.',
    model: 'Model tile (S): the model that writes and the reviewer. M adds speed and depth, L lists every model for the next run.',
    skills: 'Skills tile (S): one chip per skill, applied solid and available dashed. Click a chip for its description.',
    project: 'Project tile (S): name and goal. M adds the request and files, L adds the brief, notes and files.',
    run: 'Run tile (M): step bar, last recorded step and older run #41. Status, step and clock also sit in the header.',
    evidence: 'Evidence tile (S): verdict and check result. Open evidence grows it to L with Checks, Diff and Proof tabs.',
    decisions: 'Decision tile (M): the question with answer buttons. The header Needs you pill jumps to it from anywhere.'
  },
  css: `
.rf-root { --rf-bg: #e9e7e4; --rf-surface: #fffdf9; --rf-wash: #f4f1ec; --rf-wash2: #e7e2d9; --rf-fg: #1b1d24; --rf-muted: #565a65; --rf-line: #d6d1c8; --rf-accent: #2b2f3a; --rf-on-accent: #fff; --rf-focus: #1b1d24;
  --rf-ok: #1c7650; --rf-warn: #8f5200; --rf-bad: #b0301f; --rf-live: #2f5bea; --rf-add: #dcf1e4; --rf-del: #fbe2dc; --rf-warn-bg: #ffe9b8; --rf-warn-fg: #4d3300;
  --rf-font: ui-rounded, "SF Pro Rounded", "Avenir Next Rounded", Nunito, Inter, system-ui, sans-serif; --c15-ease: cubic-bezier(.3, .9, .25, 1.04); }
.rf-root :focus-visible { outline: 3px solid #1b1d24; outline-offset: 2px; box-shadow: 0 0 0 2px #fff; border-radius: 10px; }
[data-mod="run"] { --tc: #2f5bea; --ti: #fff; --tm: #e1e8ff; --te: #1b3aa6; }
[data-mod="decisions"] { --tc: #ff8a3d; --ti: #1d1106; --tm: #4a2a0a; --te: #c4601c; }
[data-mod="evidence"] { --tc: #2fbf8f; --ti: #08241a; --tm: #0f3e2d; --te: #1f8a66; }
[data-mod="project"] { --tc: #2b2f3a; --ti: #fff; --tm: #d9dce6; --te: #101217; }
[data-mod="skills"] { --tc: #8f7bff; --ti: #120d33; --tm: #1d1650; --te: #6652d8; }
[data-mod="model"] { --tc: #fffdf9; --ti: #1b1d24; --tm: #565a65; --te: #bdb6a8; }
[data-mod="chat"] { --tc: #ffd447; --ti: #241c04; --tm: #4a3a00; --te: #c99a0c; }

.c15 { display: flex; flex-direction: column; padding: 14px 16px 12px; background: var(--rf-bg); }
.c15-top { flex: none; display: flex; align-items: center; gap: 20px; height: 58px; margin-bottom: 4px; }
.c15-brand { display: flex; align-items: center; gap: 10px; flex: none; }
.c15-logo { width: 38px; height: 38px; border-radius: 12px; background: #2f5bea; color: #fff; display: grid; place-items: center; font-size: 22px; font-weight: 800; box-shadow: 0 3px 0 #1b3aa6; }
.c15-brand b { display: block; font-size: 18px; font-weight: 800; letter-spacing: -.01em; line-height: 1.05; }
.c15-brand small { font-size: 12.5px; font-weight: 700; color: var(--rf-muted); }
.c15-live { display: flex; align-items: center; gap: 14px; flex: none; }
.c15-st { display: inline-flex; padding: 6px 14px 6px 11px; border-radius: 999px; font-size: 14px; color: #fff; }
.c15-st.t-live { background: #2f5bea; } .c15-st.t-stop { background: #b0301f; } .c15-st.t-ok { background: #1c7650; }
.c15-st .rf-status { color: inherit; font-weight: 800; } .c15-st .rf-dot { background: #fff !important; margin-right: 8px; }
.c15-stepx { font-size: 14.5px; font-weight: 700; }
.c15-clock { font-size: 24px; font-weight: 800; letter-spacing: -.01em; font-variant-numeric: tabular-nums; }
.c15-right { margin-left: auto; display: flex; align-items: center; gap: 14px; min-width: 0; }
.c15-key { display: inline-flex; align-items: center; gap: 8px; padding: 9px 16px; border-radius: 14px; font-weight: 800; font-size: 14px; white-space: nowrap; background: var(--k, #fffdf9); color: var(--ki, #1b1d24); box-shadow: 0 4px 0 var(--ke, #bdb6a8); transition: transform .09s, box-shadow .09s, background .15s; }
.c15-key:hover { transform: translateY(-1px); box-shadow: 0 5px 0 var(--ke, #bdb6a8); }
.c15-key:active, .c15-key[aria-pressed="true"] { transform: translateY(3px); box-shadow: 0 1px 0 var(--ke, #bdb6a8); }
.c15-arrange { --k: #2b2f3a; --ki: #fff; --ke: #101217; } .c15-arrange.is-on { --k: #2fbf8f; --ki: #08241a; --ke: #1f8a66; transform: translateY(3px); box-shadow: 0 1px 0 #1f8a66; }
.c15-need { --k: #ff8a3d; --ki: #1d1106; --ke: #c4601c; max-width: 470px; min-width: 0; padding: 7px 10px 7px 14px; }
.c15-need.is-done { --k: #2fbf8f; --ki: #08241a; --ke: #1f8a66; }
.c15-need b { flex: none; font-size: 14px; } .c15-need span { min-width: 0; overflow: hidden; text-overflow: ellipsis; font-weight: 600; font-size: 13.5px; }
.c15-badge { flex: none; font-style: normal; min-width: 26px; height: 26px; padding: 0 7px; border-radius: 13px; background: #1d1106; color: #fff; display: grid; place-items: center; font-size: 13px; }
.c15-hint { font-size: 13px; font-weight: 700; line-height: 1.3; max-width: 520px; padding: 7px 14px; border-radius: 14px; background: rgba(43, 47, 58, .1); }

.c15-area { flex: 1; min-height: 0; overflow-x: hidden; overflow-y: auto; scrollbar-gutter: stable; margin: 0 -10px 0 -10px; padding: 10px 0 12px 10px; }
.c15-area.c15-more { -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - 26px), transparent); mask-image: linear-gradient(to bottom, #000 calc(100% - 26px), transparent); }
.c15-area.c15-less { -webkit-mask-image: linear-gradient(to bottom, transparent 2px, #000 12px); mask-image: linear-gradient(to bottom, transparent 2px, #000 12px); }
.c15-area.c15-more.c15-less { -webkit-mask-image: linear-gradient(to bottom, transparent 2px, #000 12px, #000 calc(100% - 26px), transparent); mask-image: linear-gradient(to bottom, transparent 2px, #000 12px, #000 calc(100% - 26px), transparent); }
.c15-canvas { position: relative; } .c15-boot .c15-tile, .c15-boot .c15-ghost { transition: none !important; }
.c15-canvas::before { content: ""; position: absolute; inset: 0; opacity: 0; transition: opacity .25s; pointer-events: none;
  background-image: radial-gradient(circle at center, rgba(43, 47, 58, .3) 2px, transparent 2.6px); background-size: calc(var(--cw) + var(--g)) calc(var(--rh) + var(--g)); background-position: calc(var(--g) / -2) calc(var(--g) / -2); }
.c15-editing .c15-canvas::before { opacity: 1; }
.c15-tile { position: absolute; transition: left .34s var(--c15-ease), top .34s var(--c15-ease), width .34s var(--c15-ease), height .34s var(--c15-ease); transition-delay: var(--c15-d, 0ms); }
.c15-face { position: absolute; inset: 0; border-radius: 22px; background: var(--tc); color: var(--ti); box-shadow: 0 5px 0 var(--te); overflow: hidden; display: flex; flex-direction: column; container-type: size; container-name: tile; }
.c15-pop .c15-face { animation: c15-pop .3s var(--c15-ease); }
@keyframes c15-pop { from { opacity: 0; transform: scale(.88); } }
.c15-th { flex: none; display: flex; align-items: center; gap: 8px; height: 46px; padding: 0 10px 0 14px; }
.c15-tw { display: inline-flex; align-items: center; gap: 8px; min-width: 0; }
.c15-title { font-size: 15.5px; font-weight: 800; letter-spacing: -.005em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c15-sp { flex: 1; }
.c15-ib { width: 30px; height: 30px; display: grid; place-items: center; border-radius: 10px; background: color-mix(in srgb, var(--ti) 16%, transparent); }
.c15-ib:hover { background: color-mix(in srgb, var(--ti) 30%, transparent); }
.c15-tb { flex: 1; min-height: 0; overflow: hidden auto; padding: 0 14px 14px; display: flex; flex-direction: column; gap: 10px; }
.c15-tb.is-M, .c15-tb.is-S { justify-content: space-between; }
.c15-tb.is-L { padding: 0 8px 8px; } .c15-tb.c15-in > * { animation: c15-in .26s ease both; } @keyframes c15-in { from { opacity: 0; transform: translateY(8px); } }
.c15-editing .c15-tb { pointer-events: none; }
.c15-editing .c15-tile { cursor: grab; animation: c15-wiggle .3s ease-in-out infinite alternate; }
.c15-editing .c15-tile:nth-child(2n) { animation-delay: -.12s; animation-direction: alternate-reverse; } .c15-editing .c15-tile:nth-child(3n) { animation-duration: .34s; animation-delay: -.2s; }
@keyframes c15-wiggle { from { transform: rotate(-.55deg); } to { transform: rotate(.55deg); } }
@media (prefers-reduced-motion: reduce) { .c15-editing .c15-tile { animation: none; } }
.c15-tile.c15-dragging { z-index: 40; transition: none; animation: none; transform: rotate(1.4deg) scale(1.025); cursor: grabbing; filter: drop-shadow(0 18px 18px rgba(20, 22, 30, .3)); }
.c15-tile.c15-dragging.c15-sink { transform: scale(.4); transform-origin: 0 0; transition: transform .16s var(--c15-ease); filter: drop-shadow(0 6px 8px rgba(20, 22, 30, .3)); }
.c15-tile.c15-lifted { z-index: 30; animation: none; transform: translateY(-6px) scale(1.02); filter: drop-shadow(0 14px 14px rgba(20, 22, 30, .28)); }
.c15-grip { display: inline-flex; align-items: center; gap: 6px; padding: 5px 8px 5px 4px; margin-left: -4px; border-radius: 10px; min-width: 0; cursor: grab; background: color-mix(in srgb, var(--ti) 12%, transparent); }
.c15-grip[aria-pressed="true"] { background: var(--ti); color: var(--tc); }
.c15-sizes { display: inline-flex; padding: 3px; gap: 2px; border-radius: 12px; background: color-mix(in srgb, var(--ti) 16%, transparent); }
.c15-sizes button { width: 28px; height: 26px; border-radius: 9px; font-weight: 800; font-size: 13px; padding: 0; display: grid; place-items: center; text-align: center; }
.c15-sizes button[aria-pressed="true"] { background: var(--ti); color: var(--tc); }
.c15-x { position: absolute; left: -9px; top: -9px; width: 28px; height: 28px; border-radius: 50%; background: #1b1d24; color: #fff; display: none; place-items: center; box-shadow: 0 0 0 3px var(--rf-bg); z-index: 5; }
.c15-editing .c15-x { display: grid; } .c15-x:hover { background: #b0301f; } .c15-dragging .c15-x { display: none; }
.c15-ghost { position: absolute; border-radius: 22px; border: 3px dashed rgba(43, 47, 58, .55); background: rgba(255, 253, 249, .55); display: grid; place-items: center; font-weight: 800; color: #3a3e49; font-size: 14px; transition: left .22s var(--c15-ease), top .22s var(--c15-ease), width .22s var(--c15-ease), height .22s var(--c15-ease); }
.c15-ghost[hidden], .c15-void[hidden] { display: none; }
.c15-void { position: absolute; inset: 0; display: grid; place-content: center; text-align: center; gap: 4px; font-size: 15px; color: var(--rf-muted); font-weight: 600; } .c15-void b { color: var(--rf-fg); font-size: 20px; }

.c15-dock { flex: none; display: flex; align-items: center; gap: 16px; height: 62px; padding: 0 12px 0 16px; border-radius: 22px; background: #dbd8d2; box-shadow: inset 0 3px 0 rgba(0, 0, 0, .07); transition: background .2s, box-shadow .2s; }
.c15-dock-l { font-weight: 800; font-size: 14px; color: var(--rf-fg); flex: none; }
.c15-tray, .c15-layouts { display: flex; align-items: center; gap: 10px; min-width: 0; }
.c15-tray { flex: 1; flex-wrap: nowrap; overflow: hidden; border-radius: 16px; padding: 6px 10px; margin: -4px 0 -4px -10px; border: 2px dashed transparent; }
.c15-editing .c15-tray { border-color: rgba(43, 47, 58, .4); }
.c15-hot { background: #cfe9de; box-shadow: inset 0 0 0 3px #1f8a66; }
.c15-chip { display: inline-flex; align-items: center; gap: 6px; padding: 7px 13px 7px 10px; border-radius: 13px; font-weight: 800; font-size: 13.5px; background: var(--tc); color: var(--ti); box-shadow: 0 3px 0 var(--te); white-space: nowrap; }
.c15-chip:hover { transform: translateY(-1px); } .c15-chip:active { transform: translateY(2px); box-shadow: 0 1px 0 var(--te); }
.c15-editing .c15-chip { cursor: grab; }
.c15-tray.c15-tight .c15-chip { padding: 7px 10px; } .c15-tray.c15-tight .c15-chip svg { display: none; }
.c15-empty { font-size: 13px; color: var(--rf-muted); font-weight: 600; } .c15-trayhint { font-size: 13px; color: #3a3e49; font-weight: 700; white-space: nowrap; }
.c15-layouts .c15-key { padding: 8px 14px; font-size: 13.5px; } .c15-layouts .c15-key[aria-pressed="true"] { --k: #2f5bea; --ki: #fff; --ke: #1b3aa6; }
.c15-layouts .c15-short { display: none; }
.c15-link { font-weight: 800; font-size: 13.5px; text-decoration: underline; text-underline-offset: 3px; padding: 6px 4px; }

/* tile content */
.c15-m { color: var(--tm); } .c15-lead { font-size: 18px; font-weight: 800; line-height: 1.22; letter-spacing: -.01em; margin: 0; } .c15-lead.sm { font-size: 15.5px; }
.c15-num { display: flex; align-items: baseline; gap: 6px; } .c15-num b { font-size: 54px; font-weight: 800; line-height: .9; letter-spacing: -.04em; font-variant-numeric: tabular-nums; } .c15-num span { font-size: 15px; font-weight: 800; color: var(--tm); }
.c15-big { font-size: 40px; font-weight: 800; line-height: .95; letter-spacing: -.035em; } .c15-big.txt { font-size: 32px; }
.c15-lbl { font-size: 14px; font-weight: 700; color: var(--tm); line-height: 1.3; } .c15-lbl b { color: var(--ti); }
.c15-split { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; } .c15-stk { display: grid; justify-items: end; gap: 2px; }
.c15-state { font-size: 13px; font-weight: 800; } .c15-clock.sm { font-size: 22px; }
.c15-seg { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; } .c15-sg { display: grid; gap: 4px; justify-items: center; min-width: 0; }
.c15-sg i { display: block; width: 100%; height: 10px; border-radius: 5px; background: rgba(255, 255, 255, .3); }
.c15-sg.s-done i { background: #fff; } .c15-sg.s-current i { background: #7df2c4; box-shadow: 0 0 0 2px rgba(255, 255, 255, .85); } .c15-sg.s-stopped i { background: #ff8a3d; box-shadow: 0 0 0 2px #fff; }
.c15-sg.s-notreached i { background: transparent; border: 2px dashed rgba(255, 255, 255, .6); }
.c15-sg em { font-style: normal; font-size: 12px; font-weight: 700; color: var(--tm); white-space: nowrap; } .c15-sg.s-current em, .c15-sg.s-stopped em { color: var(--ti); font-weight: 800; }
.c15-card { background: var(--rf-surface); color: var(--rf-fg); border-radius: 14px; padding: 9px 12px; font-size: 13.5px; line-height: 1.35; } .c15-card b { display: block; font-size: 12.5px; color: var(--rf-muted); font-weight: 800; }
.c15-older { border: 2px dashed rgba(255, 255, 255, .55); border-radius: 14px; padding: 8px 12px; font-size: 13px; line-height: 1.35; } .c15-older b { font-weight: 800; }
.c15-mk { flex: none; width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; background: #08241a; color: #fff; } .c15-mk.t-wait, .c15-mk.t-half, .c15-mk.t-off { background: transparent; color: inherit; } .c15-mk svg { display: block; } .c15-mk.t-stop { background: #b0301f; } .c15-mk.t-warn { background: #ffd447; color: #241c04; }
.c15-rows { display: grid; gap: 7px; } .c15-row { display: grid; grid-template-columns: 24px 1fr; gap: 10px; align-items: start; font-size: 13.5px; line-height: 1.3; } .c15-row b { display: block; font-size: 14px; font-weight: 800; }
.c15-minis { gap: 12px; flex-wrap: wrap; font-size: 13px; font-weight: 800; } .c15-minis span { display: inline-flex; align-items: center; gap: 6px; }
.c15-ob { display: inline-flex; gap: 6px; align-items: center; padding: 5px 12px 5px 9px; border-radius: 12px; background: var(--ti); color: var(--tc); font-weight: 800; font-size: 13.5px; box-shadow: 0 3px 0 rgba(0, 0, 0, .28); transition: transform .09s, box-shadow .09s; }
.c15-ob:hover { transform: translateY(-1px); } .c15-ob:active { transform: translateY(2px); box-shadow: 0 1px 0 rgba(0, 0, 0, .28); } .c15-oshort { display: none; }
.c15-dtag { align-self: flex-start; display: inline-flex; gap: 8px; align-items: center; font-size: 13px; font-weight: 800; padding: 3px 11px; border-radius: 999px; background: var(--ti); color: var(--tc); }
.c15-dm { display: flex; flex-direction: column; gap: 10px; flex: 1; min-height: 0; } .c15-dm p { margin: 0; } .c15-dm .c15-why { font-size: 14px; color: var(--ti); } .c15-dm .c15-opts { margin-top: 4px; } @container tile (min-height: 300px) { .c15-dm .c15-why { display: block; } } @container tile (min-height: 400px) { .c15-dm .c15-opt { padding: 13px 14px; gap: 5px; } .c15-dm .c15-opt b { font-size: 15px; } .c15-dm .c15-opt span { font-size: 13px; } } .c15-dm .c15-dfoot { margin-top: auto; display: grid; gap: 8px; } .c15-qs { padding: 4px 0 2px; } .c15-qs p { padding: 7px 0; border-top: 2px solid rgba(29, 17, 6, .22); font-size: 13.5px; line-height: 1.35; font-weight: 600; } .c15-qs b { font-weight: 800; margin-right: 4px; }
.c15-tile .c15-dm .c15-lead { font-size: clamp(17px, 6cqh, 30px); }
.c15-opts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.c15-opt { display: grid; gap: 3px; align-content: start; padding: 9px 11px; border-radius: 14px; background: var(--rf-surface); color: var(--rf-fg); box-shadow: 0 3px 0 rgba(0, 0, 0, .22); transition: transform .09s, box-shadow .09s; }
.c15-opt:hover { transform: translateY(-1px); } .c15-opt:active { transform: translateY(2px); box-shadow: 0 1px 0 rgba(0, 0, 0, .22); }
.c15-opt b { font-size: 14px; font-weight: 800; line-height: 1.2; } .c15-opt em { display: block; font-style: normal; font-size: 12px; font-weight: 800; color: #8a3d05; } .c15-opt span { font-size: 12.5px; color: var(--rf-muted); line-height: 1.3; font-weight: 600; }
.c15-opt.is-chosen { background: #1d1106; color: #fff; transform: translateY(2px); box-shadow: 0 1px 0 rgba(0, 0, 0, .3); } .c15-opt.is-chosen span, .c15-opt.is-chosen em { color: #ffe3cf; }
.c15-opts.is-done .c15-opt span { display: none; }
.c15-ans { font-size: 13px; font-weight: 700; line-height: 1.35; margin: 0; } .c15-undo { text-decoration: underline; text-underline-offset: 3px; font-weight: 800; }
.c15-screen .c15-opt { background: var(--rf-wash); border: 2px solid var(--rf-line); box-shadow: 0 3px 0 #cbc5b9; padding: 8px 11px; } .c15-screen .c15-opt:hover { border-color: var(--rf-fg); }
.c15-screen .c15-opt.is-chosen { background: #1d1106; border-color: #1d1106; color: #fff; box-shadow: none; } .c15-screen .c15-opts { margin: 10px 0 4px; }
.c15-tb.is-L .c15-ans { color: var(--rf-muted); } .c15-tb.is-L .c15-undo { color: var(--rf-fg); }
.c15-pname { font-size: 26px; font-weight: 800; letter-spacing: -.02em; line-height: 1.05; margin: 0; } .c15-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; } .c15-tags span { padding: 2px 9px; border-radius: 999px; border: 2px solid var(--tm); font-size: 12.5px; font-weight: 800; font-family: var(--rf-mono); }
.c15-ul { display: grid; gap: 3px; font-size: 13px; line-height: 1.3; padding-left: 16px; list-style: disc; } .c15-ul li::marker { color: var(--tm); }
.c15-files { display: grid; gap: 2px; font-size: 12.5px; } .c15-files li { display: flex; gap: 8px; justify-content: space-between; align-items: baseline; padding: 2px 0; border-bottom: 1px solid color-mix(in srgb, var(--ti) 18%, transparent); } .c15-files code { font-weight: 700; } .c15-files span { color: var(--tm); white-space: nowrap; font-weight: 700; }
.c15-duo { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: 16px; min-height: 0; } .c15-duo > div { min-width: 0; display: flex; flex-direction: column; gap: 8px; }
.c15-chips { display: flex; flex-wrap: wrap; gap: 6px; } .c15-mono-row { display: flex; flex-wrap: wrap; gap: 5px 6px; margin-top: auto; }
.c15-face .rf-skill-mono, .c15-screen .rf-skill-mono { font-size: 12px; }
.c15-mono .rf-skill-mono { width: 28px; height: 28px; min-width: 28px; background: #120d33; color: #fff; } .c15-mono.is-available .rf-skill-mono { background: transparent; color: #120d33; border: 2px dashed #120d33; box-shadow: none; }
.c15-mono:hover .rf-skill-mono { box-shadow: 0 0 0 3px #fff; }
.c15-tile .rf-skill { background: var(--rf-surface); color: var(--rf-fg); } .c15-tile .rf-skill.sm { background: none; } .c15-tile .rf-skill.is-available { color: var(--rf-muted); }
.c15-tile .rf-model { background: var(--rf-surface); border-color: var(--rf-fg); border-width: 2px; border-radius: 14px; padding: 6px 14px; align-self: flex-start; }
.c15-modelchip .rf-model-n { font-size: 24px; font-weight: 800; letter-spacing: -.02em; } .c15-modelchip .rf-model-r { font-size: 13px; font-weight: 700; }
.c15-bars { display: flex; gap: 18px; font-size: 13px; font-weight: 700; align-items: center; } .c15-rate { display: flex; flex-direction: column; gap: 4px; } .c15-rl { font-size: 12.5px; font-weight: 700; color: var(--tm); } .c15-tile .rf-bars i { background: #d6d1c8; } .c15-tile .rf-bars i.on { background: #1b1d24; }
.c15-thread { flex: 1; min-height: 0; overflow-y: auto; } .c15-tile .rf-thread { gap: 6px; } .c15-tile .rf-msg-w { color: var(--tm); font-weight: 700; } .c15-tile .rf-msg p { background: var(--rf-surface); color: var(--rf-fg); font-size: 13px; line-height: 1.35; } .c15-tile .rf-msg.from-you p { background: #241c04; color: #fff; }
.c15-tile .rf-chatform { flex: none; } .c15-tile .rf-chatform input { border: 2px solid #241c04; border-radius: 12px; background: var(--rf-surface); color: var(--rf-fg); } .c15-tile .rf-sendbtn { border-radius: 12px; background: #241c04; color: #fff; width: 38px; }
.c15-one { flex: none; font-size: 13.5px; line-height: 1.35; font-weight: 600; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; margin: 0; }

/* L tiles: a paper screen inside the coloured frame */
.c15-screen { flex: 1; min-height: 0; background: var(--rf-surface); color: var(--rf-fg); border-radius: 16px; padding: 14px 16px; overflow: auto; font-size: 13.5px; line-height: 1.4; }
.c15-screen h3 { font-size: 14px; font-weight: 800; margin: 14px 0 6px; } .c15-screen h3:first-child { margin-top: 0; } .c15-screen p { margin: 0 0 6px; } .c15-screen .mu { color: var(--rf-muted); } .c15-screen .c15-lead { margin-bottom: 8px; }
.c15-cols { display: grid; grid-template-columns: 1fr; gap: 0 22px; } .c15-cols > div { min-width: 0; }
@container tile (min-width: 620px) { .c15-twin { grid-template-columns: repeat(4, 1fr); } .c15-cols { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } .c15-cols.wide { grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); } }
.c15-tabs { display: flex; gap: 8px; margin-bottom: 12px; } .c15-tabs button { padding: 6px 13px; border-radius: 12px; font-weight: 800; font-size: 13.5px; background: var(--rf-wash2); box-shadow: 0 3px 0 #cbc5b9; }
.c15-tabs button[aria-selected="true"] { background: #08241a; color: #fff; transform: translateY(2px); box-shadow: 0 1px 0 #08241a; }
.c15-twin { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 12px; } .c15-twin div { background: var(--rf-wash); border-radius: 12px; padding: 8px 12px; font-size: 13px; line-height: 1.3; } .c15-twin b { display: block; font-size: 12.5px; color: var(--rf-muted); margin-top: 4px; }
.c15-twin .c15-mk { width: 22px; height: 22px; } .c15-twin .c15-mk.t-ok { background: #1c7650; } .c15-twin .c15-mk.t-warn { background: #8f5200; color: #fff; }
.c15-note { font-size: 12.5px; color: var(--rf-muted); margin-top: 8px; }
.c15-screen code, .c15-screen .rf-test-n { overflow-wrap: anywhere; font-size: 12.5px; }
.c15-screen .rf-tag, .c15-screen .rf-diff-status, .c15-screen .rf-diff-partial, .c15-screen .rf-step-n { font-size: 12px; }
.c15-screen .rf-diff .rf-dl code { white-space: pre-wrap; } .c15-screen .rf-hunk-why > span:first-child { min-width: 0; }
.c15-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; } .c15-ba div { border-radius: 12px; padding: 10px 12px; border: 2px solid var(--rf-line); } .c15-ba .bad { border-color: #e3a59d; background: #fdf1ef; } .c15-ba .good { border-color: #8fd0ae; background: #eef8f1; } .c15-ba b { display: block; }
.c15-kind { display: inline-block; font-size: 12px; font-weight: 800; padding: 0 8px; border-radius: 999px; background: var(--rf-wash2); margin-right: 6px; } .c15-kind.fact { background: #cfeedd; color: #124d33; } .c15-kind.hypothesis { background: #ffe9b8; color: #4d3300; } .c15-kind.rejected { background: #f9d9d3; color: #6f1d12; }
.c15-qrow { padding: 9px 0; border-top: 1px solid var(--rf-line); } .c15-qrow b { display: block; font-size: 13.5px; } .c15-qrow .c15-chips { margin-top: 6px; }
.c15-mrow { display: grid; grid-template-columns: 1fr auto; gap: 4px 12px; padding: 9px 0; border-bottom: 1px solid var(--rf-line); } .c15-mrow p { font-size: 12.5px; color: var(--rf-muted); margin: 2px 0 0; }
.c15-pick { padding: 6px 12px; border-radius: 11px; font-weight: 800; font-size: 13px; background: var(--rf-wash2); box-shadow: 0 3px 0 #cbc5b9; align-self: start; white-space: nowrap; } .c15-pick[aria-pressed="true"] { background: #1b1d24; color: #fff; box-shadow: none; transform: translateY(2px); }
.c15-srow { display: grid; grid-template-columns: auto 1fr auto; gap: 10px; align-items: start; padding: 9px 0; border-bottom: 1px solid var(--rf-line); } .c15-srow p { font-size: 12.5px; color: var(--rf-muted); margin: 2px 0 0; }
.c15-screen .rf-opt { display: grid; } .c15-evs { margin-top: 12px; }
.c15-oc { border: 2px dashed var(--rf-line); border-radius: 14px; padding: 10px 12px; margin-bottom: 8px; } .c15-oc .c15-seg { margin-top: 8px; } .c15-oc .c15-sg i { background: #e3dfd7; } .c15-oc .c15-sg.s-done i { background: #1c7650; } .c15-oc .c15-sg.s-stopped i { background: #b0301f; box-shadow: none; } .c15-oc .c15-sg.s-notreached i { border-color: #bdb6a8; background: transparent; } .c15-oc .c15-sg em { display: none; }
.c15-ev { display: grid; grid-template-columns: 50px 1fr; gap: 8px; font-size: 12.5px; padding: 3px 0; border-bottom: 1px solid var(--rf-line); } .c15-ev time { font-variant-numeric: tabular-nums; color: var(--rf-muted); font-weight: 700; }
.c15-ghostbtn { padding: 5px 12px; border-radius: 11px; border: 2px solid var(--rf-fg); font-weight: 800; font-size: 13px; } .c15-ghostbtn:hover { background: var(--rf-wash2); }
.c15-screen .rf-steps li { font-size: 13.5px; } .c15-screen .rf-step-note { font-size: 12.5px; }

@container rf (max-width: 1250px) {
  .c15 { padding: 12px 14px 10px; } .c15-top { gap: 14px; height: 54px; } .c15-brand small { display: none; } .c15-live { gap: 10px; }
  .c15-clock { font-size: 22px; } .c15-need { max-width: 370px; } .c15-hint { max-width: 280px; font-size: 12.5px; }
  .c15-dock { height: 56px; gap: 10px; } .c15-layouts .c15-full { display: none; } .c15-layouts .c15-short { display: inline; } .c15-trayhint { display: none; }
  .c15-num b { font-size: 46px; } .c15-big { font-size: 34px; } .c15-big.txt { font-size: 28px; } .c15-pname { font-size: 22px; }
  .c15-mono .rf-skill-mono { width: 24px; height: 24px; min-width: 24px; } .c15-modelchip .rf-model-n { font-size: 21px; }
  .c15-lead { font-size: 16.5px; }
}
.c15-hero, .c15-tall, .c15-tall2, .c15-tall-s, .c15-nm { display: none; }
.c15-sw { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 6px; box-sizing: border-box; vertical-align: -1px; } .c15-sw.on { background: #120d33; } .c15-sw.off { border: 2px dashed #120d33; }
.c15-nashort { display: none; } .c15-na { margin: 0; font-size: 12.5px; line-height: 1.35; font-weight: 700; color: var(--tm); } .c15-tile .rf-na { color: inherit; border-color: currentColor; font-size: 12px; font-weight: 800; padding: 0 5px; }
.c15-tile[data-size="M"] .c15-lead { font-size: clamp(17px, 5cqh, 28px); }
@container tile (min-height: 200px) and (max-width: 420px) { .c15-tall-s { display: flex; } .c15-one.c15-tall-s { display: -webkit-box; } }
@container tile (min-height: 160px) { .c15-nm { display: -webkit-box; -webkit-line-clamp: 1; } }
@container tile (min-height: 200px) and (max-width: 420px) { .c15-nm { -webkit-line-clamp: 3; } }
@container tile (min-height: 151px) and (max-height: 190px) { .c15-tb.is-S { gap: 6px; } }
@container tile (max-height: 300px) { .c15-cause, .c15-otitle, .c15-nafull { display: none; } .c15-nashort { display: inline; } .c15-tb.is-M { gap: 6px; } .c15-tb .c15-older { padding: 6px 12px; } .c15-tb .c15-card { padding: 7px 12px; } .c15-tb .c15-card b { display: inline; margin-right: 6px; } }
@container tile (min-height: 400px) { .c15-hero { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; } .c15-tall { display: block; } }
@container tile (min-height: 480px) { .c15-tall2 { display: grid; gap: 6px; } }
.c15-pr { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 13px; color: var(--tm); padding: 4px 0; border-top: 1px solid var(--te); } .c15-pr b { color: var(--ti); } .c15-tile .c15-pick { padding: 5px 11px; }
@container tile (max-width: 300px) { .c15-ofull { display: none; } .c15-oshort { display: inline; } .c15-tags span:nth-child(2) { display: none; } .c15-title { font-size: 14.5px; } .c15-sizes button { width: 24px; } .c15-th { padding-left: 12px; } .c15-tb { padding: 0 12px 12px; } }
@container tile (max-height: 150px) { .c15-hs, .c15-tags { display: none; } .c15-tb.is-S { gap: 6px; } .c15-num b { font-size: 30px; } .c15-big { font-size: 28px; } .c15-big.txt { font-size: 25px; } .c15-pname { font-size: 20px; } .c15-modelchip .rf-model-n { font-size: 18px; } .c15-tile .rf-model { padding: 3px 12px; }
  .c15-mono .rf-skill-mono { width: 24px; height: 24px; min-width: 24px; } .c15-tb.is-S .c15-one { -webkit-line-clamp: 1; font-size: 13px; } .c15-tb.is-S .c15-dq { -webkit-line-clamp: 2; font-size: 13px; line-height: 1.25; } .c15-th { height: 42px; } .c15-clock.sm { font-size: 20px; } }
@container tile (max-width: 560px) { .c15-duo { grid-template-columns: 1fr; gap: 8px; } .c15-opt span { font-size: 12px; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var COLS = 12, PADV = 22, GHOST = '__ghost';
    var SIZE = { S: { w: 3, h: 1 }, M: { w: 6, h: 2 }, L: { w: 6, h: 4 } };
    var MODS = ['run', 'decisions', 'evidence', 'project', 'skills', 'model', 'chat'];
    var LABEL = { run: 'Active run', decisions: 'Decisions', evidence: 'Evidence', project: 'Project', skills: 'Skills', model: 'Model', chat: 'Chat' };
    var ICON = { run: 'play', decisions: 'decision', evidence: 'evidence', project: 'project', skills: 'skill', model: 'model', chat: 'chat' };
    var DEF_ORDER = ['run', 'decisions', 'evidence', 'project', 'skills', 'model'];
    var DEF_SIZES = { run: 'M', decisions: 'M', evidence: 'S', project: 'S', skills: 'S', model: 'S', chat: 'M' };
    var PRESETS = [
      { id: 'watch', label: 'Watch the run', short: 'Watch', list: [['run', 'L'], ['decisions', 'M'], ['evidence', 'S'], ['model', 'S'], ['project', 'S'], ['skills', 'S']] },
      { id: 'review', label: 'Review the result', short: 'Review', list: [['decisions', 'M'], ['evidence', 'L'], ['run', 'S'], ['project', 'S'], ['skills', 'S'], ['model', 'S']] },
      { id: 'decide', label: 'Decide', short: 'Decide', list: [['decisions', 'L'], ['evidence', 'M'], ['run', 'S'], ['project', 'S'], ['skills', 'S'], ['model', 'S']] }
    ];
    var st = { edit: false, order: DEF_ORDER.slice(), sizes: Object.assign({}, DEF_SIZES), expanded: null, drag: null, lift: null, liftFrom: null, evTab: 'checks', skillFocus: '', olderOpen: false, back: null, up: {} };
    var sending = false, hush = false, lastG = null, lastPos = {}, tiles = {}, cache = {}, syncTok = 0, clearTok = 0;

    root.className += ' c15';
    root.innerHTML = '<header class="c15-top"><div class="c15-brand"><span class="c15-logo" aria-hidden="true">R</span><div><b>RockFlow</b><small data-c15-proj></small></div></div><div class="c15-live" data-c15-live></div>' +
      '<div class="c15-right"><div data-c15-need></div><button type="button" class="c15-key c15-arrange" data-c15-edit data-c15-f="edit"></button></div></header>' +
      '<div class="c15-area" data-c15-area><div class="c15-canvas" data-c15-canvas><div class="c15-void" hidden><b>The board is empty.</b> Add a tile from the tray, or pick a layout below.</div><div class="c15-ghost" hidden></div></div></div>' +
      '<footer class="c15-dock" data-c15-dock><div class="c15-tray" data-c15-tray></div><div class="c15-layouts" data-c15-layouts></div></footer><div class="rf-sr" aria-live="polite" data-c15-say></div>';
    var $ = function (s) { return root.querySelector(s); };
    var area = $('[data-c15-area]'), canvas = $('[data-c15-canvas]'), ghost = $('.c15-ghost'), dock = $('[data-c15-dock]'), trayEl = $('[data-c15-tray]'), layEl = $('[data-c15-layouts]');
    MODS.forEach(function (id) {
      var el = ctx.doc.createElement('section');
      el.className = 'c15-tile'; el.setAttribute('data-mod', id); el.setAttribute('role', 'group'); el.setAttribute('aria-label', LABEL[id] + ' tile'); el.style.display = 'none';
      el.innerHTML = '<div class="c15-face"><div class="c15-th"></div><div class="c15-tb"></div></div><button type="button" class="c15-x" data-c15-x="' + id + '" data-c15-f="x:' + id + '" aria-label="Put ' + LABEL[id] + ' in the tray" title="Put in the tray">' + icon('x', 14) + '</button>';
      canvas.appendChild(el);
      tiles[id] = { el: el, th: el.querySelector('.c15-th'), tb: el.querySelector('.c15-tb') };
    });

    /* ---------- state helpers ---------- */
    /* a quick run of tray moves gets one toast, not a pile of overlapping ones; say() still tells screen readers every time */
    function softToast(m) { if (hush) return; ctx.toast(m); hush = true; ctx.after(2400, function () { hush = false; }); }
    function say(m) { var s = $('[data-c15-say]'); if (s) s.textContent = m; }
    function isOn(id) { return st.order.indexOf(id) >= 0 || st.expanded === id; }
    function sizeOf(id) { return st.expanded === id ? 'L' : (st.up[id] || st.sizes[id]); }
    function effList(skip) {
      var l = [], ex = st.expanded;
      if (ex && ex !== skip && st.order.indexOf(ex) < 0) l.push({ id: ex, size: 'L' });   /* a tile from the tray peeks in at the front */
      st.order.forEach(function (id) { if (id !== skip) l.push({ id: id, size: id === ex ? 'L' : st.sizes[id] }); });   /* an expanded tile keeps its slot */
      return l;
    }
    function presetNow() {
      if (st.expanded) return null;
      return PRESETS.filter(function (p) { return p.list.length === st.order.length && p.list.every(function (x, i) { return st.order[i] === x[0] && st.sizes[x[0]] === x[1]; }); })[0] || null;
    }
    function focusKey() { var a = root.getRootNode().activeElement, f = a && a.closest ? a.closest('[data-c15-f]') : null; return f ? f.getAttribute('data-c15-f') : null; }
    function refocus(k) {
      if (!k || ctx.static) return false;
      var el = root.querySelector('[data-c15-f="' + k + '"]'), rr = root.getRootNode(); if (!el) return false;
      if (el !== rr.activeElement) el.focus({ preventScroll: true });
      return rr.activeElement === el;
    }
    /* put focus back on k; if that element is gone or hidden (a tile just left for the tray) fall back to the Arrange/Done button, so keys keep working */
    function landFocus(k) {
      if (ctx.static) return;
      if (k && refocus(k)) return;
      var a = root.getRootNode().activeElement; if (a && (a === ctx.shell || root.contains(a))) return;
      var d = $('[data-c15-edit]'); if (d) d.focus({ preventScroll: true });
    }
    function smoothTo(y) { var rm = ctx.doc.defaultView && ctx.doc.defaultView.matchMedia && ctx.doc.defaultView.matchMedia('(prefers-reduced-motion: reduce)').matches; area.scrollTo({ top: Math.max(0, y), behavior: rm ? 'auto' : 'smooth' }); }
    /* bring a tile into view only if it is not already fully visible */
    function reveal(id) {
      var p = lastPos[id]; if (!p || !lastG) return;
      var r = rectFor(lastG, p), top = area.scrollTop, vh = area.clientHeight - PADV;
      if (r.y >= top && r.y + r.h <= top + vh) return;
      smoothTo(r.y - lastG.g + 15);   /* top of the tile just clears the previous row's under-edge */
    }
    function reflow(o) { render(ctx.view(), o); }
    /* an S tile that justify has stretched to M room or more shows its M content, so no tile is a small fact adrift in a big card */
    function upgrades() {
      var P = pack(effList()), u = {};
      Object.keys(P.pos).forEach(function (id) { var p = P.pos[id]; if (st.sizes[id] === 'S' && st.expanded !== id && p.w >= 6 && p.h >= 2) u[id] = 'M'; });
      return u;
    }

    /* ---------- the layout engine: tiles flow in order, first fit, on a 12-column grid ---------- */
    function pack(items) {
      var occ = [], pos = {}, bottom = 0;
      function free(x, y, w, h) { for (var j = y; j < y + h; j++) for (var i = x; i < x + w; i++) if (occ[j] && occ[j][i]) return false; return true; }
      function take(x, y, w, h) { for (var j = y; j < y + h; j++) { occ[j] = occ[j] || []; for (var i = x; i < x + w; i++) occ[j][i] = 1; } }
      items.forEach(function (it) {
        var d = SIZE[it.size], done = false;
        for (var y = 0; !done; y++) for (var x = 0; x <= COLS - d.w && !done; x++) {
          if (!free(x, y, d.w, d.h)) continue;
          take(x, y, d.w, d.h);
          pos[it.id] = { x: x, y: y, w: d.w, h: d.h }; bottom = Math.max(bottom, y + d.h); done = true;
        }
      });
      /* justify: a tile grows sideways, then downwards, into free cells next to it, so a reorder never leaves a hole in the board */
      items.forEach(function (it) { var p = pos[it.id]; while (p.x + p.w < COLS && free(p.x + p.w, p.y, 1, p.h)) { take(p.x + p.w, p.y, 1, p.h); p.w++; } });
      items.forEach(function (it) { var p = pos[it.id]; while (p.y + p.h < bottom && free(p.x, p.y + p.h, p.w, 1)) { take(p.x, p.y + p.h, p.w, 1); p.h++; } });
      return { pos: pos, rows: bottom };
    }
    function geom(rows) {
      var g = ctx.size().w < 1250 ? 12 : 14, W = canvas.clientWidth, H = area.clientHeight - PADV, vis = Math.max(3, Math.min(4, rows));
      return { g: g, W: W, H: H, cw: (W - g * (COLS - 1)) / COLS, rh: st.drag ? st.drag.rh : Math.max(96, Math.floor((H - g * (vis - 1)) / vis)) };
    }
    function rectFor(G, p) { return { x: p.x * (G.cw + G.g), y: p.y * (G.rh + G.g), w: p.w * G.cw + (p.w - 1) * G.g, h: p.h * G.rh + (p.h - 1) * G.g }; }
    function layout(o) {
      o = o || {};
      if (!canvas.clientWidth) return;
      var items = effList(st.drag ? st.drag.id : null);
      if (st.drag && !st.drag.toTray) items.splice(st.drag.idx, 0, { id: GHOST, size: st.drag.size });
      var P = pack(items), G = geom(P.rows);
      lastG = G; lastPos = P.pos;
      canvas.style.height = Math.max(G.H, P.rows * (G.rh + G.g) - G.g) + 'px';
      canvas.style.setProperty('--cw', G.cw + 'px'); canvas.style.setProperty('--rh', G.rh + 'px'); canvas.style.setProperty('--g', G.g + 'px');
      items.forEach(function (it, i) {
        var r = rectFor(G, P.pos[it.id]), el = it.id === GHOST ? ghost : tiles[it.id].el;
        el.style.left = r.x + 'px'; el.style.top = r.y + 'px'; el.style.width = r.w + 'px'; el.style.height = r.h + 'px';
        if (it.id !== GHOST) el.style.setProperty('--c15-d', o.stagger ? i * 32 + 'ms' : '0ms');
        else ghost.textContent = 'Drop ' + LABEL[st.drag.id] + ' here';
      });
      ghost.hidden = !(st.drag && !st.drag.toTray);
      $('.c15-void').hidden = items.length > 0 || !!st.drag;
      if (o.stagger) { var tok = ++clearTok; ctx.after(720, function () { if (tok === clearTok) MODS.forEach(function (id) { tiles[id].el.style.setProperty('--c15-d', '0ms'); }); }); }
      syncSoon(items); more();
    }
    function more() { area.classList.toggle('c15-more', area.scrollHeight - area.scrollTop - area.clientHeight > 10); area.classList.toggle('c15-less', area.scrollTop > 10); }
    area.addEventListener('scroll', more);
    /* keep the DOM (and so the Tab order) in the same order as the board; done after the slide so transitions are not cancelled */
    function syncSoon(items) {
      var tok = ++syncTok;
      ctx.after(760, function () {
        if (tok !== syncTok || st.drag || st.lift) return;
        var want = items.map(function (i) { return i.id; }).filter(function (id) { return id !== GHOST; });
        want = want.concat(MODS.filter(function (m) { return want.indexOf(m) < 0; }));
        var cur = Array.prototype.filter.call(canvas.children, function (c) { return c.classList.contains('c15-tile'); }).map(function (c) { return c.getAttribute('data-mod'); });
        if (cur.join() === want.join()) return;
        var fk = focusKey();
        want.forEach(function (id) { canvas.appendChild(tiles[id].el); });
        refocus(fk);
      });
    }

    /* ---------- content builders ---------- */
    function seg(steps, labels, tone) {
      return '<div class="c15-seg" role="img" aria-label="Seven steps">' + steps.map(function (s) { return '<span class="c15-sg s-' + s.state + '"><i></i>' + (labels ? '<em>' + esc(s.short) + '</em>' : '') + '</span>'; }).join('') + '</div>';
    }
    /* ok: done. warn: done with a caveat, or written but not verified. half: one half recorded. off: not run, nothing is waiting. wait: not yet. stop: failed. Only ok is ever green. */
    var RING = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true">';
    function mark(tone, why) {
      var g = tone === 'ok' ? icon('check', 14) : (tone === 'stop' ? icon('x', 14) : (tone === 'warn' ? icon('alert', 14) : (tone === 'half' ? RING + '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 0 0 18z" fill="currentColor" stroke="none"/></svg>' : (tone === 'off' ? RING + '<circle cx="12" cy="12" r="9" stroke-dasharray="4 3.4"/></svg>' : icon('clock', 20)))));
      return '<span class="c15-mk t-' + tone + '"' + (why ? ' title="' + esc(why) + '"' : '') + '>' + g + '</span>';
    }
    function mono(s) {
      return '<button type="button" class="rf-skill sm c15-mono ' + (s.applied ? 'is-applied' : 'is-available') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" data-c15-f="sk:' + esc(s.id) + '" aria-label="' + esc(s.name) + (s.applied ? ', applied' : ', available') + '" title="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>';
    }
    function opts(d) {
      return '<div class="c15-opts' + (d.answered ? ' is-done' : '') + '" role="group" aria-label="Options">' + d.options.map(function (o) {
        var ch = d.answered === o.id;
        return '<button type="button" class="c15-opt' + (ch ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" data-c15-f="o:' + esc(d.id) + ':' + esc(o.id) + '" aria-pressed="' + ch + '"><b>' + esc(o.label) + '</b>' + (o.recommended ? '<em>recommended</em>' : '') + '<span>' + esc(o.hint) + '</span></button>';
      }).join('') + '</div>' + (d.answered ? '<p class="c15-ans">' + esc(d.answeredOption.consequence) + ' <button type="button" class="c15-undo" data-act="unanswer" data-decision="' + esc(d.id) + '" data-c15-f="u:' + esc(d.id) + '">Undo</button></p>' : '');
    }
    function dueTag(d) { return d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : (d.priority === 'soon' ? 'Needs you soon' : 'Later')); }
    function evBits(v) {
      var e = v.evidence, c = e.checks.candidate, big, sub;
      if (c.status === 'pass') { big = '<span class="c15-big"><span>' + c.passed + '</span> of ' + c.total + '</span>'; sub = 'checks pass on the candidate'; }
      else if (c.status === 'pending') { big = '<span class="c15-big txt">Not run yet</span>'; sub = 'Checks start at step 5'; }
      else { big = '<span class="c15-big txt">No result</span>'; sub = 'The checks never finished'; }
      var live = v.scenario === 'running', ok = c.status === 'pass';
      var ct = ok ? 'ok' : (c.status === 'pending' ? 'wait' : 'off');   /* checks that never ran are not failed checks, so no red cross */
      var pt = e.proof.status === 'demonstrated' ? 'ok' : (e.proof.before.recorded ? 'half' : 'wait');   /* the shared data records the "before" half only until the checks finish */
      var rt = e.review.status === 'not_started' ? (live ? 'wait' : 'off') : (e.review.caveat ? 'warn' : 'ok');   /* a review that passed with a caveat is not a plain green tick */
      var dt = v.diff.partial ? 'wait' : (ok ? 'ok' : 'warn');   /* all files written is not the same as verified */
      return { big: big, sub: sub, ct: ct, pt: pt, rt: rt, dt: dt, pl: e.proof.statusLabel.toLowerCase() };
    }
    function chatForm() { return '<form class="rf-chatform" data-act="chat-form" autocomplete="off"><input name="msg" type="text" data-c15-f="chat-in" placeholder="Ask or tell RockFlow something" aria-label="Message"><button type="submit" class="rf-sendbtn" aria-label="Send">' + icon('send', 15) + '</button></form>'; }

    var BODY = {};
    BODY.run = function (v, sz) {
      var r = v.run, o = v.older, state = r.tone === 'live' ? 'In progress' : (r.tone === 'stop' ? 'Stopped' : 'Done');
      var lr = '<div class="c15-card"><b>Last recorded at ' + esc(r.lastRecorded.at) + '</b>' + esc(r.lastRecorded.text) + '</div>';
      var older = '<div class="c15-older"><b>Older run ' + esc(o.num) + '</b><span class="c15-otitle"> ' + esc(o.title) + ':</span> ' + esc(o.statusLabel.toLowerCase()) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ' (' + esc(o.elapsedText) + '). <span class="c15-cause">' + esc(o.cause) + '</span></div>';
      var na = v.metrics.filter(function (m) { return !m.available; });
      var naLine = na.length ? '<p class="c15-na">Tokens, cost, coverage: ' + ui.unavailable(na.map(function (m) { return m.reason; }).join(' ')) + ' <span class="c15-nafull">The runner does not report usage, and no coverage tool is set up.</span><span class="c15-nashort">Not reported; no coverage tool.</span></p>' : '';
      var lead = r.sentence.replace(/^Step \d+ of \d+: (.)/, function (m, c) { return c.toUpperCase(); });   /* the header and the numeral already say which step */
      if (sz === 'S') return '<div class="c15-split"><div class="c15-num"><b>' + r.stepNo + '</b><span>of 7</span></div><div class="c15-stk"><span class="c15-lbl"><b>' + esc(r.step.short) + '</b></span><span class="c15-state c15-hs">' + state + '</span><span class="c15-clock sm" data-rf="elapsed">' + esc(r.elapsedText) + '</span></div></div>' + seg(r.steps);
      if (sz === 'M') return '<div class="c15-hero"><div class="c15-num"><b>' + r.stepNo + '</b><span>of 7: ' + esc(r.step.short) + '</span></div><div class="c15-stk"><span class="c15-state">' + state + '</span><span class="c15-clock" data-rf="elapsed" style="font-size:34px">' + esc(r.elapsedText) + '</span></div></div><p class="c15-lead">' + esc(lead) + '</p>' + seg(r.steps, true) + lr + older + naLine;
      var mets = ui.metrics(v);
      return '<div class="c15-screen"><div class="c15-cols"><div><p class="c15-lead">' + esc(r.sentence) + '</p>' + (r.cause ? '<p class="mu">' + esc(r.cause) + '</p>' : '') + '<h3>The seven steps</h3>' + ui.stepsList(v) + '</div><div><h3>Numbers</h3>' + mets +
        '<h3>Older run ' + esc(o.num) + '</h3><div class="c15-oc"><b>' + esc(o.title) + '</b><p class="mu">' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + ' of 7. ' + esc(o.elapsedText) + ' elapsed. Written by ' + esc(o.model.name) + '.</p><p>' + esc(o.cause) + '</p><p class="mu">Half a change to ' + esc(o.diff.path) + ' (' + RF.fmt.signed(o.diff.add, o.diff.del) + '). ' + esc(o.evidence) + '</p>' + seg(o.steps) + '</div>' +
        '<button type="button" class="c15-ghostbtn" data-c15-older data-c15-f="older" aria-expanded="' + st.olderOpen + '">' + (st.olderOpen ? 'Hide' : 'Inspect') + ' the record of ' + esc(o.num) + '</button>' +
        (st.olderOpen ? '<div style="margin-top:8px">' + o.events.map(function (e) { return '<div class="c15-ev"><time>' + esc(RF.fmt.clock(e.t * 1000)) + '</time><span>' + esc(e.text) + '</span></div>'; }).join('') + '</div>' : '') +
        '<h3>Recorded so far</h3>' + r.events.slice(-6).reverse().map(function (e) { return '<div class="c15-ev"><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></div>'; }).join('') + '</div></div></div>';
    };
    BODY.decisions = function (v, sz) {
      var d = v.decision, q = v.decisions.slice(1);
      if (sz === 'S') return '<div data-rf="decision"><div class="c15-split" style="align-items:center"><div class="c15-num"><b>' + v.pendingCount + '</b><span>waiting</span></div><span class="c15-dtag">' + dueTag(d) + '</span></div><p class="c15-one c15-dq">' + esc(d.question) + '</p></div>';
      if (sz === 'M') return '<div data-rf="decision" class="c15-dm"><span class="c15-dtag">' + dueTag(d) + ': ' + esc(d.due) + '</span><p class="c15-lead">' + esc(d.question) + '</p><p class="c15-tall c15-lbl c15-why">' + esc(d.why) + '</p>' + opts(d) +
        '<div class="c15-dfoot"><div class="c15-tall c15-qs">' + q.map(function (x) { return '<p><b>' + dueTag(x) + '</b> ' + esc(x.question) + '</p>'; }).join('') + '</div>' +
        '<p class="c15-lbl">' + q.length + ' more in the queue. <button type="button" class="c15-undo" data-c15-expand="decisions" data-c15-f="more">See them</button></p></div></div>';
      return '<div class="c15-screen" data-rf="decision"><span class="c15-dtag" style="background:#1d1106;color:#fff;display:inline-flex;margin-bottom:8px">' + (d.blocking ? 'Blocking: ' : 'Not blocking: ') + esc(d.due) + '</span><p class="c15-lead" style="font-size:21px">' + esc(d.question) + '</p><p class="mu">' + esc(d.why) + '</p>' + ui.checklist(d) + opts(d) +
        '<h3 style="margin-top:18px">Also waiting</h3>' + q.map(function (x) {
          return '<div class="c15-qrow"><b>' + esc(x.question) + '</b><span class="mu">' + esc(x.why) + '</span>' + (x.answered ? '<p class="mu" style="margin-top:4px">' + esc(x.answeredOption.consequence) + ' <button type="button" class="c15-undo" data-act="unanswer" data-decision="' + esc(x.id) + '">Undo</button></p>' :
            '<div class="c15-chips">' + x.options.map(function (o) { return '<button type="button" class="rf-pop-btn sm" data-act="answer" data-decision="' + esc(x.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>'; }).join('') + '</div>';
    };
    BODY.evidence = function (v, sz) {
      var e = v.evidence, b = evBits(v);
      if (sz === 'S') return '<div>' + b.big + '<p class="c15-lbl" style="margin:4px 0 0">' + esc(b.sub) + '</p></div><div class="c15-minis c15-tall-s"><span>' + mark(b.ct) + 'Checks</span><span>' + mark(b.pt, b.pt === 'half' ? 'Proof of fix: ' + b.pl : '') + 'Proof' + (b.pt === 'half' ? ' ' + b.pl : '') + '</span><span>' + mark(b.rt, b.rt === 'warn' ? e.review.statusLabel : '') + 'Review' + (b.rt === 'warn' ? ' (caveat)' : '') + '</span></div>';
      if (sz === 'M') return '<div class="c15-rows"><div class="c15-row">' + mark(b.ct) + '<div><b>Checks</b>' + esc(e.checks.candidate.label) + '</div></div><div class="c15-row">' + mark(b.dt) + '<div><b>Diff</b>' + esc(v.diff.note) + (b.dt === 'warn' ? ' Not verified.' : '') + '</div></div>' +
        '<div class="c15-row">' + mark(b.pt) + '<div><b>Proof of fix: ' + esc(e.proof.statusLabel.toLowerCase()) + '</b>' + esc(e.proof.after.recorded ? 'Fails on main, passes on the candidate.' : 'Fails on main. ' + e.proof.after.detail) + '</div></div>' +
        '<div class="c15-row">' + mark(b.rt) + '<div><b>Independent review: ' + esc(e.review.statusLabel.toLowerCase()) + '</b>' + (e.review.caveat ? esc(e.review.caveat.split('. ')[0]) + '.' : (v.scenario === 'running' ? 'Review starts at step 6.' : 'The run stopped before step 6.')) + '</div></div></div>';
      var body;
      if (st.evTab === 'checks') body = '<p class="c15-lead">' + esc(e.verdict.text) + '</p><div class="c15-twin"><div>' + mark('ok') + '<b>Main</b>' + esc(e.checks.base.label) + '</div><div>' + mark(b.ct) + '<b>Candidate</b>' + esc(e.checks.candidate.label) + '</div><div>' + mark(b.pt) + '<b>Proof of fix</b>' + esc(e.proof.statusLabel) + '</div><div>' + mark(b.rt) + '<b>Independent review</b>' + esc(e.review.statusLabel) + '</div></div>' + ui.testRows(v) + '<p class="c15-note">Showing the ' + e.tests.length + ' checks that matter for this change. ' + e.checks.candidate.total + ' run in full.</p>';
      else if (st.evTab === 'diff') body = '<p class="mu">' + esc(v.diff.note) + ' Pick a skill to see which hunks it shaped.</p><div class="c15-chips" style="margin:8px 0 12px">' + v.skills.filter(function (s) { return s.applied; }).map(function (s) {
        return '<button type="button" class="rf-skill is-applied" data-c15-focus="' + esc(s.id) + '" data-c15-f="fs:' + esc(s.id) + '" aria-pressed="' + (st.skillFocus === s.id) + '" style="' + (st.skillFocus === s.id ? 'background:#08241a;color:#fff' : '') + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span>' + esc(s.name) + '</button>'; }).join('') + '</div>' + ui.diffAll(v, { why: true, highlight: st.skillFocus });
      else body = '<div class="c15-cols wide"><div><h3>Proof of fix: ' + esc(e.proof.statusLabel) + '</h3><p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p>' +
        '<h3>Independent review: ' + esc(e.review.statusLabel) + '</h3><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started.') + '</p><h3>Safety and scope</h3><p>' + esc(e.safety.label) + '</p><p>' + esc(e.scope.label) + '</p></div>' +
        '<div><h3>What a traveler sees</h3><p class="mu">' + esc(e.behavior.request) + '</p><div class="c15-ba"><div class="bad"><b>' + esc(e.behavior.before.label) + ': ' + esc(e.behavior.before.headline) + '</b>' + e.behavior.before.lines.map(function (x) { return '<span>' + esc(x) + '</span><br>'; }).join('') + '</div>' +
        (e.behavior.after ? '<div class="good"><b>' + esc(e.behavior.after.label) + ': ' + esc(e.behavior.after.headline) + '</b>' + e.behavior.after.lines.map(function (x) { return '<span>' + esc(x) + '</span><br>'; }).join('') + '</div>' : '<div><b>On the candidate</b><span class="mu">' + ui.unavailable('Not recorded') + ' ' + esc(e.behavior.afterNote) + '</span></div>') + '</div></div></div>';
      return '<div class="c15-screen" data-rf="evidence-view"><div class="c15-tabs" role="tablist">' + [['checks', 'Checks'], ['diff', 'Diff (' + v.diff.totals.files + ' files)'], ['proof', 'Proof and review']].map(function (t) {
        return '<button type="button" role="tab" data-c15-tab="' + t[0] + '" data-c15-f="tab:' + t[0] + '" aria-selected="' + (st.evTab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>' + body + '</div>';
    };
    BODY.project = function (v, sz) {
      var p = v.project, files = v.files.filter(function (f) { return f.status; });
      var fl = '<ul class="c15-files">' + files.map(function (f) { return '<li><code>' + esc(f.path) + '</code><span>' + (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : (f.status === 'A' ? 'new ' : '') + '+' + f.add + ' −' + f.del)) + '</span></li>'; }).join('') + '</ul>';
      if (sz === 'S') return '<h3 class="c15-pname">' + esc(p.name) + '</h3><p class="c15-one" style="-webkit-line-clamp:2">' + esc(v.brief.goal) + '</p><p class="c15-lbl c15-one c15-tall-s" style="margin:0">Run ' + esc(v.run.num) + ' has touched ' + v.diff.totals.files + ' of 6 planned files.</p><div class="c15-tags"><span>main ' + esc(p.baseCommit) + '</span><span>' + p.baseChecks + ' checks on main</span></div>';
      if (sz === 'M') return '<div class="c15-duo"><div><p class="c15-lead sm">' + esc(v.brief.request) + '</p><ul class="c15-ul">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div><div><p class="c15-lbl"><b>Files this run touches</b></p>' + fl + '</div></div>';
      var ul = function (a) { return '<ul class="c15-ul" style="list-style:disc;padding-left:18px;display:grid;gap:3px">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; };
      return '<div class="c15-screen"><div style="display:flex;gap:10px;align-items:flex-start"><p class="c15-lead" style="flex:1">' + esc(v.brief.request) + '</p><button type="button" class="c15-ghostbtn" data-c15-brief data-c15-f="brief">Edit brief</button></div><div class="c15-cols"><div><h3>Goal</h3><p>' + esc(v.brief.goal) + '</p><h3>Constraints</h3>' + ul(v.brief.constraints) + '<h3>Definition of done</h3>' + ul(v.brief.done) + '<h3>Conventions</h3>' + ul(v.brief.conventions) + '</div>' +
        '<div><h3>Project notes</h3>' + v.notes.map(function (n) { return '<p><span class="c15-kind ' + n.kind + '">' + n.kind + '</span>' + esc(n.text) + '<br><span class="mu">' + esc(n.source) + '</span></p>'; }).join('') + '<h3>Files this run touches</h3>' + fl.replace('class="c15-files"', 'class="c15-files" style="--tm:#565a65;--ti:#1b1d24"') + '</div></div></div>';
    };
    BODY.skills = function (v, sz) {
      var app = v.skills.filter(function (s) { return s.applied; }), av = v.skills.filter(function (s) { return !s.applied; });
      if (sz === 'S') return '<div class="c15-split" style="align-items:center"><div class="c15-num"><b>' + app.length + '</b><span><i class="c15-sw on"></i>applied</span></div><span class="c15-lbl"><i class="c15-sw off"></i><b>' + av.length + ' available</b></span></div><p class="c15-one c15-nm c15-lbl" style="margin:0">' + app.map(function (s) { return esc(s.name); }).join(', ') + '</p><div class="c15-mono-row">' + v.skills.map(mono).join('') + '</div>';
      if (sz === 'M') return '<p class="c15-lbl" style="margin:0"><b>Applied to run ' + esc(v.run.num) + '</b></p><div class="c15-chips">' + ui.skillChips(v, 'applied') + '</div><p class="c15-lbl" style="margin:2px 0 0"><b>Available, not applied</b></p><div class="c15-chips">' + ui.skillChips(v, 'available') + '</div><p class="c15-lbl" style="margin:auto 0 0">Click a skill to see what it contributes.</p>';
      function row(s) { return '<div class="c15-srow"><span class="rf-skill-mono" style="background:' + (s.applied ? '#120d33' : 'transparent') + ';color:' + (s.applied ? '#fff' : '#565a65') + ';box-shadow:' + (s.applied ? 'none' : 'inset 0 0 0 2px #bdb6a8') + '">' + esc(s.mono) + '</span><div><button type="button" class="c15-undo" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" style="font-size:14px;color:var(--rf-fg)">' + esc(s.name) + '</button><p>' + esc(s.applied ? s.did : s.contributes) + '</p></div><button type="button" class="c15-pick" data-act="skill-queue" data-skill="' + esc(s.id) + '" aria-pressed="' + s.queued + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button></div>'; }
      return '<div class="c15-screen"><h3>Applied to run ' + esc(v.run.num) + '</h3>' + app.map(row).join('') + '<h3>Available</h3>' + av.map(row).join('') + '<p class="c15-note">Changes here apply from the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with.</p></div>';
    };
    BODY.model = function (v, sz) {
      var m = v.models, a = m.active;
      var bars = function (n) { var s = ''; for (var i = 1; i <= 5; i++) s += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars">' + s + '</span>'; };
      var rate = function (cls, extra) { return '<div class="c15-rate ' + cls + '"><span class="c15-rl">Catalogue rating, not measured</span><div class="c15-bars"><span>Speed ' + bars(a.speed) + '</span><span>Depth ' + bars(a.depth) + '</span>' + (extra || '') + '</div></div>'; };
      if (sz === 'S') return '<span class="c15-lbl c15-hs">Writes run ' + esc(v.run.num) + '</span><span class="c15-modelchip">' + ui.modelChip(v) + '</span>' + rate('c15-tall-s') + '<span class="c15-lbl">Reviewed by <b>' + esc(m.reviewer.name) + '</b>' + (m.changed ? '. Next run: ' + esc(m.next.name) : '') + '</span>';
      if (sz === 'M') return '<span class="c15-modelchip">' + ui.modelChip(v) + '</span>' + rate('', '<span>' + esc(a.context) + '</span>') + '<p class="c15-lbl" style="margin:0">' + esc(m.note) + '</p><p class="c15-tall c15-lbl" style="margin:0">' + esc(a.blurb) + ' ' + esc(a.pace) + '</p><div class="c15-tall2">' + m.list.map(function (x) {
          return '<div class="c15-pr"><span><b>' + esc(x.name) + '</b> ' + esc(x.size) + (x.id === a.id ? ', this run' : '') + (x.id === m.reviewer.id ? ', reviewer' : '') + '</span><button type="button" class="c15-pick" data-act="model-pick" data-model="' + esc(x.id) + '" aria-pressed="' + (x.id === m.next.id) + '">' + (x.id === m.next.id ? 'Next run uses this' : 'Use for next run') + '</button></div>'; }).join('') + '</div><p class="c15-lbl" style="margin:auto 0 0">Reviewed by <b>' + esc(m.reviewer.name) + '</b>. ' + esc(m.reviewerRule) + '</p>';
      return '<div class="c15-screen"><p class="c15-lead sm">' + esc(m.note) + '</p>' + m.list.map(function (x) {
        return '<div class="c15-mrow"><div><b>' + esc(x.name) + '</b> <span class="mu">' + esc(x.size) + ', ' + esc(x.context) + '</span>' + (x.id === a.id ? ' <span class="c15-kind fact">this run</span>' : '') + (x.id === m.reviewer.id ? ' <span class="c15-kind">reviewer</span>' : '') + '<p>' + esc(x.blurb) + ' ' + esc(x.pace) + '</p><p>Catalogue rating, not measured. Speed ' + bars(x.speed) + ' Depth ' + bars(x.depth) + '</p></div><button type="button" class="c15-pick" data-act="model-pick" data-model="' + esc(x.id) + '" aria-pressed="' + (x.id === m.next.id) + '">' + (x.id === m.next.id ? 'Next run uses this' : 'Use for next run') + '</button></div>'; }).join('') +
        '<p class="c15-note">' + esc(m.reviewerRule) + '</p>' + ui.metrics(v, ['tokens', 'cost']) + '</div>';
    };
    BODY.chat = function (v, sz) {
      var msgs = v.chat.messages, last = msgs[msgs.length - 1];
      if (sz === 'S') return '<p class="c15-lbl c15-hs" style="margin:0"><b>' + msgs.length + ' messages.</b> Latest from ' + (last.who === 'you' ? 'you' : 'RockFlow') + ':</p><p class="c15-one" style="-webkit-line-clamp:2">' + esc(last.text) + '</p>' + chatForm();
      if (sz === 'M') return '<div class="c15-thread" data-c15-thread>' + ui.chatThread(v, { last: 2 }) + '</div>' + chatForm();
      return '<div class="c15-screen" style="display:flex;flex-direction:column;gap:10px"><div class="c15-thread" data-c15-thread style="flex:1">' + ui.chatThread(v) + '</div>' + chatForm() + '</div>';
    };

    function headHtml(id) {
      var ex = st.expanded === id, left;
      if (st.edit) left = '<button type="button" class="c15-grip" data-c15-grip="' + id + '" data-c15-f="h:' + id + '" aria-pressed="' + (st.lift === id) + '" aria-label="Move ' + LABEL[id] + '. Space lifts it, arrow keys move it, Space drops it. Delete puts it in the tray.">' + icon('grip', 16) + '<span class="c15-title">' + LABEL[id] + '</span></button>';
      else left = '<span class="c15-tw">' + icon(ICON[id], 19) + '<span class="c15-title">' + LABEL[id] + '</span></span>';
      var right = '';
      if (st.edit) right = '<span class="c15-sizes" role="group" aria-label="Size of ' + LABEL[id] + '">' + ['S', 'M', 'L'].map(function (s) { return '<button type="button" data-c15-size="' + id + ':' + s + '" data-c15-f="sz:' + id + ':' + s + '" aria-pressed="' + (st.sizes[id] === s) + '" aria-label="' + LABEL[id] + ' size ' + s + '">' + s + '</button>'; }).join('') + '</span>';
      else if (ex) right = '<button type="button" class="c15-ib" data-c15-expand="' + id + '" data-c15-f="ex:' + id + '" aria-label="Back to the arranged size" title="Back to ' + st.sizes[id] + ' (Esc)">' + icon('collapse', 16) + '</button>';
      else if (id === 'evidence' && st.sizes[id] !== 'L') right = '<button type="button" class="c15-ob" data-rf-open="evidence" data-c15-open="evidence" data-c15-f="open-ev" title="Open the evidence. Evidence grows to L.">' + icon('eye', 15) + '<span class="c15-ofull">Open evidence</span><span class="c15-oshort">Open</span></button>';
      else if (st.sizes[id] !== 'L') right = '<button type="button" class="c15-ib" data-c15-expand="' + id + '" data-c15-f="ex:' + id + '" aria-label="Expand ' + LABEL[id] + ' to L" title="Expand to L">' + icon('expand', 16) + '</button>';
      return left + '<span class="c15-sp"></span>' + right;
    }

    /* ---------- render ---------- */
    function put(el, key, html) { if (cache[key] === html) return false; cache[key] = html; var s = el.scrollTop; el.innerHTML = html; el.scrollTop = s; return true; }
    function renderTile(id, v) {
      var t = tiles[id], on = isOn(id), was = t.el.style.display !== 'none';
      t.el.style.display = on ? '' : 'none';
      if (!on) { cache['sz:' + id] = null; return; }
      var sz = sizeOf(id);
      t.el.setAttribute('data-size', sz);
      t.el.classList.toggle('c15-lifted', st.lift === id);
      put(t.th, 'h:' + id, headHtml(id));
      var sizeChanged = cache['sz:' + id] !== sz; cache['sz:' + id] = sz;
      t.tb.className = 'c15-tb is-' + sz;
      var changed = put(t.tb, 'b:' + id, BODY[id](v, sz));
      if (sizeChanged && changed) { t.tb.scrollTop = 0; t.tb.classList.remove('c15-in'); void t.tb.offsetWidth; t.tb.classList.add('c15-in'); }
      if (!was) { t.el.classList.remove('c15-pop'); void t.el.offsetWidth; t.el.classList.add('c15-pop'); }
      if (id === 'chat' && changed) { var th = t.tb.querySelector('[data-c15-thread]'); if (th) th.scrollTop = th.scrollHeight; }
    }
    function renderTop(v) {
      var r = v.run, d = v.decision;
      $('[data-c15-proj]').textContent = v.project.name;
      $('[data-c15-live]').innerHTML = '<span class="c15-st t-' + v.tone + '">' + ui.statusChip(v) + '</span><span class="c15-stepx" data-rf="step">' + (r.tone === 'stop' ? 'Stopped at step ' : 'Step ') + r.stepNo + ' of 7: ' + esc(r.step.short) + '</span><span class="c15-clock" data-rf="elapsed">' + esc(r.elapsedText) + '</span>';
      var need = $('[data-c15-need]');
      if (st.edit) need.innerHTML = '<p class="c15-hint">Arranging. Drag to move, S M L to resize, X to the tray. Esc to finish.</p>';
      else need.innerHTML = '<button type="button" class="c15-key c15-need' + (d.answered ? ' is-done' : '') + '" data-c15-peek="decisions" data-c15-f="need"><b>' + (d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon')) + '</b><span>' + esc(d.question) + '</span>' + (v.pendingCount ? '<i class="c15-badge" aria-label="' + v.pendingCount + ' decisions waiting">' + v.pendingCount + '</i>' : '') + '</button>';
      var ab = $('[data-c15-edit]'); ab.classList.toggle('is-on', st.edit);
      ab.innerHTML = st.edit ? icon('check', 16) + 'Done' : icon('grid', 16) + 'Arrange';
      ab.setAttribute('aria-label', st.edit ? 'Done arranging' : 'Arrange the board');
    }
    function renderDock() {
      var tray = MODS.filter(function (id) { return st.order.indexOf(id) < 0; });
      trayEl.className = 'c15-tray' + (tray.length >= 5 ? ' c15-tight' : '');
      if (st.edit) trayEl.setAttribute('title', 'Drop a tile here to put it away'); else trayEl.removeAttribute('title');
      trayEl.innerHTML = '<span class="c15-dock-l">Tray</span>' + (tray.length ? tray.map(function (id) {
        return '<button type="button" class="c15-chip" data-mod="' + id + '" data-c15-add="' + id + '" data-c15-f="add:' + id + '" aria-label="' + (id === 'chat' ? 'Add chat' : 'Add ' + LABEL[id]) + '">' + icon('plus', 15) + (id === 'chat' ? 'Add chat' : LABEL[id]) + '</button>'; }).join('') : '<span class="c15-empty">Every module is on the board.</span>') +
        (st.edit && tray.length < 3 ? '<span class="c15-trayhint">Drop a tile here to put it away</span>' : '');   /* with a full tray the dashed border says it, and the chips need the room */
      var pn = presetNow();
      layEl.innerHTML = '<span class="c15-dock-l">Layouts</span>' + PRESETS.map(function (p, i) {
        return '<button type="button" class="c15-key" data-c15-preset="' + p.id + '" data-c15-f="p:' + p.id + '" aria-pressed="' + (!!pn && pn.id === p.id) + '" title="' + p.label + ' (press ' + (i + 1) + ')"><span class="c15-full">' + p.label + '</span><span class="c15-short">' + p.short + '</span></button>'; }).join('') +
        (st.edit ? '<button type="button" class="c15-link" data-c15-reset data-c15-f="reset">Reset</button>' : '');
    }
    function render(v, o) {
      var fk = focusKey(), inp = root.querySelector('[data-c15-f="chat-in"]'), keep = inp && !sending ? { v: inp.value, s: inp.selectionStart } : null;
      sending = false;
      root.classList.toggle('c15-editing', st.edit);
      st.up = upgrades();
      renderTop(v);
      MODS.forEach(function (id) { renderTile(id, v); });
      renderDock();
      layout(o);
      var ni = root.querySelector('[data-c15-f="chat-in"]'); if (keep && ni && keep.v) { ni.value = keep.v; try { ni.setSelectionRange(keep.s, keep.s); } catch (e) { /* ignore */ } }
      if (fk) landFocus(fk);
    }

    /* ---------- actions ---------- */
    function setEdit(on) {
      st.edit = on; st.lift = null; st.drag = null; if (on) st.expanded = null;
      say(on ? 'Arranging. Tiles can be dragged, resized and put in the tray.' : 'Arrangement kept.');
      reflow();
    }
    /* an expanded tile grows to L in its own slot (the others reflow around it) and the board scrolls to it only if it is out of view; closing it returns to where you were */
    function collapse() {
      if (!st.expanded) return;
      st.expanded = null; reflow();
      if (st.back != null) { var y = st.back; st.back = null; if (Math.abs(area.scrollTop - y) > 2) smoothTo(y); }
    }
    function expand(id) {
      if (st.expanded === id) { collapse(); return; }
      if (!st.expanded) st.back = area.scrollTop;
      st.expanded = id; reflow(); reveal(id);
    }
    function applyPreset(p) {
      var chat = st.order.indexOf('chat') >= 0;
      st.expanded = null; st.back = null; st.lift = null;
      st.order = p.list.map(function (x) { return x[0]; }); p.list.forEach(function (x) { st.sizes[x[0]] = x[1]; });
      area.scrollTop = 0; reflow({ stagger: true });
      if (chat) softToast('Chat is back in the tray.');   /* the pressed layout button already confirms the preset */
      say(p.label + ' layout applied.' + (chat ? ' Chat is back in the tray.' : ''));
    }
    function resetBoard() { st.order = DEF_ORDER.slice(); st.sizes = Object.assign({}, DEF_SIZES); st.expanded = null; st.back = null; area.scrollTop = 0; reflow({ stagger: true }); softToast('Board reset to the starting arrangement.'); }
    function setSize(id, s) { st.sizes[id] = s; if (st.expanded === id) { st.expanded = null; st.back = null; } reflow(); say(LABEL[id] + ' is now ' + s + '.'); }
    function toTray(id) {
      st.order = st.order.filter(function (x) { return x !== id; }); if (st.expanded === id) st.expanded = null; if (st.lift === id) st.lift = null;
      reflow(); landFocus('add:' + id);   /* the focused X or grip just vanished: follow the tile to its tray chip */
      softToast(LABEL[id] + ' is in the tray. Click it there to bring it back.'); say(LABEL[id] + ' put in the tray.');
    }
    function addTile(id) {
      if (st.order.indexOf(id) >= 0) return;
      st.order.push(id); reflow(); reveal(id);
      softToast(LABEL[id] + ' is on the board. Arrange to move or resize it.'); say(LABEL[id] + ' added to the board.');
    }
    function peek(id) {
      if (st.sizes[id] === 'L' && st.order.indexOf(id) >= 0 && !st.edit) { reveal(id); say(LABEL[id] + ' is already open.'); return; }
      if (st.edit) { st.edit = false; st.lift = null; }
      if (st.expanded !== id) { if (!st.expanded) st.back = area.scrollTop; st.expanded = id; }
      reflow(); reveal(id);
    }

    /* ---------- pointer drag: tiles and tray chips ---------- */
    function bestSlot(cx, cy) {
      var d = st.drag, list = effList(d.id), best = d.idx, bd = 1e9;
      for (var i = 0; i <= list.length; i++) {
        var items = list.slice(); items.splice(i, 0, { id: GHOST, size: d.size });
        var r = rectFor(lastG, pack(items).pos[GHOST]);
        var dist = Math.sqrt(Math.pow(cx - (r.x + r.w / 2), 2) + Math.pow(cy - (r.y + r.h / 2), 2)) - (i === d.idx ? 18 : 0);
        if (dist < bd) { bd = dist; best = i; }
      }
      return best;
    }
    ctx.drag(root, {
      selector: '.c15-tile, .c15-chip',
      start: function (e, p0, target) {
        if (!st.edit || !lastG) return false;
        var fromTray = target.classList.contains('c15-chip'), id = target.getAttribute('data-mod');
        if (!fromTray && e.target.closest && e.target.closest('button') && !e.target.closest('.c15-grip')) return false;
        var size = fromTray ? (st.sizes[id] === 'L' ? 'M' : st.sizes[id]) : st.sizes[id], w, h, ox, oy;
        if (fromTray) { var rr = rectFor(lastG, { x: 0, y: 0, w: SIZE[size].w, h: SIZE[size].h }); w = rr.w; h = rr.h; ox = w / 2; oy = 24; }
        else { var tr = ctx.rectOf(tiles[id].el); w = tr.w; h = tr.h; ox = p0.x - tr.x; oy = p0.y - tr.y; }
        st.drag = { id: id, fromTray: fromTray, size: size, w: w, h: h, ox: ox, oy: oy, rh: lastG.rh, idx: fromTray ? st.order.length : st.order.indexOf(id), toTray: false, on: false };
      },
      move: function (m) {
        var d = st.drag; if (!d) return;
        var el = tiles[d.id].el;
        if (!d.on) {
          d.on = true; el.classList.add('c15-dragging'); el.style.width = d.w + 'px'; el.style.height = d.h + 'px'; el.style.display = ''; layout();
        }
        var cr = ctx.rectOf(canvas), dk = ctx.rectOf(dock), ar = ctx.rectOf(area), lx = m.x - cr.x - d.ox, ly = m.y - cr.y - d.oy;
        d.toTray = m.y > dk.y - 8 && !(d.fromTray);
        if (d.toTray) { lx = m.x - cr.x - d.w * .2; ly = ar.y + ar.h - cr.y - d.h * .4 - 6; }   /* the tile shrinks into the tray */
        else {   /* keep the tile you carry inside the visible board so it is never cropped by the edge */
          var minY = area.scrollTop - 6, maxY = Math.max(minY, area.scrollTop - 10 + area.clientHeight - d.h - 8);
          lx = Math.max(0, Math.min(lx, lastG.W - d.w)); ly = Math.max(minY, Math.min(ly, maxY));
        }
        el.style.left = lx + 'px'; el.style.top = ly + 'px';
        el.classList.toggle('c15-sink', d.toTray); dock.classList.toggle('c15-hot', d.toTray);
        if (!d.toTray) d.idx = bestSlot(lx + d.w / 2, ly + d.h / 2);
        if (m.y < ar.y + 26) area.scrollTop -= 8; else if (m.y > ar.y + ar.h - 26 && !d.toTray) area.scrollTop += 8;
        layout();
      },
      end: function () {
        var d = st.drag; if (!d) return;
        if (!d.on) { st.drag = null; return; }
        var el = tiles[d.id].el; el.classList.remove('c15-dragging', 'c15-sink'); dock.classList.remove('c15-hot');
        st.drag = null;
        if (d.toTray) { st.order = st.order.filter(function (x) { return x !== d.id; }); softToast(LABEL[d.id] + ' is in the tray. Click it there to bring it back.'); say(LABEL[d.id] + ' put in the tray.'); }
        else {
          var list = effList(d.id).map(function (x) { return x.id; }); list.splice(d.idx, 0, d.id); st.order = list; say(LABEL[d.id] + ' placed at position ' + (d.idx + 1) + ' of ' + list.length + '.');
        }
        if (d.fromTray && d.toTray) el.style.display = 'none';
        reflow();
        if (d.toTray) landFocus('add:' + d.id);
      }
    });

    /* ---------- keyboard lift: Space picks a tile up, arrows move it, Space drops it ---------- */
    function liftMove(key) {
      var id = st.lift, list = effList(id), cur = st.order.indexOf(id), me = lastPos[id]; if (!me) return;
      var cx = me.x + me.w / 2, cy = me.y + me.h / 2, best = -1, bd = 1e9;
      for (var i = 0; i <= list.length; i++) {
        if (i === cur) continue;
        var items = list.slice(); items.splice(i, 0, { id: GHOST, size: st.sizes[id] });
        var p = pack(items).pos[GHOST], px = p.x + p.w / 2, py = p.y + p.h / 2, ok = key === 'ArrowRight' ? px > cx + .4 : key === 'ArrowLeft' ? px < cx - .4 : key === 'ArrowDown' ? py > cy + .4 : py < cy - .4;
        if (!ok) continue;
        var dist = Math.abs(px - cx) + Math.abs(py - cy); if (dist < bd) { bd = dist; best = i; }
      }
      if (best < 0) { say('Cannot move further that way.'); return; }
      list.splice(best, 0, { id: id, size: st.sizes[id] }); st.order = list.map(function (x) { return x.id; });
      reflow();
      var np = lastPos[id]; say(LABEL[id] + ' moved to row ' + (np.y + 1) + ', column ' + (np.x + 1) + '.');
    }

    /* ---------- events ---------- */
    /* a submitted message must not be restored into the fresh input; the next render clears the flag (no timer) */
    root.addEventListener('submit', function (e) { var i = e.target && e.target.elements && e.target.elements.msg; sending = !!(i && i.value.trim()); });
    root.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-c15-edit],[data-c15-preset],[data-c15-reset],[data-c15-expand],[data-c15-open],[data-c15-size],[data-c15-x],[data-c15-add],[data-c15-peek],[data-c15-tab],[data-c15-focus],[data-c15-older],[data-c15-grip],[data-c15-brief]') : null;
      if (!t) return;
      var a = function (n) { return t.getAttribute('data-c15-' + n); };
      if (t.hasAttribute('data-c15-edit')) setEdit(!st.edit);
      else if (t.hasAttribute('data-c15-preset')) applyPreset(PRESETS.filter(function (p) { return p.id === a('preset'); })[0]);
      else if (t.hasAttribute('data-c15-reset')) resetBoard();
      else if (t.hasAttribute('data-c15-open')) { if (st.sizes.evidence !== 'L' && st.expanded !== 'evidence') expand('evidence'); }
      else if (t.hasAttribute('data-c15-expand')) expand(a('expand'));
      else if (t.hasAttribute('data-c15-size')) { var p = a('size').split(':'); setSize(p[0], p[1]); }
      else if (t.hasAttribute('data-c15-x')) toTray(a('x'));
      else if (t.hasAttribute('data-c15-add')) addTile(a('add'));
      else if (t.hasAttribute('data-c15-peek')) peek(a('peek'));
      else if (t.hasAttribute('data-c15-tab')) { st.evTab = a('tab'); reflow(); }
      else if (t.hasAttribute('data-c15-focus')) { var f = a('focus'); st.skillFocus = st.skillFocus === f ? '' : f; reflow(); }
      else if (t.hasAttribute('data-c15-older')) { st.olderOpen = !st.olderOpen; reflow(); }
      else if (t.hasAttribute('data-c15-brief')) ctx.toast('Simulated. Editing the brief is not part of this demo, nothing was saved.');
      else if (t.hasAttribute('data-c15-grip')) { if (e.detail === 0) { var id = a('grip'); if (st.lift === id) { st.lift = null; say(LABEL[id] + ' dropped.'); } else { st.lift = id; st.liftFrom = st.order.slice(); say(LABEL[id] + ' lifted. Use the arrow keys to move it, Space to drop it, Escape to cancel.'); } reflow(); syncSoon(effList()); } }
    });
    ctx.onKey(function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      var tg = e.target, typing = tg && /input|textarea|select/i.test(tg.tagName), grip = tg && tg.closest ? tg.closest('[data-c15-grip]') : null;
      if (e.key === 'Escape') {
        if (st.lift) { st.order = st.liftFrom || st.order; st.lift = null; say('Move cancelled.'); reflow(); }
        else if (st.expanded) collapse();
        else if (st.edit) setEdit(false);
        return;
      }
      if (typing) return;
      if (st.lift && /^Arrow/.test(e.key)) { e.preventDefault(); liftMove(e.key); return; }
      if (grip) {
        var id = grip.getAttribute('data-c15-grip');
        if (/^[sml]$/i.test(e.key)) { e.preventDefault(); setSize(id, e.key.toUpperCase()); return; }
        if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); toTray(id); return; }
      }
      if (e.key === 'e' || e.key === 'E') { setEdit(!st.edit); }
      else if (/^[1-3]$/.test(e.key)) applyPreset(PRESETS[parseInt(e.key, 10) - 1]);
    });
    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { layout(); }); ro.observe(area); ctx.onDispose(function () { ro.disconnect(); }); }

    canvas.classList.add('c15-boot');
    ctx.subscribe(function (v) { render(v); });
    layout(); ctx.after(80, function () { canvas.classList.remove('c15-boot'); });
  }
});
