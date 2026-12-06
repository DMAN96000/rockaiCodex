/* c02 Stage and Dock. Family 1, Expandable workspaces.
   Rule: one module is lit on the stage. The other six stand by in a dock as live miniatures (clock, check lamps, question, monograms).
   A click on a dock tile SWAPS it with the stage (the stage module shrinks into the slot you clicked). Pin puts one module in a side slot so two stay open.
   Way back: Home, Esc (unpin, else home), or click the same slot again. Keys 1 to 7 put a module on stage, P pins, A shows every module. */
RF.register({
  id: 'c02', n: 2, family: 'expand', name: 'Stage and Dock',
  oneLine: 'One module is lit on a big stage; six live mini-monitors wait in a dock. Click one to swap, or pin one beside the stage.',
  howItWorks: 'Active run starts on the stage. The other six modules stand by in a dock as live miniatures that keep ticking, counting and showing their state. Click a tile and it swaps places with the stage: the stage module shrinks into the exact slot you clicked. Pin any module and it parks in a side slot, so two modules stay open together.',
  tryThis: [
    'Click the Evidence tile in the dock and watch the run drop into its slot. Click that same slot again to swap straight back.',
    'Pin Decisions with the pin on its tile, then click Evidence: read the diff while the question stays open beside it.',
    'Pin Skills, put Evidence on stage, then use the eye on a skill: the diff dims every hunk that skill did not touch.',
    'Press A for the all-modules wall and pick any monitor. Esc steps back one level, H goes home, 1 to 7 jump to a module.'
  ],
  bestFor: 'Keeping the whole project in view while reading one module closely, or two side by side.',
  tradeoff: 'Dock tiles are small, so they show a state and a line or two, never the detail; anything real needs a swap or a pin.',
  visual: 'Studio monitor wall: grey felt, light bezels with status lamps, dark standby screens, one pale lit stage with a magenta tally ring.',
  accent: '#d6336c',
  modules: {
    chat: 'Dock tile only, closed by default (last message, unread dot). On stage or pinned it is a normal thread.',
    model: 'Chip in the top bar always; the Model tile shows writer and reviewer; on stage, one channel strip per model.',
    skills: 'Monogram rows on the Skills tile (click one for its description); on stage, applied and available lists.',
    project: 'Project tile shows the files this run touches; on stage it is the brief, the notes and the file list.',
    run: 'Home module on the stage. Status, step and clock stay in the top bar; its dock tile keeps ticking when off stage.',
    evidence: 'Evidence tile shows check lamps; on stage it is checks, diff and proof (tabs when pinned or narrow).',
    decisions: 'Needs-you button in the top bar (open it or pin it); the Decisions tile shows the question and the count.'
  },
  css: `
.rf-root { --rf-bg: #363b43; --rf-surface: #ffffff; --rf-wash: #e3e7ec; --rf-wash2: #d6dbe2; --rf-fg: #1d2128; --rf-muted: #545d6a; --rf-line: #c4cbd4;
  --rf-accent: #2b3340; --rf-on-accent: #ffffff; --rf-focus: #d6336c; --rf-ok: #17663c; --rf-bad: #b3382c; --rf-warn: #8f5b00; --rf-live: #1f5fbf;
  --rf-add: #dcf0e2; --rf-del: #f8dcd7; --rf-warn-bg: #fdecc4; --rf-warn-fg: #5e4300; --rf-pop-bg: #f4f6f8;
  --rf-font: "Avenir Next", "Segoe UI", Inter, system-ui, sans-serif; font-weight: 500; }
.rf-status, .rf-opt-l, .rf-metric .rf-mv { font-weight: 700; }
.c02-top, .c02-mini, .c02-info, .c02-dark { --rf-fg: #e8ebf0; --rf-muted: #a6afbb; --rf-line: #434a55; --rf-surface: #2a2f37; --rf-wash: #2a2f37; --rf-wash2: #343a43;
  --rf-accent: #dfe4ea; --rf-on-accent: #1d2128; --rf-focus: #ff74a8; --rf-live: #7ab7ff; --rf-ok: #5fd493; --rf-bad: #ff8d7e; --rf-warn: #f3b64f; color: var(--rf-fg); }
.c02-felt { position: absolute; inset: 0; pointer-events: none; will-change: transform; }
.c02-felt svg { display: block; width: 100%; height: 100%; }
.c02-wall { --e: cubic-bezier(.22, .8, .24, 1); position: absolute; inset: 0; overflow: hidden; }
kbd { font: 700 12px/1 var(--rf-font); display: inline-grid; place-items: center; min-width: 20px; height: 20px; padding: 0 5px; border-radius: 5px; background: #eef0f3; color: #2a2f37; box-shadow: 0 1px 0 #8f97a3; }

/* top console */
.c02-top { position: absolute; left: 0; right: 0; top: 0; height: 54px; z-index: 30; display: flex; align-items: center; gap: 12px; padding: 0 14px; background: #2b2f35; box-shadow: 0 2px 0 #1f2227; }
.c02-brand { display: flex; align-items: baseline; gap: 9px; white-space: nowrap; }
.c02-brand b { font-size: 15px; font-weight: 700; } .c02-brand i { align-self: center; width: 1px; height: 18px; background: #555d69; }
.c02-brand span { font-size: 14px; font-weight: 700; } .c02-brand small { font-size: 12.5px; color: var(--rf-muted); }
.c02-read { display: flex; align-items: center; gap: 14px; height: 36px; padding: 0 14px; border-radius: 8px; background: #1f2328; white-space: nowrap; }
.c02-read .rf-status { font-size: 14px; } .c02-t-step { font-size: 13.5px; }
.c02-t-clock { font-size: 18px; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: .01em; }
.c02-sp { flex: 1 1 0; min-width: 0; }
.c02-top .rf-model { background: #1f2328; border-color: #434a55; color: var(--rf-fg); height: 36px; padding: 0 12px; white-space: nowrap; } .c02-top .rf-model:hover { border-color: #ff74a8; }
.c02-top .rf-model-n { font-weight: 700; }
.c02-need { display: flex; align-items: stretch; flex: 0 1 470px; min-width: 190px; height: 40px; border-radius: 9px; background: #eceff3; color: #1d2128; overflow: hidden; }
.c02-need-main { flex: 1; min-width: 0; display: flex; align-items: center; gap: 10px; padding: 0 12px; }
.c02-need-main:hover { background: #fff; }
.c02-need-t { display: grid; min-width: 0; line-height: 1.25; } .c02-need-t b { font-size: 12px; font-weight: 700; }
.c02-need-t span { font-size: 13px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.c02-need-pin { flex: none; width: 40px; display: grid; place-items: center; border-left: 1px solid #c4cbd4; color: #2a2f37; }
.c02-need-pin:hover { background: #fff; } .c02-need-pin.on { background: #d6336c; color: #fff; border-left-color: #d6336c; }
.c02-tb { display: inline-flex; align-items: center; gap: 7px; height: 36px; padding: 0 12px; border-radius: 8px; background: #3b4048; color: #e8ebf0; font-size: 13px; font-weight: 700; white-space: nowrap; }
.c02-tb:hover { background: #4a505a; } .c02-tb[aria-pressed="true"] { background: #eceff3; color: #1d2128; } .c02-tb.is-home { box-shadow: inset 0 0 0 2px #98a1ad; } .c02-tb.is-home:hover { box-shadow: inset 0 0 0 2px #c4cad3; }
.c02-lamp { flex: none; width: 10px; height: 10px; border-radius: 50%; background: #959ca7; box-shadow: inset 0 0 0 1px rgba(0, 0, 0, .22); }
.c02-lamp.t-live { background: #2f7bff; box-shadow: 0 0 0 3px rgba(47, 123, 255, .25); animation: c02-pulse 1.8s ease-in-out infinite; }
.c02-lamp.t-ok { background: #25a35f; box-shadow: 0 0 0 3px rgba(37, 163, 95, .22); } .c02-lamp.t-stop { background: #e0483a; box-shadow: 0 0 0 3px rgba(224, 72, 58, .25); }
.c02-lamp.t-off { background: transparent; box-shadow: inset 0 0 0 2px #68707b; }
.c02-lamp.t-warn { background: #f0a020; box-shadow: 0 0 0 3px rgba(240, 160, 32, .28); } .c02-lamp.t-acc { background: #d6336c; box-shadow: 0 0 0 3px rgba(214, 51, 108, .28); }
@keyframes c02-pulse { 50% { opacity: .45; } }

/* monitors */
.c02-mon { position: absolute; left: 0; top: 0; width: 0; height: 0; container: c02m / size; border-radius: 12px; background: #cfd4db; color: #23272e; box-shadow: 0 3px 0 #1f2227;
  transition: left .44s var(--e), top .44s var(--e), width .44s var(--e), height .44s var(--e), background-color .3s, box-shadow .2s; }
.c02-instant .c02-mon, .c02-instant .c02-info { transition: none; }
.c02-mon[data-place="stage"] { background: #e4e8ee; box-shadow: 0 0 0 3px #d6336c, 0 3px 0 3px #1f2227; }
.c02-mon[data-place="pin"] { background: #e4e8ee; box-shadow: 0 0 0 3px #d6336c; }
.c02-mon[data-face="mini"]:hover { background: #e9ecf1; box-shadow: 0 0 0 2px #ff74a8, 0 3px 0 2px #1f2227; }
.c02-bez { position: absolute; left: 0; right: 0; top: 0; height: 30px; display: flex; align-items: center; gap: 8px; padding: 0 5px 0 11px; z-index: 3; pointer-events: none; }
.c02-bez > * { pointer-events: auto; }
.c02-ttl { font-size: 13px; font-weight: 700; white-space: nowrap; outline-offset: 3px; } .c02-ttl:focus-visible { outline: 0; text-decoration: underline; text-decoration-thickness: 2px; text-decoration-color: #d6336c; text-underline-offset: 5px; border-radius: 0; } .c02-mon[data-place="stage"] .c02-ttl, .c02-mon[data-place="pin"] .c02-ttl { font-size: 14px; }
.c02-tag { display: none; font-size: 12px; font-weight: 700; padding: 0 7px; border-radius: 999px; background: #d6336c; color: #fff; line-height: 20px; }
.c02-ovw .c02-tag:not(:empty) { display: inline-block; }
.c02-bez kbd { margin-left: auto; background: transparent; color: #4a525e; box-shadow: inset 0 0 0 1.5px #98a1ad; height: 18px; min-width: 18px; font-size: 12px; font-weight: 500; } .c02-bez .c02-acts { display: flex; gap: 4px; }
.c02-mon[data-face="full"] .c02-bez kbd { margin-left: 0; } .c02-mon[data-face="full"] .c02-acts { margin-left: auto; }
.c02-ib { display: inline-flex; align-items: center; gap: 6px; height: 24px; min-width: 26px; justify-content: center; padding: 0 6px; border-radius: 6px; color: #3c4450; font-size: 12.5px; font-weight: 700; }
.c02-ib:hover { background: #fff; color: #1d2128; } .c02-ib.on { background: #d6336c; color: #fff; } .c02-ib.on:hover { background: #bf2a5d; }
.c02-scr { position: absolute; left: 5px; right: 5px; top: 30px; bottom: 5px; border-radius: 7px; overflow: hidden; background: #20242a; transition: background-color .3s; }
.c02-mon[data-face="full"] .c02-scr { background: #eceff3; color: #1d2128; }
.c02-mini, .c02-full { position: absolute; inset: 0; }
.c02-mini { padding: 9px 11px; display: flex; flex-direction: column; gap: 5px; pointer-events: none; font-size: 12.5px; line-height: 1.35; overflow: hidden; }
.c02-mini p, .c02-mini ul, .c02-mini ol { margin: 0; } .c02-mini > * { flex: none; }
.c02-mono-row { display: flex; flex-wrap: wrap; gap: 5px; }
.c02-chips { position: relative; display: flex; flex-wrap: wrap; gap: 4px; max-height: 22px; overflow: hidden; }
.c02-full { overflow: auto; }
.c02-full[data-gone] { display: none; }
.c02-mon[data-face="full"] .c02-mini { opacity: 0; visibility: hidden; transition: opacity .12s, visibility 0s .12s; }
.c02-mon[data-face="mini"] .c02-full { opacity: 0; visibility: hidden; transition: opacity .12s, visibility 0s .12s; }
.c02-mon[data-face="full"] .c02-full { opacity: 1; visibility: visible; transition: opacity .22s .2s, visibility 0s .2s; }
.c02-mon[data-face="mini"] .c02-mini { opacity: 1; visibility: visible; transition: opacity .22s .22s, visibility 0s .22s; }
.c02-hit { position: absolute; inset: 0; z-index: 2; border-radius: 12px; cursor: pointer; } .c02-hit:focus-visible { outline-offset: 3px; border-radius: 12px; }
.c02-mon[data-face="full"] .c02-hit { display: none; }
.c02-mini .rf-skill, .c02-mini [data-act] { pointer-events: auto; position: relative; z-index: 3; }

/* mini faces */
.c02-m-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.c02-m-st { font-weight: 700; font-size: 14px; } .c02-m-st.t-live { color: #7ab7ff; } .c02-m-st.t-ok { color: #5fd493; } .c02-m-st.t-stop { color: #ff8d7e; }
.c02-tcs { font-size: 21px; line-height: 1; font-weight: 700; font-variant-numeric: tabular-nums; } .c02-tcs.t-live { color: #7ab7ff; } .c02-tcs.t-ok { color: #5fd493; } .c02-tcs.t-stop { color: #ff8d7e; }
.c02-seg { display: flex; gap: 3px; } .c02-seg i { flex: 1; height: 8px; border-radius: 2px; background: #3a414b; }
.c02-seg i.done { background: #5fd493; } .c02-seg i.current { background: #7ab7ff; } .c02-seg i.stopped { background: #ff8d7e; }
.c02-m-l { color: var(--rf-fg); } .c02-sub { color: var(--rf-muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c02-m-q { font-size: 13.5px; line-height: 1.35; font-weight: 700; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.c02-m-big { font-size: 19px; line-height: 1.15; font-weight: 700; }
.c02-mini .c02-y, .c02-mini .c02-x, .c02-mini .c02-xx { display: none; } .c02-clamp3 { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
@container c02m (min-height: 166px) { .c02-m-q { -webkit-line-clamp: 4; } .c02-chips { max-height: 44px; } .c02-mini .c02-y { display: block; } .c02-mini .c02-sub.c02-y { display: -webkit-box; } }
@container c02m (max-width: 225px) {
  .c02-mini { padding: 8px 9px; } .c02-mini .c02-lg { display: none; } .c02-mini .c02-sh { display: inline; } .c02-mini .c02-rows b { min-width: 0; margin-right: 5px; } .c02-mini .c02-dots { gap: 4px 6px; } .c02-mini .c02-dd { gap: 2px; } .c02-mini .c02-dna { gap: 4px; } .c02-mini .c02-dots i { width: 10px; height: 10px; }
  .c02-mini .c02-mono-row { gap: 4px; } .c02-mini .c02-mono-row .rf-skill-mono { min-width: 22px; height: 22px; } .c02-mini .c02-tcs { font-size: 19px; } .c02-mini .c02-led { margin-right: 6px; }
}
@container c02m (min-height: 360px) { .c02-mini .c02-xx { display: block; } .c02-mini .c02-sub.c02-xx { display: -webkit-box; } .c02-mini ul.c02-xx { display: grid; } }
@container c02m (min-height: 280px) { .c02-chips { display: none; } .c02-mini .c02-x { display: block; } .c02-mini .c02-sub.c02-x { display: -webkit-box; } .c02-mini ul.c02-x, .c02-mini ol.c02-x { display: grid; } .c02-mini .c02-x.c02-flex { display: flex; flex-wrap: wrap; gap: 4px; } .c02-mono-row { display: none; } .c02-clamp3 { -webkit-line-clamp: 6; } .c02-m-q { -webkit-line-clamp: 6; } .c02-mini { padding: 14px 16px; gap: 9px; font-size: 13px; } .c02-m-big { font-size: 26px; } .c02-tcs { font-size: 34px; } }
.c02-led { display: inline-block; flex: none; width: 11px; height: 11px; border-radius: 50%; margin-right: 8px; vertical-align: -1px; }
.c02-led.l-pass { background: #5fd493; } .c02-led.l-half { background: #f3b64f; } .c02-led.l-off { box-shadow: inset 0 0 0 2px #7a838f; } .c02-led.l-bad { box-shadow: inset 0 0 0 2px #ff8d7e; } .c02-led.l-na { box-shadow: inset 0 0 0 2px #a6afbb; border: 0; }
.c02-rows { display: grid; gap: 2px; } .c02-rows li { display: flex; align-items: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .c02-rows b { color: var(--rf-muted); font-weight: 500; min-width: 54px; margin-right: 6px; }
.c02-dots { display: flex; gap: 4px 9px; flex-wrap: wrap; align-items: center; } .c02-dd { display: flex; gap: 5px; } .c02-dna { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; line-height: 1; color: var(--rf-muted); white-space: nowrap; } .c02-dots i { width: 13px; height: 13px; border-radius: 50%; } .c02-dots i.d-pass { background: #5fd493; } .c02-dots i.d-off { box-shadow: inset 0 0 0 2px #6b747f; } .c02-dots i.d-bad { box-shadow: inset 0 0 0 2px #ff8d7e; } .c02-dots i.d-na { box-shadow: inset 0 0 0 2px #a6afbb; border: 0; background: repeating-linear-gradient(45deg, transparent 0 2px, #6b747f 2px 3px); }
.c02-sh { display: none; } .c02-pri { white-space: nowrap; flex: none; font-size: 12px; font-weight: 700; padding: 2px 9px; border-radius: 999px; } .c02-pri.now { background: #ff8d7e; color: #2a1410; } .c02-pri.soon { background: #f3b64f; color: #2a1d05; } .c02-pri.done { background: #5fd493; color: #0f2a1a; } .c02-pri.later { background: #c4cad3; color: #20242a; }
.c02-count { display: inline-grid; place-items: center; min-width: 24px; height: 24px; padding: 0 6px; border-radius: 12px; background: #eceff3; color: #20242a; font-size: 13px; font-weight: 700; }
.c02-m-opts li { padding: 3px 0; border-top: 1px solid #3a414b; color: var(--rf-fg); } .c02-m-opts li span { color: var(--rf-muted); }
.c02-mono-row .rf-skill-mono { min-width: 24px; height: 24px; }
.c02-mini .is-available .rf-skill-mono { box-shadow: inset 0 0 0 1.5px #8d97a4; color: #c4cad3; }
.c02-chips span { font: 12px/1.4 var(--rf-mono); padding: 1px 6px; border-radius: 4px; background: #2f353d; color: #dfe4ea; white-space: nowrap; }
.c02-chips span.is-off { display: none; } .c02-chips span.c02-more { background: #dfe4ea; color: #1d2128; font-weight: 700; }
.c02-chips span.pl { background: none; box-shadow: inset 0 0 0 1px #6b747f; color: #a6afbb; } .c02-chips span.a { box-shadow: inset 2px 0 0 #5fd493; }
.c02-unread { display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: #ff74a8; margin-right: 7px; }
.c02-bars { display: inline-flex; gap: 2px; vertical-align: 0; margin: 0 6px 0 4px; } .c02-bars i { width: 6px; height: 11px; border-radius: 1px; background: #3a414b; } .c02-bars i.on { background: #dfe4ea; }
.c02-tl code, .c02-fl code { font-size: 12px; overflow: hidden; text-overflow: ellipsis; } .c02-fl li { display: flex; justify-content: space-between; gap: 8px; } .c02-fl span { color: var(--rf-muted); white-space: nowrap; } .c02-msteps li { display: flex; gap: 8px; align-items: baseline; color: var(--rf-muted); } .c02-msteps li b { width: 16px; font-weight: 700; } .c02-msteps li.s-done { color: var(--rf-fg); } .c02-msteps li.s-current, .c02-msteps li.s-stopped { color: var(--rf-fg); font-weight: 700; }
.c02-msteps li.s-current b { color: #7ab7ff; } .c02-msteps li.s-stopped b { color: #ff8d7e; }
.c02-mini .rf-skill { font-size: 12px; } .c02-mini .c02-flex .rf-skill { padding: 2px 8px 2px 3px; } .c02-mini .c02-flex .rf-skill-mono { min-width: 20px; height: 20px; } .c02-mini .rf-skill.is-applied { color: var(--rf-fg); } .c02-mini .rf-skill-name { white-space: nowrap; }

/* overview info cell */
.c02-info { position: absolute; left: 0; top: 0; width: 0; height: 0; opacity: 0; visibility: hidden; padding: 20px; border: 2px dashed #6a727e; border-radius: 12px; color: #d4d9e0; overflow: hidden; transition: opacity .3s, left .44s var(--e), top .44s var(--e), width .44s var(--e), height .44s var(--e); }
.c02-ovw .c02-info { opacity: 1; visibility: visible; } .c02-info h3 { font-size: 18px; font-weight: 700; margin-bottom: 8px; color: #fff; } .c02-info p { color: #b6bdc8; margin-bottom: 14px; font-size: 13.5px; }
.c02-info li { display: flex; align-items: center; gap: 8px; margin: 7px 0; font-size: 13.5px; } .c02-info li kbd { flex: none; }

/* full faces: shared type */
.c02-full { font-size: 13.5px; line-height: 1.45; padding: 0; }
.c02-full h3 { font-size: 13px; font-weight: 700; padding-bottom: 5px; margin: 0 0 9px; border-bottom: 2px solid #1d2128; }
.c02-full p { margin: 0 0 7px; } .c02-full .mu, .c02-full .rf-metric-l { color: var(--rf-muted); }
.c02-pad { padding: 18px 22px 22px; }
.c02-full .c02-lead { font-size: 24px; line-height: 1.2; font-weight: 700; margin: 0 0 6px; border: 0; padding: 0; }
.c02-kick { color: var(--rf-muted); font-size: 12.5px; margin-bottom: 4px !important; overflow-wrap: anywhere; }
.c02-sec { min-width: 0; } .c02-sec + .c02-sec { margin-top: 16px; }
.c02-btn { display: inline-flex; align-items: center; gap: 7px; height: 32px; padding: 0 13px; border-radius: 8px; background: #20242a; color: #fff; font-size: 13px; font-weight: 700; white-space: nowrap; }
.c02-btn:hover { background: #3b4048; } .c02-btn.ghost { background: transparent; color: #20242a; box-shadow: inset 0 0 0 1.5px #20242a; padding: 0 9px; } .c02-btn.ghost:hover { background: #fff; }
.c02-btn.ghost.on, .c02-btn.ghost.on:hover { background: #d6336c; color: #fff; box-shadow: none; } .c02-btn.sm { height: 28px; font-size: 12.5px; }
.t-live { --tc: #1f5fbf; } .t-ok { --tc: #1f7a49; } .t-stop { --tc: #b3382c; } .t-warn { --tc: #8f5b00; }

/* run */
.c02-run { display: grid; grid-template-columns: minmax(0, 1fr); gap: 18px; min-height: 100%; box-sizing: border-box; align-content: space-between; }
.c02-run-h { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; align-items: start; } .c02-run-h > *, .c02-run-c > * { min-width: 0; } .c02-sent { font-size: 15px; margin: 0 !important; overflow-wrap: anywhere; } .c02-cause { color: var(--rf-bad); font-weight: 700; margin: 6px 0 0 !important; }
.c02-tc { display: grid; justify-items: start; gap: 2px; padding: 10px 16px 9px; border-radius: 8px; background: #20242a; color: #7ab7ff; width: max-content; }
.c02-tc.t-ok { color: #5fd493; } .c02-tc.t-stop { color: #ff8d7e; }
.c02-tc-n { font-size: 46px; line-height: 1; font-weight: 700; font-variant-numeric: tabular-nums; letter-spacing: .02em; } .c02-tc-l { font-size: 12.5px; color: #c4cad3; }
.c02-rail { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; } .c02-rail li { display: grid; grid-template-columns: 28px minmax(0, 1fr); gap: 0 9px; align-content: start; padding-top: 9px; border-top: 4px solid #c3cad3; }
.c02-rail li.s-done { border-top-color: #25a35f; } .c02-rail li.s-current { border-top-color: #2f7bff; } .c02-rail li.s-stopped { border-top-color: #e0483a; }
.c02-rn { grid-row: span 2; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; font-size: 13px; font-weight: 700; box-shadow: inset 0 0 0 2px #aab2bd; color: #545d6a; }
.c02-rail li.s-done .c02-rn { background: #1f7a49; box-shadow: none; color: #fff; } .c02-rail li.s-current .c02-rn { background: #1f5fbf; box-shadow: none; color: #fff; } .c02-rail li.s-stopped .c02-rn { background: #b3382c; box-shadow: none; color: #fff; }
.c02-rail b { font-size: 14px; line-height: 26px; } .c02-rail li > span:last-child { grid-column: 2; font-size: 12.5px; color: var(--rf-muted); line-height: 1.35; }
.c02-rail li.s-pending b, .c02-rail li.s-notreached b { color: var(--rf-muted); }
.c02-band { display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(min(330px, 100%), 1fr)); } .c02-band:empty { display: none; }
.c02-go { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 14px; padding: 10px 12px 10px 14px; border-radius: 8px; background: #fff; box-shadow: inset 4px 0 0 #1d2128; }
.c02-go > div { display: grid; min-width: 0; flex: 1 1 190px; } .c02-go b { font-size: 14px; overflow-wrap: anywhere; } .c02-go > div span { overflow-wrap: anywhere; color: var(--rf-muted); font-size: 12.5px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.c02-go-b { display: flex; flex-wrap: wrap; gap: 6px; flex: 0 1 auto; min-width: 0; }
.c02-run-c { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; align-items: start; } .c02-run-c > .c02-sec + .c02-sec { margin-top: 0; } .c02-nums { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0 22px; } .c02-sh { font-size: 12.5px; font-weight: 700; color: var(--rf-muted); margin: 0 0 2px !important; } .c02-dna .c02-sh { font-size: 12px; font-weight: 500; margin: 0 !important; }
.c02-last { font-weight: 700; overflow-wrap: anywhere; } .c02-last time, .c02-ev time { font-variant-numeric: tabular-nums; color: var(--rf-muted); margin-right: 6px; font-weight: 700; }
.c02-ev li { display: grid; grid-template-columns: 46px minmax(0, 1fr); overflow-wrap: anywhere; padding: 4px 0; border-top: 1px solid #d0d6de; font-size: 13px; } .c02-ev time { font-weight: 500; }
.c02-older { overflow-wrap: anywhere; padding: 11px 13px; border-radius: 8px; box-shadow: inset 0 0 0 1.5px #aab2bd; background: transparent; } .c02-older b { font-size: 14.5px; }
.c02-mini7 { display: flex; gap: 3px; margin: 8px 0; } .c02-mini7 i { flex: 1; height: 7px; border-radius: 2px; background: #c3cad3; } .c02-mini7 i.done { background: #25a35f; } .c02-mini7 i.stopped { background: #e0483a; }
@container c02m (min-width: 760px) {
  .c02-run-h { grid-template-columns: minmax(0, 1fr) auto; gap: 24px; } .c02-rail { grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 12px; }
  .c02-run-c { grid-template-columns: minmax(0, .95fr) minmax(0, 1.5fr) minmax(0, 1.05fr); } .c02-nums { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
}
@container c02m (max-height: 540px) { .c02-rail li.s-done > span:last-child, .c02-kick { display: none; } .c02-run { gap: 13px; } .c02-pad { padding-top: 14px; } }
@container c02m (max-width: 759px) { .c02-rail li { padding-top: 7px; border-top-width: 3px; } .c02-tc-n { font-size: 38px; } }

/* evidence */
.c02-ev-v { display: flex; flex-direction: column; height: 100%; min-height: 0; }
.c02-verdict { flex: none; display: flex; align-items: center; gap: 12px 24px; flex-wrap: wrap; padding: 11px 22px; background: #fff; box-shadow: inset 6px 0 0 var(--tc, #545d6a); }
.c02-verdict b { font-size: 16px; } .c02-verdict span { color: var(--rf-muted); font-size: 13px; }
.c02-tabs { flex: none; display: flex; gap: 4px; padding: 10px 18px 0; border-bottom: 2px solid #1d2128; } .c02-tabs button { padding: 7px 13px; font-weight: 700; font-size: 13px; border-radius: 7px 7px 0 0; color: var(--rf-muted); }
.c02-tabs button[aria-selected="true"] { background: #1d2128; color: #fff; } .c02-tabs button:hover:not([aria-selected="true"]) { background: #fff; }
.c02-ecols { flex: 1; min-height: 0; position: relative; } .c02-ecol { position: absolute; inset: 0; overflow: auto; padding: 16px 20px 20px; display: none; }
.c02-ev-v[data-tab="checks"] [data-col="checks"], .c02-ev-v[data-tab="diff"] [data-col="diff"], .c02-ev-v[data-tab="proof"] [data-col="proof"] { display: block; }
.c02-two { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 10px; margin-bottom: 12px; } .c02-fig { padding: 9px 12px; border-radius: 8px; background: #fff; display: grid; gap: 1px; } .c02-fig span { font-size: 12.5px; color: var(--rf-muted); }
.c02-fig b { font-size: 26px; line-height: 1.1; font-variant-numeric: tabular-nums; } .c02-fig.t-ok b { color: #1f7a49; } .c02-fig.is-na { background: transparent; box-shadow: inset 0 0 0 1.5px #aab2bd; } .c02-fig.is-na b { font-size: 17px; line-height: 1.6; color: var(--rf-muted); }
.c02-hl { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; padding: 7px 10px; border-radius: 8px; background: #fff; box-shadow: inset 4px 0 0 #d6336c; font-size: 13px; }
.c02-ecol[data-col="proof"] code { overflow-wrap: anywhere; } .c02-ba { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; } .c02-ba > div { padding: 9px 12px; border-radius: 8px; background: #fff; } .c02-ba .bad { box-shadow: inset 4px 0 0 #b3382c; } .c02-ba .good { box-shadow: inset 4px 0 0 #1f7a49; } .c02-ba .none { background: transparent; box-shadow: inset 0 0 0 1.5px #aab2bd; }
.c02-ba b { display: block; font-size: 13px; } .c02-ba div div { font-size: 13px; }
@container c02m (min-width: 1180px) {
  .c02-tabs { display: none; } .c02-ecols { display: grid; grid-template-columns: minmax(330px, .8fr) minmax(0, 1.5fr) minmax(330px, .85fr); } .c02-ecol { position: static; display: block !important; border-left: 1px solid #cfd5dd; } .c02-ecol:first-child { border-left: 0; }
}

/* decisions */
.c02-dec { display: grid; grid-template-columns: minmax(0, 1fr); gap: 26px; min-height: 100%; box-sizing: border-box; } .c02-dec > * { min-width: 0; }
.c02-dec-a { display: flex; flex-direction: column; } .c02-dec-a > * { align-self: stretch; } .c02-dec-a > .c02-pill { align-self: flex-start; } .c02-dec-a .c02-band { margin-top: auto; padding-top: 18px; } .c02-dec .rf-checklist span, .c02-dec .rf-answered, .c02-dec p.mu { overflow-wrap: anywhere; }
.c02-dq { font-size: 26px; line-height: 1.22; font-weight: 700; margin: 8px 0 10px !important; max-width: 30ch; overflow-wrap: anywhere; } .c02-dq.is-done { font-size: 20px; font-weight: 500; color: var(--rf-muted); }
.c02-pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12.5px; font-weight: 700; background: #20242a; color: #fff; } .c02-pill.now { background: #b3382c; } .c02-pill.soon { background: #8f5b00; } .c02-pill.later { background: #545d6a; } .c02-pill.done { background: #d6dbe2; color: #2f3742; box-shadow: inset 0 0 0 1.5px #98a1ad; }
.c02-dec .rf-options { gap: 8px; } .c02-dec .rf-opt { padding: 11px 14px; border-radius: 9px; } .c02-dec .rf-opt:hover { border-color: #d6336c; }
.c02-dec .rf-checklist { margin: 12px 0 14px; } .c02-qrow { padding: 12px 0; border-top: 1px solid #c4cbd4; } .c02-qrow b { display: block; font-size: 14.5px; margin: 4px 0 3px; overflow-wrap: anywhere; }
.c02-opts { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
@container c02m (min-width: 760px) { .c02-dec { grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); } .c02-dec-a .rf-options { grid-template-columns: repeat(3, 1fr); } .c02-dec-a .rf-opt { align-content: start; } }

/* project */
.c02-proj { display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; align-items: start; } .c02-proj > * { min-width: 0; } .c02-proj li, .c02-proj p { overflow-wrap: anywhere; } .c02-proj h3 + h3 { margin-top: 16px; }
.c02-proj ul.dots { list-style: none; } .c02-proj ul.dots li { position: relative; padding: 3px 0 3px 20px; } .c02-proj ul.dots li::before { content: ""; position: absolute; left: 1px; top: 8px; width: 9px; height: 9px; border-radius: 2px; box-shadow: inset 0 0 0 1.5px #545d6a; }
.c02-note { display: grid; grid-template-columns: 92px minmax(0, 1fr); overflow-wrap: anywhere; gap: 10px; padding: 7px 0; border-top: 1px solid #cfd5dd; } .c02-note span.src { grid-column: 2; font-size: 12.5px; color: var(--rf-muted); margin-top: -4px; }
.c02-k { display: inline-block; height: 21px; padding: 0 8px; border-radius: 4px; font-size: 12px; font-weight: 700; line-height: 21px; text-align: center; background: #d6dbe2; color: #3a424e; } .c02-k.fact { background: #cfe9d9; color: #14502f; }
.c02-k.hypothesis { background: transparent; box-shadow: inset 0 0 0 1.5px #8f5b00; color: #6f4600; } .c02-k.rejected { background: #f3d4cf; color: #7a2218; }
.c02-note.hyp { font-style: italic; }
.c02-file { display: grid; grid-template-columns: 22px minmax(0, 1fr) auto; gap: 6px; align-items: baseline; padding: 3px 0; font-size: 13px; border-top: 1px solid #d5dae1; } .c02-file code { font-size: 12.5px; overflow-wrap: anywhere; }
.c02-file i { font-style: normal; font-weight: 700; font-size: 12px; text-align: center; border-radius: 3px; background: #d6dbe2; } .c02-file.A i { background: #cfe9d9; color: #14502f; } .c02-file.pl { color: var(--rf-muted); } .c02-file.pl i { background: transparent; box-shadow: inset 0 0 0 1px #8b94a1; }
.c02-file.u { color: var(--rf-muted); } .c02-file em { font-style: normal; color: var(--rf-muted); font-size: 12.5px; }
@container c02m (min-width: 900px) { .c02-proj { grid-template-columns: minmax(0, 1.1fr) minmax(0, 1.2fr) minmax(0, 1fr); gap: 28px; } }

/* skills */
.c02-sk { display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; align-items: start; } .c02-sk > * { min-width: 0; } .c02-foot { border-collapse: collapse; font-size: 12.5px; } .c02-foot th, .c02-foot td { padding: 5px 10px; border-top: 1px solid #cfd5dd; text-align: center; } .c02-foot thead th { border-top: 0; padding-bottom: 4px; } .c02-foot thead .rf-skill-mono { width: 24px; height: 24px; } .c02-foot tbody th { text-align: left; font-weight: 700; white-space: nowrap; } .c02-sq { display: inline-grid; place-items: center; min-width: 22px; height: 22px; border-radius: 5px; background: #20242a; color: #fff; font-weight: 700; } .c02-sq.f { background: #d6336c; } .c02-foot code { font-size: 12.5px; } .c02-skrow { display: grid; grid-template-columns: 30px minmax(0, 1fr) auto; gap: 4px 12px; align-items: start; padding: 10px 0; border-top: 1px solid #cfd5dd; }
.c02-skrow > .rf-skill { padding: 0; border: 0; background: none; grid-row: span 2; } .c02-skrow .rf-skill-mono { width: 28px; height: 28px; font-size: 12px; }
.c02-skrow .is-available .rf-skill-mono { box-shadow: inset 0 0 0 1.5px #8b94a1; color: #545d6a; } .c02-skname { font-weight: 700; font-size: 14.5px; text-decoration: underline; text-decoration-color: #aab2bd; text-underline-offset: 3px; text-align: left; }
.c02-skrow p { grid-column: 2; margin: 0 !important; color: var(--rf-muted); font-size: 13px; overflow-wrap: anywhere; } .c02-skact { grid-column: 3; grid-row: 1 / span 2; display: flex; gap: 6px; align-items: start; }
@container c02m (min-width: 900px) { .c02-sk { grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: 30px; } }
@container c02m (max-width: 620px) { .c02-skrow { grid-template-columns: 30px minmax(0, 1fr); } .c02-skact { grid-column: 2; grid-row: auto; flex-wrap: wrap; margin-top: 4px; } .c02-foot th, .c02-foot td { padding: 5px 4px; } .c02-foot { width: 100%; } .c02-dq { font-size: 21px; } .c02-full .c02-lead { font-size: 21px; } }

/* model */
.c02-model { display: flex; flex-direction: column; min-height: 100%; box-sizing: border-box; }
.c02-mfoot { display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; margin-top: auto; padding-top: 22px; } .c02-mfoot > * { min-width: 0; } @container c02m (min-width: 760px) { .c02-mfoot { grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 40px; } } .c02-strips { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; } .c02-strip { display: flex; flex-direction: column; gap: 8px; padding: 13px 14px 14px; border-radius: 8px; background: #fff; }
.c02-strip.is-next { box-shadow: inset 0 0 0 2px #1d2128; } .c02-strip h4 { margin: 0; font-size: 20px; line-height: 1.15; } .c02-roles { display: flex; gap: 5px; flex-wrap: wrap; min-height: 22px; }
.c02-role { font-size: 12px; font-weight: 700; padding: 1px 8px; border-radius: 999px; background: #d6dbe2; color: #2f3742; } .c02-role.w { background: #1d2128; color: #fff; } .c02-role.r { background: #d6336c; color: #fff; }
.c02-meter { display: flex; gap: 14px; } .c02-meter div { display: grid; justify-items: center; gap: 4px; font-size: 12.5px; color: var(--rf-muted); } .c02-meter .col { display: flex; flex-direction: column-reverse; gap: 3px; }
.c02-meter .col i { width: 26px; height: 10px; border-radius: 2px; background: #d6dbe2; } .c02-meter .col i.on { background: #1d2128; }
.c02-strip p { margin: 0 !important; font-size: 13px; } .c02-strip .rf-pop-btn { margin-top: auto; height: 32px; font-weight: 700; flex: none; } .c02-strip .rf-pop-btn[aria-disabled="true"] { opacity: .55; }
.c02-strip.is-next .rf-pop-btn { background: #1d2128; color: #fff; border-color: #1d2128; }
@container c02m (min-width: 760px) { .c02-strips { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
@container c02m (max-width: 759px) { .c02-strips { grid-template-columns: minmax(0, 1fr); } }

/* chat */
.c02-chat { display: grid; grid-template-columns: minmax(0, 1fr); gap: 22px; height: 100%; padding: 16px 22px 18px; } .c02-chat-main { display: grid; grid-template-rows: minmax(0, 1fr) auto; gap: 10px; min-height: 0; } .c02-thr { overflow: auto; padding-right: 6px; align-content: end; display: grid; }
.c02-thr .rf-thread { gap: 10px; max-width: 780px; } .c02-thr .rf-msg p { font-size: 14px; background: #fff; } .c02-thr .rf-msg.from-you p { background: #1d2128; color: #fff; }
.c02-chat .rf-chatform input { background: #fff; padding: 9px 12px; } .c02-chat .rf-sendbtn { background: #1d2128; width: 40px; }
.c02-chat-aside { display: none; } .c02-q { display: block; width: 100%; padding: 9px 12px; margin-bottom: 7px; border-radius: 8px; background: #fff; font-weight: 700; font-size: 13.5px; } .c02-q:hover { box-shadow: inset 0 0 0 2px #d6336c; }
@container c02m (min-width: 900px) { .c02-chat { grid-template-columns: minmax(0, 1fr) 300px; } .c02-chat-aside { display: block; } }

/* tall stage (1440x900 reference): scale the main read-out up, secondary blocks stay anchored to the bottom */
@container c02m (min-height: 560px) and (min-width: 760px) {
  .c02-dec-a .c02-dq { font-size: 32px; max-width: 24ch; } .c02-dec-a .rf-checklist li { font-size: 14.5px; } .c02-dec-a .rf-checklist { gap: 7px; margin: 16px 0 18px; } .c02-dec-a .rf-opt { padding: 16px 16px 18px; } .c02-dec-a .rf-opt-l { font-size: 16px; } .c02-dec-a .rf-opt-l em { display: block; margin: 1px 0 0; } .c02-dec-a .rf-opt-h { font-size: 13.5px; } .c02-dec-a .c02-dq.is-done { font-size: 24px; }
  .c02-model .c02-lead { font-size: 22px; } .c02-model .c02-strips { gap: 16px; } .c02-model .c02-strip { padding: 18px 18px 18px; gap: 11px; } .c02-model .c02-strip h4 { font-size: 26px; } .c02-model .c02-meter .col i { height: 15px; } .c02-model .c02-strip p { font-size: 13.5px; }
}
@container rf (max-width: 1250px) { .c02-brand small, .c02-brand i, .c02-brand b { display: none; } .c02-tb span { display: none; } .c02-tb { padding: 0 10px; } .c02-read { gap: 11px; padding: 0 11px; } .c02-need { flex-basis: 380px; } }
`,
  mount: function (root, ctx) {
    var esc = ctx.esc, ui = ctx.ui, icon = ctx.icon;
    var IDS = ['run', 'evidence', 'decisions', 'project', 'skills', 'model', 'chat'];
    var META = { run: { label: 'Active run', key: '1' }, evidence: { label: 'Evidence', key: '2' }, decisions: { label: 'Decisions', key: '3' }, project: { label: 'Project', key: '4' }, skills: { label: 'Skills', key: '5' }, model: { label: 'Model', key: '6' }, chat: { label: 'Chat', key: '7' } };
    var HOME_DOCK = ['evidence', 'decisions', 'project', 'skills', 'model', 'chat'];
    var st = { stage: 'run', pin: null, dock: HOME_DOCK.slice(), pinSlot: 0, hist: [], overview: false };
    var ux = { tab: 'checks', focus: '', seen: 2, scen: '' };
    var mon = {}, T = {};

    /* ---------- shell ---------- */
    root.innerHTML = '<header class="c02-top"><div class="c02-brand"><b>RockFlow</b><i></i><span class="c02-t-proj"></span><small class="c02-t-base"></small></div>' +
      '<div class="c02-read"><span class="c02-t-status"></span><span class="c02-t-step" data-rf="step"></span><span class="c02-t-clock" data-rf="elapsed"></span></div><span class="c02-sp"></span><span class="c02-t-model"></span>' +
      '<div class="c02-need"><button type="button" class="c02-need-main" data-rf="decision" data-c02-go="decisions"></button><button type="button" class="c02-need-pin" data-c02-pin="decisions" title="Pin Decisions beside the stage" aria-label="Pin Decisions beside the stage">' + icon('pin', 16) + '</button></div>' +
      '<button type="button" class="c02-tb c02-t-all" data-c02-all title="Show every module at once (A)" aria-pressed="false">' + icon('grid', 16) + '<span>All modules</span></button>' +
      '<button type="button" class="c02-tb c02-t-home" data-c02-home title="Active run on stage, nothing pinned (H)">' + icon('home', 16) + '<span>Home</span></button></header>' +
      '<div class="c02-felt" aria-hidden="true"><svg><filter id="c02-grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 .07 0"/></filter><rect width="100%" height="100%" filter="url(#c02-grain)"/></svg></div>' +
      '<div class="c02-wall">' + IDS.map(function (id) {
        return '<section class="c02-mon" data-mod="' + id + '" aria-label="' + META[id].label + '"><button type="button" class="c02-hit" data-c02-go="' + id + '"' + (id === 'evidence' ? ' data-rf-open="evidence"' : '') + ' aria-label="Put ' + META[id].label + ' on the stage" title="Put ' + META[id].label + ' on the stage (' + META[id].key + ')"></button><div class="c02-bez"><i class="c02-lamp"></i><h2 class="c02-ttl" tabindex="-1">' + META[id].label + '</h2><span class="c02-tag"></span><kbd title="Press ' + META[id].key + ' to put ' + META[id].label + ' on the stage">' + META[id].key + '</kbd><span class="c02-acts"></span></div>' +
          '<div class="c02-scr"><div class="c02-mini"></div><div class="c02-full"></div></div></section>';
      }).join('') + '<div class="c02-info"><h3>All modules</h3><p>Every monitor at once. Pick one to put it on the stage; the rest return to the dock.</p><ul><li><kbd>1</kbd> to <kbd>7</kbd> put a module on stage</li><li><kbd>P</kbd> pin or unpin beside the stage</li><li><kbd>H</kbd> back home to Active run</li><li><kbd>Esc</kbd> step back one level</li></ul></div></div>';
    var wall = root.querySelector('.c02-wall'), info = root.querySelector('.c02-info');
    IDS.forEach(function (id) {
      var el = root.querySelector('.c02-mon[data-mod="' + id + '"]');
      mon[id] = { el: el, lamp: el.querySelector('.c02-lamp'), ttl: el.querySelector('.c02-ttl'), tag: el.querySelector('.c02-tag'), acts: el.querySelector('.c02-acts'), mini: el.querySelector('.c02-mini'), full: el.querySelector('.c02-full'), hit: el.querySelector('.c02-hit') };
    });
    ['status', 'step', 'clock', 'model', 'proj', 'base', 'all', 'home'].forEach(function (k) { T[k] = root.querySelector('.c02-t-' + k); });
    T.need = root.querySelector('.c02-need'); T.needMain = root.querySelector('.c02-need-main'); T.needPin = root.querySelector('.c02-need-pin');

    /* ---------- small helpers ---------- */
    /* Replaces markup only when it changed, and puts keyboard focus back on the same control (matched by its data-* attributes). */
    function setHtml(el, html) {
      if (el.__h === html) return false;
      var sr = root.getRootNode(), ae = sr && sr.activeElement, sig = '';
      if (ae && el.contains(ae)) sig = Array.prototype.filter.call(ae.attributes, function (a) { return /^data-/.test(a.name); }).map(function (a) { return '[' + a.name + '="' + String(a.value).replace(/"/g, '') + '"]'; }).join('');
      el.__h = html; el.innerHTML = html;
      if (sig) { var n = el.querySelector(sig); if (n) { try { n.focus({ preventScroll: true }); } catch (e) { /* ignore */ } } }
      return true;
    }
    function placeOf(id) { return st.overview ? 'grid' : (id === st.stage ? 'stage' : (id === st.pin ? 'pin' : 'dock')); }
    function open(id) { return id === st.stage || id === st.pin; }
    function pendingList(v) { return v.decisions.filter(function (d) { return d.pending; }); }
    function stepText(v) { return (v.run.status === 'interrupted' ? 'Stopped at step ' : 'Step ') + v.run.stepNo + ' of 7 · ' + v.run.step.short; }
    function unread(v) { return Math.max(0, v.chat.messages.length - ux.seen); }
    function lampOf(id, v) {
      if (id === 'run') return v.tone;
      if (id === 'evidence') return v.scenario === 'ready' ? (v.evidence.review.caveat ? 'warn' : 'ok') : (v.scenario === 'interrupted' ? 'stop' : 'warn');
      if (id === 'decisions') { var p = pendingList(v); return !p.length ? 'ok' : (p[0].blocking ? 'stop' : 'warn'); }
      if (id === 'chat') return unread(v) > 0 ? 'acc' : 'off';
      return 'off'; /* project, skills and model hold no state to verify, so their lamp stays unlit */
    }
    function needLabel(d) { return d.blocking ? 'Needs you now' : (d.priority === 'soon' ? 'Needs you soon, not blocking' : 'Waiting for you, no rush'); }
    function basename(p) { return p.split('/').pop(); }
    function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="c02-bars" aria-label="' + n + ' of 5">' + o + '</span>'; }
    function sec(title, body) { return '<section class="c02-sec"><h3>' + title + '</h3>' + body + '</section>'; }

    /* ---------- arrangement rules ---------- */
    function setStage(id) {
      if (id === st.stage) return;
      var k = st.dock.indexOf(id);
      st.hist.push(st.stage);
      if (k >= 0) st.dock[k] = st.stage; else if (id === st.pin) st.pin = st.stage;
      st.stage = id;
    }
    function pickPrev() {
      for (var i = st.hist.length - 1; i >= 0; i--) if (st.dock.indexOf(st.hist[i]) >= 0) return st.hist[i];
      var pref = st.stage === 'run' ? ['evidence', 'decisions'] : ['run', 'evidence'];
      for (var j = 0; j < pref.length; j++) if (st.dock.indexOf(pref[j]) >= 0) return pref[j];
      return st.dock[0];
    }
    function togglePin(id) {
      var k;
      if (id === st.pin) { st.dock.splice(Math.min(st.pinSlot, st.dock.length), 0, id); st.pin = null; return; }
      if (id === st.stage) {
        var prev = pickPrev(); k = st.dock.indexOf(prev);
        if (st.pin) st.dock[k] = st.pin; else st.dock.splice(k, 1);
        st.pinSlot = k; st.pin = id; st.stage = prev; return;
      }
      k = st.dock.indexOf(id);
      if (st.pin) st.dock[k] = st.pin; else st.dock.splice(k, 1);
      st.pinSlot = k; st.pin = id;
    }
    function home() { st.stage = 'run'; st.pin = null; st.dock = HOME_DOCK.slice(); st.hist = []; st.overview = false; }
    function go(id, kbd) { st.overview = false; setStage(id); commit(kbd); }
    function commit(focusStage) {
      render(ctx.view());
      if (focusStage && !ctx.static && !st.overview) { try { mon[st.stage].ttl.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
    }

    /* ---------- geometry: every monitor gets a rect; CSS transitions do the swap ---------- */
    function rects() {
      var S = ctx.size(), W = S.w, H = S.h, TB = 54, P = 12, G = 10, top = TB + 10, out = {};
      if (!W || !H) return null;
      if (st.overview) {
        var cw = (W - 2 * P - 3 * G) / 4, ch = (H - top - P - G) / 2;
        IDS.forEach(function (id, i) { out[id] = { x: P + (i % 4) * (cw + G), y: top + Math.floor(i / 4) * (ch + G), w: cw, h: ch }; });
        out.info = { x: P + 3 * (cw + G), y: top + ch + G, w: cw, h: ch };
        return out;
      }
      var DH = Math.max(132, Math.min(176, Math.round(H * 0.19))), dockY = H - P - DH, stageH = dockY - G - top, avail = W - 2 * P;
      var pinW = st.pin ? Math.max(340, Math.round((avail - G) * 0.3)) : 0, stageW = st.pin ? avail - G - pinW : avail;
      out[st.stage] = { x: P, y: top, w: stageW, h: stageH };
      if (st.pin) out[st.pin] = { x: P + stageW + G, y: top, w: pinW, h: stageH };
      var n = st.dock.length, tw = (avail - (n - 1) * G) / n;
      st.dock.forEach(function (id, k) { out[id] = { x: P + k * (tw + G), y: dockY, w: tw, h: DH }; });
      out.info = { x: W - P - 40, y: dockY, w: 40, h: DH };
      return out;
    }
    function px(el, r) { el.style.left = r.x + 'px'; el.style.top = r.y + 'px'; el.style.width = r.w + 'px'; el.style.height = r.h + 'px'; }
    function applyLayout(instant) {
      var R = rects(); if (!R) return;
      if (instant) root.classList.add('c02-instant');
      root.classList.toggle('c02-ovw', st.overview);
      IDS.forEach(function (id) {
        var m = mon[id], pl = placeOf(id), face = (pl === 'stage' || pl === 'pin') ? 'full' : 'mini', was = m.el.getAttribute('data-face');
        px(m.el, R[id]);
        m.el.setAttribute('data-place', pl); m.el.setAttribute('data-face', face);
        m.el.style.zIndex = id === st.stage && !st.overview ? 4 : (id === st.pin && !st.overview ? 3 : 1);
        m.hit.tabIndex = face === 'mini' ? 0 : -1;
        if (face === 'full') m.full.removeAttribute('data-gone');
        else if (!was) m.full.setAttribute('data-gone', '');
        else if (was === 'full') ctx.after(380, function () { if (m.el.getAttribute('data-face') === 'mini') m.full.setAttribute('data-gone', ''); });
        var real = id === st.stage ? 'stage' : (id === st.pin ? 'pin' : 'dock');
        m.tag.textContent = real === 'stage' ? 'On stage' : (real === 'pin' ? 'Pinned' : '');
        var L = META[id].label;
        setHtml(m.acts, real === 'pin' && !st.overview ?
          '<button type="button" class="c02-ib on" data-c02-pin="' + id + '" title="Release the pin (P)">' + icon('pin', 14) + 'Unpin</button><button type="button" class="c02-ib" data-c02-go="' + id + '" title="Swap with the stage">' + icon('expand', 14) + 'To stage</button>' :
          (real === 'stage' && !st.overview ? '<button type="button" class="c02-ib" data-c02-pin="' + id + '" title="Pin ' + L + ' beside the stage (P)">' + icon('pin', 14) + 'Pin beside</button>' :
            '<button type="button" class="c02-ib' + (real === 'pin' ? ' on' : '') + '" data-c02-pin="' + id + '" aria-label="' + (real === 'pin' ? 'Unpin ' : 'Pin ') + L + ' beside the stage" title="' + (real === 'pin' ? 'Release the pin' : 'Pin beside the stage') + '">' + icon('pin', 14) + '</button>'));
      });
      px(info, R.info);
      T.all.setAttribute('aria-pressed', String(st.overview));
      var atHome = st.stage === 'run' && !st.pin && !st.overview;
      T.home.classList.toggle('is-home', atHome);
      if (atHome) T.home.setAttribute('aria-current', 'page'); else T.home.removeAttribute('aria-current');
      T.needPin.classList.toggle('on', st.pin === 'decisions');
      if (instant) { void root.offsetWidth; root.classList.remove('c02-instant'); }
    }

    /* ---------- mini faces (live) ---------- */
    function evRows(v) {
      var e = v.evidence, c = e.checks.candidate;
      return [
        { k: 'Checks', led: c.status === 'pass' ? 'pass' : (c.status === 'not_run' ? 'bad' : 'off'), t: c.status === 'pass' ? c.passed + ' of ' + c.total + ' pass' : (c.status === 'not_run' ? 'Never finished' : 'Not run yet'), s: c.status === 'pass' ? c.passed + '/' + c.total + ' pass' : (c.status === 'not_run' ? 'Unfinished' : 'Not run yet') },
        { k: 'Proof', led: e.proof.status === 'demonstrated' ? 'pass' : 'half', t: e.proof.statusLabel },
        { k: 'Review', led: e.review.status === 'not_started' ? 'off' : 'half', t: e.review.status === 'not_started' ? 'Not started' : 'Passed, 1 caveat', s: e.review.status === 'not_started' ? 'Not started' : '1 caveat' }
      ];
    }
    var MINI = {
      run: function (v) {
        var r = v.run;
        return '<div class="c02-m-top"><span class="c02-m-st t-' + v.tone + '">' + esc(r.statusLabel) + '</span><span class="c02-tcs t-' + v.tone + '" data-rf="elapsed">' + esc(r.elapsedText) + '</span></div>' +
          '<div class="c02-seg">' + v.steps.map(function (s) { return '<i class="' + (s.state === 'done' || s.state === 'current' || s.state === 'stopped' ? s.state : '') + '"></i>'; }).join('') + '</div>' +
          '<p class="c02-m-l">' + esc(stepText(v)) + '</p><p class="c02-sub c02-y">' + esc(r.lastRecorded.at + ' ' + r.lastRecorded.text) + '</p>' +
          '<ol class="c02-x c02-msteps">' + v.steps.map(function (s) { return '<li class="s-' + s.state + '"><b>' + s.n + '</b>' + esc(s.label) + '</li>'; }).join('') + '</ol><p class="c02-xx c02-sub">Older run ' + esc(v.older.num) + ': ' + esc(v.older.statusLabel.toLowerCase()) + ' ' + esc(v.older.stoppedAgo) + ' at step ' + v.older.stepNo + '.</p>';
      },
      evidence: function (v) {
        var rows = evRows(v), dots = v.evidence.tests.map(function (t) { return '<i class="d-' + (t.candidate === 'pass' ? 'pass' : (t.candidate === 'not_run' ? 'bad' : 'off')) + '"></i>'; }).join('');
        return '<div class="c02-dots"><span class="c02-dd" aria-hidden="true">' + dots + '</span><span class="c02-dna" title="Coverage is unavailable: no coverage tool is configured"><i class="d-na" aria-hidden="true"></i><span class="c02-lg">coverage n/a</span><span class="c02-sh">n/a</span></span></div><ul class="c02-rows">' + rows.map(function (r) { return '<li><span class="c02-led l-' + r.led + '"></span><b>' + r.k + '</b>' + (r.s ? '<span class="c02-lg">' + esc(r.t) + '</span><span class="c02-sh">' + esc(r.s) + '</span>' : esc(r.t)) + '</li>'; }).join('') + '</ul>' +
          '<ul class="c02-x c02-rows c02-tl">' + v.evidence.tests.map(function (t) { return '<li><span class="c02-led l-' + (t.candidate === 'pass' ? 'pass' : (t.candidate === 'not_run' ? 'bad' : 'off')) + '"></span><code>' + esc(t.name.replace('test_', '')) + '</code></li>'; }).join('') + '</ul><p class="c02-xx c02-sub">8 key checks, then coverage: n/a, no coverage tool is configured.</p><p class="c02-xx c02-m-l">' + esc(v.evidence.verdict.text) + '</p>';
      },
      decisions: function (v) {
        var p = pendingList(v), d = p[0];
        if (!d) return '<div class="c02-m-top"><span class="c02-pri done">All answered</span></div><p class="c02-m-q">Nothing is waiting for you. These answers are simulated.</p>';
        return '<div class="c02-m-top"><span class="c02-pri ' + (d.blocking ? 'now' : (d.priority === 'soon' ? 'soon' : 'later')) + '">' + (d.blocking ? 'Needs you now' : (d.priority === 'soon' ? 'Needs you soon' : 'No rush')) + '</span><span class="c02-count" title="' + p.length + ' waiting">' + p.length + '</span></div>' +
          '<p class="c02-m-q">' + esc(d.question) + '</p><ul class="c02-x c02-m-opts">' + d.options.map(function (o) { return '<li>' + esc(o.label) + '</li>'; }).join('') + '</ul><p class="c02-xx c02-sub">Also waiting:</p><ul class="c02-xx c02-m-opts">' + p.slice(1).map(function (q) { return '<li>' + esc(q.question) + '</li>'; }).join('') + '</ul>';
      },
      model: function (v) {
        var m = v.models;
        return '<p class="c02-m-big">' + esc(m.active.name) + '</p><p class="c02-m-l">writes run ' + esc(v.run.num) + '</p><p class="c02-m-l">' + esc(m.reviewer.name) + ' reviews</p><p class="c02-y c02-sub">' + (m.changed ? 'Next run: ' + esc(m.next.name) : 'Next run: same model') + '</p>' +
          '<p class="c02-x c02-m-l">Speed' + bars(m.active.speed) + ' Depth' + bars(m.active.depth) + '</p><ul class="c02-x c02-m-opts">' + m.list.map(function (x) { return '<li>' + esc(x.name) + ' <span>' + (x.id === m.active.id ? 'writes this run' : (x.id === m.reviewer.id ? 'reviews this run' : 'available for the next run')) + '</span></li>'; }).join('') + '</ul><p class="c02-x c02-sub">' + esc(m.note) + '</p>';
      },
      skills: function (v) {
        function mono(s) { return '<button type="button" class="rf-skill sm ' + (s.applied ? 'is-applied' : 'is-available') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + (s.applied ? ', applied' : ', available') + '" title="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>'; }
        var a = v.skills.filter(function (s) { return s.applied; }), b = v.skills.filter(function (s) { return !s.applied; });
        return '<div class="c02-mono-row">' + a.map(mono).join('') + '</div><div class="c02-mono-row">' + b.map(mono).join('') + '</div><p class="c02-m-l">' + a.length + ' applied, ' + b.length + ' available</p>' +
          '<div class="c02-x c02-flex">' + v.skills.map(function (s) { return ui.skillChip(s); }).join('') + '</div>';
      },
      project: function (v) {
        var f = v.files.filter(function (x) { return x.status === 'M' || x.status === 'A' || x.status === 'planned'; });
        return '<p class="c02-m-big" style="font-size:17px">' + esc(v.project.name) + '</p><p class="c02-m-l">' + v.diff.totals.files + ' of 6 files written</p>' +
          '<div class="c02-chips">' + f.map(function (x) { return '<span data-f class="' + (x.status === 'planned' ? 'pl' : 'a') + '" title="' + esc(x.path) + '">' + esc(basename(x.path)) + '</span>'; }).join('') + '<span class="c02-more is-off"></span></div>' +
          '<ul class="c02-x c02-rows c02-fl">' + f.map(function (x) { return '<li><code>' + esc(x.path) + '</code> <span>' + (x.status === 'planned' ? 'planned' : '+' + x.add + ' \u2212' + x.del) + '</span></li>'; }).join('') + '</ul><p class="c02-xx c02-sub">' + esc(v.brief.goal) + '</p><p class="c02-xx c02-m-l">Base: main ' + esc(v.project.baseCommit) + ', ' + v.project.baseChecks + ' checks pass.</p>';
      },
      chat: function (v) {
        var ms = v.chat.messages, last = ms[ms.length - 1], un = unread(v);
        return '<div class="c02-m-top"><span>' + (un ? '<i class="c02-unread"></i>' : '') + '<b>' + (un ? un + ' new' : 'Closed') + '</b> <span class="c02-sub">' + esc(last.at) + '</span></span></div>' + ms.slice(-3, -1).map(function (m) { return '<p class="c02-x c02-sub"><b>' + (m.who === 'you' ? 'You' : 'RockFlow') + ' ' + esc(m.at) + ':</b> ' + esc(m.text) + '</p>'; }).join('') +
          '<p class="c02-m-l c02-clamp3">' + esc(last.text) + '</p>';
      }
    };

    /* Shows as many file chips as the tile can hold and turns the rest into one "+N" chip, so the chips always add up to the sentence above them. */
    function fitChips() {
      var box = mon.project.mini.querySelector('.c02-chips');
      if (!box) return;
      var list = Array.prototype.slice.call(box.querySelectorAll('span[data-f]')), more = box.querySelector('.c02-more'), i, first = -1;
      list.forEach(function (c) { c.classList.remove('is-off'); });
      more.classList.add('is-off');
      if (!box.clientHeight) return;
      function over(el) { return el.offsetTop + el.offsetHeight > box.clientHeight + 0.5; }
      for (i = 0; i < list.length; i++) if (over(list[i])) { first = i; break; }
      if (first < 0) return;
      for (i = first; i < list.length; i++) list[i].classList.add('is-off');
      var hidden = list.length - first;
      function mark() { more.textContent = '+' + hidden; more.title = hidden + ' more file' + (hidden > 1 ? 's' : '') + ', including files still planned'; more.classList.remove('is-off'); }
      mark();
      while (over(more) && first > 1) { first--; list[first].classList.add('is-off'); hidden++; mark(); }
    }

    /* ---------- full faces ---------- */
    function goCell(id, title, text, v) {
      var pl = placeOf(id); if (pl === 'stage') return '';
      var hook = id === 'evidence' ? ' data-rf-open="evidence"' : '';
      return '<div class="c02-go"><div><b>' + title + '</b><span>' + esc(text) + '</span></div><span class="c02-go-b"><button type="button" class="c02-btn sm" data-c02-go="' + id + '"' + hook + '>' + (pl === 'pin' ? 'Swap to stage' : 'Open ' + META[id].label.toLowerCase()) + '</button>' +
        (pl === 'pin' ? '' : '<button type="button" class="c02-btn ghost sm" data-c02-pin="' + id + '" aria-label="Pin ' + META[id].label + ' beside the stage" title="Pin beside the stage">' + icon('pin', 14) + '</button>') + '</span></div>';
    }
    var FULL = {
      run: function (v) {
        var r = v.run, o = v.older, d = pendingList(v)[0], rows = evRows(v);
        var rail = v.steps.map(function (s) { return '<li class="s-' + s.state + '"><span class="c02-rn">' + (s.state === 'done' ? icon('check', 14) : s.n) + '</span><b>' + esc(s.short) + '</b><span>' + esc(s.note) + '</span></li>'; }).join('');
        var recent = r.events.filter(function (e) { return e.text !== r.lastRecorded.text; }).slice(-5).reverse().map(function (e) { return '<li><time>' + esc(e.at) + '</time><span>' + esc(e.text) + '</span></li>'; }).join('');
        var older = '<div class="c02-older"><b>' + esc(o.num) + ' ' + esc(o.title) + '</b><p class="mu">' + esc(o.statusLabel) + ' ' + esc(o.stoppedAgo) + ' at step ' + o.stepNo + '. ' + esc(o.elapsedText) + ' elapsed, ' + esc(o.model.name) + '.</p>' +
          '<div class="c02-mini7" aria-hidden="true">' + o.steps.map(function (s) { return '<i class="' + (s.state === 'done' ? 'done' : (s.state === 'stopped' ? 'stopped' : '')) + '"></i>'; }).join('') + '</div>' +
          '<p>Last recorded: ' + esc(o.lastRecorded) + '</p><p class="mu">' + esc(o.cause) + ' Half a change to <code>' + esc(o.diff.path) + '</code>, +' + o.diff.add + ' &minus;' + o.diff.del + '.</p></div>';
        return '<div class="c02-pad c02-run"><div class="c02-run-h"><div><p class="c02-kick">Run ' + esc(r.num) + ' on branch ' + esc(r.branch) + '</p><h3 class="c02-lead">' + esc(r.title) + '</h3><p class="c02-sent">' + esc(r.sentence) + '</p>' + (r.cause ? '<p class="c02-cause">' + esc(r.cause) + '</p>' : '') + '</div>' +
          '<div class="c02-tc t-' + v.tone + '"><span class="c02-tc-n" data-rf="elapsed">' + esc(r.elapsedText) + '</span><span class="c02-tc-l">elapsed. ' + esc(v.metrics[0].note) + '</span></div></div>' +
          '<ol class="c02-rail" data-rf-steps>' + rail + '</ol>' +
          '<div class="c02-band">' + goCell('evidence', 'Evidence', 'Checks: ' + rows[0].t.toLowerCase() + '. Proof: ' + rows[1].t.toLowerCase() + '. Review: ' + rows[2].t.toLowerCase() + '.', v) + (d ? goCell('decisions', needLabel(d), d.question, v) : '') + '</div>' +
          '<div class="c02-run-c">' + sec('Recorded so far', '<p class="c02-last"><time>' + esc(r.lastRecorded.at) + '</time>' + esc(r.lastRecorded.text) + '</p><ul class="c02-ev">' + recent + '</ul>') + sec('Numbers', '<div class="c02-nums"><div><p class="c02-sh">Recorded</p>' + v.metrics.filter(function (m) { return m.available; }).map(ui.metricRow).join('') + '</div><div><p class="c02-sh">Not available</p>' + v.metrics.filter(function (m) { return !m.available; }).map(ui.metricRow).join('') + '</div></div>') + sec('Older run ' + esc(o.num), older) + '</div></div>';
      },
      evidence: function (v) {
        var e = v.evidence, c = e.checks, cand = c.candidate, fs = v.skills.filter(function (s) { return s.id === ux.focus; })[0];
        var figs = '<div class="c02-two"><div class="c02-fig t-ok"><b>' + c.base.passed + ' of ' + c.base.total + '</b><span>pass on main</span></div>' +
          (cand.status === 'pass' ? '<div class="c02-fig t-ok"><b>' + cand.passed + ' of ' + cand.total + '</b><span>pass on the candidate</span></div>' : '<div class="c02-fig is-na"><b>Not run</b><span>' + esc(cand.label) + '</span></div>') + '</div>';
        var checks = sec('Checks', figs + ui.testRows(v) + ui.metrics(v, ['checkTime', 'coverage']));
        var diff = sec('Diff, ' + v.diff.totals.files + ' of 6 files', '<p class="mu">' + esc(v.diff.note) + '</p>' + (fs ? '<div class="c02-hl"><span>Showing what <b>' + esc(fs.name) + '</b> shaped. The rest is dimmed.</span><button type="button" class="c02-btn ghost sm" data-c02-focus="">Clear</button></div>' : '') + ui.diffAll(v, { why: true, highlight: ux.focus }));
        var b = e.behavior;
        var proof = sec('Proof of fix: ' + esc(e.proof.statusLabel), '<p><code>' + esc(e.proof.test) + '</code></p><p><b>On main:</b> ' + esc(e.proof.before.detail) + '</p><p><b>On the candidate:</b> ' + esc(e.proof.after.detail) + '</p>') +
          sec('Independent review: ' + esc(e.review.statusLabel), '<p>' + (e.review.caveat ? esc(e.review.caveat) : 'Review has not started. ' + esc(e.review.reviewer) + ' reviews at step 6.') + '</p>') +
          sec('What a traveler sees', '<p class="mu">' + esc(b.request) + '</p><div class="c02-ba"><div class="bad"><b>' + esc(b.before.label) + ': ' + esc(b.before.headline) + '</b>' + b.before.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' +
            (b.after ? '<div class="good"><b>' + esc(b.after.label) + ': ' + esc(b.after.headline) + '</b>' + b.after.lines.map(function (x) { return '<div>' + esc(x) + '</div>'; }).join('') + '</div>' : '<div class="none"><b>On the candidate</b><div class="mu">' + esc(b.afterNote) + '</div></div>') + '</div>') +
          sec('Safety and scope', '<p>' + esc(e.safety.label) + '.</p><p>' + esc(e.scope.label) + '.</p>');
        return '<div class="c02-ev-v" data-rf="evidence-view" data-tab="' + ux.tab + '"><div class="c02-verdict t-' + e.verdict.tone + '"><b>' + esc(e.verdict.text) + '</b><span>' + esc(cand.label) + '</span></div>' +
          '<div class="c02-tabs" role="tablist">' + [['checks', 'Checks'], ['diff', 'Diff (' + v.diff.totals.files + ')'], ['proof', 'Proof and review']].map(function (t) { return '<button type="button" role="tab" data-c02-tab="' + t[0] + '" aria-selected="' + (ux.tab === t[0]) + '">' + t[1] + '</button>'; }).join('') + '</div>' +
          '<div class="c02-ecols"><div class="c02-ecol" data-col="checks">' + checks + '</div><div class="c02-ecol" data-col="diff">' + diff + '</div><div class="c02-ecol" data-col="proof">' + proof + '</div></div></div>';
      },
      decisions: function (v) {
        var d = v.decision, rest = v.decisions.slice(1), er = evRows(v), done = !!d.answered;
        var queue = rest.map(function (q) {
          return '<div class="c02-qrow"><span class="c02-pill ' + q.priority + '">' + (q.priority === 'later' ? 'Later' : 'Soon') + '</span><b>' + esc(q.question) + '</b><span class="mu">' + esc(q.why) + '</span>' +
            (q.answered ? '<p style="margin-top:6px">' + esc(q.answeredOption.consequence) + ' <button type="button" class="rf-linkbtn" data-act="unanswer" data-decision="' + esc(q.id) + '">Undo</button></p>' :
              '<div class="c02-opts">' + q.options.map(function (o) { return '<button type="button" class="c02-btn ghost sm" data-act="answer" data-decision="' + esc(q.id) + '" data-option="' + esc(o.id) + '">' + esc(o.label) + '</button>'; }).join('') + '</div>') + '</div>';
        }).join('');
        return '<div class="c02-pad c02-dec"><div class="c02-dec-a" data-rf="decision-full"><span class="c02-pill ' + (done ? 'done' : d.priority) + '">' + (done ? 'Answered (simulated)' : (d.blocking ? 'Blocking: ' : 'Not blocking: ') + esc(d.due)) + '</span><p class="c02-dq' + (done ? ' is-done' : '') + '">' + esc(d.question) + '</p><p class="mu">' + esc(d.why) + '</p>' + ui.checklist(d) + ui.options(d) + (placeOf('evidence') === 'stage' ? '' : '<div class="c02-band">' + goCell('evidence', 'Evidence behind this', 'Checks: ' + er[0].t.toLowerCase() + '. Proof: ' + er[1].t.toLowerCase() + '. Review: ' + er[2].t.toLowerCase() + '.', v) + '</div>') + '</div><div>' + sec('Also waiting', queue) + '</div></div>';
      },
      project: function (v) {
        var groups = [['fact', 'Fact'], ['hypothesis', 'Hypothesis'], ['rejected', 'Rejected'], ['preference', 'Preference'], ['issue', 'Known issue']];
        var notes = groups.map(function (g) { return v.notes.filter(function (n) { return n.kind === g[0]; }).map(function (n) { return '<div class="c02-note' + (g[0] === 'hypothesis' ? ' hyp' : '') + '"><span class="c02-k ' + g[0] + '">' + g[1] + '</span><span>' + esc(n.text) + '</span><span class="src">' + esc(n.source) + '</span></div>'; }).join(''); }).join('');
        var touched = v.files.filter(function (f) { return f.status; }), rest = v.files.filter(function (f) { return !f.status; });
        function frow(f) { var cls = f.status === 'planned' ? 'pl' : (f.status === 'A' ? 'A' : (f.status ? 'M' : 'u')); var mark = f.status === 'planned' ? '·' : (f.status === 'older' ? '41' : f.status); return '<div class="c02-file ' + cls + '"><i title="' + (f.status === 'planned' ? 'Planned, not written yet' : (f.status === 'older' ? 'Touched by run #41' : 'Changed by run #42')) + '">' + mark + '</i><code>' + esc(f.path) + '</code><em>' + (f.status === 'M' || f.status === 'A' ? '+' + f.add + ' &minus;' + f.del : (f.status === 'planned' ? 'planned' : (f.status === 'older' ? 'run #41' : f.loc + ' lines'))) + '</em></div>'; }
        return '<div class="c02-pad c02-proj"><div><h3>The ask</h3><p class="c02-lead" style="font-size:19px">' + esc(v.brief.request) + '</p><p class="mu">Goal: ' + esc(v.brief.goal) + '</p><h3>Constraints</h3><ul class="dots">' + v.brief.constraints.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul><h3>Done means</h3><ul class="dots">' + v.brief.done.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></div>' +
          '<div><h3>Project notes</h3>' + notes + '</div><div><h3>Files, ' + esc(v.project.name) + '</h3><p class="mu">main ' + esc(v.project.baseCommit) + '. ' + v.project.baseChecks + ' checks pass with <code>' + esc(v.project.checkCommand) + '</code>.</p>' + touched.map(frow).join('') + rest.map(frow).join('') + '</div></div>';
      },
      skills: function (v) {
        function row(s) {
          return '<div class="c02-skrow"><button type="button" class="rf-skill ' + (s.applied ? 'is-applied' : 'is-available') + '" data-rf="skill" data-act="skill-info" data-skill="' + esc(s.id) + '" aria-label="' + esc(s.name) + ': what it contributes"><span class="rf-skill-mono">' + esc(s.mono) + '</span></button>' +
            '<button type="button" class="c02-skname" data-act="skill-info" data-skill="' + esc(s.id) + '">' + esc(s.name) + '</button><p>' + esc(s.applied ? s.did : s.contributes) + '</p><span class="c02-skact">' +
            (s.applied ? '<button type="button" class="c02-btn ghost sm' + (ux.focus === s.id ? ' on' : '') + '" data-c02-focus="' + esc(s.id) + '" aria-pressed="' + (ux.focus === s.id) + '" title="Dim every diff hunk this skill did not shape">' + icon('eye', 14) + 'Show in diff</button>' : '') +
            '<button type="button" class="c02-btn ghost sm" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'In next run' : 'Add to next run') + '</button></span></div>';
        }
        var a = v.skills.filter(function (s) { return s.applied; }), b = v.skills.filter(function (s) { return !s.applied; });
        var foot = v.diff.files.length ? '<table class="c02-foot"><thead><tr><td></td>' + a.map(function (s) { return '<th scope="col" title="' + esc(s.name) + '"><span class="rf-skill-mono">' + esc(s.mono) + '</span></th>'; }).join('') + '</tr></thead><tbody>' + v.diff.files.map(function (f) {
          return '<tr><th scope="row"><code>' + esc(basename(f.path)) + '</code></th>' + a.map(function (s) { var n = f.hunks.filter(function (h) { return h.skills.indexOf(s.id) >= 0; }).length; return '<td>' + (n ? '<span class="c02-sq' + (ux.focus === s.id ? ' f' : '') + '" title="' + esc(s.name) + ': ' + n + ' hunk' + (n > 1 ? 's' : '') + '">' + n + '</span>' : '') + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table>' : '';
        return '<div class="c02-pad c02-sk"><div>' + sec(a.length + ' applied to run ' + esc(v.run.num), a.map(row).join('')) + '<p class="mu" style="margin-top:12px">Changes here apply from the next run. Run ' + esc(v.run.num) + ' keeps the skills it started with. Click a skill name for what it contributes.</p></div><div>' + sec(b.length + ' available', b.map(row).join('')) + sec('Where applied skills left their mark', '<p class="mu">Hunks per file in the diff so far. ' + (v.diff.partial ? 'Files not written yet are left out.' : 'All six files are written.') + '</p>' + foot) + '</div></div>';
      },
      model: function (v) {
        var m = v.models;
        return '<div class="c02-pad c02-model"><p class="c02-lead" style="font-size:18px">' + esc(m.note) + '</p><div class="c02-strips">' + m.list.map(function (x) {
          var isNext = x.id === m.next.id, canWrite = x.roles.indexOf('implement') >= 0;
          function col(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="col">' + o + '</span>'; }
          return '<div class="c02-strip' + (isNext ? ' is-next' : '') + '"><div class="c02-roles">' + (x.id === m.active.id ? '<span class="c02-role w">Writes run ' + esc(v.run.num) + '</span>' : '') + (x.id === m.reviewer.id ? '<span class="c02-role r">Reviews run ' + esc(v.run.num) + '</span>' : '') + (!canWrite ? '<span class="c02-role">Review only</span>' : '') + '</div><h4>' + esc(x.name) + '</h4><span class="mu">' + esc(x.size) + ', ' + esc(x.context) + '</span>' +
            '<div class="c02-meter"><div>' + col(x.speed) + 'Speed</div><div>' + col(x.depth) + 'Depth</div></div><p>' + esc(x.blurb) + '</p><p class="mu">' + esc(x.pace) + '</p><button type="button" class="rf-pop-btn" data-act="model-pick" data-model="' + esc(x.id) + '"' + (canWrite ? '' : ' aria-disabled="true"') + '>' + (isNext ? 'Next run uses this' : (canWrite ? 'Use for next run' : 'Cannot write changes')) + '</button></div>';
        }).join('') + '</div><div class="c02-mfoot"><div>' + sec('How the pairing works', '<p>' + esc(m.reviewerRule) + '</p><p class="mu">A pick here applies from the next run. Run ' + esc(v.run.num) + ' keeps ' + esc(m.active.name) + ' to the end, and ' + esc(m.reviewer.name) + ' reviews it.</p>') + '</div><div>' + sec('Not reported by this runner', ui.metrics(v, ['tokens', 'cost'])) + '</div></div></div>';
      }
    };
    function renderChat(m, v) {
      var f = m.full;
      if (!f.__chat) {
        f.__chat = true;
        f.innerHTML = '<div class="c02-chat"><div class="c02-chat-main"><div class="c02-thr c02-sc"></div>' + ui.chatForm('Ask RockFlow about this run') + '</div><aside class="c02-chat-aside"><h3>Ask about</h3>' +
          '<button type="button" class="c02-q" data-c02-ask="Why did rebooking crash?">Why did rebooking crash?</button><button type="button" class="c02-q" data-c02-ask="Is the proof of the fix in yet?">Is the proof of the fix in yet?</button><button type="button" class="c02-q" data-c02-ask="Noted: I prefer small functions.">Tell it a preference</button>' +
          '<p class="mu" style="margin-top:12px">Replies here are simulated. No model is called and nothing in the project changes.</p></aside></div>';
      }
      var thr = f.querySelector('.c02-thr');
      if (setHtml(thr, ui.chatThread(v))) thr.scrollTop = thr.scrollHeight;
    }
    function renderFull(id, v) {
      var m = mon[id];
      if (id === 'chat') return renderChat(m, v);
      var html = FULL[id](v), f = m.full;
      if (f.__h === html) return;
      var top = f.scrollTop, cols = Array.prototype.map.call(f.querySelectorAll('.c02-ecol'), function (e) { return e.scrollTop; });
      setHtml(f, html); f.scrollTop = top;
      Array.prototype.forEach.call(f.querySelectorAll('.c02-ecol'), function (e, i) { e.scrollTop = cols[i] || 0; });
    }

    /* ---------- top console ---------- */
    function renderTop(v) {
      T.proj.textContent = v.project.name; T.base.textContent = 'main ' + v.project.baseCommit;
      setHtml(T.status, ui.statusChip(v)); T.step.textContent = stepText(v); T.clock.textContent = v.run.elapsedText; setHtml(T.model, ui.modelChip(v));
      var p = pendingList(v), d = p[0];
      setHtml(T.needMain, d ? '<i class="c02-lamp t-' + (d.blocking ? 'stop' : (d.priority === 'soon' ? 'warn' : 'off')) + '"></i><span class="c02-need-t"><b>' + needLabel(d) + '</b><span>' + esc(d.question) + '</span></span>' :
        '<i class="c02-lamp t-ok"></i><span class="c02-need-t"><b>Nothing needs you</b><span>All ' + v.decisions.length + ' decisions answered (simulated)</span></span>');
    }

    /* ---------- render ---------- */
    function render(v) {
      if (v.scenario !== ux.scen) { ux.scen = v.scenario; if (!open('chat')) ux.seen = Math.min(ux.seen, 2); }
      if (open('chat')) ux.seen = v.chat.messages.length;
      renderTop(v);
      IDS.forEach(function (id) {
        var m = mon[id];
        m.lamp.className = 'c02-lamp t-' + lampOf(id, v);
        if (setHtml(m.mini, MINI[id](v)) && id === 'project') fitChips();
        if (open(id)) renderFull(id, v);
      });
      applyLayout(false);
    }

    /* ---------- input ---------- */
    root.addEventListener('click', function (e) {
      var tg = e.target; if (!tg || !tg.closest || tg.closest('[data-act]')) return;
      var t = tg.closest('[data-c02-go],[data-c02-pin],[data-c02-all],[data-c02-home],[data-c02-tab],[data-c02-focus],[data-c02-ask]');
      if (!t) return;
      var kbd = e.detail === 0;
      if (t.hasAttribute('data-c02-go')) go(t.getAttribute('data-c02-go'), kbd);
      else if (t.hasAttribute('data-c02-pin')) { st.overview = false; togglePin(t.getAttribute('data-c02-pin')); commit(false); }
      else if (t.hasAttribute('data-c02-all')) { st.overview = !st.overview; commit(false); }
      else if (t.hasAttribute('data-c02-home')) { home(); commit(false); }
      else if (t.hasAttribute('data-c02-tab')) { ux.tab = t.getAttribute('data-c02-tab'); commit(false); }
      else if (t.hasAttribute('data-c02-focus')) { var f = t.getAttribute('data-c02-focus'); ux.focus = ux.focus === f ? '' : f; commit(false); }
      else if (t.hasAttribute('data-c02-ask')) ctx.store.sendChat(t.getAttribute('data-c02-ask'));
    });
    ctx.onKey(function (e) {
      if (e.ctrlKey || e.metaKey || e.altKey || (e.target && /input|textarea|select/i.test(e.target.tagName))) return;
      var k = e.key;
      if (k === 'Escape') { if (st.overview) st.overview = false; else if (st.pin) togglePin(st.pin); else if (st.stage !== 'run') home(); else return; commit(false); e.preventDefault(); }
      else if (/^[1-7]$/.test(k)) go(IDS[parseInt(k, 10) - 1], true);
      else if (k === 'a' || k === 'A') { st.overview = !st.overview; commit(false); }
      else if (k === 'p' || k === 'P') { st.overview = false; togglePin(st.pin || st.stage); commit(false); }
      else if (k === 'h' || k === 'H') { home(); commit(false); }
    });
    if (typeof ResizeObserver !== 'undefined') {
      var ro = new ResizeObserver(function () { applyLayout(true); });
      ro.observe(root); ctx.onDispose(function () { ro.disconnect(); });
      var ro2 = new ResizeObserver(fitChips); ro2.observe(mon.project.mini); ctx.onDispose(function () { ro2.disconnect(); });
    }
    ctx.subscribe(render);
  }
});
