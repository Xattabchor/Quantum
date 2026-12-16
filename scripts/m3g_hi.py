#!/usr/bin/env python3
"""
m3g_hi.py — make a JSR-184 (.m3g) model 'a bit more high-poly' WITHOUT breaking UVs.

  * --level N   triangle subdivision, each tri -> 4^N (default 1); UVs interpolated
                per-corner (texture mapping preserved exactly).
  * --smooth K  Laplacian smoothing iterations (default 2, lambda 0.25).
                Vertices welded by position -> UV seams never crack.
  * --fingers   build palm + 4 fingers + thumb on hand stubs (rigid-weighted to the
                hand bone; the rig has no finger bones).
  * quaternion sign-flip fix in KeyframeSequences (prevents SLERP full-turns).
  * skinning weights interpolated for new vertices; original transform refs kept.
  * writes .m3g with the same object order (xrefs valid); untouched bytes copied.

Preview (--preview) uses the JSR-184 skinning formula:
  v_world(t) = SUM_i w_i * W_bone_i(t) * W_bone_i(bind)^-1 * W_mesh(bind) * v
"""
import os
import sys
import math
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from m3g2q3d import (parse_file, decode_objects, R, parse_node,
                     node_matrix, mat_mul, xform, kfs_sample)

# JSR-184 property codes (empirical, base 257 alphabetical)
PROPNAME = {257: 'alpha', 262: 'crop', 268: 'orientation', 270: 'scale',
            275: 'translation', 276: 'visibility'}

# ----------------------------------------------------------------- vectors ----
def v_add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def v_sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def v_scale(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def v_len(a): return math.sqrt(a[0]*a[0] + a[1]*a[1] + a[2]*a[2])
def v_norm(a):
    l = v_len(a) or 1.0
    return (a[0]/l, a[1]/l, a[2]/l)
def v_cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def v_dot(a, b): return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
def v_avg(pts):
    return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts), sum(p[2] for p in pts)/len(pts))

def mat_id():
    return [[1., 0., 0., 0.], [0., 1., 0., 0.], [0., 0., 1., 0.], [0., 0., 0., 1.]]

def mat_inv(m):
    inv = [row[:] + mat_id()[i] for i, row in enumerate(m)]
    for c in range(4):
        p = max(range(c, 4), key=lambda r: abs(inv[r][c]))
        if abs(inv[p][c]) < 1e-12:
            return mat_id()
        inv[c], inv[p] = inv[p], inv[c]
        piv = inv[c][c]
        inv[c] = [v / piv for v in inv[c]]
        for r in range(4):
            if r != c and inv[r][c]:
                f = inv[r][c]
                inv[r] = [a - f * b for a, b in zip(inv[r], inv[c])]
    return [row[4:] for row in inv]

# -------------------------------------------------------------- skinned decode -
def decode_skinned(by, num):
    r = R(by[num]['data'])
    node = parse_node(r)
    vb = r.u32()
    nsub = r.u32()
    subs = [(r.u32(), r.u32()) for _ in range(nsub)]
    skel = r.u32()
    ntr = r.u32()
    refs = [(r.u32(), r.u32(), r.u32(), r.i32()) for _ in range(ntr)]
    return {'node': node, 'vb': vb, 'subs': subs, 'skel': skel, 'refs': refs}

# --------------------------------------------------------------- byte writers -
def obj3d_content(user_id, tracks, params):
    o = bytearray(struct.pack('<I', user_id))
    o += struct.pack('<I', len(tracks))
    for t in tracks:
        o += struct.pack('<I', t)
    o += struct.pack('<I', len(params))
    for pid, pb in params:
        o += struct.pack('<II', pid, len(pb)) + pb
    return bytes(o)

def node_content(nd):
    o = bytearray(obj3d_content(nd['user_id'], nd['tracks'], nd.get('params', [])))
    if nd.get('comp') is not None:
        o += b'\x01' + struct.pack('<10f', *nd['comp'])
    else:
        o += b'\x00'
    if nd.get('generic') is not None:
        o += b'\x01' + struct.pack('<16f', *nd['generic'])
    else:
        o += b'\x00'
    o += struct.pack('<BBBI', nd['rendering'], nd['picking'], nd['alpha'], nd['scope'])
    if nd.get('align') is not None:
        o += b'\x01' + struct.pack('<BBII', *nd['align'])
    else:
        o += b'\x00'
    return bytes(o)

