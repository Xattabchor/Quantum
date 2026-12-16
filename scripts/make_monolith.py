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

def monolith_mesh(flip=False):
    hw, hd = W // 2, D // 2
    V = [(-hw, 0, -hd), (hw, 0, -hd), (hw, 0, hd), (-hw, 0, hd),
         (-hw, H, -hd), (hw, H, -hd), (hw, H, hd), (-hw, H, hd)]
    # порядок a,b,c,d в файле: движок читает обратный, куллер cr>0.
    # Проверено: из угла (+x,+z) видны front/right/top
    quads = [(3, 2, 6, 7),   # front  +z
             (1, 0, 4, 5),   # back   -z
             (2, 1, 5, 6),   # right  +x
             (0, 3, 7, 4),   # left   -x
             (7, 6, 5, 4),   # top    +y
             (0, 1, 2, 3)]   # bottom -y
    if flip:
        quads = [q[::-1] for q in quads]
    UV = [(0, 0), (255, 0), (255, 255), (0, 255)]
    F = [{'idx': list(q), 'uv': UV, 'kind': 4} for q in quads]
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
    m = monolith_mesh(flip)
    os.makedirs('downloads', exist_ok=True)
    write_3d('downloads/monolith.3d', [m])
    if not os.path.exists('downloads/monolith.bmp'):
        make_texture('downloads/monolith.bmp')   # своя текстура не затирается
    scene_with_soldier(m, 'downloads/army.3d', (-2100, 0, 1400), '/tmp/monolith_scene.3d')
