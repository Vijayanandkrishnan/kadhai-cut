#!/usr/bin/env python3
"""Word timings and a readable transcript for any language (Tamil and Tanglish included), free.

    transcribe.py take.mp4 OUTDIR [--lang ta] [--chunk 3.5]

Uses Groq's free whisper-large-v3 (GROQ_KEY in ~/.config/kadhai-cut/keys.env; free key at console.groq.com).
Writes OUTDIR/words-asr.json ({"words": [{"word","start","end"}]}) from one whole-take pass, and OUTDIR/transcript.md:
the whole pass by sentence plus a second pass in short pieces. Long takes make the model skip stretches or repeat a line,
so the piece-by-piece pass is the one to trust for what was said. Neither is caption-ready for Tamil: read both, then
write the Tanglish script by ear (template: OUTDIR/script.md) and turn it into timed words with `kc words`.
Never use an English-only model on Tamil.
"""
import argparse, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request, uuid
from pathlib import Path

try:
    import certifi, ssl; CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = None


def groq(path, key, lang=None):
    """One request to Groq's speech-to-text with word and segment times (multipart form, no extra packages)."""
    b = uuid.uuid4().hex; parts = []
    fields = [('model', 'whisper-large-v3'), ('response_format', 'verbose_json'), ('timestamp_granularities[]', 'word'), ('timestamp_granularities[]', 'segment')]
    if lang: fields.append(('language', lang))
    for k, v in fields: parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode() + Path(path).read_bytes() + b'\r\n')
    parts.append(f'--{b}--\r\n'.encode())
    req = urllib.request.Request('https://api.groq.com/openai/v1/audio/transcriptions', data=b''.join(parts),
                                 headers={'Authorization': f'Bearer {key}', 'Content-Type': f'multipart/form-data; boundary={b}', 'User-Agent': 'kadhai-cut'})
    for n in range(6):
        try:
            with urllib.request.urlopen(req, timeout=120, context=CTX) as r: return json.load(r)
        except urllib.error.HTTPError as e:                # the free plan limits requests per minute: wait and go on
            if e.code != 429 or n == 5: raise
            time.sleep(min(float(e.headers.get('retry-after') or 5) + .5, 30))


def audio(src, out, ss=None, t=None):
    cmd = ['ffmpeg', '-v', 'error', '-y'] + (['-ss', str(ss), '-t', str(t)] if ss is not None else []) + ['-i', str(src), '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'libmp3lame', '-b:a', '64k', str(out)]
    subprocess.run(cmd, check=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('take'); ap.add_argument('outdir'); ap.add_argument('--lang', help='e.g. ta; leave out to let the model detect it')
    ap.add_argument('--chunk', type=float, default=3.5, help='seconds per piece in the second pass')
    a = ap.parse_args()
    key = os.environ.get('GROQ_KEY') or os.environ.get('GROQ_API_KEY')
    if not key: sys.exit('No GROQ_KEY. Get a free key at console.groq.com and add GROQ_KEY=... to ~/.config/kadhai-cut/keys.env.')
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True); tmp = Path(tempfile.mkdtemp())
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.take], capture_output=True, text=True).stdout)
    audio(a.take, tmp / 'all.mp3')
    whole = groq(tmp / 'all.mp3', key, a.lang)
    if not whole.get('words') and a.lang:               # some languages return nothing when forced; let it detect instead
        whole = groq(tmp / 'all.mp3', key)
    words = [{'word': w['word'], 'start': round(w['start'], 3), 'end': round(w['end'], 3)} for w in whole.get('words', [])]
    json.dump({'words': words, 'language': whole.get('language')}, open(out / 'words-asr.json', 'w'), ensure_ascii=False, indent=0)
    md = [f'# Transcript of {Path(a.take).name} ({dur:.1f} s, language {whole.get("language")})', '', '## Whole take (may skip or repeat on long takes)', '']
    md += [f'- {s["start"]:.1f}–{s["end"]:.1f}: {s["text"].strip()}' for s in whole.get('segments', [])]
    gaps = [(x['end'], y['start']) for x, y in zip(whole.get('segments', []), whole.get('segments', [])[1:]) if y['start'] - x['end'] > 1.5]
    if gaps: md += ['', 'Skipped by the whole pass: ' + ', '.join(f'{g0:.1f}–{g1:.1f} s' for g0, g1 in gaps)]
    md += ['', f'## Piece by piece ({a.chunk:g} s pieces, 0.3 s overlap; trust this one for what was said)', '']
    t = 0.0
    while t < dur - .2:
        n = min(a.chunk, dur - t); audio(a.take, tmp / 'p.mp3', t, n)
        try: txt = (groq(tmp / 'p.mp3', key, a.lang).get('text') or '').strip()
        except Exception as e: txt = f'(failed: {e})'
        md.append(f'- {t:.1f}–{t + n:.1f}: {txt}'); t += a.chunk - .3
    (out / 'transcript.md').write_text('\n'.join(md) + '\n')
    sp = out / 'script.md'
    if not sp.exists():
        rows = [f'| {s["start"]:.2f} – {s["end"]:.2f} | (write the line as said, in Tanglish) |' for s in whole.get('segments', [])]
        sp.write_text('# Script (correct every line by ear; mark unsure ones with (?))\n\n| Time | Line |\n|---|---|\n' + '\n'.join(rows) + '\n')
    print(f'{len(words)} words, language {whole.get("language")}. Read {out / "transcript.md"}, write {sp}, then: kc words {sp} words.json')
