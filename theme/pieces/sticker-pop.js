import {C} from '../../kit.js';

// A real object as a die-cut sticker: a transparent cut-out picture with a thick white outline and a soft drop shadow
// lands on the frame with a springy move (pop, drop from above, slide in from a side, or slap with a tilt), then
// breathes with a slow float. An optional price-tag label (black slab, white word, bold red value) snaps in beside it.
// Made for "show the thing": an elephant on "elephant", a rope on "rope". Put it behind the speaker with
// behind: "person" for depth. Deterministic: every move is a function of t.
// Props: src (address from the server root), x / y (centre, frame px), w / h (box the picture is fitted in),
// at (delay, s), enter ('pop' | 'drop' | 'left' | 'right' | 'slap'), dur (entry seconds, .5), rot (resting tilt, deg),
// outline (white edge px, 12), shadow (0..1, .35), float (px, 8), exit (seconds of the shrink at the end, .18),
// gray (true: black and white picture), label ({word, value, x, y, size, at, side}), scaleTo ([from, to] slow push over life),
// baked (true: src already has the white edge and shadow, made by scripts/bake_stickers.py — far faster to render), pad
// (the baked picture's transparent margin, px of the file).
export const meta = {duration: 3, live: true};
export const defaults = {src: '', x: 540, y: 520, w: 640, h: 520, at: 0, enter: 'pop', dur: .5, rot: -4, outline: 12,
  shadow: .35, float: 8, exit: .18, gray: false, label: null, scaleTo: [1, 1.04], baked: false, pad: 0};

const NS = 'http://www.w3.org/2000/svg';
let ids = 0;
const node = (parent, tag, attrs = {}) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); parent.appendChild(n); return n; };
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
// a damped spring from 0 to 1 with one clear overshoot
const spring = q => q <= 0 ? 0 : q >= 1 ? 1 : 1 - Math.exp(-6 * q) * Math.cos(9.5 * q);
const easeOut = q => 1 - Math.pow(1 - clamp(q), 3);

