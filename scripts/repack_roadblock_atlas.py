#!/usr/bin/env python3
"""Repack roadblock_barbedwire_atlas.png (512x512) into compact per-model
256x256 atlases and remap UV bytes of both roadblock .3d models.

Motivation
----------
texel = uv_byte * size / 256 in the engine (software rasterizer steps
`size(au,..) * w >> 8` and samples `img[av * w + au]`, img[0] top-left, so
v=0 is the top of the texture). The old 512x512 atlas wasted memory on the
software path (RawImage stores one int per texel: 4 MB vs 1 MB at 256x256,
huge for a J2ME heap) and its lower half was never sampled.

Measured UV usage of the old atlas (texel = 2 * byte):
  - hedgehog faces (48 quads, both models): bytes u=0..63, v=0..63
    -> texels (0..126, 0..126) of the rust quadrant.
  - spiral wire (256 quads): u=128..254, v=8..27
    -> texels (256..508, 16..54) of the wire quadrant (39-row strip).
  - straight card (2 quads, no-coil): u=128..254, v=0..127
    -> texels (256..508, 0..254) of the wire quadrant (253x255).

Outputs (written to --out, inputs are never modified):
  - roadblock_barbedwire_atlas.png        256x256, lossless for the spiral:
    rust 127x127 at (0,0), wire strip 253x39 at (0,127).
  - roadblock_barbedwire-no-coil_atlas.png 256x256 for the straight variant:
    rust 2:1 nearest downsample 64x64 at (0,0), card wire 253x191 at (0,64)
    (uniform nearest vertical resample, factor 127/95; strand layout kept).
  - remapped .3d models with every other byte unchanged.

Verification (runs automatically, fails loudly):
  - mesh/vertex/index structure of the outputs equals the inputs;
  - every polygon corner samples the same texel content as before
    (exact for the spiral and for no-coil corners; the no-coil card interior
    is the documented nearest resample);
  - per-polygon UV remap is affine with uniform per-axis scale (no warps);
  - before/after preview renders are written for eyeballing.

Requires Pillow: pip install pillow

This is a one-shot migration tool: its inputs are the pre-repack files
(512x512 atlas and the original UV bytes, e.g. commit d31bb0f — extract with
`git show d31bb0f:roadblock_barbedwire_atlas.png`). It refuses to run on an
already-repacked atlas (size check) and re-verifies content equality for
every corner, so a second run on remapped inputs fails loudly.
"""
import argparse
import os
import struct
import sys

from PIL import Image

OLD_W = 512
NEW = 256


# ---------------------------------------------------------------- .3d format

def parse3d(path):
    """Parse a Quantum .3d file, recording UV byte offsets per polygon.

    Returns dict with raw bytes, meshes, and per-polygon UV record:
    (mesh_index, kind, poly_index, material, verts, uvs, uv_offsets).
    """
    d = open(path, 'rb').read()
    off = 0

    def ri(n):
        nonlocal off
        v = struct.unpack_from(('>h' if n == 2 else '>i'), d, off)[0]
        off += n
        return v

    meshes = []
    polys = []
    nmeshes = ri(4)
    for mi in range(nmeshes):
        nv = ri(2)
        verts = [(ri(2), ri(2), ri(2)) for _ in range(nv)]
        entry = {'verts': verts, 'tris': [], 'quads': []}
        for kind, n in (('tris', 3), ('quads', 4)):
            count = ri(2)
            mat = 0
            for pi in range(count):
                va = ri(2)
                if va == -32768:
                    mat = ri(2)
                    va = ri(2)
                idx = [va] + [ri(2) for _ in range(n - 1)]
                uv_offsets = list(range(off, off + 2 * n))
                uvs = list(d[off:off + 2 * n])
                off += 2 * n
                rec = (mi, kind, pi, mat, idx, uvs, uv_offsets)
                entry[kind].append(rec)
                polys.append(rec)
        meshes.append(entry)
    assert off == len(d), f'{path}: parsed {off} of {len(d)} bytes'
    return {'raw': d, 'meshes': meshes, 'polys': polys}


def check_same_structure(a, b):
    assert len(a['meshes']) == len(b['meshes'])
    for ma, mb in zip(a['meshes'], b['meshes']):
        assert ma['verts'] == mb['verts'], 'vertex data changed'
        for kind in ('tris', 'quads'):
            assert len(ma[kind]) == len(mb[kind]), f'{kind} count changed'
            for pa, pb in zip(ma[kind], mb[kind]):
                assert pa[3] == pb[3] and pa[4] == pb[4], 'material/index changed'


