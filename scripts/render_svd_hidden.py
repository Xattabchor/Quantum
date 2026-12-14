#!/usr/bin/env python3
"""Render svd.3d with flagged hidden/degenerate faces highlighted (red=fully hidden, orange=partial)."""
import sys, math
sys.path.insert(0, 'scripts')
from find_hidden_faces import parse3d
from PIL import Image, ImageDraw

FULL = {95, 99, 4, 27, 33, 34, 44, 54, 55, 75, 84, 106, 112}
PART = {8, 9, 39, 40, 41, 42, 46, 47, 20, 22, 81, 155}

def norm(v):
    l = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / l for x in v]

def sub(a, b): return [a[i] - b[i] for i in range(3)]
def dot(a, b): return sum(a[i] * b[i] for i in range(3))

def render(V, F, eye, tgt, fl, W, H, cx, cy):
    f = norm(sub(tgt, eye))
    r = norm([f[2], 0, -f[0]])
    u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
    items = []
    for fi, fc in enumerate(F):
        idxs = fc[0]
        pts3 = [V[i] for i in idxs]
        d = [sub(p, eye) for p in pts3]
        depth = sum(dot(p, f) for p in d) / len(d)
        if depth <= 1: continue
        pts2 = [(cx + fl * dot(p, r) / dot(p, f), cy - fl * dot(p, u) / dot(p, f)) for p in d]
        items.append((depth, pts2, fi))
    items.sort(key=lambda t: -t[0])
    return items

def main():
    meshes = parse3d('downloads/svd.3d')
    V, F = meshes[0]
    W, H = 1500, 700
    img = Image.new('RGB', (W, H), (250, 250, 250))
    dr = ImageDraw.Draw(img)
    for (eye, tgt, fl, cx) in [((-320, 10, -8), (0, 2, -8), 1150, 380),
                               ((-220, 130, 160), (0, 2, -8), 1150, 1120)]:
        for depth, pts2, fi in render(V, F, eye, tgt, fl, W, H, cx, 350):
            col = (200, 40, 40) if fi in FULL else (240, 150, 30) if fi in PART else (170, 175, 185)
            dr.polygon(pts2, fill=col, outline=(90, 95, 105))
    dr.text((20, 15), 'red = degenerate / sandwiched <1.5u both sides   orange = double-sided card pairs / z-fight risk', fill=(20, 20, 20))
    img.save('/tmp/svd_hidden.png')
    img.save('diagnostics/svd_hidden_faces.png')
    print('saved')

if __name__ == '__main__':
    main()
