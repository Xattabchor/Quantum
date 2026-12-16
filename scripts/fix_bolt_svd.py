#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fix: 'затвор исчезает при взгляде прямо' — bolt must stay visible at any angle.

Changes ONLY the bolt group (verts 0..10 in svd space):
  1) Split the two warped wall quads [0,9,8,3] and [1,3,6,4] into explicit
     triangles (a,b,c)+(a,c,d) — same verts, same UVs, same winding. Kills the
     quad-split diagonal pathologies in the software painter.
  2) Raise the ridge verts 3 and 7 (2,7,z) by +2 -> (2,9,z): the chrome band
     gets taller and sits proud of the receiver top line (y=8), so it can never
     collapse to a sub-pixel sliver at broadside.
Everything else (all other verts, faces, UVs, markers, atlas) untouched.

Usage: fix_bolt_svd.py file.3d [file2.3d ...]   (in-place)
  army.3d is auto-detected: bolt verts = 368+0..368+10 in each mesh.
"""
import struct, sys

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
    changed = {'ridge': 0, 'split': 0}
    for V, F in meshes:
        n = len(V)
        base = 368 if n >= 379 else 0     # army.3d has the SVD at offset 368
        b0, b10 = base, base + 10
        # 2) ridge verts 3,7 (svd idx) -> +2 in y (svd y=7, army y=7+282)
        for vi in (3, 7):
            if V[base + vi][1] in (7, 289):
                V[base + vi][1] += 2
                changed['ridge'] += 1
        # 1) split bolt wall quads into tris
        quads = [f for f in F if f[1] == 4]
        tris = [f for f in F if f[1] == 3]
        new_quads = []
        for f in quads:
            idxs = f[0]
            if all(b0 <= i <= b10 for i in idxs) and len(idxs) == 4:
                # (a,b,c,d) -> (a,b,c) + (a,c,d); uv bytes: a(0,1) b(2,3) c(4,5) d(6,7)
                a, b, c, d = idxs
                uva, uvb, uvc, uvd = f[3][0:2], f[3][2:4], f[3][4:6], f[3][6:8]
                t1 = [[a, b, c], 3, f[2], uva + uvb + uvc]
                t2 = [[a, c, d], 3, None, uva + uvc + uvd]
                tris += [t1, t2]
                changed['split'] += 1
            else:
                new_quads.append(f)
        # rebuild F: tris (original order + appended splits) then quads
        F[:] = tris + new_quads
    open(path, 'wb').write(write(meshes))
    print(path, '->', changed)

for p in sys.argv[1:]:
    fix(p)
