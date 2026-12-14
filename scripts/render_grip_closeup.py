#!/usr/bin/env python3
"""Closeup render of army grip/fist area from the side."""
import sys
sys.path.insert(0, 'scripts')
import numpy as np
src = open('scripts/render_barrel_tex.py').read().split('render((')[0]
src = src.replace('faces = [fc for fc in F if 45 <= min(V[i][2] for i in fc[0]) and max(V[i][2] for i in fc[0]) <= 96]',
                  'faces = list(F)')
src = src.replace('W = H = 1200', 'W = H = 800')
exec(src)
from drop_zero_faces import parse
meshes = parse('downloads/army.3d')
V = [v for m in meshes for v in m[0]]
F = []
off = len(meshes[0][0])
for mi, m in enumerate(meshes):
    for f in m[1]:
        F.append([[i + (0 if mi == 0 else off) for i in f[0]], f[1], f[2], f[3]])
TGT = np.array([-26.0, 270.0, 14.0])
render((-140, 272, 14), '/tmp/grip_side.png')
