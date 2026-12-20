#!/usr/bin/env python3
"""Build the draft ChAES (Chernobyl NPP) level for the Quantum engine.

Writes (all new files, nothing else is touched):
  configs/chaes/level14.txt                      - level config (CP1251, CRLF)
  configs/chaes/gamedata/maps/chaes/chaes_draft.3d   - world model (.3d)
  configs/chaes/gamedata/maps/chaes/chaes_atlas.png  - draft texture atlas 256x256
  chaes_draft/README.txt                         - notes

Layout follows the agreed budget: the bulk of the geometry goes to
Unit 4 + old sarcophagus (~50%), then Unit 1 (~20%), then everything else.
The .3d format is the Quantum model format (see scripts/repack_roadblock_atlas.py:
int32be mesh count, per mesh int16be vertex count + int16be xyz triples,
then tris and quads: int16be indices + 2 UV bytes per corner; a first index
of -32768 switches material). Each mesh becomes one engine Room.

World units are millimetres (player eye level = 1503, same as the props).
Model coordinates fit in int16, so the model is authored at 1/24 scale and
the config sets WORLD_SCALE=24.

Winding: quads/tris are wound CCW seen from outside (right-hand normal
outward, y-up), matching CBlock1_00.3d / checkpoint_sign_lowpoly.3d.

Deterministic: fixed RNG seed. Re-run to regenerate.
"""
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_OVERLAY = os.path.join(ROOT, 'configs', 'chaes')
OUT_MAPDIR = os.path.join(OUT_OVERLAY, 'gamedata', 'maps', 'chaes')
OUT_DOCS = os.path.join(ROOT, 'chaes_draft')

# model units: 1 unit = 24 mm in world units (WORLD_SCALE=24)
SCALE = 24


# ----------------------------------------------------------------- atlas ----

BLOCKS = {
    # name:           (x,   y,   w,  h)
    'concrete':      (0,   0,   128, 128),
    'concrete_dark': (128, 0,   64,  64),
    'roof_metal':    (192, 0,   64,  64),
    'rust':          (0,   128, 64,  64),
    'asphalt':       (64,  128, 64,  64),
    'grass':         (128, 128, 64,  64),
    'glass':         (192, 128, 64,  32),
    'hazard':        (192, 160, 64,  32),
    'sarc_panel':    (0,   192, 64,  64),
    'brick':         (64,  192, 64,  64),
    'tower':         (128, 192, 64,  32),
    'chimney':       (192, 192, 64,  32),
    'rubble':        (128, 224, 64,  32),
    'metal':         (192, 224, 64,  32),
}


def _noise(rng, w, h, amp):
    return rng.normal(0.0, amp, (h, w))


