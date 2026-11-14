import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(new URL('../scripts/film.mjs', import.meta.url));
const call = (...args) => spawnSync(process.execPath, [cli, ...args], { encoding: 'utf8', timeout: 10000 });

test('local manual documents the boundary and runs without installing anything', () => {
  const r = call('manual');
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /frame\(t\)/);
  assert.match(r.stdout, /local|offline/i);
});

test('init creates a local film in a new directory without overwriting existing work', () => {
  const root = join(mkdtempSync(join(tmpdir(), 'film-cli-')), 'project');
  const made = call('init', root);
  assert.equal(made.status, 0, made.stderr);
  assert.ok(existsSync(join(root, 'film.html')));
  assert.match(readFileSync(join(root, 'scene.html'), 'utf8'), /frame\(t\)/);
  writeFileSync(join(root, 'film.html'), 'human edits');
  const again = call('init', root);
  assert.notEqual(again.status, 0);
  assert.equal(readFileSync(join(root, 'film.html'), 'utf8'), 'human edits');
});

test('unsafe or unbounded render options are rejected before loading the runtime', () => {
  for (const args of [
    ['render', '.', '--workers', '0'], ['render', '.', '--workers', '3'],
    ['render', '.', '--fps', 'NaN'], ['render', '.', '--fps', '61'],
    ['render', '.', '--timeout', '0'], ['render', '.', '--out', 'film.html'],
    ['render', '.', '--provider', 'openai'], ['get', 'video'], ['open'],
  ]) {
    const r = call(...args);
    assert.equal(r.status, 2, `${args.join(' ')}: ${r.stderr}`);
    assert.doesNotMatch(r.stderr, /Cannot find module|ERR_MODULE_NOT_FOUND/);
  }
});

test('render refuses an existing output without altering it', () => {
  const root = mkdtempSync(join(tmpdir(), 'film-output-'));
  writeFileSync(join(root, 'film.html'), '<section></section>');
  const output = join(root, 'film.mp4');
  writeFileSync(output, 'existing deliverable');
  const r = call('render', root, '--out', output);
  assert.equal(r.status, 2, r.stderr);
  assert.match(r.stderr, /exists|overwrite/i);
  assert.equal(readFileSync(output, 'utf8'), 'existing deliverable');
});

test('doctor fails visibly when dependencies are missing and never installs them', () => {
  const root = mkdtempSync(join(tmpdir(), 'film-doctor-'));
  const r = spawnSync(process.execPath, [cli, 'doctor'], { encoding: 'utf8', timeout: 10000,
    env: { ...process.env, PATH: root, FIELD_KIT_FILM_RUNTIME: root } });
  assert.equal(r.status, 1, r.stderr);
  const result = JSON.parse(r.stdout);
  assert.equal(result.ok, false);
  assert.equal(result.ffmpeg, false);
  assert.equal(result.ffprobe, false);
  assert.equal(result.playwright, false);
  assert.equal(existsSync(join(root, 'node_modules')), false);
});
