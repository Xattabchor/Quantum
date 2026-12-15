#!/usr/bin/env python3
"""Развёртка трёх текстур (ствол, муфта, мушка) на три группы граней.
Старый остров (212..243, 1..10) делится: ствол -> (0..120, 80..88),
муфта -> (172..252, 80..132), мушка -> (12..36, 92..124). Только UV этих
граней; координаты вершин и все остальные грани не тронуты."""
import sys
_SAVE = sys.argv[1:]
sys.argv = sys.argv[:1]
sys.path.insert(0, 'scripts')
from drop_zero_faces import parse, write

OLD = (212, 243, 1, 10)
BOXES = {
    'stvol':  (250, 256, 88, 183),   # оригинальный вертикальный стрип
    'mufta':  (170, 246, 155, 180),  # оригинальный цилиндр
    'mushka': (168, 193, 175, 192),  # оригинальный кронштейн
}
SWAP_UV = {'stvol': True, 'mufta': False, 'mushka': False}  # ствол: u<->v
SIGHT = [
 {(2,3,88),(2,-1,88),(2,1,90)}, {(2,3,88),(2,1,90),(0,1,90)},
 {(2,3,88),(0,1,90),(2,-1,88)}, {(2,-1,88),(0,1,90),(2,1,90)},
 {(2,6,90),(0,7,89),(2,6,89)}, {(2,6,90),(0,7,89),(0,3,90)},
 {(0,7,89),(0,3,90),(2,3,88)}, {(0,7,89),(2,3,88),(2,6,89)},
 {(0,3,90),(2,6,89),(2,3,88),(2,6,90)},
]
COLLAR = [
 {(2,6,49),(0,1,49),(2,2,49)}, {(0,1,49),(2,2,49),(2,3,49)},
 {(2,2,49),(2,1,55),(2,0,55),(2,0,49)}, {(2,6,49),(2,2,49),(2,3,55),(2,1,55)},
 {(2,0,49),(0,1,49),(2,2,49),(2,3,49)}, {(2,1,55),(0,1,55),(2,0,55),(2,3,55)},
 {(2,0,55),(2,0,49),(0,1,49),(0,1,55)}, {(2,6,49),(0,1,49),(0,1,55),(2,3,55)},
]

def fix(path, dx=0, dy=0, dz=0):
    sight = [{(x+dx, y+dy, z+dz) for x, y, z in t} for t in SIGHT]
    collar = [{(x+dx, y+dy, z+dz) for x, y, z in t} for t in COLLAR]
    meshes = parse(path)
    n = {'stvol': 0, 'mufta': 0, 'mushka': 0}
    for V, F in meshes:
        for f in F:
            idxs, kind, pre, uvb = f
            uvs = [(uvb[2*k], uvb[2*k+1]) for k in range(kind)]
            if not all(OLD[0] <= u <= OLD[1] and OLD[2] <= v <= OLD[3] for u, v in uvs):
                continue
            coords = {V[i] for i in idxs}
            if coords in sight:
                g = 'mushka'
            elif coords in collar:
                g = 'mufta'
            else:
                g = 'stvol'
            bx0, bx1, by0, by1 = BOXES[g]
            nu = b''
            for u, v in uvs:
                if SWAP_UV[g]:
                    u, v = v, u
                    u2 = (u - OLD[2]) / (OLD[3] - OLD[2]) * (bx1 - bx0) + bx0
                    v2 = (v - OLD[0]) / (OLD[1] - OLD[0]) * (by1 - by0) + by0
                else:
                    u2 = (u - OLD[0]) / (OLD[1] - OLD[0]) * (bx1 - bx0) + bx0
                    v2 = (v - OLD[2]) / (OLD[3] - OLD[2]) * (by1 - by0) + by0
                nu += bytes([max(0, min(255, int(round(u2)))), max(0, min(255, int(round(v2))))])
            f[3] = nu
            n[g] += 1
    open(path, 'wb').write(write(meshes))
    print(path, n)

for arg in _SAVE:
    if '@' in arg:
        p, off = arg.split('@')
        dx, dy, dz = (int(v) for v in off.split(','))
        fix(p, dx, dy, dz)
    else:
        fix(arg)
