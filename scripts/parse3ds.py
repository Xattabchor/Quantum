#!/usr/bin/env python3
"""Minimal 3DS chunk parser: objects with verts, faces, uvs."""
import struct, sys

def parse3ds(path):
    d = open(path, 'rb').read()
    objs = []

    def chunk(pos, end):
        while pos + 6 <= end:
            cid, clen = struct.unpack_from('<HI', d, pos)
            if clen < 6:
                return
            body, nextp = pos + 6, pos + clen
            yield cid, body, nextp
            pos = nextp

    def walk(pos, end, name=None):
        for cid, body, nextp in chunk(pos, end):
            if cid == 0x4000:  # named object
                z = d.index(b'\0', body)
                n = d[body:z].decode('latin1')
                walk(z + 1, nextp, n)
            elif cid == 0x4100:  # tri-mesh
                o = {'name': name, 'verts': [], 'faces': [], 'uv': []}
                for c2, b2, e2 in chunk(body, nextp):
                    if c2 == 0x4110:
                        n = struct.unpack_from('<H', d, b2)[0]
                        o['verts'] = [struct.unpack_from('<3f', d, b2 + 2 + 12 * i) for i in range(n)]
                    elif c2 == 0x4120:
                        n = struct.unpack_from('<H', d, b2)[0]
                        o['faces'] = [struct.unpack_from('<4H', d, b2 + 2 + 8 * i) for i in range(n)]
                    elif c2 == 0x4140:
                        n = struct.unpack_from('<H', d, b2)[0]
                        o['uv'] = [struct.unpack_from('<2f', d, b2 + 2 + 8 * i) for i in range(n)]
                objs.append(o)
            else:
                if cid in (0x4D4D, 0x3D3D, 0x4100, 0xB000):
                    walk(body, nextp, name)

    walk(0, len(d))
    return objs

if __name__ == '__main__':
    for o in parse3ds(sys.argv[1]):
        v = o['verts']
        if not v:
            print(o['name'], 'no verts'); continue
        xs = [p[0] for p in v]; ys = [p[1] for p in v]; zs = [p[2] for p in v]
        print(f"{o['name']!r}: {len(v)}v {len(o['faces'])}f uv={len(o['uv'])} "
              f"x {min(xs):.2f}..{max(xs):.2f} y {min(ys):.2f}..{max(ys):.2f} z {min(zs):.2f}..{max(zs):.2f}")
