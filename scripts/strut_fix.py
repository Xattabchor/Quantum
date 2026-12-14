#!/usr/bin/env python3
"""Точечный фикс: re-UV ТОЛЬКО граней чёрного треугольника (распорка/ободок)
на тёмное дерево атласа. Остальные UV не трогаются.
Usage: python3 scripts/strut_fix.py 'downloads/svd.3d@0,-40,0' 'downloads/army.3d@368,47,282'
поля: imin,zcut,ybase (армейские координаты: z+87, y+282).
"""
import sys

_ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write

RICH = (5, 68, 151, 159)


def cl(t):
    return bytes([max(0, min(255, int(round(t[0])))), max(0, min(255, int(round(t[1]))))])


def fix(path, imin, zcut, ybase):
    import numpy as np
    meshes = parse(path)
    total = 0
    for V, F in meshes:
        vs = [i for f in F for i in f[0] if i >= imin and V[i][2] < zcut]
        zs = [V[i][2] for i in vs]; ys = [V[i][1] for i in vs]
        z0, z1 = min(zs), max(zs)
        y0, y1 = min(ys), max(ys)
        for f in F:
            idxs, kind, pre, uvb = f
            if not all(i >= imin for i in idxs):
                continue
            gz = [V[i][2] for i in idxs]
            gy = [V[i][1] for i in idxs]
            if not (min(gz) > zcut - 109 and max(gz) < zcut - 10
                    and max(gy) < ybase + 10 and min(gy) > ybase - 18):
                continue
            import numpy as _np
            _n = _np.cross(_np.array(V[idxs[1]]) - _np.array(V[idxs[0]]), _np.array(V[idxs[2]]) - _np.array(V[idxs[0]]))
            if int(_np.argmax(np.abs(_n))) == 2 and max(gz) < zcut - 66:
                continue
            # грани с закрашенным отверстием/винтом (остров 0..55, 163..215) не трогаем
            if any(u <= 55 and 163 <= v <= 215 for u, v in
                   [(uvb[2*k], uvb[2*k+1]) for k in range(kind)]):
                continue
            P = [np.array(V[i], float) for i in idxs]
            nrm = np.cross(P[1] - P[0], P[2] - P[0])
            ax = int(np.argmax(np.abs(nrm)))
            fx0 = min(V[i][0] for i in idxs)
            uvs = b''
            for p in P:
                u = RICH[0] + (p[2] - z0) / max(1, z1 - z0) * (RICH[1] - RICH[0])
                if ax == 1:
                    v = RICH[2] + (p[0] - fx0) / 6.0 * (RICH[3] - RICH[2])
                else:
                    v = RICH[2] + (y1 - p[1]) / max(1, y1 - y0) * (RICH[3] - RICH[2])
                uvs += cl((u, v))
            f[3] = uvs
            total += 1
    open(path, 'wb').write(write(meshes))
    print(path, 'граней треугольника:', total)


for arg in _ARGS:
    path, rest = arg.split('@')
    imin, zcut, ybase = (int(x) for x in rest.split(','))
    print(path, 'imin', imin, 'zcut', zcut, 'ybase', ybase)
    fix(path, imin, zcut, ybase)
