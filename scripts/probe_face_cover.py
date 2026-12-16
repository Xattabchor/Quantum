#!/usr/bin/env python3
"""Ray-probe: distance from each face along +-normal to the nearest other surface.
A face is sandwiched (invisible) if BOTH sides hit within the threshold."""
import sys
import numpy as np
sys.path.insert(0, 'scripts')
from find_hidden_faces import parse3d, fan, normal

def probe(path, thr=2.0):
    V, F = parse3d(path)[0]
    verts = np.array(V, float)
    tri_idx = np.array([t for f in F for t in fan(f[0])], int)
    tris = verts[tri_idx]
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    e1, e2 = b - a, c - a

    def cast(o, d):
        p = np.cross(d, e2)
        det = (e1 * p).sum(1)
        ok = np.abs(det) > 1e-9
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        t0 = o - a
        u = (t0 * p).sum(1) * inv
        q = np.cross(t0, e1)
        v = (d * q).sum(1) * inv
        t = (e2 * q).sum(1) * inv
        hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0.02)
        return t[hit].min() if hit.any() else float('inf')

    print(f"== {path}")
    for fi, f in enumerate(F):
        idxs, kind, pre = f
        n = np.array(normal(V, idxs))
        cen = verts[idxs].mean(0)
        pts = [cen] + [0.55 * verts[i] + 0.45 * cen for i in idxs]
        own = set(idxs)
        dp = dm = float('inf'); nf = 0
        for p in pts:
            lo = hi = float('inf')
            for side, store in ((1, 'p'), (-1, 'm')):
                d = side * n
                pvec = np.cross(d, e2)
                det = (e1 * pvec).sum(1)
                ok = np.abs(det) > 1e-9
                inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
                t0 = p + side * n * 0.03 - a
                u = (t0 * pvec).sum(1) * inv
                q = np.cross(t0, e1)
                v = (d * q).sum(1) * inv
                t = (e2 * q).sum(1) * inv
                share = np.array([len(own & set(tr)) > 0 for tr in tri_idx])
                hit = ok & ~share & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0.02)
                val = t[hit].min() if hit.any() else float('inf')
                if store == 'p': lo = val
                else: hi = val
            if lo < thr and hi < thr:
                nf += 1
            dp = min(dp, lo); dm = min(dm, hi)
        if nf == len(pts):
            tag = 'SANDWICHED'
        elif nf:
            tag = f'partial {nf}/{len(pts)}'
        elif dp < 8 and dm < 8:
            tag = 'enclosed8'
        else:
            continue
        print(f"  {tag} f{fi} k{kind} idx={idxs} d+={dp:.2f} d-={dm:.2f}")

if __name__ == '__main__':
    for p in sys.argv[1:]:
        probe(p)
