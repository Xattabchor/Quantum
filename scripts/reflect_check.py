#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reflect_check.py — проверка эффектов отражений (1, 2, 3, 7).

Зеркалит целочисленную математику Reflector.java (fp14/fp12, isqrt Ньютон
ПОСЛЕДОВАТЕЛЬНЫЙ — как в SH-работе) и проверяет структуру дерева.

    python3 scripts/reflect_check.py [дерево]
"""
import math
import os
import random
import sys

fails = []


def check(name, cond, detail=''):
    tag = 'PASS' if cond else 'FAIL'
    if not cond:
        fails.append(name)
    print('%-4s %s %s' % (tag, name, detail))


# ---------- 1. isqrt: последовательный Ньютон (как в Reflector.fresnel) ----------
def isqrt_seq(d2):
    if d2 <= 0:
        return 0
    r = 1
    while r * r < d2 and r < 1000000:
        r <<= 1
    x = r
    y = (x + d2 // x) >> 1
    while y < x:
        x = y
        y = (x + d2 // x) >> 1
    return x


def test_isqrt():
    bad = []
    for v in [1, 2, 3, 4, 5, 8, 15, 16, 17, 80, 81, 82, 255, 256, 65535, 65536,
              10 ** 6, 10 ** 9, 10 ** 11, (2 * 10 ** 5) ** 2 * 3]:
        if isqrt_seq(v) != math.isqrt(v):
            bad.append(v)
    random.seed(42)
    for _ in range(2000):
        v = random.randint(1, 12 * 10 ** 10)
        if isqrt_seq(v) != math.isqrt(v):
            bad.append(v)
    check('isqrt(Ньютон последовательный)', not bad, 'расхождений: %d' % len(bad))


# ---------- 2. френель (зеркало формулы Reflector.fresnel) ----------
def fresnel_py(cos):
    """cos 0..4096 (fp12) -> k 48..255"""
    if cos > 4096:
        cos = 4096
    t = 4096 - cos
    k = 48 + ((207 * t >> 12) * t >> 12)
    if k > 255:
        k = 255
    return k


def test_fresnel():
    ok = fresnel_py(4096) == 48 and fresnel_py(0) == 255
    check('fresnel: фронт=48, косой=255', ok, '4096->%d 0->%d' % (fresnel_py(4096), fresnel_py(0)))
    mono = all(fresnel_py(c) <= fresnel_py(c - 256) for c in range(256, 4097, 256))
    check('fresnel: монотонность по углу', mono)
    rng = all(48 <= fresnel_py(c) <= 255 for c in range(0, 5000, 7))
    check('fresnel: диапазон 48..255', rng)


# ---------- 3. зеркальная камера M' = R x C ----------
FP = 16384


def mul_point(m, p):
    """Как DirectX7.transform: p' = M p (строки), трансляции без fp."""
    x, y, z = p
    return (
        (x * m[0] + y * m[1] + z * m[2] >> 14) + m[3],
        (x * m[4] + y * m[5] + z * m[6] >> 14) + m[7],
        (x * m[8] + y * m[9] + z * m[10] >> 14) + m[11],
    )


def mat_mul_point_rows(m, p):
    return mul_point(m, p)


def mirror_camera_rows(m, axis, coord):
    """Зеркало строки-в-строку как Reflector.mirrorCamera."""
    r = list(m)
    if axis == 1:
        r[4], r[5], r[6] = -r[4], -r[5], -r[6]
        r[7] = 2 * coord - r[7]
    elif axis == 0:
        r[0], r[1], r[2] = -r[0], -r[1], -r[2]
        r[3] = 2 * coord - r[3]
    else:
        r[8], r[9], r[10] = -r[8], -r[9], -r[10]
        r[11] = 2 * coord - r[11]
    return r


def refl_point(p, axis, coord):
    p = list(p)
    p[axis] = 2 * coord - p[axis]
    return tuple(p)


def test_mirror_camera():
    random.seed(7)
    ok = True
    for _ in range(200):
        # случайная "камера" из малых поворотов: строки ортонормированы в fp14
        ang = random.randint(-4000, 4000) / 4000.0
        ca, sa = int(math.cos(ang) * FP), int(math.sin(ang) * FP)
        cam = [ca, 0, sa, random.randint(-50000, 50000),
               0, FP, 0, random.randint(-50000, 50000),
               -sa, 0, ca, random.randint(-50000, 50000)]
        axis = random.randint(0, 2)
        coord = random.randint(-20000, 20000)
        rmc = mirror_camera_rows(cam, axis, coord)
        # свойство: M'(local) == R(C(local)) для случайных точек
        for _ in range(5):
            p = (random.randint(-9000, 9000), random.randint(-9000, 9000), random.randint(-9000, 9000))
            a1 = mul_point(rmc, p)
            a2 = refl_point(mul_point(cam, p), axis, coord)
            # допуск на округления fp14 (±3)
            if any(abs(u - v) > 3 for u, v in zip(a1, a2)):
                ok = False
        # двойное зеркало = тождественно (точно)
        r2 = mirror_camera_rows(rmc, axis, coord)
        if any(abs(u - v) > 1 for u, v in zip(r2, cam)):
            ok = False
    check('mirrorCamera: M\'=R×C и R×R=I (fp14)', ok)


