// A real video clip (B-roll) playing in a box or full frame: the clip is a sprite sheet (frames in a grid, left to
// right, top to bottom), so the frame on screen is a pure function of t. Cover-cropped into the box, with a slow push,
// optional black and white with film grain (for a flashback), a fade in, rounded corners and a white print edge.
// Make a sheet: ffmpeg -ss 2 -t 2 -i clip.mp4 -vf "fps=12,scale=540:960:force_original_aspect_ratio=increase,crop=540:960,tile=6x4" -frames:v 1 sheet.jpg
// Props: src, cols, rows, frames, fps, x / y / w / h (box; default full frame), radius, border (px), gray (bool),
// grain (0..1), zoom ([from, to] over the life), fadeIn (s), loop (bool), tag ({text, x, y, size}: a small black label).
export const meta = {duration: 2, live: true};
export const defaults = {src: '', cols: 6, rows: 4, frames: 24, fps: 12, x: 0, y: 0, w: 1080, h: 1920, radius: 0, border: 0,
  gray: false, grain: 0, zoom: [1, 1.08], fadeIn: .1, loop: true, tag: null};
const NS = 'http://www.w3.org/2000/svg';
let ids = 0;
const node = (parent, tag, attrs = {}) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); parent.appendChild(n); return n; };
export async function mount(el, props = defaults) {
  const p = {...defaults, ...props}, id = `broll-${++ids}`, pic = new Image();
  if (p.src) { pic.src = p.src; await pic.decode().catch(() => {}); }
  const SW = pic.naturalWidth || p.cols * 540, SH = pic.naturalHeight || p.rows * 960, fw = SW / p.cols, fh = SH / p.rows;
  // cover-fit one frame into the box
  const s = Math.max(p.w / fw, p.h / fh), dw = fw * s, dh = fh * s, ox = p.x + (p.w - dw) / 2, oy = p.y + (p.h - dh) / 2;
  el.style.background = 'transparent';
  const svg = node(el, 'svg', {viewBox: '0 0 1080 1920', preserveAspectRatio: 'xMidYMid slice'});
  Object.assign(svg.style, {position: 'absolute', inset: 0, width: '100%', height: '100%', overflow: 'hidden'});
  const defs = node(svg, 'defs');
  node(node(defs, 'clipPath', {id: id + '-c'}), 'rect', {x: p.x, y: p.y, width: p.w, height: p.h, rx: p.radius});
  if (p.gray) { const f = node(defs, 'filter', {id: id + '-g'}); node(f, 'feColorMatrix', {type: 'matrix', values: '.33 .5 .17 0 0  .33 .5 .17 0 0  .33 .5 .17 0 0  0 0 0 1 0'});
    node(f, 'feComponentTransfer').append(...['R', 'G', 'B'].map(c => { const n = document.createElementNS(NS, 'feFunc' + c); n.setAttribute('type', 'linear'); n.setAttribute('slope', 1.25); n.setAttribute('intercept', -.12); return n; })); }
  if (p.border) node(svg, 'rect', {x: p.x - p.border, y: p.y - p.border, width: p.w + 2 * p.border, height: p.h + 2 * p.border, rx: p.radius + p.border, fill: '#FFFFFF'});
  const box = node(svg, 'g', {'clip-path': `url(#${id}-c)`});
  node(box, 'rect', {x: p.x, y: p.y, width: p.w, height: p.h, fill: '#111'});
  const zoomG = node(box, 'g'), look = node(zoomG, 'g', p.gray ? {filter: `url(#${id}-g)`} : {});
  // nested svg = a viewport onto one cell of the sheet
  const vp = node(look, 'svg', {x: ox, y: oy, width: dw, height: dh, viewBox: `0 0 ${fw} ${fh}`, preserveAspectRatio: 'none', overflow: 'hidden'});
  const img = node(vp, 'image', {href: p.src, x: 0, y: 0, width: SW, height: SH, preserveAspectRatio: 'none'});
  let grainR = null;
  if (p.grain > 0) {
    const gf = node(defs, 'filter', {id: id + '-n', x: 0, y: 0, width: '100%', height: '100%'});
    const turb = node(gf, 'feTurbulence', {type: 'fractalNoise', baseFrequency: .9, numOctaves: 1, seed: 1});
    node(gf, 'feColorMatrix', {type: 'matrix', values: '0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 .5 0'});
    grainR = node(box, 'rect', {x: p.x, y: p.y, width: p.w, height: p.h, filter: `url(#${id}-n)`, opacity: p.grain * .5, style: 'mix-blend-mode:overlay'});
    grainR._turb = turb;
  }
  let tagG = null;
  if (p.tag?.text) {
    const T = {size: 34, x: p.x + 28, y: p.y + 60, ...p.tag};
    tagG = node(svg, 'g');
    node(tagG, 'rect', {x: T.x - 14, y: T.y - T.size, width: T.text.length * T.size * .62 + 28, height: T.size * 1.35, fill: '#141414', rx: 4});
    const tx = node(tagG, 'text', {x: T.x, y: T.y, fill: '#FFFFFF', 'font-family': "'Archivo Black','Inter',system-ui,sans-serif", 'font-size': T.size, 'font-weight': 900, 'letter-spacing': 2});
    tx.textContent = T.text;
  }
  const cx = p.x + p.w / 2, cy = p.y + p.h / 2;
  return {
    seek(t) {
      const life = p.life ?? meta.duration, k = Math.min(1, Math.max(0, t / Math.max(.01, life)));
      let f = Math.floor(Math.max(0, t) * p.fps); f = p.loop ? f % p.frames : Math.min(p.frames - 1, f);
      const c = f % p.cols, r = Math.floor(f / p.cols);
      img.setAttribute('x', -c * fw); img.setAttribute('y', -r * fh);
      const z = p.zoom[0] + (p.zoom[1] - p.zoom[0]) * k;
      zoomG.setAttribute('transform', `translate(${cx} ${cy}) scale(${z.toFixed(4)}) translate(${-cx} ${-cy})`);
      svg.style.opacity = Math.min(1, Math.max(0, t / Math.max(.001, p.fadeIn))).toFixed(3);
      if (grainR) grainR._turb.setAttribute('seed', 1 + (Math.floor(t * 12) % 9));
      if (tagG) tagG.setAttribute('opacity', t > .15 ? 1 : 0);
    },
  };
}
