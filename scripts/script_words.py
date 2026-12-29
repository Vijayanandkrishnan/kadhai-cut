#!/usr/bin/env python3
"""Turn a timed script (the lines as actually said, Tanglish for Tamil) into caption words.

    script_words.py script.md words.json [--project NAME]

script.md holds a table, one line per row:  | 0.00 – 1.66 | Business-la naan neraya thappu senjirukken. |
(a dash, en dash or "-" between the times; a "(?)" marker is dropped). Each line's time is shared out over its words by
their length, so captions follow speech closely enough for one-word or two-word captions. Fix a line's times by ear if
a caption runs early or late. With --project the words are saved to that ContentSkills project too.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

ROW = re.compile(r'^\|\s*([\d.]+)\s*[–\-—to]+\s*([\d.]+)\s*\|\s*(.+?)\s*\|\s*$')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('out'); ap.add_argument('--project')
    a = ap.parse_args()
    lines = []
    for raw in Path(a.script).read_text().splitlines():
        m = ROW.match(raw.strip())
        if m and not m.group(3).startswith('('): lines.append((float(m.group(1)), float(m.group(2)), m.group(3).replace('(?)', '').strip()))
    if not lines: sys.exit('No timed rows found. Rows look like: | 0.00 – 1.66 | the line as said |')
    words = []
    for s, e, text in lines:
        toks = text.split(); weight = [max(2, len(re.sub(r'[^\w]', '', t))) ** .8 for t in toks]; total = sum(weight); t = s
        for tok, w in zip(toks, weight):
            d = (e - s) * w / total; words.append({'text': tok, 'start': round(t, 3), 'end': round(t + d - .01, 3)}); t += d
    json.dump({'words': words}, open(a.out, 'w'), ensure_ascii=False, indent=0)
    print(f'{len(words)} words from {len(lines)} lines -> {a.out}')
    if a.project:
        r = subprocess.run(['node', str(Path(__file__).parent / 'cs.mjs'), 'contentskills_save_words', json.dumps({'name': a.project, 'words': words})], capture_output=True, text=True)
        print('saved to', a.project if r.returncode == 0 else f'(failed: {(r.stdout + r.stderr)[:300]})')
