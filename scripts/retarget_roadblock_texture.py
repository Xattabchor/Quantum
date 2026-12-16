#!/usr/bin/env python3
"""Retarget both roadblock models onto the user-supplied shared 256x128 texture.

The new texture (rust 128x128 on the left, barbed-wire block 128x128 on the
right with several strands on a transparent background) replaces the two
per-model 256x256 atlases. Geometry, materials and polygon structure stay
byte-identical; only UV bytes are remapped, so nothing about the models'
construction changes.

New layout (256x128, texel = uv_byte * size >> 8, v = 0 is the top):
  - rust block:  x 0..127, y 0..127 - all 48 hedgehog faces of each model
  - wire block:  x 128..255, y 0..127
      spiral coil (256 quads): top strand band, rows 0..38 (v' = 0..76);
        the coil is one wire, so it uses one strand of the block
      straight card (2 quads): the whole block

UV remap (old bytes -> new bytes), affine per axis within each group:
  spiral hedgehog (v<=126):  u' = u,   v' = 2v
  spiral wire     (v>126):   u' = 128 + round(u*127/252),  v' = 2(v-127)
  nocoil hedgehog (v<=63):   u' = 2u,  v' = 4v
  nocoil card     (v>63):    u' = 128 + round(u*127/252),  v' = round((v-64)*255/190)

Verification (runs automatically, fails loudly):
  - mesh/vertex/index/material structure of outputs equals inputs;
  - the outputs differ from the inputs ONLY inside recorded UV byte offsets;
  - every remapped corner lands inside its target block;
  - per-polygon remap is monotone on each axis (no inversions/warps).

Usage (inputs are never modified; outputs go to --out):
  python3 scripts/retarget_roadblock_texture.py \
      --tex IMG_20261212_070727_256x128.png --out /tmp/newout

Requires Pillow: pip install pillow
"""
import argparse
import os
import shutil
import struct
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from repack_roadblock_atlas import parse3d, render  # noqa: E402


def ru(u):
    """Map old wire/card u (0..252) onto the wire block x (128..255)."""
    return 128 + (u * 127 + 126) // 252


def rcardv(v):
    """Map old card v (64..254) onto the wire block y bytes (0..255)."""
    return ((v - 64) * 255 + 95) // 190


def remap_spiral(u, v):
    if v <= 126:                      # hedgehog rust block
        return u, 2 * v
    return ru(u), 2 * (v - 127)       # wire: top strand band, rows 0..38


def remap_nocoil(u, v):
    if v <= 63:                       # hedgehog rust block
        return 2 * u, 4 * v
    return ru(u), rcardv(v)           # card: whole wire block


GROUPS = {
    'roadblock_2hedgehogs_barbedwire.3d': (
        remap_spiral,
        # (label, predicate on old max-v, region check on new (u, v) bytes)
        [('spiral-hedgehog', lambda mv: mv <= 126, lambda u, v: u <= 127 and v <= 255),
         ('spiral-wire', lambda mv: mv > 126, lambda u, v: 128 <= u <= 255 and v <= 76)],
    ),
    'roadblock_2hedgehogs_barbedwire-no-coil.3d': (
        remap_nocoil,
        [('nocoil-hedgehog', lambda mv: mv <= 63, lambda u, v: u <= 127 and v <= 255),
         ('nocoil-card', lambda mv: mv > 63, lambda u, v: 128 <= u <= 255 and v <= 255)],
    ),
}


def retarget(model):
    """Return (raw_out, changed_offsets) for one parsed model."""
    raw = bytearray(model['raw'])
    changed = []
    for rec in model['polys']:
        mi, kind, pi, mat, idx, uvs, offs = rec
        remap, groups = GROUPS[model['name']]
        maxv = max(uvs[1::2])
        label, pred, region = next(g for g in groups if g[1](maxv))
        ou, ov = uvs[0::2], uvs[1::2]
        nu, nv = [], []
        for u, v in zip(ou, ov):
            a, b = remap(u, v)
            assert region(a, b), f"{model['name']} quad {pi} ({label}): ({a},{b}) outside target block"
            nu.append(a)
            nv.append(b)
        # monotone per axis (no inversions inside a polygon)
        for seq_o, seq_n in ((ou, nu), (ov, nv)):
            pairs = sorted(zip(seq_o, seq_n))
            assert all(pairs[i][1] <= pairs[i + 1][1] for i in range(len(pairs) - 1)), \
                f"{model['name']} quad {pi} ({label}): non-monotone remap"
        flat = [x for pair in zip(nu, nv) for x in pair]
        for off, val in zip(offs, flat):
            if raw[off] != val:
                raw[off] = val
                changed.append(off)
    return bytes(raw), changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tex', required=True, help='new 256x128 texture (png)')
    ap.add_argument('--out', required=True, help='output directory')
    ap.add_argument('--root', default='.', help='repo root with the current .3d inputs')
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    tex = Image.open(args.tex).convert('RGBA')
    assert tex.size == (256, 128), f'expected 256x128 texture, got {tex.size}'
    shutil.copyfile(args.tex, os.path.join(args.out, 'roadblock_barbedwire_atlas.png'))

    for name in GROUPS:
        path = os.path.join(args.root, name)
        m = parse3d(path)
        m['name'] = name
        # refuse to run on already-retargeted inputs: the first (hedgehog) quad
        # in the old layout has corner bytes {0,126} (spiral) or {0,63} (nocoil).
        expect = {0, 63} if 'no-coil' in name else {0, 126}
        got = set(m['polys'][0][5])
        assert got == expect, f'{name}: corner bytes {sorted(got)} != {sorted(expect)} - already retargeted?'

        out, changed = retarget(m)
        # outputs differ from inputs only inside UV byte offsets
        old = m['raw']
        diff = [i for i in range(len(old)) if old[i] != out[i]]
        assert set(diff) <= set(changed), 'bytes changed outside recorded UV offsets'
        with open(os.path.join(args.out, name), 'wb') as f:
            f.write(out)
        print(f'{name}: {len(m["polys"])} quads, {len(changed)} UV bytes rewritten')

        m2 = parse3d(os.path.join(args.out, name))
        img = render(m2, tex, w=480, h=360, yaw=0.6, pitch=0.28)
        img.save(os.path.join(args.out, f'preview_{name.replace(".3d", "")}.png'))
    print('OK: outputs in', args.out)


if __name__ == '__main__':
    main()
