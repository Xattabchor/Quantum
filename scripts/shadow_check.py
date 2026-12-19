#!/usr/bin/env python3
"""shadow_check.py: визуальная самопроверка ТОЧНЫХ java-формул теней
(ShadowMap + пиксельный лукап TexturingFloors) на полу ВЫШЕ карты теней.
Выход: shadow_check.png в корне репо."""
import numpy as np
from PIL import Image

smSize = 64
wBit = 6
shShift = 20 - wBit
C = np.array([0, 0, 0])
light = np.array([500, 1000, 250], float)
light = light / np.linalg.norm(light)


def to_fp14(v):
    return np.round(v * (1 << 14)).astype(np.int64)


up = np.array([0, 1.0, 0])
right = np.cross(up, light)
right = right / np.linalg.norm(right)
up2 = np.cross(light, right)
l0 = to_fp14(light)
r0 = to_fp14(right)
u0 = to_fp14(up2)


def shuT(x, y, z):
    d = int(r0[0] * (x - C[0]) + r0[1] * (y - C[1]) + r0[2] * (z - C[2])) >> 18
    return int(d) + 128


def shvT(x, y, z):
    d = int(u0[0] * (x - C[0]) + u0[1] * (y - C[1]) + u0[2] * (z - C[2])) >> 18
    return int(d) + 128


# карта глубины: NPC-столб высотой 1500 в точке (1500,0,0)
depth = np.full((smSize, smSize), np.inf)
wpt0 = 4096 // smSize
for t in np.linspace(0, 1500, 40):
    for dx, dz in ((0, 0), (150, 0), (-150, 0), (0, 150), (0, -150)):
        px, py, pz = 1500 + dx, t, 0 + dz
        su = int(r0[0] * (px - C[0]) + r0[1] * (py - C[1]) + r0[2] * (pz - C[2])) >> 14
        sv = int(u0[0] * (px - C[0]) + u0[1] * (py - C[1]) + u0[2] * (pz - C[2])) >> 14
        tx = su // wpt0 + smSize // 2
        ty = sv // wpt0 + smSize // 2
        d = int(l0[0] * (C[0] - px) + l0[1] * (C[1] - py) + l0[2] * (C[2] - pz)) >> 14
        if 0 <= tx < smSize and 0 <= ty < smSize:
            depth[ty, tx] = min(depth[ty, tx], d)


def dp_at(tx, ty):
    su = (tx - smSize // 2) * wpt0
    sv = (ty - smSize // 2) * wpt0
    p0 = C + right * su + up2 * sv
    t = (0 - p0[1]) / light[1] if light[1] != 0 else 0
    Q = p0 + light * t
    return float(np.dot(C - Q, light))   # глубина = расстояние ОТ солнца


tmp = np.zeros((smSize, smSize))
for ty in range(smSize):
    for tx in range(smSize):
        dp = dp_at(tx, ty)
        acc = 0
        for q in range(4):
            sx2 = min(max(tx + (1 if (q & 1) else 0), 0), smSize - 1)
            sy2 = min(max(ty + (1 if q < 2 else 0), 0), smSize - 1)
            if depth[sy2, sx2] >= dp - 64:
                acc += 1
        tmp[ty, tx] = acc * 255 // 4
cov = np.zeros((smSize, smSize))
for ty in range(smSize):
    for tx in range(smSize):
        s = tmp[ty, tx] * 2
        s += tmp[ty, max(tx - 1, 0)] + tmp[ty, min(tx + 1, smSize - 1)]
        s += tmp[max(ty - 1, 0), tx] * 2 + tmp[min(ty + 1, smSize - 1), tx] * 2
        s += tmp[max(ty - 1, 0), max(tx - 1, 0)] + tmp[min(ty + 1, smSize - 1), min(tx + 1, smSize - 1)]
        s //= 10
        cov[ty, tx] = 16 + (int(s) * 239 >> 8)

# пол 8192x8192 (вдвое больше карты теней!) — вид сверху
W = 8192
img = np.full((W, W), 200, np.uint8)
for pz in range(-4096, 4096, 8):
    for px in range(-4096, 4096, 8):
        shu = shuT(px, 0, pz) << 12
        shv = shvT(px, 0, pz) << 12
        ix = (shu >> shShift) & (smSize - 1)   # как в java-лукапе
        iy = (shv >> shShift) & (smSize - 1)
        shs = int(cov[iy, ix])
        img[pz // 8 + W // 2, px // 8 + W // 2] = (200 * shs) >> 8
Image.fromarray(img).save('/home/user/Quantum/shadow_check.png')
print('saved shadow_check.png; corner px =', img[10, 10], '| free mid =', img[W // 2, 40])
dark = [(ty, tx, int(cov[ty, tx])) for ty in range(smSize) for tx in range(smSize) if cov[ty, tx] < 200]
print('dark tiles (ty,tx,cov):', dark[:20])
print('ожидание: тайл (25, 42) — проекция макушки столба (1500,1500,0)')
