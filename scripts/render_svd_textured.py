#!/usr/bin/env python3
"""Flat textured preview of svd.3d: each face filled with its atlas UV average color."""
import sys
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse
from render_svd_hidden import render
from PIL import Image, ImageDraw

ATLAS = 'downloads/svd-atlas-original-256.png'
at = Image.open(ATLAS).convert('RGB')

def face_color(raw, kind):
    uv = [(raw[2 * k], raw[2 * k + 1]) for k in range(kind)]
    rs = gs = bs = n = 0
    for u, v in uv:
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                r, g, b = at.getpixel((min(255, max(0, u + du)), min(255, max(0, v + dv))))
                rs += r; gs += g; bs += b; n += 1
    return (rs // n, gs // n, bs // n)

V, F = parse('downloads/svd.3d')[0]
W, H = 1500, 700
img = Image.new('RGB', (W, H), (250, 250, 250))
dr = ImageDraw.Draw(img)
for eye, tgt, fl, cx in [((-320, 10, -8), (0, 2, -8), 1150, 380),
                         ((-220, 130, 160), (0, 2, -8), 1150, 1120)]:
    for depth, pts2, fi in render(V, F, eye, tgt, fl, W, H, cx, 350):
        dr.polygon(pts2, fill=face_color(F[fi][3], F[fi][1]), outline=None)
img.save('/tmp/svd_tex_view.png')
img.save('diagnostics/svd_textured_view.png')
print('saved')
