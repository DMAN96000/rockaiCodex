/* RockFlow Design Lab: mounting a concept into a shadow root, its ctx, and the shared interactions.
   DOM layout of a mounted concept:
     host (sized by the caller, any scale)
       #shadow-root
         <style> base.css + concept css </style>
         .rf-root            theme variables live here; tabindex=-1; receives keys
           .rf-app           the concept draws here (mount(root, ctx) receives this element)
           .rf-layer         kernel overlays: popovers, toasts, in-app floating windows */
(function (g) {
  'use strict';
  var RF = g.RF, esc = RF.esc, D = RF.data, store = RF.store;

  function mk(doc, tag, cls) { var e = doc.createElement(tag); if (cls) e.className = cls; return e; }

  /* Build a ctx. o: {def, shell, app, layer, host, static, popup, win} */
  RF.makeCtx = function (o) {
    var def = o.def, shell = o.shell, app = o.app, layer = o.layer, host = o.host;
    var disposers = [];
    var failed = false;
    var ctx = {
      id: def.id, def: def, shell: shell, app: app, layer: layer, host: host, data: D, store: store, ui: RF.ui, icon: RF.icon, fmt: RF.fmt, esc: esc, copy: RF.copy,
      static: !!o.static, popup: !!o.popup, win: o.win || null, doc: shell.ownerDocument, mode: o.popup ? 'window' : 'app',
      view: function () { return store.view(); },
      subscribe: function (fn) {
        var wrapped = function (v) { try { fn(v); } catch (e) { ctx.fail(e); } };
        var off = store.subscribe(wrapped);
        disposers.push(off);
        wrapped(store.view());
        return off;
      },
      onDispose: function (fn) { disposers.push(fn); },
      onKey: function (fn) {
        var h = function (e) { try { fn(e); } catch (er) { ctx.fail(er); } };
        shell.addEventListener('keydown', h);
        disposers.push(function () { shell.removeEventListener('keydown', h); });
      },
      /* Timers are skipped in static previews (thumbnails) and while the lab is frozen for screenshots. */
      every: function (ms, fn) {
        if (ctx.static || store.frozen) return function () {};
        var id = g.setInterval(function () { try { fn(); } catch (e) { ctx.fail(e); } }, ms);
        var off = function () { g.clearInterval(id); };
        disposers.push(off);
        return off;
      },
      after: function (ms, fn) {
        var id = g.setTimeout(function () { try { fn(); } catch (e) { ctx.fail(e); } }, store.frozen || ctx.static ? 0 : ms);
        disposers.push(function () { g.clearTimeout(id); });
        return id;
      },
      scale: function () { var w = host.offsetWidth; return w ? host.getBoundingClientRect().width / w : 1; },
      size: function () { return { w: shell.clientWidth, h: shell.clientHeight }; },
      /* Pointer position in root CSS pixels, correct at any preview scale. */
      point: function (e) { var r = shell.getBoundingClientRect(), s = ctx.scale(); return { x: (e.clientX - r.left) / s, y: (e.clientY - r.top) / s }; },
      /* Rect of any element in root CSS pixels. */
      rectOf: function (el) { var r = shell.getBoundingClientRect(), b = el.getBoundingClientRect(), s = ctx.scale(); return { x: (b.left - r.left) / s, y: (b.top - r.top) / s, w: b.width / s, h: b.height / s }; },
      /* Scale-aware drag. h: {selector?, start(e,pt)->false to cancel, move({dx,dy,x,y,e,target}), end({moved,e,target})} */
      drag: function (el, h) {
        var onDown = function (e) {
          if (e.button !== undefined && e.button !== 0) return;
          var target = h.selector ? e.target.closest(h.selector) : el;
          if (!target || !el.contains(target)) return;
          var p0 = ctx.point(e);
          if (h.start && h.start(e, p0, target) === false) return;
          var moved = false;
          try { target.setPointerCapture(e.pointerId); } catch (er) { /* synthetic events */ }
          var move = function (ev) {
            var p = ctx.point(ev);
            if (!moved && Math.abs(p.x - p0.x) + Math.abs(p.y - p0.y) < 3) return;
            moved = true;
            if (h.move) h.move({ dx: p.x - p0.x, dy: p.y - p0.y, x: p.x, y: p.y, e: ev, target: target });
          };
          var up = function (ev) {
            target.removeEventListener('pointermove', move); target.removeEventListener('pointerup', up); target.removeEventListener('pointercancel', up);
            try { target.releasePointerCapture(ev.pointerId); } catch (er) { /* ignore */ }
            if (h.end) h.end({ moved: moved, e: ev, target: target });
          };
          target.addEventListener('pointermove', move); target.addEventListener('pointerup', up); target.addEventListener('pointercancel', up);
          if (!h.allowDefault) e.preventDefault();
        };
        el.addEventListener('pointerdown', onDown);
        disposers.push(function () { el.removeEventListener('pointerdown', onDown); });
      },
      focus: function () { try { shell.focus({ preventScroll: true }); } catch (e) { /* ignore */ } },
      toast: function (msg, tone) {
        var t = mk(ctx.doc, 'div', 'rf-toast' + (tone ? ' t-' + tone : ''));
        t.setAttribute('role', 'status'); t.textContent = msg;
        /* Toasts stack upward instead of overprinting each other; at most three stay on screen. */
        var older = layer.querySelectorAll('.rf-toast');
        while (older.length >= 3) { older[0].parentNode.removeChild(older[0]); older = layer.querySelectorAll('.rf-toast'); }
        for (var ti = 0; ti < older.length; ti++) older[ti].style.bottom = (18 + (older.length - ti) * 48) + 'px';
        layer.appendChild(t);
        var rm = function () { if (t.parentNode) t.parentNode.removeChild(t); };
        if (!ctx.static && !store.frozen) g.setTimeout(rm, 3600);
      },
      fail: function (e) {
        if (g.console) console.error('[' + def.id + '] ' + (e && e.stack ? e.stack : e));
        RF.runtimeErrors = RF.runtimeErrors || [];
        RF.runtimeErrors.push({ id: def.id, message: String(e && e.message || e) });
        if (failed) return; failed = true;
        var b = mk(ctx.doc, 'pre', 'rf-error'); b.textContent = def.id + ' hit an error: ' + (e && e.message || e);
        layer.appendChild(b);
      },
      /* shared popovers */
      openSkill: function (id, anchor) { openSkill(ctx, id, anchor); },
      openModel: function (anchor) { openModel(ctx, anchor); },
      closePop: function () { closePop(ctx); },
      dispose: function () { while (disposers.length) { var d = disposers.pop(); try { d(); } catch (e) { /* ignore */ } } }
    };
    ctx.popout = RF.makePopout(ctx);
    /* elapsed ticks: every [data-rf="elapsed"] in this tree */
    if (!ctx.static) {
      var offTick = store.onTick(function () {
        var t = store.elapsedText();
        var els = shell.querySelectorAll('[data-rf="elapsed"]');
        for (var i = 0; i < els.length; i++) if (els[i].textContent !== t) els[i].textContent = t;
      });
      disposers.push(offTick);
    }
    return ctx;
  };

  /* ---------- popovers ---------- */
  /* Closing a popover hands focus back to whatever opened it (or the lab frame), so Esc does not strand the keyboard. */
  function closePop(ctx, quiet) {
    var ps = ctx.layer.querySelectorAll('.rf-pop');
    if (!ps.length) return;
    var root = ctx.shell.getRootNode ? ctx.shell.getRootNode() : null;
    var had = !!(root && root.activeElement && ctx.layer.contains(root.activeElement));
    for (var i = 0; i < ps.length; i++) ps[i].parentNode.removeChild(ps[i]);
    if (quiet || ctx.static || !had) return;
    var back = ctx._popFrom;
    if (back && back.isConnected) { try { back.focus({ preventScroll: true }); return; } catch (e) { /* fall through */ } }
    ctx.focus();
  }
  /* The control to re-anchor a popover to after the concept re-rendered its chips. */
  function anchorFor(ctx, attr, id) {
    if (ctx._popFrom && ctx._popFrom.isConnected) return ctx._popFrom;
    var all = ctx.shell.querySelectorAll('[data-act="' + attr + '"][data-skill="' + id + '"]');
    for (var i = 0; i < all.length; i++) { var r = all[i].getBoundingClientRect(); if (r.width > 1 && r.height > 1) return all[i]; }
    return null;
  }
  function place(ctx, pop, anchor) {
    var s = ctx.size();
    var a = anchor ? ctx.rectOf(anchor) : { x: s.w / 2 - 150, y: s.h / 3, w: 0, h: 0 };
    var w = pop.offsetWidth, h = pop.offsetHeight;
    var x = RF.clamp(a.x, 8, Math.max(8, s.w - w - 8));
    var y = a.y + a.h + 8;
    if (y + h > s.h - 8) y = Math.max(8, a.y - h - 8);
    pop.style.left = x + 'px'; pop.style.top = y + 'px';
  }
  function openSkill(ctx, id, anchor) {
    var from = anchor || ctx._popFrom;
    closePop(ctx, true); ctx._popFrom = from;
    var v = ctx.view();
    var s = v.skills.filter(function (x) { return x.id === id; })[0];
    if (!s) return;
    var state = s.applied ? 'Applied to run ' + v.run.num : (s.queued ? 'Available. Queued for the next run' : 'Available. Not applied');
    var pop = mk(ctx.doc, 'div', 'rf-pop');
    pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', 'Skill: ' + s.name);
    pop.setAttribute('data-rf', 'skill-desc'); pop.setAttribute('data-skill', s.id);
    pop.innerHTML = '<div class="rf-pop-h"><span class="rf-skill-mono">' + esc(s.mono) + '</span><b>' + esc(s.name) + '</b><button type="button" class="rf-pop-x" data-act="pop-close" aria-label="Close">' + RF.icon('x', 14) + '</button></div>' +
      '<p class="rf-pop-state">' + esc(state) + '</p>' +
      '<p class="rf-pop-k">What it contributes</p><p>' + esc(s.contributes) + '</p>' +
      '<p class="rf-pop-k">' + (s.applied ? 'In this run' : 'Here') + '</p><p>' + esc(s.did) + '</p>' +
      '<button type="button" class="rf-pop-btn" data-act="skill-queue" data-skill="' + esc(s.id) + '">' + (s.queued ? 'Remove from next run' : 'Add to next run') + '</button>';
    ctx.layer.appendChild(pop);
    place(ctx, pop, anchor);
    var b = pop.querySelector('.rf-pop-x'); if (b && !ctx.static) b.focus({ preventScroll: true });
  }
  function bars(n) { var o = ''; for (var i = 1; i <= 5; i++) o += '<i class="' + (i <= n ? 'on' : '') + '"></i>'; return '<span class="rf-bars" aria-label="' + n + ' of 5">' + o + '</span>'; }
  function openModel(ctx, anchor) {
    var from = anchor || ctx._popFrom;
    closePop(ctx, true); ctx._popFrom = from;
    var v = ctx.view(), m = v.models;
    var pop = mk(ctx.doc, 'div', 'rf-pop rf-pop-model');
    pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', 'Model');
    pop.setAttribute('data-rf', 'model-desc');
    pop.innerHTML = '<div class="rf-pop-h"><b>Model</b><button type="button" class="rf-pop-x" data-act="pop-close" aria-label="Close">' + RF.icon('x', 14) + '</button></div>' +
      '<p class="rf-pop-state">' + esc(m.note) + '</p><div class="rf-model-list">' + m.list.map(function (x) {
        var isActive = x.id === m.active.id, isNext = x.id === m.next.id, canWrite = x.roles.indexOf('implement') >= 0;
        return '<div class="rf-model-row' + (isNext ? ' is-next' : '') + '"><div><b>' + esc(x.name) + '</b>' + (isActive ? '<em>this run</em>' : '') + (x.id === m.reviewer.id ? '<em>reviewer</em>' : '') +
          '<p>' + esc(x.blurb) + '</p><p class="rf-model-m">Catalogue rating, not measured. Speed ' + bars(x.speed) + ' Depth ' + bars(x.depth) + ' · ' + esc(x.context) + '</p></div>' +
          '<button type="button" class="rf-pop-btn sm" data-act="model-pick" data-model="' + esc(x.id) + '"' + (canWrite ? '' : ' aria-disabled="true"') + '>' + (isNext ? 'Selected' : 'Use next run') + '</button></div>';
      }).join('') + '</div><p class="rf-pop-note">' + esc(m.reviewerRule) + '</p>';
    ctx.layer.appendChild(pop);
    place(ctx, pop, anchor);
    var b = pop.querySelector('.rf-pop-x'); if (b && !ctx.static) b.focus({ preventScroll: true });
  }

  /* ---------- event delegation for data-act ---------- */
  function wire(shell, ctx) {
    shell.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('[data-act]') : null;
      if (!t || !shell.contains(t) || e.defaultPrevented) return;
      var act = t.getAttribute('data-act');
      var r;
      switch (act) {
        case 'skill-info': ctx.openSkill(t.getAttribute('data-skill'), t); break;
        case 'skill-queue':
          r = store.toggleSkill(t.getAttribute('data-skill')); ctx.toast(r.reason);
          ctx.openSkill(t.getAttribute('data-skill'), anchorFor(ctx, 'skill-info', t.getAttribute('data-skill'))); break;
        case 'model-info': ctx.openModel(t); break;
        case 'model-pick':
          if (t.getAttribute('aria-disabled') === 'true') { r = store.pickModel(t.getAttribute('data-model')); ctx.toast(r.reason, 'warn'); break; }
          r = store.pickModel(t.getAttribute('data-model')); ctx.toast(r.reason, r.ok ? '' : 'warn');
          if (shell.querySelector('.rf-pop-model')) ctx.openModel(ctx._popFrom && ctx._popFrom.isConnected ? ctx._popFrom : shell.querySelector('[data-act="model-info"]')); break;
        case 'answer': r = store.answer(t.getAttribute('data-decision'), t.getAttribute('data-option')); ctx.toast(r.reason); break;
        case 'unanswer': store.clearAnswer(t.getAttribute('data-decision')); break;
        case 'scenario': store.setScenario(t.getAttribute('data-value')); break;
        case 'pop-close': closePop(ctx); break;
        case 'popout-dock': var c = t.closest('.rf-float') || t.closest('.rf-root'); if (c && c.__close) c.__close(); break;
        default: break;
      }
    });
    shell.addEventListener('submit', function (e) {
      var f = e.target;
      if (!f.getAttribute || f.getAttribute('data-act') !== 'chat-form') return;
      e.preventDefault();
      var inp = f.elements.msg;
      if (!inp || !inp.value.trim()) return;
      store.sendChat(inp.value); inp.value = '';
      g.setTimeout(function () { var i = (f.isConnected && f.elements.msg) || shell.querySelector('[data-act="chat-form"] input'); if (i && !ctx.static) i.focus({ preventScroll: true }); }, 0);
    });
    shell.addEventListener('pointerdown', function (e) {
      if (!ctx.static) ctx.focus();
      if (!e.target.closest) return;
      if (!e.target.closest('.rf-pop') && !e.target.closest('[data-act="skill-info"]') && !e.target.closest('[data-act="model-info"]')) closePop(ctx);
    });
    shell.addEventListener('keydown', function (e) { if (e.key === 'Escape' && shell.querySelector('.rf-pop')) { closePop(ctx); e.stopImmediatePropagation(); } });
  }
  RF.wire = wire;

  /* ---------- public mount ---------- */
  /* opts: {static: bool}. Returns {ctx, shell, dispose()} */
  RF.mount = function (def, host, opts) {
    opts = opts || {};
    var doc = host.ownerDocument;
    var sr = host.shadowRoot || host.attachShadow({ mode: 'open' });
    sr.innerHTML = '';
    host.style.position = host.style.position || 'relative';
    host.style.overflow = 'hidden';
    var style = mk(doc, 'style'); style.textContent = RF.baseCss + '\n' + def.css;
    var shell = mk(doc, 'div', 'rf-root' + (opts.static ? ' rf-static' : '') + (store.frozen ? ' rf-frozen' : ''));
    shell.tabIndex = -1; shell.setAttribute('data-concept', def.id);
    var app = mk(doc, 'div', 'rf-app'), layer = mk(doc, 'div', 'rf-layer');
    shell.appendChild(app); shell.appendChild(layer);
    sr.appendChild(style); sr.appendChild(shell);
    var ctx = RF.makeCtx({ def: def, shell: shell, app: app, layer: layer, host: host, static: !!opts.static });
    wire(shell, ctx);
    var lastScenario = store.scenario;
    var offFrozen = store.subscribe(function () {
      shell.classList.toggle('rf-frozen', store.frozen);
      if (store.scenario !== lastScenario) { lastScenario = store.scenario; closePop(ctx, true); }
    });
    try { def.mount(app, ctx); } catch (e) { ctx.fail(e); }
    return {
      ctx: ctx, shell: shell,
      dispose: function () { offFrozen(); try { ctx.popout.closeAll(); } catch (e) { /* ignore */ } ctx.dispose(); sr.innerHTML = ''; }
    };
  };
})(typeof window !== 'undefined' ? window : globalThis);
