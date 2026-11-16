#!/usr/bin/env node
// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/BarryThrill/design-measure
//   Path:      scripts/measure-motion.mjs
//   Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
//   Author:    Barry Aljawari <barry.aljawari@gmail.com>
//   License:   MIT
//   Adapted:   plugins/design/skills/design/scripts/measure-motion.mjs: unmodified body
// ---------------------------------------------------------------
// measure-motion.mjs -- read what a site actually MOVES, and what it moves it with.
//
// WHY THIS EXISTS
//
// The sweep captured screenshots, so everything a site does over time was invisible to it: the
// reveal grammar, the durations, the easings, whether scroll drives anything, whether a canvas is
// carrying the whole first screen, whether any of it survives prefers-reduced-motion. On the work
// that wins design awards that is not a detail -- Animations/Transitions is a scored category and
// motion is most of what separates those pages from a well-set static one. A reference set
// measured only in stills teaches the parts that hold still.
//
// It also answers a question no static check can: does the site's motion have a GRAMMAR? The
// Awwwards development guidelines name the failure as variety, not absence -- "avoid animations
// being too slow, too fast, too often, too different" -- so the useful measurement is how many
// distinct durations and easings a page uses, not whether it animates.
//
// WHAT IT REPORTS, per URL
//   running animations at load: count, durations, easings, and what is being animated
//   CSS transitions declared across the DOM: distinct durations and easings, with counts
//   scroll-driven animation (animation-timeline / ScrollTimeline)
//   canvas and WebGL: present, context type, size relative to the viewport
//   video: count, autoplay, muted, loop, and whether one sits in the first screen
//   motion libraries detected from globals (GSAP, Framer Motion, Lenis, Three.js, Barba, Locomotive)
//   the same page under prefers-reduced-motion: how many animations remain
//   whether anything moves on scroll, measured by scrolling and re-reading transforms
//
//   measure-motion.mjs --urls a.txt|url,url [--out report.json] [--viewport 1440x900]
//                      [--project-root DIR] [--scroll] [--reduced]
//
// Exit: 0 measured · 2 nothing could be measured · 3 could not run.
//
// It reports what the sample does, never what a project should do. A page that runs eleven
// animations is evidence that eleven is possible, not that eleven is right: RESEARCH_PROTOCOL
// section 14 on frequency counts applies unchanged, and section 14's warning about award galleries
// applies twice here -- this sample is selected for being unusual.

