#!/usr/bin/env python3
"""Lengthen the barrel beyond the front sight (like the reference):
move the muzzle tip ring z 93 -> 105 in svd.3d, svd-v4a.3d and army.3d.
Sight faces and all UVs untouched; the 3 barrel side quads stretch.
"""
import sys
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write

MUZ = (258, 259, 260)      # V4a indices of the muzzle ring
NEWZ = 105

def fix(path, off, addz):
    meshes = parse(path)
    for V, F in meshes:
        for i in MUZ:
            vi = i + off
            x, y, z = V[vi]
            V[vi] = (x, y, NEWZ + addz)
    open(path, 'wb').write(write(meshes))
    print(path, 'ok')

fix('downloads/svd.3d', 0, 0)
fix('downloads/svd-v4a.3d', 0, 0)
fix('downloads/army.3d', 368, 87)
