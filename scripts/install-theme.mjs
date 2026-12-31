#!/usr/bin/env node
// Install (or refresh) the Kadhai Cut theme in a running ContentSkills:  node scripts/install-theme.mjs
// Another look: node scripts/install-theme.mjs --look editorial   (theme "kc-editorial": that ContentSkills theme plus the
// Kadhai Cut sticker and clip pieces). Looks are listed in styles/catalog.json.
import { execFileSync } from 'node:child_process';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, '..');
const call = (tool, args) => execFileSync(process.execPath, [join(here, 'cs.mjs'), `contentskills_${tool}`, JSON.stringify(args)], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
const { pieces, ...base } = JSON.parse(readFileSync(join(root, 'theme/theme.json'), 'utf8'));
const lookAt = process.argv.indexOf('--look'), lookName = lookAt > 0 ? process.argv[lookAt + 1] : null;
let theme = base, from = null;
if (lookName && lookName !== 'kadhai-cut') {
  const look = JSON.parse(readFileSync(join(root, 'styles/catalog.json'), 'utf8')).looks.find(l => l.id === lookName);
  if (!look) { console.error(`No look "${lookName}" in styles/catalog.json`); process.exit(1); }
  from = look.base;
  theme = { slug: look.theme, extends: look.base, title: `Kadhai Cut · ${look.name}`, summary: `${look.summary} With Kadhai Cut's die-cut photo stickers and clip windows.` };
}
const exists = call('list_themes', {}).includes(`"${theme.slug}"`);
if (exists) { const { extends: _, ...change } = theme; call('update_theme', change); } else call('create_theme', theme);
for (const p of pieces) {
  call('save_piece', { slug: theme.slug, ...p, code: readFileSync(join(root, 'theme/pieces', `${p.itemId}.js`), 'utf8') });
  console.log(`saved ${p.category}/${p.itemId}`);
}
// Paper Collage: its scraps leave by falling, straight across the speaker's face. Save versions of the pieces on this machine that
// lift and fade instead (and that never slide up over the face on the way in). Built from the local ContentSkills copy, not shipped here.
if (from === 'collage') {
  const dir = join(process.env.CONTENTSKILLS_HOME || join(homedir(), 'contentskills'), 'library/themes/collage/overlays/pieces');
  let done = 0; const skipped = [];
  for (const file of existsSync(dir) ? readdirSync(dir).filter(f => /^[a-z].*\.js$/.test(f)).sort() : []) {
    const id = file.slice(0, -3), code = cleanExit(readFileSync(join(dir, file), 'utf8'));
    if (!code) { skipped.push(id); continue; }
    const about = code.match(/^\/\/ Props:.*$/m)?.[0].slice(3) ?? '';
    call('save_piece', { slug: theme.slug, category: 'overlays', itemId: id, name: id[0].toUpperCase() + id.slice(1).replaceAll('-', ' '), description: `Paper Collage piece that lifts off cleanly at the end. ${about}`.trim().slice(0, 400), code });
    done++;
  }
  console.log(done ? `saved ${done} paper pieces with a clean exit` : `WARNING: no paper pieces found in ${dir}; set CONTENTSKILLS_HOME and run this again`);
  if (skipped.length) console.log(`WARNING: these pieces have changed and still fall at the end, keep them off the face: ${skipped.join(', ')}`);
}
function cleanExit(code) {
  if (code.split('rig(el, props)').length !== 2 || (code.match(/export (async )?function mount\(/g) ?? []).length !== 1 || !code.includes('export const defaults')) return null;
  return code.replace('rig(el, props)', 'rig(el, {...props, life: 0})')
    .replace(/from: \[0, (\d{3,})\]/g, 'from: [0, -$1]')
    .replace(/export (async )?function mount\(/, '$1function paperMount(') + `
/** Kadhai Cut exit: lift and fade in the last 0.16 s. */
export async function mount(el, props = defaults) {
  const piece = await paperMount(el, props), life = props.life;
  return {...piece, seek(t) { piece.seek(t); const q = life ? Math.max(0, Math.min(1, (t - life + .16) / .16)) : 0; el.style.opacity = String(1 - q); el.style.transform = q ? \`translateY(\${(-36 * q).toFixed(1)}px)\` : ''; }};
}
`;
}
console.log(`Theme "${theme.slug}" is ${exists ? 'updated' : 'installed'}.`);