import { writeFileSync, readFileSync, existsSync } from 'node:fs';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const MEASURED = 0, NOTHING = 2, CANNOT_RUN = 3;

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
  console.error('usage: measure-motion.mjs --urls <file|url,...> [--out report.json] [--viewport 1440x900]');
  console.error('                          [--project-root DIR] [--scroll] [--reduced]');
  process.exit(CANNOT_RUN);
}
const urls = (existsSync(urlsArg) ? readFileSync(urlsArg, 'utf8').split('\n') : urlsArg.split(','))
  .map((u) => u.trim()).filter((u) => u && !u.startsWith('#'))
  // file:// is a URL too. Prepending https:// to one produced `https://file:///path` and
  // ERR_NAME_NOT_RESOLVED, so a static export, a saved page or a local fixture could not be
  // measured at all -- and a bare host still needs the scheme it omitted.
  .map((u) => (/^[a-z][a-z0-9+.-]*:\/\//i.test(u) ? u : `https://${u}`));

const [vw, vh] = (arg('viewport', '1440x900') || '1440x900').split('x').map(Number);
const chromium = await loadChromium();
if (!chromium) { console.error('measure-motion: playwright-core not found.');
  console.error('The plugin supplies its own browser -- install it once:');
  console.error('  (cd scripts && npm install)');
  console.error('--project-root is only for a project with its own copy; it is not required.'); process.exit(CANNOT_RUN); }

const ACCEPT = [
  '#onetrust-accept-btn-handler', 'button#CybotCookiebotDialogBodyButtonAccept',
  '[aria-label*="Accept" i]', 'button:has-text("Accept all")', 'button:has-text("Accept All")',
  'button:has-text("Godkänn alla")', 'button:has-text("Accept")', 'button:has-text("OK")',
];

// Runs in the page. Everything here is a reading, never an opinion.
const PROBE = () => {
  const round = (v) => Math.round(v * 100) / 100;

  // 1. Animations the browser is running right now, via the Web Animations API. This sees CSS
  // animations, CSS transitions in flight, and anything script-driven through Element.animate --
  // which is what most motion libraries compile down to.
  const anims = [];
  try {
    for (const a of document.getAnimations()) {
      const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
      const target = a.effect && a.effect.target;
      anims.push({
        state: a.playState,
        duration: typeof t.duration === 'number' ? round(t.duration) : String(t.duration ?? ''),
        easing: t.easing || '',
        iterations: t.iterations === Infinity ? 'infinite' : t.iterations,
        // A named CSS animation tells you the author's intent; a bare Element.animate does not.
        name: a.animationName || (a.constructor && a.constructor.name) || '',
        tag: target && target.tagName ? target.tagName.toLowerCase() : '',
        timeline: a.timeline && a.timeline.constructor ? a.timeline.constructor.name : '',
      });
    }
  } catch {}

  // 2. Declared transitions across the DOM. This is the grammar question: how many DISTINCT
  // durations and easings does the page use? Many distinct values is the "too different" failure
  // the award guidelines name; few is a system.
  const durs = new Map(), eases = new Map(), props = new Map();
  let withTransition = 0;
  const all = document.querySelectorAll('*');
  const limit = Math.min(all.length, 4000);
  for (let i = 0; i < limit; i++) {
    const cs = getComputedStyle(all[i]);
    const d = cs.transitionDuration, p = cs.transitionProperty;
    if (!d || d === '0s' || p === 'none' || p === 'all 0s ease 0s') continue;
    withTransition++;
    for (const one of d.split(',').map((x) => x.trim())) if (one !== '0s') durs.set(one, (durs.get(one) || 0) + 1);
    for (const one of cs.transitionTimingFunction.split(',').map((x) => x.trim())) eases.set(one, (eases.get(one) || 0) + 1);
    for (const one of p.split(',').map((x) => x.trim())) props.set(one, (props.get(one) || 0) + 1);
  }
  const top = (m, n = 8) => [...m.entries()].sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => `${k}×${v}`);

  // 3. Scroll-driven animation. Two routes: the CSS animation-timeline property, and a
  // ScrollTimeline object on a running animation.
  let scrollDriven = 0;
  try {
    for (let i = 0; i < limit; i++) {
      const v = getComputedStyle(all[i]).animationTimeline;
      if (v && v !== 'auto' && v !== 'none') scrollDriven++;
    }
  } catch {}
  const scrollTimelines = anims.filter((a) => /Scroll|View/.test(a.timeline)).length;

  // 4. Canvas and WebGL. A canvas covering most of the first screen is carrying the design, and
  // no still frame of it tells you what it does.
  const canvases = [];
  for (const c of document.querySelectorAll('canvas')) {
    const r = c.getBoundingClientRect();
    let ctx = 'unknown';
    // Probing getContext returns the EXISTING context type without creating one, as long as we
    // ask in order: a canvas already in webgl mode returns null for '2d'.
    for (const t of ['webgl2', 'webgl', 'experimental-webgl', '2d']) {
      try { if (c.getContext(t)) { ctx = t; break; } } catch {}
    }
    canvases.push({
      context: ctx,
      w: Math.round(r.width), h: Math.round(r.height),
      coverage: round((r.width * r.height) / (innerWidth * innerHeight)),
      inFirstScreen: r.top < innerHeight && r.bottom > 0,
    });
  }

  const videos = [...document.querySelectorAll('video')].map((v) => {
    const r = v.getBoundingClientRect();
    return {
      autoplay: v.autoplay, muted: v.muted, loop: v.loop,
      w: Math.round(r.width), h: Math.round(r.height),
      inFirstScreen: r.top < innerHeight && r.bottom > 0,
      coverage: round((r.width * r.height) / (innerWidth * innerHeight)),
    };
  });

  // 5. Libraries, from globals. Not a judgement -- it says what the motion was built with, which
  // is the difference between "they animated" and "they engineered it".
  const libs = [];
  const g = window;
  if (g.gsap || g.TweenMax || g.TweenLite) libs.push('GSAP');
  if (g.ScrollTrigger || (g.gsap && g.gsap.plugins && g.gsap.plugins.scrollTrigger)) libs.push('ScrollTrigger');
  if (g.THREE) libs.push('Three.js');
  if (g.Lenis || g.lenis) libs.push('Lenis');
  if (g.LocomotiveScroll || g.locomotive) libs.push('Locomotive Scroll');
  if (g.barba || g.Barba) libs.push('Barba');
  if (g.Splitting || g.SplitType) libs.push('text splitter');
  if (g.PIXI) libs.push('PixiJS');
  if (g.matter || g.Matter) libs.push('Matter.js');
  if (g.anime) libs.push('anime.js');
  if (g.Swiper) libs.push('Swiper');
  if (document.querySelector('[data-framer-name], [data-projection-id]')) libs.push('Framer Motion');
  if (document.querySelector('[data-scroll], [data-scroll-container]')) libs.push('data-scroll attrs');

  return {
    animations: {
      total: anims.length,
      running: anims.filter((a) => a.state === 'running').length,
      infinite: anims.filter((a) => a.iterations === 'infinite').length,
      distinctDurations: [...new Set(anims.map((a) => a.duration))].length,
      distinctEasings: [...new Set(anims.map((a) => a.easing))].length,
      sample: anims.slice(0, 6),
    },
    transitions: {
      elements: withTransition,
      distinctDurations: durs.size,
      distinctEasings: eases.size,
      durations: top(durs),
      easings: top(eases),
      properties: top(props, 6),
    },
    scrollDriven: { cssTimelineElements: scrollDriven, scrollTimelineAnimations: scrollTimelines },
    canvases, videos, libraries: libs,
    prefersReduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
  };
};

const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH || undefined,
  args: ['--disable-lcd-text', '--font-render-hinting=none', '--enable-unsafe-swiftshader'],
});

