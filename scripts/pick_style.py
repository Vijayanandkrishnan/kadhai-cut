#!/usr/bin/env python3
"""Choose a different style and look for each reel, so reels do not all come out the same.

    pick_style.py list                                  # every style and look
    pick_style.py suggest finance [--n 8]               # fresh combinations for a kind of video (8 by default)
    pick_style.py sheet finance --take take.mp4 [--n 8] [--out style-options.jpg]   # the same, drawn over a frame of the take
    pick_style.py looks --take take.mp4 [--out all-looks.jpg]                        # every look as a picture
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


def suggest(kind, n=8):
    """n fresh style + look pairs: best-fit styles first, every look at most once, each style at most twice."""
    h = history(); recent_looks = {x['look'] for x in h[-3:]}; recent_moves = {m for x in h[-5:] for m in x.get('moves', [])}
    match = [s for s in CAT['styles'] if kind in s['for']]
    styles = match + [s for s in CAT['styles'] if s not in match]       # best fits first, then the others for variety
    picked, used_l, count = [], set(), {}
    for rnd in range(2):                                                 # round 1: one pair per style; round 2: a second look for the best fits
        for s in styles:
            if len(picked) >= n: break
            if count.get(s['id'], 0) > rnd: continue
            looks = [l for l in CAT['looks'] if s['id'] in l['for'] and l['id'] not in recent_looks and l['id'] not in used_l] \
                or [l for l in CAT['looks'] if l['id'] not in recent_looks and l['id'] not in used_l]
            if not looks: continue
            l = looks[0]; moves = [m for m in s['moves'] if m not in recent_moves] or s['moves']
            picked.append((s, l, moves[:3])); used_l.add(l['id']); count[s['id']] = count.get(s['id'], 0) + 1
    return picked


def theme_look(base):
    """Colours and fonts of a ContentSkills theme (from the running app), for the picture sheet."""
    import subprocess
    out = subprocess.run(['node', str(ROOT / 'scripts/cs.mjs'), 'contentskills_get_theme', json.dumps({'slug': base})], capture_output=True, text=True).stdout
    try: return (json.loads(out).get('manifest') or {}).get('look') or {}
    except ValueError: return {}


def font_file(name):
    lib = Path.home() / 'contentskills/library/themes'
    key = name.replace(' ', '').lower()
    for p in sorted(lib.glob('*/fonts/files/*')):
        if p.stem.replace('-', '').lower().startswith(key): return p
    return None


def sheet(picks, frame, out):
    """A picture of each pair: the look's colours, heading font and card style over a frame of the take."""
    import base64, subprocess, tempfile, os
    bg = 'data:image/jpeg;base64,' + base64.b64encode(open(frame, 'rb').read()).decode() if frame else ''
    css, cards = [], []
    for i, (s, l, m) in enumerate(picks, 1):
        lk = theme_look(l['base']); head = lk.get('head', 'Inter'); f = font_file(head)
        if f: css.append(f"@font-face{{font-family:'{head}';src:url('file://{f}')}}")
        surf, ink, acc = lk.get('surface', '#111'), lk.get('ink', '#fff'), lk.get('accent', '#3b82f6'); acc2 = lk.get('accent2', acc)
        card = lk.get('card', 'flat'); rad = lk.get('radius', 18)
        box = {'glass': f'background:rgba(20,22,30,.55);backdrop-filter:blur(10px);border:2px solid rgba(255,255,255,.35);border-radius:{rad}px;color:#fff',
               'paper': f'background:{surf};color:{ink};border-radius:4px;box-shadow:4px 6px 0 rgba(0,0,0,.35);transform:rotate(-2deg)',
               'outline': f'background:rgba(0,0,0,.55);border:3px solid {acc};border-radius:6px;color:{ink}'}.get(card, f'background:{surf};color:{ink};border-radius:10px')
        word = (s['moves'][0].split()[0] if False else {'kadhai-cut': 'KADHAI', 'proof-desk': 'PROOF', 'walkthrough': '3 BHK', 'true-reveal': 'AFTER', 'hands-and-hero': 'HANDMADE',
                'one-breath': 'HONEST', 'daily-series': 'DAY 01', 'myth-buster': 'MYTH', 'countdown': 'TOP 5', 'hot-take': 'WRONG', 'before-after': 'BEFORE', 'story-time': '1987', 'explainer-board': 'WHY?'}.get(s['id'], 'TITLE'))
        lum = lambda h: sum(w * int(h.lstrip('#')[k:k + 2], 16) for w, k in ((.299, 0), (.587, 2), (.114, 4))) if len(h.lstrip('#')) >= 6 else 128
        on_acc = '#111' if lum(acc) > 150 else '#fff'; size = min(54, int(440 / max(len(word), 1)))
        cards.append(f"""<div class=c style="background-image:url('{bg}')"><div class=tint style="background:linear-gradient(180deg,{surf}cc 0%,{surf}00 45%)"></div>
<div class=num style="background:{acc};color:{on_acc}">{i}</div>
<div class=big style="font-size:{size}px;font-family:'{head}';font-weight:{lk.get('headWeight', 800)};color:{ink};text-shadow:0 0 18px {acc}88">{word}</div>
<div class=pill style="{box};font-family:'{head}'">{l['name'].upper()}</div>
<div class=cap style="background:{acc};color:{on_acc};font-family:'{head}'">CAPTION WORDS</div>
<div class=sw>{''.join(f'<i style=background:{c}></i>' for c in (surf, ink, acc, acc2))}</div>
<div class=lab><b>{i}. {s['name']}</b><br>in {l['name']}<br><small>{s.get('captions', 'bottom')} captions · {s['graphics']}</small></div></div>""")
    cols = 4 if len(picks) > 6 else len(picks); rows = -(-len(picks) // cols)
    html = f"""<html><head><style>{''.join(css)}
body{{margin:0;background:#0c0c0e;width:{cols * 300}px;display:grid;grid-template-columns:repeat({cols},300px)}}
.c{{position:relative;width:300px;height:620px;background-size:cover;background-position:center;overflow:hidden;outline:1px solid #000}}
.tint{{position:absolute;inset:0}} .num{{position:absolute;left:12px;top:12px;width:34px;height:34px;border-radius:50%;font:800 20px sans-serif;display:grid;place-items:center}}
.big{{position:absolute;top:70px;width:100%;text-align:center;font-size:54px;letter-spacing:.02em}}
.pill{{position:absolute;top:150px;left:50%;translate:-50% 0;padding:8px 16px;font-size:17px;font-weight:700;white-space:nowrap}}
.cap{{position:absolute;top:212px;left:50%;translate:-50% 0;padding:4px 10px;font-size:15px;font-weight:800;border-radius:4px}}
.sw{{position:absolute;right:10px;top:14px;display:flex;gap:3px}} .sw i{{width:16px;height:16px;border-radius:50%;border:1px solid #fff8}}
.lab{{position:absolute;bottom:0;width:100%;padding:12px 12px 14px;background:linear-gradient(0deg,#000e,#0000);color:#fff;font:600 16px -apple-system,sans-serif;box-sizing:border-box}}
.lab small{{font-weight:400;opacity:.8}}</style></head><body>{''.join(cards)}</body></html>"""
    tmp = Path(tempfile.mkdtemp()) / 'looks.html'; tmp.write_text(html)
    chrome = next((c for c in ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium', 'google-chrome', 'chromium'] if os.path.exists(c) or not c.startswith('/')), None)
    r = subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', f'--window-size={cols * 300},{rows * 620}',
                        f'--screenshot={Path(out).resolve()}', f'file://{tmp}'], capture_output=True)
    if not Path(out).exists(): sys.exit('Could not draw the sheet: needs Google Chrome or Chromium.')
    print(f'Sheet: {out}')


def grab_frame(take):
    import subprocess, tempfile
    if not take: return None
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', take], capture_output=True, text=True).stdout or 0)
    f = Path(tempfile.mkdtemp()) / 'frame.jpg'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(dur * .4), '-i', take, '-frames:v', '1', '-vf', 'scale=300:-2', str(f)])
    return f if f.exists() else None


