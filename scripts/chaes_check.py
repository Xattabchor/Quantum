#!/usr/bin/env python3
"""Validate the draft ChAES level and render software previews.

Checks (all must pass):
  - chaes_draft.3d re-parses with the known-good parser (repack_roadblock_atlas);
  - every index is in range, no degenerate quads/tris;
  - winding convention matches CBlock1_00.3d / checkpoint_sign_lowpoly.3d
    (right-hand normal outward, y-up) on boxy meshes;
  - budget: total <= 10000 tri-equiv, u4_sarcophagus share >= 35%;
  - config parses (CP1251), START is inside the ground mesh, WORLD_SCALE=24.

Also renders three textured backface-culled previews into chaes_draft/.
"""
import math
import os
import struct
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from repack_roadblock_atlas import parse3d  # noqa: E402

MAPDIR = os.path.join(ROOT, 'configs', 'chaes', 'gamedata', 'maps', 'chaes')
MODEL = os.path.join(MAPDIR, 'chaes_draft.3d')
ATLAS = os.path.join(MAPDIR, 'chaes_atlas.png')
CONFIG = os.path.join(ROOT, 'configs', 'chaes', 'level14.txt')
OUT_DOCS = os.path.join(ROOT, 'chaes_draft')

SCALE = 24
BUDGET = 10000
HERO_SHARE = 0.35


def fail(msg):
    print('FAIL:', msg)
    sys.exit(1)


def check(cond, msg):
    if not cond:
        fail(msg)
    print('  ok:', msg)


