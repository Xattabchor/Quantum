#!/usr/bin/env python3
"""Find hidden/redundant faces in a .3d: degenerate, duplicate, inside-solid (ray parity)."""
import struct, sys
import numpy as np

def parse3d(path):
    d = open(path, 'rb').read(); pos = 0
    def i16():
        nonlocal pos
        v = struct.unpack_from('>h', d, pos)[0]; pos += 2; return v
    nm = struct.unpack_from('>i', d, 0)[0]; pos = 4; meshes = []
    for _ in range(nm):
        nv = i16()
        V = [struct.unpack_from('>hhh', d, pos + 6 * i) for i in range(nv)]
        pos += 6 * nv
        F = []
        for kind in (3, 4):
            n = i16()
            for _ in range(n):
                pre = None
                if struct.unpack_from('>h', d, pos)[0] == -32768:
                    pre = d[pos:pos + 4]; pos += 4
                idxs = [i16() for _ in range(kind)]
                pos += 2 * kind
                F.append([idxs, kind, pre])
        meshes.append((V, F))
    return meshes

def fan(idxs):
    return [(idxs[0], idxs[k], idxs[k + 1]) for k in range(1, len(idxs) - 1)]

def normal(V, idxs):
    a = np.array(V[idxs[0]], float); n = np.zeros(3)
    for k in range(1, len(idxs) - 1):
        b = np.array(V[idxs[k]], float); c = np.array(V[idxs[k + 1]], float)
        n += np.cross(b - a, c - a)
    ln = np.linalg.norm(n)
    return n / ln if ln > 1e-9 else np.array([0., 0., 1.])

def parity(p, tri):
    """inside test: majority of 3 axis rays"""
    votes = 0
    for ax in (1, 2, 0):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
        pu, pv, pa = p[u], p[v], p[ax]
        d1 = (a[:, u] - pu) * (b[:, v] - pv) - (a[:, v] - pv) * (b[:, u] - pu)
        d2 = (b[:, u] - pu) * (c[:, v] - pv) - (b[:, v] - pv) * (c[:, u] - pu)
        d3 = (c[:, u] - pu) * (a[:, v] - pv) - (c[:, v] - pv) * (a[:, u] - pu)
        area = d1 + d2 + d3
        ok = (((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))) & (np.abs(area) > 1e-12)
        yh = (d2 * a[:, ax] + d3 * b[:, ax] + d1 * c[:, ax]) / np.where(area == 0, 1, area)
        votes += int((ok & (yh > pa + 1e-6)).sum()) % 2
    return votes >= 2

def main(path):
    meshes = parse3d(path)
    print(f"== {path}: {len(meshes)} mesh(es)")
    for mi, (V, F) in enumerate(meshes):
        print(f"mesh{mi}: {len(V)}v {sum(1 for f in F if f[1]==3)}t {sum(1 for f in F if f[1]==4)}q")
        tri = np.array([[V[i] for i in t] for f in F for t in fan(f[0])], float)
        # 1. degenerate & 2. duplicates
        seen = {}
        for fi, f in enumerate(F):
            idxs, kind, pre = f
            a = np.array(V[idxs[0]], float); ar = 0.0
            for k in range(1, kind - 1):
                ar += np.linalg.norm(np.cross(np.array(V[idxs[k]], float) - a, np.array(V[idxs[k + 1]], float) - a)) / 2
            key = tuple(sorted(set(V[i] for i in idxs)))
            code = struct.unpack('>hh', pre)[1] if pre else None
            if len(set(idxs)) < kind or ar < 1e-6:
                print(f"  DEGENERATE f{fi} k{kind} idx={idxs} area={ar:.4f} code={code}")
            if key in seen:
                print(f"  DUPLICATE f{fi} k{kind} idx={idxs} == f{seen[key]} code={code}")
            else:
                seen[key] = fi
        # 3. hidden inside solid
        for fi, f in enumerate(F):
            idxs, kind, pre = f
            n = normal(V, idxs)
            pts = [np.mean([V[i] for i in idxs], axis=0)]
            for i in idxs:
                pts.append(0.55 * np.array(V[i], float) + 0.45 * pts[0])
            code = struct.unpack('>hh', pre)[1] if pre else None
            hidden = 0
            for p in pts:
                if parity(p + n * 0.06, tri) and parity(p - n * 0.06, tri):
                    hidden += 1
            if hidden:
                cen = tuple(round(x, 1) for x in pts[0])
                print(f"  HIDDEN {hidden}/{len(pts)} f{fi} k{kind} idx={idxs} cen={cen} code={code}")

if __name__ == '__main__':
    for p in sys.argv[1:]:
        main(p)