# ---------------------------------------------------------------- remap rules

def spiral_remap(u, v):
    if u < 128:                      # hedgehog rust
        return 2 * u, 2 * v
    return 2 * (u - 128), 2 * v + 111  # wire strip at rows 127..165


def nocoil_remap(u, v):
    if u < 128:                      # 2:1 downsampled rust at (0,0)
        return u, v
    un = 2 * (u - 128)
    vn = 64 + v * 190 / 127.0        # card rows 64..254
    assert abs(vn - round(vn)) < 1e-9, f'non-integral v remap for v={v}'
    return un, int(round(vn))


def affine_scales(kind, group):
    """Expected per-axis byte scale of each remap, for warp checks."""
    return {
        ('spiral', 'hedgehog'): (2, 2),
        ('spiral', 'wire'): (2, 2),
        ('nocoil', 'hedgehog'): (1, 1),
        ('nocoil', 'wire'): (2, 190 / 127.0),
    }[(kind, group)]


# ---------------------------------------------------------------- atlas build

def build_spiral_atlas(old):
    """Lossless: rust (0..126,0..126), wire strip (256..508,16..54)."""
    new = Image.new('RGBA', (NEW, NEW), (0, 0, 0, 0))
    new.paste(old.crop((0, 0, 127, 127)), (0, 0))
    new.paste(old.crop((256, 16, 509, 55)), (0, 127))
    return new


