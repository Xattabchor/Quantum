#!/usr/bin/env python3
"""Re-UV приклада (stock) на чистое дерево атласа, как у хай-поли.
Usage: python3 scripts/stock_retex.py 'downloads/svd.3d@0,-40' 'downloads/army.3d@368,47' [mesh:idx ...]
Формат файла: path@imin[,zcut]  (грани с max z < zcut; только вершины >= imin).
box = (u0, u1, v0, v1) в texel (256); проекция по доминирующей оси нормали.
Зелёная зона (распорка): z<-50, y<4 -> насыщенное дерево RICH.
"""
import sys

_ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write

WOOD = (5, 68, 152, 166)   # чистая полоса волокна вдоль u (сток)
DARK = (55, 85, 182, 205)  # тёмный блок металла (задний торец)
RICH = (5, 68, 151, 159)   # насыщенное тёмное дерево (распорка/низ)


def fix(path, imin, zcut, ybase=0):
    meshes = parse(path)
    out = []
    for V, F in meshes:
        stock = [f for f in F if all(i >= imin for i in f[0])
                 and max(V[i][2] for i in f[0]) < zcut]
        if not stock:
            out.append((V, F))
            continue
        vs = [i for f in stock for i in f[0]]
        zs = [V[i][2] for i in vs]; ys = [V[i][1] for i in vs]; xs = [V[i][0] for i in vs]
        (z0, z1), (y0, y1), (x0, x1) = (min(zs), max(zs)), (min(ys), max(ys)), (min(xs), max(xs))
        import numpy as np

        def cl(t):
            return bytes([max(0, min(255, int(round(t[0])))), max(0, min(255, int(round(t[1]))))])
        n = 0; zn = 0
        for f in stock:
            idxs, kind, pre, uvb = f
            P = [np.array(V[i], float) for i in idxs]
            nrm = np.cross(P[1] - P[0], P[2] - P[0])
            ax = int(np.argmax(np.abs(nrm)))
            cz = sum(V[i][2] for i in idxs) / len(idxs)
            cy = sum(V[i][1] for i in idxs) / len(idxs)
            W = WOOD
            if cz < zcut - 10 and cy < ybase + 4:
                W = RICH; zn += 1
            uvs = b''
            for p in P:
                if ax == 2 and max(V[i][2] for i in idxs) < z0 + 4:
                    u = DARK[0] + (p[0] - x0) / max(1, x1 - x0) * (DARK[1] - DARK[0])
                    v = DARK[2] + (y1 - p[1]) / max(1, y1 - y0) * (DARK[3] - DARK[2])
                elif ax == 0:
                    u = W[0] + (p[2] - z0) / max(1, z1 - z0) * (W[1] - W[0])
                    v = W[2] + (y1 - p[1]) / max(1, y1 - y0) * (W[3] - W[2])
                else:
                    u = W[0] + (p[0] - x0) / max(1, x1 - x0) * (W[1] - W[0])
                    v = W[2] + (y1 - p[1]) / max(1, y1 - y0) * (W[3] - W[2])
                uvs += cl((u, v))
            f[3] = uvs
            n += 1
        out.append((V, F))
        print('  граней перекрашено:', n, '(распорка:', zn, ')')
    open(path, 'wb').write(write(out))
    print(path, 'written')


if __name__ == '__main__':
    for arg in _ARGS:
        if '@' in arg:
            path, rest = arg.split('@')
            parts = [int(x) for x in rest.split(',')]
            imin, zcut = parts[0], parts[1]
            ybase = parts[2] if len(parts) > 2 else 0
        else:
            path, imin, zcut, ybase = arg, 0, -40, 0
        print(path, 'imin', imin, 'zcut', zcut, 'ybase', ybase)
        fix(path, imin, zcut, ybase)
