#!/usr/bin/env python3
"""Flash hider: muzzle top vert y+1, barrel quads split at z=92, 3 island-UV quads + 2 step tris.

UV island = hi-poly flash hider (game ref u172..224 v40..51, tip (224,43)).
Existing UVs untouched except muzzle cap -> (224,43).
"""
import struct
import sys
sys.path.insert(0, 'scripts')
_argv = sys.argv[1:]
sys.argv = sys.argv[:1]
from drop_zero_faces import parse, write


def fix(path, off):
    meshes = parse(path)
    out = []
    ox, oy, oz = off
    for V, F in meshes:
        V = [tuple(v) for v in V]
        def find(x, y, z):
            for i, v in enumerate(V):
                if v == (x + ox, y + oy, z + oz):
                    return i
            return None
        if find(1, 3, 105) is not None:
            print('  already applied, skip')
            out.append((V, F))
            continue
        m0, m1, m2 = find(0, 1, 105), find(2, 1, 105), find(1, 2, 105)
        r0, r1, r2 = find(0, 1, 55), find(2, 1, 55), find(1, 2, 55)
        if None in (m0, m1, m2, r0, r1, r2):
            print('  !! ring not found, skip mesh')
            out.append((V, F))
            continue
        mz, rz = {m0, m1, m2}, {r0, r1, r2}
        V = [list(v) for v in V]
        V[m2][1] += 1
        ai = len(V)
        V += [[0 + ox, 1 + oy, 92 + oz], [2 + ox, 1 + oy, 92 + oz],
              [1 + ox, 2 + oy, 92 + oz], [1 + ox, 3 + oy, 92 + oz]]
        A0, A1, A2, B2 = ai, ai + 1, ai + 2, ai + 3
        rep = {m0: A0, m1: A1, m2: A2}
        last_tex = {3: 0, 4: 0}
        ncap = nbar = 0
        for f in F:
            idxs, kind, pre, uvb = f
            if pre:
                last_tex[kind] = struct.unpack_from('>h', pre, 2)[0]
            if kind == 3 and mz <= set(idxs):
                f[3] = bytes([224, 43] * 3)
                ncap += 1
            elif kind == 4 and len(mz & set(idxs)) == 2 and all(
                    V[i][2] == 55 + oz for i in idxs if i not in mz):
                f[0] = [rep.get(i, i) for i in idxs]
                nbar += 1
        mk = lambda t: struct.pack('>hh', -32768, t)
        iq = lambda *uvs: bytes([c for uv in uvs for c in uv])
        F.append([[A0, A1, m1, m0], 4, mk(last_tex[4]), iq((172, 40), (172, 44), (224, 44), (224, 40))])
        F.append([[A1, B2, m2, m1], 4, None, iq((172, 44), (172, 47), (224, 47), (224, 44))])
        F.append([[B2, A0, m0, m2], 4, None, iq((172, 47), (172, 51), (224, 51), (224, 47))])
        F.append([[A0, B2, A2], 3, mk(last_tex[3]), iq((172, 42), (172, 50), (172, 46))])
        F.append([[B2, A1, A2], 3, None, iq((172, 50), (172, 42), (172, 46))])
        out.append((V, F))
        print('  cap', ncap, '| barrel rewound', nbar, '| tex', last_tex)
    open(path, 'wb').write(write(out))
    print(path, 'written')


for spec in _argv:
    path, off = spec.split('@')
    off = tuple(int(x) for x in off.split(',')) if off else (0, 0, 0)
    print(path, off)
    fix(path, off)
