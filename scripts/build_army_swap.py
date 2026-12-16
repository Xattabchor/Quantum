#!/usr/bin/env python3
"""Swap the current svd-v4a into army.3d: body (markers c0/c1) + V4a translated by OFF (marker c2), both meshes.

Usage: build_army_swap.py <body-source.3d> <v4a.3d> <out.3d>
body-source = hand-pose army with intact c0/c1/c2 markers, e.g.:
  git show 820b5d6:downloads/army.3d > /tmp/body.3d
"""
import struct, sys

C2 = b'\x80\x00\x00\x02'
BODY_V = 368
OFF = (-27, 282, 87)   # SVD space -> army space (matches original rifle bbox)

def parse(path):
    d = open(path, 'rb').read(); pos = 0
    def i16():
        nonlocal pos
        v = struct.unpack_from('>h', d, pos)[0]; pos += 2; return v
    nm = struct.unpack_from('>i', d, 0)[0]; pos = 4
    meshes = []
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

src_b, src_v, outp = sys.argv[1], sys.argv[2], sys.argv[3]
body = parse(src_b)
v4a = parse(src_v)
assert len(body) == 2 and len(v4a) == 1

out = []
for mi, (BV, BF) in enumerate(body):
    tris = [f for f in BF if f[1] == 3]
    quads = [f for f in BF if f[1] == 4]
    bt = tris[:next(i for i, f in enumerate(tris) if f[2] == C2)]
    bq = quads[:next(i for i, f in enumerate(quads) if f[2] == C2)]
    assert all(max(f[0]) < BODY_V for f in bt + bq)
    V = BV[:BODY_V]
    off = BODY_V
    NV, NF = v4a[0]
    vt = [f for f in NF if f[1] == 3]
    vq = [f for f in NF if f[1] == 4]
    V = V + [(x + OFF[0], y + OFF[1], z + OFF[2]) for (x, y, z) in NV]
    def add(fs):
        res = []
        for k, f in enumerate(fs):
            pre = C2 if k == 0 else None
            res.append([[i + off for i in f[0]], f[1], pre, f[3]])
        return res
    F = list(bt) + add(vt) + list(bq) + add(vq)
    out.append([V, F])
    tt = sum(1 for f in F if f[1] == 3)
    print(outp, f'mesh{mi}: {len(V)}v {tt}t + {len(F)-tt}q = {len(F)}f | тело {len(bt)}t+{len(bq)}q')

open(outp, 'wb').write(write(out))