def build_atlas():
    rng = np.random.default_rng(20261211)
    img = np.zeros((256, 256, 3), dtype=np.float64)

    def block(name, fn):
        x, y, w, h = BLOCKS[name]
        img[y:y + h, x:x + w] = fn(w, h)

    def smooth_noise(rng, w, h, cell):
        small = rng.random((max(2, h // cell), max(2, w // cell)))
        out = np.array(Image.fromarray((small * 255).astype(np.uint8))
                       .resize((w, h), Image.BILINEAR), dtype=np.float64) / 255.0
        return out - 0.5

    def f_concrete(w, h):
        base = np.array([138, 141, 140])
        g = smooth_noise(rng, w, h, 6) * 12 + _noise(rng, w, h, 4)
        rows = max(2, h // 8)
        prof = np.interp(np.arange(h), np.linspace(0, h - 1, rows),
                         smooth_noise(rng, rows, 1, 2).ravel() * 10)
        px = base[None, None, :] + g[:, :, None] + prof[:, None, None]
        return px

    def f_concrete_dark(w, h):
        return f_concrete(w, h) * 0.72 + smooth_noise(rng, w, h, 10)[:, :, None] * 18

    def f_roof(w, h):
        x = np.arange(w)
        corr = np.sin(x / w * math.pi * 12) * 14
        px = np.array([120, 128, 136])[None, None, :] + corr[None, :, None]
        return px + _noise(rng, w, h, 5)[:, :, None]

    def f_rust(w, h):
        blot = smooth_noise(rng, w, h, 8)
        px = np.array([120, 72, 42])[None, None, :] + blot[:, :, None] * 60
        px += _noise(rng, w, h, 8)[:, :, None]
        return px

    def f_asphalt(w, h):
        return (np.array([64, 64, 68])[None, None, :]
                + smooth_noise(rng, w, h, 12)[:, :, None] * 22
                + _noise(rng, w, h, 7)[:, :, None])

    def f_grass(w, h):
        blot = smooth_noise(rng, w, h, 6)
        px = np.array([88, 86, 62])[None, None, :] + blot[:, :, None] * 38
        dirt = smooth_noise(rng, w, h, 14)
        px = px * (1 + dirt[:, :, None] * 0.35)
        return px + _noise(rng, w, h, 6)[:, :, None]

    def f_glass(w, h):
        px = np.array([38, 46, 58])[None, None, :] + _noise(rng, w, h, 4)[:, :, None]
        for i in range(-h, w, 12):
            for y in range(h):
                xx = i + y // 2
                if 0 <= xx < w - 3:
                    px[y, xx:xx + 3] += 22
        return px

    def f_hazard(w, h):
        px = np.zeros((h, w, 3))
        for y in range(h):
            for x in range(w):
                px[y, x] = (210, 180, 40) if ((x + y) // 8) % 2 == 0 else (32, 30, 28)
        return px + _noise(rng, w, h, 5)[:, :, None]

    def f_sarc(w, h):
        px = f_concrete(w, h) * 0.88
        for x in range(0, w, 16):
            px[:, x:x + 1] *= 0.82
        for y in range(0, h, 16):
            px[y:y + 1, :] *= 0.82
        return px

    def f_brick(w, h):
        px = np.array([118, 66, 52])[None, None, :] + _noise(rng, w, h, 8)[:, :, None]
        for y in range(0, h, 8):
            px[y:y + 1, :] *= 0.7
            off = 0 if (y // 8) % 2 == 0 else 8
            for x in range(off, w, 16):
                px[y:y + 8, x:x + 1] *= 0.7
        return px

    def f_tower(w, h):
        px = np.array([138, 138, 132])[None, None, :] + _noise(rng, w, h, 6)[:, :, None]
        for _ in range(30):
            x0 = rng.integers(0, w - 2)
            ln = rng.integers(h // 3, h)
            px[:ln, x0:x0 + 2] *= 0.86
        return px

    def f_chimney(w, h):
        px = np.zeros((h, w, 3))
        for y in range(h):
            for x in range(w):
                px[y, x] = (128, 66, 56) if ((x + y * 2) // 10) % 2 == 0 else (152, 148, 140)
        return px + _noise(rng, w, h, 5)[:, :, None]

    def f_rubble(w, h):
        px = np.array([104, 100, 92])[None, None, :] + smooth_noise(rng, w, h, 4)[:, :, None] * 50
        return px + _noise(rng, w, h, 8)[:, :, None]

    def f_metal(w, h):
        px = np.array([92, 98, 104])[None, None, :] + _noise(rng, w, h, 5)[:, :, None]
        for y in range(0, h, 6):
            px[y:y + 1, :] *= 0.88
        return px

    block('concrete', f_concrete)
    block('concrete_dark', f_concrete_dark)
    block('roof_metal', f_roof)
    block('rust', f_rust)
    block('asphalt', f_asphalt)
    block('grass', f_grass)
    block('glass', f_glass)
    block('hazard', f_hazard)
    block('sarc_panel', f_sarc)
    block('brick', f_brick)
    block('tower', f_tower)
    block('chimney', f_chimney)
    block('rubble', f_rubble)
    block('metal', f_metal)

    out = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGB')


# ------------------------------------------------------------- mesh build ---

class MeshBuilder:
    def __init__(self, name, mirror_x=None):
        self.name = name
        self.mirror_x = mirror_x      # if set: x' = mirror_x - x (reflection)
        self.verts = []
        self.vmap = {}
        self.tris = []
        self.quads = []

    def v(self, x, y, z):
        if self.mirror_x is not None:
            x = self.mirror_x - x
        x, y, z = int(round(x)), int(round(y)), int(round(z))
        for c in (x, y, z):
            assert -32768 <= c <= 32767, f'{self.name}: coordinate {c} out of int16'
        key = (x, y, z)
        i = self.vmap.get(key)
        if i is None:
            i = len(self.verts)
            self.verts.append(key)
            self.vmap[key] = i
        return i

    def quad(self, a, b, c, d, block, normal=None):
        """Quad wound CCW seen from the side the normal points to."""
        if self.mirror_x is not None:
            a, b, c, d = d, c, b, a        # reflection reverses orientation
            if normal is not None:
                normal = (-normal[0], normal[1], normal[2])
        if normal is not None:
            va, vb, vc = self.verts[a], self.verts[b], self.verts[c]
            u = (vb[0] - va[0], vb[1] - va[1], vb[2] - va[2])
            w = (vc[0] - va[0], vc[1] - va[1], vc[2] - va[2])
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2],
                 u[0] * w[1] - u[1] * w[0])
            dot = n[0] * normal[0] + n[1] * normal[1] + n[2] * normal[2]
            assert dot > 0, (self.name, 'winding', n, normal)
        self.quads.append(((a, b, c, d), block))

    def tri(self, a, b, c, block, normal=None):
        if self.mirror_x is not None:
            a, b, c = c, b, a
            if normal is not None:
                normal = (-normal[0], normal[1], normal[2])
        if normal is not None:
            va, vb, vc = self.verts[a], self.verts[b], self.verts[c]
            u = (vb[0] - va[0], vb[1] - va[1], vb[2] - va[2])
            w = (vc[0] - va[0], vc[1] - va[1], vc[2] - va[2])
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2],
                 u[0] * w[1] - u[1] * w[0])
            dot = n[0] * normal[0] + n[1] * normal[1] + n[2] * normal[2]
            assert dot > 0, (self.name, 'winding', n, normal)
        self.tris.append(((a, b, c), block))

    def tri_count(self):
        return len(self.tris) + 2 * len(self.quads)

    def emit(self):
        out = bytearray()
        out += struct.pack('>h', len(self.verts))
        for x, y, z in self.verts:
            out += struct.pack('>hhh', x, y, z)
        out += struct.pack('>h', len(self.tris))
        for idx, block in self.tris:
            for i in idx:
                out += struct.pack('>h', i)
            out += uv_bytes(block, 3)
        out += struct.pack('>h', len(self.quads))
        for idx, block in self.quads:
            for i in idx:
                out += struct.pack('>h', i)
            out += uv_bytes(block, 4)
        return bytes(out)


def uv_bytes(block, n):
    """UV byte corners for a face mapped 1:1 onto the atlas block.

    Quads/tris wind a,b,(c),d and the UV corners follow the same order:
    top-left of the block -> top-right -> bottom-right -> bottom-left.
    """
    x, y, w, h = BLOCKS[block]
    u0, v0, u1, v1 = x + 1, y + 1, x + w - 2, y + h - 2
    corners = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)][:n]
    out = bytearray()
    for u, v in corners:
        out += struct.pack('BB', u, v)
    return bytes(out)


# --------------------------------------------------------------- geometry ---

def face_grid(mb, p00, p10, p11, p01, nx, ny, block, normal):
    """Subdivided planar quad p00-p10-p11-p01, CCW seen from `normal` side.

    Every cell maps the full texture block (tiled panels).
    """
    def lerp(a, b, t):
        return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    for j in range(ny):
        for i in range(nx):
            a = lerp(lerp(p00, p10, i / nx), lerp(p01, p11, i / nx), j / ny)
            b = lerp(lerp(p00, p10, (i + 1) / nx), lerp(p01, p11, (i + 1) / nx), j / ny)
            c = lerp(lerp(p00, p10, (i + 1) / nx), lerp(p01, p11, (i + 1) / nx), (j + 1) / ny)
            d = lerp(lerp(p00, p10, i / nx), lerp(p01, p11, i / nx), (j + 1) / ny)
            mb.quad(mb.v(*a), mb.v(*b), mb.v(*c), mb.v(*d), block, normal)


def box(mb, x0, x1, y0, y1, z0, z1, faces, nx=1, ny=1, nz=1):
    """Box with per-face (block, subdiv). faces keys: py, my, px, mx, pz, mz.

    Outward CCW windings; py = top (y1), my = bottom (y0).
    """
    if 'pz' in faces:
        block, (a, b) = faces['pz']
        face_grid(mb, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
                  a, b, block, (0, 0, 1))
    if 'mz' in faces:
        block, (a, b) = faces['mz']
        face_grid(mb, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0),
                  a, b, block, (0, 0, -1))
    if 'px' in faces:
        block, (a, b) = faces['px']
        face_grid(mb, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1),
                  a, b, block, (1, 0, 0))
    if 'mx' in faces:
        block, (a, b) = faces['mx']
        face_grid(mb, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0),
                  a, b, block, (-1, 0, 0))
    if 'py' in faces:
        block, (a, b) = faces['py']
        face_grid(mb, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0),
                  a, b, block, (0, 1, 0))
    if 'my' in faces:
        block, (a, b) = faces['my']
        face_grid(mb, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                  a, b, block, (0, -1, 0))


