#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Engine-faithful software viewer for Quantum .3d models.

Emulates the game's software pipeline exactly as disassembled from
Quantum_Sym9_Mode9.jar:
  * parse        Room.createFrom3d: file face (a,b,c[,d]) -> engine (c,b,a)/(d,c,b,a),
                 UV pairs follow their vertices; face marker (-32768, tex).
  * project      DirectX7.transformAndProjectVertices: camera matrix rows =
                 (side, up, dir); u = -(up·v + m13)  (y-flip), depth = dir·v + m23;
                 for depth>=0: sx = t + centreX, sy = u + centreY (ORTHOGRAPHIC).
  * cull         Polygon3V.isVisible: cr=(ax-bx)(by-cy)-(ay-by)(bx-cx) > 0 on engine order.
                 Polygon4V.isVisible: t1 = (a,b,d) cr > 0 OR t2 = (c,d,b) cr > 0.
  * sort         RenderObjectBuffer: DESC by sz; sz_tri = (a+b+c).rz*4/3, sz_quad = sum.
  * paint        painter's algorithm, flat or textured (uv byte -> texel: u*W>>8).

Usage:
  view_engine.py model.3d out_prefix [--cull ±1] [--mode flat|tex] [--scale S]
                 [--dist D] [--close] [--angles a1,a2,...] [--elev deg,deg]
