#!/usr/bin/env python3
"""Everyday ContentSkills project steps in one place.

    project.py status  PROJECT                       # revision, approval, what to do next
    project.py preview PROJECT 0-12 [12-23.07 ...]   # draw sections (20 s or less each is fastest), one after another
    project.py get     PROJECT PATTERN [OUTDIR]      # download project files whose path contains PATTERN (e.g. sections/, qa.png)
    project.py make    PROJECT OUT.mp4               # make (needs the user's approval), download, tag bt709, faststart, print QA

Approval is the user's: never approve for them. If they say they approved but status still says not approved, they
pressed Approve on a page opened before the last save: ask them to reload the page and press it again.
"""
import json, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from quick_fix import cs, wait          # noqa: E402


def status(p):
    d = cs('contentskills_get_project', {'name': p})
    ok = 'approved' in str(d.get('next', '')) and 'not approved' not in str(d.get('next', ''))
    print(f'{p}: revision {d.get("revision")}, {"APPROVED" if ok else "not approved"}\n{d.get("next")}')
    return ok


def get(p, pattern, outdir='.'):
    Path(outdir).mkdir(parents=True, exist_ok=True); got = []
    for f in cs('contentskills_list_files', {'name': p}):
        if pattern in f.get('path', ''):
            dest = Path(outdir) / f['path'].replace('/', '_').replace('out_sections_', '')
            urllib.request.urlretrieve(f['url'], dest); got.append(dest); print(dest)
    if not got: print(f'nothing matches "{pattern}"')
    return got


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    cmd, p = a[0], a[1]
    if cmd == 'status': status(p)
    elif cmd == 'preview':
        for r in a[2:]:
            t = time.time(); j = wait(cs('contentskills_start_job', {'name': p, 'kind': 'preview', 'section': r, 'scale': 1}, busy_wait=True)['jobId'])
            print(f'{r}: {j["status"]} in {time.time() - t:.0f} s', (j.get('error') or '')[:200])
    elif cmd == 'get': get(p, a[2], a[3] if len(a) > 3 else '.')
    elif cmd == 'make':
        if len(a) < 3: sys.exit('make PROJECT OUT.mp4')
        if not status(p): sys.exit('Not approved yet: the user approves in ContentSkills (reload the page first).')
        t = time.time(); j = wait(cs('contentskills_start_job', {'name': p, 'kind': 'make'}, busy_wait=True)['jobId'])
        print(f'make {j["status"]} in {time.time() - t:.0f} s'); print((j.get('error') or '').strip()[:1500])
        tmp = get(p, 'out/cut.mp4', Path(a[2]).parent or '.')
        cut = [x for x in tmp if x.name == 'out_cut.mp4']
        if not cut: sys.exit('No out/cut.mp4 was written.')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(cut[0]), '-c', 'copy', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                        '-movflags', '+faststart', a[2]], check=True); cut[0].unlink()
        get(p, 'out/qa.png', Path(a[2]).parent or '.')
        print(f'Delivered {a[2]}. A captions-heard FAIL on Tamil or Tanglish is the English-model false alarm; check captions by eye.')
    else: sys.exit(__doc__)
