#!/usr/bin/env python3
"""Zoom render of the SVD handguard/gas-block/barrel junction (z=30..65)."""
import sys
sys.path.insert(0, 'scripts')
from find_hidden_faces import parse3d
from render_svd_hidden import render
from PIL import Image, ImageDraw

V, F = parse3d('downloads/svd.3d')[0]
W, H = 1500, 760
img = Image.new('RGB', (W, H), (252, 252, 252))
dr = ImageDraw.Draw(img)
for eye, tgt, fl, cx in [((-150, 4, 47), (1, 2, 47), 1500, 380),
                         ((-115, 75, 115), (1, 2, 47), 1350, 1130)]:
    for depth, pts2, fi in render(V, F, eye, tgt, fl, W, H, cx, 380):
        zs = [V[i][2] for i in F[fi][0]]
        if max(zs) < 30 or min(zs) > 96:
            continue
        m = sum(zs) / len(zs)
        col = (245, 140, 20) if 36 <= m <= 56 else (200, 60, 60) if 56 < m <= 58 else (178, 183, 193)
        dr.polygon(pts2, fill=col, outline=(70, 75, 85))
dr.text((20, 14), 'z=30..96: grey=handguard, orange=gas-block cluster. New uniform hexagonal cylinder z=55..93 '
                  '(gap at z=55..57 closed, wedge replaced)', fill=(10, 10, 10))
img.save('/tmp/svd_barrel_zoom.png')
img.save('diagnostics/svd_barrel_gap.png')
print('saved')
