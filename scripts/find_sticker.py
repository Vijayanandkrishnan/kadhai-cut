#!/usr/bin/env python3
"""Find a whole-subject sticker for a word: search the free photo libraries, cut out every candidate with macOS Vision,
throw away half subjects, rank the rest and draw a numbered sheet to pick from.

    find_sticker.py "elephant" OUTDIR [--n 8] [--sources pexels,unsplash,wikimedia,pixabay] [--orientation landscape]
    find_sticker.py --icon "mdi:clock" OUTDIR        # a plain icon from Iconify (SVG, no key)

Keys come from ~/.config/kadhai-cut/keys.env (PEXELS_KEY, PIXABAY_KEY, UNSPLASH_ACCESS_KEY); a missing key skips that
library. Pixabay is off by default: its picture server refuses downloads from scripts (HTTP 429) at times.
OUTDIR gets: raw/ (downloads), cut/ (transparent PNGs), sheet.jpg, candidates.json (ranked, with the source
page, author and licence for the credits ledger). Pick one: candidates.json[i]['cut'].
Rules: the subject must not touch the photo's edge (no half bodies), must fill at least 5% of the photo, and a busy
background counts against it (trees or people in front of the subject break the cut-out).
"""
import argparse, json, os, ssl, subprocess, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import cv2

HERE = Path(__file__).resolve().parent
UA = {'User-Agent': 'kadhai-cut/1.0 (video editing tool)'}
try:                     # python.org Python has no certificates of its own: use certifi's, so HTTPS works on a fresh Mac
    import certifi
    _ctx = ssl.create_default_context(cafile=certifi.where())
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ctx)))
except ImportError: pass


def keys():
    f = Path.home() / '.config/kadhai-cut/keys.env'; out = {}
    if f.exists():
        for line in f.read_text().splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                k, v = line.split('=', 1); out[k.strip()] = v.strip().strip('"\'')
    return {**out, **{k: v for k, v in os.environ.items() if k.endswith('_KEY')}}


def get(url, headers=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=20))


def pexels(q, n, k, o):
    if not k.get('PEXELS_KEY'): return []
    d = get(f'https://api.pexels.com/v1/search?query={urllib.parse.quote(q)}&per_page={n}' + (f'&orientation={o}' if o else ''), {'Authorization': k['PEXELS_KEY']})
    return [{'src': 'pexels', 'url': p['src']['large2x'], 'page': p['url'], 'author': p['photographer'], 'licence': 'Pexels licence (free, no credit needed)'} for p in d['photos']]


def pixabay(q, n, k, o):
    if not k.get('PIXABAY_KEY'): return []
    d = get(f'https://pixabay.com/api/?key={k["PIXABAY_KEY"]}&q={urllib.parse.quote(q)}&image_type=photo&per_page={max(3, n)}&safesearch=true' + (f'&orientation={"horizontal" if o == "landscape" else "vertical"}' if o in ('landscape', 'portrait') else ''))
    return [{'src': 'pixabay', 'url': h['largeImageURL'], 'page': h['pageURL'], 'author': h['user'], 'licence': 'Pixabay content licence (free, no credit needed)'} for h in d['hits']]


def unsplash(q, n, k, o):
    if not k.get('UNSPLASH_ACCESS_KEY'): return []
    d = get(f'https://api.unsplash.com/search/photos?query={urllib.parse.quote(q)}&per_page={n}&content_filter=high' + (f'&orientation={"squarish" if o == "square" else o}' if o else ''), {'Authorization': f'Client-ID {k["UNSPLASH_ACCESS_KEY"]}'})
    return [{'src': 'unsplash', 'url': r['urls']['regular'], 'page': r['links']['html'], 'author': r['user']['name'], 'track': r['links']['download_location'],
             'licence': 'Unsplash licence (free; credit the photographer where possible)'} for r in d['results']]


def wikimedia(q, n, k, o):
    d = get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'{q} filetype:bitmap', 'gsrnamespace': 6,
            'gsrlimit': n, 'prop': 'imageinfo', 'iiprop': 'url|extmetadata', 'iiurlwidth': 1600}))
    out = []
    for p in (d.get('query') or {}).get('pages', {}).values():
        ii = p['imageinfo'][0]; md = ii.get('extmetadata', {})
        lic = md.get('LicenseShortName', {}).get('value', 'see page')
        if not any(s in lic for s in ('CC0', 'Public domain', 'CC BY')): continue        # skip unclear and non-commercial
        out.append({'src': 'wikimedia', 'url': ii.get('thumburl') or ii['url'], 'page': ii['descriptionurl'],
                    'author': (md.get('Artist', {}).get('value', '') or '')[:120], 'licence': f'{lic} (Wikimedia Commons; credit required for CC BY)'})
    return out


