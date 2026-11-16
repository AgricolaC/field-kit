#!/usr/bin/env node
// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/BarryThrill/design-measure
//   Path:      scripts/capture-motion.mjs
//   Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
//   Author:    Barry Aljawari <barry.aljawari@gmail.com>
//   License:   MIT
//   Adapted:   plugins/design/skills/design/scripts/capture-motion.mjs: unmodified body
// ---------------------------------------------------------------
// capture-motion.mjs -- capture what a screenshot structurally cannot: entrance motion, scroll
// reveals, hover states, and the transition between two pages.
//
// WHY THIS EXISTS
//
// shoot.sh takes a still at 1440 and 390, and a still cannot show a single thing that happens over
// time. Everything a reference site was actually admired for -- how it enters, what appears as you
// scroll, what a control does under the pointer, what happens between two pages -- was invisible to
// the sweep, and so it was invisible to the review, and so it never got built. The same blindness
// produced a delivery with no designed hover state on any of twenty-four controls: nobody was
// hiding it, there was simply no instrument that could see it.
//
// `measure-motion.mjs` gives the numbers. This gives the eyes. Run both.
//
// WHAT IT PRODUCES, per URL, under <out>/<slug>/
//   video.webm            the whole scripted session, start to finish
//   frames/NNN-label.png  one still per moment, labelled by what the moment IS
//   contact.jpg           every frame on one sheet, so a person can scan it without a player
//   scroll.gif            the scroll pass as a loop, when ffmpeg is present
//   manifest.json         what each frame is, with its timestamp
//
// THE SCRIPTED SESSION, and each step exists because a still misses it
//   load        frames across the first seconds: entrance motion, loaders, staggered reveals
//   scroll      viewport-sized steps to the bottom, a frame after each settles: the reveal grammar
//   hover       rest / hovered pairs on the first interactive elements: the state a still cannot hold
//   transition  click an internal link, frames DURING navigation: the between-pages moment
//
//   capture-motion.mjs --urls <file|url,...> --out DIR [--viewport 1440x900] [--project-root DIR]
//                      [--hovers N] [--scroll-steps N] [--no-video] [--reduced] [--cookie n=v]
//
// Exit: 0 captured · 2 nothing captured · 3 could not run.

import { writeFileSync, mkdirSync, readFileSync, existsSync, readdirSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const CAPTURED = 0, NOTHING = 2, CANNOT_RUN = 3;

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  return i === -1 ? fallback : (process.argv[i + 1] ?? fallback);
}
const flag = (n) => process.argv.includes(`--${n}`);
const projectRoot = (arg('project-root', process.cwd()) || '').replace(/\/+$/, '');

