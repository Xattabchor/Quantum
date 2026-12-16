#!/usr/bin/env python3
"""Textured closeup of the SVD barrel: per-pixel UV sampling (nearest)."""
import sys, math
import numpy as np
from PIL import Image
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse

V, F = parse('downloads/svd.3d')[0]
ATLAS = np.asarray(Image.open('downloads/svd-atlas-original-256.png').convert('RGB')).astype(float)
FL, DIST = 1500.0, 150.0
TGT = np.array([1.0, 1.5, 60.0])

def norm(v):
    return v / np.linalg.norm(v)

def render(eye, fname):
    e = np.array(eye, float)
    f = norm(TGT - e)
    r = norm(np.cross(f, [0, 1, 0]))
    u = np.cross(r, f)
    W = H = 1200
    img = np.full((H, W, 3), 245.0)
    zb = np.full((H, W), 1e18)
    L = norm(np.array([-0.4, 0.5, -0.75]))
    faces = [fc for fc in F if 45 <= min(V[i][2] for i in fc[0]) and max(V[i][2] for i in fc[0]) <= 96]
    for fc in faces:
        idxs, kind, pre, uvb = fc
        P = [np.array(V[i], float) for i in idxs]
        a, b, c = P[0], P[1], P[2]
        n = norm(np.cross(b - a, c - a))
        d = np.dot(n, a)
        if d - np.dot(n, e) == 0:
            continue
        pts, uvs = [], []
        for i in idxs:
            p = np.array(V[i], float)
            zc = np.dot(p - e, f)
            if zc < 1:
                zc = 1.0
            xc = np.dot(p - e, r)
            yc = np.dot(p - e, u)
            pts.append((W / 2 + FL * xc / zc, H / 2 - FL * yc / zc, zc))
        for k in range(kind):
            uvs.append((uvb[2 * k], uvb[2 * k + 1]))
        tris = [(0, 1, 2)] if kind == 3 else [(0, 1, 2), (0, 2, 3)]
        for t in tris:
            p0, p1, p2 = pts[t[0]], pts[t[1]], pts[t[2]]
            t0, t1, t2 = uvs[t[0]], uvs[t[1]], uvs[t[2]]
            area = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])
            if abs(area) < 1e-9:
                continue
            x0 = max(0, int(min(p0[0], p1[0], p2[0]))); x1 = min(W - 1, int(max(p0[0], p1[0], p2[0])) + 1)
            y0 = max(0, int(min(p0[1], p1[1], p2[1]))); y1 = min(H - 1, int(max(p0[1], p1[1], p2[1])) + 1)
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    w0 = (p1[0] - x) * (p2[1] - y) - (p2[0] - x) * (p1[1] - y)
                    w1 = (p2[0] - x) * (p0[1] - y) - (p0[0] - x) * (p2[1] - y)
                    w2 = (p0[0] - x) * (p1[1] - y) - (p1[0] - x) * (p0[1] - y)
                    s = w0 + w1 + w2
                    if abs(s) < 1e-9:
                        continue
                    l0, l1, l2 = w0 / s, w1 / s, w2 / s
                    if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6:
                        continue
                    z = l0 * p0[2] + l1 * p1[2] + l2 * p2[2]
                    if z >= zb[y, x]:
                        continue
                    zb[y, x] = z
                    uu = int(l0 * t0[0] + l1 * t1[0] + l2 * t2[0]) % 256
                    vv = int(l0 * t0[1] + l1 * t1[1] + l2 * t2[1]) % 256
                    sh = 0.85 + 0.55 * abs(np.dot(n, L))
                    img[y, x] = ATLAS[vv, uu] * min(sh, 1.18)
    Image.fromarray(np.clip(img, 0, 255).astype('uint8')).save(fname)
    print('saved', fname, '| граней:', len(faces))

render((30, 24, 47), '/tmp/barrel_tex_zoom.png')
render((20, 40, 30), '/tmp/barrel_tex_zoom2.png')
