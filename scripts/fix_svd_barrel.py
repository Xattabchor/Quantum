#!/usr/bin/env python3
"""Replace the SVD barrel wedge with a slim dome-section cylinder z=55..93, bottom flush with the gas collar."""
import struct, sys

SEC = [(0, 1), (2, 1), (1, 2)]  # flat bottom y=1 (collar edge), apex y=2
ZB, ZF = 55, 93
UB, UF = 201, 205
VBANDS = [(98, 99), (99, 100), (100, 101)]
UCAP, VCAP = 203, 99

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
        wedge = [fi for fi, f in enumerate(F) if f[1] == 3 and set(f[0]) <= {138, 139, 140, 141, 198}]
        assert len(wedge) == 6, (path, wedge)
        F[:] = [f for fi, f in enumerate(F) if fi not in wedge]
        back, front = [], []
        for (x, y) in SEC:
            V.append((x, y, ZB)); back.append(len(V) - 1)
        for (x, y) in SEC:
            V.append((x, y, ZF)); front.append(len(V) - 1)

        def add(idxs, uv, kind, want_nz=None):
            nx, ny, nz = newell(V, idxs)
            if want_nz is not None:
                ok = (nz > 0) == (want_nz > 0)
            else:
                cx = sum(V[i][0] for i in idxs) / len(idxs) - 1.0
                cy = sum(V[i][1] for i in idxs) / len(idxs) - 1.3
                ok = nx * cx + ny * cy > 0
            if not ok:
                idxs = idxs[::-1]; uv = uv[::-1]
            F.append([idxs, kind, None, uvb(uv)])

        for k in range(3):
            j = (k + 1) % 3
            v0, v1 = VBANDS[k]
            add([back[k], back[j], front[j], front[k]],
                [(UB, v0), (UB, v1), (UF, v1), (UF, v0)], 4)
        add(back, [(UCAP, VCAP)] * 3, 3, want_nz=-1)
        add(front, [(UCAP, VCAP)] * 3, 3, want_nz=+1)
    open(path, 'wb').write(write(meshes))
    for V, F in meshes:
        print(path, len(V), 'v', sum(1 for f in F if f[1] == 3), 't', sum(1 for f in F if f[1] == 4), 'q')