def window_wall(mb, x0, x1, y0, y1, z, nx, ny, wall_block, normal_z, win_rows=None):
    """Wall grid on plane z=const where some rows are window bands."""
    if win_rows is None:
        win_rows = {ny // 2 - 1} if ny >= 3 else set()
    for j in range(ny):
        block = 'glass' if j in win_rows else wall_block
        for i in range(nx):
            xa = x0 + (x1 - x0) * i / nx
            xb = x0 + (x1 - x0) * (i + 1) / nx
            ya = y0 + (y1 - y0) * j / ny
            yb = y0 + (y1 - y0) * (j + 1) / ny
            if normal_z > 0:
                mb.quad(mb.v(xa, ya, z), mb.v(xb, ya, z), mb.v(xb, yb, z), mb.v(xa, yb, z),
                        block, (0, 0, 1))
            else:
                mb.quad(mb.v(xb, ya, z), mb.v(xa, ya, z), mb.v(xa, yb, z), mb.v(xb, yb, z),
                        block, (0, 0, -1))


def ring(mb, cx, cz, y, r, sides, phase=0.0):
    return [mb.v(cx + r * math.cos(phase + 2 * math.pi * i / sides),
                 y,
                 cz + r * math.sin(phase + 2 * math.pi * i / sides))
            for i in range(sides)]


def stack_frustum(mb, cx, cz, y0, y1, r0, r1, sides, block, phase=0.0):
    lo = ring(mb, cx, cz, y0, r0, sides, phase)
    hi = ring(mb, cx, cz, y1, r1, sides, phase)
    for i in range(sides):
        j = (i + 1) % sides
        ang = phase + 2 * math.pi * (i + 0.5) / sides
        n = (math.cos(ang), 0.0, math.sin(ang))
        mb.quad(lo[i], hi[i], hi[j], lo[j], block, n)
    return lo, hi


def disc(mb, cx, cz, y, r, sides, block, up=True, phase=0.0):
    c = mb.v(cx, y, cz)
    rr = ring(mb, cx, cz, y, r, sides, phase)
    for i in range(sides):
        j = (i + 1) % sides
        if up:
            mb.tri(rr[j], rr[i], c, block, (0, 1, 0))
        else:
            mb.tri(rr[i], rr[j], c, block, (0, -1, 0))


# ------------------------------------------------------------------ scenes ---

def build_ground():
    mb = MeshBuilder('ground')
    x0, x1, z0, z1 = -13500, 13500, -6000, 6000
    nx, nz = 27, 12
    for j in range(nz):
        for i in range(nx):
            xa = x0 + (x1 - x0) * i / nx
            xb = x0 + (x1 - x0) * (i + 1) / nx
            za = z0 + (z1 - z0) * j / nz
            zb = z0 + (z1 - z0) * (j + 1) / nz
            zc = (za + zb) / 2
            if -4100 < zc < -2900:
                blk = 'asphalt'          # main east-west road
            elif abs(zc) < 1500 and -12500 < xa < 11000:
                blk = 'rubble'           # industrial yard between the units
            else:
                blk = 'grass'
            mb.quad(mb.v(xa, 0, zb), mb.v(xb, 0, zb), mb.v(xb, 0, za), mb.v(xa, 0, za),
                    blk, (0, 1, 0))
    return mb


def build_u4_complex():
    """Unit 4 + old sarcophagus + machine hall - the hero mesh (~45%).

    Silhouette follows the classic views of the old Shelter (the BBC 2006
    photo of the sarcophagus with VT-2, chornobyl.in.ua VT-2 dismantling
    set, the Stalker CNPP look): stepped mass with a tall damaged west
    block, a steep white-edged roof incline, a FLAT paneled facade with
    deep dark vertical slots between base piers, a truss girder along the
    roofline, a machine hall almost as tall as the facade, the slender
    STRIPED VT-2 stack (banded cylinder on an open lattice flare, capped
    by a crown) rising behind the west block, a lattice tower crane, a
    small crane and a lighting mast.
    """
    mb = MeshBuilder('u4_sarcophagus', mirror_x=18000)
    panel = 'sarc_panel'

    def top_at(x):
        """Facade top edge: 2350 at the west block, steep incline down to
        1750 by x=7400, flat east of that (the white-edged slope)."""
        if x <= 6100:
            return 2350
        if x >= 7400:
            return 1750
        return 2350 - (x - 6100) * 600 / 1300

    # --- tall west block (broken/damaged skyline), strips keep it closed ---
    wx0, wx1 = 4800, 6100
    hs = []
    for i, h in enumerate((2500, 2750, 2350, 2050)):
        x = wx0 + i * 325
        x2 = x + 325
        hs.append((x, x2, h))
        # south / north walls up to this strip's height
        face_grid(mb, (x2, 0, -1300), (x, 0, -1300), (x, h, -1300), (x2, h, -1300),
                  1, 5, panel, (0, 0, -1))
        face_grid(mb, (x, 0, 1300), (x2, 0, 1300), (x2, h, 1300), (x, h, 1300),
                  1, 5, panel, (0, 0, 1))
        # strip top (rubble after the damage)
        face_grid(mb, (x, h, 1300), (x2, h, 1300), (x2, h, -1300), (x, h, -1300),
                  1, 1, 'rubble', (0, 1, 0))
        if i == 0:
            face_grid(mb, (x, 0, -1300), (x, 0, 1300), (x, h, 1300), (x, h, -1300),
                      2, 5, panel, (-1, 0, 0))
    # x-direction risers between the damage steps
    for i in range(3):
        _, xb, ha = hs[i]
        _, _, hb = hs[i + 1]
        y0, y1 = min(ha, hb), max(ha, hb)
        if ha > hb:
            face_grid(mb, (xb, y0, 1300), (xb, y0, -1300), (xb, y1, -1300), (xb, y1, 1300),
                      1, 1, panel, (1, 0, 0))
        else:
            face_grid(mb, (xb, y0, -1300), (xb, y0, 1300), (xb, y1, 1300), (xb, y1, -1300),
                      1, 1, panel, (-1, 0, 0))
    # full wall at x=wx1 closes the west block AND the body's open west end
    face_grid(mb, (wx1, 0, -1300), (wx1, 0, 1300), (wx1, 2350, 1300), (wx1, 2350, -1300),
              2, 5, panel, (-1, 0, 0))

    # --- main shelter body: flat paneled facade, top edge sloping down east ---
    fx0, fx1 = 6100, 8800
    segs = 9
    for i in range(segs):
        xa = fx0 + (fx1 - fx0) * i / segs
        xb = fx0 + (fx1 - fx0) * (i + 1) / segs
        ya, yb = top_at(xa), top_at(xb)
        # south facade
        face_grid(mb, (xb, 0, -1300), (xa, 0, -1300), (xa, ya, -1300), (xb, yb, -1300),
                  1, 5, panel, (0, 0, -1))
        # north wall
        face_grid(mb, (xa, 0, 1300), (xb, 0, 1300), (xb, yb - 250, 1300), (xa, ya - 250, 1300),
                  1, 5, panel, (0, 0, 1))
        # sloped roof slab (north edge lower - shelter roof); the western
        # incline is light concrete = the white-edged slope of the photos
        roof_block = 'concrete' if xa < 7400 else 'roof_metal'
        face_grid(mb, (xa, ya - 250, 1300), (xb, yb - 250, 1300), (xb, yb, -1300), (xa, ya, -1300),
                  1, 2, roof_block, (0, 250, 2600))
    # east end wall of the body
    y_east = top_at(fx1)
    face_grid(mb, (fx1, 0, 1300), (fx1, 0, -1300), (fx1, y_east, -1300), (fx1, y_east - 250, 1300),
              4, 5, 'concrete_dark', (1, 0, 0))

    # --- base piers with deep dark slots between them (the photo's shadow rhythm) ---
    x = 6750
    while x < 8250:
        box(mb, x, x + 180, 0, 1350, -1360, -1300,
            {'px': ('concrete_dark', (1, 3)), 'mx': ('concrete_dark', (1, 3)),
             'mz': ('concrete_dark', (1, 3)), 'py': ('concrete_dark', (1, 1))})
        face_grid(mb, (x + 320, 0, -1305), (x + 180, 0, -1305), (x + 180, 1300, -1305),
                  (x + 320, 1300, -1305), 1, 3, 'metal', (0, 0, -1))
        x += 320

    # --- truss girder along the roofline over the west block (photo top) ---
    box(mb, 5000, 6600, 2750, 2810, -1350, -1290,
        {'pz': ('metal', (8, 1)), 'mz': ('metal', (8, 1)), 'py': ('metal', (8, 1))})
    box(mb, 5000, 6600, 2970, 3030, -1350, -1290,
        {'pz': ('metal', (8, 1)), 'mz': ('metal', (8, 1)), 'py': ('metal', (8, 1))})
    px_ = 5000
    while px_ <= 6600:
        face_grid(mb, (px_ + 30, 2810, -1320), (px_ - 30, 2810, -1320), (px_ - 30, 2970, -1320),
                  (px_ + 30, 2970, -1320), 1, 1, 'metal', (0, 0, -1))
        px_ += 320

    # --- catwalk railing along the facade top edge ---
    for i in range(segs):
        xa = fx0 + (fx1 - fx0) * i / segs
        xb = fx0 + (fx1 - fx0) * (i + 1) / segs
        ya, yb = top_at(xa), top_at(xb)
        face_grid(mb, (xa, ya + 60, -1180), (xb, yb + 60, -1180), (xb, yb + 60, -1240), (xa, ya + 60, -1240),
                  1, 1, 'metal', (0, 1, 0))
        face_grid(mb, (xb, yb, -1240), (xa, ya, -1240), (xa, ya + 60, -1240), (xb, yb + 60, -1240),
                  1, 1, 'metal', (0, 0, -1))

    # --- cascade: step between facade and hall ---
    box(mb, fx1, 9700, 0, 1250, -1250, 1250,
        {'pz': ('sarc_panel', (3, 4)), 'mz': ('sarc_panel', (3, 4)),
         'px': ('concrete_dark', (3, 4)), 'mx': ('concrete_dark', (2, 4)),
         'py': ('roof_metal', (3, 2))})

    # --- machine hall: long, nearly facade height, two window bands ---
    hx0, hx1, hz0, hz1 = 9700, 13200, -950, 950
    window_wall(mb, hx0, hx1, 0, 1550, hz1, 12, 6, 'concrete', +1, win_rows={2, 4})
    window_wall(mb, hx0, hx1, 0, 1550, hz0, 12, 6, 'concrete', -1, win_rows={2, 4})
    face_grid(mb, (hx1, 0, hz1), (hx1, 0, hz0), (hx1, 1550, hz0), (hx1, 1550, hz1),
              4, 5, 'concrete_dark', (1, 0, 0))
    face_grid(mb, (hx0, 0, hz0), (hx0, 0, hz1), (hx0, 1550, hz1), (hx0, 1550, hz0),
              4, 5, 'concrete_dark', (-1, 0, 0))
    face_grid(mb, (hx0, 1550, hz1), (hx1, 1550, hz1), (hx1, 1550, hz0), (hx0, 1550, hz0),
              12, 3, 'roof_metal', (0, 1, 0))
    # parapet strip along the hall roof edge
    box(mb, hx0, hx1, 1550, 1630, hz1 - 60, hz1,
        {'pz': ('concrete_dark', (12, 1)), 'mz': ('concrete_dark', (12, 1)),
         'py': ('concrete_dark', (12, 1))})

    # --- VT-2 vent stack: lattice flare + STRIPED cylinder + crown ---
    # (BBC 2006 sarcophagus photo / chornobyl.in.ua VT-2 set: the banded
    # white-rust cylinder sits on an open steel flare and wears a crown cap)
    scx, scz = 5500, 1900
    box(mb, scx - 520, scx + 520, 0, 220, scz - 520, scz + 520,
        {'px': ('concrete_dark', (1, 1)), 'mx': ('concrete_dark', (1, 1)),
         'pz': ('concrete_dark', (1, 1)), 'mz': ('concrete_dark', (1, 1)),
         'py': ('concrete_dark', (1, 1))})
    # open lattice flare (steel sleeve), wide at the roof, narrowing up
    stack_frustum(mb, scx, scz, 220, 1500, 440, 285, 10, 'metal')
    for ry in (620, 1080):
        t = (ry - 220) / 1280.0
        rr = 440 + (285 - 440) * t
        stack_frustum(mb, scx, scz, ry, ry + 75, rr + 32, rr + 32, 10, 'metal')
    # striped cylinder: 10 banded segments, white concrete / rust alternately
    for i in range(10):
        y0 = 1500 + i * 320
        y1 = y0 + 320
        r0 = 285 + (225 - 285) * (y0 - 1500) / 3200.0
        r1 = 285 + (225 - 285) * (y1 - 1500) / 3200.0
        stack_frustum(mb, scx, scz, y0, y1, r0, r1, 12, 'concrete' if i % 2 == 0 else 'chimney')
    # collar ring where the cylinder meets the crown
    stack_frustum(mb, scx, scz, 4700, 4790, 300, 300, 12, 'metal')
    stack_frustum(mb, scx, scz, 4665, 4700, 232, 300, 12, 'metal')
    # upper cylinder + crown ring + cap
    stack_frustum(mb, scx, scz, 4790, 5080, 224, 214, 12, 'concrete')
    stack_frustum(mb, scx, scz, 5080, 5200, 330, 330, 12, 'metal')
    disc(mb, scx, scz, 5200, 330, 12, 'metal', up=True)
    stack_frustum(mb, scx, scz, 5200, 5320, 200, 185, 10, 'metal')
    disc(mb, scx, scz, 5320, 185, 10, 'metal', up=True)

    # --- big lattice tower crane (right of the stack, as in the photo) ---
    kx, kz = 8100, -2400
    face_grid(mb, (kx + 130, 0, kz), (kx - 130, 0, kz), (kx - 130, 4200, kz), (kx + 130, 4200, kz),
              1, 6, 'metal', (0, 0, -1))
    face_grid(mb, (kx, 0, kz - 130), (kx, 0, kz + 130), (kx, 4200, kz + 130), (kx, 4200, kz - 130),
              1, 6, 'metal', (-1, 0, 0))
    # lattice rungs on both mast planes (the visible cross-bracing rhythm)
    for ry in range(500, 4200, 600):
        box(mb, kx - 130, kx + 130, ry, ry + 28, kz - 12, kz + 12,
            {'pz': ('metal', (2, 1)), 'mz': ('metal', (2, 1)), 'py': ('metal', (2, 1))})
        box(mb, kx - 12, kx + 12, ry, ry + 28, kz - 130, kz + 130,
            {'pz': ('metal', (2, 1)), 'mz': ('metal', (2, 1)), 'py': ('metal', (2, 1))})
    box(mb, kx, kx + 1900, 4020, 4100, kz - 45, kz + 45,
        {'pz': ('metal', (6, 1)), 'mz': ('metal', (6, 1)), 'py': ('metal', (6, 1))})
    box(mb, kx - 700, kx, 4020, 4100, kz - 45, kz + 45,
        {'pz': ('metal', (3, 1)), 'mz': ('metal', (3, 1)), 'py': ('metal', (3, 1))})
    box(mb, kx - 700, kx - 500, 3930, 4030, kz - 130, kz + 130,
        {'px': ('concrete_dark', (1, 1)), 'mx': ('concrete_dark', (1, 1)),
         'pz': ('concrete_dark', (1, 1)), 'mz': ('concrete_dark', (1, 1))})
    # hook cable + load line
    face_grid(mb, (kx + 1765, 3150, kz - 6), (kx + 1750, 3150, kz - 6), (kx + 1750, 4020, kz - 6),
              (kx + 1765, 4020, kz - 6), 1, 2, 'metal', (0, 0, -1))
    box(mb, kx + 1700, kx + 1820, 3080, 3160, kz - 60, kz + 60,
        {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
         'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)), 'py': ('metal', (1, 1))})

    # --- small crane far west (as in the photo's left edge) ---
    mx2, mz2 = 4200, -2600
    face_grid(mb, (mx2 + 90, 0, mz2), (mx2 - 90, 0, mz2), (mx2 - 90, 1450, mz2), (mx2 + 90, 1450, mz2),
              1, 4, 'metal', (0, 0, -1))
    face_grid(mb, (mx2, 0, mz2 - 90), (mx2, 0, mz2 + 90), (mx2, 1450, mz2 + 90), (mx2, 1450, mz2 - 90),
              1, 4, 'metal', (-1, 0, 0))
    box(mb, mx2 - 350, mx2 + 700, 1350, 1410, mz2 - 35, mz2 + 35,
        {'pz': ('metal', (4, 1)), 'mz': ('metal', (4, 1)), 'py': ('metal', (4, 1))})

    # --- lighting mast in front of the facade (the pole in the photo) ---
    lx, lz = 7000, -1900
    face_grid(mb, (lx + 35, 0, lz), (lx - 35, 0, lz), (lx - 35, 1650, lz), (lx + 35, 1650, lz),
              1, 3, 'metal', (0, 0, -1))
    face_grid(mb, (lx, 0, lz - 35), (lx, 0, lz + 35), (lx, 1650, lz + 35), (lx, 1650, lz - 35),
              1, 3, 'metal', (-1, 0, 0))
    box(mb, lx - 160, lx + 160, 1650, 1730, lz - 70, lz + 70,
        {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
         'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)), 'py': ('metal', (1, 1))})
    return mb


def build_u1():
    mb = MeshBuilder('u1_block')
    # reactor building
    box(mb, -10500, -8300, 0, 1800, -800, 800,
        {'pz': ('concrete', (8, 6)), 'mz': ('concrete', (8, 6)),
         'px': ('concrete', (4, 6)), 'mx': ('concrete_dark', (4, 6)),
         'py': ('roof_metal', (8, 4))})
    # window band on the south face
    window_wall(mb, -10500, -8300, 700, 1100, -810, 8, 2, 'concrete', -1)
    # short turbine hall
    box(mb, -12200, -10500, 0, 950, -750, 750,
        {'pz': ('brick', (6, 4)), 'mz': ('brick', (6, 4)),
         'mx': ('brick', (4, 4)), 'px': ('concrete_dark', (3, 4)),
         'py': ('roof_metal', (6, 3))})
    window_wall(mb, -12200, -10500, 450, 800, -760, 6, 2, 'brick', -1)
    # roof boxes
    for rx in (-9900, -8900):
        box(mb, rx - 250, rx + 250, 1800, 2050, -300, 300,
            {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
             'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)), 'py': ('metal', (1, 1))})
    return mb


def build_u2_u3():
    mb = MeshBuilder('u2_u3')
    for cx in (-2000, 2600):
        box(mb, cx - 900, cx + 900, 0, 1750, -800, 800,
            {'pz': ('concrete', (5, 4)), 'mz': ('concrete', (5, 4)),
             'px': ('concrete', (2, 4)), 'mx': ('concrete', (2, 4)),
             'py': ('roof_metal', (5, 2))})
        window_wall(mb, cx - 900, cx + 900, 700, 1100, -810, 4, 1, 'concrete', -1)
        box(mb, cx - 200, cx + 200, 1750, 1950, -250, 250,
            {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
             'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)), 'py': ('metal', (1, 1))})
    return mb


def build_vent_stack():
    mb = MeshBuilder('vent_stack')
    # the tall general vent stack behind Unit 3
    cx, cz = 2900, 2200
    box(mb, cx - 225, cx + 225, 0, 220, cz - 225, cz + 225,
        {'px': ('concrete_dark', (1, 1)), 'mx': ('concrete_dark', (1, 1)),
         'pz': ('concrete_dark', (1, 1)), 'mz': ('concrete_dark', (1, 1)),
         'py': ('concrete_dark', (1, 1))})
    stack_frustum(mb, cx, cz, 220, 6250, 215, 130, 16, 'chimney')
    disc(mb, cx, cz, 6250, 130, 16, 'metal', up=True)
    disc(mb, cx, cz, 220, 215, 16, 'concrete_dark', up=False)
    return mb


def build_cooling_towers():
    mb = MeshBuilder('cooling_towers')
    for cx in (-2600, -6600):
        cz = 4200
        disc(mb, cx, cz, 0, 1900, 20, 'concrete_dark', up=False)
        lo, _ = stack_frustum(mb, cx, cz, 0, 1500, 1900, 1500, 20, 'tower')
        stack_frustum(mb, cx, cz, 1500, 3600, 1500, 1230, 20, 'tower')
        stack_frustum(mb, cx, cz, 3600, 5000, 1230, 1420, 20, 'tower')
        # top rim
        hi = ring(mb, cx, cz, 5150, 1420, 20)
        hi2 = ring(mb, cx, cz, 5150, 1330, 20)
        for i in range(20):
            j = (i + 1) % 20
            mb.quad(hi[i], hi[j], hi2[j], hi2[i], 'concrete_dark', None)
    return mb


def build_admin():
    mb = MeshBuilder('admin')
    box(mb, -12600, -11200, 0, 700, -3900, -2700,
        {'pz': ('brick', (5, 3)), 'mz': ('brick', (5, 3)),
         'px': ('brick', (2, 3)), 'mx': ('brick', (2, 3)),
         'py': ('roof_metal', (5, 2))})
    window_wall(mb, -12600, -11200, 200, 560, -3910, 5, 1, 'brick', -1)
    window_wall(mb, -12600, -11200, 200, 560, -2690, 5, 1, 'brick', +1)
    # canopy
    box(mb, -12150, -11650, 280, 340, -4080, -3900,
        {'py': ('roof_metal', (1, 1)), 'mz': ('metal', (1, 1)),
         'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1))})
    return mb


def build_checkpoint():
    mb = MeshBuilder('checkpoint')
    # pavilion
    box(mb, -13350, -12850, 0, 220, -3350, -2850,
        {'pz': ('concrete_dark', (1, 1)), 'mz': ('concrete_dark', (1, 1)),
         'px': ('concrete_dark', (1, 1)), 'mx': ('concrete_dark', (1, 1)),
         'py': ('roof_metal', (1, 1))})
    window_wall(mb, -13350, -12850, 80, 180, -2840, 2, 1, 'concrete_dark', +1)
    # barrier: posts + pole
    for px in (-12700, -12100):
        box(mb, px - 15, px + 15, 0, 110, -3015, -2985,
            {'px': ('hazard', (1, 1)), 'mx': ('hazard', (1, 1)),
             'pz': ('hazard', (1, 1)), 'mz': ('hazard', (1, 1)), 'py': ('metal', (1, 1))})
    box(mb, -12700, -12100, 95, 115, -3005, -2995,
        {'pz': ('hazard', (3, 1)), 'mz': ('hazard', (3, 1)),
         'py': ('hazard', (3, 1)), 'mx': ('hazard', (1, 1)), 'px': ('hazard', (1, 1))})
    return mb


def build_fence():
    mb = MeshBuilder('fence')
    x = -13500
    while x <= 13500:
        box(mb, x - 10, x + 10, 0, 120, -5810, -5790,
            {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
             'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)), 'py': ('metal', (1, 1))})
        x += 2000
    # two long rails
    box(mb, -13500, 13500, 40, 55, -5808, -5792,
        {'pz': ('rust', (16, 1)), 'mz': ('rust', (16, 1)), 'py': ('rust', (16, 1))})
    box(mb, -13500, 13500, 95, 110, -5808, -5792,
        {'pz': ('rust', (16, 1)), 'mz': ('rust', (16, 1)), 'py': ('rust', (16, 1))})
    return mb


def build_misc():
    mb = MeshBuilder('misc_yard')
    # transformer boxes
    for tx in (5200, 5800, 6400):
        box(mb, tx - 220, tx + 220, 0, 320, -2300, -1860,
            {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
             'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)), 'py': ('metal', (1, 1))})
    # pipe run along the yard
    box(mb, -1000, 6200, 140, 200, -1560, -1500,
        {'pz': ('rust', (16, 1)), 'mz': ('rust', (16, 1)), 'py': ('rust', (16, 1))})
    for px in range(-1000, 6201, 900):
        box(mb, px - 25, px + 25, 0, 150, -1580, -1480,
            {'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)),
             'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1))})
    # crates near the hall
    for i, (cx, cz) in enumerate(((4200, -1450), (4600, -1350), (4400, -1750))):
        s = 200 + 40 * i
        box(mb, cx - s / 2, cx + s / 2, 0, s, cz - s / 2, cz + s / 2,
            {'px': ('rust', (1, 1)), 'mx': ('rust', (1, 1)),
             'pz': ('rust', (1, 1)), 'mz': ('rust', (1, 1)), 'py': ('rust', (1, 1))})
    # low foreground shed (right of the start view, as in the reference photo)
    box(mb, 8500, 9300, 0, 300, -5450, -4950,
        {'pz': ('brick', (2, 1)), 'mz': ('brick', (2, 1)),
         'px': ('brick', (1, 1)), 'mx': ('brick', (1, 1)),
         'py': ('roof_metal', (2, 1))})
    box(mb, 8650, 8950, 300, 340, -5250, -4950,
        {'pz': ('metal', (1, 1)), 'mz': ('metal', (1, 1)),
         'px': ('metal', (1, 1)), 'mx': ('metal', (1, 1)), 'py': ('metal', (1, 1))})
    # rubble piles near the sarcophagus breach side
    for rx, rz in ((6200, 900), (5900, 1200), (6500, 1300)):
        box(mb, rx - 300, rx + 300, 0, 120, rz - 250, rz + 250,
            {'px': ('rubble', (1, 1)), 'mx': ('rubble', (1, 1)),
             'pz': ('rubble', (1, 1)), 'mz': ('rubble', (1, 1)),
             'py': ('rubble', (1, 1))})
    return mb


# ----------------------------------------------------------------- config ---

def write_config():
    text = (
        "// Черновой уровень ЧАЭС (draft) - сгенерирован scripts/build_chaes_draft.py\r\n"
        "// Мир: 4-й блок со старым саркофагом, 1-й блок, труба, градирни, АБК, КПП\r\n"
        "\r\n"
        "WORLD_MODEL=/gamedata/maps/chaes/chaes_draft.3d\r\n"
        "WORLD_TEXTURE=/gamedata/maps/chaes/chaes_atlas.png\r\n"
        "WORLD_SCALE=24\r\n"
        "\r\n"
        # Color sky: the draft ships no /sky/ss.png texture. SKYBOX_COLOR is the
        # solid dome (matches the soft previews); ground color = fog horizon.
        "SKYBOX_COLOR=150,153,158\r\n"
        "SKYBOX_GROUND_COLOR=74,130,206\r\n"
        "SKYBOX_ALWAYS=1\r\n"
        "\r\n"
        "MUSIC=/gamedata/sounds/ambient/amc1.mp3\r\n"
        "\r\n"
        "DIST=22000\r\n"
        "CHUNK_SIZE=39000\r\n"
        "DELETE_IN_DISTANCE=1\r\n"
        "\r\n"
        # Feet sit ON the ground plane (engine calcPart needs the point on a
        # polygon or inside a room box: ground mesh y is [-40..0] model units).
        "START=240000,0,-124800;\r\n"
        "\r\n"
        "FOGD=18000\r\n"
        "FOGCR=74\r\n"
        "FOGCG=130\r\n"
        "FOGCB=206\r\n"
        "DMODE=3\r\n"
        "\r\n"
        "WEATHER=RAIN\r\n"
        "WEATHER_PARTICLES_COUNT=140\r\n"
        "WEATHER_PARTICLES_SIZE=22\r\n"
    )
    with open(os.path.join(OUT_OVERLAY, 'level14.txt'), 'wb') as f:
        f.write(text.encode('cp1251'))


def write_readme(report):
    text = f"""Черновой уровень ЧАЭС (draft)
=============================

Сгенерировано scripts/build_chaes_draft.py (детерминированно, фиксированный seed).
Проверка и превью: python3 scripts/chaes_check.py

Файлы
-----
- configs/chaes/level14.txt                        - конфиг уровня (CP1251)
- configs/chaes/gamedata/maps/chaes/chaes_draft.3d - world-модель (формат Quantum .3d)
- configs/chaes/gamedata/maps/chaes/chaes_atlas.png- черновой атлас 256x256 (процедурный)
- chaes_draft/preview_*.png                        - превью (программный растерайзер)
- configs/chaes/                                   - готовый каталог для --resource-overlay

Каждый меш .3d = одна комната движка (Room.createFrom3d). Волдинг CCW снаружи
(нормаль правой руки наружу, y-up) — как в CBlock1_00.3d / checkpoint_sign_lowpoly.3d.
Юниты мира = миллиметры (уровень глаз игрока 1503); модель в масштабе 1/24,
в конфиге WORLD_SCALE=24.

Геометрия и бюджет
------------------
{report}

Раскладка: основной бюджет - 4-й блок со старым саркофагом (арка, обрушенная
гребёнка западного фасада, мачта вентиляции, машинный зал), затем 1-й блок,
затем труба, градирни, АБК, КПП, забор, двор с трансформаторами и трубами.
Запас бюджета (~10000 треугольников уровня) оставлен под вашу детализацию -
в первую очередь в u4_sarcophagus.

Черновые текстуры: процедурный атлас (бетон, ржавчина, металл, асфальт,
трава, стекло, предупреждающие полосы, панель саркофага, кирпич, бетон градирен,
полосы трубы, щебень). UV-байты 1:1 на блоки атласа (тексель = uv*size >> 8).
Весь мир — один текстурный слот (slot 0): единственный атлас в WORLD_TEXTURE,
все полигоны модели с material 0, других слотов нет.

Структура для движка (HouseCreator): каждый меш — комната, ПОСЛЕДНИЙ меш —
порталы (квады-связи между комнатами, в полигон-рендер не попадают). Портал
связывает две комнаты, если его вершины совпадают с вершинами обеих (допуск 25
мировых единиц). У нас: земля — комната 0, здания — комнаты, последний меш —
силуэтные порталы здание↔земля (они же окно видимости для портального отсчёта).

Сборка в игру
-------------
Сборка test/game jar с оверлеем (см. res/README.md):
  python3 scripts/build_cldc.py --ecj-jar ... --api-dir ... --proguard-jar ... \\
      --resource-archive '<путь к q 92 20251201y.jar.zip>' \\
      --resource-overlay configs/chaes ...
Ресурсы уровня попадут в jar как /level14.txt и /gamedata/maps/chaes/*.
Проба уровней: tests/m3g/StlkrLevelsProbe.java с -Dlevel.probe=14.

Чего ещё нет (черновик)
-----------------------
- Лайтмапы: запечь оффлайн-лайтмаппером (см. docs/blink_light.md, readme
  lightmapper.txt в ресурсах) и выставить LIGHTMAP=<файл>.vla.
- Молния: включается механиками игры; на уровне дождь задан (WEATHER=RAIN).
- Объекты: КПП-укреля, ежи и т.п. добавляются секциями [OBJECT] с MODEL=.
- Коллизии/порталы: считаются движком (CHUNK_SIZE/CHUNK_COLLISION_SIZE);
  старт игрока лежит на меше ground - проверка startRoom пройдена.
- Детализация: щёлкать бюджетом в u4_sarcophagus (фасад, обвал, кровля).
"""
    with open(os.path.join(OUT_DOCS, 'README.txt'), 'w', encoding='utf-8') as f:
        f.write(text)


# ------------------------------------------------------------------- main ---

def main():
    os.makedirs(OUT_MAPDIR, exist_ok=True)
    os.makedirs(OUT_DOCS, exist_ok=True)

    img = build_atlas()
    img.save(os.path.join(OUT_MAPDIR, 'chaes_atlas.png'))

    zones = [
        build_u4_complex(),
        build_u1(),
        build_u2_u3(),
        build_vent_stack(),
        build_cooling_towers(),
        build_admin(),
        build_checkpoint(),
        build_fence(),
        build_misc(),
    ]
    ground = build_ground()

    # Engine HouseCreator convention: the LAST mesh of a world model is the
    # PORTAL mesh (linking rooms for portal-culling visibility); every other
    # mesh is a room. Portal quads link any two meshes whose vertices match
    # within 25 world units. One silhouette quad per building links it to the
    # ground room and gives the renderer a generous visibility window (portal
    # projections are two-sided: no backface test).
    portals = MeshBuilder('portals')
    for mb in zones:
        xs = [v[0] for v in mb.verts]
        ys = [v[1] for v in mb.verts]
        zs = [v[2] for v in mb.verts]
        x0, x1, h, z0 = min(xs), max(xs), max(ys), min(zs)
        a = portals.v(x0, 0, z0)
        b = portals.v(x1, 0, z0)
        c = portals.v(x1, h, z0)
        d = portals.v(x0, h, z0)
        portals.quad(a, b, c, d, 'metal')
        for p in ((x0, 0, z0), (x1, 0, z0), (x1, h, z0), (x0, h, z0)):
            mb.v(*p)      # shared coords on the building side
            ground.v(*p)  # ...and on the ground side

    # rooms: ground first, buildings next; portals LAST (engine convention).
    meshes = [ground] + zones + [portals]

    out = bytearray()
    out += struct.pack('>i', len(meshes))
    lines = []
    total = 0
    for mb in meshes:
        out += mb.emit()
        t = mb.tri_count()
        total += t
        lines.append(f"  {mb.name:<16} quads={len(mb.quads):5d} tris={len(mb.tris):4d}"
                     f" verts={len(mb.verts):5d}  tri-equiv={t:5d}")
    with open(os.path.join(OUT_MAPDIR, 'chaes_draft.3d'), 'wb') as f:
        f.write(out)

    report = '\n'.join(lines) + f"\n  ИТОГО tri-equiv: {total}"
    print('\n'.join(lines))
    print('TOTAL tri-equiv:', total)

    write_config()
    write_readme(report)
    print('written:', OUT_MAPDIR)
    print('written:', os.path.join(OUT_OVERLAY, 'level14.txt'))
    print('written:', os.path.join(OUT_DOCS, 'README.txt'))


if __name__ == '__main__':
    main()
