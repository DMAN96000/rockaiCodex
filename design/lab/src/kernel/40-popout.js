/* RockFlow Design Lab: pop-out service.
   ctx.popout.open({id, title, size:[w,h], css?, render(container, api) -> optionalDisposer, onClose?}) is user-triggered.
   It first tries a REAL second browser window (window.open). If the browser blocks it (or returns null), it falls back to an
   in-app floating window that is labelled honestly as simulated. Either way render() gets a container and an api with
   subscribe/view/act helpers, so the content stays live-linked to the same store. */
(function (g) {
  'use strict';
  var RF = g.RF, esc = RF.esc;
  var allWindows = [];

  g.addEventListener && g.addEventListener('pagehide', function () {
    allWindows.slice().forEach(function (w) { try { w.close(true); } catch (e) { /* ignore */ } });
  });

  RF.makePopout = function (ctx) {
    var open = {};

    function openPopout(spec) {
      if (open[spec.id] && open[spec.id].isOpen()) { open[spec.id].focus(); return open[spec.id]; }
      var size = spec.size || [900, 640];
      var win = null;
      if (!ctx.static && !ctx.popup && typeof g.open === 'function') {
        try {
          var left = Math.round((g.screenX || 0) + 80), top = Math.round((g.screenY || 0) + 80);
          win = g.open('', 'rf-' + ctx.id + '-' + spec.id, 'popup=yes,width=' + size[0] + ',height=' + size[1] + ',left=' + left + ',top=' + top + ',resizable=yes,scrollbars=yes');
        } catch (e) { win = null; }
      }
      var handle = (win && !win.closed) ? realWindow(win, spec, size) : inAppWindow(spec, size);
      open[spec.id] = handle;
      allWindows.push(handle);
      return handle;
    }

    function finish(handle, spec, childCtx, disposeRender) {
      return function (silent) {
        if (handle._closed) return; handle._closed = true;
        try { if (disposeRender) disposeRender(); } catch (e) { /* ignore */ }
        try { childCtx.dispose(); } catch (e) { /* ignore */ }
        allWindows = allWindows.filter(function (w) { return w !== handle; });
        delete open[spec.id];
        if (!silent && spec.onClose) { try { spec.onClose(); } catch (e) { /* ignore */ } }
      };
    }

    function realWindow(win, spec, size) {
      var doc;
      try {
        win.document.open();
        win.document.write('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>' + esc(spec.title) + ' · RockFlow Design Lab</title><style>html,body{margin:0;height:100%;overflow:hidden;background:#fff}</style></head><body></body></html>');
        win.document.close();
        doc = win.document;
      } catch (e) { return inAppWindow(spec, size); }
      var host = doc.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;right:0;bottom:0;';
      doc.body.appendChild(host);
      var sr = host.attachShadow({ mode: 'open' });
      var style = doc.createElement('style'); style.textContent = RF.baseCss + '\n' + ctx.def.css + '\n' + (spec.css || '');
      var shell = doc.createElement('div'); shell.className = 'rf-root rf-popout-real'; shell.tabIndex = -1; shell.setAttribute('data-concept', ctx.def.id);
      var bar = doc.createElement('div'); bar.className = 'rf-popbar';
      bar.innerHTML = '<span class="rf-popbar-tag" data-rf="popout-label">' + esc(RF.copy.popoutReal) + '</span><span class="rf-popbar-live">Live-linked to the lab window. Changes in either window show in both.</span><button type="button" class="rf-popbar-btn" data-act="popout-dock">' + RF.icon('dock', 14) + ' Dock back</button>';
      var app = doc.createElement('div'); app.className = 'rf-app'; app.style.top = '38px';
      var layer = doc.createElement('div'); layer.className = 'rf-layer';
      shell.appendChild(bar); shell.appendChild(app); shell.appendChild(layer);
      sr.appendChild(style); sr.appendChild(shell);
      var child = RF.makeCtx({ def: ctx.def, shell: shell, app: app, layer: layer, host: host, static: false, popup: true, win: win });
      RF.wire(shell, child);
      var handle = { mode: 'window', win: win, _closed: false };
      var disposeRender = null;
      var fin = finish(handle, spec, child, null);
      var close = function (silent) { try { if (disposeRender) disposeRender(); } catch (e) { /* ignore */ } fin(silent); try { win.close(); } catch (e) { /* ignore */ } };
      shell.__close = function () { close(false); };
      handle.close = close;
      handle.isOpen = function () { return !handle._closed && !win.closed; };
      handle.focus = function () { try { win.focus(); } catch (e) { /* ignore */ } };
      child.close = function () { close(false); };
      try { disposeRender = spec.render(app, child) || null; } catch (e) { child.fail(e); }
      var poll = g.setInterval(function () { if (win.closed) { g.clearInterval(poll); close(false); } }, 400);
      try { win.addEventListener('pagehide', function () { g.clearInterval(poll); close(false); }); } catch (e) { /* ignore */ }
      try { win.focus(); } catch (e) { /* ignore */ }
      return handle;
    }

    function inAppWindow(spec, size) {
      var doc = ctx.doc, s = ctx.size();
      var w = Math.min(size[0], Math.round(s.w * 0.62)), h = Math.min(size[1], Math.round(s.h * 0.78));
      var el = doc.createElement('div'); el.className = 'rf-float'; el.setAttribute('data-rf', 'popout-fallback');
      el.style.width = w + 'px'; el.style.height = h + 'px';
      el.style.left = Math.max(12, s.w - w - 28) + 'px'; el.style.top = '56px';
      el.innerHTML = '<div class="rf-float-bar"><span class="rf-float-grip">' + RF.icon('grip', 14) + '</span><b>' + esc(spec.title) + '</b>' +
        '<span class="rf-float-tag" data-rf="popout-fallback-label">' + esc(RF.copy.popoutFallback) + '</span>' +
        '<button type="button" class="rf-float-btn" data-act="popout-dock">' + RF.icon('dock', 14) + ' Dock back</button></div><div class="rf-float-body"><div class="rf-app"></div></div>';
      ctx.layer.appendChild(el);
      var app = el.querySelector('.rf-app');
      var child = RF.makeCtx({ def: ctx.def, shell: ctx.shell, app: app, layer: ctx.layer, host: ctx.host, static: ctx.static });
      child.mode = 'inapp';
      var handle = { mode: 'inapp', el: el, _closed: false };
      var disposeRender = null;
      var fin = finish(handle, spec, child, null);
      var close = function (silent) { try { if (disposeRender) disposeRender(); } catch (e) { /* ignore */ } fin(silent); if (el.parentNode) el.parentNode.removeChild(el); };
      el.__close = function () { close(false); };
      handle.close = close; handle.isOpen = function () { return !handle._closed; };
      handle.focus = function () { el.parentNode && el.parentNode.appendChild(el); };
      child.close = function () { close(false); };
      var bar = el.querySelector('.rf-float-bar');
      var sx = 0, sy = 0;
      ctx.drag(bar, {
        selector: null,
        start: function (e) { if (e.target.closest('button')) return false; sx = el.offsetLeft; sy = el.offsetTop; handle.focus(); },
        move: function (m) { var sz = ctx.size(); el.style.left = RF.clamp(sx + m.dx, 0, sz.w - 120) + 'px'; el.style.top = RF.clamp(sy + m.dy, 0, sz.h - 40) + 'px'; }
      });
      try { disposeRender = spec.render(app, child) || null; } catch (e) { child.fail(e); }
      return handle;
    }

    return {
      open: openPopout,
      get: function (id) { return open[id] && open[id].isOpen() ? open[id] : null; },
      closeAll: function () { Object.keys(open).forEach(function (k) { try { open[k].close(true); } catch (e) { /* ignore */ } }); }
    };
  };
})(typeof window !== 'undefined' ? window : globalThis);