def obj_bytes(otype, content):
    return struct.pack('<BI', otype, len(content)) + content

def va_content(user_id, comps, comp_size, vals, params=()):
    o = bytearray(obj3d_content(user_id, [], list(params)))
    o += struct.pack('<BBBH', comp_size, comps, 0, len(vals))
    fmt = '<%db' % comps if comp_size == 1 else '<%dh' % comps
    for v in vals:
        o += struct.pack(fmt, *[int(round(x)) for x in v])
    return bytes(o)

def tsa_content(user_id, tris, params=()):
    o = bytearray(obj3d_content(user_id, [], list(params)))
    o += struct.pack('<B', 130)
    idx = []
    for (a, b, c) in tris:
        idx += [a, b, c]
    o += struct.pack('<I', len(idx))
    for i in idx:
        o += struct.pack('<H', min(65535, i))
    o += struct.pack('<I', len(tris))
    for _ in tris:
        o += struct.pack('<I', 3)
    return bytes(o)

# ------------------------------------------------------------------ geometry ---
def vb_arrays(by, vb_ref):
    vb = by[vb_ref]
    pos = [(p[0]*vb['pos_scale'] + vb['pos_bias'][0],
            p[1]*vb['pos_scale'] + vb['pos_bias'][1],
            p[2]*vb['pos_scale'] + vb['pos_bias'][2]) for p in by[vb['pos_ref']]['vvals']]
    norm = list(by[vb['norm_ref']]['vvals']) if vb['norm_ref'] else [(0, 1, 0)] * len(pos)
    if vb['tex']:
        tref, tb, ts = vb['tex'][0]
        uv = [(u[0]*ts + tb[0], u[1]*ts + tb[1]) for u in by[tref]['vvals']]
    else:
        uv = [(0.0, 0.0)] * len(pos)
    return pos, norm, uv, vb

def ib_tris(by, ib_ref):
    ib = by[ib_ref]
    idx = ib['indices']
    tris = []
    i = 0
    for sl in ib['strips']:
        cur = idx[i:i+sl]
        i += sl
        for j in range(len(cur) - 2):
            if j % 2 == 0:
                tris.append((cur[j], cur[j+1], cur[j+2]))
            else:
                tris.append((cur[j+1], cur[j], cur[j+2]))
    return tris

def weights_map(nvert, refs):
    wt = [dict() for _ in range(nvert)]
    for bone, first, cnt, w in refs:
        for v in range(first, min(first+cnt, nvert)):
            wt[v][bone] = wt[v].get(bone, 0) + w
    return wt

