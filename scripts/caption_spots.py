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


def busy(sb, s, e, y0, y1):
    """A graphic in the band y0..y1 during s..e (headline, slam, stickers, panels, big words)."""
    for o in sb.get('overlays', []):
        if o['end'] <= s or o['start'] >= e: continue
        p = o.get('props', {}); piece = o['piece']
        if o.get('cutaway'): return piece
        if 'y' in p:
            size = p.get('size', 80); top = p['y'] - (p.get('h', 0) / 2 if 'sticker' in piece else size * .9 if 'big-word' in piece else 0)
            bottom = p['y'] + (p.get('h', 0) / 2 if 'sticker' in piece else p.get('h') or size * (len(p.get('lines', [1])) * 1.3 + 1))
            if top < y1 and bottom > y0: return piece
    return None


def snap(words, t, side):
    """The middle of the widest pause between words within 0.8 s of t."""
    gaps = [(b['start'] - a['end'], (a['end'] + b['start']) / 2) for a, b in zip(words, words[1:]) if abs((a['end'] + b['start']) / 2 - t) < .8]
    if not gaps: return t
    return max(gaps)[1]


def span_for(sb, t, masks, words, s, e):
    s, e = snap(words, s, 'start'), snap(words, e, 'end')
    if e - s < 2: return None, f'{s:.2f}-{e:.2f}s: too short (under 2 s looks like a glitch)'
    top = head_top(t, masks, s, e)
    centre = min(top - GAP - CAP_H / 2, 430)
    if centre - CAP_H / 2 < TOP_SAFE: return None, f'{s:.2f}-{e:.2f}s: head too high (hair at y {top}), no room above it'
    hit = busy(sb, s, e, centre - CAP_H / 2 - 10, centre + CAP_H / 2 + 10)
    if hit: return None, f'{s:.2f}-{e:.2f}s: {hit} uses the top then'
    return {'start': round(s, 3), 'end': round(e, 3), 'dy': round(centre - CAP_Y)}, f'{s:.2f}-{e:.2f}s: captions above the head at y {centre:.0f}'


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
    a = ap.parse_args()
    sb = json.load(open(a.storyboard)); wd = json.load(open(a.words)); words = wd['words'] if isinstance(wd, dict) else wd
    keep = [x for x in sb.get('captionTrack', []) if not ('dy' in x and set(x) <= {'start', 'end', 'dy'})]     # other caption spans stay
    notes, spans = [], []
    if not a.clear:
        t, masks = person_track(a.footage); dur = (sb.get('footage') or {}).get('duration') or words[-1]['end']
        if a.top:      # whole reel: one span per sentence, so the height follows the head and gives way to graphics
            wanted = [(s, e) for s, e, _ in sentences(words)]
        elif a.at:
            wanted = [tuple(map(float, r.split('-'))) for r in a.at.split(',')]
        else:
            emph = {int(k) for k in (sb.get('emphasis') or {})}; idx = {id(w): i for i, w in enumerate(words)}
            cands = sorted(sentences(words), key=lambda x: -sum(idx[id(w)] in emph for w in x[2]))
            wanted, last = [], -99
            for s, e, c in sorted(cands[:max(1, len(cands) // 2)], key=lambda x: x[0]):
                if 3 <= e - s <= 6.5 and s - last >= a.every and s > 2.5: wanted.append((s, e)); last = s
        for s, e in wanted:
            sp, note = span_for(sb, t, masks, words, s, e)
            if not sp and 'uses the top' in note:          # try the clear stretches inside it, word to word
                inside = [w for w in words if w['start'] >= s - .05 and w['end'] <= e + .05]; found = False
                i = 0
                while i < len(inside):
                    j = i
                    while j + 1 < len(inside) and not busy(sb, inside[i]['start'], inside[j + 1]['end'], 250, 560): j += 1
                    if inside[j]['end'] - inside[i]['start'] >= 2 and not busy(sb, inside[i]['start'], inside[j]['end'], 250, 560):
                        sub, n2 = span_for(sb, t, masks, words, inside[i]['start'], inside[j]['end'])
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
