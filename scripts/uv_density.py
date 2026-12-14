#!/usr/bin/env python3
"""Плотность UV: перенос островов ствола и ДТК в свободные блоки атласа + репейнт.
Ствол: (212..243, 1..10) -> (172..255, 78..110)  [x2.7 / x3.5]
ДТК:   (172..224, 40..51) -> (176..255, 112..138) [x1.6 / x2.1]
Только UV граней ствола/ДТК; остальные UV не трогаются. Атлас: контент старого
острова масштабируется бикубиком в новый.
Usage: python3 scripts/uv_density.py 'downloads/svd.3d@0' 'downloads/army.3d@87'
"""
import sys

_ARGS = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write

BARREL_OLD = (212, 243, 1, 10)
BARREL_NEW = (172, 255, 78, 110)
DTK_OLD = (172, 224, 40, 51)
DTK_NEW = (176, 255, 112, 138)


def remap(u, v, old, new):
    uu = new[0] + (u - old[0]) / max(1, old[1] - old[0]) * (new[1] - new[0])
    vv = new[2] + (v - old[2]) / max(1, old[3] - old[2]) * (new[3] - new[2])
    return max(0, min(255, int(round(uu)))), max(0, min(255, int(round(vv))))


def fix(path):
    meshes = parse(path)
    nb = nd = 0
    for V, F in meshes:
        for f in F:
            idxs, kind, pre, uvb = f
            uvs = [(uvb[2*k], uvb[2*k+1]) for k in range(kind)]
            old = None
            if all(BARREL_OLD[0] <= u <= BARREL_OLD[1] and BARREL_OLD[2] <= v <= BARREL_OLD[3] for u, v in uvs):
                old = (BARREL_OLD, BARREL_NEW); nb += 1
            elif all(DTK_OLD[0] <= u <= DTK_OLD[1] and DTK_OLD[2] <= v <= DTK_OLD[3] for u, v in uvs):
                old = (DTK_OLD, DTK_NEW); nd += 1
            if not old:
                continue
            nu = b''
            for u, v in uvs:
                u2, v2 = remap(u, v, *old)
                nu += bytes([u2, v2])
            f[3] = nu
    open(path, 'wb').write(write(meshes))
    print(path, 'ствол:', nb, 'ДТК:', nd)


for arg in _ARGS:
    fix(arg.split('@')[0])