const rows = [];
for (const url of urls) {
  const row = { url, error: null };
  for (const mode of flag('reduced') ? ['normal', 'reduce'] : ['normal']) {
    const ctx = await browser.newContext({
      viewport: { width: vw, height: vh },
      reducedMotion: mode === 'reduce' ? 'reduce' : 'no-preference',
      locale: 'sv-SE',
    });
    const page = await ctx.newPage();
    try {
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
      await page.waitForTimeout(3000);           // let entrance motion start
      for (const sel of ACCEPT) {
        try {
          const el = page.locator(sel).first();
          if (await el.isVisible({ timeout: 300 })) { await el.click({ timeout: 1200, force: true }); await page.waitForTimeout(600); break; }
        } catch {}
      }
      row[mode] = await page.evaluate(PROBE);

      // Scroll and re-probe: reveal grammars only exist once something has scrolled past.
      if (flag('scroll') && mode === 'normal') {
        await page.evaluate(() => window.scrollBy(0, innerHeight * 1.5));
        await page.waitForTimeout(1400);
        const after = await page.evaluate(PROBE);
        row.afterScroll = {
          animationsRunning: after.animations.running,
          animationsTotal: after.animations.total,
          newAnimations: after.animations.total - row.normal.animations.total,
        };
      }
    } catch (e) {
      row.error = String(e).split('\n')[0].slice(0, 100);
    }
    await ctx.close();
    if (row.error) break;
  }
  rows.push(row);

  if (row.error) { console.log(`${url}\n  FAILED  ${row.error}`); continue; }
  const n = row.normal;
  const wg = n.canvases.filter((c) => /webgl/.test(c.context));
  console.log(
    `${url}\n` +
    `  animations ${n.animations.total} (${n.animations.running} running, ${n.animations.infinite} infinite), ` +
    `${n.animations.distinctDurations} distinct durations\n` +
    `  transitions on ${n.transitions.elements} elements: ${n.transitions.distinctDurations} durations, ` +
    `${n.transitions.distinctEasings} easings  ${n.transitions.durations.slice(0, 4).join(' ')}\n` +
    `  scroll-driven ${n.scrollDriven.cssTimelineElements} css / ${n.scrollDriven.scrollTimelineAnimations} anims · ` +
    `canvas ${n.canvases.length}${wg.length ? ` (webgl ${wg.length}, coverage ${Math.max(...wg.map((c) => c.coverage))})` : ''} · ` +
    `video ${n.videos.length}\n` +
    `  libraries: ${n.libraries.join(', ') || 'none detected'}` +
    (row.reduce ? `\n  under reduced-motion: ${row.reduce.animations.total} animations (${row.reduce.animations.running} running)` : '') +
    (row.afterScroll ? `\n  after scrolling: ${row.afterScroll.animationsTotal} animations (+${row.afterScroll.newAnimations})` : ''),
  );
}

