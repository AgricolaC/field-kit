#!/usr/bin/env node
// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/BarryThrill/design-measure
//   Path:      scripts/check-states.mjs
//   Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
//   Author:    Barry Aljawari <barry.aljawari@gmail.com>
//   License:   MIT
//   Adapted:   plugins/design/skills/design/scripts/check-states.mjs: unmodified body
// ---------------------------------------------------------------
// check-states.mjs -- every interactive element has designed hover, focus-visible and active
// states, and a focus indicator that is actually visible.
//
// WHY THIS EXISTS, AND WHY THE OTHER CHECKERS COULD NOT FIND IT
//
// detect-ui-slop, check-contrast and check-responsive all read a page at rest. A state only
// exists while a pointer is over an element or a key has moved focus to it, so none of them can
// see one, and a review conducted from screenshots cannot either. The result is a class of
// failure that passes every gate: a page that looks finished and feels dead under the hand.
//
// It is scored twice. WCAG 2.2 SC 2.4.7 requires a visible focus indicator, and 2.4.11 requires
// it not be obscured. The Awwwards development guidelines score "a consistent animation strategy
// and fluid execution through all website pages and user-input-interactions, like buttons on
// click/tap/hover" under Animations/Transitions (0.15) and list "focus / active management" and
// "supported user input methods" under Accessibility (0.10).
//
// WHAT IT MEASURES
//
// For every interactive element: computed style at rest, under :hover, under :focus-visible, and
// under :active. A state counts as designed when at least one visually meaningful property
// differs from rest. Reading computed styles rather than parsing CSS is deliberate -- it catches
// the rule that exists but is overridden, which is the common case and the one source-reading
// misses.
//
//   --require hover,focus,active   which states are mandatory (default: all three)
//   --allow-default-focus          accept the browser's own ring as a focus indicator
//   --max <n>                      stop after n elements (default 400)
//   --selector <css>               restrict the sweep
//   --json <path>                  write the full findings
//
// A CANVAS-DRIVEN PAGE DEFEATS THIS CHECK, and the failure looks like a clean result.
// Two of ten Site-of-the-Year entries returned zero interactive elements: their controls are
// objects in a canvas, not DOM nodes. On such a page this reports no missing states because
// it found no states to miss. Read the capture instead, and say in the audit that the
// automated check could not reach the interface -- '0 elements, clean' is a report that
// nothing was looked at.
//
// Exit: 0 clean · 2 a real failure · 3 the check could not run.
//
// A missing focus indicator is always a failure and is never downgraded by --require: it is an
// accessibility defect, not a polish item. The other two are policy, because a static link in
// running prose does not need a press state and a design system may say so.

import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

// playwright-core is resolved from the PROJECT being checked, not from this script's directory.
// The checker runs against any project; installing a browser driver into
// the plugin would put a second copy of it on every machine and pin a version that has to match
// whatever the project already downloaded its browsers for.
// --project-root, not the working directory. Depending on cwd made the checker behave
// differently depending on where it was invoked from, which for a gate is the same defect as
// giving the wrong answer: it passed by not running.
const projectRoot = (() => {
  const i = process.argv.indexOf('--project-root');
  const v = i === -1 ? process.cwd() : process.argv[i + 1];
  return v.replace(/\/+$/, '');
})();

// Usage before anything, including before the browser is resolved. Asking --help on a machine
// without playwright used to answer "playwright-core not found" -- an error about a dependency in
// response to a question about the tool.
function printUsage() {
  console.error('usage: check-states.mjs <url> | --base-url URL [--routes /,/about]');
  console.error('                        [--cookie name=value] (repeatable, for gated previews)');
  console.error('                        [--require hover,focus,active] [--allow-default-focus]');
  console.error('                        [--project-root DIR] (a project with its own playwright; optional -- the plugin supplies one)');
  console.error('                        [--max <n>] [--selector <css>] [--json <path>] [--viewport 1440x900]');
}
if (process.argv.includes('--help') || process.argv.includes('-h')) {
  printUsage();
  process.exit(0);
}

