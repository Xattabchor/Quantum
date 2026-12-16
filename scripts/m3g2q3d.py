#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""m3g2q3d — bake M3G (JSR-184) animated models into Quantum .3d morph frames.

The .3d layout is byte-compatible with Room.createFrom3d (the engine's own
reader): int32 nMeshes, then per mesh: int16 nVerts, verts (3*int16 BE),
int16 nTris, tris (3*int16 + 6*u8 UV), int16 nQuads, quads (4*int16 + 8*u8),
with stateful texture markers (-32768, texIndex).

M3G format follows Nokia m3gcore m3g_loader.c (little-endian):
  sections [u8 compressed][u32 total][u32 inflated][payload][u32 adler],
  objects  [u8 type][u32 len][data]. Object3D base: userID, animTrack refs,
  user params. Transformable: T,S,O (angle-deg,axis) + generic 4x4.
  Node: flags + alignment. Animation = KeyframeSequence + Track + Controller.

Frames are baked at keyframe times (exact authored poses); Quantum's
Morphing then lerps between them in-game, like army.3d (mesh-per-frame).

Usage:
  m3g2q3d.py model.m3g out.3d [--frames N] [--scale S] [--flip] [--sparse]
"""
import sys, struct, math, argparse

# ---------------------------------------------------------------- parser

class R:
    def __init__(self, d, p=0):
        self.d = d; self.p = p
    def u8(self):
        v = self.d[self.p]; self.p += 1; return v
    def i8(self):
        v = struct.unpack_from('<b', self.d, self.p)[0]; self.p += 1; return v
    def u16(self):
        v = struct.unpack_from('<H', self.d, self.p)[0]; self.p += 2; return v
    def i32(self):
        v = struct.unpack_from('<i', self.d, self.p)[0]; self.p += 4; return v
    def u32(self):
        v = struct.unpack_from('<I', self.d, self.p)[0]; self.p += 4; return v
    def f32(self):
        v = struct.unpack_from('<f', self.d, self.p)[0]; self.p += 4; return v
    def bytes(self, n):
        v = self.d[self.p:self.p+n]; self.p += n; return v
    def cstr(self):
        s = bytearray()
        while self.d[self.p] != 0:
            s.append(self.d[self.p]); self.p += 1
        self.p += 1
        return s.decode('latin1')

MAGIC = bytes([0xAB,0x4A,0x53,0x52,0x31,0x38,0x34,0xBB,0x0D,0x0A,0x1A,0x0A])

TYPES = {0:'Header',1:'AnimationController',2:'AnimationTrack',3:'Appearance',
         4:'Background',5:'Camera',6:'CompositingMode',7:'Fog',8:'PolygonMode',
         9:'Group',10:'Image2D',11:'TriangleStripArray',12:'Light',13:'Material',
         14:'Mesh',15:'MorphingMesh',16:'SkinnedMesh',17:'Texture2D',18:'Sprite',
         19:'KeyframeSequence',20:'VertexArray',21:'VertexBuffer',22:'World',
         255:'ExternalReference'}

import zlib

def parse_file(path):
    d = open(path, 'rb').read()
    assert d[:12] == MAGIC, 'not an M3G file'
    pos = 12
    objs = []           # list of dicts: {type, data, num}
    while pos < len(d):
        comp = d[pos]
        total, infl = struct.unpack_from('<II', d, pos+1)
        payload = d[pos+9 : pos+total-4]
        if comp == 1:
            payload = zlib.decompress(payload)
        assert len(payload) == infl
        p = 0
        while p < len(payload):
            otype = payload[p]
            olen = struct.unpack_from('<I', payload, p+1)[0]
            odata = payload[p+5 : p+5+olen]
            objs.append({'type': otype, 'data': odata, 'num': len(objs)+1})
            p += 5 + olen
        pos += total
    return objs

def parse_object3d(r):
    user_id = r.u32()
    tracks = [r.u32() for _ in range(r.u32())]
    params = []
    for _ in range(r.u32()):
        pid = r.u32(); plen = r.u32()
        params.append((pid, r.bytes(plen)))
    return user_id, tracks, params

def parse_transformable(r):
    user_id, tracks, params = parse_object3d(r)
    comp = None; generic = None
    if r.u8():
        comp = (r.f32(), r.f32(), r.f32(),      # translation
                r.f32(), r.f32(), r.f32(),      # scale
                r.f32(), r.f32(), r.f32(), r.f32())  # orientation angle,axis
    if r.u8():
        generic = [r.f32() for _ in range(16)]
    return {'user_id': user_id, 'tracks': tracks, 'comp': comp, 'generic': generic}

def parse_node(r):
    t = parse_transformable(r)
    t['rendering'] = r.u8(); t['picking'] = r.u8()
    t['alpha'] = r.u8(); t['scope'] = r.u32()
    t['align'] = None
    if r.u8():
        t['align'] = (r.u8(), r.u8(), r.u32(), r.u32())  # zt,yt,zNode,yNode
    return t

def decode_objects(objs):
    extrefs = {}
    for o in objs:
        t = o['type']; d = o['data']; r = R(d)
        if t == 0:
            o['ver'] = (r.u8(), r.u8()); o['has_refs'] = r.u8()
            o['file_size'] = r.u32(); o['content_size'] = r.u32()
            o['authoring'] = r.cstr()
        elif t == 255:
            o['uri'] = r.cstr(); extrefs[o['num']] = o['uri']
        elif t == 19:   # KeyframeSequence
            o['obj3d'] = parse_object3d(r)
            o['interp'] = r.u8(); o['repeat'] = r.u8(); o['encoding'] = r.u8()
            o['duration'] = r.u32(); o['range_first'] = r.u32(); o['range_last'] = r.u32()
            o['components'] = r.u32(); o['nkeys'] = r.u32()
            comps = o['components']
            keys = []
            if o['encoding'] == 0:
                for i in range(o['nkeys']):
                    tm = r.i32()
                    keys.append((tm, [r.f32() for _ in range(comps)]))
            else:
                bias = [r.f32() for _ in range(comps)]
                scale = [r.f32() for _ in range(comps)]
                for i in range(o['nkeys']):
                    tm = r.i32()
                    if o['encoding'] == 1:
                        vals = [bias[j] + scale[j]*r.u8()/255.0 for j in range(comps)]
                    else:
                        vals = [bias[j] + scale[j]*r.u16()/65535.0 for j in range(comps)]
                    keys.append((tm, vals))
            o['keys'] = keys
        elif t == 1:    # AnimationController
            o['obj3d'] = parse_object3d(r)
            o['speed'] = r.f32(); o['weight'] = r.f32()
            o['active_from'] = r.i32(); o['active_to'] = r.i32()
            o['ref_seq_time'] = r.f32(); o['ref_world_time'] = r.i32()
        elif t == 2:    # AnimationTrack
            o['obj3d'] = parse_object3d(r)
            o['ks_ref'] = r.u32(); o['ac_ref'] = r.u32(); o['property'] = r.i32()
        elif t == 20:   # VertexArray
            o['obj3d'] = parse_object3d(r)
            comp_size = r.u8(); comps = r.u8(); enc = r.u8(); count = r.u16()
            vals = []
            prev = [0]*comps
            for i in range(count):
                cur = []
                for j in range(comps):
                    v = r.i8() if comp_size == 1 else struct.unpack_from('<h', d, r.p)[0]
                    if comp_size == 2: r.p += 2
                    prev[j] = v if enc == 0 else (prev[j] + v)
                    cur.append(prev[j])
                vals.append(cur)
            o['vcount'] = count; o['vcomps'] = comps; o['vvals'] = vals
        elif t == 21:   # VertexBuffer
            o['obj3d'] = parse_object3d(r)
            o['color'] = r.u32()
            o['pos_ref'] = r.u32()
            o['pos_bias'] = (r.f32(), r.f32(), r.f32()); o['pos_scale'] = r.f32()
            o['norm_ref'] = r.u32(); o['col_ref'] = r.u32()
            o['tex'] = []
            for i in range(r.u32()):
                ref = r.u32()
                bias = (r.f32(), r.f32(), r.f32()); sc = r.f32()
                o['tex'].append((ref, bias, sc))
        elif t == 11:   # TriangleStripArray
            o['obj3d'] = parse_object3d(r)
            enc = r.u8()
            if enc == 0:   start = r.u32(); idx = None
            elif enc == 1: start = r.u8();  idx = None
            elif enc == 2: start = r.u16(); idx = None
            elif enc == 128: start = None; idx = [r.u32() for _ in range(r.u32())]
            elif enc == 129: start = None; n = r.u32(); idx = [r.u8() for _ in range(n)]
            elif enc == 130: start = None; n = r.u32(); idx = [r.u16() for _ in range(n)]
            else: raise ValueError('tsa enc %d' % enc)
            lengths = [r.u32() for _ in range(r.u32())]
            if idx is None:
                idx = list(range(start, start + sum(lengths)))
            o['strips'] = lengths; o['indices'] = idx
        elif t == 14:   # Mesh
            o['node'] = parse_node(r)
            o['vb_ref'] = r.u32()
            o['submeshes'] = [(r.u32(), r.u32()) for _ in range(r.u32())]  # (ib, ap)
        elif t == 22:   # World (Group + camera + background)
            o['node'] = parse_node(r)
            o['children'] = [r.u32() for _ in range(r.u32())]
            o['cam_ref'] = r.u32(); o['bg_ref'] = r.u32()
        elif t == 9:    # Group
            o['node'] = parse_node(r)
            o['children'] = [r.u32() for _ in range(r.u32())]
        elif t == 17:   # Texture2D
            o['obj3d'] = parse_transformable(r)
            o['image_ref'] = r.u32()
            o['blend_rgb'] = r.bytes(3); o['blending'] = r.u8()
            o['wrap'] = r.bytes(2); o['filter'] = r.bytes(2)
        elif t == 3:    # Appearance
            o['obj3d'] = parse_object3d(r)
            o['layer'] = r.i8()
            o['comp_ref'] = r.u32(); o['fog_ref'] = r.u32()
            o['poly_ref'] = r.u32(); o['mat_ref'] = r.u32()
            o['tex_refs'] = [r.u32() for _ in range(r.u32())]
        else:
            pass  # opaque
    return extrefs

# ------------------------------------------------------------ animation

PROP = None  # property names by code, filled from data heuristics

def kfs_sample(ks, t):
    """Sample a KeyframeSequence at time t (millis), repeat-aware."""
    keys = ks['keys']
    t0 = keys[0][0]; t1 = keys[-1][0]
    if ks['repeat'] == 1 and t1 > t0:      # LOOP (closed)
        t = t0 + ((t - t0) % (t1 - t0))
    else:
        t = max(t0, min(t1, t))            # CONSTANT
    for i in range(len(keys)-1):
        ta, va = keys[i]; tb, vb = keys[i+1]
        if ta <= t <= tb:
            if tb == ta or ks['interp'] == 4:   # STEP
                return va
            s = (t - ta) / (tb - ta)
            return [va[j] + (vb[j]-va[j])*s for j in range(len(va))]
    return keys[-1][1]

def mat_identity():
    return [[1.,0,0,0],[0,1.,0,0],[0,0,1.,0],[0,0,0,1.]]

def mat_mul(a, b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def mat_t(x, y, z):
    m = mat_identity(); m[0][3] = x; m[1][3] = y; m[2][3] = z; return m

def mat_s(x, y, z):
    m = mat_identity(); m[0][0] = x; m[1][1] = y; m[2][2] = z; return m

def mat_rot(angle_deg, x, y, z):
    n = math.sqrt(x*x+y*y+z*z) or 1.0
    x, y, z = x/n, y/n, z/n
    a = math.radians(angle_deg)
    c, s, C = math.cos(a), math.sin(a), 1-math.cos(a)
    return [[x*x*C+c,   x*y*C-z*s, x*z*C+y*s, 0],
            [y*x*C+z*s, y*y*C+c,   y*z*C-x*s, 0],
            [z*x*C-y*s, z*y*C+x*s, z*z*C+c,   0],
            [0, 0, 0, 1]]

def mat_quat(q):
    """quaternion (x, y, z, w) -> rotation matrix (JSR-184 ORIENTATION tracks)."""
    x, y, z, w = q
    n = math.sqrt(x*x + y*y + z*z + w*w) or 1.0
    x, y, z, w = x/n, y/n, z/n, w/n
    return [[1-2*(y*y+z*z), 2*(x*y-z*w),   2*(x*z+y*w),   0],
            [2*(x*y+z*w),   1-2*(x*x+z*z), 2*(y*z-x*w),   0],
            [2*(x*z-y*w),   2*(y*z+x*w),   1-2*(x*x+y*y), 0],
            [0, 0, 0, 1]]

def node_matrix(obj, track_values):
    """Local matrix: T * R * S * G, track_values overrides comp fields."""
    comp = obj.get('comp')
    if comp:
        tx, ty, tz, sx, sy, sz, oa, ox, oy, oz = comp
    else:
        tx=ty=tz=0.; sx=sy=sz=1.; oa=0.; ox,oy,oz=0,0,1
    if 'translation' in track_values:
        tx, ty, tz = track_values['translation']
    if 'scale' in track_values:
        sx, sy, sz = track_values['scale']
    if 'orientation' in track_values:
        # animated orientation is a quaternion (x, y, z, w), NOT angle-axis
        R = mat_quat(track_values['orientation'])
    else:
        R = mat_rot(oa, ox, oy, oz)
    m = mat_mul(mat_t(tx, ty, tz), mat_mul(R, mat_s(sx, sy, sz)))
    if obj.get('generic'):
        g = obj['generic']
        gm = [[g[0],g[1],g[2],g[3]],[g[4],g[5],g[6],g[7]],
              [g[8],g[9],g[10],g[11]],[g[12],g[13],g[14],g[15]]]
        m = mat_mul(m, gm)
    return m

def xform(m, v):
    return (m[0][0]*v[0]+m[0][1]*v[1]+m[0][2]*v[2]+m[0][3],
            m[1][0]*v[0]+m[1][1]*v[1]+m[1][2]*v[2]+m[1][3],
            m[2][0]*v[0]+m[2][1]*v[1]+m[2][2]*v[2]+m[2][3])

# ------------------------------------------------------------ .3d writer

def write_q3d(path, frames):
    """frames: list of {'verts': [(x,y,z) int], 'faces': [(va,vb,vc,uv_a,uv_b,uv_c,tex)]}"""
    out = bytearray()
    out += struct.pack('>i', len(frames))
    for fi, fr in enumerate(frames):
        V = fr['verts']
        out += struct.pack('>h', len(V))
        for (x, y, z) in V:
            out += struct.pack('>hhh', int(x), int(y), int(z))
        faces = fr['faces']
        out += struct.pack('>h', len(faces))
        cur_tex = None
        for (va, vb, vc, ua, ub, uc, tex) in faces:
            if tex != cur_tex:
                out += struct.pack('>hh', -32768, tex)
                cur_tex = tex
            out += struct.pack('>hhh', va, vb, vc)
            for (u, v) in (ua, ub, uc):
                out += struct.pack('>BB', u, v)
        out += struct.pack('>h', 0)  # quads
    open(path, 'wb').write(out)
    return len(out)

# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('m3g'); ap.add_argument('out')
    ap.add_argument('--frames', type=int, default=12)
    ap.add_argument('--scale', type=float, default=0.0)   # 0 = auto (height->100)
    ap.add_argument('--flip', action='store_true')
    ap.add_argument('--sparse', action='store_true', help='faces only in frame 0')
    a = ap.parse_args()

    objs = parse_file(a.m3g)
    extrefs = decode_objects(objs)
    by_num = {o['num']: o for o in objs}
    n = len(objs)

    def ref(i):
        return by_num.get(i)

    # xref scheme: 1-based file order (header=1). Validate on VertexBuffer refs.
    scheme_shift = 0
    vb = next(o for o in objs if o['type'] == 21)
    if ref(vb['pos_ref']) is None or ref(vb['pos_ref'])['type'] != 20:
        scheme_shift = -1   # fallback: refArray-style (num-2)
    def X(i):
        if i == 0: return None
        return by_num.get(i + scheme_shift)
    print('xref shift:', scheme_shift)

    # summary
    print('objects:', n, '| extrefs:', extrefs)
    worlds = [o for o in objs if o['type'] == 22]
    meshes = [o for o in objs if o['type'] == 14]
    kfs    = [o for o in objs if o['type'] == 19]
    tracks = [o for o in objs if o['type'] == 2]
    ctrls  = [o for o in objs if o['type'] == 1]
    print('worlds %d meshes %d keyframes %d tracks %d controllers %d'
          % (len(worlds), len(meshes), len(kfs), len(tracks), len(ctrls)))

    # property codes (JSR-184 spec values: base 257 alphabetical)
    PROPNAME = {268: 'orientation', 270: 'scale', 275: 'translation', 266: 'morph'}
    props = sorted(set(t['property'] for t in tracks))
    print('track property codes:', [(p, PROPNAME.get(p, '?')) for p in props])
    times = [k[0] for k in kfs[0]['keys']]
    print('kfs0 times:', times[:32])

    # ---- choose bake times: stride over the key grid
    nt = len(times)
    nframes = min(a.frames, nt)
    idxs = sorted(set(round(i*(nt-1)/(nframes-1)) for i in range(nframes))) if nframes > 1 else [0]
    bake_times = [times[i] for i in idxs]
    print('bake times:', bake_times)

    # ---- texture names per appearance, TEX order = first use
    tex_order = []
    def ap_tex_name(apref):
        ap = X(apref)
        if ap is None: return 'null.png'
        if not ap['tex_refs']: return 'null.png'
        tex = X(ap['tex_refs'][0])
        img = X(tex['image_ref']) if tex else None
        if img and img['type'] == 255:
            return img['uri']
        return 'null.png'

    # ---- per-mesh static data (stable order by object num)
    parts = []
    for m in meshes:
        vb = X(m['vb_ref'])
        pos = X(vb['pos_ref'])
        P = []
        for v in pos['vvals']:
            P.append((v[0]*vb['pos_scale'] + vb['pos_bias'][0],
                      v[1]*vb['pos_scale'] + vb['pos_bias'][1],
                      v[2]*vb['pos_scale'] + vb['pos_bias'][2]))
        uv = None
        if vb['tex']:
            tref, tbias, tscale = vb['tex'][0]
            ta = X(tref)
            uv = [(v[0]*tscale + tbias[0], v[1]*tscale + tbias[1]) for v in ta['vvals']]
        # strips -> triangles
        tris = []
        for ibref, apref in m['submeshes']:
            ib = X(ibref)
            idx = ib['indices']
            pos_i = 0
            tri_list = []
            for sl in ib['strips']:
                s = idx[pos_i:pos_i+sl]; pos_i += sl
                for k in range(len(s)-2):
                    a_, b_, c_ = s[k], s[k+1], s[k+2]
                    if k % 2 == 1:
                        a_, b_ = b_, a_
                    tri_list.append((a_, b_, c_))
            tname = ap_tex_name(apref)
            tris.append((tri_list, tname))
        parts.append({'node': m['node'], 'tracks': m['node']['tracks'],
                      'P': P, 'uv': uv, 'tris': tris,
                      'world': m})

    # TEX order
    for part in parts:
        for _, tname in part['tris']:
            if tname not in tex_order:
                tex_order.append(tname)
    print('TEX order:', tex_order)

    # ---- scale: match army.3d height if present (bbox measured AFTER node transforms)
    try:
        from view_engine import parse as qparse
        am = qparse('downloads/army.3d')[0]
        ays = [v[1] for v in am['V']]
        army_h = max(ays) - min(ays)
        army_ymin = min(ays)
        print('army bbox y: %d..%d' % (min(ays), max(ays)))
    except Exception:
        army_h, army_ymin = 100, 0

    # ---- build per-node track map
    node_tracks = {}
    for o in objs:
        if 'node' in o and o['node']['tracks']:
            node_tracks[o['num']] = o['node']['tracks']
        if o.get('obj3d') and isinstance(o.get('obj3d'), dict) and o['obj3d'].get('tracks'):
            node_tracks[o['num']] = o['obj3d']['tracks']

    world_num = worlds[0]['num']

    def track_values(num, t):
        out = {}
        for trn in node_tracks.get(num, []):
            tr = X(trn)
            if tr is None: continue
            ks = X(tr['ks_ref'])
            name = PROPNAME.get(tr['property'])
            if name and name != 'morph':
                out[name] = kfs_sample(ks, t)
        return out

    # ---- bake frames (raw float coords first)
    raw_frames = []
    for t in bake_times:
        wvals = track_values(world_num, t)
        wmat = node_matrix(worlds[0]['node'], wvals)
        verts = []; faces = []
        vbase = 0
        for pi, part in enumerate(parts):
            mnum = part['world']['num']
            mmat = mat_mul(wmat, node_matrix(part['node'], track_values(mnum, t)))
            for p in part['P']:
                verts.append(xform(mmat, p))
            for tri_list, tname in part['tris']:
                ti = tex_order.index(tname)
                for (i0, i1, i2) in tri_list:
                    a_, b_, c_ = i0+vbase, i1+vbase, i2+vbase
                    if a.flip:
                        a_, b_ = b_, a_
                    uv = part['uv']
                    ua = (round(uv[i0][0]*256), round(uv[i0][1]*256)) if uv else (0, 0)
                    ub = (round(uv[i1][0]*256), round(uv[i1][1]*256)) if uv else (0, 0)
                    uc = (round(uv[i2][0]*256), round(uv[i2][1]*256)) if uv else (0, 0)
                    faces.append((a_, b_, c_,
                                  (min(255, ua[0]), min(255, ua[1])),
                                  (min(255, ub[0]), min(255, ub[1])),
                                  (min(255, uc[0]), min(255, uc[1])), ti))
            vbase += len(part['P'])
        raw_frames.append({'verts': verts, 'faces': faces})

    allv = [v for fr in raw_frames for v in fr['verts']]
    xmin = min(v[0] for v in allv); xmax = max(v[0] for v in allv)
    ymin = min(v[1] for v in allv); ymax = max(v[1] for v in allv)
    zmin = min(v[2] for v in allv); zmax = max(v[2] for v in allv)
    h = ymax - ymin or 1.0
    scale = a.scale if a.scale != 0.0 else army_h / h
    xc = (xmin + xmax) / 2.0; zc = (zmin + zmax) / 2.0
    print('world bbox: x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f -> scale=%.4f'
          % (xmin, xmax, ymin, ymax, zmin, zmax, scale))

    frames = []
    for fr in raw_frames:
        frames.append({
            'verts': [(round((x-xc)*scale), round((y-ymin)*scale), round((z-zc)*scale))
                      for (x, y, z) in fr['verts']],
            'faces': fr['faces']})
        print('frame: %d verts %d faces' % (len(frames[-1]['verts']), len(frames[-1]['faces'])))

    if a.sparse:
        for fr in frames[1:]:
            fr['faces'] = []

    size = write_q3d(a.out, frames)
    print('wrote %s (%d bytes, %d frames)' % (a.out, size, len(frames)))
    print('config hint: MODEL=%s  TEX=%s  SCALE=1.0 (verts already scaled)' %
          (a.out, ';'.join(tex_order)))

if __name__ == '__main__':
    main()