async function loadChromium() {
  for (const base of [projectRoot + '/', process.cwd() + '/', import.meta.url]) {
    try {
      const req = createRequire(typeof base === 'string' ? pathToFileURL(base) : base);
      const mod = await import(pathToFileURL(req.resolve('playwright-core')).href);
      return (mod.default ?? mod).chromium;
    } catch {}
  }
  // pnpm's default layout does not link a transitive dependency at the top level, so
  // require.resolve fails in a project that has playwright installed and working.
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
const outRoot = arg('out', null);
if (!urlsArg || !outRoot) {
  console.error('usage: capture-motion.mjs --urls <file|url,...> --out DIR [--viewport 1440x900]');
  console.error('                          [--project-root DIR] [--hovers N] [--scroll-steps N]');
  console.error('                          [--no-video] [--reduced] [--cookie name=value]');
  process.exit(CANNOT_RUN);
}
const urls = (existsSync(urlsArg) ? readFileSync(urlsArg, 'utf8').split('\n') : urlsArg.split(','))
  .map((u) => u.trim()).filter((u) => u && !u.startsWith('#'))
  // file:// is a URL too. Prepending https:// to one produced `https://file:///path` and
  // ERR_NAME_NOT_RESOLVED, so a static export, a saved page or a local fixture could not be
  // measured at all -- and a bare host still needs the scheme it omitted.
  .map((u) => (/^[a-z][a-z0-9+.-]*:\/\//i.test(u) ? u : `https://${u}`));

const [vw, vh] = (arg('viewport', '1440x900') || '1440x900').split('x').map(Number);
const hoverCount = Number(arg('hovers', '6'));
const scrollSteps = Number(arg('scroll-steps', '6'));
const wantVideo = !flag('no-video');

const chromium = await loadChromium();
if (!chromium) { console.error('capture-motion: playwright-core not found.');
  console.error('The plugin supplies its own browser -- install it once:');
  console.error('  (cd scripts && npm install)');
  console.error('--project-root is only for a project with its own copy; it is not required.'); process.exit(CANNOT_RUN); }

const hasFfmpeg = (() => { try { execFileSync('ffmpeg', ['-version'], { stdio: 'ignore' }); return true; } catch { return false; } })();

// Consent first, then everything else that covers a page a few seconds in. The newsletter
// dialog and the login prompt are the ones that ruin a capture: they appear AFTER the consent
// pass has run, so a single dismissal at load does not reach them, and they sit over the fold
// for the rest of the session.
const ACCEPT = [
  '#onetrust-accept-btn-handler', 'button#CybotCookiebotDialogBodyButtonAccept',
  'button#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
  '[aria-label*="Accept" i]', 'button:has-text("Accept all")', 'button:has-text("Accept All")',
  'button:has-text("Godkänn alla")', 'button:has-text("Godkänn")', 'button:has-text("Tillåt alla")',
  'button:has-text("Acceptér alle")', 'button:has-text("Accept")', 'button:has-text("OK")',
];

// Close controls, in the order a person would try them. Deliberately narrow: these only run
// against an element that already looks like a dialog, so a page whose own design uses a button
// labelled "close" is not touched.
const CLOSE = [
  '[aria-label*="close" i]', '[aria-label*="stäng" i]', '[aria-label*="dismiss" i]',
  'button[class*="close" i]', 'a[class*="close" i]', '[class*="modal" i] [class*="close" i]',
  '[class*="popup" i] [class*="close" i]', '[class*="newsletter" i] [class*="close" i]',
  'button:has-text("Nej tack")', 'button:has-text("No thanks")', 'button:has-text("Inte nu")',
];
const INTERACTIVE = 'a[href], button, [role="button"], summary, [role="tab"]';

// Dismiss what covers the page. Returns how many overlays it had to deal with, because a
// capture that suppressed six of them is a capture whose reader should be told.
async function clearOverlays(page) {
  let handled = 0;
  for (const list of [ACCEPT, CLOSE]) {
    for (const sel of list) {
      try {
        const el = page.locator(sel).first();
        if (await el.isVisible({ timeout: 200 })) {
          await el.click({ timeout: 1200, force: true });
          await page.waitForTimeout(500);
          handled++;
          break;
        }
      } catch {}
    }
  }
  // Escape closes a well-built dialog and does nothing to a page without one.
  try {
    if (await page.locator('[role="dialog"], dialog[open]').first().isVisible({ timeout: 200 })) {
      await page.keyboard.press('Escape');
      await page.waitForTimeout(400);
      handled++;
    }
  } catch {}
  // Last resort: hide what still covers the fold. Only elements that are fixed or absolutely
  // positioned, cover more than a quarter of the viewport, and name themselves a dialog --
  // never a section of the page's own layout.
  const hidden = await page.evaluate(() => {
    let n = 0;
    const looksLikeDialog = /modal|popup|overlay|newsletter|dialog|lightbox|interstitial|subscribe/i;
    for (const el of document.querySelectorAll('div,section,aside,dialog')) {
      const cs = getComputedStyle(el);
      if (cs.position !== 'fixed' && cs.position !== 'absolute') continue;
      if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      const r = el.getBoundingClientRect();
      if (r.width * r.height < innerWidth * innerHeight * 0.25) continue;
      const id = `${el.id} ${el.className}`;
      if (!looksLikeDialog.test(id) && el.getAttribute('role') !== 'dialog') continue;
      el.style.setProperty('display', 'none', 'important');
      n++;
    }
    document.documentElement.style.setProperty('overflow', 'auto', 'important');
    document.body.style.setProperty('overflow', 'auto', 'important');
    return n;
  }).catch(() => 0);
  return handled + hidden;
}

const slugify = (u) =>
  u.replace(/^https?:\/\//, '').replace(/[^a-zA-Z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 70).toLowerCase();

const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || undefined,
  args: ['--disable-lcd-text', '--font-render-hinting=none', '--enable-unsafe-swiftshader'],
});

let captured = 0;
const summary = [];

for (const url of urls) {
  const slug = slugify(url);
  const dir = `${outRoot}/${slug}`;
  const frameDir = `${dir}/frames`;
  mkdirSync(frameDir, { recursive: true });

  const manifest = { url, viewport: [vw, vh], startedAt: new Date().toISOString(), frames: [], notes: [] };
  let n = 0;
  let overlays = 0;                 // declared out here: the manifest note is written after the
  const t0 = Date.now();            // try block, and a let inside it would not be visible there.

  const ctx = await browser.newContext({
    viewport: { width: vw, height: vh },
    locale: 'sv-SE',
    reducedMotion: flag('reduced') ? 'reduce' : 'no-preference',
    ...(wantVideo ? { recordVideo: { dir, size: { width: vw, height: vh } } } : {}),
  });

  const cookies = process.argv.filter((a, i) => process.argv[i - 1] === '--cookie');
  if (cookies.length) {
    const { hostname } = new URL(url);
    await ctx.addCookies(cookies.map((c) => {
      const i = c.indexOf('=');
      return { name: c.slice(0, i), value: c.slice(i + 1), domain: hostname, path: '/', secure: false };
    }));
  }

  const page = await ctx.newPage();

  // A frame is worthless without knowing what moment it is. The label goes in the filename so a
  // directory listing reads as a storyboard, and into the manifest with its timestamp.
  const shot = async (label, note = '') => {
    const name = `${String(++n).padStart(3, '0')}-${label}.png`;
    try {
      await page.screenshot({ path: `${frameDir}/${name}`, timeout: 8000 });
      manifest.frames.push({ file: `frames/${name}`, label, ms: Date.now() - t0, note });
    } catch (e) {
      manifest.notes.push(`frame ${label} failed: ${String(e).split('\n')[0].slice(0, 80)}`);
    }
  };

  try {
    await page.goto(url, { waitUntil: 'commit', timeout: 45000 });

    // ---- load: entrance motion happens in the first seconds and a single still lands
    // wherever it lands. Six frames across three seconds catch a loader, a stagger, a wipe.
    for (const ms of [150, 400, 800, 1400, 2200, 3200]) {
      await page.waitForTimeout(ms - (Date.now() - t0) > 0 ? Math.max(0, ms - (Date.now() - t0)) : 120);
      await shot(`load-${ms}ms`, 'entrance motion');
    }

    overlays = await clearOverlays(page);
    if (overlays) await shot('overlays-dismissed', 'the fold is only visible after this');
    try { await page.evaluate(() => document.fonts && document.fonts.ready); } catch {}
    await shot('settled', 'fonts loaded, entrance finished');

    // ---- hover: the state no still can hold. Rest and hovered, as a pair, so the difference
    // is readable side by side rather than remembered.
    // Do NOT cap the candidate list before filtering for visibility. Most sites open their DOM
    // with an off-canvas or mobile menu, so the first dozen interactive elements have no bounding
    // box at all -- on this site the first eighteen of a hundred and eighty-three. Capping first
    // meant the hover pass silently captured nothing, and silently is the whole problem: the
    // session looked complete because every other step had produced frames.
    overlays += await clearOverlays(page);
    const handles = await page.locator(INTERACTIVE).elementHandles();
    let done = 0;
    let considered = 0;
    for (const h of handles) {
      if (done >= hoverCount) break;
      let box;
      try { box = await h.boundingBox(); } catch { continue; }
      considered++;
      if (!box || box.width < 8 || box.height < 8 || box.y > vh || box.y + box.height < 0) continue;
      let label = '';
      try {
        label = (await h.evaluate((el) => (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 24)))
          .replace(/[^a-zA-Z0-9åäöÅÄÖ]+/g, '-').replace(/^-|-$/g, '') || 'control';
      } catch { label = 'control'; }
      try {
        await page.mouse.move(4, 4);
        await page.waitForTimeout(200);
        await shot(`hover-${done + 1}-${label}-rest`, 'before the pointer arrives');
        await h.hover({ timeout: 1500, force: true });
        await page.waitForTimeout(450);           // past the 120-200 ms hover band
        await shot(`hover-${done + 1}-${label}-hovered`, 'pointer on the control');
        done++;
      } catch {}
    }
    await page.mouse.move(4, 4);
    if (done === 0) {
      manifest.notes.push(
        `no hover pair captured: ${considered} interactive elements examined, none visible in the ` +
        `first screen. Check whether the page hides its controls until an interaction.`,
      );
    } else if (done < hoverCount) {
      manifest.notes.push(`${done} of ${hoverCount} hover pairs captured (${considered} elements examined)`);
    }

    // ---- scroll: the reveal grammar only exists once something has passed the fold.
    for (let i = 1; i <= scrollSteps; i++) {
      const atEnd = await page.evaluate((step) => {
        const before = window.scrollY;
        window.scrollBy({ top: innerHeight * 0.9, behavior: 'smooth' });
        return { before, height: document.documentElement.scrollHeight, step };
      }, i);
      await page.waitForTimeout(1100);            // smooth scroll plus reveal
      // Newsletter and promo dialogs fire on a timer or on scroll depth, so clearing once at
      // load clears at the wrong moment: they arrive exactly here, over the reveal grammar this
      // step exists to record.
      overlays += await clearOverlays(page);
      await shot(`scroll-${i}`, 'reveal grammar');
      const done2 = await page.evaluate(
        () => window.scrollY + innerHeight >= document.documentElement.scrollHeight - 4,
      );
      if (done2) { manifest.notes.push(`reached the bottom after ${i} steps (height ${atEnd.height}px)`); break; }
    }

    // ---- transition: what happens BETWEEN two pages. On a site with a page-transition
    // library this is the single most characteristic thing it does, and no still of either
    // page contains it.
    try {
      await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'auto' }));
      await page.waitForTimeout(500);
      overlays += await clearOverlays(page);
      // Resolve every anchor and keep the first that lands on the same origin at a different
      // path. A prefix selector misses the two shapes award sites actually use: an absolute URL
      // to their own host, and a router link whose href is written without a leading slash.
      const href = await page.evaluate(() => {
        const here = new URL(location.href);
        for (const a of document.querySelectorAll('a[href]')) {
          const raw = a.getAttribute('href');
          if (!raw || raw.startsWith('#') || /^(mailto|tel|javascript):/i.test(raw)) continue;
          let u;
          try { u = new URL(raw, location.href); } catch { continue; }
          if (u.origin !== here.origin) continue;
          if (u.pathname === here.pathname) continue;
          const r = a.getBoundingClientRect();
          if (r.width < 4 || r.height < 4) continue;
          return raw;
        }
        return null;
      });
      if (href) {
        const link = page.locator(`a[href="${href.replace(/"/g, '\\"')}"]`).first();
        await shot('transition-0-before', `about to follow ${href}`);
        await link.click({ timeout: 4000, force: true, noWaitAfter: true });
        for (const ms of [120, 300, 600, 1000, 1800]) {
          await page.waitForTimeout(ms === 120 ? 120 : 200);
          await shot(`transition-${ms}ms`, 'between pages');
        }
        await page.waitForTimeout(900);
        overlays += await clearOverlays(page);
        await shot('transition-9-arrived', `now at ${page.url()}`);
        manifest.notes.push(`followed ${href} → ${page.url()}`);
      } else {
        manifest.notes.push('no internal link found: no page transition captured');
      }
    } catch (e) {
      manifest.notes.push(`transition capture failed: ${String(e).split('\n')[0].slice(0, 80)}`);
    }
  } catch (e) {
    manifest.notes.push(`FAILED: ${String(e).split('\n')[0].slice(0, 120)}`);
  }

  if (overlays > 0) {
    manifest.notes.push(
      `${overlays} overlay(s) dismissed during the session (consent, newsletter, login). ` +
      `Frames captured before a dismissal show the dialog, not the page.`,
    );
  }

  const video = wantVideo ? page.video() : null;
  await ctx.close();                              // the video is only written on close
  if (video) {
    try { manifest.video = (await video.path()).replace(`${dir}/`, ''); } catch {}
  }

  // ---- contact sheet: the point is that a person can look at the whole session in one image.
  // A directory of ninety PNGs is not reviewable; a sheet is.
  if (hasFfmpeg && manifest.frames.length) {
    const cols = Math.min(6, manifest.frames.length);
    const rows = Math.ceil(manifest.frames.length / cols);
    try {
      execFileSync('ffmpeg', [
        '-y', '-loglevel', 'error',
        '-pattern_type', 'glob', '-i', `${frameDir}/*.png`,
        '-vf', `scale=420:-1,tile=${cols}x${rows}:margin=8:padding=6:color=0x111111`,
        '-frames:v', '1', '-q:v', '3', `${dir}/contact.jpg`,
      ], { stdio: 'ignore' });
      manifest.contactSheet = 'contact.jpg';
    } catch (e) { manifest.notes.push('contact sheet failed (ffmpeg)'); }

    const scrollFrames = manifest.frames.filter((f) => f.label.startsWith('scroll-'));
    if (scrollFrames.length >= 2) {
      try {
        execFileSync('ffmpeg', [
          '-y', '-loglevel', 'error', '-framerate', '1.2',
          '-pattern_type', 'glob', '-i', `${frameDir}/*scroll-*.png`,
          '-vf', 'scale=720:-1,split[a][b];[a]palettegen[p];[b][p]paletteuse',
          `${dir}/scroll.gif`,
        ], { stdio: 'ignore' });
        manifest.scrollGif = 'scroll.gif';
      } catch { manifest.notes.push('scroll gif failed (ffmpeg)'); }
    }
  } else if (!hasFfmpeg) {
    manifest.notes.push('ffmpeg not present: no contact sheet, no gif (frames and video are still written)');
  }

  writeFileSync(`${dir}/manifest.json`, JSON.stringify(manifest, null, 2));
  const failed = manifest.notes.some((x) => x.startsWith('FAILED'));
  if (!failed) captured++;
  summary.push({ slug, frames: manifest.frames.length, failed });
  console.log(
    `${url}\n  ${dir}\n  ${manifest.frames.length} frames` +
    `${manifest.video ? ' · video.webm' : ''}${manifest.contactSheet ? ' · contact.jpg' : ''}` +
    `${manifest.scrollGif ? ' · scroll.gif' : ''}` +
    (manifest.notes.length ? `\n  ${manifest.notes.join('\n  ')}` : ''),
  );
}

await browser.close();
console.log(`\n=== ${captured} of ${urls.length} sessions captured ===`);
for (const s of summary) console.log(`  ${s.failed ? 'FAILED ' : 'ok     '}${s.slug}  ${s.frames} frames`);
console.log('\nLook at contact.jpg first, then the video for anything the sheet cannot settle.');
console.log('capture-motion: this records what a site does. It does not say whether it is good.');
process.exit(captured ? CAPTURED : NOTHING);