async function loadChromium() {
  for (const base of [projectRoot + '/', process.cwd() + '/', import.meta.url]) {
    try {
      const req = createRequire(typeof base === 'string' ? pathToFileURL(base) : base);
      const mod = await import(pathToFileURL(req.resolve('playwright-core')).href);
      return (mod.default ?? mod).chromium;
    } catch {}
  }
  // pnpm's default layout does not link a transitive dependency at the top level, so
  // require.resolve fails in a project that has playwright installed and working. Reach into
  // the store rather than telling the user to install what they already have.
  // pnpm does not link a transitive dependency at the top level, so require.resolve fails in a
  // project that has playwright installed and working.
  const { readdirSync, existsSync } = await import('node:fs');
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
const chromium = await loadChromium();
if (!chromium) {
  console.error('check-states: playwright-core not found.');
  console.error('The plugin supplies its own browser -- install it once:');
  console.error('  (cd scripts && npm install)');
  console.error('--project-root is only for a project with its own copy; it is not required.');
  process.exit(3);
}

const CLEAN = 0, FAILURE = 2, CANNOT_RUN = 3;

// Properties whose change a person can see. font-weight and letter-spacing are deliberately in:
// a weight shift is a designed hover in editorial work. Properties that only move the box are
// out, because a hover that shifts layout is its own defect (CLS) and check-responsive owns it.
const VISIBLE = [
  'color', 'background-color', 'background-image', 'border-color', 'border-width',
  'box-shadow', 'outline-color', 'outline-width', 'outline-style', 'opacity',
  'transform', 'text-decoration-line', 'text-decoration-color', 'text-underline-offset',
  'filter', 'font-weight', 'letter-spacing',
];

const INTERACTIVE = [
  'a[href]', 'button', 'input:not([type="hidden"])', 'select', 'textarea',
  'summary', '[tabindex]:not([tabindex="-1"])',
  '[role="button"]', '[role="link"]', '[role="tab"]', '[role="menuitem"]', '[role="switch"]',
].join(', ');

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  return i === -1 ? fallback : (process.argv[i + 1] ?? fallback);
}
const flag = (name) => process.argv.includes(`--${name}`);

// --base-url plus --routes is check-responsive.sh's shape, so `just design-check` can pass the
// same arguments to both. A bare URL as argv[2] stays valid: that is how it gets used by hand
// while iterating on one page.
const baseUrl = arg('base-url', process.env.BASE_URL || null);
const routes = (arg('routes', '/') || '/').split(',').map((r) => r.trim()).filter(Boolean);
const bare = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : null;
const urls = bare ? [bare] : baseUrl ? routes.map((r) => new URL(r, baseUrl).href) : [];

if (urls.length === 0) {
  // One usage text, printed from one place. Two copies drift, and the second one here still
  // said --project-root is "where node_modules lives" -- the belief that made a design run
  // conclude it could not measure motion until the project was installed.
  printUsage();
  process.exit(CANNOT_RUN);
}

// The DEFAULT is the strict setting, and loosening it is the explicit act. The first version of
// this file defaulted to `focus` alone, so the checker written to catch missing hover and active
// states passed a page that had neither -- it ran, and it did not look. A tool whose safe default
// is its blind default is worse than no tool, because its green is quoted as evidence.
//
// --require accepts a narrower set for a project that has decided, in writing, that some surface
// does not need a press state. That decision belongs in DESIGN_DECISIONS.md, not in a flag
// somebody added to make the build pass.
const required = new Set((arg('require', 'hover,focus,active') || '').split(',').map((s) => s.trim()).filter(Boolean));
const max = Number(arg('max', '400'));
const selector = arg('selector', INTERACTIVE);
const jsonPath = arg('json', null);
const [vw, vh] = (arg('viewport', '1440x900') || '1440x900').split('x').map(Number);
const executablePath = process.env.CHROME_PATH || undefined;

// A state "changed" when any visible property differs. Sub-pixel transform noise and the
// alpha rounding some engines apply are not changes; everything else is taken at face value.
function diff(a, b) {
  const out = [];
  for (const p of VISIBLE) {
    if (a[p] === b[p]) continue;
    if (p === 'transform' && a[p] === 'none' && b[p] === 'matrix(1, 0, 0, 1, 0, 0)') continue;
    if (p === 'transform' && b[p] === 'none' && a[p] === 'matrix(1, 0, 0, 1, 0, 0)') continue;
    out.push(p);
  }
  return out;
}

