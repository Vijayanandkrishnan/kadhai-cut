#!/usr/bin/env node
// Install (or refresh) the Kadhai Cut theme in a running ContentSkills:  node scripts/install-theme.mjs
// Another look: node scripts/install-theme.mjs --look editorial   (theme "kc-editorial": that ContentSkills theme plus the
// Kadhai Cut sticker and clip pieces). Looks are listed in styles/catalog.json.
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '..');
const call = (tool, args) => execFileSync(process.execPath, [join(here, 'cs.mjs'), `contentskills_${tool}`, JSON.stringify(args)], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
const { pieces, ...base } = JSON.parse(readFileSync(join(root, 'theme/theme.json'), 'utf8'));
const lookAt = process.argv.indexOf('--look'), lookName = lookAt > 0 ? process.argv[lookAt + 1] : null;
let theme = base;
if (lookName && lookName !== 'kadhai-cut') {
  const look = JSON.parse(readFileSync(join(root, 'styles/catalog.json'), 'utf8')).looks.find(l => l.id === lookName);
  if (!look) { console.error(`No look "${lookName}" in styles/catalog.json`); process.exit(1); }
  theme = { slug: look.theme, extends: look.base, title: `Kadhai Cut · ${look.name}`, summary: `${look.summary} With Kadhai Cut's die-cut photo stickers and clip windows.` };
}
const exists = call('list_themes', {}).includes(`"${theme.slug}"`);
if (exists) { const { extends: _, ...change } = theme; call('update_theme', change); } else call('create_theme', theme);
for (const p of pieces) {
  call('save_piece', { slug: theme.slug, ...p, code: readFileSync(join(root, 'theme/pieces', `${p.itemId}.js`), 'utf8') });
  console.log(`saved ${p.category}/${p.itemId}`);
}
console.log(`Theme "${theme.slug}" is ${exists ? 'updated' : 'installed'}.`);
