/* c10 Run Follower. Family 2, Pop-out workspaces.
   Rule: the run is a dark picture-in-picture card that follows you over every page except Run, where it docks into the page.
   Primary interaction: drag the card to a corner (ghost slots show, it snaps and remembers), hover or click to peek at the
   last five events, click the #41 chip to open the older run beside it, or float the tracker out as a real second window.
   Return: Dock back, the Run page, Esc folds the card, arrow keys on the focused card move it. */
RF.register({
  id: 'c10', n: 10, family: 'popout', popout: true, name: 'Run Follower',
  oneLine: 'The run is a draggable picture-in-picture card that follows you across pages and can float out as a real second window.',
  howItWorks: 'Every page keeps a dark run card floating over it: status lamp, step, ticking clock, seven-segment progress and the last recorded event. Drag it to any corner, hover to peek at the last five events, or float it out into its own browser window and read the diff on the page while it ticks beside you. The older run #41 rides along as a small chip that opens next to it.',
  tryThis: [
    'Drag the dark run card to another corner. Ghost slots appear, it snaps to the nearest one, and the page makes room.',
    'Hover the card (or click it) to peek at the last five events and the decision nudge, then press Esc to fold it.',
    'Click the #41 chip: its cause and partial diff open beside the card while run #42 stays in view.',
    'Click the float icon on the card (Float in its own window). The card shrinks to Focus and Dock back while a real window tracks the run.',
    'Open Evidence and read the diff while the clock keeps ticking in the card. Press 1 to 6 for pages, arrow keys on the focused card to move it.'
  ],
  bestFor: 'Reading evidence, files or skills while still watching the run.',
  tradeoff: 'The card always sits on top of a corner of whatever you are reading, and the real window only pays off with a second screen.',
  visual: 'Video-player overlay: a quiet blue-grey page with one dark green card, amber lamp and mono clock floating above it.',
  accent: '#f2b84b',
  modules: {
    chat: 'Round bubble at the bottom of the rail. Closed by default; opens a small simulated thread over the page.',
    model: 'Model chip in the header on every page, plus the Model page in the rail for the next-run picker.',
    skills: 'Applied skill chips in the header on every page (click for what each contributes), plus the Skills page.',
    project: 'Project page: the request, what done means, files touched, notes. Makes sense with chat closed.',
    run: 'The floating card on every page, a big version on the Run page, and an optional real window.',
    evidence: 'Evidence page in the rail: diff, checks, proof, review and before and after, with the card still visible.',
    decisions: 'A bar under the header on every page with the options one click away, plus the Decisions page for the queue.'
  },
  css: `
.rf-root { --rf-bg: #eef1f5; --rf-surface: #fff; --rf-wash: #f5f7fa; --rf-wash2: #e5e9ef; --rf-fg: #17212b; --rf-muted: #566472; --rf-line: #d3dae3;
  --rf-accent: #14201f; --rf-on-accent: #fff; --rf-focus: #14201f; --rf-live: #8f5e08; --rf-ok: #23724a; --rf-bad: #b0372a; --rf-warn: #8f5e08;
  --rf-font: "Avenir Next", "Segoe UI", Inter, "Helvetica Neue", system-ui, sans-serif; }
.c10-shell { position: absolute; inset: 0; display: flex; background: var(--rf-bg); font-family: var(--rf-font); }
[data-tone="live"] { --tone: #f2b84b; --done: #f2b84b; } [data-tone="stop"] { --tone: #ff9384; --done: #f2b84b; } [data-tone="ok"] { --tone: #7fd8a6; --done: #7fd8a6; }

/* rail */
.c10-rail { flex: none; width: 92px; display: flex; flex-direction: column; align-items: center; gap: 3px; padding: 14px 0 16px; background: #e1e6ee; border-right: 1px solid #cdd5df; }
.c10-brand { display: grid; justify-items: center; gap: 5px; margin-bottom: 14px; font-size: 12.5px; font-weight: 700; color: #14201f; }
.c10-nav { position: relative; width: 76px; padding: 9px 0 7px; border-radius: 12px; display: grid; justify-items: center; gap: 3px; font-size: 12.5px; font-weight: 600; color: #3f4c5a; text-align: center; }
.c10-nav:hover { background: rgba(255, 255, 255, .6); }
.c10-nav.on { background: #fff; color: var(--rf-fg); box-shadow: 0 1px 2px rgba(20, 32, 43, .14); }
.c10-nav.on::before { content: ""; position: absolute; left: -8px; top: 11px; bottom: 11px; width: 4px; border-radius: 0 4px 4px 0; background: #f2b84b; }
.c10-badge { position: absolute; top: 3px; right: 12px; min-width: 20px; height: 20px; padding: 0 5px; border-radius: 10px; background: #b0372a; color: #fff; font-size: 12px; font-weight: 700; display: grid; place-items: center; }
.c10-rlamp { position: absolute; top: 9px; right: 17px; width: 9px; height: 9px; border-radius: 50%; background: #f2b84b; box-shadow: 0 0 0 2px #fff; }
.c10-rlamp.t-stop { background: #d64b3b; } .c10-rlamp.t-ok { background: #2f9d68; }
.c10-bubble { margin-top: auto; width: 52px; height: 52px; border-radius: 50%; background: #14201f; color: #f2b84b; display: grid; place-items: center; box-shadow: 0 6px 16px rgba(12, 24, 22, .3); }
.c10-bubble:hover { transform: translateY(-1px); } .c10-bubble[aria-expanded="true"] { background: #f2b84b; color: #14201f; }

/* header and decision bar */
.c10-main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.c10-head { flex: none; height: 60px; display: flex; align-items: center; gap: 16px; padding: 0 20px; background: #fff; border-bottom: 1px solid var(--rf-line); }
.c10-proj { flex: none; display: grid; line-height: 1.2; } .c10-proj b { font-size: 16px; } .c10-proj span { font-size: 12.5px; color: var(--rf-muted); }
.c10-skills { margin-left: auto; display: flex; align-items: center; gap: 6px; min-width: 0; }
.c10-skl { font-size: 12.5px; color: var(--rf-muted); margin-right: 2px; white-space: nowrap; }
.c10-sk { background: var(--rf-wash); } .c10-sk .rf-skill-name { white-space: nowrap; }
.c10-link { font-size: 12.5px; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; padding: 2px 4px; white-space: nowrap; }
.c10-bar { flex: none; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; min-height: 58px; padding: 8px 20px; border-bottom: 1px solid; --bc: #b0372a; }
.c10-bar.now { background: #fbe7e3; border-color: #efc1ba; } .c10-bar.soon { background: #fff1cf; border-color: #ecd291; --bc: #c78a0c; } .c10-bar.done { background: #e0f2e8; border-color: #b3dcc3; --bc: #23724a; }
.c10-bar-tag { flex: none; display: grid; line-height: 1.2; padding-left: 12px; border-left: 4px solid var(--bc); }
.c10-bar-tag b { font-size: 13.5px; } .c10-bar-tag span { font-size: 12px; color: var(--rf-muted); }
.c10-bar-q { flex: 1 1 340px; min-width: 0; font-size: 14px; font-weight: 600; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c10-act { flex: none; display: flex; align-items: center; gap: 10px; } .c10-opts { display: flex; gap: 8px; }
.c10-opt { padding: 8px 14px; border-radius: 10px; border: 1.5px solid #14201f; background: #fff; font-weight: 600; font-size: 13px; white-space: nowrap; }
.c10-opt.rec { background: #14201f; color: #fff; } .c10-opt:hover { background: #f2b84b; color: #14201f; }
.c10-bar-hint { flex: none; font-size: 12.5px; color: var(--rf-muted); } .c10-undo { font-weight: 600; font-size: 13px; text-decoration: underline; text-underline-offset: 3px; }

/* stage and pages */
.c10-stage { position: relative; flex: 1; min-height: 0; overflow: hidden; }
.c10-page { position: absolute; inset: 0; overflow: auto; padding: 26px 30px 44px; outline: none; transition: padding .3s ease; }
@container rf (min-width: 1251px) {
  .c10-stage[data-pip="1"][data-side="r"] .c10-page { padding-right: 368px; }
  .c10-stage[data-pip="1"][data-side="l"] .c10-page { padding-left: 368px; }
}
.c10-page h2 { font-size: 25px; font-weight: 700; letter-spacing: -.01em; line-height: 1.2; }
.c10-page h3 { font-size: 15px; font-weight: 700; margin-bottom: 8px; display: flex; align-items: baseline; gap: 10px; }
.c10-h3n { font-size: 12.5px; font-weight: 500; color: var(--rf-muted); }
.c10-sub { color: var(--rf-muted); font-size: 13.5px; margin-top: 3px; }
.c10-sec { margin-top: 26px; } .c10-cols > div > .c10-sec:first-child { margin-top: 0; }
.c10-k { font-size: 12.5px; font-weight: 600; color: var(--rf-muted); margin-bottom: 6px; }
.c10-pj-top { display: flex; align-items: flex-end; justify-content: space-between; flex-wrap: wrap; gap: 12px 20px; }
.c10-chips { display: flex; gap: 8px; flex-wrap: wrap; } .c10-pill { padding: 3px 11px; border-radius: 999px; background: #fff; border: 1px solid var(--rf-line); font-size: 12.5px; }
.c10-sheet { margin-top: 18px; padding: 22px 26px 20px; background: #fff; border-radius: 6px 18px 18px 6px; border-left: 5px solid #f2b84b; }
.c10-lead { font-size: 19px; line-height: 1.4; font-weight: 600; max-width: 52ch; margin-bottom: 10px; }
.c10-cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0 38px; margin-top: 26px; }
.c10-done li { display: grid; grid-template-columns: 22px 1fr; gap: 9px; padding: 6px 0; font-size: 14px; align-items: start; }
.c10-mark { display: inline-grid; place-items: center; width: 20px; height: 20px; margin-top: 1px; border-radius: 50%; border: 1.5px dashed #8d99a6; color: #8d99a6; flex: none; }
.c10-mark.m-ok { border: 0; background: #23724a; color: #fff; } .c10-mark.m-half { border: 1.5px solid #c78a0c; background: #fff4d6; color: #8f5e08; }
.c10-mark.m-stop { border: 0; background: #b0372a; color: #fff; } .c10-mark.m-warn { border: 0; background: #c78a0c; color: #fff; }
.c10-bul li { position: relative; padding: 4px 0 4px 16px; font-size: 14px; } .c10-bul li::before { content: ""; position: absolute; left: 2px; top: 13px; width: 6px; height: 6px; border-radius: 2px; background: #8d99a6; }
.c10-files li { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; gap: 4px 12px; padding: 7px 0; border-bottom: 1px solid var(--rf-line); font-size: 13px; align-items: center; }
.c10-files code { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; } .c10-files .st { font-size: 12.5px; color: var(--rf-muted); }
.c10-files .ds { font-family: var(--rf-mono); font-size: 12.5px; } .c10-files .ds b { font-weight: 600; } .c10-files .ds .a { color: var(--rf-ok); } .c10-files .ds .d { color: var(--rf-bad); }
.c10-note { display: grid; grid-template-columns: 104px 1fr; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--rf-line); font-size: 13.5px; }
.c10-note small { display: block; color: var(--rf-muted); font-size: 12.5px; margin-top: 1px; }
.c10-kind { align-self: start; text-align: center; font-size: 12px; font-weight: 700; padding: 2px 6px; border-radius: 5px; background: #ececf0; color: #444; }
.k-fact { background: #dcefe3; color: #1d5a37; } .k-hypothesis { background: #fff1cc; color: #5e4300; border: 1px dashed #c78a0c; } .k-rejected { background: #f6dcd7; color: #7a2218; } .k-preference { background: #e3e9f6; color: #27406b; }

/* the floating card */
.c10-ghosts { position: absolute; inset: 0; pointer-events: none; z-index: 5; }
.c10-ghost { position: absolute; width: 320px; height: 180px; border-radius: 18px; border: 2px dashed rgba(143, 94, 8, .5); background: rgba(242, 184, 75, .1); opacity: 0; transition: opacity .18s, background .18s; }
.c10-stage.is-dragging .c10-ghost { opacity: 1; } .c10-stage.is-dragging .c10-ghost.hot { background: rgba(242, 184, 75, .32); border-style: solid; border-color: #c78a0c; }
.c10-card { position: absolute; z-index: 20; width: 320px; display: flex; flex-direction: column; gap: 7px; padding: 13px 15px 12px; border-radius: 18px; overflow: hidden; background: #14201f; color: #f4f7f6;
  box-shadow: 0 18px 40px rgba(12, 24, 22, .34), 0 2px 6px rgba(12, 24, 22, .3), inset 0 0 0 1px rgba(255, 255, 255, .07); cursor: grab; touch-action: none; user-select: none; outline-offset: 3px;
  transition: left .36s cubic-bezier(.2, .9, .25, 1), top .36s cubic-bezier(.2, .9, .25, 1), height .3s cubic-bezier(.2, .9, .25, 1), opacity .24s, transform .24s, visibility 0s; }
.c10-card:focus-visible, .c10-card :focus-visible { outline-color: #f2b84b; }
.c10-card.is-dragging { transition: height .3s, opacity .2s; cursor: grabbing; box-shadow: 0 28px 56px rgba(12, 24, 22, .42), 0 3px 8px rgba(12, 24, 22, .3), inset 0 0 0 1px rgba(242, 184, 75, .5); }
.c10-card.is-docked, .c10-chip.is-docked { opacity: 0; transform: translateY(10px) scale(.96); visibility: hidden; pointer-events: none; transition: opacity .2s, transform .2s, visibility 0s .2s; }
.c10-boot .c10-card, .c10-boot .c10-chip { transition: none !important; }
.c10-ch, .c10-cs, .c10-cr, .c10-cl, .c10-fp, .c10-cf { flex: none; } /* rows never squeeze; the card height follows them */
.c10-ch { display: flex; align-items: flex-start; gap: 8px; min-height: 28px; } .c10-ch b { font-size: 13.5px; white-space: nowrap; } .c10-pst { font-size: 12.5px; font-weight: 700; color: var(--tone); white-space: nowrap; }
.c10-id { flex: 1 1 0; min-width: 0; display: flex; align-items: flex-start; gap: 8px; } .c10-idt { flex: 1; min-width: 0; display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 8px; padding-top: 5px; line-height: 18px; }
.c10-id > .c10-lamp { margin-top: 9px; } .c10-id > .c10-grip { margin-top: 6px; }
.c10-cb { flex: none; display: flex; gap: 4px; } .c10-grip { display: inline-flex; margin: 0 -3px 0 -5px; color: #8fa39e; }
.c10-ib { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: rgba(255, 255, 255, .09); color: #dfe9e6; } .c10-ib:hover { background: rgba(255, 255, 255, .2); color: #fff; }
.c10-lamp { flex: none; width: 10px; height: 10px; border-radius: 50%; background: var(--tone, #f2b84b); box-shadow: 0 0 0 3px rgba(255, 255, 255, .08); }
.c10-lamp.t-live { --tone: #f2b84b; animation: c10-lamp 1.8s ease-in-out infinite; } .c10-lamp.t-stop { --tone: #ff9384; } .c10-lamp.t-ok { --tone: #7fd8a6; }
@keyframes c10-lamp { 50% { box-shadow: 0 0 0 6px rgba(242, 184, 75, .1); } } @keyframes c10-blink { 50% { opacity: .45; } }
.c10-cs { font-size: 14.5px; font-weight: 650; line-height: 1.25; }
.c10-cr { display: flex; align-items: center; gap: 14px; }
.c10-clk { display: flex; align-items: baseline; gap: 6px; flex: none; } .c10-clk small { font-size: 12px; color: #9fb2ae; }
.c10-time { font: 700 22px/1 var(--rf-mono); color: var(--tone); letter-spacing: .01em; font-variant-numeric: tabular-nums; }
.c10-segs { display: flex; gap: 3px; flex: 1; min-width: 0; align-self: center; } .c10-segs i { flex: 1; height: 8px; border-radius: 3px; background: rgba(255, 255, 255, .17); }
.c10-segs i.s-done { background: var(--done, #f2b84b); } .c10-segs i.s-current { background: #fff; animation: c10-blink 1.6s ease-in-out infinite; } .c10-segs i.s-stopped { background: #ff8f80; }
.c10-segs i.s-notreached { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .24); }
.c10-cl { font-size: 12.5px; line-height: 1.4; color: #e3ebe9; display: grid; } .c10-cl em { font-style: normal; font-size: 12px; color: #9fb2ae; }
.c10-cl span { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c10-card[data-open="1"] .c10-cl { display: none; }
.c10-more { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 8px; opacity: 0; visibility: hidden; transition: opacity .2s, visibility 0s .2s; }
.c10-card[data-open="1"] .c10-more { opacity: 1; visibility: visible; transition: opacity .26s .08s, visibility 0s; }
.c10-mh { font-size: 12px; font-weight: 600; color: #9fb2ae; }
.c10-evl { display: grid; gap: 7px; } .c10-evl li { display: grid; grid-template-columns: 46px minmax(0, 1fr); gap: 8px; font-size: 12.5px; line-height: 1.35; } .c10-evl li span { overflow-wrap: anywhere; }
.c10-evl time { font-family: var(--rf-mono); font-size: 12px; color: #9fb2ae; padding-top: 1px; }
.c10-more .c10-evl { flex: 1; min-height: 0; overflow: auto; align-content: start; padding-right: 4px; } .c10-more .c10-evl li span { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c10-evrow { display: flex; align-items: center; gap: 8px; width: 100%; padding: 8px 10px; border-radius: 10px; background: rgba(255, 255, 255, .07); font-size: 12.5px; line-height: 1.35; } .c10-evrow:hover { background: rgba(255, 255, 255, .14); }
.c10-evrow span { flex: 1; } .c10-evrow svg { color: var(--tone); }
.c10-nudge { display: grid; gap: 2px; padding: 8px 10px; border-radius: 10px; background: rgba(242, 184, 75, .16); font-size: 12.5px; line-height: 1.35; position: relative; padding-right: 86px; }
.c10-nudge.done { background: rgba(127, 216, 166, .16); } .c10-nudge b { color: #f2b84b; font-size: 12px; } .c10-nudge.done b { color: #7fd8a6; }
.c10-nudge span { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c10-nb { position: absolute; right: 8px; top: 50%; transform: translateY(-50%); padding: 5px 11px; border-radius: 8px; background: #f2b84b; color: #14201f; font-weight: 700; font-size: 12.5px; }
.c10-cf { display: flex; align-items: center; gap: 8px; } .c10-fb { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 7px 8px; border-radius: 9px; font-size: 12.5px; font-weight: 600; background: rgba(255, 255, 255, .1); white-space: nowrap; }
.c10-fb:hover { background: rgba(255, 255, 255, .2); } .c10-fb.amb { background: #f2b84b; color: #14201f; } .c10-fb.amb:hover { background: #ffc95f; }
.c10-hint { font-size: 12px; color: #8ea39e; }
.c10-fp { font-size: 12.5px; color: #c9d6d2; line-height: 1.4; } .c10-fclk { flex: none; padding-top: 5px; font: 700 15px/18px var(--rf-mono); color: var(--tone); }
.c10-card.is-floating { cursor: default; }

/* the older run chip */
.c10-chip { position: absolute; z-index: 18; width: 320px; display: flex; flex-direction: column; border-radius: 14px; overflow: hidden; background: #2b3837; color: #e8eeec;
  box-shadow: 0 10px 24px rgba(12, 24, 22, .26), inset 0 0 0 1px rgba(255, 255, 255, .09);
  transition: left .36s cubic-bezier(.2, .9, .25, 1), top .36s cubic-bezier(.2, .9, .25, 1), height .3s cubic-bezier(.2, .9, .25, 1), opacity .24s, transform .24s, visibility 0s; }
.c10-stage.is-dragging .c10-chip { transition: left .14s, top .14s, height .3s; }
.c10-chip :focus-visible { outline-color: #f2b84b; }
.c10-kh { flex: none; display: flex; align-items: center; gap: 9px; width: 100%; height: 48px; padding: 0 14px; font-size: 13px; } .c10-kh:hover { background: rgba(255, 255, 255, .06); }
.c10-kh small { margin-left: auto; font-size: 12px; color: #a9bbb7; } .c10-kh b { font-size: 13.5px; }
.c10-kb { flex: 1; min-height: 0; overflow: auto; padding: 2px 14px 14px; display: grid; gap: 9px; align-content: start; font-size: 12.5px; line-height: 1.4; opacity: 0; visibility: hidden; transition: opacity .2s, visibility 0s .2s; }
.c10-chip.is-open .c10-kb { opacity: 1; visibility: visible; transition: opacity .26s .08s, visibility 0s; }
.c10-kb .t { font-size: 13.5px; font-weight: 700; } .c10-kb p { margin: 0; } .c10-kb .c10-kf { margin: -2px 0 1px; } .c10-kb em { font-style: normal; font-weight: 700; color: #a9bbb7; margin-right: 4px; } .c10-kb code { color: #f6d58b; }
.c10-kf { display: flex; align-items: center; gap: 10px; margin-top: 2px; } .c10-kf .c10-fb { flex: none; padding: 7px 12px; } .c10-kf span { font-size: 12px; color: #a9bbb7; }
.c10-kb .c10-segs i.s-notreached { box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .22); }

/* chat */
.c10-chat { position: absolute; z-index: 30; left: 102px; bottom: 16px; width: 348px; height: 408px; display: flex; flex-direction: column; border-radius: 16px; background: #fff; border: 1px solid var(--rf-line);
  box-shadow: 0 18px 44px rgba(20, 32, 43, .28); padding: 12px 14px 14px; gap: 10px; opacity: 0; visibility: hidden; transform: translateY(8px); transition: opacity .2s, transform .2s, visibility 0s .2s; }
.c10-chat[data-open="1"] { opacity: 1; visibility: visible; transform: none; transition: opacity .2s, transform .2s, visibility 0s; }
.c10-chat-h { display: flex; align-items: baseline; gap: 10px; } .c10-chat-h b { font-size: 14.5px; } .c10-chat-h span { font-size: 12.5px; color: var(--rf-muted); flex: 1; }
.c10-chat-x { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 7px; align-self: center; } .c10-chat-x:hover { background: var(--rf-wash2); }
.c10-chat-t { flex: 1; min-height: 0; overflow: auto; padding-right: 4px; }

/* run page */
.c10-run { display: grid; grid-template-columns: 440px minmax(0, 1fr) minmax(0, 1fr); gap: 26px; align-items: start; }
.c10-run-a { display: grid; gap: 22px; } .c10-run-b { display: grid; gap: 22px; }
.c10-hero { display: grid; gap: 11px; padding: 22px 24px 22px; border-radius: 22px; background: #14201f; color: #f4f7f6; box-shadow: 0 18px 40px rgba(12, 24, 22, .26); }
.c10-hero :focus-visible { outline-color: #f2b84b; }
.c10-hero h2 { font-size: 20px; line-height: 1.25; color: #fff; } .c10-hero-h { display: flex; align-items: center; gap: 9px; font-size: 14px; }
.c10-hero .c10-time { font-size: 62px; letter-spacing: -.01em; } .c10-hero .c10-clk { align-items: baseline; gap: 10px; } .c10-hero .c10-clk small { font-size: 13px; }
.c10-hero-step { font-size: 17px; font-weight: 650; } .c10-hero-last { font-size: 13.5px; line-height: 1.45; color: #dbe6e3; } .c10-hero-last em { display: block; font-style: normal; font-size: 12.5px; color: #9fb2ae; }
.c10-track { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; margin: 6px 0 2px; } .c10-track li { display: grid; gap: 6px; font-size: 12px; color: #9fb2ae; text-align: center; }
.c10-track i { display: block; height: 10px; border-radius: 4px; background: rgba(255, 255, 255, .17); } .c10-track li.s-done i { background: var(--done); } .c10-track li.s-current i { background: #fff; animation: c10-blink 1.6s ease-in-out infinite; }
.c10-track li.s-stopped i { background: #ff8f80; } .c10-track li.s-notreached i { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .24); } .c10-track li.s-current, .c10-track li.s-stopped { color: #fff; font-weight: 700; }
.c10-hero-act { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 4px; }
.c10-go { padding: 9px 16px; border-radius: 10px; background: #f2b84b; color: #14201f; font-weight: 700; font-size: 13.5px; } .c10-go:hover { background: #ffc95f; }
.c10-ghostb { display: inline-flex; align-items: center; gap: 7px; padding: 9px 12px; border-radius: 10px; background: rgba(255, 255, 255, .1); color: #fff; font-weight: 600; font-size: 13.5px; } .c10-ghostb:hover { background: rgba(255, 255, 255, .2); }
.c10-old { padding: 16px 18px; border-radius: 16px; border: 1.5px dashed #9aa6b3; background: rgba(255, 255, 255, .55); display: grid; gap: 8px; font-size: 13.5px; }
.c10-old .c10-segs i { background: #d3dae3; } .c10-old .c10-segs i.s-done { background: #8d99a6; } .c10-old .c10-segs i.s-stopped { background: #b0372a; } .c10-old .c10-segs i.s-notreached { background: transparent; box-shadow: inset 0 0 0 1.5px #c3ccd6; }
.c10-old h3 { margin: 0; } .c10-old dt { font-size: 12.5px; color: var(--rf-muted); } .c10-old dd { margin: 0 0 6px; }
.c10-lite { padding: 7px 13px; border-radius: 9px; border: 1.5px solid #14201f; font-weight: 600; font-size: 13px; justify-self: start; } .c10-lite:hover { background: #14201f; color: #fff; }
.c10-panel { padding: 16px 18px 14px; border-radius: 16px; background: #fff; }
.c10-panel .c10-evl { gap: 9px; max-height: 470px; overflow: auto; padding-bottom: 6px; } .c10-panel .c10-evl li { grid-template-columns: 50px minmax(0, 1fr); font-size: 13px; } .c10-panel .c10-evl time { color: var(--rf-muted); }
.c10-panel .rf-steps li { padding: 5px 0; font-size: 13.5px; }
.c10-run-c { display: grid; gap: 22px; }

/* evidence */
.c10-page[data-page="evidence"] { overflow: hidden; }
.c10-ev { display: grid; grid-template-columns: 290px minmax(0, 1fr); grid-template-rows: minmax(0, 1fr); gap: 26px; height: 100%; }
.c10-ev aside { min-height: 0; overflow: auto; align-self: start; max-height: 100%; }
.c10-verdict { padding: 10px 13px; border-radius: 10px; font-size: 13.5px; font-weight: 600; line-height: 1.4; background: #fff1cf; border-left: 4px solid #c78a0c; } .c10-verdict.t-stop { background: #fbe7e3; border-color: #b0372a; } .c10-verdict.t-ok { background: #e0f2e8; border-color: #23724a; }
.c10-evtabs { display: grid; gap: 4px; margin-top: 14px; }
.c10-evtab { display: grid; grid-template-columns: 22px 1fr; gap: 3px 10px; align-items: start; padding: 10px 12px; border-radius: 12px; text-align: left; } .c10-evtab:hover { background: rgba(255, 255, 255, .7); }
.c10-evtab[aria-selected="true"] { background: #fff; box-shadow: 0 1px 3px rgba(20, 32, 43, .14); } .c10-evtab b { font-size: 14px; } .c10-evtab span.s { grid-column: 2; font-size: 12.5px; color: var(--rf-muted); line-height: 1.35; }
.c10-evpane { background: #fff; border-radius: 18px; padding: 20px 22px 22px; min-width: 0; min-height: 0; overflow: auto; max-width: 780px; align-self: start; max-height: 100%; } .c10-evpane h3 { font-size: 17px; }
.c10-evpane p { font-size: 14px; line-height: 1.5; margin-bottom: 8px; } .c10-evpane .muted { color: var(--rf-muted); font-size: 13px; }
.c10-evpane .rf-dl code { white-space: pre-wrap; overflow: visible; overflow-wrap: anywhere; } /* the kernel clips long diff lines silently; wrap them so the real line can be read */
.c10-ba { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 10px; } .c10-ba > div { padding: 14px 16px; border-radius: 12px; border: 1px solid var(--rf-line); font-size: 13.5px; line-height: 1.5; }
.c10-ba .bad { background: #fdf1ef; border-color: #e3a59d; } .c10-ba .good { background: #eef8f1; border-color: #9fd2b1; } .c10-ba b { display: block; margin-bottom: 4px; font-size: 14px; }
.c10-pf { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin: 10px 0 14px; } .c10-pf > div { padding: 12px 14px; border-radius: 12px; background: var(--rf-wash); font-size: 13.5px; } .c10-pf b { display: block; font-size: 12.5px; color: var(--rf-muted); margin-bottom: 3px; }

/* decisions, skills, model */
.c10-dec { max-width: 900px; } .c10-dprime { margin-top: 16px; padding: 22px 26px; border-radius: 6px 18px 18px 6px; background: #fff; border-left: 5px solid #b0372a; }
.c10-dprime.soon { border-color: #c78a0c; } .c10-dprime.done { border-color: #23724a; }
.c10-dq { font-size: 21px; line-height: 1.3; font-weight: 700; max-width: 40ch; margin: 6px 0 8px; } .c10-dprime .rf-checklist { margin: 12px 0 4px; }
.c10-orows { display: grid; gap: 8px; margin-top: 14px; }
.c10-ob { display: grid; grid-template-columns: minmax(150px, 220px) 1fr; gap: 2px 18px; padding: 11px 14px; border-radius: 12px; border: 1.5px solid var(--rf-line); background: #fff; text-align: left; align-items: start; }
.c10-ob:hover { border-color: #14201f; background: var(--rf-wash); } .c10-ob.is-rec { border-color: #14201f; } .c10-ob.is-chosen { background: #14201f; color: #fff; border-color: #14201f; }
.c10-ob .l { font-weight: 700; font-size: 14px; } .c10-ob .l em { display: block; font-style: normal; font-weight: 600; font-size: 12px; color: #8f5e08; } .c10-ob.is-chosen .l em { color: #f2b84b; }
.c10-ob .h { font-size: 13.5px; } .c10-ob .w { grid-column: 2; font-size: 12.5px; color: var(--rf-muted); } .c10-ob.is-chosen .w { color: #cdd9d6; }
.c10-ans { margin-top: 10px; font-size: 13px; color: var(--rf-muted); }
.c10-tag { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #fff; background: #b0372a; } .c10-tag.soon { background: #8f5e08; } .c10-tag.later { background: #566472; } .c10-tag.done { background: #23724a; }
.c10-q { display: grid; gap: 6px; padding: 14px 0; border-bottom: 1px solid var(--rf-line); font-size: 14px; } .c10-q b { font-size: 14.5px; } .c10-q .row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.c10-sk-list li { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; gap: 14px; padding: 14px 0; border-bottom: 1px solid var(--rf-line); align-items: start; }
.c10-sk-list .big { width: 38px; height: 38px; font-size: 14px; } .c10-sk-list li.off .rf-skill-mono { background: transparent; color: var(--rf-muted); box-shadow: inset 0 0 0 1.5px #aab4bf; }
.c10-skt { font-weight: 700; font-size: 15px; text-decoration: underline; text-decoration-color: #aab4bf; text-underline-offset: 4px; } .c10-skt:hover { text-decoration-color: #14201f; }
.c10-sk-list p { font-size: 13.5px; margin-top: 2px; } .c10-sk-list .m { color: var(--rf-muted); } .c10-sk-side { display: grid; gap: 6px; justify-items: end; text-align: right; font-size: 12.5px; color: var(--rf-muted); }
.c10-qn { display: inline-flex; align-items: center; gap: 2px; } .c10-qn.on { color: #1d5a37; font-weight: 600; }
.c10-pbtn { padding: 6px 12px; border-radius: 9px; border: 1.5px solid #14201f; font-weight: 600; font-size: 12.5px; white-space: nowrap; } .c10-pbtn:hover { background: #14201f; color: #fff; } .c10-pbtn.on { background: #14201f; color: #fff; }
.c10-mrow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 14px; padding: 14px 0; border-bottom: 1px solid var(--rf-line); align-items: start; } .c10-mrow p { font-size: 13.5px; margin-top: 3px; } .c10-mrow .m { color: var(--rf-muted); font-size: 12.5px; }
.c10-roles { display: inline-flex; gap: 6px; margin-left: 8px; vertical-align: 1px; } .c10-roles em { font-style: normal; font-size: 12px; font-weight: 600; padding: 1px 8px; border-radius: 999px; background: #14201f; color: #fff; } .c10-roles em.r { background: #fff1cf; color: #5e4300; border: 1px solid #ecd291; }
.c10-narrow { max-width: 880px; }

/* the window (real second window and the in-app fallback) */
.c10-win { --rf-fg: #f4f7f6; --rf-muted: #9fb2ae; --rf-line: rgba(255, 255, 255, .16); --rf-live: #f2b84b; --rf-ok: #7fd8a6; --rf-bad: #ff9384; position: absolute; inset: 0; display: flex; flex-direction: column; background: #14201f; color: #f4f7f6; font-family: var(--rf-font); }
.c10-win :focus-visible { outline-color: #f2b84b; }
.c10-wtop { flex: none; display: grid; gap: 5px; padding: 10px 16px 10px; border-bottom: 1px solid rgba(255, 255, 255, .1); }
.c10-wtop .h { display: flex; align-items: center; gap: 9px; font-size: 14px; } .c10-wtop .h .rf-status { margin-left: auto; font-size: 13px; } .c10-wtop .t { font-size: 13px; color: #c9d6d2; }
.c10-wlive { font-size: 12px; color: #9fb2ae; } .c10-wtop .c10-time { font-size: 34px; } .c10-wtop .c10-clk { align-items: baseline; gap: 8px; }
.c10-wscroll { flex: 1; min-height: 0; overflow: auto; padding: 10px 16px 12px; display: grid; gap: 12px; align-content: start; }
.c10-wscroll h4 { font-size: 12.5px; font-weight: 700; color: #9fb2ae; margin-bottom: 6px; }
.c10-wsteps li { display: grid; grid-template-columns: 20px 1fr; gap: 9px; align-items: center; padding: 2px 0; font-size: 13px; color: #9fb2ae; } .c10-wsteps i { width: 10px; height: 10px; border-radius: 3px; background: rgba(255, 255, 255, .18); justify-self: center; }
.c10-wsteps li.s-done { color: #e3ebe9; } .c10-wsteps li.s-done i { background: var(--done); } .c10-wsteps li.s-current { color: #fff; font-weight: 700; } .c10-wsteps li.s-current i { background: #fff; }
.c10-wsteps li.s-stopped { color: #fff; font-weight: 700; } .c10-wsteps li.s-stopped i { background: #ff8f80; } .c10-wsteps li.s-notreached i { background: transparent; box-shadow: inset 0 0 0 1.5px rgba(255, 255, 255, .26); } .c10-wsteps small { grid-column: 2; font-size: 12px; font-weight: 400; color: #9fb2ae; }
.c10-win .c10-evl { gap: 8px; } .c10-wev p { font-size: 13px; line-height: 1.45; color: #dbe6e3; margin-bottom: 4px; }
.c10-wfoot { flex: none; padding: 10px 16px 12px; border-top: 1px solid rgba(255, 255, 255, .1); background: rgba(242, 184, 75, .1); display: grid; gap: 7px; } .c10-wfoot.done { background: rgba(127, 216, 166, .12); }
.c10-wfoot b { font-size: 12px; color: #f2b84b; } .c10-wfoot.done b { color: #7fd8a6; } .c10-wfoot p { font-size: 13px; line-height: 1.35; } .c10-wfoot p b { margin-right: 6px; }
.c10-wopts { display: flex; flex-wrap: wrap; gap: 6px; } .c10-wopts .c10-opt { padding: 5px 10px; font-size: 12.5px; border-color: #f2b84b; background: transparent; color: #fff; } .c10-wopts .c10-opt.rec { background: #f2b84b; color: #14201f; } .c10-wopts .c10-opt:hover { background: #ffc95f; color: #14201f; }
.c10-wfoot .c10-undo { justify-self: start; color: #fff; font-size: 12.5px; }
/* the labelled in-app fallback window: keep its bar on one tidy row */
.rf-float-bar b, .rf-float-btn { white-space: nowrap; } .rf-float-tag { font-size: 12px; line-height: 1.25; }

/* narrow desktop */
@container rf (max-width: 1380px) { .c10-sk:nth-of-type(n+4) .rf-skill-name { display: none; } .c10-sk:nth-of-type(n+4) { padding-right: 4px; } }
@container rf (max-width: 1250px) { .c10-sk:nth-of-type(n+3) .rf-skill-name { display: none; } .c10-sk:nth-of-type(n+3) { padding-right: 4px; } }
@container rf (max-width: 1000px) { .c10-sk .rf-skill-name { display: none; } .c10-sk { padding-right: 4px; } }
@container rf (max-width: 1250px) {
  .c10-stage[data-pip="1"][data-v="b"] .c10-page:not([data-page="evidence"]) { padding-bottom: 260px; }
  .c10-stage[data-pip="1"][data-v="b"][data-side="r"] .c10-evpane, .c10-stage[data-pip="1"][data-v="b"][data-side="l"] .c10-ev aside { padding-bottom: 260px; }
  .c10-run { grid-template-columns: 420px minmax(0, 1fr); } .c10-run-c { grid-column: 2; } .c10-run-b { grid-column: 2; }
  .c10-page { padding: 22px 24px 44px; } .c10-cols { gap: 0 26px; } .c10-ev { grid-template-columns: 250px minmax(0, 1fr); gap: 20px; } .c10-ba, .c10-pf { grid-template-columns: 1fr; }
  .c10-bar { padding: 8px 16px; gap: 8px 12px; } .c10-opt { padding: 7px 10px; font-size: 12.5px; } .c10-opts { gap: 6px; } .c10-bar-q { font-size: 13.5px; flex-basis: 260px; } .c10-head { padding: 0 16px; gap: 12px; } .c10-cols { grid-template-columns: 1fr; } .c10-cols > div + div { margin-top: 26px; }
}
@media (prefers-reduced-motion: reduce) { .c10-card, .c10-chip, .c10-page, .c10-chat { transition: none !important; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon, clamp = RF.clamp;
    var M = 16, GAP = 8, CW = 320, CH = 180, CHMIN = 120, CEH = 500, CEH2 = 440, KH = 48, KEH = 300, FH = 116;
    var PAGES = [
      { id: 'run', label: 'Run', ic: 'play' }, { id: 'project', label: 'Project', ic: 'project' }, { id: 'evidence', label: 'Evidence', ic: 'evidence' },
      { id: 'decisions', label: 'Decisions', ic: 'decision' }, { id: 'skills', label: 'Skills', ic: 'skill' }, { id: 'model', label: 'Model', ic: 'model' }
    ];
    var page = 'project', corner = 'br', pinned = !!ctx.static, peek = false, chipOpen = !!ctx.static, chatOpen = false, evTab = 'diff'; /* thumbnails and contact sheets start with the card and the #41 chip open, so the idea is visible at small size */
    var placed = false, floating = null, dragging = false, dragXY = null, hot = 'br', hoverT = 0, leaveT = 0, lastMsgs = -1, lastScen = null, natH = 0;

    root.innerHTML = '<div class="c10-shell"><nav class="c10-rail" aria-label="Pages"></nav><div class="c10-main"><header class="c10-head"></header><div class="c10-bar" data-rf="decision"></div>' +
      '<div class="c10-stage"><div class="c10-page" tabindex="-1"></div><div class="c10-ghosts" aria-hidden="true">' + ['tl', 'tr', 'bl', 'br'].map(function (c) { return '<div class="c10-ghost" data-c="' + c + '"></div>'; }).join('') + '</div>' +
      '<div class="c10-chip"></div><div class="c10-card" tabindex="0" role="group" aria-label="Run follower card. Arrow keys move it to another corner. Enter expands it."></div></div></div>' +
      '<section class="c10-chat" data-open="0" role="dialog" aria-label="Chat with RockFlow"><div class="c10-chat-h"><b>Chat</b><span>Replies are simulated</span><button type="button" class="c10-chat-x" data-c10-chatx aria-label="Close chat">' + icon('x', 14) + '</button></div><div class="c10-chat-t"></div>' + ui.chatForm('Ask about this run') + '</section></div>';
    var $ = function (s) { return root.querySelector(s); };
    var rail = $('.c10-rail'), head = $('.c10-head'), bar = $('.c10-bar'), stage = $('.c10-stage'), pageEl = $('.c10-page'), card = $('.c10-card'), chip = $('.c10-chip'), chat = $('.c10-chat'), chatT = $('.c10-chat-t');

    /* ---------- small helpers ---------- */
    function stepText(v) { var r = v.run; return (v.scenario === 'interrupted' ? 'Stopped at step ' + r.stepNo + ' of 7' : 'Step ' + r.stepNo + ' of 7') + ' · ' + r.step.short; }
    function cap(v) { return { running: 'elapsed', interrupted: 'stopped', ready: 'total' }[v.scenario]; }
    function lastEv(v) { var e = v.run.events; return e[e.length - 1]; }
    function segsOf(steps, label) {
      return '<span class="c10-segs" role="img" aria-label="' + esc(label) + '">' + steps.map(function (s) { return '<i class="s-' + s.state + '" title="Step ' + s.n + ', ' + esc(s.short) + '"></i>'; }).join('') + '</span>';
    }
    function segs(v) { return segsOf(v.steps, v.steps.filter(function (s) { return s.state === 'done'; }).length + ' of 7 steps done. ' + stepText(v)); }
    function mark(st) { return '<span class="c10-mark m-' + st + '">' + ({ ok: icon('check', 13), half: icon('minus', 12), stop: icon('x', 12), warn: icon('alert', 12) }[st] || '') + '</span>'; }
    function evList(v, n) {
      return '<ul class="c10-evl">' + v.run.events.slice(n ? -n : 0).reverse().map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('') + '</ul>';
    }
    function lc(t) { t = String(t || ''); return t.charAt(0).toLowerCase() + t.slice(1); }
    function dTag(d) { return d.answered ? 'Answered' : (d.priority === 'now' ? 'Needs you now' : 'Needs you soon'); }
    function focusKey(el) {
      if (!el || !el.getAttribute) return null;
      var keys = ['data-c10-go', 'data-c10-tab', 'data-c10-toggle', 'data-c10-chip', 'data-c10-popout', 'data-c10-focus', 'data-c10-dock', 'data-c10-chat', 'data-act', 'data-skill', 'data-decision', 'data-option', 'data-model'], sel = el.tagName.toLowerCase(), any = false;
      keys.forEach(function (k) { if (el.hasAttribute(k)) { sel += '[' + k + '="' + String(el.getAttribute(k)).replace(/"/g, '\\"') + '"]'; any = true; } });
      return any ? sel : null;
    }

    function keepFocus(fn) {
      var ae = root.getRootNode().activeElement, fk = ae && root.contains(ae) && ae !== card ? focusKey(ae) : null;
      fn();
      if (fk && !ctx.static) { var cur = root.getRootNode().activeElement, t = root.querySelector(fk); if (t && (!cur || cur === root.parentNode)) t.focus({ preventScroll: true }); }
    }

    /* ---------- rail, header, decision bar ---------- */
    function railHtml(v) {
      return '<div class="c10-brand" aria-hidden="true"><svg width="34" height="34" viewBox="0 0 34 34"><rect x="2" y="2" width="30" height="30" rx="10" fill="#14201f"/><path d="M9 20l5-8 5 4 6-7" fill="none" stroke="#f2b84b" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="25" cy="9" r="2.4" fill="#f2b84b"/></svg>RockFlow</div>' +
        PAGES.map(function (p, i) {
          var extra = p.id === 'decisions' && v.pendingCount ? '<span class="c10-badge" aria-label="' + v.pendingCount + ' waiting">' + v.pendingCount + '</span>' : (p.id === 'run' ? '<span class="c10-rlamp t-' + v.tone + '"></span>' : '');
          return '<button type="button" class="c10-nav' + (page === p.id ? ' on' : '') + '" data-c10-go="' + p.id + '"' + (p.id === 'evidence' ? ' data-rf-open="evidence"' : '') + (page === p.id ? ' aria-current="page"' : '') + ' title="' + p.label + ' (press ' + (i + 1) + ')">' + icon(p.ic, 22) + '<span>' + p.label + '</span>' + extra + '</button>';
        }).join('') +
        '<button type="button" class="c10-bubble" data-c10-chat aria-expanded="' + chatOpen + '" aria-label="Chat with RockFlow" title="Chat (simulated)">' + icon('chat', 24) + '</button>';
    }
    function headHtml(v) {
      var avail = v.skills.filter(function (s) { return !s.applied; }).length;
      return '<div class="c10-proj"><b>' + esc(v.project.name) + '</b><span>on main ' + esc(v.project.baseCommit) + '</span></div>' + ui.statusChip(v) + ui.modelChip(v) +
        '<div class="c10-skills" role="group" aria-label="Skills applied to this run"><span class="c10-skl">Skills</span>' + v.skills.filter(function (s) { return s.applied; }).map(function (s) {
          return '<button type="button" class="rf-skill is-applied c10-sk" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog" aria-label="' + esc(s.name) + ', applied" title="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span><span class="rf-skill-name">' + esc(s.name) + '</span></button>';
        }).join('') + '<button type="button" class="c10-link" data-c10-go="skills">+' + avail + ' available</button></div>';
    }
    function barHtml(v) {
      var d = v.decision, sub = d.answered ? 'Simulated' : (d.blocking ? (v.scenario === 'ready' ? 'Blocks accepting' : 'Blocks the run') : 'Does not block the run');
      var out = '<div class="c10-bar-tag"><b>' + dTag(d) + '</b><span>' + sub + '</span></div>';
      if (d.answered) return out + '<p class="c10-bar-q">' + esc(d.answeredOption.consequence) + '</p><button type="button" class="c10-undo" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button>';
      out += '<p class="c10-bar-q">' + esc(d.question) + '</p>';
      if (page === 'decisions') return out + '<span class="c10-bar-hint">Every option and what it does is listed below.</span>';
      out += '<div class="c10-act"><div class="c10-opts" role="group" aria-label="Answer">' + d.options.map(function (o) {
        return '<button type="button" class="c10-opt' + (o.recommended ? ' rec' : '') + '" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>';
      }).join('') + '</div>' + (v.pendingCount > 1 ? '<button type="button" class="c10-link" data-c10-go="decisions">+' + (v.pendingCount - 1) + ' more</button>' : '') + '</div>';
      return out;
    }

    /* ---------- pages ---------- */
    function projectPage(v) {
      var b = v.brief, ready = v.scenario === 'ready', rank = ['fact', 'hypothesis', 'rejected', 'preference', 'issue'];
      var KIND = { fact: 'Fact', hypothesis: 'Hypothesis', rejected: 'Rejected', preference: 'Preference', issue: 'Known issue' };
      var ST = { M: 'Edited', A: 'New file', planned: 'Planned, not written', older: 'Half-edited by run #41' };
      return '<div class="c10-pj-top"><div><h2>' + esc(v.project.name) + '</h2><p class="c10-sub">' + esc(v.project.tagline) + '</p></div><div class="c10-chips"><span class="c10-pill">main <code>' + esc(v.project.baseCommit) + '</code></span><span class="c10-pill">' + v.project.baseChecks + ' checks pass on main</span><span class="c10-pill">' + esc(v.project.language) + '</span></div></div>' +
        '<section class="c10-sheet"><p class="c10-k">The request for run ' + esc(v.run.num) + '</p><p class="c10-lead">' + esc(b.request) + '</p><p class="c10-sub">Goal: ' + esc(b.goal) + '</p></section>' +
        '<div class="c10-cols"><div><section class="c10-sec"><h3>What done means <span class="c10-h3n">' + (ready ? 'All four are met' : 'Not verified yet') + '</span></h3><ul class="c10-done">' + b.done.map(function (x) { return '<li>' + mark(ready ? 'ok' : 'pending') + '<span>' + esc(x) + '</span></li>'; }).join('') + '</ul></section>' +
        '<section class="c10-sec"><h3>Constraints</h3><ul class="c10-bul">' + b.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></section>' +
        '<section class="c10-sec"><h3>Conventions</h3><ul class="c10-bul">' + b.conventions.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></section></div>' +
        '<div><section class="c10-sec"><h3>Files this work touches</h3><ul class="c10-files">' + v.files.filter(function (f) { return f.status; }).map(function (f) {
          return '<li><code>' + esc(f.path) + '</code><span class="st">' + ST[f.status] + '</span><span class="ds">' + ((f.status === 'M' || f.status === 'A') ? (f.add ? '<b class="a">+' + f.add + '</b> ' : '') + (f.del ? '<b class="d">−' + f.del + '</b>' : '') : '') + '</span></li>'; }).join('') + '</ul></section>' +
        '<section class="c10-sec"><h3>Project notes <span class="c10-h3n">facts and guesses are kept apart</span></h3>' + v.notes.slice().sort(function (a, c) { return rank.indexOf(a.kind) - rank.indexOf(c.kind); }).map(function (n) {
          return '<div class="c10-note"><span class="c10-kind k-' + n.kind + '">' + KIND[n.kind] + '</span><div>' + esc(n.text) + '<small>' + esc(n.source) + '</small></div></div>'; }).join('') + '</section></div></div>';
    }

    function runPage(v) {
      var r = v.run, o = v.older, what = v.scenario === 'running' ? r.step.note : (v.scenario === 'interrupted' ? '' : r.sentence);
      var hero = '<section class="c10-hero" data-tone="' + v.tone + '"><div class="c10-hero-h"><span class="c10-lamp t-' + v.tone + '"></span><b>Run ' + esc(r.num) + '</b><span class="c10-pst">' + esc(r.statusLabel) + '</span></div><h2>' + esc(r.title) + '</h2>' +
        '<div class="c10-clk"><span class="c10-time" data-rf="elapsed">' + esc(r.elapsedText) + '</span><small>' + cap(v) + '</small></div><div class="c10-hero-step" data-rf="step">' + esc(stepText(v)) + '</div>' + (what ? '<p class="c10-hero-last">' + esc(what) + '</p>' : '') +
        '<ol class="c10-track">' + v.steps.map(function (s) { return '<li class="s-' + s.state + '" title="' + esc(s.label) + '"><i></i><span>' + esc(s.short) + '</span></li>'; }).join('') + '</ol>' +
        '<p class="c10-hero-last"><em>Last recorded at ' + esc(r.lastRecorded.at) + '</em>' + esc(r.lastRecorded.text) + '</p>' + (r.cause ? '<p class="c10-hero-last">' + esc(r.cause) + '</p>' : '') +
        '<div class="c10-hero-act"><button type="button" class="c10-go" data-c10-go="evidence" data-rf-open="evidence">Open evidence</button>' + (floating ? '<button type="button" class="c10-ghostb" data-c10-focus>Focus window</button><button type="button" class="c10-ghostb" data-c10-dock>' + icon('dock', 15) + ' Dock back</button>' : '<button type="button" class="c10-ghostb" data-rf-open="popout" data-c10-popout>' + icon('popout', 15) + ' Float in its own window</button>') + '</div></section>';
      var old = '<section class="c10-old"><h3>Older run ' + esc(o.num) + ' <span class="c10-h3n">' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + '</span></h3><b>' + esc(o.title) + '</b>' + segsOf(o.steps, 'Stopped at step ' + o.stepNo + ' of 7') +
        '<dl><dt>Last recorded</dt><dd>' + esc(o.lastRecorded) + '</dd><dt>Cause</dt><dd>' + esc(o.cause) + '</dd><dt>Partial change</dt><dd><code>' + esc(o.diff.path) + '</code> +' + o.diff.add + ' −' + o.diff.del + '. ' + esc(o.evidence) + '</dd></dl><button type="button" class="c10-lite" data-c10-go="decisions">Decide what to do with ' + esc(o.num) + '</button></section>';
      return '<div class="c10-run"><div class="c10-run-a">' + hero + old + '</div><div class="c10-run-b"><section class="c10-panel"><h3>Seven steps</h3>' + ui.stepsList(v) + '</section>' +
        '<section class="c10-panel"><h3>Numbers <span class="c10-h3n">n/a means the runner does not report it</span></h3>' + ui.metrics(v) + '</section></div>' +
        '<section class="c10-panel c10-run-c"><h3>Recorded events <span class="c10-h3n">newest first</span></h3>' + evList(v) + '</section></div>';
    }

    function evidencePage(v) {
      var e = v.evidence, c = e.checks.candidate, ready = v.scenario === 'ready', d = v.diff;
      var tabs = [
        { id: 'diff', t: 'Diff', s: d.totals.files + ' of 6 files, +' + d.totals.add + ' −' + d.totals.del + (d.partial ? ', still being written' : ', complete'), m: d.partial ? 'half' : 'ok' },
        { id: 'checks', t: 'Checks', s: c.status === 'pass' ? '52 of 52 pass on the candidate' : (c.status === 'pending' ? 'Not run yet' : 'Not run. The run stopped first.'), m: c.status === 'pass' ? 'ok' : (c.status === 'pending' ? 'pending' : 'stop') },
        { id: 'proof', t: 'Proof of fix', s: e.proof.statusLabel, m: ready ? 'ok' : 'half' },
        { id: 'review', t: 'Independent review', s: e.review.statusLabel, m: ready ? 'warn' : 'pending' },
        { id: 'behavior', t: 'What a traveler sees', s: ready ? 'Before and after recorded' : 'After not recorded', m: ready ? 'ok' : 'pending' }
      ];
      var b = e.behavior, body = '';
      if (evTab === 'diff') body = '<h3>Diff against main</h3><p class="muted">' + esc(d.note) + ' Click a skill mark to see what it shaped.</p>' + ui.diffAll(v, { why: true });
      else if (evTab === 'checks') body = '<h3>Checks</h3><p>' + esc(e.checks.base.label) + '.</p><p>' + esc(c.label) + '</p><p class="muted">The eight checks that matter for this change. ' + c.total + ' run in full.</p>' + ui.testRows(v);
      else if (evTab === 'proof') body = '<h3>Proof of fix <span class="c10-h3n">' + esc(e.proof.statusLabel) + '</span></h3><p><code>' + esc(e.proof.test) + '</code></p><div class="c10-pf"><div><b>On main</b>' + esc(e.proof.before.detail) + '</div><div><b>On the candidate</b>' + esc(e.proof.after.detail) + '</div></div><p class="muted">' + esc(e.safety.label) + '. ' + esc(e.scope.label) + '.</p>';
      else if (evTab === 'review') body = '<h3>Independent review <span class="c10-h3n">' + esc(e.review.reviewer) + ' reviews, never the writer</span></h3><p><b>' + esc(e.review.statusLabel) + '.</b></p><p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started. It runs at step 6, after the checks.') + '</p>';
      else body = '<h3>What a traveler sees</h3><p class="muted">' + esc(b.request) + '</p><div class="c10-ba"><div class="bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
        (b.after ? '<div class="good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div><b>On the candidate</b><div>' + ui.unavailable('Not recorded') + ' ' + esc(b.afterNote) + '</div></div>') + '</div>';
      return '<div class="c10-ev" data-rf="evidence-view"><aside><p class="c10-verdict t-' + e.verdict.tone + '">' + esc(e.verdict.text) + '</p><div class="c10-evtabs" role="tablist" aria-label="Evidence">' + tabs.map(function (t) {
        return '<button type="button" class="c10-evtab" role="tab" data-c10-tab="' + t.id + '" aria-selected="' + (evTab === t.id) + '">' + mark(t.m) + '<b>' + t.t + '</b><span class="s">' + esc(t.s) + '</span></button>'; }).join('') + '</div></aside><section class="c10-evpane" role="tabpanel">' + body + '</section></div>';
    }

    function decisionsPage(v) {
      var d = v.decision;
      var prime = '<section class="c10-dprime ' + (d.answered ? 'done' : d.priority) + '" data-rf="decision-full"><span class="c10-tag ' + (d.answered ? 'done' : d.priority) + '">' + (d.answered ? 'Answered' : (d.blocking ? 'Blocking' : 'Not blocking') + ' \u00b7 ' + esc(lc(d.due))) + '</span><p class="c10-dq">' + esc(d.question) + '</p><p class="c10-sub">' + esc(d.why) + '</p>' + ui.checklist(d) +
        '<div class="c10-orows" role="group" aria-label="Options">' + d.options.map(function (o) {
          var chosen = d.answered === o.id;
          return '<button type="button" class="c10-ob' + (o.recommended ? ' is-rec' : '') + (chosen ? ' is-chosen' : '') + '" data-rf="option" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" aria-pressed="' + chosen + '"><span class="l">' + esc(o.label) + (o.recommended ? '<em>recommended</em>' : '') + '</span><span class="h">' + esc(o.hint) + '</span><span class="w">' + (chosen ? 'Result: ' : 'If you choose this: ') + esc(o.consequence) + '</span></button>'; }).join('') + '</div>' +
        (d.answered ? '<p class="c10-ans">' + esc(d.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button></p>' : '') + '</section>';
      return '<div class="c10-dec"><h2>Decisions</h2><p class="c10-sub">' + v.pendingCount + ' waiting for you. Answers here are simulated; nothing is merged or sent.</p>' + prime + '<h3 style="margin-top:28px">Also in the queue</h3>' + v.decisions.slice(1).map(function (q) {
        return '<div class="c10-q"><div><span class="c10-tag ' + (q.answered ? 'done' : q.priority) + '">' + (q.answered ? 'Answered' : 'Later') + '</span></div><b>' + esc(q.question) + '</b><span class="c10-sub" style="margin:0">' + esc(q.why) + '</span>' +
          (q.answered ? '<span>' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></span>' : '<div class="row">' + q.options.map(function (o) { return '<button type="button" class="c10-pbtn" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>'; }).join('') + '</div>';
    }

    function skillsPage(v) {
      var n = {}; v.diff.files.forEach(function (f) { f.hunks.forEach(function (h) { h.skills.forEach(function (id) { n[id] = (n[id] || 0) + 1; }); }); });
      function row(s) {
        var note = s.applied ? (s.queued ? 'Carries over to the next run' : 'Left out of the next run') : (s.queued ? 'Queued for the next run' : '');
        return '<li class="' + (s.applied ? 'on' : 'off') + '"><span class="rf-skill-mono big">' + esc(s.mono) + '</span><div><button type="button" class="c10-skt" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-haspopup="dialog">' + esc(s.name) + '</button><p>' + esc(s.short) + '</p><p class="m">' + esc(s.applied ? s.did : s.contributes) + '</p></div>' +
          '<div class="c10-sk-side">' + (s.applied ? '<span>Shaped ' + (n[s.id] || 0) + ' diff hunk' + (n[s.id] === 1 ? '' : 's') + (v.scenario === 'running' ? ' so far' : '') + '</span>' : '') + (note ? '<span class="c10-qn' + (s.queued ? ' on' : '') + '">' + (s.queued ? icon('check', 13) + ' ' : '') + note + '</span>' : '') + '<button type="button" class="c10-pbtn" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'Remove from next run' : 'Add to next run') + '</button></div></li>';
      }
      return '<div class="c10-narrow"><h2>Skills</h2><p class="c10-sub">What the run was told to care about. Changes here apply from the next run; run ' + esc(v.run.num) + ' keeps the skills it started with.</p>' +
        '<h3 style="margin-top:22px">Applied to run ' + esc(v.run.num) + '</h3><ul class="c10-sk-list">' + v.skills.filter(function (s) { return s.applied; }).map(row).join('') + '</ul><h3 style="margin-top:26px">Available, not applied</h3><ul class="c10-sk-list">' + v.skills.filter(function (s) { return !s.applied; }).map(row).join('') + '</ul></div>';
    }

    function modelPage(v) {
      var m = v.models;
      function bars(k) { return '<span class="rf-bars" aria-label="' + k + ' of 5">' + [1, 2, 3, 4, 5].map(function (i) { return '<i class="' + (i <= k ? 'on' : '') + '"></i>'; }).join('') + '</span>'; }
      return '<div class="c10-narrow"><h2>Model</h2><p class="c10-sub">' + esc(m.note) + '</p><ul style="margin-top:14px">' + m.list.map(function (x) {
        var canWrite = x.roles.indexOf('implement') >= 0, isNext = x.id === m.next.id;
        return '<li class="c10-mrow"><div><b>' + esc(x.name) + '</b><span class="c10-roles">' + (x.id === m.active.id ? '<em>writes run #42</em>' : '') + (x.id === m.reviewer.id ? '<em class="r">reviews run #42</em>' : '') + '</span><p>' + esc(x.blurb) + ' ' + esc(x.pace) + '</p><p class="m">Speed ' + bars(x.speed) + ' Depth ' + bars(x.depth) + ' ' + esc(x.size) + ', ' + esc(x.context) + '</p></div>' +
          '<button type="button" class="c10-pbtn' + (isNext && canWrite ? ' on' : '') + '" data-act="model-pick" data-model="' + esc(x.id) + '"' + (canWrite ? '' : ' aria-disabled="true"') + '>' + (!canWrite ? 'Review only' : (isNext ? 'Next run uses this' : 'Use for next run')) + '</button></li>'; }).join('') + '</ul>' +
        '<p class="c10-sub" style="margin-top:14px">' + esc(m.reviewerRule) + '</p><h3 style="margin-top:24px">What the runner reports</h3><div style="max-width:420px">' + ui.metrics(v, ['tokens', 'cost', 'coverage']) + '</div></div>';
    }

    /* ---------- the card, the chip, the chat ---------- */
    function isOpen() { return (pinned || peek) && !floating; }
    function renderCard(v) {
      var r = v.run, open = isOpen(), peekOnly = open && peek && !pinned, d = v.decision, e = lastEv(v), bottom = corner.charAt(0) === 'b', nEv = chipOpen ? 3 : 5;
      card.setAttribute('data-tone', v.tone); card.setAttribute('data-open', open ? '1' : '0'); natH = 0;
      if (floating) {
        var inapp = floating.mode === 'inapp';
        card.innerHTML = '<div class="c10-ch"><div class="c10-id"><span class="c10-lamp t-' + v.tone + '"></span><div class="c10-idt"><b>Run ' + esc(r.num) + '</b><span class="c10-pst">' + esc(r.statusLabel) + '</span></div></div><span class="c10-fclk" data-rf="elapsed">' + esc(r.elapsedText) + '</span></div>' +
          '<p class="c10-fp">' + (inapp ? 'In a floating in-app window (simulated). This browser blocked a second window.' : 'Run is in its own window. Both stay live.') + '</p>' +
          '<div class="c10-cf"><button type="button" class="c10-fb" data-c10-focus>Focus</button><button type="button" class="c10-fb amb" data-c10-dock>' + icon('dock', 14) + ' Dock back</button></div>';
        return;
      }
      card.innerHTML = '<div class="c10-ch"><div class="c10-id"><span class="c10-grip" aria-hidden="true" title="Drag me to another corner">' + icon('grip', 16) + '</span><span class="c10-lamp t-' + v.tone + '"></span><div class="c10-idt"><b>Run ' + esc(r.num) + '</b><span class="c10-pst">' + esc(r.statusLabel) + '</span></div></div><span class="c10-cb">' +
        '<button type="button" class="c10-ib" data-c10-toggle aria-expanded="' + open + '" aria-label="' + (peekOnly ? 'Pin the run card open' : (open ? 'Fold the run card' : 'Expand the run card')) + '" title="' + (peekOnly ? 'Pin open' : (open ? 'Fold (Esc)' : 'Expand')) + '">' + icon(peekOnly ? 'pin' : (open ? 'collapse' : 'expand'), 15) + '</button>' +
        '<button type="button" class="c10-ib" data-rf-open="popout" data-c10-popout aria-label="Float in its own window" title="Float in its own window">' + icon('popout', 15) + '</button></span></div>' +
        '<div class="c10-cs" data-rf="step">' + esc(stepText(v)) + '</div>' +
        '<div class="c10-cr"><div class="c10-clk"><span class="c10-time" data-rf="elapsed">' + esc(r.elapsedText) + '</span><small>' + cap(v) + '</small></div>' + segs(v) + '</div>' +
        '<p class="c10-cl"><em>Last recorded at ' + esc(e.at) + '</em><span>' + esc(e.text) + '</span></p>' +
        '<div class="c10-more"><div class="c10-mh">Last ' + (nEv === 3 ? 'three' : 'five') + ' events</div>' + evList(v, nEv) +
        '<button type="button" class="c10-evrow" data-c10-go="evidence" title="Open the evidence page">' + icon('evidence', 16) + '<span>' + esc(v.evidence.verdict.text) + '</span>' + icon('chevron-right', 14) + '</button>' +
        '<div class="c10-nudge ' + (d.answered ? 'done' : d.priority) + '"><b>' + dTag(d) + '</b><span>' + esc(d.answered ? d.answeredOption.consequence : d.question) + '</span><button type="button" class="c10-nb" data-c10-go="decisions">' + (d.answered ? 'Review' : 'Decide') + '</button></div>' +
        '<div class="c10-cf"><button type="button" class="c10-fb" data-c10-go="run">Open run page</button><button type="button" class="c10-fb amb" data-rf-open="popout" data-c10-popout>' + icon('popout', 14) + ' Float in its own window</button></div>' +
        '<div class="c10-hint">Arrow keys move the card. Esc folds it.</div></div>';
    }
    function renderChip(v) {
      var o = v.older, bottom = corner.charAt(0) === 'b';
      chip.innerHTML = '<button type="button" class="c10-kh" data-c10-chip aria-expanded="' + chipOpen + '"><span class="c10-lamp t-stop"></span><b>' + esc(o.num) + '</b><span>stopped at step ' + o.stepNo + '</span><small>' + esc(o.stoppedAgo) + '</small>' + icon(chipOpen === bottom ? 'chevron-down' : 'chevron-up', 15) + '</button>' +
        '<div class="c10-kb"><div class="t">' + esc(o.title) + '</div><div class="c10-kf"><button type="button" class="c10-fb amb" data-c10-go="decisions">Decide what to do</button><span>' + esc(o.elapsedText) + ' on ' + esc(o.model.name) + '</span></div>' + segsOf(o.steps, 'Stopped at step ' + o.stepNo + ' of 7') +
        '<p><em>Last recorded</em> ' + esc(o.lastRecorded) + '</p><p><em>Cause</em> ' + esc(o.cause) + '</p>' +
        '<p><em>Partial change</em> <code>' + esc(o.diff.path) + '</code> +' + o.diff.add + ' \u2212' + o.diff.del + '. ' + esc(o.evidence) + '</p></div>';
    }
    function renderChat(v) {
      var n = v.chat.messages.length;
      chatT.innerHTML = ui.chatThread(v);
      if (n !== lastMsgs) { chatT.scrollTop = chatT.scrollHeight; lastMsgs = n; }
    }

    /* ---------- geometry: four corner slots, the card and its chip ---------- */
    /* the collapsed card is as tall as its content (header, step, clock, last line), never taller; ghosts use CH, the tallest case */
    function natural() {
      if (!natH && !isOpen() && !floating && card.firstChild && card.offsetWidth > 0) {
        var h = 46; /* padding plus the gaps between the rows */
        ['.c10-ch', '.c10-cs', '.c10-cr', '.c10-cl'].forEach(function (q) { var el = card.querySelector(q); if (el) h += el.offsetHeight; });
        natH = Math.max(CHMIN, Math.ceil(h));
      }
      return natH || CH;
    }
    function sizes() {
      var S = { w: stage.clientWidth, h: stage.clientHeight }, open = isOpen(), base = natural();
      var fh = floating && floating.mode === 'inapp' ? FH + 24 : FH, ch = floating ? fh : (open ? (chipOpen ? CEH2 : CEH) : base), kh = chipOpen ? KEH : KH, avail = S.h - 2 * M - GAP;
      if (ch + kh > avail) { if (chipOpen) kh = Math.max(170, avail - ch); if (ch + kh > avail) ch = Math.max(floating ? fh : base, avail - kh); }
      return { S: S, ch: ch, kh: kh, open: open };
    }
    function slot(c, z, h) { var right = c.charAt(1) === 'r', bottom = c.charAt(0) === 'b'; return { x: right ? z.S.w - M - CW : M, y: bottom ? z.S.h - M - (h || z.ch) : M, bottom: bottom }; }
    function layout() {
      var z = sizes(); if (!z.S.w) return;
      if (!placed) stage.classList.add('c10-boot');
      var p = dragXY ? { x: dragXY.x, y: dragXY.y, bottom: hot.charAt(0) === 'b' } : slot(corner, z);
      card.style.left = p.x + 'px'; card.style.top = p.y + 'px'; card.style.height = z.ch + 'px';
      chip.style.left = p.x + 'px'; chip.style.height = z.kh + 'px'; chip.style.top = (p.bottom ? p.y - GAP - z.kh : p.y + z.ch + GAP) + 'px';
      ['tl', 'tr', 'bl', 'br'].forEach(function (c) { var g = $('.c10-ghost[data-c="' + c + '"]'), s = slot(c, z, CH); g.style.left = s.x + 'px'; g.style.top = s.y + 'px'; g.classList.toggle('hot', dragging && hot === c); });
      card.setAttribute('data-open', z.open ? '1' : '0'); card.classList.toggle('is-floating', !!floating); chip.classList.toggle('is-open', chipOpen);
      var docked = page === 'run'; card.classList.toggle('is-docked', docked); chip.classList.toggle('is-docked', docked);
      stage.setAttribute('data-side', corner.charAt(1)); stage.setAttribute('data-v', corner.charAt(0)); stage.setAttribute('data-pip', docked ? '0' : '1');
      if (!placed) { placed = true; void card.offsetWidth; stage.classList.remove('c10-boot'); }
    }
    function refreshPip() { keepFocus(function () { var v = ctx.view(); renderCard(v); renderChip(v); layout(); }); }
    function tight() { return stage.clientHeight - 2 * M - GAP < CEH + 220; }
    function toggleOpen() {
      if (floating) return;
      /* a click on a card that is only peeking pins it open; the next click folds it */
      if (isOpen() && !(peek && !pinned)) { pinned = false; peek = false; } else { pinned = true; peek = false; if (chipOpen && tight()) chipOpen = false; }
      clearTimeout(hoverT); clearTimeout(leaveT); refreshPip();
    }

    ctx.drag(card, {
      start: function (e) {
        if (floating || (e.target.closest && e.target.closest('button, a, input, [data-act]'))) return false;
        var z = sizes(), p = slot(corner, z); dragXY = null; drag0 = { z: z, x: p.x, y: p.y };
      },
      move: function (m) {
        if (!dragging) { dragging = true; clearTimeout(hoverT); clearTimeout(leaveT); stage.classList.add('is-dragging'); card.classList.add('is-dragging'); }
        var z = drag0.z, x = clamp(drag0.x + m.dx, 0, z.S.w - CW), y = clamp(drag0.y + m.dy, 0, z.S.h - z.ch);
        dragXY = { x: x, y: y }; hot = (y + z.ch / 2 > z.S.h / 2 ? 'b' : 't') + (x + CW / 2 > z.S.w / 2 ? 'r' : 'l'); layout();
      },
      end: function (r) {
        var was = dragging; dragging = false; stage.classList.remove('is-dragging'); card.classList.remove('is-dragging');
        if (r.moved && was) { corner = hot; dragXY = null; refreshPip(); } else { dragXY = null; toggleOpen(); try { card.focus({ preventScroll: true }); } catch (er) { /* ignore */ } }
      }
    });
    var drag0 = null;

    if (!ctx.static) {
      card.addEventListener('pointerenter', function (e) {
        if (ctx.view().frozen || dragging || floating || chipOpen || pinned || e.pointerType === 'touch') return;
        clearTimeout(leaveT); if (!peek) hoverT = ctx.after(380, function () { if (!dragging && !floating) { peek = true; refreshPip(); } });
      });
      card.addEventListener('pointerleave', function () {
        clearTimeout(hoverT); if (peek && !dragging) leaveT = ctx.after(560, function () { peek = false; refreshPip(); });
      });
    }
    if (typeof ResizeObserver !== 'undefined') { var ro = new ResizeObserver(function () { layout(); }); ro.observe(stage); ctx.onDispose(function () { ro.disconnect(); }); }

    /* ---------- the real window (or the labelled in-app fallback) ---------- */
    function winTop(v, live) {
      var r = v.run;
      return '<div class="h"><span class="c10-lamp t-' + v.tone + '"></span><b>Run ' + esc(r.num) + '</b>' + ui.statusChip(v) + '</div><div class="t">' + esc(r.title) + '</div>' +
        '<div class="c10-clk"><span class="c10-time" data-rf="elapsed">' + esc(r.elapsedText) + '</span><small>' + cap(v) + '</small></div><div class="c10-cs" data-rf="step">' + esc(stepText(v)) + '</div>' + segs(v);
    }
    function winBody(v) {
      var e = v.evidence;
      return '<div><h4>Steps</h4><ul class="c10-wsteps">' + v.steps.map(function (s) { return '<li class="s-' + s.state + '"><i></i><span>' + esc(s.label) + '</span>' + (s.state === 'current' || s.state === 'stopped' ? '<small>' + esc(s.note) + '</small>' : '') + '</li>'; }).join('') + '</ul></div>' +
        '<div><h4>Last events</h4>' + evList(v, 6) + '</div>' +
        '<div class="c10-wev"><h4>Evidence so far</h4><p>' + esc(e.verdict.text) + '</p><p>Checks: ' + esc(e.checks.candidate.label) + '</p><p>Proof of fix: ' + esc(e.proof.statusLabel) + '. Review: ' + esc(e.review.statusLabel) + '.</p></div>';
    }
    function winFoot(v) {
      var d = v.decision;
      if (d.answered) return '<p><b>Answered</b>' + esc(d.answeredOption.consequence) + '</p><button type="button" class="c10-undo" data-act="unanswer" data-decision="' + esc(d.id) + '">Undo</button>';
      return '<p><b>' + dTag(d) + '</b>' + esc(d.question) + '</p><div class="c10-wopts">' + d.options.map(function (o) {
        return '<button type="button" class="c10-opt' + (o.recommended ? ' rec' : '') + '" data-act="answer" data-decision="' + esc(d.id) + '" data-option="' + esc(o.id) + '" title="' + esc(o.hint) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>';
    }
    function stepInView(sc, k) { /* a small window opens with the current or stopped step in view, not hidden below the decision */
      var cur = sc.querySelector('.s-current, .s-stopped'); if (!cur) return;
      var over = (cur.getBoundingClientRect().bottom - sc.getBoundingClientRect().bottom) / (k || 1); if (over > -10) sc.scrollTop += Math.ceil(over + 14);
    }
    function winRender(container, api) {
      container.innerHTML = '<div class="c10-win" data-tone="live"><div class="c10-wtop"></div><div class="c10-wscroll"></div><div class="c10-wfoot"></div></div>';
      var w = container.querySelector('.c10-win'), top = w.querySelector('.c10-wtop'), sc = w.querySelector('.c10-wscroll'), foot = w.querySelector('.c10-wfoot');
      var first = true;
      api.subscribe(function (v) {
        var st = sc.scrollTop; w.setAttribute('data-tone', v.tone); top.innerHTML = winTop(v, api.mode === 'window'); sc.innerHTML = winBody(v); sc.scrollTop = st;
        foot.innerHTML = winFoot(v); foot.className = 'c10-wfoot' + (v.decision.answered ? ' done' : '');
        if (first) { first = false; stepInView(sc, api.scale && api.scale()); }
      });
    }
    function placeFloat(el) {
      /* the window takes the card's side of the page, above or below the small floating card, so the page title and request stay readable */
      el.style.width = '520px'; var s = ctx.size(), sr = ctx.rectOf(stage), fh = FH + 24, right = corner.charAt(1) === 'r', top = corner.charAt(0) === 't';
      var w = el.offsetWidth, h = Math.min(el.offsetHeight, Math.max(300, sr.h - fh - 2 * M - GAP)); el.style.height = h + 'px';
      el.style.left = clamp(right ? sr.x + sr.w - w - M : sr.x + M, 8, Math.max(8, s.w - w - 8)) + 'px';
      el.style.top = clamp(sr.y + (top ? M + fh + GAP : M), 8, Math.max(8, s.h - h - 8)) + 'px';
    }
    function openFloat() {
      if (floating && floating.isOpen()) { floating.focus(); return; }
      var h = ctx.popout.open({
        id: 'run', title: 'Run #42', size: [360, 600], render: winRender, css: '.rf-popbar { gap: 8px; } .rf-popbar-live { display: none; } .rf-popbar-tag { margin-right: auto; }',
        onClose: function () { floating = null; render(ctx.view()); ctx.toast('Run tracker is back in the page.'); }
      });
      floating = h; pinned = false; peek = false;
      if (h.mode === 'inapp' && h.el) { placeFloat(h.el); var wsc = h.el.querySelector('.c10-wscroll'); if (wsc) stepInView(wsc, ctx.scale()); }
      render(ctx.view());
      ctx.toast(h.mode === 'window' ? 'Run #42 now floats in a real second window.' : 'This browser blocked a second window. Showing a labelled in-app window instead (simulated).', h.mode === 'window' ? '' : 'warn');
    }

    /* ---------- navigation and events ---------- */
    function go(id) { if (id === page) return; page = id; render(ctx.view()); pageEl.scrollTop = 0; }
    function openChat() { chatOpen = true; chat.setAttribute('data-open', '1'); render(ctx.view()); if (!ctx.static) ctx.after(30, function () { var i = chat.querySelector('input'); if (i) i.focus({ preventScroll: true }); }); }
    function closeChat() { chatOpen = false; chat.setAttribute('data-open', '0'); render(ctx.view()); var b = $('.c10-bubble'); if (b && !ctx.static) b.focus({ preventScroll: true }); }

    root.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-c10-go],[data-c10-toggle],[data-c10-chip],[data-c10-popout],[data-c10-focus],[data-c10-dock],[data-c10-tab],[data-c10-chat],[data-c10-chatx]') : null;
      if (!t || (e.target.closest('[data-act]') && !t.hasAttribute('data-act'))) return;
      if (t.hasAttribute('data-c10-go')) go(t.getAttribute('data-c10-go'));
      else if (t.hasAttribute('data-c10-toggle')) toggleOpen();
      else if (t.hasAttribute('data-c10-chip')) { chipOpen = !chipOpen; if (chipOpen && tight()) { pinned = false; peek = false; } refreshPip(); }
      else if (t.hasAttribute('data-c10-popout')) openFloat();
      else if (t.hasAttribute('data-c10-focus')) { if (floating) floating.focus(); }
      else if (t.hasAttribute('data-c10-dock')) { if (floating) floating.close(); }
      else if (t.hasAttribute('data-c10-tab')) { evTab = t.getAttribute('data-c10-tab'); render(ctx.view()); var pn = pageEl.querySelector('.c10-evpane'); if (pn) pn.scrollTop = 0; }
      else if (t.hasAttribute('data-c10-chat')) { chatOpen ? closeChat() : openChat(); }
      else if (t.hasAttribute('data-c10-chatx')) closeChat();
    });
    ctx.onKey(function (e) {
      var tg = e.target;
      if (tg && /input|textarea|select/i.test(tg.tagName)) { if (e.key === 'Escape' && chatOpen) closeChat(); return; }
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (/^[1-6]$/.test(e.key)) { go(PAGES[parseInt(e.key, 10) - 1].id); return; }
      if (e.key === 'Escape') {
        if (chatOpen) closeChat(); else if (chipOpen) { chipOpen = false; refreshPip(); } else if (pinned || peek) { pinned = false; peek = false; refreshPip(); }
        return;
      }
      if (tg && card.contains(tg) && !floating) {
        var m = { ArrowLeft: 'l', ArrowRight: 'r', ArrowUp: 't', ArrowDown: 'b' }[e.key];
        if (m) { e.preventDefault(); corner = (m === 't' || m === 'b') ? m + corner.charAt(1) : corner.charAt(0) + m; refreshPip(); }
        else if (tg === card && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); toggleOpen(); }
      }
    });

    function render(v) {
      if (lastScen !== null && v.scenario !== lastScen) ctx.closePop(); /* a skill popover from the other scenario would describe the wrong state */
      lastScen = v.scenario;
      keepFocus(function () {
        var st = pageEl.scrollTop, op = pageEl.querySelector('.c10-evpane'), pst = op && page === 'evidence' ? op.scrollTop : 0;
        rail.innerHTML = railHtml(v); head.innerHTML = headHtml(v);
        bar.className = 'c10-bar ' + (v.decision.answered ? 'done' : v.decision.priority); bar.innerHTML = barHtml(v);
        pageEl.innerHTML = { run: runPage, project: projectPage, evidence: evidencePage, decisions: decisionsPage, skills: skillsPage, model: modelPage }[page](v);
        pageEl.setAttribute('data-page', page); pageEl.scrollTop = st; op = pageEl.querySelector('.c10-evpane'); if (op) op.scrollTop = pst;
        renderCard(v); renderChip(v); renderChat(v); layout();
      });
    }
    ctx.subscribe(render);
    layout();
  }
});