def normals_report(model, skip_cyl=None):
    out = {}
    skip_cyl = skip_cyl or {}
    for mi, me in enumerate(model['meshes']):
        vs = me['verts']
        cx = sum(v[0] for v in vs) / len(vs)
        cy = sum(v[1] for v in vs) / len(vs)
        cz = sum(v[2] for v in vs) / len(vs)
        regions = skip_cyl.get(mi, ())
        outward = inward = flat = 0
        for rec in me['tris'] + me['quads']:
            idx = rec[4]
            a, b, c = vs[idx[0]], vs[idx[1]], vs[idx[2]]
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            w = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2],
                 u[0] * w[1] - u[1] * w[0])
            d = vs[idx[3]] if len(idx) == 4 else c
            fc = ((a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4,
                  (a[2] + b[2] + c[2] + d[2]) / 4)
            # closed round shells (the VT-2 stack cylinder) and thin lattice
            # masts defeat the centroid test: skip faces on known axes.
            skip = False
            for scx, scz, sr in regions:
                if (fc[0] - scx) ** 2 + (fc[2] - scz) ** 2 <= sr * sr:
                    skip = True
                    break
            if skip:
                continue
            dot = n[0] * (fc[0] - cx) + n[1] * (fc[1] - cy) + n[2] * (fc[2] - cz)
            if dot > 0:
                outward += 1
            elif dot < 0:
                inward += 1
            else:
                flat += 1
        out[mi] = (outward, inward, flat)
    return out


def main():
    print('== structure ==')
    model = parse3d(MODEL)          # asserts full byte consumption
    check(len(model['meshes']) >= 8, f"meshes/rooms present: {len(model['meshes'])}")
    bad_idx = bad_deg = 0
    for mi, me in enumerate(model['meshes']):
        nv = len(me['verts'])
        for rec in me['tris'] + me['quads']:
            idx = rec[4]
            if any(i < 0 or i >= nv for i in idx):
                bad_idx += 1
            vs = [me['verts'][i] for i in idx]
            a, b, c = vs[0], vs[1], vs[2]
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            w = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2],
                 u[0] * w[1] - u[1] * w[0])
            if n == (0, 0, 0):
                bad_deg += 1
    check(bad_idx == 0, 'all indices in range')
    check(bad_deg == 0, 'no degenerate polygons')
    mats = set(rec[3] for me in model['meshes'] for rec in me['tris'] + me['quads'])
    check(mats == {0}, f'single texture slot used (materials: {sorted(mats)})')

    print('== winding convention ==')
    cal = parse3d(os.path.join(ROOT, 'CBlock1_00.3d'))
    rep = normals_report(cal)
    outward, inward, _ = rep[0]
    check(outward == 10 and inward == 0,
          f'CBlock1_00 calibration outward={outward} inward={inward}')
    # axis regions (file coords, post-mirror): VT-2 stack cylinder, big crane
    # mast + jib band, small crane, lighting mast
    rep = normals_report(model, skip_cyl={1: [(12500, 1900, 560), (9900, -2400, 260),
                                              (13800, -2600, 240), (11000, -1900, 200)]})
    # non-convex meshes (mast, buttresses) lower the centroid-test share;
    # wrong windings land near 0-25%, so 0.72 still discriminates cleanly.
    # index map follows the emit order: ground, u4, u1, u2_u3, vent, cooling,
    # admin, checkpoint, fence, misc, portals (last = engine room links).
    boxy = {1: 'u4_sarcophagus', 2: 'u1_block', 3: 'u2_u3', 6: 'admin', 7: 'checkpoint'}
    for mi, name in boxy.items():
        o, i_, _ = rep[mi]
        share = o / max(1, o + i_)
        check(share >= 0.72, f'{name}: outward normals {o}/{o + i_} ({share:.0%})')

    print('== budget ==')
    total = 0
    per = {}
    for mi, me in enumerate(model['meshes']):
        t = len(me['tris']) + 2 * len(me['quads'])
        per[mi] = t
        total += t
    hero = per[1]   # u4_sarcophagus (mesh order: ground=0, u4=1, ...)
    check(total <= BUDGET, f'total tri-equiv {total} <= {BUDGET}')
    check(hero / total >= HERO_SHARE,
          f'hero share {hero}/{total} = {hero / total:.0%} >= {HERO_SHARE:.0%}')

    print('== config ==')
    raw = open(CONFIG, 'rb').read()
    txt = raw.decode('cp1251')
    check(txt.startswith('//'), 'config is CP1251 text')
    keys = {}
    for line in txt.replace('\r', '').split('\n'):
        if '=' in line and not line.startswith('//'):
            k, v = line.split('=', 1)
            keys[k.strip()] = v.strip()
    check(keys.get('WORLD_MODEL', '').endswith('chaes_draft.3d'), 'WORLD_MODEL points at the draft')
    check(',' not in keys.get('WORLD_TEXTURE', ''), 'WORLD_TEXTURE: single texture slot')
    check(keys.get('WORLD_SCALE') == '24', 'WORLD_SCALE=24')
    check(keys.get('WEATHER') == 'RAIN', 'WEATHER=RAIN')
    sx, sy, sz = (int(v) for v in keys['START'].rstrip(';').split(','))
    # Engine calcPart semantics: point on a mesh polygon or inside a mesh
    # room-box (xz within mesh bbox, y within [miny,maxy]).
    ok = False
    for me in model['meshes']:
        vs = me['verts']
        if (min(v[0] for v in vs) * SCALE <= sx <= max(v[0] for v in vs) * SCALE
                and min(v[2] for v in vs) * SCALE <= sz <= max(v[2] for v in vs) * SCALE
                and min(v[1] for v in vs) * SCALE <= sy <= max(v[1] for v in vs) * SCALE):
            ok = True
            break
    check(ok, f'START ({sx},{sy},{sz}) resolves to a room (calcPart box test)')

    print('== previews ==')
    atlas = Image.open(ATLAS).convert('RGB')
    for name, cam, target, fov in (
            ('preview_overview', (26000, 10500, -21000), (9500, 1300, 0), 1.15),
            ('preview_sarcophagus', (9900, 300, -12500), (10500, 1300, 300), 1.05),
            ('preview_road', (-11800, 550, -3150), (9500, 900, -2200), 1.1)):
        img = render(model, atlas, cam, target, fov)
        path = os.path.join(OUT_DOCS, name + '.png')
        img.save(path)
        print('  written:', path)

    print('CHAES_CHECK PASS')


# ------------------------------------------------------------- renderer ----

