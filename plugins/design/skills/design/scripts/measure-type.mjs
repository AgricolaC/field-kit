#!/usr/bin/env node
// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/BarryThrill/design-measure
//   Path:      scripts/measure-type.mjs
//   Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
//   Author:    Barry Aljawari <barry.aljawari@gmail.com>
//   License:   MIT
//   Adapted:   plugins/design/skills/design/scripts/measure-type.mjs: unmodified body
// ---------------------------------------------------------------
// measure-type.mjs -- read the typography a real site actually sets, so a type decision rests on
// a count instead of on taste.
//
// WHY THIS EXISTS
//
// RESEARCH_PROTOCOL.md requires a sweep of 8-12 real, current sites with the raw sample kept on
// every finding. Nothing measured the type on them, so the sweep produced screenshots and
// impressions and the typeface decision was made by whoever was writing at the time -- which is a
// preference wearing a document's clothes, and section 14.1 already says a "best fonts of <year>"
// article is Tier 4 and may not carry a decision.
//
// A rendered page knows the answer exactly. It knows which family is resolved for a heading and
// for body text, what the two sizes are, what the weights and the tracking are, and how many
// characters fit on a line. Those are facts, they are countable across a sample, and a ratio
// between the display step and the body step is a decision the market has already made in public.
//
// WHAT IT REPORTS, per URL
//   the resolved family for the largest heading and for body text (getComputedStyle resolves the
//   stack, so a fallback shows up as the fallback rather than as the author's first wish)
//   the display size, the body size, and the ratio between them (body and ratio come back
//   empty on a page with under 200 characters of running text -- unknown, not guessed)
//   weights, letter-spacing, line-height
//   whether a webfont is loaded at all, and which families document.fonts holds
//
// Then a frequency table across the whole sample: which families recur, which ratios cluster.
//
//   measure-type.mjs --urls a.txt|url,url [--out report.json] [--viewport 1440x900]
//                    [--project-root DIR] [--cookie name=value] [--csv report.csv]
//
// Exit: 0 measured · 2 nothing could be measured · 3 the check could not run.
//
// It reports what the sample does. It never says what this project should do: a market that all
// sets one family is a fact, and whether to join it or break from it is an art-direction decision
// with a Because: line. Section 14 of the protocol on frequency counts applies unchanged -- a
// count is evidence of a convention, not permission to copy one.

import { writeFileSync, readFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const MEASURED = 0, NOTHING = 2, CANNOT_RUN = 3;

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  return i === -1 ? fallback : (process.argv[i + 1] ?? fallback);
}

const projectRoot = (arg('project-root', process.cwd()) || '').replace(/\/+$/, '');

async function loadChromium() {
  for (const base of [projectRoot + '/', process.cwd() + '/', import.meta.url]) {
    try {
      const req = createRequire(typeof base === 'string' ? pathToFileURL(base) : base);
      const mod = await import(pathToFileURL(req.resolve('playwright-core')).href);
      return (mod.default ?? mod).chromium;
    } catch {}
  }
  // pnpm does not link a transitive dependency at the top level, so require.resolve fails in a
  // project that has playwright installed and working.
  const { readdirSync } = await import('node:fs');
  const fromStore = async (root) => {
    try {
      // Both layouts. npm puts the package straight into node_modules; pnpm hides it in .pnpm
      // and links it. Written for pnpm first, which made the plugin's own npm-installed copy --
      // the whole point of the fallback -- invisible to the code added to find it.
      const plain = `${root}/node_modules/playwright-core/index.js`;
      if (existsSync(plain)) {
        const mod = await import(pathToFileURL(plain).href);
        return (mod.default ?? mod).chromium;
      }
      const store = `${root}/node_modules/.pnpm`;
      const dir = readdirSync(store).find((d) => /^playwright-core@/.test(d));
      if (!dir) return null;
      const mod = await import(pathToFileURL(`${store}/${dir}/node_modules/playwright-core/index.js`).href);
      return (mod.default ?? mod).chromium;
    } catch {
      return null;
    }
  };
  const here = await fromStore(projectRoot);
  if (here) return here;

  // The plugin's own copy, never another project's. A project's node_modules belongs to that
  // project: borrowing a neighbour's driver attributes a measurement to a setup nobody chose,
  // and saying so out loud does not make it right. The plugin already supplies culori and
  // apca-w3 for check-contrast; playwright-core is there for the same reason -- these are the
  // plugin's tools, so the plugin brings what they need.
  const mine = await fromStore(new URL('.', import.meta.url).pathname);
  if (mine) return mine;
  return null;
}

const urlsArg = arg('urls', null);
if (!urlsArg) {
  console.error('usage: measure-type.mjs --urls <file|url,url,...> [--out report.json] [--csv report.csv]');
  console.error('                        [--viewport 1440x900] [--project-root DIR] [--cookie name=value]');
  process.exit(CANNOT_RUN);
}

