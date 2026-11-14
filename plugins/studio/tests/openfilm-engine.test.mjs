import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, writeFile, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createServer } from 'node:http';

const enabled = process.env.FIELD_KIT_FILM_INTEGRATION === '1';
const engine = process.env.FIELD_KIT_FILM_ENGINE
  ?? new URL('../scripts/lib/openfilm/', import.meta.url).pathname;
const load = file => import(pathToFileURL(resolve(engine, file)).href);
const folder = () => mkdtemp(join(tmpdir(), 'field-kit-film-contract-'));
const page = extra => `<!doctype html><body style="margin:0;background:#123;color:white"><div id="title">Film</div>${extra}<script>window.film={duration:0.5,width:320,height:180,frame(t){document.querySelector('#title').style.transform='translateX('+t*20+'px)';}};</script>`;

test('clean local HTML inspects and encodes without provider services', { skip: !enabled }, async () => {
  const { look } = await load('look.mjs');
  const { render } = await load('render.mjs');
  const root = await folder();
  await writeFile(join(root, 'index.html'), page(''));
  const inspected = await look([root], { count: 2 });
  assert.notEqual(inspected.ok, false, inspected.lines.join('\n'));
  const made = await render([root], { out: join(root, 'out.mp4'), workers: 1, fps: 4, silent: true, onProgress() {} });
  assert.ok((await stat(made.out)).size > 0);
});

test('an undecodable still fails inspection instead of receiving a green repeatability check', { skip: !enabled }, async () => {
  const { look } = await load('look.mjs');
  const root = await folder();
  await writeFile(join(root, 'bad.png'), 'not a PNG');
  await writeFile(join(root, 'film.html'), '<meta name="viewport" content="width=320,height=180"><section><img src="bad.png#t=0,0.5"></section>');
  const inspected = await look([root], { count: 2 });
  assert.equal(inspected.ok, false, inspected.lines.join('\n'));
  assert.match(inspected.lines.join('\n'), /bad\.png.*(decode|image)|(decode|image).*bad\.png/i);
});

test('a recorded missing page asset rejects rendering before publishing output', { skip: !enabled }, async () => {
  const { render } = await load('render.mjs');
  const root = await folder();
  const out = join(root, 'out.mp4');
  await writeFile(join(root, 'index.html'), page('<img src="missing.png" width="20" height="20">'));
  await assert.rejects(render([root], { out, workers: 1, fps: 4, silent: true, onProgress() {} }), /missing\.png|404/);
  assert.equal(existsSync(out), false);
});

test('browser requests to another origin are blocked by default', { skip: !enabled }, async () => {
  const { look } = await load('look.mjs');
  let requests = 0;
  const other = createServer((_req, res) => { requests++; res.writeHead(200, { 'content-type': 'image/png' }); res.end(Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64')); });
  await new Promise(done => other.listen(0, '127.0.0.1', done));
  try {
    const root = await folder();
    await writeFile(join(root, 'index.html'), page(`<img src="http://127.0.0.1:${other.address().port}/remote.png">`));
    const inspected = await look([root], { count: 2 });
    assert.equal(requests, 0, 'the foreign origin must receive no request');
    assert.equal(inspected.ok, false);
  } finally { await new Promise(done => other.close(done)); }
});