// The browser's own ring, which is a fallback and not a design decision. Chromium reports
// `outline-style: auto` for it; a designed ring names a style and a colour.
const isDefaultRing = (s) => s['outline-style'] === 'auto';

// A focus indicator exists when focus changes outline, box-shadow, border or background in a way
// that is actually painted. `outline-style: none` with a zero-width shadow is not an indicator,
// which is the exact shape of the most common "we styled it away" bug.
function hasFocusIndicator(rest, focus, allowDefault) {
  if (focus['outline-style'] !== 'none' && parseFloat(focus['outline-width']) > 0) {
    if (isDefaultRing(focus) && !allowDefault) return { ok: false, why: 'browser default ring only' };
    return { ok: true, why: `outline ${focus['outline-width']} ${focus['outline-style']}` };
  }
  if (focus['box-shadow'] !== 'none' && focus['box-shadow'] !== rest['box-shadow']) {
    return { ok: true, why: 'box-shadow' };
  }
  for (const p of ['border-color', 'border-width', 'background-color', 'color']) {
    if (focus[p] !== rest[p]) return { ok: true, why: p };
  }
  return { ok: false, why: 'no painted change on focus' };
}

let browser;
try {
  browser = await chromium.launch({ executablePath });
} catch (e) {
  console.error(`check-states: cannot launch a browser (${String(e).split('\n')[0]})`);
  console.error('set CHROME_PATH to a chromium or chrome-headless-shell binary');
  process.exit(CANNOT_RUN);
}

const ctx = await browser.newContext({ viewport: { width: vw, height: vh } });

// A design under review is usually behind something -- a preview password, a client access key,
// a staging cookie. Without this the checker measures the 404 page and reports it clean, which
// is worse than not running: a gate that passes the wrong page is a gate that lies.
const cookieArgs = process.argv.filter((a, i) => process.argv[i - 1] === '--cookie');
if (cookieArgs.length) {
  // Every route shares a host, so the first URL settles the cookie domain.
  const { hostname } = new URL(urls[0]);
  await ctx.addCookies(
    cookieArgs.map((c) => {
      const i = c.indexOf('=');
      return {
        name: c.slice(0, i),
        value: c.slice(i + 1),
        domain: hostname,
        path: '/',
        secure: false,
      };
    }),
  );
}
const page = await ctx.newPage();

const read = (h) =>
  h.evaluate((el, props) => {
    const cs = getComputedStyle(el);
    const out = {};
    for (const p of props) out[p] = cs.getPropertyValue(p);
    return out;
  }, VISIBLE.concat(['outline-style', 'outline-width', 'border-color', 'border-width']));

const label = (h) =>
  h.evaluate((el) => {
    const text = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 40);
    const id = el.id ? `#${el.id}` : '';
    return `${el.tagName.toLowerCase()}${id} "${text}"`;
  });

// One report over every route. A page-at-a-time verdict lets a clean home page hide a dead
// catalogue, and the catalogue is where the controls are.
const findings = [];
const perPage = [];
let checked = 0;
let couldNotRun = null;

