#!/usr/bin/env node
/* Screenshots of every concept for side-by-side judging.
     node tools/judge-shots.js [--out .dev/judge]
   Writes <id>-running|interrupted|ready-1440x900.png and <id>-running-1100x720.png for every registered concept,
   frozen, one page per concept, through the dev harness. */
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { chromium } = require('playwright');

const i = process.argv.indexOf('--out');
const ROOT = path.resolve(__dirname, '..');
const OUT = path.resolve(ROOT, i >= 0 ? process.argv[i + 1] : '.dev/judge');
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const ids = fs.readdirSync(path.join(ROOT, 'src', 'concepts')).filter((f) => /^c\d\d-.*\.js$/.test(f)).map((f) => f.slice(0, 3)).sort();
  const browser = await chromium.launch();
  const plan = [['running', 1440, 900], ['interrupted', 1440, 900], ['ready', 1440, 900], ['running', 1100, 720]];
  const errs = [];
  for (const id of ids) {
    const built = execFileSync('node', [path.join(__dirname, 'build.js'), '--dev', id], { encoding: 'utf8' }).trim().split('\n').pop();
    for (const [s, w, h] of plan) {
      const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
      const page = await ctx.newPage();
      page.on('console', (m) => { if (m.type() === 'error') errs.push(id + ' ' + s + ': ' + m.text()); });
      page.on('pageerror', (e) => errs.push(id + ' ' + s + ': ' + e.message));
      await page.goto('file://' + built + '?c=' + id + '&s=' + s + '&w=' + w + '&h=' + h + '&frozen=1');
      await page.waitForFunction(() => window.__lab && window.__lab.ready);
      await page.waitForTimeout(450);
      await page.locator('#frame').screenshot({ path: path.join(OUT, id + '-' + s + '-' + w + 'x' + h + '.png') });
      await ctx.close();
    }
    process.stdout.write(id + ' ');
  }
  await browser.close();
  console.log('\n' + ids.length + ' concepts, ' + ids.length * plan.length + ' screenshots in ' + path.relative(ROOT, OUT));
  if (errs.length) { console.log('Console errors:'); errs.forEach((e) => console.log('  ' + e)); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });
