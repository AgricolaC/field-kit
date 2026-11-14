#!/usr/bin/env node
import { parseArgs } from 'node:util';
import { spawnSync } from 'node:child_process';
import { randomUUID, createHash } from 'node:crypto';
import { copyFileSync, existsSync, linkSync, mkdirSync, readFileSync, readdirSync, realpathSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, extname, join, resolve } from 'node:path';
import { browserRuntime, runtimeDir, ROOT, PLAYWRIGHT_VERSION } from './lib/film-runtime.mjs';

const skill = join(ROOT, 'plugins/studio/skills/openfilm');
class UsageError extends Error {}
const integer = (value, fallback, min, max, name) => {
  const n = value === undefined ? fallback : Number(value);
  if (!Number.isInteger(n) || n < min || n > max) throw new UsageError(`${name} must be an integer from ${min} to ${max}`);
  return n;
};
const has = bin => { const r = spawnSync(bin, ['-version'], { stdio: 'ignore', timeout: 3000 }); return !r.error && r.status === 0; };

function doctor() {
  let playwright = false, browser = false;
  try { const runtime = browserRuntime(); playwright = true; browser = existsSync(runtime.chromium.executablePath()); } catch { /* reported below */ }
  const [major, minor] = process.versions.node.split('.').map(Number);
  const node = major > 22 || major === 22 && minor >= 18;
  const ffmpeg = has('ffmpeg'), ffprobe = has('ffprobe');
  return { ok: node && ffmpeg && ffprobe && playwright && browser, node, ffmpeg, ffprobe, playwright, browser,
    runtime: runtimeDir(), playwrightVersion: PLAYWRIGHT_VERSION };
}

function setup() {
  const dir = runtimeDir();
  if (existsSync(dir) && readdirSync(dir).length) {
    let name; try { name = JSON.parse(readFileSync(join(dir, 'package.json'), 'utf8')).name; } catch { /* not owned */ }
    if (name !== 'field-kit-film-runtime') throw new UsageError(`Refusing to configure an unrelated directory: ${dir}`);
  }
  mkdirSync(dir, { recursive: true });
  for (const name of ['package.json', 'package-lock.json']) copyFileSync(join(ROOT, 'plugins/studio/runtime', name), join(dir, name));
  const env = { ...process.env, npm_config_cache: join(dir, '.npm-cache') };
  for (const [cmd, args] of [
    ['npm', ['ci', '--prefix', dir, '--ignore-scripts', '--no-audit', '--no-fund']],
    [process.execPath, [join(dir, 'node_modules/playwright-core/cli.js'), 'install', 'chromium-headless-shell']],
  ]) {
    const r = spawnSync(cmd, args, { stdio: 'inherit', timeout: 180000, env });
    if (r.error || r.status !== 0) throw new Error(`Film setup failed: ${r.error?.message ?? `exit ${r.status}`}`);
  }
  console.log(JSON.stringify(doctor(), null, 2));
}

function project(target) {
  if (!target || !existsSync(target) || !statSync(target).isDirectory()) throw new UsageError('Name a local film directory. Use bin/film init NEW_DIRECTORY first.');
  const root = realpathSync(target);
  if (!existsSync(join(root, 'film.html')) && !existsSync(join(root, 'index.html'))) throw new UsageError('The directory needs film.html or index.html.');
  return root;
}

function fingerprint(root) {
  const hash = createHash('sha256');
  const visit = dir => {
    for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      if (entry.name.startsWith('.')) continue;
      const path = join(dir, entry.name);
      if (entry.isSymbolicLink()) throw new UsageError('Film projects must contain local files, not symbolic links.');
      if (entry.isDirectory()) visit(path);
      else if (entry.isFile()) { const s = statSync(path); hash.update(`${path}\0${s.size}\0${s.mtimeMs}\0`); }
    }
  };
  visit(root);
  return hash.digest('hex');
}

async function main() {
  let parsed;
  try { parsed = parseArgs({ allowPositionals: true, strict: true, options: {
    out: { type: 'string' }, fps: { type: 'string' }, workers: { type: 'string' }, timeout: { type: 'string' }, force: { type: 'boolean' }, help: { type: 'boolean' },
  } }); } catch (e) { throw new UsageError(e.message); }
  const { values: flags, positionals } = parsed;
  const [command = 'manual', target, ...extra] = positionals;
  const commands = ['manual', 'doctor', 'setup', 'init', 'look', 'render'];
  if (!commands.includes(command) || extra.length) throw new UsageError('Use film manual, doctor, setup, init DIR, look DIR, or render DIR.');
  if (flags.help || command === 'manual') { console.log(readFileSync(join(skill, 'references/format.md'), 'utf8')); return; }
  if (!['init', 'look', 'render'].includes(command) && (target || Object.keys(flags).length)) throw new UsageError(`${command} takes no arguments`);
  const fps = integer(flags.fps, 30, 1, 60, 'fps');
  const workers = integer(flags.workers, 1, 1, 2, 'workers');
  const seconds = integer(flags.timeout, 120, 1, 600, 'timeout');
  if (command !== 'render' && (flags.out || flags.force || flags.fps || flags.workers)) throw new UsageError('Output/fps/workers options belong to render.');
  if (command === 'doctor') { const result = doctor(); console.log(JSON.stringify(result, null, 2)); process.exitCode = result.ok ? 0 : 1; return; }
  if (command === 'setup') { setup(); return; }
  if (command === 'init') {
    if (!target) throw new UsageError('Name a new directory for the film.');
    const root = resolve(target);
    if (existsSync(root)) throw new UsageError('The destination exists; init never overwrites existing work.');
    mkdirSync(root, { recursive: true });
    for (const name of ['film.html', 'scene.html']) copyFileSync(join(skill, 'assets', name), join(root, name));
    console.log(`Created ${root}`); return;
  }
  if (flags.out && extname(flags.out).toLowerCase() !== '.mp4') throw new UsageError('The core port exports .mp4 only.');
  const root = project(target);
  const out = resolve(flags.out ?? join(root, 'film.mp4'));
  if (command === 'render' && existsSync(out) && !flags.force) throw new UsageError(`Output exists: ${out}. Choose another path or explicitly use --force.`);
  const ready = doctor();
  if (!ready.ok) throw new Error(`Film prerequisites missing: ${Object.entries(ready).filter(([, v]) => v === false).map(([k]) => k).join(', ')}. Run bin/film doctor; install ffmpeg/ffprobe, and run bin/film setup explicitly for the pinned browser runtime.`);
  const { look } = await import('./lib/openfilm/look.mjs');
  const { render } = await import('./lib/openfilm/render.mjs');
  const { closeBrowsers } = await import('./lib/openfilm/host.mjs');
  const abort = new AbortController();
  let expired = false;
  const source = fingerprint(root);
  const timer = setTimeout(() => { expired = true; abort.abort(); void closeBrowsers(); }, seconds * 1000);
  let temporary;
  try {
    const checked = await look([root], { count: 6 });
    if (expired) throw new Error('Film timed out.');
    if (checked.ok === false) throw new Error(checked.lines.join('\n'));
    if (command === 'look') { console.log(checked.lines.join('\n')); return; }
    mkdirSync(dirname(out), { recursive: true });
    temporary = join(dirname(out), `.${randomUUID()}.film-part.mp4`);
    const made = await render([root], { out: temporary, fps, workers, signal: abort.signal,
      maxDuration: 120, maxPixels: 1920 * 1080, maxFrames: 7200 });
    if (expired) throw new Error('Film timed out.');
    if (fingerprint(root) !== source) throw new Error('Film source changed while rendering; output was not published. Retry after edits stop.');
    if (flags.force) renameSync(temporary, out);
    else { linkSync(temporary, out); rmSync(temporary); }
    temporary = null;
    console.log(`Rendered ${out}\n${made.lines.slice(1).join('\n')}`);
  } finally {
    clearTimeout(timer);
    abort.abort();
    await closeBrowsers();
    if (temporary) rmSync(temporary, { force: true });
  }
}

// Runtime-local tools can supply ffprobe without changing the user's global PATH.
process.env.PATH = `${join(runtimeDir(), 'bin')}${process.platform === 'win32' ? ';' : ':'}${process.env.PATH ?? ''}`;
main().catch(e => { console.error(`film: ${e.message}`); process.exitCode = e instanceof UsageError ? 2 : 1; });
