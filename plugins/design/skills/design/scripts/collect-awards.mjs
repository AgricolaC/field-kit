#!/usr/bin/env node
// ---------------------------------------------------------------
// VENDORED: adapted from upstream; re-derive rather than patching blindly.
//   Source:    https://github.com/BarryThrill/design-measure
//   Path:      scripts/collect-awards.mjs
//   Commit:    58a6a5f4414c944ad971b22a934ea88b9b206580  (2026-09-05)
//   Author:    Barry Aljawari <barry.aljawari@gmail.com>
//   License:   MIT
//   Adapted:   plugins/design/skills/design/scripts/collect-awards.mjs: unmodified body
// ---------------------------------------------------------------
// collect-awards.mjs -- build a large reference sample from an award gallery, as live URLs.
//
// WHY THIS EXISTS
//
// The aspirational lane was capped at five references and, because the worked examples in this
// system were drawn from projects it had already delivered, there was no upward pull in it at
// all. Five hand-picked links is also a sample small enough that one unusual site moves every
// number, so the craft floor could never be measured -- only asserted.
//
// This collects the gallery's own listing, page by page, and resolves each entry to the live
// site. Two hundred URLs is enough that a median means something.
//
// WHAT IT IS FOR, AND WHAT IT IS NOT FOR
//
// RESEARCH_PROTOCOL.md section 14.1 is unchanged: an award page is a bad frequency sample for
// what a MARKET does, because a gallery selects for the unusual, and it never enters the
// competitor sweep. This sample answers the other question -- what does award-level craft
// measure at -- and for that question it is the only valid sample there is. Keep them apart:
//
//   "what do buyers in this category expect?"  -> sweep real competitors (Phase 3)
//   "what does this level of craft cost?"      -> this sample, measured, never copied
//
//   collect-awards.mjs [--pages N] [--search <keyword>] [--listing sites_of_the_day]
//                      [--out urls.txt] [--json meta.json] [--concurrency N] [--gallery URL]
//
// --search is usually what you want. A general award sample measures craft in the abstract; a
// keyword sample measures it in a register the project can actually be compared against.
//
// Exit: 0 collected / 2 nothing collected / 3 could not run.
//
// Resolving an entry means reading the gallery's own page for it and taking the first external
// link that is not an asset host or a social profile. That is a heuristic, so every row records
// the entry it came from: a wrong resolution can then be traced instead of silently believed.

import { writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';

const OK = 0, NOTHING = 2, CANNOT_RUN = 3;

function arg(name, fallback = null) {
  const i = process.argv.indexOf('--' + name);
  return i === -1 ? fallback : (process.argv[i + 1] ?? fallback);
}

const gallery = arg('gallery', 'https://www.awwwards.com');
const listing = arg('listing', 'sites_of_the_day');
// --search targets the sample at a register instead of taking award-winning work in general.
// "This level of execution is possible" is a weaker finding than "this level of execution is
// possible in a register that suits a specification-driven catalogue", and the second is the
// question a project actually has. Pick the words a buyer in the category would use, not the
// words a designer would: `industrial`, `furniture`, `architecture`, `manufacturing`.
const search = arg('search', null);
const pages = Number(arg('pages', '8'));
const outPath = arg('out', 'award-urls.txt');
const jsonPath = arg('json', null);
const concurrency = Number(arg('concurrency', '4'));

// Page reading goes through the host's own chain when there is one.
//
// This machine routes reading a page through trafilatura, so that what lands in a transcript is
// source text somebody can re-read, grep and quote rather than an unciteable blob. The policy
// has a documented exception for raw markup, which is exactly what this needs: the listing's
// entries live in href attributes and trafilatura strips them by design. So prefer the
// sanctioned raw path over reaching for the network directly -- it respects the gate instead of
// stepping around it. The direct request stays as the fallback for a machine without it.
let mode = 'direct';
try {
  execFileSync('just', ['-g', '--list'], { stdio: 'ignore', timeout: 8000 });
  mode = 'just';
} catch {}

const UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36';

async function get(url) {
  if (mode === 'just') {
    try {
      const out = execFileSync('just', ['-g', 'fetch-raw', url], {
        encoding: 'utf8', timeout: 45000, maxBuffer: 32 * 1024 * 1024,
        stdio: ['ignore', 'pipe', 'ignore'],
      });
      return out && out.length > 200 ? out : null;
    } catch { return null; }
  }
  try {
    const r = await globalThis.fetch(url, { headers: { 'user-agent': UA, accept: 'text/html' }, redirect: 'follow' });
    if (!r.ok) return null;
    return await r.text();
  } catch { return null; }
}

// Hosts that appear on every entry page and are never the site being awarded.
const NOT_THE_SITE = /awwwards|googleapis|gstatic|google|cloudfront|cloudflare|facebook|twitter|x\.com|instagram|linkedin|pinterest|behance|dribbble|schema\.org|w3\.org|youtube|youtu\.be|vimeo|github|typekit|fonts\.|cdn\.|jsdelivr|unpkg|hotjar|segment|doubleclick|sentry|creativecommons/i;
const ASSET = /\.(css|js|mjs|png|jpe?g|svg|webp|avif|gif|ico|woff2?|ttf|mp4|webm|json|xml|txt|pdf)(\?|$)/i;

// No arguments at all: print usage and stop. Without this, typing the script's name began an
// eight-page, 248-entry collection against someone else's server. Work that reaches a third
// party must never start because a name was typed.
// No arguments, or --help. The first version of this guard tested argv.length alone, so asking
// for help WAS an argument and the script began collecting -- the exact accident the guard was
// added to prevent, triggered by the politest possible invocation.
if (process.argv.length <= 2 || process.argv.includes('--help') || process.argv.includes('-h')) {
  console.error('usage: collect-awards.mjs --search <keyword> --pages N --out urls.txt [--json meta.json]');
  console.error('       collect-awards.mjs --listing sites_of_the_day --pages N --out urls.txt');
  console.error('');
  console.error('--search targets the sample at a register and is usually what you want.');
  console.error('This reaches a third-party gallery, so it needs to be asked for explicitly.');
  process.exit(CANNOT_RUN);
}

const label = search ? 'search "' + search + '"' : listing;
console.error('collect-awards: ' + pages + ' page(s) of ' + label + ', fetching via ' + mode);

const slugs = new Set();
for (let p = 1; p <= pages; p++) {
  const base = search
    ? gallery + '/inspiration_search/' + encodeURIComponent(search) + '/'
    : gallery + '/websites/' + listing + '/';
  const url = base + (p > 1 ? '?page=' + p : '');
  const html = await get(url);
  if (!html) { console.error('  page ' + p + ': could not fetch'); continue; }
  const before = slugs.size;
  for (const m of html.matchAll(/href="\/sites\/([a-z0-9-]+)"/g)) slugs.add(m[1]);
  console.error('  page ' + p + ': +' + (slugs.size - before) + ' (total ' + slugs.size + ')');
  if (slugs.size === before && p > 1) { console.error('  no new entries: end of listing'); break; }
}

if (slugs.size === 0) {
  console.error('collect-awards: no entries found. The gallery markup may have changed.');
  process.exit(NOTHING);
}

// On the `just` path each fetch is a synchronous child process, so these workers interleave
// rather than run in parallel. Slower, and the honest trade: the gate exists for a reason, and
// a 200-entry collection is not something anyone runs in a loop.
const list = [...slugs];
const rows = [];
let cursor = 0;

async function worker() {
  while (cursor < list.length) {
    const slug = list[cursor++];
    const html = await get(gallery + '/sites/' + slug);
    if (!html) { rows.push({ slug, url: null, note: 'entry page unavailable' }); continue; }
    let url = null;
    for (const m of html.matchAll(/https?:\/\/[^"'\s<>]+/g)) {
      const u = m[0].replace(/[),.]+$/, '');
      if (NOT_THE_SITE.test(u) || ASSET.test(u)) continue;
      url = u;
      break;
    }
    // Keep the title: a URL alone makes a failed measurement impossible to look up afterwards.
    const t = html.match(/<title>([^<]{3,140})<\/title>/);
    rows.push({ slug, url, title: (t ? t[1] : '').replace(/\s*[|–-]\s*Awwwards.*$/i, '').trim() });
    if (rows.length % 20 === 0) console.error('  resolved ' + rows.length + '/' + list.length);
  }
}
await Promise.all(Array.from({ length: Math.max(1, concurrency) }, () => worker()));

// One URL per host. Ten entries from one studio's own domain are one data point, not ten, and
// without this the frequency table quietly counts a prolific agency several times.
const byHost = new Map();
for (const r of rows) {
  if (!r.url) continue;
  let host;
  try { host = new URL(r.url).hostname.replace(/^www\./, ''); } catch { continue; }
  if (!byHost.has(host)) byHost.set(host, r);
}

const urls = [...byHost.values()].map((r) => r.url);
writeFileSync(outPath, urls.join('\n') + '\n');
if (jsonPath) {
  writeFileSync(jsonPath, JSON.stringify({
    gallery, listing, search, pages, collectedAt: new Date().toISOString(),
    entries: rows.length, unresolved: rows.filter((r) => !r.url).length,
    uniqueHosts: byHost.size, rows,
  }, null, 2));
}

console.error('\n' + slugs.size + ' entries / ' + rows.filter((r) => r.url).length + ' resolved / ' + byHost.size + ' unique hosts');
const bad = rows.filter((r) => !r.url);
if (bad.length) console.error(bad.length + ' unresolved: ' + bad.slice(0, 8).map((r) => r.slug).join(', ') + (bad.length > 8 ? ' ...' : ''));
console.error('wrote ' + outPath + (jsonPath ? ' and ' + jsonPath : ''));
console.error('\nThis sample answers "what does this level of craft measure at", never "what does');
console.error('this market expect" (RESEARCH_PROTOCOL 14.1). Measure it; do not copy it.');
process.exit(urls.length ? OK : NOTHING);
