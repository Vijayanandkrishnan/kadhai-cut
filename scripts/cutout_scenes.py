#!/usr/bin/env python3
"""Bake cut-out scenes into the footage: the whole person (never cropped) with a white sticker outline on beige paper.
  cutout_scenes.py in.mp4 out.mp4 4.04-10.0,27.74-32.91
Needs macOS (Apple Vision), opencv-python, numpy, ffmpeg and a 30 fps 1080x1920 clip. Build the matte tool once: swiftc -O scripts/person_matte.swift -o scripts/person_matte
The shoulder smoothing starts at y 1230; change it if the chin sits lower than about y 1400."""
import sys, subprocess, tempfile, pathlib, cv2, numpy as np
src, dst, spec = sys.argv[1:4]; FPS = 30; HERE = pathlib.Path(__file__).parent
DROP, LINE, PAPER = 30, 13, (208, 222, 232)      # px the person moves down (full width, so shoulders leave the frame naturally), outline px, beige (BGR)
ranges = [tuple(round(float(x) * FPS) for x in r.split('-')) for r in spec.split(',')]
h, w = 1920, 1080; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
glow = np.clip(1 - np.hypot((xx - 540) / 900, (yy - 760) / 1300), 0, 1)[..., None]
dots = ((np.hypot((xx % 30) - 15, (yy % 30) - 15) < 2.2).astype(np.float32) * .05)[..., None]
paper = np.clip((np.array(PAPER, np.float32) * (.93 + .1 * glow)) * (1 - dots), 0, 255)
M = np.float32([[1, 0, 0], [0, 1, DROP]])
ell = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
def steady(read, i):
    """The matte of frame i; below the jaw (shoulders barely move) it is joined over nearby frames and closed, so stripes leave no notches."""
    few = [x for x in (read(i + d) for d in (-2, -1, 0, 1, 2)) if x is not None]
    m = cv2.resize(np.median(np.stack(few), axis=0).astype(np.uint8), (w, h), interpolation=cv2.INTER_CUBIC)
    solid = cv2.dilate(cv2.morphologyEx((m > 127).astype(np.uint8), cv2.MORPH_OPEN, ell(22)), ell(7)); m = m * solid      # drops thin bits of curtain stuck to an ear
    near = [x for x in (read(i + d) for d in (-15, -10, -5, 5, 10, 15)) if x is not None]
    body = np.median(np.stack([cv2.resize(x, (w // 4, h // 4)) for x in near + [cv2.resize(m, (w // 4, h // 4))]]), axis=0).astype(np.uint8)
    body = cv2.copyMakeBorder(body, 40, 40, 40, 40, cv2.BORDER_REPLICATE); body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, ell(26))[40:-40, 40:-40]
    body = cv2.resize(body, (w, h), interpolation=cv2.INTER_CUBIC)
    keep = np.clip((np.arange(h) - 1230) / 60, 0, 1)[:, None] * np.clip((np.abs(np.arange(w) - 540) - 200) / 60, 0, 1)[None]      # shoulders only, never the face
    return np.maximum(m, body * keep).clip(0, 255).astype(np.uint8)
def compose(f, m):
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC)
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))
    if n > 2: m = np.where((lab == 1 + st[1:, 4].argmax()) | (cv2.dilate((lab == 1 + st[1:, 4].argmax()).astype(np.uint8), ell(9)) > 0), m, 0).astype(np.uint8)
    p = cv2.warpAffine(f, M, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(m, M, (w, h))
    hard = cv2.morphologyEx((a > 120).astype(np.uint8) * 255, cv2.MORPH_CLOSE, ell(12))
    ring = cv2.GaussianBlur(cv2.threshold(cv2.GaussianBlur(cv2.dilate(hard, ell(LINE)), (0, 0), 5), 127, 255, cv2.THRESH_BINARY)[1], (0, 0), 1).astype(np.float32)[..., None] / 255
    shade = cv2.resize(cv2.GaussianBlur(cv2.resize(cv2.warpAffine(hard, np.float32([[1, 0, 10], [0, 1, 16]]), (w, h)), (270, 480)), (0, 0), 7), (w, h)).astype(np.float32)[..., None] / 255 * .3
    a = np.clip((a.astype(np.float32) - 90) / 110, 0, 1)[..., None]
    o = paper * (1 - shade); o = o * (1 - ring) + 252 * ring
    return (o * (1 - a) + p * a).astype(np.uint8)
v = cv2.VideoCapture(src); n = int(v.get(7))
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', '30', '-i', 'pipe:0', '-i', src, '-map', '0:v', '-map', '1:a?', '-c:a', 'copy',
    '-sws_flags', 'accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-pix_fmt', 'yuv420p',      # accurate_rnd: saves drift greener without it
        '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
with tempfile.TemporaryDirectory(dir=pathlib.Path(dst).parent) as d:
    for a, z in ranges: subprocess.run([HERE / 'person_matte', src, d, str(a), str(min(z, n))], check=True)
    from functools import lru_cache
    read = lru_cache(40)(lambda k: cv2.imread(str(pathlib.Path(d) / f'{k:05d}.png'), 0) if (pathlib.Path(d) / f'{k:05d}.png').exists() else None)
    for i in range(n):
        ok, f = v.read()
        if not ok: break
        if any(a <= i < z for a, z in ranges) and read(i) is not None: f = compose(f, steady(read, i))
        enc.stdin.write(f.tobytes())
enc.stdin.close(); sys.exit(enc.wait())
