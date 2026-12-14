#!/usr/bin/env python3
"""Replace gas-tube bend cards and fake-barrel cards with a neat bent tube + barrel extension."""
import struct, sys

SEC = [(0, 1), (2, 1), (1, 2)]        # barrel dome y=1..2
TUBE = [(0, 0), (2, 0), (1, 1)]       # tube dome shape, offset by ring base y
RINGS = [(51, 3), (47, 4), (37, 5)]   # (z, base y): buried in collar -> elbow -> rear
BZ = (37, 51)                         # barrel extension: rear cap at 37, front buried at 51
UB, UF = 212, 243
VBANDS = [(1, 4), (4, 7), (7, 10)]
UCAP, VCAP = 228, 6
DEL = [
 {(0, 4, 43), (0, 6, 43), (0, 6, 38)},
 {(2, 4, 41), (2, 6, 49), (2, 2, 49)},
 {(2, 3, 41), (0, -1, 41), (0, 2, 38)},
 {(2, 3, 41), (0, 2, 41), (0, -1, 41)},
 {(2, 0, 51), (2, 3, 51), (0, 2, 41)},
 {(2, 3, 41), (0, -1, 41), (0, 2, 38), (2, 0, 41)},
 {(2, 3, 41), (2, 0, 41), (0, 2, 41), (0, -1, 41)},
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

def newell(V, idxs):
    nx = ny = nz = 0.0
    for k in range(len(idxs)):
        a = V[idxs[k]]; b = V[idxs[(k + 1) % len(idxs)]]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return nx, ny, nz

def uvb(pairs):
    return bytes([b for p in pairs for b in p])

for path in sys.argv[1:]:
    meshes = parse(path)
    for V, F in meshes:
        def coords(idxs):
            return {V[i] for i in idxs}
        keep = [f for f in F if coords(f[0]) not in DEL]
        assert len(F) - len(keep) == 10, (path, len(F) - len(keep))
        F[:] = keep

        def add(idxs, uv, kind, want_nz=None, pivot=(1.0, 1.3)):
            nx, ny, nz = newell(V, idxs)
            if want_nz is not None:
                ok = (nz > 0) == (want_nz > 0)
            else:
                cx = sum(V[i][0] for i in idxs) / len(idxs) - pivot[0]
                cy = sum(V[i][1] for i in idxs) / len(idxs) - pivot[1]
                ok = nx * cx + ny * cy > 0
            if not ok:
                idxs = idxs[::-1]; uv = uv[::-1]
            F.append([idxs, kind, None, uvb(uv)])

        def ring(shape, z, base):
            out = []
            for (x, y) in shape:
                V.append((x, base + y, z)); out.append(len(V) - 1)
            return out

        barb = ring(SEC, BZ[0], 0); barf = ring(SEC, BZ[1], 0)
        for k in range(3):
            j = (k + 1) % 3
            v0, v1 = VBANDS[k]
            add([barb[k], barb[j], barf[j], barf[k]],
                [(UB, v0), (UB, v1), (UF, v1), (UF, v0)], 4, pivot=(1.0, 1.3))
        add(barb, [(UCAP, VCAP)] * 3, 3, want_nz=-1)

        tr = [ring(TUBE, z, b) for (z, b) in RINGS]
        for s in range(2):
            a, b = tr[s], tr[s + 1]
            piv = (1.0, (RINGS[s][1] + RINGS[s + 1][1]) / 2 + 0.35)
            for k in range(3):
                j = (k + 1) % 3
                v0, v1 = VBANDS[k]
                add([a[k], a[j], b[j], b[k]],
                    [(UB, v0), (UB, v1), (UF, v1), (UF, v0)], 4, pivot=piv)
        add(tr[2], [(UCAP, VCAP)] * 3, 3, want_nz=-1)
    open(path, 'wb').write(write(meshes))
    for V, F in meshes:
        print(path, len(V), 'v', sum(1 for f in F if f[1] == 3), 't', sum(1 for f in F if f[1] == 4), 'q')
