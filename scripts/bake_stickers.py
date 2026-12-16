#!/usr/bin/env python3
"""Pre-bake the die-cut sticker look (white outline + soft drop shadow) into PNGs, once.

The browser then only moves a finished picture each frame, instead of growing and blurring its alpha on every frame
(feMorphology + 2 Gaussian blurs on a big image = most of the render time). Same look as overlays/sticker-pop's live
filter: outline 14 px, edge softened 1.2, shadow blur 14, offset (6, 16), opacity .35 — all in frame pixels, scaled by
the bake size. Each output has a transparent margin of PAD px on every side; pass "baked": true, "pad": PAD.

  scripts/bake_stickers.py <in-cut.png> <out.png> <display_long_side_px> [--gray]
"""
import sys
from PIL import Image, ImageFilter, ImageOps, ImageChops

OVERSAMPLE = 1.25          # bake a bit bigger than it is shown, so springs that overshoot stay sharp
OUTLINE, EDGE_SOFT, SHADOW_BLUR, SHADOW_DX, SHADOW_DY, SHADOW_OPACITY = 14, 1.2, 14, 6, 16, .35


def bake(src, dst, display_long, gray=False):
    im = Image.open(src).convert('RGBA')
    k = display_long * OVERSAMPLE / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    if gray:
        rgb = ImageOps.grayscale(im.convert('RGB')).convert('RGB')
        rgb.putalpha(im.getchannel('A'))
        im = rgb
    s = OVERSAMPLE
    o, soft, blur = round(OUTLINE * s), EDGE_SOFT * s, SHADOW_BLUR * s
    pad = o + round(3 * blur) + round(SHADOW_DY * s) + 4
    W, H = im.width + 2 * pad, im.height + 2 * pad
    alpha = Image.new('L', (W, H), 0)
    alpha.paste(im.getchannel('A'), (pad, pad))
    # grow the alpha by `o` px: a max filter of size 2o+1, done in steps so it stays round and fast
    grow = alpha
    step = 7
    left = o
    while left > 0:
        r = min(step // 2, left)
        grow = grow.filter(ImageFilter.MaxFilter(2 * r + 1))
        left -= r
    grow = grow.filter(ImageFilter.GaussianBlur(soft))
    shadow_a = grow.filter(ImageFilter.GaussianBlur(blur))
    shadow_a = ImageChops.offset(shadow_a, round(SHADOW_DX * s), round(SHADOW_DY * s)).point(lambda v: round(v * SHADOW_OPACITY))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(Image.new('RGBA', (W, H), (0, 0, 0, 255)), (0, 0), shadow_a)
    white = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    white.putalpha(grow)
    out = Image.alpha_composite(out, white)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.paste(im, (pad, pad))
    out = Image.alpha_composite(out, layer)
    out.save(dst, optimize=True)
    print(f'{dst}: {W}x{H}, pad {pad}')
    return pad


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    bake(a[0], a[1], float(a[2]), gray='--gray' in sys.argv)
