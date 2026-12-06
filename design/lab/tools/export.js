#!/usr/bin/env node
/* Export PNGs for review without opening the lab.
     node tools/export.js --top c05,c12,c17,c22,c10 [--out exports] [--allow-partial] [--no-sheet] [--no-top]

   Writes into exports/ (default):
     contact-sheet.png                 all 25, Running, laid out at 1440x900  (3380 px wide)
     contact-sheet-interrupted.png     same, Interrupted
     contact-sheet-ready.png           same, Ready
     contact-sheet-1100.png            all 25 laid out at 1100x720 (the smaller-desktop sanity check)
     top-<rank>-<id>-<slug>-<state>.png   full-size 1440x900 at 2x for each top-five concept:
                                       running, interrupted, ready, ready-evidence (evidence opened through the
                                       contract hook [data-rf-open=evidence]) and ready-skill (a skill description
                                       opened through [data-rf=skill])
     top-<rank>-<id>-<slug>-1100.png   the same concept at 1100x720, Running
   Each concept is shot in its own page through the dev harness, frozen, so the clock and the animation are deterministic. */
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');

function arg(n, d) { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; }
function flag(n) { return process.argv.indexOf('--' + n) >= 0; }
const ROOT = path.resolve(__dirname, '..');
const OUT = path.resolve(ROOT, arg('out', 'exports'));
fs.mkdirSync(OUT, { recursive: true });
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

(async () => {
  const gallery = execFileSync('node', [path.join(__dirname, 'build.js')], { encoding: 'utf8' }).trim().split('\n').pop().split('  ')[0];
  const browser = await chromium.launch();
  const written = [];
  const problems = [];

  async function check(page) {
    const info = await page.evaluate(() => ({ n: window.RF.concepts.length, errs: window.RF.registerErrors, names: window.RF.concepts.map((c) => c.id + ':' + c.name) }));
    if ((info.n !== 25 || info.errs.length) && !flag('allow-partial')) {
      console.error('Expected 25 registered concepts without errors, found ' + info.n + '. Errors: ' + JSON.stringify(info.errs));
      console.error('Pass --allow-partial to export anyway.');
      process.exit(1);
    }
    return info;
  }

  /* ---- contact sheets ---- */
  if (!flag('no-sheet')) {
    const sheets = [['contact-sheet.png', 'running', '1440x900'], ['contact-sheet-interrupted.png', 'interrupted', '1440x900'], ['contact-sheet-ready.png', 'ready', '1440x900'], ['contact-sheet-1100.png', 'running', '1100x720']];
    for (const [file, sc, vp] of sheets) {
      const ctx = await browser.newContext({ viewport: { width: 3440, height: 1400 }, deviceScaleFactor: 1 });
      const page = await ctx.newPage();
      page.on('console', (m) => { if (m.type() === 'error') problems.push(file + ': ' + m.text()); });
      page.on('pageerror', (e) => problems.push(file + ': pageerror ' + e.message));
      await page.goto('file://' + gallery + '#/sheet?fit=0&s=' + sc + '&vp=' + vp);
      await page.waitForFunction(() => window.__gallery && window.__gallery.sheetReady, null, { timeout: 20000 });
      await check(page);
      await page.waitForTimeout(900);
      const f = path.join(OUT, file);
      await page.locator('#sheet').screenshot({ path: f });
      written.push(f);
      await ctx.close();
    }
  }

  /* ---- top five, full size ---- */
  const top = (arg('top', '') || '').split(',').map((s) => s.trim()).filter(Boolean);
  if (!flag('no-top') && top.length) {
    for (let i = 0; i < top.length; i++) {
      const id = top[i], rank = i + 1;
      const built = execFileSync('node', [path.join(__dirname, 'build.js'), '--dev', id], { encoding: 'utf8' }).trim().split('\n').pop();
      const plan = [
        { name: 'running', s: 'running', w: 1440, h: 900, dsf: 2, steps: [] },
        { name: 'interrupted', s: 'interrupted', w: 1440, h: 900, dsf: 2, steps: [] },
        { name: 'ready', s: 'ready', w: 1440, h: 900, dsf: 2, steps: [] },
        { name: 'ready-evidence', s: 'ready', w: 1440, h: 900, dsf: 2, steps: ['[data-rf-open=evidence]'] },
        { name: 'ready-skill', s: 'ready', w: 1440, h: 900, dsf: 2, steps: ['[data-rf=skill]'] },
        { name: '1100', s: 'running', w: 1100, h: 720, dsf: 1, steps: [] }
      ];
      let cname = id;
      for (const p of plan) {
        const ctx = await browser.newContext({ viewport: { width: p.w, height: p.h }, deviceScaleFactor: p.dsf });
        const page = await ctx.newPage();
        page.on('console', (m) => { if (m.type() === 'error') problems.push(id + '/' + p.name + ': ' + m.text()); });
        page.on('pageerror', (e) => problems.push(id + '/' + p.name + ': pageerror ' + e.message));
        await page.goto('file://' + built + '?c=' + id + '&s=' + p.s + '&w=' + p.w + '&h=' + p.h + '&frozen=1');
        await page.waitForFunction(() => window.__lab && window.__lab.ready);
        const nm = await page.evaluate(() => (window.__lab.def ? window.__lab.def.name : null));
        if (!nm) { problems.push(id + ': not registered'); await ctx.close(); break; }
        cname = nm;
        await page.waitForTimeout(500);
        for (const sel of p.steps) {
          try { await page.locator(sel + ':visible').first().click({ timeout: 3000 }); await page.waitForTimeout(500); }
          catch (e) { problems.push(id + '/' + p.name + ': hook ' + sel + ' not clickable'); }
        }
        const f = path.join(OUT, 'top-' + rank + '-' + id + '-' + slug(cname) + '-' + p.name + '.png');
        await page.locator('#frame').screenshot({ path: f });
        written.push(f);
        await ctx.close();
      }
    }
  }

  await browser.close();
  written.forEach((f) => console.log(path.relative(ROOT, f) + '  ' + Math.round(fs.statSync(f).size / 1024) + ' KB'));
  if (problems.length) { console.log('\nProblems:'); problems.forEach((p) => console.log('  ' + p)); process.exitCode = 1; }
  else console.log('\nExported ' + written.length + ' files, no console errors.');
})().catch((e) => { console.error(e); process.exit(1); });