"""
import sys, math, struct
from PIL import Image, ImageDraw

def parse(path):
    d = open(path, 'rb').read(); pos = 0
    def i16():
        nonlocal pos
        v = struct.unpack_from('>h', d, pos)[0]; pos += 2; return v
    def u8():
        nonlocal pos
        v = d[pos]; pos += 1
        return v
    nm = struct.unpack_from('>i', d, 0)[0]; pos = 4
    meshes = []
    for _ in range(nm):
        nv = i16()
        V = [list(struct.unpack_from('>hhh', d, pos + 6 * i)) for i in range(nv)]
        pos += 6 * nv
        F = []
        for kind in (3, 4):
            n = i16()
            for _ in range(n):
                pre = None
                if struct.unpack_from('>h', d, pos)[0] == -32768:
                    pre = d[pos:pos+4]; pos += 4
                    tex = struct.unpack_from('>h', pre, 2)[0]
                else:
                    tex = 0
                idxs = [i16() for _ in range(kind)]
                uvs = [(u8(), u8()) for _ in range(kind)]
                # engine order = reversed file order (createFrom3d ctor args)
                idxs_e = idxs[::-1]
                uvs_e = uvs[::-1]
                F.append({'idx': idxs_e, 'uv': uvs_e, 'tex': tex, 'kind': kind})
        meshes.append({'V': V, 'F': F})
    return meshes

def cr(ax, ay, bx, by, cx, cy):
    return (ax-bx)*(by-cy) - (ay-by)*(bx-cx)

class Cam:
    def __init__(self, pos, yaw_deg, pitch_deg, w, h, cull):
        # engine camera: dir row = view direction (depth positive into scene)
        # pitch_deg = elevation of camera ABOVE target; look direction points DOWN by it
        yaw = math.radians(yaw_deg); pit = math.radians(pitch_deg)
        f = (math.sin(yaw)*math.cos(pit), -math.sin(pit), math.cos(yaw)*math.cos(pit))
        world_up = (0.0, 1.0, 0.0)
        if cull >= 0:
            r = (f[1]*world_up[2]-f[2]*world_up[1], f[2]*world_up[0]-f[0]*world_up[2], f[0]*world_up[1]-f[1]*world_up[0])
        else:
            r = (world_up[1]*f[2]-world_up[2]*f[1], world_up[2]*f[0]-world_up[0]*f[2], world_up[0]*f[1]-world_up[1]*f[0])
        n = math.sqrt(r[0]**2+r[1]**2+r[2]**2) or 1.0
        r = (r[0]/n, r[1]/n, r[2]/n)
        u = (r[1]*f[2]-r[2]*f[1], r[2]*f[0]-r[0]*f[2], r[0]*f[1]-r[1]*f[0])
        self.r, self.u, self.f, self.pos = r, u, f, pos
        self.w, self.h = w, h
        self.cx, self.cy = w/2, h/2

    def project(self, v):
        dx, dy, dz = v[0]-self.pos[0], v[1]-self.pos[1], v[2]-self.pos[2]
        t = dx*self.r[0] + dy*self.r[1] + dz*self.r[2]     # camera x
        y = dx*self.u[0] + dy*self.u[1] + dz*self.u[2]     # camera y
        dep = dx*self.f[0] + dy*self.f[1] + dz*self.f[2]   # depth (rz)
        z = getattr(self, 'zoom', 1.0)
        return (t*z + self.cx, -y*z + self.cy, dep)        # sy = -camY + centreY

def render(mesh, cam, mode='flat', bolt_range=None, atlas=None, shade=(1.0,1.0,1.0)):
    V, F = mesh['V'], mesh['F']
    proj = [cam.project(v) for v in V]
    W, H = cam.w, cam.h
    img = Image.new('RGB', (W, H), (255, 0, 255))          # magenta bg = hole
    dr = ImageDraw.Draw(img)
    faces = []
    bolt_px = 0
    for fi, f in enumerate(F):
        idx = f['idx']; k = f['kind']
        P = [proj[i] for i in idx]
        if min(p[2] for p in P) <= 0: continue
        if max(p[0] for p in P) < 0 or min(p[0] for p in P) >= W: continue
        if max(p[1] for p in P) < 0 or min(p[1] for p in P) >= H: continue
        (ax, ay, _), (bx, by, _), (cx, cy, _) = P[0], P[1], P[2]
        if k == 3:
            if cr(ax, ay, bx, by, cx, cy) <= 0: continue
            sz = (P[0][2] + P[1][2] + P[2][2]) * 4 // 3
        else:
            (dx, dy, _) = P[3]
            t1 = cr(ax, ay, bx, by, dx, dy)
            t2 = cr(cx, cy, dx, dy, bx, by)
            if t1 <= 0 and t2 <= 0: continue
            sz = P[0][2] + P[1][2] + P[2][2] + P[3][2]
        faces.append((sz, fi, f, P))
    faces.sort(key=lambda s: -s[0])                          # DESC: far first
    for sz, fi, f, P in faces:
        pts = [(p[0], p[1]) for p in P]
        is_bolt = bolt_range and all(bolt_range[0] <= i <= bolt_range[1] for i in f['idx'])
        if mode == 'flat':
            col = (120, 150, 255) if is_bolt else (205, 205, 205)
            dr.polygon(pts, fill=col, outline=(30, 30, 30))
        else:
            # textured affine (per tri) from atlas
            if atlas is None:
                dr.polygon(pts, fill=(180, 180, 180))
            else:
                tex_tri(atlas, img, f, P, shade)
            dr.polygon(pts, outline=(0, 0, 0))
    return img, len(faces)

def tex_tri(atlas, img, f, P, shade):
    aw, ah = atlas.size
    ap = atlas.load(); ip = img.load()
    idx = f['idx']; uvs = f['uv']
    tris = [(0, 1, 2)] if f['kind'] == 3 else [(0, 1, 2), (0, 2, 3)]
    for (i0, i1, i2) in tris:
        x0, y0 = P[i0][0], P[i0][1]; x1, y1 = P[i1][0], P[i1][1]; x2, y2 = P[i2][0], P[i2][1]
        u0, v0 = uvs[i0]; u1, v1 = uvs[i1]; u2, v2 = uvs[i2]
        u0 = u0*aw >> 8; u1 = u1*aw >> 8; u2 = u2*aw >> 8
        v0 = v0*ah >> 8; v1 = v1*ah >> 8; v2 = v2*ah >> 8
        det = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)
        if det == 0: continue
        minx = int(max(0, min(x0, x1, x2))); maxx = int(min(img.size[0]-1, max(x0, x1, x2)))
        miny = int(max(0, min(y0, y1, y2))); maxy = int(min(img.size[1]-1, max(y0, y1, y2)))
        for py in range(miny, maxy+1):
            for px in range(minx, maxx+1):
                w0 = ((x1-px)*(y2-py) - (x2-px)*(y1-py)) / det
                w1 = ((x2-px)*(y0-py) - (x0-px)*(y2-py)) / det
                w2 = 1.0 - w0 - w1
                if w0 < -0.001 or w1 < -0.001 or w2 < -0.001: continue
                tu = int(w0*u0 + w1*u1 + w2*u2); tv = int(w0*v0 + w1*v1 + w2*v2)
                if 0 <= tu < aw and 0 <= tv < ah:
                    c = ap[tu, tv]
                    ip[px, py] = (int(c[0]*shade[0]), int(c[1]*shade[1]), int(c[2]*shade[2]))

def main():
    import argparse
    ap_ = argparse.ArgumentParser()
    ap_.add_argument('model'); ap_.add_argument('prefix')
    ap_.add_argument('--cull', type=int, default=1)
    ap_.add_argument('--mode', default='flat')
    ap_.add_argument('--dist', type=float, default=170.0)
    ap_.add_argument('--elev', default='6')
    ap_.add_argument('--angles', default='0,30,60,90,120,150,180,210,240,270,300,330')
    ap_.add_argument('--center', default='-25,286,49')
    ap_.add_argument('--size', default='360,320')
    ap_.add_argument('--atlas', default='')
    ap_.add_argument('--bolt', default='368,378')
    ap_.add_argument('--mesh', type=int, default=0)
    ap_.add_argument('--zoom', type=float, default=1.0)
    a = ap_.parse_args()
    meshes = parse(a.model)
    mesh = meshes[a.mesh]
    cx, cy, cz = [int(x) for x in a.center.split(',')]
    w, h = [int(x) for x in a.size.split(',')]
    bolt = tuple(int(x) for x in a.bolt.split(',')) if a.bolt else None
    atlas = Image.open(a.atlas).convert('RGB') if a.atlas else None
    angles = [int(x) for x in a.angles.split(',')]
    elevs = [int(x) for x in a.elev.split(',')]
    outs = []
    for el in elevs:
        row = []
        for az in angles:
            pos = (cx + a.dist*math.sin(math.radians(az+180)),
                   cy + a.dist*math.sin(math.radians(el)),
                   cz + a.dist*math.cos(math.radians(az+180)))
            cam = Cam(pos, az, el, w, h, a.cull)
            cam.zoom = a.zoom
            img, nf = render(mesh, cam, mode=a.mode, bolt_range=bolt, atlas=atlas)
            p = f"{a.prefix}_az{az}_el{el}.png"
            img.save(p)
            row.append((p, nf))
        outs.append(row)
    # montage
    if outs:
        cols = len(angles)
        m = Image.new('RGB', (cols*w//2, len(elevs)*h//2), (0, 0, 0))
        for ri, row in enumerate(outs):
            for ci, (p, _) in enumerate(row):
                t = Image.open(p).resize((w//2, h//2))
                m.paste(t, (ci*w//2, ri*h//2))
        mp = a.prefix + '_montage.png'
        m.save(mp)
        print('MONTAGE', mp, 'faces per view:', [[nf for _, nf in row] for row in outs])

if __name__ == '__main__':
    main()
