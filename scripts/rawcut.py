#!/usr/bin/env python3
"""Clean raw cut: remove long pauses, false starts, repeats and fillers, with the user approving every cut first.

    rawcut.py analyse take.mp4 OUTDIR [--words words.json] [--pause 0.45] [--keep 0.15]
    rawcut.py review  OUTDIR [--port 8765]      # opens a page: play with cuts, hear each cut, toggle, add your own, Save
    rawcut.py render  OUTDIR                    # writes OUTDIR/rawcut.mp4, edl.json and (with --words) words-rawcut.json

Pauses come from the sound itself, so they work in any language. False starts and repeats are found by comparing how
neighbouring phrases sound (MFCC + DTW), plus repeated or filler words when a word list is given. Pauses are cut by
default; repeats and fillers are suggestions the user confirms. Nothing is rendered until `render`.
Needs ffmpeg and numpy. Words JSON: a list of {"word","start","end"} (or {"words": [...]}), times in seconds.
"""
import argparse, json, math, subprocess, sys, re, os, http.server, threading, webbrowser, urllib.parse
from pathlib import Path
import numpy as np

RATE, HOP, WIN = 16000, 160, 400            # 10 ms hop, 25 ms window
FILLERS = {'um', 'umm', 'uh', 'uhh', 'ah', 'aah', 'er', 'erm', 'hmm', 'mm', 'mmm', 'eh', 'aa', 'ம்', 'ம்ம்', 'அ', 'ஆ', 'ஹ்ம்'}


