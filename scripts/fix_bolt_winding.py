#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix bolt vanishing: restore ORIGINAL winding of the bolt faces.

Root cause (verified against the game's own npc/army/army.3d from
Quantum_Sym9_Mode9.jar): 8 of the 10 bolt faces have their vertex order
REVERSED compared to the original. Reversed winding flips the screen-winding
cull (faces visible from the wrong side) AND inverts the engine normals, so the
light calc goes negative (getLight has no lower clamp) -> black face =
"texture disappears". The single non-reversed face family {1,3,6,4} stays lit
-> "part of the bolt is visible / appears at an angle".

Fix: reverse only the faces whose orientation is reversed vs the original
(per-vertex UVs follow their vertices); leave everything else untouched.
Also reverts the +2 ridge tweak (verts 3,7 y) back to the original geometry.

Usage: fix_bolt_winding.py file.3d [file2.3d ...]   (in-place)
"""
import struct, sys

# reference: correct (original) face cycles, bolt-local vertex ids
REF = [
    (0, 1, 2), (3, 5, 1), (5, 3, 0), (3, 6, 7), (3, 7, 8), (9, 10, 0),  # tris
    (1, 3, 6), (1, 6, 4),                       # split of original quad 1
    (0, 3, 8), (0, 8, 9),                       # split of original quad 2
]

def cycles(t):
    return {t, (t[1], t[2], t[0]), (t[2], t[0], t[1])}

REF_CYC = set()
for t in REF:
    REF_CYC |= cycles(t)

def parse(path):
    d = open(path, 'rb').read(); pos = 0
    def i16():
        nonlocal pos
        v = struct.unpack_from('>h', d, pos)[0]; pos += 2; return v
    nm = struct.unpack_from('>i', d, 0)[0]; pos = 4
    meshes = []
    for _ in range(nm):
        nv = i16()
        V = [list(struct.unpack_from('>hhh', d, pos + 6 * i)) for i in range(nv)]
        pos += 6 * nv
        F = []
        for kind in (3, 4):
            n = i16()
            for _ in range(n):
                pre = None
                if struct.unpack_from('>h', d, pos)[0] == -32768:
                    pre = d[pos:pos + 4]; pos += 4
                idxs = [i16() for _ in range(kind)]
                uv = d[pos:pos + 2 * kind]; pos += 2 * kind
                F.append([idxs, kind, pre, uv])
        meshes.append([V, F])
    return meshes

def write(meshes):
    out = bytearray(struct.pack('>i', len(meshes)))
    for V, F in meshes:
        out += struct.pack('>h', len(V))
        for v in V:
            out += struct.pack('>hhh', *v)
        for kind in (3, 4):
            fs = [f for f in F if f[1] == kind]
            out += struct.pack('>h', len(fs))
            for f in fs:
                if f[2]:
                    out += f[2]
                for i in f[0]:
                    out += struct.pack('>h', i)
                out += f[3]
    return bytes(out)

def fix(path):
    meshes = parse(path)
    stat = {'rev': 0, 'keep': 0, 'ridge': 0, 'unknown': 0}
    for V, F in meshes:
        n = len(V)
        base = 368 if n >= 379 else 0
        b0, b10 = base, base + 10
        # revert ridge tweak 3,7: y 9->7 (svd) / 291->289 (army)
        for vi in (3, 7):
            y = V[base + vi][1]
            if y in (9, 291):
                V[base + vi][1] = y - 2
                stat['ridge'] += 1
        for f in F:
            idxs = f[0]
            if not all(b0 <= i <= b10 for i in idxs):
                continue
            rel = tuple(i - base for i in idxs)
            if len(rel) != 3:
                stat['unknown'] += 1
                continue
            if rel in REF_CYC:
                stat['keep'] += 1
                continue
            if tuple(reversed(rel)) in REF_CYC:
                k = 3
                uv = f[3]
                f[0] = idxs[::-1]
                f[3] = b''.join(uv[2*(k-1-j):2*(k-1-j)+2] for j in range(k))
                stat['rev'] += 1
            else:
                stat['unknown'] += 1
                print('  !! unknown bolt face', rel, 'in', path)
    open(path, 'wb').write(write(meshes))
    print(path, '->', stat)

for p in sys.argv[1:]:
    fix(p)
