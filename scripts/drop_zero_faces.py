#!/usr/bin/env python3
"""Drop zero-area (degenerate) faces from .3d files; preserve all other bytes (verts, UVs, order)."""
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

def area(V, idxs):
    a = V[idxs[0]]; s = 0.0
    for k in range(1, len(idxs) - 1):
        b = V[idxs[k]]; c = V[idxs[k + 1]]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        s += (cx * cx + cy * cy + cz * cz) ** 0.5 / 2
    return s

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

for path in sys.argv[1:]:
    ms = parse(path)
    dropped = 0
    for V, F in ms:
        keep = []
        for f in F:
            if len(set(f[0])) < f[1] or area(V, f[0]) < 1e-6:
                print(path, 'drop k%d idx=%s area=%.4f' % (f[1], f[0], area(V, f[0])))
                dropped += 1
            else:
                keep.append(f)
        F[:] = keep
    open(path, 'wb').write(write(ms))
    print(path, 'dropped', dropped)