def render(model, atlas, cam, target, fov, w=800, h=520):
    cam = tuple(float(c) for c in cam)
    fwd = norm((target[0] - cam[0], target[1] - cam[1], target[2] - cam[2]))
    right = norm(cross(fwd, (0, 1, 0)))
    up = cross(right, fwd)
    img = Image.new('RGB', (w, h), (150, 153, 158))
    px = img.load()
    light = norm((-0.5, 0.8, -0.6))
    f = fov * w
    tris = []
    for me in model['meshes']:
        vs = me['verts']
        for rec in me['tris'] + me['quads']:
            idx, uv = rec[4], rec[5]
            a, b, c = vs[idx[0]], vs[idx[1]], vs[idx[2]]
            n = norm(cross((b[0] - a[0], b[1] - a[1], b[2] - a[2]),
                           (c[0] - a[0], c[1] - a[1], c[2] - a[2])))
            fc = [sum(vs[i][k] for i in idx) / len(idx) for k in range(3)]
            to_cam = (cam[0] - fc[0], cam[1] - fc[1], cam[2] - fc[2])
            if n[0] * to_cam[0] + n[1] * to_cam[1] + n[2] * to_cam[2] <= 0:
                continue                      # engine convention: outward = front
            shade = 0.55 + 0.45 * max(0.0, n[0] * light[0] + n[1] * light[1] + n[2] * light[2])
            pts, uvs = [], []
            zc_all = []
            for vi, ui in zip(idx, (0, 1, 2, 3) if len(idx) == 4 else (0, 1, 2)):
                rel = (vs[vi][0] - cam[0], vs[vi][1] - cam[1], vs[vi][2] - cam[2])
                zc = rel[0] * fwd[0] + rel[1] * fwd[1] + rel[2] * fwd[2]
                if zc < 1:
                    zc = 1
                xc = rel[0] * right[0] + rel[1] * right[1] + rel[2] * right[2]
                yc = rel[0] * up[0] + rel[1] * up[1] + rel[2] * up[2]
                pts.append((w / 2 + f * xc / zc, h / 2 - f * yc / zc, zc))
                uvs.append((uv[2 * ui], uv[2 * ui + 1]))
                zc_all.append(zc)
            zavg = sum(zc_all) / len(zc_all)
            tris.append((zavg, pts, uvs, shade))
    tris.sort(key=lambda t: -t[0])
    for zavg, pts, uvs, shade in tris:
        fog_t = min(0.55, 1.0 - math.exp(-zavg / 45000.0))   # light haze like the photo
        n = 3 if len(pts) == 3 else 4
        for tri in ((0, 1, 2),) if n == 3 else ((0, 1, 2), (0, 2, 3)):
            raster_tri(px, w, h, [pts[t] for t in tri], [uvs[t] for t in tri], atlas, shade, fog_t)
    return img


def norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / l, v[1] / l, v[2] / l)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def raster_tri(px, w, h, pts, uvs, atlas, shade, fog_t=0.0):
    (x0, y0, _), (x1, y1, _), (x2, y2, _) = pts
    det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(det) < 1e-9:
        return
    xmin = max(0, int(min(x0, x1, x2)))
    xmax = min(w - 1, int(max(x0, x1, x2)) + 1)
    ymin = max(0, int(min(y0, y1, y2)))
    ymax = min(h - 1, int(max(y0, y1, y2)) + 1)
    aw, ah = atlas.size
    ap = atlas.load()
    for y in range(ymin, ymax + 1):
        for x in range(xmin, xmax + 1):
            l0 = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / det
            l1 = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / det
            l2 = 1.0 - l0 - l1
            if l0 < 0 or l1 < 0 or l2 < 0:
                continue
            u = l0 * uvs[0][0] + l1 * uvs[1][0] + l2 * uvs[2][0]
            v = l0 * uvs[0][1] + l1 * uvs[1][1] + l2 * uvs[2][1]
            # engine mapping: texel = uv_byte * size >> 8
            tx = min(aw - 1, int(u * aw) >> 8)
            ty = min(ah - 1, int(v * ah) >> 8)
            r, g, b = ap[tx, ty]
            r, g, b = r * shade, g * shade, b * shade
            if fog_t > 0:
                r = r * (1 - fog_t) + 150 * fog_t
                g = g * (1 - fog_t) + 153 * fog_t
                b = b * (1 - fog_t) + 161 * fog_t
            px[x, y] = (int(r), int(g), int(b))


if __name__ == '__main__':
    main()
