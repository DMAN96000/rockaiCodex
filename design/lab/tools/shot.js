#!/usr/bin/env node
/* Screenshot a concept at an exact size, optionally after scripted interaction.
   node tools/shot.js c05 [--s running|interrupted|ready|all] [--w 1440] [--h 900] [--steps "click:SEL;wait:300"] [--name label] [--out dir] [--dsf 1]
   Steps (semicolon separated):  click:SEL  dblclick:SEL  hover:SEL  type:SEL=text  press:Key  wait:ms  scenario:ready
                                 drag:SEL>SEL  dragby:SEL,dx,dy  scroll:SEL,dy  shot:label (extra screenshot mid-way)
   Selectors pierce the shadow DOM, e.g.  click:[data-rf-open=evidence]   or   click:text=Resume from step 5
   Prints the PNG path(s). Console errors are printed too. Read the PNG to look at it. */
'use strict';
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');

function arg(n, d) { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; }

async function runSteps(page, steps, shotBase, w, h, shots, dsf) {
  for (const raw of steps) {
    const i = raw.indexOf(':'); const cmd = i < 0 ? raw : raw.slice(0, i); const a = i < 0 ? '' : raw.slice(i + 1);
    const loc = (s) => page.locator(s).first();
    if (cmd === 'click') await loc(a).click({ timeout: 4000 });
    else if (cmd === 'dblclick') await loc(a).dblclick({ timeout: 4000 });
    else if (cmd === 'hover') await loc(a).hover({ timeout: 4000 });
    else if (cmd === 'type') { const k = a.indexOf('='); await loc(a.slice(0, k)).fill(a.slice(k + 1)); }
    else if (cmd === 'press') await page.keyboard.press(a);
    else if (cmd === 'wait') await page.waitForTimeout(parseInt(a, 10));
    else if (cmd === 'scenario') await page.evaluate((s) => window.__lab.setScenario(s), a);
    else if (cmd === 'drag') { const [s1, s2] = a.split('>'); await loc(s1).dragTo(loc(s2)); }
    else if (cmd === 'dragby') {
      const [sel, dx, dy] = a.split(','); const b = await loc(sel).boundingBox();
      const x = b.x + b.width / 2, y = b.y + b.height / 2;
      await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + parseFloat(dx) / 2, y + parseFloat(dy) / 2, { steps: 6 }); await page.mouse.move(x + parseFloat(dx), y + parseFloat(dy), { steps: 6 }); await page.mouse.up();
    }
    else if (cmd === 'scroll') { const [sel, dy] = a.split(','); await loc(sel).evaluate((el, d) => { el.scrollTop += d; }, parseFloat(dy)); }
    else if (cmd === 'shot') { const f = shotBase + '-' + a + '.png'; await page.locator('#frame').screenshot({ path: f }); shots.push(f); }
    else throw new Error('unknown step ' + cmd);
    await page.waitForTimeout(120);
  }
}

(async () => {
  const id = process.argv[2];
  if (!id || id.startsWith('--')) { console.error('usage: shot.js <conceptId> [options]'); process.exit(2); }
  const toolsDir = __dirname, root = path.resolve(toolsDir, '..');
  const built = execFileSync('node', [path.join(toolsDir, 'build.js'), '--dev', id], { encoding: 'utf8' }).trim().split('\n').pop();
  const w = parseInt(arg('w', '1440'), 10), h = parseInt(arg('h', '900'), 10);
  const sArg = arg('s', 'running');
  const scenarios = sArg === 'all' ? ['running', 'interrupted', 'ready'] : sArg.split(',');
  const outDir = arg('out', path.join(root, '.dev', 'shots'));
  require('fs').mkdirSync(outDir, { recursive: true });
  const steps = (arg('steps', '') || '').split(';').map((s) => s.trim()).filter(Boolean);
  const name = arg('name', '');
  const dsf = parseFloat(arg('dsf', '1'));
  const browser = await chromium.launch();
  const shots = [];
  for (const s of scenarios) {
    const ctx = await browser.newContext({ viewport: { width: Math.max(w, 400), height: Math.max(h, 300) }, deviceScaleFactor: dsf });
    const page = await ctx.newPage();
    const errs = [];
    page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
    page.on('pageerror', (e) => errs.push('pageerror: ' + e.message));
    await page.goto('file://' + built + '?c=' + id + '&s=' + s + '&w=' + w + '&h=' + h + '&frozen=1');
    await page.waitForFunction(() => window.__lab && window.__lab.ready);
    await page.waitForTimeout(250);
    const base = path.join(outDir, id + '-' + s + '-' + w + 'x' + h + (name ? '-' + name : ''));
    await runSteps(page, steps, base, w, h, shots, dsf);
    await page.waitForTimeout(150);
    const f = base + '.png';
    await page.locator('#frame').screenshot({ path: f });
    shots.push(f);
    if (errs.length) console.log('CONSOLE ERRORS (' + s + '):\n  ' + errs.join('\n  '));
    await ctx.close();
  }
  await browser.close();
  console.log(shots.join('\n'));
})().catch((e) => { console.error(e); process.exit(1); });