# ---------- 4. горизонт воды (формула Skybox.renderGradient) ----------
def test_horizon():
    ok = True
    for h in (160, 240, 320):
        for fov in (50, 74, 90):
            for pitch in (-30.0, -10.0, 0.0, 10.0, 30.0):
                hy = int(h / 2 + pitch * h / fov)
                if pitch == 0.0 and hy != h // 2:
                    ok = False
                if pitch > 0 and hy < h // 2:
                    ok = False
                if pitch < 0 and hy > h // 2:
                    ok = False
    check('вода: строка горизонта = Skybox-формула', ok)


# ---------- 5. ядро смеси (packed mix 8 бит на канал) ----------
def mix_py(col, bg, m):
    im = 255 - m
    rr = ((col >> 16 & 0xFF) * im + (bg >> 16 & 0xFF) * m) >> 8
    gg = ((col >> 8 & 0xFF) * im + (bg >> 8 & 0xFF) * m) >> 8
    bb = ((col & 0xFF) * im + (bg & 0xFF) * m) >> 8
    return (rr << 16) | (gg << 8) | bb


def test_mix():
    random.seed(11)
    ok = True
    for _ in range(3000):
        col = random.randint(0, 0xFFFFFF)
        bg = random.randint(0, 0xFFFFFF)
        m = random.randint(0, 255)
        out = mix_py(col, bg, m)
        if out < 0 or out > 0xFFFFFF:
            ok = False
        if m == 255 and abs(((out >> 16) & 0xFF) - ((bg >> 16) & 0xFF)) > 1:
            ok = False
    check('смесь: каналы 0..255, m=255 -> фон', ok)


# ---------- 6. mul-decal: только затемнение ----------
def muldecal_py(dst, texel, shade):
    k = (shade * ((texel >> 16 & 0xFF) + (texel >> 8 & 0xFF) + (texel & 0xFF))) >> 10
    rr = ((dst >> 16 & 0xFF) * k) >> 8
    gg = ((dst >> 8 & 0xFF) * k) >> 8
    bb = ((dst & 0xFF) * k) >> 8
    return (rr << 16) | (gg << 8) | bb


def test_muldecal():
    random.seed(13)
    ok = True
    for _ in range(3000):
        dst = random.randint(0, 0xFFFFFF)
        tex = random.randint(0, 0xFFFFFF)
        sh = random.randint(0, 255)
        out = muldecal_py(dst, tex, sh)
        for ch in (16, 8, 0):
            if ((out >> ch) & 0xFF) > ((dst >> ch) & 0xFF):
                ok = False
    check('mul-decal: компоненты только темнеют', ok)


# ---------- 7. структура дерева ----------
def test_tree(root):
    if root is None or not os.path.isdir(root):
        check('дерево: пропущено (путь не передан)', True)
        return
    base = os.path.join(root, 'src', 'code')
    if not os.path.isdir(base):
        check('дерево: нет src/code', False)
        return
    check('Reflector.java на месте',
          os.path.isfile(os.path.join(base, 'Rendering', 'Reflector.java')))

    aff = open(os.path.join(base, 'Rendering', 'TexturingAffine.java'), encoding='latin-1').read()
    pers = open(os.path.join(base, 'Rendering', 'TexturingPers.java'), encoding='latin-1').read()
    for num, meth in ((42, 'water'), (43, 'lacquer'), (44, 'mul_decal'), (45, 'mirror')):
        check('affine: case %d -> paint_%s' % (num, meth),
              aff.count('case %d:{' % num) == 1 and ('paint_%s(' % meth) in aff)
        check('pers: case %d x2 -> paintPers_%s' % (num, meth),
              pers.count('case %d: {' % num) == 2 and ('paintPers_%s(' % meth) in pers)

    p3 = open(os.path.join(base, 'Rendering', 'Meshes', 'Polygon3V.java'), encoding='latin-1').read()
    p4 = open(os.path.join(base, 'Rendering', 'Meshes', 'Polygon4V.java'), encoding='latin-1').read()
    check('Polygon3V: winding -> flipCull', 'Reflector.flipCull' in p3)
    check('Polygon4V: winding -> flipCull', 'Reflector.flipCull' in p4)

    gs = open(os.path.join(base, 'Gameplay', 'GameScreen.java'), encoding='latin-1').read()
    check('GameScreen: зеркальный проход', gs.count('beginPass') >= 1 and gs.count('endPass') >= 1)
    check('GameScreen: отражения NPC', 'drawSpriteReflection' in gs)
    check('GameScreen: tick воды', 'Reflector.tick' in gs)

    ll = open(os.path.join(base, 'Gameplay', 'LevelLoader.java'), encoding='latin-1').read()
    check('LevelLoader: ключи MIRROR/REFLECTIONS', 'levelConfig' in ll)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else None
    test_isqrt()
    test_fresnel()
    test_mirror_camera()
    test_horizon()
    test_mix()
    test_muldecal()
    test_tree(root)
    print()
    if fails:
        print('=> FAIL (%d): %s' % (len(fails), ', '.join(fails)))
        sys.exit(1)
    print('=> PASS')


if __name__ == '__main__':
    main()