def opt(a, name, default=None):
    return a[a.index(name) + 1] if name in a else default


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'list':
        print('STYLES'); [print(f'  {s["id"]:15} {s["name"]:15} for {", ".join(s["for"])}') for s in CAT['styles']]
        print('LOOKS');  [print(f'  {l["id"]:15} {l["name"]:17} {l["summary"]}') for l in CAT['looks']]
    elif a[0] in ('suggest', 'sheet'):
        kind = a[1] if len(a) > 1 and not a[1].startswith('--') else 'story'; n = int(opt(a, '--n', 8))
        picks = suggest(kind, n)
        for i, (s, l, m) in enumerate(picks, 1):
            print(f'{i}. {s["name"]} in {l["name"]}  ({s["id"]} + {l["id"]})\n   {s["shape"]}\n   captions: {s.get("captions", "bottom")}\n   moves: {"; ".join(m)}\n   look: {l["summary"]}')
        if a[0] == 'sheet' or '--sheet' in a:
            sheet(picks, grab_frame(opt(a, '--take')), opt(a, '--out', 'style-options.jpg'))
    elif a[0] == 'looks':          # every look as a picture, for a wider choice
        picks = [(next((s for s in CAT['styles'] if s['id'] in l['for']), CAT['styles'][0]), l, []) for l in CAT['looks']]
        sheet(picks, grab_frame(opt(a, '--take')), opt(a, '--out', 'all-looks.jpg'))
    elif a[0] == 'use' and len(a) >= 4:
        s = next(x for x in CAT['styles'] if x['id'] == a[1]); l = next(x for x in CAT['looks'] if x['id'] == a[2])
        h = history(); h.append({'reel': a[3], 'style': s['id'], 'look': l['id'], 'moves': a[4:] or s['moves'][:3], 'at': time.strftime('%Y-%m-%d')})
        HIST.parent.mkdir(parents=True, exist_ok=True); json.dump(h, open(HIST, 'w'), indent=1)
        print(f'Recorded {a[3]}: {s["name"]} in {l["name"]}.')
    else: sys.exit(__doc__)
