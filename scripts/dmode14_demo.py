#!/usr/bin/env python3
"""Демо пиксельной математики DMODE 14 против режима 7 (paintPers_glass).

Режим 7: R/G текстуры = смещение выборки фона (преломление), сама текстура
не рисуется. DMODE 14: то же преломление + текстура поверх (50/50 смесь,
чёрный texel — cutout как в режиме 0).

Панели: фон | текстура | режим 7 | DMODE 14. Сохраняет diagnostics/_dmode14_demo.png.
"""
import math, sys, os
from PIL import Image

def make_glass_texture(w, h):
    """Стеклянная текстура: R/G = волна-смещение около 128, видимый цвет — ледяные полосы."""
    tex = Image.new('RGB', (w, h))
    vis = Image.new('RGB', (w, h))
    tp, vp = tex.load(), vis.load()
    for y in range(h):
        for x in range(w):
            r = 128 + int(42 * math.sin(x / 11.0 + y / 23.0) + 22 * math.sin(y / 6.0))
            g = 128 + int(42 * math.sin(y / 13.0 - x / 17.0) + 22 * math.cos(x / 8.0))
            tp[x, y] = (max(0, min(255, r)), max(0, min(255, g)), 0)
            if x > w * 0.75 and y > h * 0.6:
                vp[x, y] = (0, 0, 0)                 # чёрный texel = cutout
            else:
                stripe = (math.sin(x / 9.0 + y / 40.0) + 1) * 0.5
                vp[x, y] = (40 + int(60 * stripe), 90 + int(90 * stripe), 120 + int(110 * stripe))
    return tex, vis

def displaced(sp, x, y, r, g, w, h, scale):
    glen = w * h - 1
    coord = x + (((r - 128) * scale) >> 8) + (((g - 128) * scale) >> 8) * w
    if coord < 0: coord = 0
    elif coord > glen: coord = glen
    return sp[coord % w, coord // w]

def render_mode7(bg, tex, scale):
    """Режим 7: только преломление (paintPers_glass)."""
    w, h = bg.size
    out = bg.copy()
    sp, tp, op = bg.load(), tex.load(), out.load()
    for y in range(h):
        for x in range(w):
            r, g, _ = tp[x, y]
            op[x, y] = displaced(sp, x, y, r, g, w, h, scale)
    return out

def render_mode14(bg, tex, vis, scale):
    """DMODE 14: преломление + текстура (50/50), чёрный texel — cutout."""
    w, h = bg.size
    out = bg.copy()
    sp, tp, vp, op = bg.load(), tex.load(), vis.load(), out.load()
    for y in range(h):
        for x in range(w):
            col = vp[x, y]
            if col == (0, 0, 0):
                continue
            r, g, _ = tp[x, y]
            bgs = displaced(sp, x, y, r, g, w, h, scale)
            op[x, y] = tuple((c + d) >> 1 for c, d in zip(col, bgs))
    return out

def main():
    bg_path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/arena-coding-uploads/IMG_20261214_195027_548.jpg'
    W, H = 320, 240
    bg = Image.open(bg_path).convert('RGB').resize((W, H))
    tex, vis = make_glass_texture(W, H)
    scale = 64 * (H + W) // (240 + 320)   # как в игре
    m7 = render_mode7(bg, tex, scale)
    m14 = render_mode14(bg, tex, vis, scale)

    panel = 8
    strip = Image.new('RGB', (W * 4 + panel * 3, H), (20, 20, 20))
    for i, im in enumerate((bg, vis, m7, m14)):
        strip.paste(im, (i * (W + panel), 0))
    os.makedirs('diagnostics', exist_ok=True)
    strip.save('diagnostics/_dmode14_demo.png')
    print('saved diagnostics/_dmode14_demo.png  (фон | текстура | режим 7 | DMODE 14)')

if __name__ == '__main__':
    main()