SOURCES = {'pexels': pexels, 'pixabay': pixabay, 'unsplash': unsplash, 'wikimedia': wikimedia}


def clutter(img, alpha):
    """Edge density of the background in a band around the subject: forests, crowds and fences score high."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); e = cv2.Canny(g, 80, 180) > 0
    m = alpha > 128; k = max(5, img.shape[1] // 25)
    band = cv2.dilate(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool) & ~m
    return float(e[band].mean()) if band.any() else 0.0


def process(i, c, out):
    raw, cut = out / 'raw' / f'{i:02d}.jpg', out / 'cut' / f'{i:02d}.png'
    try:
        raw.write_bytes(urllib.request.urlopen(urllib.request.Request(c['url'], headers=UA), timeout=30).read())
        if c.get('track'): urllib.request.urlopen(urllib.request.Request(c['track'] + '&client_id=' + KEYS.get('UNSPLASH_ACCESS_KEY', ''), headers=UA), timeout=10).read()
    except Exception as e:
        return {**c, 'ok': False, 'reason': f'download failed: {e.__class__.__name__}'}
    r = subprocess.run([str(HERE / 'cutout'), str(raw), str(cut)], capture_output=True, text=True)
    try: info = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: info = {'ok': False, 'reason': 'cut-out failed'}
    c = {**c, **info, 'raw': str(raw)}
    if not info.get('ok'): return c
    c['cut'] = str(cut)
    # where the cut-out sits in the photo, to measure the background around it
    img = cv2.imread(str(raw)); a = cv2.imread(str(cut), cv2.IMREAD_UNCHANGED)[..., 3]
    full = np.zeros(img.shape[:2], np.uint8)
    res = cv2.matchTemplate(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.cvtColor(cv2.imread(str(cut))[..., :3], cv2.COLOR_BGR2GRAY), cv2.TM_SQDIFF, mask=(a > 128).astype(np.uint8)) if a.shape[0] <= img.shape[0] and a.shape[1] <= img.shape[1] else None
    if res is not None:
        y, x = np.unravel_index(np.argmin(res), res.shape); full[y:y + a.shape[0], x:x + a.shape[1]] = a
        c['clutter'] = round(clutter(img, full), 3)
    else: c['clutter'] = .2
    big = max(info['w'], info['h'])
    if big < 500: c.pop('cut'); return {**c, 'ok': False, 'reason': f'subject only {big}px: too small, would look blurry'}
    c['score'] = round(min(big / 1000, 1) - 3 * c['clutter'] - .15 * info.get('others', 0), 3)
    return c


def sheet(cands, path):
    cells = []
    for i, c in enumerate(cands):
        p = cv2.imread(c['raw']) if c.get('raw') and Path(c['raw']).exists() else np.zeros((200, 300, 3), np.uint8)
        k = min(300 / p.shape[1], 200 / p.shape[0]); p = cv2.resize(p, (int(p.shape[1] * k), int(p.shape[0] * k)))
        p = cv2.copyMakeBorder(p, (200 - p.shape[0]) // 2, 200 - p.shape[0] - (200 - p.shape[0]) // 2, (300 - p.shape[1]) // 2, 300 - p.shape[1] - (300 - p.shape[1]) // 2, cv2.BORDER_CONSTANT)
        bg = np.full((200, 300, 3), (200, 222, 232), np.uint8)
        if c.get('cut'):
            s = cv2.imread(c['cut'], cv2.IMREAD_UNCHANGED); k = min(280 / s.shape[1], 180 / s.shape[0]); s = cv2.resize(s, (max(1, int(s.shape[1] * k)), max(1, int(s.shape[0] * k))))
            y, x = (200 - s.shape[0]) // 2, (300 - s.shape[1]) // 2; al = s[..., 3:] / 255
            bg[y:y + s.shape[0], x:x + s.shape[1]] = (bg[y:y + s.shape[0], x:x + s.shape[1]] * (1 - al) + s[..., :3] * al).astype(np.uint8)
            label = f'#{i} {c["src"]} score {c["score"]:+.2f}'
        else:
            bg[:] = (40, 40, 190); label = f'#{i} {c["src"]} REJECTED'
            for j, part in enumerate([(c.get('reason') or '')[k:k + 36] for k in range(0, 72, 36)]): cv2.putText(bg, part, (8, 100 + 22 * j), 0, .45, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.rectangle(bg, (0, 0), (300, 26), (0, 0, 0), -1); cv2.putText(bg, label, (6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
        cells.append(np.vstack([p, bg]))
    while len(cells) % 4: cells.append(np.zeros_like(cells[0]))
    cv2.imwrite(str(path), np.vstack([np.hstack(cells[r:r + 4]) for r in range(0, len(cells), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 85])


def svg_to_png(svg, png, size=512):
    """The video renderer does not draw SVG files: draw the icon to a transparent PNG with headless Chrome."""
    import os, subprocess
    chrome = next((c for c in ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium'] if os.path.exists(c)), None)
    if not chrome: return False
    page = svg.with_suffix('.html')
    page.write_text(f"<html><body style='margin:0;background:transparent'><img src='{svg.name}' style='width:{size}px;height:{size}px;display:block'></body></html>")
    subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--default-background-color=00000000', f'--window-size={size},{size}',
                    f'--screenshot={png.resolve()}', f'file://{page.resolve()}'], capture_output=True)
    page.unlink(missing_ok=True)
    return png.exists()


def icon(name, out):
    """An Iconify icon (e.g. mdi:clock for a white line icon, fluent-emoji-flat:chart-increasing for a colour emoji) as SVG and PNG."""
    pre, nm = name.split(':', 1)
    colour = '' if 'emoji' in pre or pre in ('noto', 'twemoji', 'openmoji', 'logos', 'flat-color-icons') else '&color=%23ffffff'
    svg = urllib.request.urlopen(urllib.request.Request(f'https://api.iconify.design/{pre}/{nm}.svg?height=512{colour}', headers=UA), timeout=20).read()
    sp = out / f'{pre}-{nm}.svg'; sp.write_bytes(svg); png = sp.with_suffix('.png')
    made = svg_to_png(sp, png)
    meta = get(f'https://api.iconify.design/collection?prefix={pre}&info=1').get('info', {})
    led = out / 'candidates.json'; rows = json.load(open(led)) if led.exists() else []
    rows = [r for r in rows if r.get('page') != f'https://icon-sets.iconify.design/{pre}/{nm}/'] + [{'src': 'iconify', 'cut': str(png if made else sp),
            'page': f'https://icon-sets.iconify.design/{pre}/{nm}/', 'author': meta.get('author', {}).get('name', ''), 'licence': meta.get('license', {}).get('title', 'see page')}]
    json.dump(rows, open(led, 'w'), indent=1)
    print(png if made else f'{sp} (no Chrome: convert to PNG before use; the renderer skips SVG)', '·', meta.get('license', {}).get('title', ''))


KEYS = keys()
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('query', nargs='?'); ap.add_argument('out', nargs='?'); ap.add_argument('--n', type=int, default=6)
    ap.add_argument('--sources', default='pexels,unsplash,wikimedia'); ap.add_argument('--orientation', default=''); ap.add_argument('--icon')
    a = ap.parse_args()
    if a.out is None: a.query, a.out = None, a.query
    if not a.out or not (a.query or a.icon): ap.error('give a word to search for (or --icon) and an output folder')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.icon: icon(a.icon, out); sys.exit()
    if not (HERE / 'cutout').exists(): sys.exit(f'Build the cut-out tool first: swiftc -O {HERE}/cutout.swift -o {HERE}/cutout')
    (out / 'raw').mkdir(exist_ok=True); (out / 'cut').mkdir(exist_ok=True)
    found = []
    for s in a.sources.split(','):
        try: found += SOURCES[s.strip()](a.query, a.n, KEYS, a.orientation)
        except Exception as e: print(f'{s}: skipped ({e.__class__.__name__})', file=sys.stderr)
    with ThreadPoolExecutor(6) as ex: cands = list(ex.map(lambda ic: process(ic[0], ic[1], out), enumerate(found)))
    if sum(bool(c.get('ok')) for c in cands) < 2:          # close-ups and flat-lays: look for whole, isolated shots too
        more, q2 = [], f'{a.query} isolated'
        for s in a.sources.split(','):
            try: more += SOURCES[s.strip()](q2, a.n, KEYS, a.orientation)
            except Exception: pass
        seen = {c['url'] for c in found}; more = [c for c in more if c['url'] not in seen]
        with ThreadPoolExecutor(6) as ex: cands += list(ex.map(lambda ic: process(len(found) + ic[0], ic[1], out), enumerate(more)))
        found += more
    if not found: sys.exit('No photos found (no keys in ~/.config/kadhai-cut/keys.env, or no internet).')
    cands.sort(key=lambda c: (not c.get('ok'), -c.get('score', -9)))
    for c in cands: c.pop('track', None)
    json.dump(cands, open(out / 'candidates.json', 'w'), indent=1, ensure_ascii=False)
    sheet(cands, out / 'sheet.jpg')
    good = [c for c in cands if c.get('ok')]
    print(f'{len(found)} photos, {len(good)} whole subjects. Sheet: {out / "sheet.jpg"}')
    for i, c in enumerate(cands[:len(good)]): print(f'  #{i} {c["src"]:9} score {c["score"]:+.2f} size {max(c["w"], c["h"])}px clutter {c["clutter"]:.2f}  {c["page"]}')
