#!/usr/bin/env python3
"""Re-texture the gas collar block onto the blued-steel island (hi-poly look)."""
import struct, sys

UB0, UB1 = 212, 243   # island u span: z=49..55
V0, V1 = 1, 10        # island v span: y=6..0
TARGETS = [
 {(2, 6, 49), (0, 1, 49), (2, 2, 49)},
 {(0, 1, 49), (2, 2, 49), (2, 3, 49)},
 {(2, 2, 49), (2, 1, 55), (2, 0, 55), (2, 0, 49)},
 {(2, 6, 49), (2, 2, 49), (2, 3, 55), (2, 1, 55)},
 {(2, 0, 49), (0, 1, 49), (2, 2, 49), (2, 3, 49)},
 {(2, 1, 55), (0, 1, 55), (2, 0, 55), (2, 3, 55)},
 {(2, 0, 55), (2, 0, 49), (0, 1, 49), (0, 1, 55)},
 {(2, 6, 49), (0, 1, 49), (0, 1, 55), (2, 3, 55)},
]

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

def uv_at(x, y, z):
    u = UB0 + round((z - 49) / 6 * (UB1 - UB0))
    v = V0 + round((6 - y) / 6 * (V1 - V0))
    return min(max(u, 0), 255), min(max(v, 0), 255)

for path in sys.argv[1:]:
    meshes = parse(path)
    for V, F in meshes:
        n = 0
        for f in F:
            if {V[i] for i in f[0]} in TARGETS:
                pairs = [uv_at(*V[i]) for i in f[0]]
                f[3] = bytes([b for p in pairs for b in p])
                n += 1
        assert n == 8, (path, n)
    open(path, 'wb').write(write(meshes))
    print(path, 'перетекстурировано граней: 8')
