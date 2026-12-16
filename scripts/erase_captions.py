#!/usr/bin/env python3
"""Erase burned-in white captions by borrowing the real pixels from nearby frames whose caption differs.
  erase_captions.py in.mp4 out.mp4 [first last]     (needs opencv-python + numpy + ffmpeg)
Set the rows your captions sit in (1080x1920 frame) with CAPTION_ROWS, default 1378-1498. Needs a 30 fps 1080x1920 clip.
Letters are near-pure white; hidden pixels are filled from flow-aligned neighbours, leftovers are inpainted."""
import os, sys, subprocess, multiprocessing as mp
import cv2, numpy as np
T0, T1 = map(int, os.environ.get('CAPTION_ROWS', '1378-1498').split('-'))      # rows the captions can occupy
Y0, Y1 = max(0, (T0 - 78) // 4 * 4), min(1920, (T1 + 62) // 4 * 4)            # working band
OFFS = [-75, -60, -48, -38, -30, -22, -15, -9, 9, 15, 22, 30, 38, 48, 60, 75]
cv2.setNumThreads(1)

def mask_of(b):
    m = (b.min(2) > 246).astype(np.uint8); m[:T0 - Y0] = 0; m[T1 - Y0:] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = np.zeros(n, bool); keep[1:] = st[1:, 4] >= 5
    m = keep[lab].astype(np.uint8)
    if m.sum() < 250: return np.zeros_like(m)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))     # glyph edge
    return cv2.dilate(m, np.ones((5, 1), np.uint8), anchor=(0, 4))                # the soft shadow falls below

def work(args):
    """Frames lo..hi. Matching runs at half size and the error maps at quarter size; only the fill itself is full size."""
    src, lo, hi, n = args; H = Y1 - Y0
    a, z = max(0, lo + OFFS[0]), min(n, hi + OFFS[-1])
    v = cv2.VideoCapture(src); v.set(cv2.CAP_PROP_POS_FRAMES, a); bands, masks, small = [], [], []
    for _ in range(a, z):
        ok, f = v.read()
        if not ok: break
        b = f[Y0:Y1].copy(); m = mask_of(b); bands.append(b); masks.append(m)
        h = cv2.resize(b, (540, H // 2), interpolation=cv2.INTER_AREA)
        if m.any(): h = cv2.inpaint(h, cv2.dilate(cv2.resize(m, (540, H // 2), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8)), 3, cv2.INPAINT_TELEA)
        small.append(cv2.cvtColor(h, cv2.COLOR_BGR2GRAY))
    z = a + len(bands)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    gx, gy = np.meshgrid(np.arange(1080, dtype=np.float32), np.arange(H, dtype=np.float32)); Q = (270, H // 4); out = []
    up = lambda x: cv2.resize(x, (1080, H), interpolation=cv2.INTER_LINEAR)
    for i in range(lo, min(hi, z)):
        b, m = bands[i - a], masks[i - a]
        if not m.any(): out.append(b); continue
        ys = np.flatnonzero(m.any(1)); bf = b.astype(np.float32)
        acc = np.zeros((H, 1080, 3), np.float32); wt = np.zeros((H, 1080), np.float32)
        for d in OFFS:
            j = i + d
            if not a <= j < z: continue
            mj = masks[j - a]
            if (m & (1 - mj)).sum() < 0.1 * m.sum(): continue             # same caption: nothing to borrow
            f = up(cv2.GaussianBlur(dis.calc(small[i - a], small[j - a], None), (0, 0), 3)) * 2
            mx, my = gx + f[..., 0], gy + f[..., 1]
            w = cv2.remap(bands[j - a], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
            ok = (cv2.remap(mj.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=1) < .02).astype(np.float32)
            vis = ok * (1 - m)                                            # compare only where both are clean
            vq = cv2.resize(vis, Q, interpolation=cv2.INTER_AREA); dq = cv2.resize((w - bf) * vis[..., None], Q, interpolation=cv2.INTER_AREA)
            aq = cv2.resize(np.abs(w - bf).mean(2) * vis, Q, interpolation=cv2.INTER_AREA); nv = cv2.GaussianBlur(vq, (0, 0), 3.5) + 1e-3
            bias = up(cv2.GaussianBlur(dq, (0, 0), 3.5) / nv[..., None]); err = up(cv2.GaussianBlur(aq, (0, 0), 3) / (cv2.GaussianBlur(vq, (0, 0), 3) + 1e-3))
            q = ok * (np.exp(-(err / 5) ** 2 * 1.5) + 1e-4)
            acc += (w - bias) * q[..., None]; wt += q
        have = wt > 5e-5
        fill = np.where(have[..., None], acc / np.maximum(wt, 1e-6)[..., None], 0).clip(0, 255).astype(np.uint8)
        left = (m > 0) & ~have; res = np.where((m > 0)[..., None], fill, b)
        if left.any(): res = cv2.inpaint(res, left.astype(np.uint8), 4, cv2.INPAINT_TELEA)
        e = np.maximum(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2), m)[..., None]
        out.append((b * (1 - e) + res * e).astype(np.uint8))
    return lo, np.stack(out)

if __name__ == '__main__':
    src, dst = sys.argv[1:3]; v = cv2.VideoCapture(src); n = int(v.get(cv2.CAP_PROP_FRAME_COUNT))
    a, z = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, n); step = 90
    whole = len(sys.argv) < 5
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30', '-i', 'pipe:0',
        *(['-i', src, '-map', '0:v', '-map', '1:a', '-c:a', 'copy'] if whole else []),
        '-sws_flags', 'accurate_rnd+full_chroma_int', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-pix_fmt', 'yuv420p',      # accurate_rnd: saves drift greener without it
        '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    v.set(cv2.CAP_PROP_POS_FRAMES, a)
    with mp.get_context('spawn').Pool(5) as p:
        for lo, r in p.imap(work, [(src, i, min(z, i + step), n) for i in range(a, z, step)]):
            for x in r:
                ok, f = v.read(); f[Y0:Y1] = x; enc.stdin.write(f.tobytes())
            print(lo + len(r), flush=True)
    enc.stdin.close(); sys.exit(enc.wait())