const urls = (existsSync(urlsArg) ? readFileSync(urlsArg, 'utf8').split('\n') : urlsArg.split(','))
  .map((u) => u.trim())
  .filter((u) => u && !u.startsWith('#'))
  // file:// is a URL too. Prepending https:// to one produced `https://file:///path` and
  // ERR_NAME_NOT_RESOLVED, so a static export, a saved page or a local fixture could not be
  // measured at all -- and a bare host still needs the scheme it omitted.
  .map((u) => (/^[a-z][a-z0-9+.-]*:\/\//i.test(u) ? u : `https://${u}`));

const [vw, vh] = (arg('viewport', '1440x900') || '1440x900').split('x').map(Number);

const chromium = await loadChromium();
if (!chromium) {
  console.error('measure-type: playwright-core not found. Pass --project-root to a project that has it.');
  process.exit(CANNOT_RUN);
}

// Consent dialogs cover the fold on every European site, and a dialog's own type is not the
// site's type. RESEARCH_PROTOCOL section 17.2 names this for screenshots; a measurement has the
// same problem and less excuse, because measuring the wrong element is silent.
const ACCEPT = [
  '#onetrust-accept-btn-handler',
  'button#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
  'button#CybotCookiebotDialogBodyButtonAccept',
  '[aria-label*="Accept" i]',
  'button:has-text("Accept all")', 'button:has-text("Accept All")',
  'button:has-text("Godkänn alla")', 'button:has-text("Godkänn")',
  'button:has-text("Tillåt alla")', 'button:has-text("Acceptér alle")',
  'button:has-text("Accept")', 'button:has-text("OK")',
];

const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || undefined,
  args: ['--disable-lcd-text', '--font-render-hinting=none'],
});

const rows = [];