def load_audio(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').astype(np.float64)


def frames(x):
    n = 1 + max(0, (len(x) - WIN) // HOP)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    return x[idx] * np.hanning(WIN)[None, :]


def mel_filters(nfft=512, n=26, lo=60, hi=7600):
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    imel = lambda m: 700 * (10 ** (m / 2595) - 1)
    pts = imel(np.linspace(mel(lo), mel(hi), n + 2))
    bins = np.floor((nfft + 1) * pts / RATE).astype(int)
    fb = np.zeros((n, nfft // 2 + 1))
    for i in range(1, n + 1):
        a, b, c = bins[i - 1], bins[i], bins[i + 1]
        fb[i - 1, a:b] = (np.arange(a, b) - a) / max(1, b - a)
        fb[i - 1, b:c] = (c - np.arange(b, c)) / max(1, c - b)
    return fb


def features(x):
    f = frames(x)
    db = 10 * np.log10((f ** 2).mean(1) + 1e-10)
    spec = np.abs(np.fft.rfft(f, 512)) ** 2
    logmel = np.log(spec @ mel_filters().T + 1e-8)
    k = np.arange(26)
    dct = np.cos(np.pi / 26 * (k[None, :] + .5) * np.arange(1, 14)[:, None])   # MFCC 1-13 (drop the loudness term)
    return db, logmel @ dct.T


def speech_runs(db, min_gap=.15, min_run=.08):
    floor, loud = np.percentile(db, 10), np.percentile(db, 95)
    on = db > floor + .35 * (loud - floor)
    runs, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            runs.append([i, j]); i = j
        else: i += 1
    merged = []
    for r in runs:
        if merged and (r[0] - merged[-1][1]) * HOP / RATE < min_gap: merged[-1][1] = r[1]
        else: merged.append(r)
    return [(a * HOP / RATE, b * HOP / RATE) for a, b in merged if (b - a) * HOP / RATE >= min_run]


def dtw_cost(a, b):
    """Mean frame distance of the best alignment of all of `a` against a prefix of `b` (open end)."""
    d = np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1))
    n, m = d.shape
    acc = np.full((n + 1, m + 1), np.inf); acc[0, 0] = 0
    for i in range(1, n + 1):
        row = d[i - 1]
        for j in range(1, m + 1):
            acc[i, j] = row[j - 1] + min(acc[i - 1, j], acc[i, j - 1], acc[i - 1, j - 1])
    steps = np.arange(1, m + 1) + n
    return float((acc[n, 1:] / steps).min())


def norm_word(w): return re.sub(r'[^\w\u0B80-\u0BFF]+', '', w.lower())


def load_words(path):
    if not path: return []
    d = json.load(open(path))
    d = d.get('words', d) if isinstance(d, dict) else d
    return [{'word': w.get('word') or w.get('text', ''), 'start': float(w['start']), 'end': float(w['end'])} for w in d]


def analyse(a):
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    x = load_audio(a.take); dur = len(x) / RATE
    db, mf = features(x)
    mf = mf - mf.mean(0)
    runs = speech_runs(db)
    if not runs: sys.exit('No speech found.')
    cuts = []
    def add(s, e, kind, reason, conf, default):
        if e - s >= .06: cuts.append({'start': round(s, 3), 'end': round(e, 3), 'kind': kind, 'reason': reason, 'confidence': conf, 'default': default})
    add(0, max(0, runs[0][0] - .25), 'trim', 'before the first word', 'high', True)
    add(min(dur, runs[-1][1] + .45), dur, 'trim', 'after the last word', 'high', True)
    for (s0, e0), (s1, e1) in zip(runs, runs[1:]):
        gap = s1 - e0
        if gap >= a.pause: add(e0 + a.keep, s1 - a.keep, 'pause', f'pause of {gap:.1f} s', 'high', True)
    # false starts: phrase A sounds like the start of the next phrase B
    fr = lambda t: int(t * RATE / HOP)
    chunks = [(s, e) for s, e in runs]
    unrelated = []
    for i in range(0, len(chunks) - 4, 3):
        A, B = chunks[i], chunks[i + 4]
        if A[1] - A[0] < 2.5: unrelated.append(dtw_cost(mf[fr(A[0]):fr(A[1])][::2], mf[fr(B[0]):fr(B[1])][::2][:int(1.4 * (fr(A[1]) - fr(A[0])) / 2) + 2]))
    base = float(np.median(unrelated)) if unrelated else None
    for (s0, e0), (s1, e1) in zip(chunks, chunks[1:]):
        if base is None or e0 - s0 > 2.5 or s1 - e0 > 1.5 or e1 - s1 < (e0 - s0) * .8: continue
        A = mf[fr(s0):fr(e0)][::2]; B = mf[fr(s1):fr(e1)][::2][:int(len(A) * 1.4) + 2]
        if len(A) < 4: continue
        score = dtw_cost(A, B) / base
        if score < a.similar:
            add(s0 - .02, s1 - .03, 'restart', f'sounds like the start of the next phrase ({score:.2f})', 'medium' if score < .45 else 'low', score < .45)
    # word-based hints
    words = load_words(a.words)
    for w0, w1 in zip(words, words[1:]):
        n0, n1 = norm_word(w0['word']), norm_word(w1['word'])
        if n0 and n0 == n1 and w1['start'] - w0['end'] < .6:
            add(w0['start'] - .02, w1['start'] - .02, 'repeat', f'"{w0["word"].strip()}" said twice', 'medium', False)
        elif n0 and len(n0) >= 2 and n1.startswith(n0) and n0 != n1 and w0['end'] - w0['start'] < .5:
            add(w0['start'] - .02, w1['start'] - .02, 'stammer', f'"{w0["word"].strip()}" then "{w1["word"].strip()}"', 'low', False)
    for w in words:
        if norm_word(w['word']) in FILLERS: add(w['start'] - .02, w['end'] + .02, 'filler', f'filler "{w["word"].strip()}"', 'medium', False)
    cuts.sort(key=lambda c: c['start'])
    for i, c in enumerate(cuts, 1): c['id'] = i
    kept = dur - sum(c['end'] - c['start'] for c in merge([c for c in cuts if c['default']]))
    report = {'source': str(Path(a.take).resolve()), 'duration': round(dur, 3), 'speechRuns': len(runs), 'words': a.words and str(Path(a.words).resolve()),
              'settings': {'pause': a.pause, 'keep': a.keep, 'similar': a.similar}, 'cuts': cuts}
    json.dump(report, open(out / 'analysis.json', 'w'), indent=1, ensure_ascii=False)
    if not (out / 'decisions.json').exists(): json.dump({'off': [], 'on': [], 'extra': []}, open(out / 'decisions.json', 'w'))
    kinds = {}
    for c in cuts: kinds[c['kind']] = kinds.get(c['kind'], 0) + 1
    print(f'{len(cuts)} suggested cuts ({", ".join(f"{v} {k}" for k, v in kinds.items())}); default cuts take {dur:.1f} s to {kept:.1f} s.')
    print(f'Review: {sys.argv[0]} review {out}')


def merge(cuts):
    out = []
    for c in sorted(cuts, key=lambda c: c['start']):
        if out and c['start'] <= out[-1]['end'] + .02: out[-1]['end'] = max(out[-1]['end'], c['end'])
        else: out.append({'start': c['start'], 'end': c['end']})
    return out


def chosen(out):
    rep = json.load(open(out / 'analysis.json')); dec = json.load(open(out / 'decisions.json'))
    sel = [c for c in rep['cuts'] if (c['default'] and c['id'] not in dec['off']) or c['id'] in dec['on']]
    sel += [{'start': e[0], 'end': e[1]} for e in dec.get('extra', [])]
    return rep, merge(sel)


def render(a):
    out = Path(a.outdir); rep, cuts = chosen(out); dur = rep['duration']
    keep, t = [], 0.0
    for c in cuts:
        if c['start'] > t + .04: keep.append((t, c['start']))
        t = max(t, c['end'])
    if dur > t + .04: keep.append((t, dur))
    # Cut by whole frame and whole sample numbers, so every picture piece and sound piece are exactly the same length:
    # rounded seconds drop or add a frame now and then, and the lips drift.
    probe = lambda sel, key: subprocess.run(['ffprobe', '-v', 'error', '-select_streams', sel, '-show_entries', f'stream={key}', '-of', 'default=nw=1:nk=1', rep['source']],
                                            capture_output=True, text=True).stdout.split()[0]
    num, den = map(int, probe('v:0', 'r_frame_rate').split('/')); fps = num / den
    if abs(fps - round(fps)) > 1e-6: sys.exit(f'Frame rate {num}/{den} is not whole; convert the take to 30 fps first.')
    fps = round(fps); rate = int(probe('a:0', 'sample_rate')); nframes = int(float(probe('v:0', 'duration')) * fps + 1e-6)
    if rate % fps: sys.exit(f'Audio rate {rate} does not divide into {fps} fps frames.')
    spf = rate // fps
    keep = [(round(s * fps), min(round(e * fps), nframes)) for s, e in keep]
    keep = [(a, b) for a, b in keep if b - a >= 2]
    parts, fade = [], .008
    for i, (a, b) in enumerate(keep):
        parts.append(f'[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}];'
                     f'[0:a]atrim=start_sample={a * spf}:end_sample={b * spf},asetpts=PTS-STARTPTS,afade=t=in:d={fade},afade=t=out:st={max(0, (b - a) / fps - fade):.5f}:d={fade}[a{i}];')
    keep = [(a / fps, b / fps) for a, b in keep]
    graph = ''.join(parts) + ''.join(f'[v{i}][a{i}]' for i in range(len(keep))) + f'concat=n={len(keep)}:v=1:a=1[v][a]'
    dst = out / 'rawcut.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', rep['source'], '-filter_complex', graph, '-map', '[v]', '-map', '[a]', '-r', '30',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
                    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', str(dst)], check=True)
    edl, o = [], 0.0
    for s, e in keep: edl.append({'source': [round(s, 3), round(e, 3)], 'output': [round(o, 3), round(o + e - s, 3)]}); o += e - s
    json.dump({'source': rep['source'], 'output': str(dst), 'keep': edl}, open(out / 'edl.json', 'w'), indent=1)
    words = load_words(rep.get('words'))
    if words:
        moved = []
        for w in words:
            for k in edl:
                if k['source'][0] - .01 <= w['start'] < k['source'][1]:
                    d = k['output'][0] - k['source'][0]
                    moved.append({**w, 'start': round(w['start'] + d, 3), 'end': round(min(w['end'], k['source'][1]) + d, 3)}); break
        json.dump(moved, open(out / 'words-rawcut.json', 'w'), indent=1, ensure_ascii=False)
    print(f'Raw cut: {dst} ({o:.1f} s from {dur:.1f} s, {len(cuts)} cuts, {len(keep)} pieces). Map: {out / "edl.json"}')


PAGE = r'''<!doctype html><meta charset=utf-8><title>Raw cut review</title>
<style>body{font:15px system-ui;margin:0;background:#16110f;color:#efede8;display:flex;height:100vh}#l{flex:0 0 420px;padding:16px;overflow:auto;border-right:1px solid #333}
#r{flex:1;display:flex;flex-direction:column;align-items:center;padding:16px;gap:10px}video{height:70vh;background:#000;border-radius:8px}
.c{display:flex;gap:8px;align-items:center;padding:7px 8px;border-radius:7px;margin:3px 0;background:#231c19}.c.on{outline:2px solid #e3262e}.c small{opacity:.6}
.k{font-size:11px;padding:1px 6px;border-radius:9px;background:#444}.pause{background:#3a5}.restart,.stammer{background:#c80}.repeat,.filler{background:#a5c}.trim{background:#567}.extra{background:#e3262e}
button{background:#e3262e;color:#fff;border:0;border-radius:6px;padding:7px 12px;font-weight:600;cursor:pointer}button.g{background:#444}#bar{position:relative;width:70vh;height:16px;background:#333;border-radius:4px;cursor:pointer}
#bar div{position:absolute;top:0;height:16px;background:#e3262e;opacity:.8}#bar i{position:absolute;top:-3px;width:2px;height:22px;background:#fff}#s{opacity:.8}</style>
<div id=l><h3 style=margin-top:0>Raw cut review</h3><p id=s></p><div id=list></div></div>
<div id=r><video id=v src="/video" preload=auto></video><div id=bar></div>
<div><button onclick="playCut()">&#9654; Play with cuts</button> <button class=g onclick="v.pause()">Pause</button>
<button class=g onclick="mark()">Mark in / out (M)</button> <button onclick="save()">Save choices</button></div>
<small>Space play with cuts. M marks your own cut: once at the start, once at the end. Click a row to hear that cut.</small></div>
<script>
let A,D,skip=true,inMark=null,stopAt=null;const v=document.getElementById('v');
fetch('/data').then(r=>r.json()).then(d=>{A=d.analysis;D=d.decisions;draw()});
const on=c=>c.extra||((c.default&&!D.off.includes(c.id))||D.on.includes(c.id));
function all(){return A.cuts.concat(D.extra.map((e,i)=>({id:'x'+i,start:e[0],end:e[1],kind:'extra',reason:'your cut',extra:true})))}
function draw(){const L=document.getElementById('list');L.innerHTML='';let gone=0;
 for(const c of all()){const r=document.createElement('div');r.className='c'+(on(c)?' on':'');if(on(c))gone+=c.end-c.start;
  r.innerHTML=`<input type=checkbox ${on(c)?'checked':''}><span class="k ${c.kind}">${c.kind}</span><span>${c.start.toFixed(2)}&ndash;${c.end.toFixed(2)} s<br><small>${c.reason}${c.confidence?' &middot; '+c.confidence:''}</small></span>`;
  r.querySelector('input').onclick=e=>{e.stopPropagation();toggle(c)};r.onclick=()=>hear(c);L.appendChild(r)}
 document.getElementById('s').textContent=`${A.duration.toFixed(1)} s now ${(A.duration-gone).toFixed(1)} s after the ticked cuts. Red rows are cut.`;
 const b=document.getElementById('bar');b.innerHTML='<i id=ph></i>';for(const c of all())if(on(c)){const d=document.createElement('div');d.style.left=c.start/A.duration*100+'%';d.style.width=Math.max(.3,(c.end-c.start)/A.duration*100)+'%';b.appendChild(d)}}
function toggle(c){if(c.extra){D.extra.splice(+c.id.slice(1),1)}else if(c.default){D.off.includes(c.id)?D.off=D.off.filter(i=>i!=c.id):D.off.push(c.id)}else{D.on.includes(c.id)?D.on=D.on.filter(i=>i!=c.id):D.on.push(c.id)}draw()}
function hear(c){skip=false;stopAt=c.end+1.2;v.currentTime=Math.max(0,c.start-1.5);v.play()}
function playCut(){skip=true;stopAt=null;v.play()}
v.ontimeupdate=()=>{document.getElementById('ph')&&(document.getElementById('ph').style.left=v.currentTime/A.duration*100+'%');
 if(stopAt&&v.currentTime>=stopAt){v.pause();stopAt=null}
 if(skip)for(const c of all())if(on(c)&&v.currentTime>=c.start&&v.currentTime<c.end-.03){v.currentTime=c.end;break}};
document.getElementById('bar').onclick=e=>{const r=e.currentTarget.getBoundingClientRect();v.currentTime=(e.clientX-r.left)/r.width*A.duration};
function mark(){if(inMark===null){inMark=v.currentTime}else{const a=Math.min(inMark,v.currentTime),b=Math.max(inMark,v.currentTime);if(b-a>.05)D.extra.push([+a.toFixed(3),+b.toFixed(3)]);inMark=null;draw()}}
document.onkeydown=e=>{if(e.key==' '){e.preventDefault();v.paused?playCut():v.pause()}if(e.key=='m'||e.key=='M')mark()};
function save(){fetch('/save',{method:'POST',body:JSON.stringify(D)}).then(r=>r.text()).then(t=>alert(t))}
</script>'''


def review(a):
    out = Path(a.outdir).resolve(); rep = json.load(open(out / 'analysis.json')); src = rep['source']; size = os.path.getsize(src)

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x): pass
        def send(self, code, body, ctype):
            self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if self.path == '/': return self.send(200, PAGE.encode(), 'text/html; charset=utf-8')
            if self.path == '/data': return self.send(200, json.dumps({'analysis': json.load(open(out / 'analysis.json')), 'decisions': json.load(open(out / 'decisions.json'))}).encode(), 'application/json')
            if self.path == '/video':
                rng = re.match(r'bytes=(\d*)-(\d*)', self.headers.get('Range', '')); s, e = 0, size - 1
                if rng: s = int(rng.group(1) or 0); e = int(rng.group(2)) if rng.group(2) else min(size - 1, s + 8 * 2 ** 20)
                with open(src, 'rb') as f: f.seek(s); body = f.read(e - s + 1)
                self.send_response(206 if rng else 200); self.send_header('Content-Type', 'video/mp4'); self.send_header('Accept-Ranges', 'bytes')
                if rng: self.send_header('Content-Range', f'bytes {s}-{e}/{size}')
                self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body); return
            self.send(404, b'not found', 'text/plain')
        def do_POST(self):
            if self.path != '/save': return self.send(404, b'', 'text/plain')
            d = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            clean = {'off': [int(i) for i in d.get('off', [])], 'on': [int(i) for i in d.get('on', [])], 'extra': [[float(x), float(y)] for x, y in d.get('extra', [])]}
            json.dump(clean, open(out / 'decisions.json', 'w'))
            self.send(200, b'Saved. Tell Claude "raw cut approved" to make it.', 'text/plain')

    srv = http.server.ThreadingHTTPServer(('127.0.0.1', a.port), H)
    print(f'Review page: http://127.0.0.1:{a.port}/  (Ctrl+C to stop)'); sys.stdout.flush()
    srv.serve_forever()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('analyse'); q.add_argument('take'); q.add_argument('outdir'); q.add_argument('--words'); q.add_argument('--pause', type=float, default=.45)
    q.add_argument('--keep', type=float, default=.15, help='seconds of pause kept on each side of a cut'); q.add_argument('--similar', type=float, default=.6)
    q = sub.add_parser('review'); q.add_argument('outdir'); q.add_argument('--port', type=int, default=8765)
    q = sub.add_parser('render'); q.add_argument('outdir')
    a = p.parse_args(); {'analyse': analyse, 'review': review, 'render': render}[a.cmd](a)
