#!/usr/bin/env python3
"""Move the captions above the head: for the whole reel, at chosen moments, or now and then by itself.

    caption_spots.py storyboard.json --footage footage.mp4 --words words.json --top               # whole reel on top
    caption_spots.py storyboard.json --footage footage.mp4 --words words.json --at 14.2-16.4,40-44
    caption_spots.py storyboard.json --footage footage.mp4 --words words.json --auto [--every 12]
    caption_spots.py storyboard.json ... --clear                                                    # back to the bottom

It writes "captionTrack" spans ({start, end, dy}) into the storyboard. Each span's height comes from the speaker's real
head top over that span (Apple Vision mask, cached), so the caption sits above the hair with a gap and inside the app's
safe zone (below y 230). A span is skipped when a graphic already uses the top band then. Span edges are moved into the
nearest pause between words, so the short glide up or down happens while no caption is on screen.
--auto picks clear moments of 3 to 6 s about every 12 s, preferring sentences with highlighted words.
Run quick_fix.py afterwards: only the moved seconds are redrawn.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout_guard import person_track, CELL, H

CAP_Y, CAP_H, TOP_SAFE, GAP = 1570, 110, 232, 30          # the "column" caption: centre y and height at the bottom spot


def head_top(t, masks, s, e):
    sel = (t >= s - .2) & (t <= e + .2)
    tops = [np.argmax(m.any(1)) * CELL for m in masks[sel] if m.any()]
    return min(tops) if tops else H


def extent(piece, p):
    """Rough top and bottom (frame px) of a graphic from its props. Pieces whose y is their centre are measured from it."""
    y, size, name = p['y'], p.get('size', 80), piece.rsplit('/', 1)[-1]
    if 'sticker' in piece: return y - p.get('h', 0) / 2, y + p.get('h', 0) / 2
    if name == 'big-word': return y - size * .55, y + size * .55
    if name == 'ghost-stack': half = size * .72 * p.get('gap', 1.25) + size * .45; return y - half, y + half
    if name == 'slot-word': return y - size * .65, y + size * .65 + 70          # capsule, then the small tab under it
    if name == 'stat': return y - size * .55, y + size * .55 + 110
    if name == 'fx-tap': return y - 70, y + 70
    if name == 'emoji-pop': return y - size / 2, y + size / 2
    if name == 'rule-caption': return y - size * 1.1, y + 70
    if name == 'credit': return y - 130, y + 40
    if name == 'tag': return y - 10, y + 80
    if name == 'list': return y, y + len(p.get('items', [1])) * size * 1.7
    return y, y + (p.get('h') or size * (len(p.get('lines', [1])) * 1.3 + 1))


def busy(sb, s, e, y0, y1):
    """A graphic in the band y0..y1 during s..e (headline, slam, stickers, panels, big words)."""
    for o in sb.get('overlays', []):
        if o['end'] <= s or o['start'] >= e: continue
        p = o.get('props', {}); piece = o['piece']
        if o.get('cutaway'): return piece
        if 'y' in p:
            top, bottom = extent(piece, p)
            if top < y1 and bottom > y0: return piece
    return None


def snap(words, t, side):
    """The middle of the widest pause between words within 0.8 s of t."""
    gaps = [(b['start'] - a['end'], (a['end'] + b['start']) / 2) for a, b in zip(words, words[1:]) if abs((a['end'] + b['start']) / 2 - t) < .8]
    if not gaps: return t
    return max(gaps)[1]


def span_for(sb, t, masks, words, s, e, cap_y=None, max_y=900):
    cap_y = cap_y or CAP_Y
    s = s if s <= 0 else snap(words, s, 'start'); e = e if e >= words[-1]['end'] else snap(words, e, 'end')
    if e - s < 2: return None, f'{s:.2f}-{e:.2f}s: too short (under 2 s looks like a glitch)'
    top = head_top(t, masks, s, e)
    centre = min(top - GAP - CAP_H / 2, max_y)
    if centre - CAP_H / 2 < TOP_SAFE: return None, f'{s:.2f}-{e:.2f}s: head too high (hair at y {top}), no room above it'
    hit = busy(sb, s, e, centre - CAP_H / 2 - 10, centre + CAP_H / 2 + 10)
    if hit: return None, f'{s:.2f}-{e:.2f}s: {hit} uses the top then'
    return {'start': round(s, 3), 'end': round(e, 3), 'dy': round(centre - cap_y)}, f'{s:.2f}-{e:.2f}s: captions above the head at y {centre:.0f}'


def sentences(words):
    out, cur = [], []
    for w in words:
        if cur and w['start'] - cur[-1]['end'] > .25: out.append(cur); cur = []
        cur.append(w)
        if w['text'].rstrip().endswith(('.', '?', '!')): out.append(cur); cur = []
    if cur: out.append(cur)
    return [(c[0]['start'], c[-1]['end'], c) for c in out]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('storyboard'); ap.add_argument('--footage', required=True); ap.add_argument('--words', required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--top', action='store_true'); g.add_argument('--at'); g.add_argument('--auto', action='store_true'); g.add_argument('--clear', action='store_true')
    ap.add_argument('--every', type=float, default=12)
    ap.add_argument('--cap-y', type=float, help='centre y of the caption at its own spot (default 1570, the column style); measure it on a frame')
    ap.add_argument('--max-y', type=float, default=900, help='lowest the caption centre may go')
    a = ap.parse_args()
    sb = json.load(open(a.storyboard)); wd = json.load(open(a.words)); words = wd['words'] if isinstance(wd, dict) else wd
    keep = [x for x in sb.get('captionTrack', []) if not ('dy' in x and set(x) <= {'start', 'end', 'dy'})]     # other caption spans stay
    notes, spans = [], []
    if not a.clear:
        t, masks = person_track(a.footage); dur = (sb.get('footage') or {}).get('duration') or words[-1]['end']
        if a.top:      # whole reel: one span per sentence, so the height follows the head and gives way to graphics
            wanted = []
            for s, e, _ in sentences(words):        # short sentences join their neighbour, so no span is refused as too short
                if wanted and wanted[-1][1] - wanted[-1][0] < 2.5 and s - wanted[-1][1] < .6: wanted[-1] = (wanted[-1][0], e)
                else: wanted.append((s, e))
            if len(wanted) > 1 and wanted[-1][1] - wanted[-1][0] < 2.5: wanted[-2:] = [(wanted[-2][0], wanted[-1][1])]   # a short last line joins the one before
            if wanted: wanted[0] = (0.0, wanted[0][1]) if wanted[0][0] < 1 else wanted[0]; wanted[-1] = (wanted[-1][0], max(wanted[-1][1], dur))
        elif a.at:
            wanted = [tuple(map(float, r.split('-'))) for r in a.at.split(',')]
        else:
            emph = {int(k) for k in (sb.get('emphasis') or {})}; idx = {id(w): i for i, w in enumerate(words)}
            cands = sorted(sentences(words), key=lambda x: -sum(idx[id(w)] in emph for w in x[2]))
            wanted, last = [], -99
            for s, e, c in sorted(cands[:max(1, len(cands) // 2)], key=lambda x: x[0]):
                if 3 <= e - s <= 6.5 and s - last >= a.every and s > 2.5: wanted.append((s, e)); last = s
        for s, e in wanted:
            sp, note = span_for(sb, t, masks, words, s, e, a.cap_y, a.max_y)
            if not sp and 'uses the top' in note:          # try the clear stretches inside it, word to word
                inside = [w for w in words if w['start'] >= s - .05 and w['end'] <= e + .05]; found = False
                i = 0
                while i < len(inside):
                    j = i
                    while j + 1 < len(inside) and not busy(sb, inside[i]['start'], inside[j + 1]['end'], 250, 560): j += 1
                    if inside[j]['end'] - inside[i]['start'] >= 2 and not busy(sb, inside[i]['start'], inside[j]['end'], 250, 560):
                        sub, n2 = span_for(sb, t, masks, words, inside[i]['start'], inside[j]['end'], a.cap_y, a.max_y)
                        if sub: spans.append(sub); notes.append(n2 + ' (part of the sentence)'); found = True
                    i = j + 1
                if not found: notes.append(note)
                continue
            notes.append(note)
            if sp: spans.append(sp)
        merged = []          # join touching spans at nearly the same height, so the captions do not bob between sentences
        for sp in spans:
            if merged and sp['start'] - merged[-1]['end'] < .4 and abs(sp['dy'] - merged[-1]['dy']) < 60:
                merged[-1]['end'] = sp['end']; merged[-1]['dy'] = min(merged[-1]['dy'], sp['dy'])
            else: merged.append(dict(sp))
        spans = merged
    sb['captionTrack'] = keep + spans
    if not sb['captionTrack']: sb.pop('captionTrack')
    json.dump(sb, open(a.storyboard, 'w'), indent=1, ensure_ascii=False)
    print('\n'.join(notes) or 'Captions back at the bottom.')
    print(f'{len(spans)} span(s) on top, {sum(x["end"] - x["start"] for x in spans):.1f} s.')