export async function mount(el, props = defaults) {
  const p = {...defaults, ...props}, id = `sticker-${++ids}`, pic = new Image();
  if (p.src) { pic.src = p.src; await pic.decode().catch(() => {}); }
  const NW = pic.naturalWidth || 4, NH = pic.naturalHeight || 3, pad = p.baked ? p.pad : 0;
  const nw = Math.max(1, NW - 2 * pad), nh = Math.max(1, NH - 2 * pad), s = Math.min(p.w / nw, p.h / nh);
  const w = nw * s, h = nh * s, x0 = p.x - w / 2, y0 = p.y - h / 2;   // the object's own box (labels sit by it)
  el.style.background = 'transparent';
  const svg = node(el, 'svg', {viewBox: '0 0 1080 1920', preserveAspectRatio: 'xMidYMid meet'});
  Object.assign(svg.style, {width: '100%', height: '100%', display: 'block', overflow: 'visible'});
  const defs = node(svg, 'defs');
  // white die-cut edge: grow the alpha, flood it white, put the picture on top; then a soft shadow under all of it
  const f = node(defs, 'filter', {id, x: '-25%', y: '-25%', width: '150%', height: '160%', 'color-interpolation-filters': 'sRGB'});
  node(f, 'feMorphology', {in: 'SourceAlpha', operator: 'dilate', radius: p.outline, result: 'grow'});
  node(f, 'feGaussianBlur', {in: 'grow', stdDeviation: 1.2, result: 'growSoft'});
  node(f, 'feFlood', {'flood-color': '#FFFFFF', result: 'white'});
  node(f, 'feComposite', {in: 'white', in2: 'growSoft', operator: 'in', result: 'edge'});
  node(f, 'feGaussianBlur', {in: 'growSoft', stdDeviation: 14, result: 'blur'});
  node(f, 'feOffset', {in: 'blur', dx: 6, dy: 16, result: 'off'});
  node(f, 'feFlood', {'flood-color': '#000', 'flood-opacity': p.shadow, result: 'shade'});
  node(f, 'feComposite', {in: 'shade', in2: 'off', operator: 'in', result: 'shadow'});
  const mg = node(f, 'feMerge');
  node(mg, 'feMergeNode', {in: 'shadow'}); node(mg, 'feMergeNode', {in: 'edge'}); node(mg, 'feMergeNode', {in: 'SourceGraphic'});
  if (p.gray) {
    const gf = node(defs, 'filter', {id: id + '-g'});
    node(gf, 'feColorMatrix', {type: 'saturate', values: 0});
  }
  const outer = node(svg, 'g'), g = p.baked ? node(outer, 'g') : node(outer, 'g', {filter: `url(#${id})`});
  const imgWrap = p.gray && !p.baked ? node(g, 'g', {filter: `url(#${id}-g)`}) : g;
  if (pic.naturalWidth && p.baked) node(imgWrap, 'image', {href: p.src, x: x0 - pad * s, y: y0 - pad * s, width: NW * s, height: NH * s});
  else if (pic.naturalWidth) node(imgWrap, 'image', {href: p.src, x: x0, y: y0, width: w, height: h});
  else node(imgWrap, 'rect', {x: x0, y: y0, width: w, height: h, rx: 24, fill: '#D9D4CA'});

  // price-tag label: black slab with the word in white, the value in bold signal red underneath
  let tag = null;
  if (p.label && (p.label.word || p.label.value)) {
    const L = {size: 64, at: .35, side: 'right', ...p.label};
    const lx = L.x ?? (L.side === 'left' ? x0 + 30 : x0 + w - 30), ly = L.y ?? (y0 + h * .82);
    tag = node(svg, 'g');
    const anchor = L.side === 'left' ? 'start' : 'end';
    const font = "'Archivo Black', 'Anton', 'Inter', system-ui, sans-serif";
    let yy = ly;
    if (L.word) {
      const tw = L.word.length * L.size * .62 + 40;
      node(tag, 'rect', {x: anchor === 'end' ? lx - tw : lx, y: yy - L.size * .95, width: tw, height: L.size * 1.2, fill: C?.ink ?? '#141414', rx: 6});
      const t1 = node(tag, 'text', {x: anchor === 'end' ? lx - 20 : lx + 20, y: yy, 'text-anchor': anchor, fill: '#FFFFFF', 'font-family': font, 'font-size': L.size, 'font-weight': 900});
      t1.textContent = L.word; yy += L.size * 1.25;
    }
    if (L.value) {
      const t2 = node(tag, 'text', {x: anchor === 'end' ? lx - 10 : lx + 10, y: yy + L.size * .3, 'text-anchor': anchor, fill: C?.crimson ?? '#D7262B',
        'font-family': font, 'font-size': L.size * 1.55, 'font-weight': 900, stroke: '#FFFFFF', 'stroke-width': 10, 'paint-order': 'stroke', 'stroke-linejoin': 'round'});
      t2.textContent = L.value;
    }
    tag._at = L.at;
  }

  const life = () => p.life ?? meta.duration;
  return {
    seek(t) {
      const q = clamp((t - p.at) / Math.max(.01, p.dur)), k = spring(q), e = easeOut(q);
      const L = life(), out = p.exit > 0 ? clamp((L - t) / p.exit) : 1;
      let dx = 0, dy = 0, sc = 1, rot = p.rot, op = q > 0 ? 1 : 0;
      if (p.enter === 'pop') { sc = .2 + .8 * k; rot = p.rot * (2 - k); }
      else if (p.enter === 'drop') { dy = -(1 - k) * 900; rot = p.rot + (1 - e) * -10; }
      else if (p.enter === 'left') { dx = -(1 - k) * 1100; rot = p.rot - (1 - e) * 14; }
      else if (p.enter === 'right') { dx = (1 - k) * 1100; rot = p.rot + (1 - e) * 14; }
      else if (p.enter === 'slap') { sc = 1 + (1 - k) * .9; rot = p.rot + (1 - k) * 18; op = clamp(q * 4); }
      const since = Math.max(0, t - p.at - p.dur), push = p.scaleTo[0] + (p.scaleTo[1] - p.scaleTo[0]) * clamp(t / Math.max(.01, L));
      dy += Math.sin(since * 2.2) * p.float * clamp(since * 2);
      sc *= push * (.6 + .4 * out); op *= out;
      outer.setAttribute('opacity', op.toFixed(3));
      outer.setAttribute('transform', `translate(${(p.x + dx).toFixed(1)} ${(p.y + dy).toFixed(1)}) rotate(${rot.toFixed(2)}) scale(${sc.toFixed(4)}) translate(${-p.x} ${-p.y})`);
      if (tag) {
        const tq = clamp((t - p.at - tag._at) / .35), tk = spring(tq);
        tag.setAttribute('opacity', (tq > 0 ? out : 0).toFixed(3));
        const cx = p.x, cy = p.y;
        tag.setAttribute('transform', `translate(${cx} ${cy}) scale(${(.3 + .7 * tk).toFixed(4)}) rotate(${((1 - tk) * -8).toFixed(2)}) translate(${-cx} ${-cy})`);
      }
    },
  };
}
