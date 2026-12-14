#!/usr/bin/env python3
"""Коронка ДТК вариант 1 (конус): кольцо z=103 (полное) -> носик z=105 (v260 y3->2).
+3 вершины, +3 панели (z=103..105); 3 существующие панели z=92..105 укорачиваются до z=103.
Usage: python3 scripts/crown_cone.py 'downloads/svd.3d@13' 'downloads/army.3d@87'
поле после @ = смещение z (army: +87). y/x смещения берутся автоматически от кончика.
"""
import sys

_ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write


def fix(path, dz):
    meshes = parse(path)
    total_v = total_q = 0
    for V, F in meshes:
        # кончик: вершины с максимальным z
        zmax = max(v[2] for v in V)
        tip = [i for i, v in enumerate(V) if v[2] == zmax]
        assert len(tip) == 3, tip
        dx = V[tip[0]][0]  # база для локальных x
        dy = V[tip[0]][1] - 1  # база y (v258 y=1)
        # три вершины кольца z = zmax - 2, в x,y как носик, кроме v260 (y+3)
        ring = {}
        src = {}
        for i in tip:
            x, y, z = V[i]
            src[i] = (x, y, z)
        # сопоставление: (0,1)->ring0, (2,1)->ring1, (1,3)->ring2 (по x,y носика до правки)
        for i in tip:
            x, y, z = V[i]
            key = (x - dx, y - dy)
            ring[key] = i
        r0 = (ring[(0, 1)], (dx + 0, dy + 1, zmax - 2))
        r1 = (ring[(2, 1)], (dx + 2, dy + 1, zmax - 2))
        r2 = (ring[(1, 3)], (dx + 1, dy + 3, zmax - 2))
        new_ids = []
        for _, vert in (r0, r1, r2):
            V.append(vert)
            new_ids.append(len(V) - 1)
        R0, R1, R2 = new_ids
        T0, T1, T2 = r0[0], r1[0], r2[0]
        # v260 (T2) y3 -> y2
        V[T2] = (V[T2][0], V[T2][1] - 1, V[T2][2])
        # укоротить 3 панели: заменить носиковые вершины на кольцо (u 224 -> 216)
        rew = {T0: R0, T1: R1, T2: R2}
        for f in F:
            idxs, kind, pre, uvb = f
            if not any(i in (T0, T1, T2) for i in idxs) or kind != 4:
                continue
            if not all(i in (T0, T1, T2) or V[i][2] == zmax - 13 for i in idxs):
                continue
            nu = b''
            for k, i in enumerate(idxs):
                u, v = uvb[2*k], uvb[2*k+1]
                if i in rew:
                    idxs[k] = rew[i]
                    u = 216
                nu += bytes([u, v])
            f[3] = nu
            total_q += 0
        # 3 новые панели кольцо->носик (u 216..224), v по существующим панелям
        panels = [(R0, R1, T1, T0, (40, 44)), (R1, R2, T2, T1, (44, 47)), (R2, R0, T0, T2, (47, 51))]
        for a, b, c, d, (v0, v1) in panels:
            uv = bytes([216, v0, 216, v1, 224, v1, 224, v0])
            F.append([[a, b, c, d], 4, None, uv])
            total_q += 1
        total_v += 3
    open(path, 'wb').write(write(meshes))
    print(path, '+вершин:', total_v, '+панелей:', total_q)


for arg in _ARGS:
    path, dz = arg.split('@')
    fix(path, int(dz))
