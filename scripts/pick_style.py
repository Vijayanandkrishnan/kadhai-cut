#!/usr/bin/env python3
"""Choose a different style and look for each reel, so reels do not all come out the same.

    pick_style.py list                                  # every style and look
    pick_style.py suggest finance [--n 3]               # fresh combinations for a kind of video
    pick_style.py use proof-desk tech my-reel           # record the choice (after the user picks)

A style is how the reel is built (shape, signature moves, pace); a look is how it is drawn (a ContentSkills theme plus
the Kadhai Cut sticker and clip pieces: install it with `node scripts/install-theme.mjs --look <id>`).
History lives in ~/.config/kadhai-cut/history.json: the last 3 reels' looks and the last 5 reels' signature moves are
avoided, so two reels in a row never share a look.
"""
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAT = json.load(open(ROOT / 'styles/catalog.json'))
HIST = Path.home() / '.config/kadhai-cut/history.json'


def history():
    return json.load(open(HIST)) if HIST.exists() else []


def suggest(kind, n=3):
    h = history(); recent_looks = {x['look'] for x in h[-3:]}; recent_moves = {m for x in h[-5:] for m in x.get('moves', [])}
    match = [s for s in CAT['styles'] if kind in s['for']]
    styles = match + [s for s in CAT['styles'] if s not in match]       # best fits first, then the others for variety
    out = []
    for s in styles:
        looks = [l for l in CAT['looks'] if s['id'] in l['for'] and l['id'] not in recent_looks] or [l for l in CAT['looks'] if l['id'] not in recent_looks]
        for l in looks:
            moves = [m for m in s['moves'] if m not in recent_moves] or s['moves']
            out.append((s, l, moves[:3]))
    # spread the picks: a different style first, then a different look
    picked, seen_s, seen_l = [], set(), set()
    for rnd in range(3):
        for s, l, m in out:
            if len(picked) >= n: break
            if (rnd == 0 and (s['id'] in seen_s or l['id'] in seen_l)) or (rnd == 1 and l['id'] in seen_l) or any(p[0] is s and p[1] is l for p in picked): continue
            picked.append((s, l, m)); seen_s.add(s['id']); seen_l.add(l['id'])
    return picked


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'list':
        print('STYLES'); [print(f'  {s["id"]:15} {s["name"]:15} for {", ".join(s["for"])}') for s in CAT['styles']]
        print('LOOKS');  [print(f'  {l["id"]:15} {l["name"]:17} {l["summary"]}') for l in CAT['looks']]
    elif a[0] == 'suggest':
        kind = a[1] if len(a) > 1 else 'story'; n = int(a[a.index('--n') + 1]) if '--n' in a else 3
        for i, (s, l, m) in enumerate(suggest(kind, n), 1):
            print(f'{i}. {s["name"]} in {l["name"]}  ({s["id"]} + {l["id"]})\n   {s["shape"]}\n   captions: {s.get("captions", "bottom")}\n   moves: {"; ".join(m)}\n   look: {l["summary"]}')
    elif a[0] == 'use' and len(a) >= 4:
        s = next(x for x in CAT['styles'] if x['id'] == a[1]); l = next(x for x in CAT['looks'] if x['id'] == a[2])
        h = history(); h.append({'reel': a[3], 'style': s['id'], 'look': l['id'], 'moves': a[4:] or s['moves'][:3], 'at': time.strftime('%Y-%m-%d')})
        HIST.parent.mkdir(parents=True, exist_ok=True); json.dump(h, open(HIST, 'w'), indent=1)
        print(f'Recorded {a[3]}: {s["name"]} in {l["name"]}.')
    else: sys.exit(__doc__)