await browser.close();
const ok = rows.filter((r) => !r.error);
if (ok.length === 0) { console.error('\nmeasure-motion: nothing could be measured.'); process.exit(NOTHING); }

const nums = (f) => ok.map(f).filter((v) => typeof v === 'number').sort((a, b) => a - b);
const median = (a) => (a.length ? a[Math.floor(a.length / 2)] : null);
const tally = (f) => {
  const m = new Map();
  for (const r of ok) for (const v of [].concat(f(r) || [])) if (v) m.set(v, (m.get(v) || 0) + 1);
  return [...m.entries()].sort((a, b) => b[1] - a[1]);
};

console.log(`\n=== ${ok.length} of ${rows.length} sites measured, ${vw}px ===`);
const a = nums((r) => r.normal.animations.total);
const t = nums((r) => r.normal.transitions.elements);
const dd = nums((r) => r.normal.transitions.distinctDurations);
const de = nums((r) => r.normal.transitions.distinctEasings);
console.log(`animations at load        median ${median(a)}  range ${a[0]}–${a[a.length - 1]}`);
console.log(`elements with transitions median ${median(t)}  range ${t[0]}–${t[t.length - 1]}`);
console.log(`distinct transition durations  median ${median(dd)}  range ${dd[0]}–${dd[dd.length - 1]}`);
console.log(`distinct transition easings    median ${median(de)}  range ${de[0]}–${de[de.length - 1]}`);
console.log(`sites with a canvas       ${ok.filter((r) => r.normal.canvases.length).length}/${ok.length}`);
console.log(`sites with WebGL          ${ok.filter((r) => r.normal.canvases.some((c) => /webgl/.test(c.context))).length}/${ok.length}`);
console.log(`sites with video          ${ok.filter((r) => r.normal.videos.length).length}/${ok.length}`);
console.log(`sites with scroll-driven  ${ok.filter((r) => r.normal.scrollDriven.cssTimelineElements || r.normal.scrollDriven.scrollTimelineAnimations).length}/${ok.length}`);
console.log('\nlibraries:');
for (const [v, n] of tally((r) => r.normal.libraries)) console.log(`  ${n}/${ok.length}  ${v}`);
console.log('\nmost common transition durations across the sample:');
for (const [v, n] of tally((r) => r.normal.transitions.durations.map((d) => d.split('×')[0])).slice(0, 10)) {
  console.log(`  ${n}/${ok.length}  ${v}`);
}
if (flag('reduced')) {
  const kept = ok.filter((r) => r.reduce);
  const honoured = kept.filter((r) => r.reduce.animations.total < r.normal.animations.total).length;
  console.log(`\nreduced-motion honoured (fewer animations): ${honoured}/${kept.length}`);
}

const out = arg('out', null);
if (out) { writeFileSync(out, JSON.stringify({ viewport: [vw, vh], rows }, null, 2)); console.log(`\nwrote ${out}`); }
console.log('\nmeasure-motion: this reports what the sample does, never what a project should do.');
console.log('This sample is selected for being unusual (RESEARCH_PROTOCOL section 14): a count here is');
console.log('evidence that something is possible, never that it is right for a project.');
process.exit(MEASURED);
