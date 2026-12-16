#!/usr/bin/env python3
"""Монолит: чёрный параллелепипед 30 м для Software Quantum (.3d).

Масштаб: 1 м = 185 юнитов (солдат игры = 332 юнита ~ 1.78 м).
Генерирует:
  downloads/monolith.3d   — модель (1 меш, 8 вершин, 6 квадов)
  downloads/monolith.bmp  — тёмная шумовая текстура 64x64
  /tmp/monolith_scene.3d  — превью-сцена: монолит + солдат (army.3d) для сверки масштаба

Формат .3d (createFrom3d в Room.java / view_engine.parse), big-endian:
  i32 nMeshes; для меша: i16 nV, nV*3*i16, i16 nTris (3*i16 + 6*u8),
  i16 nQuads (4*i16 + 8*u8); маркер -32768 + i16 mat ставится перед первым
  индексом грани, если меняется материал. Порядок индексов/UV в файле —
  обратный движковому (движок читает a,b,c,d как (d,c,b,a)).
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

U = 185          # юнитов в метре
H = 30 * U       # 5550 — высота
W = 10 * U       # 1850 — ширина (сечение квадратное — «вытянутый куб»)
D = 10 * U       # 1850 — глубина

def write_3d(path, meshes):
    """meshes: [{'V': [(x,y,z)...], 'F': [{'idx':[...], 'uv':[(u,v)...], 'kind':3|4}]}]"""
    out = struct.pack('>i', len(meshes))
    for m in meshes:
        V = m['V']
        assert len(V) <= 32767
        out += struct.pack('>h', len(V))
        for v in V:
            out += struct.pack('>hhh', int(v[0]), int(v[1]), int(v[2]))
        for kind in (3, 4):
            fs = [f for f in m['F'] if f['kind'] == kind]
            out += struct.pack('>h', len(fs))
            for f in fs:
                for i, vi in enumerate(f['idx']):
                    out += struct.pack('>h', int(vi))
                for (u, v) in f['uv']:
                    out += struct.pack('BB', int(u) & 255, int(v) & 255)
    open(path, 'wb').write(out)
    print('written', path, len(out), 'bytes')

def monolith_mesh(flip=False, chamfer=185):
    """Параллелепипед со скруглёнными (фаска d) рёбрами — как в референсе:
    24 вершины, 6 основных граней + 12 фасок-полос + 8 угловых треугольников.
    chamfer=0 — старый острый вариант. UV основных граней не меняются."""
    hw, hd = W // 2, D // 2
    d = max(0, int(chamfer))
    V, idx = [], {}
    def vid(p):
        k = (int(p[0]), int(p[1]), int(p[2]))
        if k not in idx:
            idx[k] = len(V)
            V.append(k)
        return idx[k]
    UV_FULL = [(0, 0), (255, 0), (255, 255), (0, 255)]
    UV_STRIP = [(0, 0), (255, 0), (255, 10), (0, 10)]
    UV_TRI = [(0, 0), (255, 0), (255, 10)]
    y0, y1 = d, H - d          # края фасок по вертикали
    faces = []                 # (coords, uv)
    # основные грани (прямоугольники, вдавленные на d)
    faces += [([(-hw + d, y0, hd), (hw - d, y0, hd), (hw - d, y1, hd), (-hw + d, y1, hd)], UV_FULL),    # front +z
              ([(hw - d, y0, -hd), (-hw + d, y0, -hd), (-hw + d, y1, -hd), (hw - d, y1, -hd)], UV_FULL),  # back  -z
              ([(hw, y0, hd - d), (hw, y0, -hd + d), (hw, y1, -hd + d), (hw, y1, hd - d)], UV_FULL),      # right +x
              ([(-hw, y0, -hd + d), (-hw, y0, hd - d), (-hw, y1, hd - d), (-hw, y1, -hd + d)], UV_FULL),  # left  -x
              ([(-hw + d, H, hd - d), (hw - d, H, hd - d), (hw - d, H, -hd + d), (-hw + d, H, -hd + d)], UV_FULL),  # top
              ([(-hw + d, 0, -hd + d), (hw - d, 0, -hd + d), (hw - d, 0, hd - d), (-hw + d, 0, hd - d)], UV_FULL)]  # bottom
    # 4 вертикальные фаски
    for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        faces.append(([(sx * hw, y0, sz * (hd - d)), (sx * (hw - d), y0, sz * hd),
                       (sx * (hw - d), y1, sz * hd), (sx * hw, y1, sz * (hd - d))], UV_STRIP))
    # 8 горизонтальных фасок: 4 вдоль x (на y=0/H, z=±hd) и 4 вдоль z (на x=±hw, y=0/H)
    for Y, Yp in ((0, y0), (H, y1)):
        for sz in (1, -1):
            faces.append(([(hw - d, Y, sz * (hd - d)), (hw - d, Yp, sz * hd),
                           (-(hw - d), Yp, sz * hd), (-(hw - d), Y, sz * (hd - d))], UV_STRIP))
        for sx in (1, -1):
            faces.append(([(sx * hw, Yp, hd - d), (sx * (hw - d), Y, hd - d),
                           (sx * (hw - d), Y, -hd + d), (sx * hw, Yp, -hd + d)], UV_STRIP))
    # 8 угловых треугольников
    for sx in (1, -1):
        for sy in (0, H):
            yy = y0 if sy == 0 else y1
            for sz in (1, -1):
                faces.append(([(sx * hw, yy, sz * (hd - d)), (sx * (hw - d), yy, sz * hd),
                               (sx * (hw - d), sy, sz * (hd - d))], UV_TRI))
    # порядок a,b,c,d в файле: движок читает обратный, куллер cr>0.
    # Правило (сверено с оригинальными 6 квадами): нормаль по правилу правой руки
    # смотрит НАРУЖУ. Для новых граней выверяю по нормали от центра.
    ctr = (0, H / 2.0, 0)
    F = []
    for coords, uv in faces:
        c0, c1, c2 = coords[0], coords[1], coords[2]
        e1 = (c1[0] - c0[0], c1[1] - c0[1], c1[2] - c0[2])
        e2 = (c2[0] - c0[0], c2[1] - c0[1], c2[2] - c0[2])
        n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
        cen = (sum(c[0] for c in coords) / len(coords),
               sum(c[1] for c in coords) / len(coords),
               sum(c[2] for c in coords) / len(coords))
        out = (cen[0] - ctr[0], cen[1] - ctr[1], cen[2] - ctr[2])
        p = [vid(c) for c in coords]
        uvl = list(uv)
        if n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0:
            p, uvl = p[::-1], uvl[::-1]
        if flip:
            p, uvl = p[::-1], uvl[::-1]
        F.append({'idx': p, 'uv': uvl, 'kind': len(p)})
    return {'V': V, 'F': F}

def make_texture(path, size=64):
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(7)
    # мягкий шум: низкочастотная сетка -> бикубически вверх
    g = rng.random((8, 8))
    big = np.asarray(Image.fromarray((g * 255).astype('uint8')).resize((size, size), Image.BICUBIC), float) / 255.0
    # чуть мелкого шума
    big = 0.8 * big + 0.2 * rng.random((size, size))
    big = (big - big.min()) / (big.max() - big.min())
    base = np.array([26, 23, 21], float)   # тёмный уголь
    peak = np.array([58, 50, 43], float)   # тёплые подпалины
    img = (base + big[..., None] * (peak - base)).clip(0, 255).astype('uint8')
    Image.fromarray(img).save(path)
    print('written', path)

def scene_with_soldier(monolith, soldier_path, offset, out_path):
    from view_engine import parse
    sm = parse(soldier_path)[0]
    ox, oy, oz = offset
    V = list(monolith['V']) + [(x + ox, y + oy, z + oz) for (x, y, z) in sm['V']]
    n0 = len(monolith['V'])
    F = list(monolith['F']) + [
        {'idx': [i + n0 for i in f['idx']], 'uv': f['uv'], 'kind': f['kind']}
        for f in sm['F']]
    write_3d(out_path, [{'V': V, 'F': F}])

if __name__ == '__main__':
    flip = '--flip' in sys.argv
    ch = 185
    if '--sharp' in sys.argv:
        ch = 0
    if '--chamfer' in sys.argv:
        ch = int(sys.argv[sys.argv.index('--chamfer') + 1])
    m = monolith_mesh(flip, ch)
    os.makedirs('downloads', exist_ok=True)
    write_3d('downloads/monolith.3d', [m])
    if not os.path.exists('downloads/monolith.bmp'):
        make_texture('downloads/monolith.bmp')   # своя текстура не затирается
    scene_with_soldier(m, 'downloads/army.3d', (-2100, 0, 1400), '/tmp/monolith_scene.3d')