def build_nocoil_atlas(old):
    """Rust 2:1 nearest (64x64) + card wire 253x191 nearest v-resample."""
    new = Image.new('RGBA', (NEW, NEW), (0, 0, 0, 0))
    rust = old.crop((0, 0, 127, 127))
    rust64 = rust.resize((64, 64), Image.NEAREST)  # keeps texels (2i,2j)
    new.paste(rust64, (0, 0))
    # 191 rows: new row r shows old row floor(r * 254 / 190) so that the
    # affine card map (corner span 190 bytes) reproduces the old row layout.
    card = Image.new('RGBA', (253, 191))
    src = old.crop((256, 0, 509, 255))
    sp = src.load()
    cp = card.load()
    for r in range(191):
        s = min(254, (r * 254) // 190)
        for x in range(253):
            cp[x, r] = sp[x, s]
    new.paste(card, (0, 64))
    return new


def content_at(img, u, v):
    """Engine sampling: texel = byte * size / 256, nearest."""
    w, h = img.size
    return img.getpixel((min(w - 1, u * w // 256), min(h - 1, v * h // 256)))


# ---------------------------------------------------------------- verification

def verify(kind, old_model, new_model, old_atlas, new_atlas):
    check_same_structure(old_model, new_model)
    groups = {'hedgehog': 0, 'wire': 0}
    for i, (pa, pb) in enumerate(zip(old_model['polys'], new_model['polys'])):
        ua, va = pa[5][0::2], pa[5][1::2]
        ub, vb = pb[5][0::2], pb[5][1::2]
        group = 'hedgehog' if max(ua) < 128 else 'wire'
        groups[group] += 1
        ku, kv = affine_scales(kind, group)
        base_u, base_v = ua[0], va[0]
        bu, bv = ub[0], vb[0]
        for j in range(len(ua)):
            # affine: delta scales uniformly, no warps
            assert abs((ub[j] - bu) - ku * (ua[j] - base_u)) < 1e-9, \
                f'{kind} poly {i} corner {j}: u warp'
            assert abs((vb[j] - bv) - kv * (va[j] - base_v)) < 1e-9, \
                f'{kind} poly {i} corner {j}: v warp'
            oc = content_at(old_atlas, ua[j], va[j])
            nc = content_at(new_atlas, ub[j], vb[j])
            # corner content must match exactly (corners land on mapped rows)
            assert oc == nc, \
                f'{kind} poly {i} corner {j}: content {oc} != {nc} at ({ub[j]},{vb[j]})'
    print(f'  verify {kind}: OK ({groups["hedgehog"]} hedgehog + '
          f'{groups["wire"]} wire polys, corners exact)')


# ---------------------------------------------------------------- preview

def render(model, atlas, w=480, h=360, yaw=0.6, pitch=0.28):
    import math
    verts, quads = model['meshes'][0]['verts'], model['meshes'][0]['quads']
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    proj = []
    for (x, y, z) in verts:
        x1 = x * cy - z * sy
        z1 = x * sy + z * cy
        y1 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        proj.append((-x1, y1, z2))  # screen +x = camera right (right-handed view)
    scale = 0.16 * min(w, h) / 400.0
    cx, cyy = w / 2.0, h * 0.72
    screen = [(cx + px * scale, cyy - py * scale, pz) for (px, py, pz) in proj]
    img = Image.new('RGB', (w, h), (186, 196, 204))
    px = img.load()
    order = sorted(range(len(quads)),
                   key=lambda i: -sum(screen[v][2] for v in quads[i][4]) / 4.0)
    for qi in order:
        mat, idx, uv = quads[qi][3], quads[qi][4], quads[qi][5]
        pts = [screen[v] for v in idx]
        uvs = list(zip(uv[0::2], uv[1::2]))
        for tri in ((0, 1, 2), (0, 2, 3)):
            raster_tri(px, w, h, [pts[t] for t in tri], [uvs[t] for t in tri],
                       atlas)
    return img


def raster_tri(px, w, h, pts, uvs, atlas):
    (x0, y0, _), (x1, y1, _), (x2, y2, _) = pts
    det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(det) < 1e-9:
        return
    xmin = max(0, int(min(x0, x1, x2)))
    xmax = min(w - 1, int(max(x0, x1, x2)) + 1)
    ymin = max(0, int(min(y0, y1, y2)))
    ymax = min(h - 1, int(max(y0, y1, y2)) + 1)
    aw = atlas.size[0]
    ah = atlas.size[1]
    ap = atlas.load()
    for y in range(ymin, ymax + 1):
        for x in range(xmin, xmax + 1):
            l0 = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / det
            l1 = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / det
            l2 = 1.0 - l0 - l1
            if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6:
                continue
            u = l0 * uvs[0][0] + l1 * uvs[1][0] + l2 * uvs[2][0]
            v = l0 * uvs[0][1] + l1 * uvs[1][1] + l2 * uvs[2][1]
            tx = min(aw - 1, max(0, int(u * aw / 256)))
            ty = min(ah - 1, max(0, int(v * ah / 256)))
            c = ap[tx, ty]
            if c[3] == 0:
                continue
            px[x, y] = (c[0], c[1], c[2])


def side_by_side(a, b):
    out = Image.new('RGB', (a.width * 2 + 8, a.height), (32, 32, 32))
    out.paste(a, (0, 0))
    out.paste(b, (a.width + 8, 0))
    return out


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--root', default=root)
    ap.add_argument('--out', default=os.path.join(root, 'build', 'roadblock-atlas'))
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    old_atlas = Image.open(os.path.join(args.root, 'roadblock_barbedwire_atlas.png')) \
        .convert('RGBA')
    assert old_atlas.size == (512, 512), old_atlas.size

    models = {
        'spiral': {
            'file': 'roadblock_2hedgehogs_barbedwire.3d',
            'remap': spiral_remap,
            'atlas': build_spiral_atlas(old_atlas),
            'atlas_name': 'roadblock_barbedwire_atlas.png',
        },
        'nocoil': {
            'file': 'roadblock_2hedgehogs_barbedwire-no-coil.3d',
            'remap': nocoil_remap,
            'atlas': build_nocoil_atlas(old_atlas),
            'atlas_name': 'roadblock_barbedwire-no-coil_atlas.png',
        },
    }

    for kind, m in models.items():
        src = os.path.join(args.root, m['file'])
        old_model = parse3d(src)
        patched = bytearray(old_model['raw'])
        for rec in old_model['polys']:
            uvs, offs = rec[5], rec[6]
            for j in range(0, len(uvs), 2):
                un, vn = m['remap'](uvs[j], uvs[j + 1])
                assert 0 <= un <= 255 and 0 <= vn <= 255, (un, vn)
                patched[offs[j]] = un
                patched[offs[j + 1]] = vn
        out3d = os.path.join(args.out, m['file'])
        open(out3d, 'wb').write(patched)
        new_model = parse3d(out3d)
        verify(kind, old_model, new_model, old_atlas, m['atlas'])
        m['atlas'].save(os.path.join(args.out, m['atlas_name']))
        before = render(old_model, old_atlas)
        after = render(new_model, m['atlas'])
        side_by_side(before, after).save(
            os.path.join(args.out, f'preview_{kind}.png'))
        print(f'  wrote {m["file"]}, {m["atlas_name"]}, preview_{kind}.png')

    print('all outputs in', args.out)


if __name__ == '__main__':
    main()