# ------------------------------------------------------------------- fingers ---
def build_hand(geom, hand_bone, body_center, label, curl_point=None):
    pos, wt = geom['pos'], geom['wt']
    ids = [i for i, w in enumerate(wt) if hand_bone in w]
    if len(ids) < 3:
        print('  %s: мало вершин (%d), пропуск' % (label, len(ids)))
        return
    blend = [i for i in ids if len(wt[i]) > 1]
    pure = [i for i in ids if len(wt[i]) == 1]
    if not pure:
        pure = ids
    ec = v_avg([pos[i] for i in blend]) if blend else v_avg([pos[i] for i in ids[:len(ids)//2]])
    far = max(pure, key=lambda i: v_len(v_sub(pos[i], ec)))
    fe = pos[far]
    u = v_norm(v_sub(fe, ec))
    D = v_len(v_sub(fe, ec)) or 1.0
    hc = v_add(fe, v_scale(u, 0.32*D))
    if curl_point is not None:
        n = v_sub(curl_point, hc)
    else:
        n = v_sub(body_center, hc)
    if v_len(n) < 1e-9 or abs(v_dot(v_norm(n), u)) > 0.95:
        n = v_cross(u, (0, 0, 1))
    n = v_norm(v_sub(n, v_scale(u, v_dot(v_norm(n), u))))
    t = v_norm(v_cross(u, n))

    palm_len, palm_w, palm_t = 0.34*D, 0.32*D, 0.18*D
    uvc = geom['_uv_c']
    BOX = [(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),
           (2,6,7),(2,7,3),(3,7,4),(3,4,0)]

    def add_box(center, du, dn, dt, lu, w, th):
        b = len(geom['pos'])
        for su, st_, sn in ((-1,-1,-1),(-1,1,-1),(1,1,-1),(1,-1,-1),
                            (-1,-1,1),(-1,1,1),(1,1,1),(1,-1,1)):
            p = v_add(center, v_add(v_scale(du, su*lu/2),
                                    v_add(v_scale(dt, st_*w/2), v_scale(dn, sn*th/2))))
            geom['pos'].append(p)
            geom['norm'].append((0, 1, 0))
            geom['uv'].append((uvc[0] + 0.012*st_, uvc[1] + 0.012*su))
            geom['wt'].append({hand_bone: 1000})
        for (a, b2, c) in BOX:
            geom['tris'].append((b+a, b+b2, b+c))

    add_box(hc, u, n, t, 0.95*palm_len, 1.0*palm_w, 1.0*palm_t)
    for fi in range(4):
        off = (fi - 1.5) * 0.24
        c0 = v_add(hc, v_add(v_scale(u, 0.52*palm_len), v_add(v_scale(t, off*palm_w), v_scale(n, 0.05*palm_t))))
        d = v_norm(v_add(u, v_scale(n, 0.55)))
        c1 = v_add(c0, v_scale(d, 0.34*palm_len))
        add_box(v_add(c0, v_scale(d, 0.16*palm_len)), d, n, t, 0.30*palm_len, 0.150, 0.13)
        d2 = v_norm(v_add(d, v_scale(n, 0.85)))
        add_box(v_add(c1, v_scale(d2, 0.14*palm_len)), d2, n, t, 0.26*palm_len, 0.130, 0.11)
    c0 = v_add(hc, v_add(v_scale(u, 0.02*palm_len), v_add(v_scale(t, 0.58*palm_w), v_scale(n, 0.08*palm_t))))
    d = v_norm(v_add(v_add(u, v_scale(t, 1.15)), v_scale(n, 0.35)))
    add_box(v_add(c0, v_scale(d, 0.17*palm_len)), d, n, t, 0.32*palm_len, 0.165, 0.15)
    d2 = v_norm(v_add(d, v_scale(n, 0.55)))
    c1 = v_add(c0, v_scale(d, 0.34*palm_len))
    add_box(v_add(c1, v_scale(d2, 0.13*palm_len)), d2, n, t, 0.24*palm_len, 0.145, 0.13)
    print('  %s: кисть (%.3f,%.3f,%.3f) + пальцы, %d вершин' %
          (label, hc[0], hc[1], hc[2], len(geom['pos'])))

# ----------------------------------------------------------------- subdivide ---
def subdivide(geom, level):
    for _ in range(level):
        pos, norm, uv, wt, tris = geom['pos'], geom['norm'], geom['uv'], geom['wt'], geom['tris']
        mid = {}
        new_tris = []
        def midpoint(a, b):
            key = (a, b) if a < b else (b, a)
            if key in mid:
                return mid[key]
            i = len(pos)
            pos.append(((pos[a][0]+pos[b][0])/2, (pos[a][1]+pos[b][1])/2, (pos[a][2]+pos[b][2])/2))
            norm.append(v_norm(((norm[a][0]+norm[b][0])/2, (norm[a][1]+norm[b][1])/2, (norm[a][2]+norm[b][2])/2)))
            uv.append(((uv[a][0]+uv[b][0])/2, (uv[a][1]+uv[b][1])/2))
            if wt is not None:
                w = {}
                for k in set(wt[a]) | set(wt[b]):
                    w[k] = (wt[a].get(k, 0) + wt[b].get(k, 0)) // 2
                s = sum(w.values())
                if s and s != 1000:
                    k = max(w, key=w.get)
                    w[k] += 1000 - s
                wt.append({k: v for k, v in w.items() if v})
            mid[key] = i
            return i
        for (a, b, c) in tris:
            ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
            new_tris += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        geom['tris'] = new_tris
        print('  субдивизия -> %d вершин, %d трисов' % (len(pos), len(new_tris)))

def weld_smooth(geom, iters, lam=0.25):
    pos, tris = geom['pos'], geom['tris']
    groups = {}
    for i, p in enumerate(pos):
        groups.setdefault((round(p[0], 4), round(p[1], 4), round(p[2], 4)), []).append(i)
    gidx = [0] * len(pos)
    order = []
    for g, ids in groups.items():
        for i in ids:
            gidx[i] = len(order)
        order.append(ids)
    for _ in range(iters):
        acc = [[0.0, 0.0, 0.0] for _ in pos]
        cnt = [0] * len(pos)
        for (a, b, c) in tris:
            for (x, y) in ((a, b), (b, c), (c, a)):
                acc[x][0] += pos[y][0]; acc[x][1] += pos[y][1]; acc[x][2] += pos[y][2]
                cnt[x] += 1
                acc[y][0] += pos[x][0]; acc[y][1] += pos[x][1]; acc[y][2] += pos[x][2]
                cnt[y] += 1
        delta = [((acc[i][0]/cnt[i] - pos[i][0]) if cnt[i] else 0.0,
                  (acc[i][1]/cnt[i] - pos[i][1]) if cnt[i] else 0.0,
                  (acc[i][2]/cnt[i] - pos[i][2]) if cnt[i] else 0.0) for i in range(len(pos))]
        gdelta = []
        for ids in order:
            gdelta.append((sum(delta[i][0] for i in ids)/len(ids),
                           sum(delta[i][1] for i in ids)/len(ids),
                           sum(delta[i][2] for i in ids)/len(ids)))
        for i, p in enumerate(pos):
            d = gdelta[gidx[i]]
            pos[i] = (p[0] + lam*d[0], p[1] + lam*d[1], p[2] + lam*d[2])

def smooth_normals(geom):
    pos, norm, tris = geom['pos'], geom['norm'], geom['tris']
    acc = [[0.0, 0.0, 0.0] for _ in pos]
    for (a, b, c) in tris:
        fn = v_cross(v_sub(pos[b], pos[a]), v_sub(pos[c], pos[a]))
        for i in (a, b, c):
            acc[i][0] += fn[0]; acc[i][1] += fn[1]; acc[i][2] += fn[2]
    for i in range(len(pos)):
        l = math.sqrt(acc[i][0]**2 + acc[i][1]**2 + acc[i][2]**2)
        if l > 1e-9:
            norm[i] = (acc[i][0]/l, acc[i][1]/l, acc[i][2]/l)

# ------------------------------------------------------------------- preview ---
def render_skinned(prefix, label, geom, world_fn, tex_img, times):
    from PIL import Image, ImageDraw
    W, H = 470, 620
    imgs = []
    for t in times:
        if geom['wt']:
            pos = []
            for i, p in enumerate(geom['pos']):
                acc = [0.0, 0.0, 0.0]
                for bone, w in geom['wt'][i].items():
                    q = xform(world_fn(bone, t), p)
                    ww = w / 1000.0
                    acc[0] += q[0]*ww; acc[1] += q[1]*ww; acc[2] += q[2]*ww
                pos.append(tuple(acc))
        else:
            m = world_fn(None, t)
            pos = [xform(m, p) for p in geom['pos']]
        tris = geom['tris']
        uv = geom['uv']
        allp = pos
        cx = (min(p[0] for p in allp) + max(p[0] for p in allp)) / 2
        cy = (min(p[1] for p in allp) + max(p[1] for p in allp)) / 2
        cz = (min(p[2] for p in allp) + max(p[2] for p in allp)) / 2
        rad = max(max(p[0] for p in allp)-min(p[0] for p in allp),
                  max(p[1] for p in allp)-min(p[1] for p in allp),
                  max(p[2] for p in allp)-min(p[2] for p in allp)) * 0.60
        az, el = math.radians(285), math.radians(12)
        fwd = (math.sin(az)*math.cos(el), -math.sin(el), math.cos(az)*math.cos(el))
        right = v_norm(v_cross((0., 1., 0.), fwd))
        up = v_cross(fwd, right)
        scale = min(W, H) / (2*rad)
        img = Image.new('RGB', (W, H), (255, 0, 255))
        zbuf = [[-1e18]*W for _ in range(H)]
        px = tex_img.load()
        tw, th = tex_img.size
        ldir = v_norm((0.4, 0.8, -0.45))
        tl = []
        for (a, b, c) in tris:
            P = (pos[a], pos[b], pos[c])
            n = v_cross(v_sub(P[1], P[0]), v_sub(P[2], P[0]))
            nl = v_len(n)
            if nl < 1e-14:
                continue
            n = v_scale(n, 1/nl)
            lam = 0.62 + 0.42*max(0.0, v_dot(n, ldir))
            cen = v_avg(P)
            d = v_dot(v_sub(cen, (cx, cy, cz)), fwd)
            tl.append((d, P, lam, (uv[a], uv[b], uv[c])))
        tl.sort(key=lambda x: -x[0])
        for (d, P, lam, uvt) in tl:
            scr = []
            for p in P:
                rel = v_sub(p, (cx, cy, cz))
                scr.append((v_dot(rel, right)*scale + W/2, -v_dot(rel, up)*scale + H/2, v_dot(rel, fwd)))
            (ax, ay, az_), (bx, by_, bz_), (cx2, cy2, cz2) = scr
            x0 = max(0, int(min(ax, bx, cx2))); x1 = min(W-1, int(max(ax, bx, cx2)) + 1)
            y0 = max(0, int(min(ay, by_, cy2))); y1 = min(H-1, int(max(ay, by_, cy2)) + 1)
            den = (by_-cy2)*(ax-cx2) + (cx2-bx)*(ay-cy2)
            if abs(den) < 1e-9:
                continue
            for y in range(y0, y1+1):
                for x in range(x0, x1+1):
                    w0 = ((by_-cy2)*(x-cx2) + (cx2-bx)*(y-cy2)) / den
                    w1 = ((cy2-ay)*(x-cx2) + (ax-cx2)*(y-cy2)) / den
                    w2 = 1 - w0 - w1
                    if w0 < -0.001 or w1 < -0.001 or w2 < -0.001:
                        continue
                    z = w0*az_ + w1*bz_ + w2*cz2
                    if z <= zbuf[y][x]:
                        continue
                    zbuf[y][x] = z
                    u = w0*uvt[0][0] + w1*uvt[1][0] + w2*uvt[2][0]
                    v = w0*uvt[0][1] + w1*uvt[1][1] + w2*uvt[2][1]
                    tx = min(tw-1, max(0, int(u*tw)))
                    ty = min(th-1, max(0, int((1.0-v)*th)))
                    r_, g_, b_ = px[tx, ty][:3]
                    img.putpixel((x, y), (int(r_*lam), int(g_*lam), int(b_*lam)))
        ImageDraw.Draw(img).text((6, 6), '%s t=%dms' % (label, t), fill=(255, 255, 0))
        imgs.append(img)
    strip = Image.new('RGB', (W*len(imgs), H), (255, 0, 255))
    for i, im in enumerate(imgs):
        strip.paste(im, (i*W, 0))
    out = '%s_%s.png' % (prefix, label)
    strip.save(out)
    print('  превью:', out)

# ----------------------------------------------------------------------- main --
def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--level', type=int, default=1)
    ap.add_argument('--smooth', type=int, default=2)
    ap.add_argument('--fingers', action='store_true')
    ap.add_argument('--nofix', action='store_true')
    ap.add_argument('--preview', default='')
    ap.add_argument('--ptimes', default='0,700,1400')
    a = ap.parse_args()

    objs = parse_file(a.src)
    ext = decode_objects(objs)
    by = {o['num']: o for o in objs}
    print('objects: %d extrefs: %s' % (len(objs), ext))

    # --- quaternion flip fix ---
    flips = 0
    if not a.nofix:
        for o in objs:
            if o['type'] == 19 and o['components'] == 4:
                keys = o['keys']
                for i in range(len(keys)-1):
                    dot = sum(x*y for x, y in zip(keys[i][1], keys[i+1][1]))
                    if dot < 0:
                        keys[i+1] = (keys[i+1][0], tuple(-v for v in keys[i+1][1]))
                        flips += 1
    print('кватернион-фиксы:', flips)

    # --- world topology + track map ---
    children_of = {}
    for o in objs:
        if 'children' in o:
            children_of[o['num']] = o['children']
    parent_of = {}
    for p, chs in children_of.items():
        for c in chs:
            parent_of[c] = p
    node_tracks = {}
    for o in objs:
        nd = o.get('node')
        if isinstance(nd, dict) and nd.get('tracks'):
            node_tracks[o['num']] = nd['tracks']

    def track_values(num, t):
        out = {}
        for trn in node_tracks.get(num, []):
            tr = by.get(trn)
            if not tr:
                continue
            ks = by.get(tr['ks_ref'])
            name = PROPNAME.get(tr['property'])
            if ks and name and name != 'morph':
                out[name] = kfs_sample(ks, t)
        return out

    def world_at(num, t):
        m = mat_id()
        chain = []
        cur = num
        while cur is not None:
            chain.append(cur)
            cur = parent_of.get(cur)
        for n in reversed(chain):
            nd = by[n].get('node')
            if nd is None:
                continue
            vals = track_values(n, t) if t is not None else {}
            m = mat_mul(m, node_matrix(nd, vals))
        return m

    # --- collect geometry ---
    geoms = {}
    for o in objs:
        num, t = o['num'], o['type']
        if t == 16:
            sm = decode_skinned(by, num)
            by[num]['node'] = sm['node']
            node_tracks[num] = sm['node']['tracks']
            pos, norm, uv, vb = vb_arrays(by, sm['vb'])
            g = {'pos': pos, 'norm': norm, 'uv': uv,
                 'wt': weights_map(len(pos), sm['refs']), 'tris': [],
                 'subs': sm['subs'], 'vb': vb, 'sm': sm, 'orig_nvert': len(pos)}
            for (ib, ap_) in sm['subs']:
                g['tris'] += ib_tris(by, ib)
            geoms[num] = g
            print('SkinnedMesh #%d: %d вершин %d трисов' % (num, len(pos), len(g['tris'])))
        elif t == 14:
            pos, norm, uv, vb = vb_arrays(by, o['vb_ref'])
            g = {'pos': pos, 'norm': norm, 'uv': uv, 'wt': None, 'tris': [],
                 'subs': o['submeshes'], 'vb': vb, 'node': o['node'], 'orig_nvert': len(pos)}
            for (ib, ap_) in o['submeshes']:
                g['tris'] += ib_tris(by, ib)
            geoms[num] = g
            print('Mesh #%d: %d вершин %d трисов' % (num, len(pos), len(g['tris'])))

    body_nums = [n for n, g in geoms.items() if g['wt'] is not None]
    free_nums = [n for n, g in geoms.items() if g['wt'] is None]
    body_bind = {n: world_at(n, None) for n in body_nums}

    # --- fingers ---
    if a.fingers:
        for bnum in body_nums:
            g = geoms[bnum]
            wt = g['wt']
            wb = set()
            for w in wt:
                wb |= set(w)
            wb_children = {b: [c for c in children_of.get(b, []) if c in wb] for b in wb}
            shoulders = [b for b in wb if len(wb_children[b]) >= 3]
            hands = []
            for sh in shoulders:
                for ch in wb_children[sh]:
                    chain = [ch]
                    while wb_children[chain[-1]]:
                        chain.append(wb_children[chain[-1]][0])
                    if len(chain) >= 2:
                        hands.append(chain[-1])
            body_c = v_avg(g['pos'])
            print('кисти: кости %s' % hands)
            for hb in hands:
                # grip anchor: free mesh whose parent chain includes hb
                curl = None
                for fn_ in free_nums:
                    cur = fn_
                    while cur is not None:
                        if cur == hb:
                            m = mat_mul(mat_inv(body_bind[bnum]), world_at(fn_, None))
                            curl = xform(m, v_avg(geoms[fn_]['pos']))
                            break
                        cur = parent_of.get(cur)
                    if curl:
                        break
                us = [g['uv'][i][0] for i, w in enumerate(wt) if hb in w]
                vs = [g['uv'][i][1] for i, w in enumerate(wt) if hb in w]
                g['_uv_c'] = (sum(us)/len(us), sum(vs)/len(vs))
                build_hand(g, hb, body_c, 'кость #%d' % hb, curl_point=curl)
                g.pop('_uv_c', None)

    # --- subdivide / smooth / normals ---
    for num, g in geoms.items():
        print('меш #%d:' % num)
        if a.level > 0:
            subdivide(g, a.level)
        if a.smooth > 0:
            weld_smooth(g, a.smooth)
        smooth_normals(g)

    # --- rebuild payloads ---
    patches = {}
    for num, g in geoms.items():
        vb = g['vb']
        vals = []
        for p in g['pos']:
            raw = [(p[k] - vb['pos_bias'][k]) / vb['pos_scale'] for k in range(3)]
            vals.append([max(-32767, min(32767, int(round(v)))) for v in raw])
        uid = by[vb['pos_ref']].get('obj3d', (0, [], []))[0]
        patches[vb['pos_ref']] = va_content(uid, 3, 2, vals)
        vals = [[max(-32767, min(32767, int(round(c*32767)))) for c in n] for n in g['norm']]
        uid = by[vb['norm_ref']].get('obj3d', (0, [], []))[0]
        patches[vb['norm_ref']] = va_content(uid, 3, 2, vals)
        if vb['tex']:
            tref, tb, ts = vb['tex'][0]
            vals = [[max(-32767, min(32767, int(round((u - tb[0])/ts)))),
                     max(-32767, min(32767, int(round((v - tb[1])/ts))))] for (u, v) in g['uv']]
            uid = by[tref].get('obj3d', (0, [], []))[0]
            patches[tref] = va_content(uid, 2, 2, vals)
        for i, (ib, ap_) in enumerate(g['subs']):
            uid = by[ib].get('obj3d', (0, [], []))[0]
            patches[ib] = tsa_content(uid, g['tris'] if i == 0 else [])
        if g['wt'] is not None:
            sm = g['sm']
            refs = list(sm['refs'])
            for i in range(g['orig_nvert'], len(g['pos'])):
                for b, w in g['wt'][i].items():
                    if w > 0:
                        refs.append((b, i, 1, int(w)))
            c = node_content(sm['node'])
            c += struct.pack('<I', sm['vb'])
            c += struct.pack('<I', len(sm['subs']))
            for (ib, ap_) in sm['subs']:
                c += struct.pack('<II', ib, ap_)
            c += struct.pack('<I', sm['skel'])
            c += struct.pack('<I', len(refs))
            for (b, fv, cnt, w) in refs:
                c += struct.pack('<IIIi', b, fv, cnt, w)
            patches[num] = c
        else:
            me = by[num]
            c = node_content(g['node'])
            c += struct.pack('<I', me['vb_ref'])
            c += struct.pack('<I', len(me['submeshes']))
            for (ib, ap_) in me['submeshes']:
                c += struct.pack('<II', ib, ap_)
            patches[num] = c

    for o in objs:
        if o['type'] != 19:
            continue
        uid, tracks, params = o['obj3d']
        c = bytearray(obj3d_content(uid, tracks, params))
        c += struct.pack('<BBB', o['interp'], o['repeat'], 0)
        c += struct.pack('<IIIII', o['duration'], o['range_first'], o['range_last'],
                         o['components'], o['nkeys'])
        for (tm, vals) in o['keys']:
            c += struct.pack('<I', tm)
            c += struct.pack('<%df' % o['components'], *vals)
        patches[o['num']] = bytes(c)

    authoring = by[1].get('authoring', b'm3g_hi')
    if not isinstance(authoring, bytes):
        authoring = authoring.encode()
    content_size = sum(5 + len(patches.get(o['num'], o['data'])) for o in objs)

    def assemble(fs):
        ho = struct.pack('<3BII', 1, 0, 1, fs, content_size) + authoring + b'\x00'
        sec0 = obj_bytes(0, ho)
        ext_p = b''.join(obj_bytes(o['type'], patches.get(o['num'], o['data']))
                         for o in objs if o['type'] == 255)
        body = b''.join(obj_bytes(o['type'], patches.get(o['num'], o['data']))
                        for o in objs if o['type'] not in (0, 255))
        magic = b'\xabJSR184\xbb\r\n\x1a\n'
        out = bytearray(magic)
        for p in (sec0, ext_p, body):
            hdr = struct.pack('<BII', 0, 9 + len(p) + 4, len(p))
            out += hdr + p + struct.pack('<I', zlib.adler32(hdr + p) & 0xffffffff)
        return bytes(out)

    data = assemble(0)
    data = assemble(len(data))
    with open(a.dst, 'wb') as f:
        f.write(data)
    print('записано %s: %d байт, %d объектов' % (a.dst, len(data), len(objs)))

    objs2 = parse_file(a.dst)
    types2 = [o['type'] for o in objs2]
    types1 = [o['type'] for o in objs]
    print('проверка парсинга: %d объектов, структура %s' %
          (len(objs2), 'OK' if types2 == types1 else 'MISMATCH %s vs %s' % (types1, types2)))
    decode_objects(objs2)
    by2 = {o['num']: o for o in objs2}
    for num, g in geoms.items():
        if g['wt'] is not None:
            sm2 = decode_skinned(by2, num)
            w2 = weights_map(len(by2[g['vb']['pos_ref']]['vvals']), sm2['refs'])
            print('  SkinnedMesh #%d: refs %d (было %d), вершин VA %d' %
                  (num, len(sm2['refs']), len(g['sm']['refs']),
                   len(by2[g['vb']['pos_ref']]['vvals'])))

    # --- preview ---
    if a.preview:
        from PIL import Image
        t2d = {}
        for o in objs:
            if o['type'] == 17:
                r = R(o['data'])
                from m3g2q3d import parse_transformable
                parse_transformable(r)
                t2d[o['num']] = r.u32()
        ap_tex = {}
        for o in objs:
            if o['type'] == 3:
                r = R(o['data'])
                from m3g2q3d import parse_object3d
                parse_object3d(r)
                r.i8()
                r.u32(); r.u32(); r.u32(); r.u32()
                nt = r.u32()
                ap_tex[o['num']] = [r.u32() for _ in range(nt)][0] if nt else None
        base_dir = os.path.dirname(a.src)
        cache = {}
        def tex_for_ap(ap_):
            tt = ap_tex.get(ap_)
            ref = t2d.get(tt)
            uri = ext.get(ref)
            if uri in cache:
                return cache[uri]
            im = None
            for cand in (os.path.join(base_dir, uri or ''), uri or ''):
                if cand and os.path.exists(cand):
                    im = Image.open(cand).convert('RGB')
                    break
            if im is None:
                im = Image.new('RGB', (32, 32), (200, 200, 200))
            cache[uri] = im
            return im

        bone_bind = {}
        for g in geoms.values():
            if g['wt']:
                for w in g['wt']:
                    for b in w:
                        if b not in bone_bind:
                            bone_bind[b] = world_at(b, None)
        bone_inv = {b: mat_inv(m) for b, m in bone_bind.items()}
        times = [int(x) for x in a.ptimes.split(',')]

        for num, g in geoms.items():
            ap0 = g['subs'][0][1] if g['subs'] else None
            tex = tex_for_ap(ap0)
            if g['wt'] is not None:
                mb = body_bind[num]
                def fn(bone, t, mb=mb):
                    return mat_mul(mat_mul(world_at(bone, t), bone_inv[bone]), mb)
            else:
                def fn(_b, t, num=num):
                    return world_at(num, t)
            geo = {'pos': g['pos'], 'norm': g['norm'], 'uv': g['uv'],
                   'wt': g['wt'], 'tris': g['tris']}
            render_skinned(a.preview, 'mesh%d' % num, geo, fn, tex, times)

if __name__ == '__main__':
    main()
