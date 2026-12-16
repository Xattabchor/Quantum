#!/usr/bin/env python3
"""Add a trigger-finger box to the rear fist in army.3d (both meshes).
Finger hugs the receiver's -x flank (arm side), tip reaches the trigger
gap (z 22..33 under the receiver). Existing faces/markers untouched; new
quads appended at the end of each mesh with a tex=0 marker (hand camo).
All coords int16 (army space).
"""
import struct, sys
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write

BASE = [(-31, 271, 6), (-29, 271, 6), (-29, 276, 6), (-31, 276, 6)]
TIP = [(-31, 268, 32), (-29, 268, 32), (-29, 272, 32), (-31, 272, 32)]
QUADS = [(0, 3, 7, 4), (3, 2, 6, 7), (2, 1, 5, 6),
         (1, 0, 4, 5), (4, 7, 6, 5), (0, 1, 2, 3)]
UV = bytes([157, 90] * 4)
MARK0 = struct.pack('>hh', -32768, 0)

meshes = parse('downloads/army.3d')
if len(meshes[0][0]) > 644:
    sys.exit('finger already present? verts=%d' % len(meshes[0][0]))
for V, F in meshes:
    v0 = len(V)
    V.extend(BASE + TIP)
    for qi, q in enumerate(QUADS):
        F.append([[v0 + i for i in q], 4, MARK0 if qi == 0 else None, UV])
open('downloads/army.3d', 'wb').write(write(meshes))
print('ok: verts', len(meshes[0][0]), 'faces', len(meshes[0][1]), len(meshes[1][1]))