for (const url of urls) {
  const ctx = await browser.newContext({ viewport: { width: vw, height: vh }, locale: 'sv-SE' });
  const cookies = process.argv.filter((a, i) => process.argv[i - 1] === '--cookie');
  if (cookies.length) {
    const { hostname } = new URL(url);
    await ctx.addCookies(cookies.map((c) => {
      const i = c.indexOf('=');
      return { name: c.slice(0, i), value: c.slice(i + 1), domain: hostname, path: '/', secure: false };
    }));
  }
  const page = await ctx.newPage();
  let row = { url, error: null };

  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await page.waitForTimeout(2500);
    for (const sel of ACCEPT) {
      try {
        const el = page.locator(sel).first();
        if (await el.isVisible({ timeout: 300 })) { await el.click({ timeout: 1200, force: true }); await page.waitForTimeout(700); break; }
      } catch {}
    }
    try { await page.evaluate(() => document.fonts && document.fonts.ready); } catch {}
    await page.waitForTimeout(400);

    row = { ...row, ...(await page.evaluate(() => {
      const px = (v) => Math.round(parseFloat(v) * 100) / 100;

      // The display step is the largest rendered text on the page, found by measuring rather than
      // by trusting h1: plenty of sites set their biggest type on a div, and an h1 hidden for SEO
      // would otherwise be reported as the display step.
      let biggest = null, biggestSize = 0;
      const walk = document.querySelectorAll('h1, h2, h3, p, div, span, a, li, dt, dd, figcaption');
      for (const el of walk) {
        const t = (el.textContent || '').trim();
        if (t.length < 3) continue;
        // Only elements whose own text is the visible text, so a wrapper is not credited with
        // its child's size.
        // Own text, and enough of it to be type rather than a fragment. Award work wraps every
        // letter in its own span for letter-by-letter reveals, so without a floor here the
        // "largest text" is a single character and its content gets read as the font name.
        const ownChars = Array.from(el.childNodes)
          .filter((n) => n.nodeType === 3)
          .reduce((sum, n) => sum + n.textContent.trim().length, 0);
        if (ownChars < 4) continue;
        const cs = getComputedStyle(el);
        if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 4 || r.height < 4) continue;
        const size = parseFloat(cs.fontSize);
        if (size > biggestSize) { biggestSize = size; biggest = el; }
      }

      // Body text is the size that the most running-text characters are set at, weighted by how
      // much text is at that size. The mode, not the average: an average is dragged around by one
      // large heading and reports a size that appears nowhere on the page.
      const counts = new Map();
      for (const el of document.querySelectorAll('p, li, dd, td')) {
        const t = (el.textContent || '').trim();
        if (t.length < 30) continue;
        const cs = getComputedStyle(el);
        if (cs.visibility === 'hidden' || cs.display === 'none') continue;
        const key = `${px(cs.fontSize)}|${cs.fontFamily}|${cs.fontWeight}|${px(cs.lineHeight) || 'normal'}|${cs.letterSpacing}`;
        counts.set(key, (counts.get(key) || 0) + t.length);
      }
      let bodyKey = null, bodyChars = 0;
      for (const [k, n] of counts) if (n > bodyChars) { bodyChars = n; bodyKey = k; }
      // A page whose longest text block is a display line has no body text to measure, and a
      // guessed body size gets averaged into the frequency table where nobody can see it was a
      // guess. Below 200 characters the answer is "unknown", not a number.
      if (bodyChars < 200) bodyKey = null;

      const describe = (el) => {
        if (!el) return null;
        const cs = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        // Measure in characters: rendered width divided by the average advance of the text as it
        // is actually set. More honest than a ch unit, which uses the "0" glyph.
        // No measure-in-characters here. The obvious heuristic -- characters divided by an
        // estimated line count -- returns 4 for a two-word heading and is wrong for anything
        // that is not a full-width paragraph. check-responsive.sh owns line length, on running
        // text, where the question is meaningful.
        return {
          family: cs.fontFamily,
          size: px(cs.fontSize),
          weight: cs.fontWeight,
          lineHeight: px(cs.lineHeight) || 'normal',
          letterSpacing: cs.letterSpacing,
          transform: cs.textTransform,
          tag: el.tagName.toLowerCase(),
        };
      };

      const loaded = [];
      try { document.fonts.forEach((f) => { if (f.status === 'loaded') loaded.push(f.family); }); } catch {}

      const [bSize, bFamily, bWeight, bLine, bTrack] = (bodyKey || '||||').split('|');
      return {
        display: describe(biggest),
        body: bodyKey ? {
          family: bFamily, size: parseFloat(bSize), weight: bWeight,
          lineHeight: bLine, letterSpacing: bTrack, chars: 0,
        } : null,
        rootFamily: getComputedStyle(document.documentElement).fontFamily,
        webfonts: Array.from(new Set(loaded)),
      };
    }))};

    if (row.display && row.body) {
      row.ratio = Math.round((row.display.size / row.body.size) * 100) / 100;
    }
  } catch (e) {
    row.error = String(e).split('\n')[0].slice(0, 100);
  }

  rows.push(row);
  const f = (s) => (s || '').split(',')[0].replace(/["']/g, '').trim();
  console.log(
    row.error
      ? `${url}\n  FAILED  ${row.error}`
      : `${url}\n  display ${row.display?.size ?? '?'}px ${f(row.display?.family)} w${row.display?.weight ?? '?'} ls${row.display?.letterSpacing ?? '?'}\n` +
        `  body    ${row.body?.size ?? '?'}px ${f(row.body?.family)} w${row.body?.weight ?? '?'} lh${row.body?.lineHeight ?? '?'}\n` +
        `  ratio   ${row.ratio ?? '?'}   webfonts: ${(row.webfonts || []).slice(0, 4).join(', ') || 'none'}`,
  );
  await ctx.close();
}

await browser.close();

const ok = rows.filter((r) => !r.error);
if (ok.length === 0) {
  console.error('\nmeasure-type: nothing could be measured.');
  process.exit(NOTHING);
}

// The frequency table. A count over the sample is the point; one site is an anecdote.
const first = (s) => (s || '').split(',')[0].replace(/["']/g, '').trim();
const tally = (key) => {
  const m = new Map();
  for (const r of ok) {
    const v = key(r);
    if (v) m.set(v, (m.get(v) || 0) + 1);
  }
  return [...m.entries()].sort((a, b) => b[1] - a[1]);
};

console.log(`\n=== ${ok.length} of ${rows.length} sites measured, ${vw}px ===`);
console.log('\ndisplay family:');
for (const [v, n] of tally((r) => first(r.display?.family))) console.log(`  ${n}/${ok.length}  ${v}`);
console.log('\nbody family:');
for (const [v, n] of tally((r) => first(r.body?.family))) console.log(`  ${n}/${ok.length}  ${v}`);
console.log('\nbody size:');
for (const [v, n] of tally((r) => r.body?.size && `${r.body.size}px`)) console.log(`  ${n}/${ok.length}  ${v}`);
console.log('\ndisplay:body ratio:');
for (const [v, n] of tally((r) => r.ratio && `${r.ratio}x`)) console.log(`  ${n}/${ok.length}  ${v}`);
console.log('\ndisplay weight:');
for (const [v, n] of tally((r) => r.display?.weight)) console.log(`  ${n}/${ok.length}  ${v}`);

const out = arg('out', null);
if (out) { writeFileSync(out, JSON.stringify({ viewport: [vw, vh], rows }, null, 2)); console.log(`\nwrote ${out}`); }
const csv = arg('csv', null);
if (csv) {
  const head = 'url,display_family,display_size,display_weight,display_tracking,body_family,body_size,body_weight,body_line_height,ratio,webfonts';
  const lines = ok.map((r) => [
    r.url, first(r.display?.family), r.display?.size, r.display?.weight, r.display?.letterSpacing,
    first(r.body?.family), r.body?.size, r.body?.weight, r.body?.lineHeight, r.ratio,
    (r.webfonts || []).join(' '),
  ].map((v) => `"${String(v ?? '').replace(/"/g, '""')}"`).join(','));
  writeFileSync(csv, [head, ...lines].join('\n') + '\n');
  console.log(`wrote ${csv}`);
}

console.log('\nmeasure-type: this reports what the sample does, never what this project should do.');
console.log('A count is evidence of a convention (RESEARCH_PROTOCOL section 14), not permission to copy one.');
process.exit(MEASURED);
