#!/usr/bin/env python3
"""Fix part of a reel without redrawing all of it. Compares your edited storyboard with the one saved in ContentSkills,
finds the seconds that changed, saves the edit and previews only those seconds (in pieces of 20 s or less, side by side).
The final make then reuses every unchanged half-second from the cache, so a fix costs the changed seconds, not the reel.

    quick_fix.py PROJECT storyboard.json [--plan plan.json] [--dry]     # --dry: only show what changed

Then approve in the ContentSkills app and make (about a minute for a 70 s reel).
A change to the whole look (theme, caption style, footage) affects every frame: it says so and previews in pieces.
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAD, PIECE = .25, 20.0


def cs(tool, args, busy_wait=False):
    while True:
        r = subprocess.run(['node', str(HERE / 'cs.mjs'), tool, json.dumps(args)], capture_output=True, text=True)
        if r.returncode and busy_wait and 'job_in_progress' in r.stdout + r.stderr: time.sleep(2); continue   # one job per project at a time
        if r.returncode: sys.exit(f'{tool} failed: {(r.stdout + r.stderr).strip()[:400]}')
        return json.loads(r.stdout)


def span(item, kind, nxt=None, dur=0):
    if 'start' in item: return item['start'], item.get('end', item['start'] + .5)
    if kind == 'effects': return item['at'], item['at'] + item.get('seconds', .5)
    if kind == 'layouts': return item['at'], (nxt or {}).get('at', dur)
    if 'at' in item: return item['at'], item['at'] + item.get('seconds', item.get('dur', .5))
    return 0, dur


def norm(x):
    """0 and 0.0 are the same time: compare numbers as numbers."""
    if isinstance(x, bool) or x is None or isinstance(x, str): return x
    if isinstance(x, (int, float)): return round(float(x), 4)
    if isinstance(x, list): return [norm(v) for v in x]
    return {k: norm(v) for k, v in x.items()}


def changes(old, new, words, dur):
    old, new = norm(old), norm(new)
    spans, why = [], []
    for k in sorted(set(old) | set(new)):
        a, b = old.get(k), new.get(k)
        if a == b or k in ('sections', 'title', 'plan'): continue
        if isinstance(a, list) or isinstance(b, list):
            a, b = a or [], b or []
            key = lambda x: json.dumps(x, sort_keys=True)
            ka, kb = {key(x) for x in a}, {key(x) for x in b}
            for lst, other in ((a, kb), (b, ka)):
                for i, x in enumerate(lst):
                    if key(x) not in other:
                        s, e = span(x, k, lst[i + 1] if i + 1 < len(lst) else None, dur)
                        spans.append((s, e)); why.append(f'{k}: {x.get("piece", x.get("name", x.get("to", "")))} {s:.2f}-{e:.2f}s')
        elif k == 'emphasis' and words:
            for w in set(a or {}) ^ set(b or {}) | {w for w in set(a or {}) & set(b or {}) if a[w] != b[w]}:
                if int(w) < len(words): spans.append((words[int(w)]['start'], words[int(w)]['end'])); why.append(f'caption emphasis word {w}')
        else:
            spans.append((0, dur)); why.append(f'{k} changed: affects the whole reel')
    spans = sorted((max(0, s - PAD), min(dur, e + PAD)) for s, e in spans)
    merged = []
    for s, e in spans:
        if merged and s <= merged[-1][1] + .5: merged[-1][1] = max(merged[-1][1], e)
        else: merged.append([s, e])
    pieces = []
    for s, e in merged:
        n = max(1, int((e - s) // PIECE + (1 if (e - s) % PIECE > 1e-6 else 0)))
        step = (e - s) / n
        pieces += [(round(s + i * step, 2), round(s + (i + 1) * step, 2)) for i in range(n)]
    return pieces, why


def wait(job):
    while True:
        j = cs('contentskills_get_job', {'jobId': job})
        if j.get('status') in ('succeeded', 'failed', 'cancelled', 'done', 'error'): return j
        time.sleep(2)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project'); ap.add_argument('storyboard'); ap.add_argument('--plan'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    live = cs('contentskills_get_project', {'name': a.project})
    old, new = live['storyboard'], json.load(open(a.storyboard))
    dur = (new.get('footage') or {}).get('duration') or max((o.get('end', 0) for o in new.get('overlays', [])), default=60)
    words = None
    try: words = json.load(open(Path(a.storyboard).with_name('words.json')))
    except Exception: pass
    if isinstance(words, dict): words = words.get('words')
    pieces, why = changes(old, new, words, dur)
    if not pieces: sys.exit('Nothing changed against the saved storyboard.')
    total = sum(e - s for s, e in pieces)
    print('Changed:\n  ' + '\n  '.join(dict.fromkeys(why)))
    print(f'Preview {len(pieces)} piece(s), {total:.1f} s of {dur:.1f} s: ' + ', '.join(f'{s}-{e}' for s, e in pieces))
    if a.dry: sys.exit()
    if json.dumps(norm(live['storyboard']), sort_keys=True) == json.dumps(norm(new), sort_keys=True): pass
    plan = json.load(open(a.plan)) if a.plan else live['plan']
    saved = cs('contentskills_save_storyboard', {'name': a.project, 'storyboard': new, 'plan': plan, 'expectedRevision': int(live['revision'])})
    if saved.get('problems'): sys.exit('Not saved:\n' + '\n'.join(saved['problems']))
    print(f'Saved revision {saved.get("revision")}.')
    t0 = time.time()
    for s, e in pieces:          # ContentSkills runs one job per project at a time; each piece uses all its browsers
        t = time.time(); r = wait(cs('contentskills_start_job', {'name': a.project, 'kind': 'preview', 'section': f'{s}-{e}', 'scale': 1}, busy_wait=True)['jobId'])
        print(f'  {s}-{e}s: {r.get("status")} in {time.time() - t:.0f} s' + (f' ({r.get("error")})' if r.get('error') else ''), flush=True)
    print(f'Previewed in {time.time() - t0:.0f} s. Approve in the app ({live.get("reviewUrl", "ContentSkills")}), then make: only these seconds are new.')
