import { createRequire } from 'node:module';
import { existsSync, readFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PLAYWRIGHT_VERSION = '1.61.1';
export const ROOT = fileURLToPath(new URL('../../../../', import.meta.url));
export const runtimeDir = () => resolve(process.env.FIELD_KIT_FILM_RUNTIME || join(ROOT, '.scratch/openfilm-runtime'));

export function browserRuntime() {
  const dir = runtimeDir();
  const require = createRequire(join(dir, 'package.json'));
  const manifest = join(dir, 'node_modules/playwright-core/package.json');
  if (!existsSync(manifest)) throw new Error('Film browser runtime missing. Run bin/film setup explicitly.');
  const version = JSON.parse(readFileSync(manifest, 'utf8')).version;
  if (version !== PLAYWRIGHT_VERSION) throw new Error(`Film requires playwright-core ${PLAYWRIGHT_VERSION}; found ${version}. Run bin/film setup.`);
  return require(manifest.replace(/package\.json$/, 'index.js'));
}

// Loading format helpers or CLI help never installs or opens a browser.
export const chromium = { launch: options => browserRuntime().chromium.launch(options) };
