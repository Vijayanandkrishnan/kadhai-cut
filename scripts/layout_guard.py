#!/usr/bin/env python3
"""Keep words and stickers placed behind the speaker readable: measure how much of each the head and body would hide,
and move, shrink or bring forward the ones that would disappear. Run it on storyboard.json before saving.

    layout_guard.py storyboard.json --footage footage.mp4 --assets ASSETS_DIR [--fix] [--report guard.json]

The person is measured from the footage itself (Apple Vision mask, five frames a second, cached beside the footage),
so it follows real head and hair movement, not a face box. Limits: a word behind the person may lose at most 6% of
any one letter at any moment (hair gets an 8 px margin); a sticker at most 30%. Fixes, in order: raise it (inside the top safe zone),
shrink it (down to 60%), then bring it in front of the person above the head. Without --fix it only reports.
"""
import argparse, hashlib, json, math, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import cv2

HERE = Path(__file__).resolve().parent
W, H, CELL = 1080, 1920, 4                      # masks are kept at 270x480: one cell = 4x4 frame pixels
TOP_SAFE, LIMIT_TEXT, LIMIT_STICKER, LIMIT_BOX, STEP = 220, .06, .30, .10, 6


def person_track(footage):
    """(times, masks[n,480,270] bool) for every 6th frame, cached beside the footage."""
    f = Path(footage); st = f.stat()
    key = hashlib.sha1(f'{f.resolve()}|{st.st_size}|{int(st.st_mtime)}'.encode()).hexdigest()[:12]
    cache = f.with_name(f'.{f.stem}.person-{key}.npz')
    if cache.exists():
        d = np.load(cache); return d['t'], d['m']
    tool = HERE / 'person_matte'
    if not tool.exists(): sys.exit(f'Build the mask tool first: swiftc -O {HERE}/person_matte.swift -o {tool}')
    frames = int(float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames', '-of', 'default=nw=1:nk=1', str(f)],
                                      capture_output=True, text=True).stdout.split()[0]))
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([str(tool), str(f), d, '0', str(frames), str(STEP)], check=True, capture_output=True)
        names = sorted(os.listdir(d))
        t = np.array([int(n[:5]) / 30 for n in names])
        m = np.stack([cv2.resize(cv2.imread(f'{d}/{n}', cv2.IMREAD_GRAYSCALE), (W // CELL, H // CELL), interpolation=cv2.INTER_AREA) > 127 for n in names])
    np.savez_compressed(cache, t=t, m=m)
    return t, m


def grown(masks, cells=2):
    """The person plus a margin (hair edges blur and move between the sampled frames)."""
    k = np.ones((2 * cells + 1, 2 * cells + 1), np.uint8)
    return np.stack([cv2.dilate(m.astype(np.uint8), k).astype(bool) for m in masks])


def word_box(p):
    """Letters of overlays/big-word: baseline y, heavy caps about 0.62 em wide, fitted into `width`."""
    word = str(p.get('word', '')); n = max(1, len(word)); width = p.get('width', 880); x = p.get('x', 540); y = p.get('y', 560)
    size = min(p.get('size', 290), width / (n * .62))
    w = n * .62 * size
    return size, (x - w / 2, y - .74 * size, x + w / 2, y)


def text_mask(p):
    size, (x0, y0, x1, y1) = word_box(p)
    m = np.zeros((H // CELL, W // CELL), bool)
    m[max(0, int(y0 // CELL)):max(0, int(y1 // CELL)), max(0, int(x0 // CELL)):max(0, int(x1 // CELL))] = True
    return m, size, (x0, y0, x1, y1)


def sticker_mask(p, assets):
    src = Path(assets) / Path(p.get('src', '')).name
    img = cv2.imread(str(src), cv2.IMREAD_UNCHANGED)
    if img is None or img.shape[2] < 4: return None, None
    pad = int(p.get('pad', 0)); a = img[pad:img.shape[0] - pad or None, pad:img.shape[1] - pad or None, 3]
    nh, nw = a.shape; s = min(p.get('w', 640) / nw, p.get('h', 520) / nh)
    w, h = max(1, int(nw * s / CELL)), max(1, int(nh * s / CELL))
    small = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA) > 60
    m = np.zeros((H // CELL, W // CELL), bool)
    x0, y0 = int((p.get('x', 540) - nw * s / 2) / CELL), int((p.get('y', 520) - nh * s / 2) / CELL)
    ys, xs = slice(max(0, y0), min(H // CELL, y0 + h)), slice(max(0, x0), min(W // CELL, x0 + w))
    m[ys, xs] = small[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    return m, (x0 * CELL, y0 * CELL, (x0 + w) * CELL, (y0 + h) * CELL)


def hidden(shape, t, masks, start, end, parts=1, q=95):
    """Share hidden by the person at the worst moment after the entrance (95th percentile). With parts > 1 the shape is
    split into that many equal columns (letters) and the worst column counts, so one swallowed letter fails."""
    sel = (t >= start + .25) & (t <= end - .1)
    if not sel.any(): sel = (t >= start) & (t <= end)
    if not sel.any() or not shape.any(): return 0.0
    cols = np.where(shape.any(0))[0]; edges = np.linspace(cols[0], cols[-1] + 1, parts + 1).astype(int)
    pieces = [shape[:, a:b] for a, b in zip(edges, edges[1:])]
    worst = []
    for m in masks[sel]:
        worst.append(max((m[:, a:b] & q).sum() / max(1, q.sum()) for (a, b), q in zip(zip(edges, edges[1:]), pieces)))
    return float(np.percentile(worst, q))


def head_top(t, masks, start, end, x0, x1):
    sel = (t >= start) & (t <= end); cols = slice(max(0, int(x0 // CELL)), int(x1 // CELL))
    tops = [np.argmax(m[:, cols].any(1)) * CELL for m in masks[sel] if m[:, cols].any()]
    return int(np.percentile(tops, 5)) if tops else H


def guard(sb, t, masks, assets, fix):
    notes = []
    for o in sb.get('overlays', []):
        if o.get('behind') != 'person': continue
        p, piece, s, e = o.setdefault('props', {}), o['piece'], o['start'], o['end']
        if piece.endswith('/big-word'):
            m, size, box = text_mask(p); n = max(1, len(str(p.get('word', '')))); h = hidden(m, t, masks, s, e, n, 100)
            if h <= LIMIT_TEXT: notes.append(f'ok      {s:6.2f}s {piece} "{p.get("word")}": {h:.0%} hidden'); continue
            if not fix: notes.append(f'HIDDEN  {s:6.2f}s {piece} "{p.get("word")}": {h:.0%} of the letters behind the head'); continue
            orig = dict(p); done = None
            kick = 84 + 40 if p.get('kicker') else 0
            for scale in (1, .92, .85, .78, .72, .66, .6):
                p['size'] = round(orig.get('size', 290) * scale)
                for y in range(int(orig.get('y', 560)), 0, -10):
                    p['y'] = y; m, size, box = text_mask(p)
                    if box[1] - kick < TOP_SAFE: break
                    if hidden(m, t, masks, s, e, n, 100) <= LIMIT_TEXT: done = (y, p['size']); break
                if done: break
            if done:
                notes.append(f'FIXED   {s:6.2f}s "{p.get("word")}": {h:.0%} hidden; moved y {orig.get("y", 560)} -> {done[0]}, size {orig.get("size", 290)} -> {done[1]}')
            else:
                p.clear(); p.update(orig); m, size, box = text_mask(p)
                top = head_top(t, masks, s, e, box[0], box[2])
                p['y'] = max(int(TOP_SAFE + kick + .74 * size), min(p.get('y', 560), top - 24)); o.pop('behind')
                notes.append(f'FRONT   {s:6.2f}s "{p.get("word")}": {h:.0%} hidden and no room above the head; now in front at y {p["y"]}')
        elif piece.endswith('/sticker-pop'):
            m, box = sticker_mask(p, assets)
            if m is None: notes.append(f'skip    {s:6.2f}s {piece}: picture not found in {assets}'); continue
            h = hidden(m, t, masks, s, e)
            if h <= LIMIT_STICKER: notes.append(f'ok      {s:6.2f}s sticker {Path(p["src"]).name}: {h:.0%} hidden'); continue
            if not fix: notes.append(f'HIDDEN  {s:6.2f}s sticker {Path(p["src"]).name}: {h:.0%} behind the person'); continue
            oy, done = p.get('y', 520), None
            for y in range(int(oy), 0, -10):
                p['y'] = y; m, box = sticker_mask(p, assets)
                if box[1] < TOP_SAFE: break
                if hidden(m, t, masks, s, e) <= LIMIT_STICKER: done = y; break
            if done is not None: notes.append(f'FIXED   {s:6.2f}s sticker {Path(p["src"]).name}: {h:.0%} hidden; moved y {oy} -> {done}')
            else:
                p['y'] = oy; ow_, oh_ = p.get('w', 640), p.get('h', 520)
                for k in (.85, .7, .55):
                    p['w'], p['h'] = round(ow_ * k), round(oh_ * k); m, box = sticker_mask(p, assets)
                    if hidden(m, t, masks, s, e) <= LIMIT_STICKER: notes.append(f'FIXED   {s:6.2f}s sticker {Path(p["src"]).name}: {h:.0%} hidden; shrunk to {k:.0%}'); break
                else:
                    p['w'], p['h'] = ow_, oh_; notes[len(notes):] = [f'HIDDEN  {s:6.2f}s sticker {Path(p["src"]).name}: {h:.0%} hidden and no room: move it to the side']
        elif all(k in p for k in ('x', 'y', 'w')):          # panels, clips and lists: x / y top-left, w, h (or rows of items)
            h_ = p.get('h') or (len(p.get('items', [])) * p.get('size', 40) * 2.2 + (p.get('size', 40) * 1.6 if p.get('title') else 0))
            m = np.zeros((H // CELL, W // CELL), bool); m[int(p['y'] // CELL):int((p['y'] + h_) // CELL), int(p['x'] // CELL):int((p['x'] + p['w']) // CELL)] = True
            h = hidden(m, t, masks, s, e)
            if h <= LIMIT_BOX: notes.append(f'ok      {s:6.2f}s {piece}: {h:.0%} hidden'); continue
            if not fix: notes.append(f'HIDDEN  {s:6.2f}s {piece}: {h:.0%} behind the person'); continue
            ox, oy, ow, oh, done = p['x'], p['y'], p['w'], p.get('h'), None
            for k in (1, .92, .85, .78, .7):                 # keep the top edge, shrink about the centre line, then lift
                w2, hh = ow * k, h_ * k
                for y in range(int(oy), TOP_SAFE - 1, -10):
                    m = np.zeros((H // CELL, W // CELL), bool); x2 = ox + (ow - w2) / 2
                    m[int(y // CELL):int((y + hh) // CELL), int(x2 // CELL):int((x2 + w2) // CELL)] = True
                    if hidden(m, t, masks, s, e) <= LIMIT_BOX: done = (round(x2), y, round(w2), round(hh)); break
                if done: break
            if done:
                p['x'], p['y'], p['w'] = done[0], done[1], done[2]
                if oh: p['h'] = done[3]
                notes.append(f'FIXED   {s:6.2f}s {piece}: {h:.0%} hidden; now x {done[0]} y {done[1]} w {done[2]}' + (f' h {done[3]}' if oh else ''))
            else: notes.append(f'HIDDEN  {s:6.2f}s {piece}: {h:.0%} hidden and no room above the head: shorten it or make it full screen')
        else:
            notes.append(f'unchecked {s:6.2f}s {piece} (behind the person): look at it in the frames')
    return notes


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('storyboard'); ap.add_argument('--footage', required=True); ap.add_argument('--assets', required=True)
    ap.add_argument('--fix', action='store_true'); ap.add_argument('--report')
    a = ap.parse_args()
    sb = json.load(open(a.storyboard)); t, masks = person_track(a.footage); masks = grown(masks)
    notes = guard(sb, t, masks, a.assets, a.fix)
    print('\n'.join(notes))
    if a.fix: json.dump(sb, open(a.storyboard, 'w'), indent=1, ensure_ascii=False)
    if a.report: json.dump(notes, open(a.report, 'w'), indent=1)
    sys.exit(1 if any(n.startswith('HIDDEN') for n in notes) else 0)
