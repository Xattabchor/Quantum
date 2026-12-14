#!/usr/bin/env python3
"""Replace the SVD barrel wedge (flat blade, 5 tris) with a uniform hexagonal cylinder z=55..93."""
import struct, sys

HEX = [(0, 1), (0, 2), (1, 3), (2, 2), (2, 1), (1, 0)]  # cross-section (x, y)
ZB, ZF = 55, 93
UVB = [(248, 184), (250, 184)]
UVF = [(245, 90), (249, 90), (253, 90)]
UVC = [(172, 40), (172, 51), (224, 51), (224, 43)]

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
        for (x, y) in HEX:
            V.append((x, y, ZB)); back.append(len(V) - 1)
        for (x, y) in HEX:
            if (x, y, ZF) == (0, 2, 93):
                front.append(139)  # reuse existing muzzle vert
            else:
                V.append((x, y, ZF)); front.append(len(V) - 1)

        def add(idxs, uv, want_nz=None):
            nx, ny, nz = newell(V, idxs)
            if want_nz is not None:
                ok = (nz > 0) == (want_nz > 0)
            else:
                cx = sum(V[i][0] for i in idxs) / len(idxs) - 1.0
                cy = sum(V[i][1] for i in idxs) / len(idxs) - 1.5
                ok = nx * cx + ny * cy > 0
            if not ok:
                idxs = idxs[::-1]; uv = uv[::-1]
            F.append([idxs, 4, None, uvb(uv)])

        for k in range(6):
            j = (k + 1) % 6
            add([back[k], back[j], front[j], front[k]], [UVB[k % 2], UVB[j % 2], UVF[j % 3], UVF[k % 3]])
        add([back[0], back[1], back[2], back[3]], UVC, want_nz=-1)
        add([back[0], back[3], back[4], back[5]], UVC, want_nz=-1)
        add([front[0], front[1], front[2], front[3]], UVC, want_nz=+1)
        add([front[0], front[3], front[4], front[5]], UVC, want_nz=+1)
    open(path, 'wb').write(write(meshes))
    for V, F in meshes:
        print(path, len(V), 'v', sum(1 for f in F if f[1] == 3), 't', sum(1 for f in F if f[1] == 4), 'q')