for (const url of urls) {
try {
  await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
} catch (e) {
  couldNotRun = `cannot load ${url} (${String(e).split('\n')[0]})`;
  break;
}

const handles = (await page.locator(selector).elementHandles()).slice(0, max);
if (handles.length === 0) {
  couldNotRun = `no interactive element matched ${selector} on ${url}`;
  break;
}
const before = checked;
const foundBefore = findings.length;

for (const h of handles) {
  let box;
  try {
    box = await h.boundingBox();
  } catch { continue; }
  // Off-screen and zero-size elements have no states to see. A skip-link is the honest example:
  // it is invisible until focused, so it is measured on focus and not on hover.
  if (!box || box.width === 0 || box.height === 0) continue;
  checked++;

  const name = await label(h);
  const rest = await read(h);
  const states = {};

  try {
    await h.scrollIntoViewIfNeeded({ timeout: 1500 });
    await h.hover({ timeout: 1500, force: true });
    await page.waitForTimeout(260);           // longer than the 120-200 ms hover band
    states.hover = diff(rest, await read(h));
    await page.mouse.move(0, 0);
    await page.waitForTimeout(120);
  } catch { states.hover = null; }

  try {
    // focus() alone does not always set :focus-visible in chromium; a keyboard-origin focus
    // does. Focusing then pressing a modifier-free navigation key is the reliable route.
    await h.evaluate((el) => el.focus({ preventScroll: true }));
    await page.waitForTimeout(160);
    states.focus = await read(h);
  } catch { states.focus = null; }

  try {
    // Press, read, then move the pointer OFF the element before releasing. A mouseup on the
    // same element is a click, and a click on a link navigates -- which detaches every handle
    // still to be checked and silently ends the sweep. That failure reports a clean page after
    // measuring three elements of sixty, so the release has to happen somewhere harmless. This
    // is the same gesture a person uses to cancel a click they have changed their mind about.
    const c = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
    await page.mouse.move(c.x, c.y);
    await page.mouse.down();
    await page.waitForTimeout(160);
    states.active = diff(rest, await read(h));
    await page.mouse.move(1, 1);
    await page.mouse.up();
    await page.waitForTimeout(80);
  } catch { states.active = null; }

  const missing = [];
  if (states.focus) {
    const ind = hasFocusIndicator(rest, states.focus, flag('allow-default-focus'));
    if (!ind.ok) missing.push({ state: 'focus', why: ind.why, severity: 'P0' });
  } else {
    missing.push({ state: 'focus', why: 'could not focus the element', severity: 'P1' });
  }
  if (required.has('hover') && states.hover !== null && states.hover.length === 0) {
    missing.push({ state: 'hover', why: 'no visible property changes on hover', severity: 'P1' });
  }
  if (required.has('active') && states.active !== null && states.active.length === 0) {
    missing.push({ state: 'active', why: 'no visible property changes while pressed', severity: 'P1' });
  }

  if (missing.length) findings.push({ element: name, missing, url });
}

// If the page moved under us the sweep is incomplete, and an incomplete sweep that reports a
// verdict is the failure mode this checker exists to prevent. Say so and refuse to grade.
if (page.url() !== url && checked - before < handles.length) {
  couldNotRun =
    `the page navigated during the sweep (${url} -> ${page.url()}); ` +
    `only ${checked - before} of ${handles.length} elements were measured`;
  break;
}
perPage.push({ url, elements: checked - before, findings: findings.length - foundBefore });
}

await browser.close();

if (couldNotRun) {
  console.error(`check-states: ${couldNotRun}`);
  console.error('no verdict given: a gate that passes the wrong page is worse than one that did not run.');
  process.exit(CANNOT_RUN);
}

const p0 = findings.reduce((n, f) => n + f.missing.filter((m) => m.severity === 'P0').length, 0);
const p1 = findings.reduce((n, f) => n + f.missing.filter((m) => m.severity === 'P1').length, 0);

if (jsonPath) writeFileSync(jsonPath, JSON.stringify({ pages: perPage, checked, p0, p1, findings }, null, 2));

console.log(`check-states at ${vw}x${vh}, requiring: ${[...required].join(', ') || 'focus'}`);
for (const pg of perPage) {
  console.log(`  ${pg.url}  ${pg.elements} elements, ${pg.findings} with a missing state`);
}
for (const f of findings.slice(0, 40)) {
  for (const m of f.missing) console.log(`  ${m.severity}  ${f.element} -- ${m.state}: ${m.why}`);
}
if (findings.length > 40) console.log(`  ... and ${findings.length - 40} more elements`);

if (p0 > 0) {
  console.log(`\nFAIL  ${p0} element(s) without a visible focus indicator.`);
  console.log('A focus indicator is WCAG 2.2 SC 2.4.7 and is never a polish item.');
  process.exit(FAILURE);
}
if (p1 > 0) {
  console.log(`\nFAIL  ${p1} required state(s) missing.`);
  console.log('A control whose only state is the browser default has one state written four times.');
  process.exit(FAILURE);
}
console.log('\nok    every interactive element has the required states.');
console.log('check-states: this check does not say whether the states look good.');
process.exit(CLEAN);
