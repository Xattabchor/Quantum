#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_reflect.py — генератор эффектов отражений (пункты 1, 2, 3, 7) для дерева Quantum.

  1) drawmode 42 — вода/мокрый пол: y-зеркало фреймбуфа вокруг горизонта + волны;
  2) отражения NPC спрайтами: зеркальный флип меша + drawmode 44 (mul-decal);
  3) drawmode 43 — френель-лак: glass_tex + френель-микс;
  7) планарное зеркало: MIRROR=ось,координата, drawmode 45 на поверхности.

Работает ТОЛЬКО на свежем дереве master + 9 патчей (см. scripts/build_jar.py).
Не идемпотентен! Использование:

    python3 scripts/gen_reflect.py /tmp/rt
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REFLECTOR = os.path.join(HERE, 'gen_files', 'Reflector.java')

errors = []


def edit_line(text, substr, new_text, count=1):
    """Заменить ЦЕЛИКОМ каждую строку, содержащую substr (new_text=None — удалить)."""
    lines = text.split('\n')
    hits = 0
    out = []
    for ln in lines:
        if substr in ln:
            hits += 1
            if new_text is not None:
                if '\n' not in new_text:
                    indent = ln[:len(ln) - len(ln.lstrip())]
                    out.append(indent + new_text.strip())
                else:
                    out.append(new_text)
        else:
            out.append(ln)
    if hits != count or count == 0:
        errors.append('edit_line %r: найдено %d раз (ожидалось %d)' % (substr, hits, count))
    return '\n'.join(out)


def replace_span(text, start_substr, end_substr, new_text, count=1):
    """Заменить кусок от строки с start_substr до строки с end_substr включительно."""
    hits = 0
    out = []
    lines = text.split('\n')
    i = 0
    while i < len(lines):
        if start_substr in lines[i]:
            hits += 1
            j = i
            while j < len(lines) and end_substr not in lines[j]:
                j += 1
            if j >= len(lines):
                errors.append('replace_span %r: конец не найден' % start_substr)
                return text
            out.append(new_text)
            i = j + 1
        else:
            out.append(lines[i])
            i += 1
    if hits != count:
        errors.append('replace_span %r: найдено %d раз (ожидалось %d)' % (start_substr, hits, count))
    return '\n'.join(out)


def extract_method(src, header, end_re):
    i = src.index(header)
    m = re.compile(end_re, re.M).search(src, i + len(header))
    if not m:
        errors.append('extract_method: конец %r не найден' % header)
        return src[i:]
    return src[i:m.start()]


# ---------------- ядра пейнеров ----------------

def water_kernel(rowvar, indent='            '):
    I = indent
    return (I + 'int xs = x1 - tempI;\n'
            + I + 'int ym = (Reflector.horizonY << 1) - ' + rowvar + ' + (TexturingAffine.HAZE_SIN[(xs + Reflector.waveT) & 255] >> 4);\n'
            + I + 'int xm = xs + (TexturingAffine.HAZE_SIN[(' + rowvar + ' + Reflector.waveT) & 255] >> 4);\n'
            + I + 'if (ym < 0) ym = 0; else if (ym >= g3d.height) ym = g3d.height - 1;\n'
            + I + 'if (xm < 0) xm = 0; else if (xm >= w) xm = w - 1;\n'
            + I + 'int bgc = rgb[ym * w + xm];\n'
            + I + 'int mi = col & 0xFF;\n'
            + I + 'int im = 255 - mi;\n'
            + I + 'int rr = (((col >>> 16 & 0xFF) * im + (bgc >>> 16 & 0xFF) * mi)) >>> 8;\n'
            + I + 'int gg = (((col >>> 8 & 0xFF) * im + (bgc >>> 8 & 0xFF) * mi)) >>> 8;\n'
            + I + 'int bbv = (((col & 0xFF) * im + (bgc & 0xFF) * mi)) >>> 8;\n'
            + I + 'rgb[x1] = (rr << 16) | (gg << 8) | bbv;')


MIX_TAIL = ('int im = 255 - mi;\n'
            '{I}int rr = (((col >>> 16 & 0xFF) * im + (bgc >>> 16 & 0xFF) * mi)) >>> 8;\n'
            '{I}int gg = (((col >>> 8 & 0xFF) * im + (bgc >>> 8 & 0xFF) * mi)) >>> 8;\n'
            '{I}int bbv = (((col & 0xFF) * im + (bgc & 0xFF) * mi)) >>> 8;\n'
            '{I}rgb[x1] = (rr << 16) | (gg << 8) | bbv;')


def lacquer_kernel(_rowvar=None, indent='            '):
    I = indent
    return (I + '{\n'
            + I + 'int bgc = rgb[coord];\n'
            + I + 'int mi = Reflector.fresK;\n'
            + I + MIX_TAIL.format(I=I) + '\n'
            + I + '}')


def mirror_kernel(_rowvar=None, indent='            '):
    I = indent
    return (I + '{\n'
            + I + 'int bgc = (Reflector.mirrorBuf != null && !Reflector.inPass) ? Reflector.mirrorBuf[x1] : ((col >>> 2) & 0x3f3f3f);\n'
            + I + 'int mi = col & 0xFF;\n'
            + I + MIX_TAIL.format(I=I) + '\n'
            + I + '}')


def muldecal_kernel(indent='                '):
    I = indent
    return (I + 'int dst = rgb[x1];\n'
            + I + 'int kk = (DirectX7.curShade * ((col >>> 16 & 0xFF) + (col >>> 8 & 0xFF) + (col & 0xFF))) >> 10;\n'
            + I + 'int rr = ((dst >>> 16 & 0xFF) * kk) >>> 8;\n'
            + I + 'int gg = ((dst >>> 8 & 0xFF) * kk) >>> 8;\n'
            + I + 'int bbv = ((dst & 0xFF) * kk) >>> 8;\n'
            + I + 'rgb[x1] = (rr << 16) | (gg << 8) | bbv;')


def glass_clone(method, rowvar, kernel, drop_coord):
    """Клон paint_glass_tex/paintPers_glass_tex: ядро заменяется по строкам."""
    t = method
    if drop_coord:
        t = edit_line(t, 'coord = ((((col & 0xff0000)', None, count=t.count('coord = ((((col & 0xff0000)'))
        t = edit_line(t, 'if(coord < 0) coord = 0;', None, count=t.count('if(coord < 0) coord = 0;'))
        t = edit_line(t, 'else if(coord > g3dlen) coord = g3dlen;', None,
                      count=t.count('else if(coord > g3dlen) coord = g3dlen;'))
    n = t.count('rgb[x1] = ((col >>> 3) & 0x1f1f1f) * 3')
    t = edit_line(t, 'rgb[x1] = ((col >>> 3) & 0x1f1f1f) * 3', kernel(rowvar), count=n)
    return t


def muldecal_clone(method):
    t = method
    n = t.count('bri = col & 0x000000FF;')
    t = edit_line(t, 'bri = col & 0x000000FF;', None, count=n)
    n = t.count('if(bri != 69) {')
    t = edit_line(t, 'if(bri != 69) {', 'if(col != 0) {', count=n)
    n = t.count('col = rgb[x1];')
    t = edit_line(t, 'col = rgb[x1];', None, count=n)
    n = t.count('col = ((((col & 0xFF00FF) * bri)')
    t = edit_line(t, 'col = ((((col & 0xFF00FF) * bri)', None, count=n)
    n = t.count('rgb[x1] = col | (((col >> 8) & 0x030303) * 0xFF);')
    t = edit_line(t, 'rgb[x1] = col | (((col >> 8) & 0x030303) * 0xFF);', muldecal_kernel(), count=n)
    return t


def rename(text, old, new):
    if old not in text:
        errors.append('rename: %r не найден' % old)
        return text
    return text.replace(old, new, 1)


# ---------------- тела case для диспетчеров ----------------

AFF_CASES = '''case 42:{
    paint_water(g3d,texture,a,au,av,b,bu,bv,c,cu,cv,fogc,sz2);
    break;
}
case 43:{
    Reflector.fresK = Reflector.fresnel(a, g3d, nx, ny, nz);
    paint_lacquer(g3d,texture,a,au,av,b,bu,bv,c,cu,cv,fogc,sz2);
    break;
}
case 44:{
    paint_mul_decal(g3d,texture,a,au,av,b,bu,bv,c,cu,cv,fogc,sz2);
    break;
}
case 45:{
    paint_mirror(g3d,texture,a,au,av,b,bu,bv,c,cu,cv,fogc,sz2);
    break;
}'''


def pers_cases(indent):
    I = ' ' * indent
    A = ' ' * (indent + 4)
    B = ' ' * (indent + 8)
    C = ' ' * (indent + 12)
    args = ('%sy_start, y_end,\n'
            '%sx_start, wz_start, uz_start, vz_start,\n'
            '%sx_end, wz_end, uz_end, vz_end,\n'
            '%sdx_start, dwz_start, duz_start, dvz_start,\n'
            '%sdx_end, dwz_end, duz_end, dvz_end,\n'
            '%sdwz, duz, dvz, fogc, q);') % (B, C, C, C, C, B)

    def one(name, num, pre=''):
        s = '%scase %d: {\n' % (I, num)
        s += pre
        s += '%s%s(g3d, texture,\n' % (A, name) + args + '\n'
        s += '%sbreak;\n%s}' % (A, I)
        return s

    pre43 = '%sReflector.fresK = Reflector.fresnel(a, g3d, nx, ny, nz);\n' % A
    return '\n'.join([one('paintPers_water', 42),
                      one('paintPers_lacquer', 43, pre43),
                      one('paintPers_mul_decal', 44),
                      one('paintPers_mirror', 45)])


# ---------------- правка файлов ----------------

def patch_polygon(root, fname, start_s, end_s, new_text):
    p = os.path.join(root, 'src', 'code', 'Rendering', 'Meshes', fname)
    t = open(p, encoding='latin-1').read()
    t = replace_span(t, start_s, end_s, new_text)
    open(p, 'w', encoding='latin-1').write(t)
    print('  %s: winding-тест -> flipCull' % fname)


def patch_texturing_affine(root):
    p = os.path.join(root, 'src', 'code', 'Rendering', 'TexturingAffine.java')
    t = open(p, encoding='latin-1').read()

    glass = extract_method(t, 'static final void paint_glass_tex(', r'(?m)^static final void ')
    mul = extract_method(t, 'static final void paint_mul(', r'(?m)^static final void ')
    if 'paint_water' in t or 'paint_mirror' in t:
        errors.append('TexturingAffine: клон уже есть (дерево не свежее?)')

    water = rename(glass_clone(glass, 'y_start', water_kernel, True),
                   'static final void paint_glass_tex(', 'static final void paint_water(')
    lacq = rename(glass_clone(glass, 'y_start', lacquer_kernel, False),
                  'static final void paint_glass_tex(', 'static final void paint_lacquer(')
    mirr = rename(glass_clone(glass, 'y_start', mirror_kernel, True),
                  'static final void paint_glass_tex(', 'static final void paint_mirror(')
    mdec = rename(muldecal_clone(mul),
                  'static final void paint_mul(', 'static final void paint_mul_decal(')

    anchor41 = ('case 41:{\n'
                '    paintAffine_shade(g3d,texture,a,au,av,b,bu,bv,c,cu,cv);\n'
                '    break;\n'
                '}')
    if t.count(anchor41) != 1:
        errors.append('TexturingAffine: якорь case 41 найден %d раз' % t.count(anchor41))
    t = t.replace(anchor41, anchor41 + '\n' + AFF_CASES, 1)

    meth = '\n\n' + water + '\n\n' + lacq + '\n\n' + mirr + '\n\n' + mdec + '\n\n'
    anchor_fill = 'static final void paintFill('
    if t.count(anchor_fill) < 1:
        errors.append('TexturingAffine: якорь paintFill не найден')
    t = t.replace(anchor_fill, meth + anchor_fill, 1)

    open(p, 'w', encoding='latin-1').write(t)
    print('  TexturingAffine: case 42-45 + 4 пейнера')


def patch_texturing_pers(root):
    p = os.path.join(root, 'src', 'code', 'Rendering', 'TexturingPers.java')
    t = open(p, encoding='latin-1').read()

    glass = extract_method(t, '   static final void paintPers_glass_tex(', r'(?m)^ *static final (?:void|int) ')
    mul = extract_method(t, 'static final void paintPers_mul(', r'(?m)^ *static final (?:void|int) ')
    if 'paintPers_water' in t or 'paintPers_mirror' in t:
        errors.append('TexturingPers: клон уже есть (дерево не свежее?)')

    water = rename(glass_clone(glass, 'y', water_kernel, True),
                   '   static final void paintPers_glass_tex(', '   static final void paintPers_water(')
    lacq = rename(glass_clone(glass, 'y', lacquer_kernel, False),
                  '   static final void paintPers_glass_tex(', '   static final void paintPers_lacquer(')
    mirr = rename(glass_clone(glass, 'y', mirror_kernel, True),
                  '   static final void paintPers_glass_tex(', '   static final void paintPers_mirror(')
    mdec = rename(muldecal_clone(mul),
                  'static final void paintPers_mul(', '   static final void paintPers_mul_decal(')

    a41 = ('                case 41: {\n'
           '                    paintMiniTrianglePers_shade(g3d, texture, y_start, y_end,\n'
           '                            x_start, wz_start, uz_start, vz_start,\n'
           '                            x_end, wz_end, uz_end, vz_end,\n'
           '                            dx_start, dwz_start, duz_start, dvz_start,\n'
           '                            dx_end, dwz_end, duz_end, dvz_end,\n'
           '                            dwz, duz, dvz, fogc, q);\n'
           '                    break;\n'
           '                }')
    b41 = ('            case 41: {\n'
           '                paintMiniTrianglePers_shade(g3d, texture, y_start, y_end,\n'
           '                        x_start, wz_start, uz_start, vz_start,\n'
           '                        x_end, wz_end, uz_end, vz_end,\n'
           '                        dx_start, dwz_start, duz_start, dvz_start,\n'
           '                        dx_end, dwz_end, duz_end, dvz_end,\n'
           '                        dwz, duz, dvz, fogc, q);\n'
           '                break;\n'
           '            }')
    if t.count(a41) != 1:
        errors.append('TexturingPers: якорь case 41 (16sp) найден %d раз' % t.count(a41))
    if t.count(b41) != 1:
        errors.append('TexturingPers: якорь case 41 (12sp) найден %d раз' % t.count(b41))
    t = t.replace(a41, a41 + '\n' + pers_cases(16), 1)
    t = t.replace(b41, b41 + '\n' + pers_cases(12), 1)

    meth = '\n\n' + water + '\n\n' + lacq + '\n\n' + mirr + '\n\n' + mdec + '\n\n'
    anchor_min = '   static final int min(int a,int b,int c) {'
    if t.count(anchor_min) != 1:
        errors.append('TexturingPers: якорь min() найден %d раз' % t.count(anchor_min))
    t = t.replace(anchor_min, meth + anchor_min, 1)

    open(p, 'w', encoding='latin-1').write(t)
    print('  TexturingPers: case 42-45 x2 + 4 пейнера')


def patch_gamescreen(root):
    p = os.path.join(root, 'src', 'code', 'Gameplay', 'GameScreen.java')
    t = open(p, encoding='latin-1').read()

    a_tick = '            code.Gameplay.Map.BlinkLight.tick();'
    if t.count(a_tick) != 1:
        errors.append('GameScreen: якорь BlinkLight.tick найден %d раз' % t.count(a_tick))
    t = t.replace(a_tick,
                  '            code.Rendering.Reflector.tick(g3d, sky != null ? sky.rotateX : 0f);\n' + a_tick, 1)

    a_render = ('            if(!House.l2dRoomRendering) {\n'
                '                int[]partsMass = House.getParts(scene.getHouse(), renderFrom, g3d.camera);\n'
                '                partsCount = partsMass.length;\n'
                '                scene.render(g, partsMass, player);\n'
                '            } else scene.render(g, renderFrom, player);')
    if t.count(a_render) != 1:
        errors.append('GameScreen: якорь scene.render найден %d раз' % t.count(a_render))
    new_render = '''            if(!House.l2dRoomRendering) {
                int[]partsMass = House.getParts(scene.getHouse(), renderFrom, g3d.camera);
                partsCount = partsMass.length;
                if(code.Rendering.Reflector.mirrorOn) {
                    try {
                        code.Rendering.Reflector.beginPass(g3d, sky);
                        scene.render(g, partsMass, player);
                        g3d.render();
                        code.Rendering.Reflector.endPass(g3d, sky);
                    } catch (Throwable t) { code.Rendering.Reflector.mirrorOn = false; }
                }
                scene.render(g, partsMass, player);
            } else {
                if(code.Rendering.Reflector.mirrorOn) {
                    try {
                        code.Rendering.Reflector.beginPass(g3d, sky);
                        scene.render(g, renderFrom, player);
                        g3d.render();
                        code.Rendering.Reflector.endPass(g3d, sky);
                    } catch (Throwable t) { code.Rendering.Reflector.mirrorOn = false; }
                }
                scene.render(g, renderFrom, player);
            }'''
    t = t.replace(a_render, new_render, 1)

    a_night = '            if(code.Rendering.DirectX7.nightVision == 1) applyNightVision(g3d.getDisplay());'
    if t.count(a_night) != 1:
        errors.append('GameScreen: якорь applyNightVision найден %d раз' % t.count(a_night))
    refl = '''            if(code.Rendering.Reflector.sprites) {
                try {
                    java.util.Vector sobjs = scene.getHouse().getObjects();
                    for(int si = 0; si < sobjs.size(); si++) {
                        Object so = sobjs.elementAt(si);
                        if(so instanceof code.AI.NPC) {
                            code.AI.NPC sn = (code.AI.NPC) so;
                            if(sn.meshImage != null && sn.getCharacter() != null)
                                code.Rendering.Reflector.drawSpriteReflection(g3d, sn.meshImage, sn.getCharacter().getTransform(), sn.mt, 120);
                        }
                    }
                } catch (Throwable t) { code.Rendering.Reflector.sprites = false; }
            }
'''
    t = t.replace(a_night, refl + a_night, 1)

    open(p, 'w', encoding='latin-1').write(t)
    print('  GameScreen: tick + зеркальный проход + отражения NPC')


def patch_levelloader(root):
    p = os.path.join(root, 'src', 'code', 'Gameplay', 'LevelLoader.java')
    t = open(p, encoding='latin-1').read()
    a = '        DirectX7.standartDrawmode = (byte) getInt("DMODE", lvl, setting, 0);'
    if t.count(a) != 1:
        errors.append('LevelLoader: якорь DMODE найден %d раз' % t.count(a))
    t = t.replace(a, a + '\n'
                  '        code.Rendering.Reflector.levelConfig(getString("MIRROR", lvl, setting), getInt("REFLECTIONS", lvl, setting, 0));', 1)
    open(p, 'w', encoding='latin-1').write(t)
    print('  LevelLoader: ключи MIRROR / REFLECTIONS')


def main():
    if len(sys.argv) != 2:
        print('usage: gen_reflect.py <tree>')
        sys.exit(2)
    root = os.path.abspath(sys.argv[1])
    if not os.path.isdir(os.path.join(root, 'src', 'code')):
        print('нет src/code в %s' % root)
        sys.exit(2)

    print('gen_reflect:', root)
    shutil.copy(REFLECTOR, os.path.join(root, 'src', 'code', 'Rendering', 'Reflector.java'))
    print('  Reflector.java скопирован')

    patch_polygon(root, 'Polygon3V.java',
                  '(a.sx-b.sx)*(b.sy-c.sy)',
                  ') return false;',
                  '        if( ((a.sx-b.sx)*(b.sy-c.sy) <=  (a.sy-b.sy)*(b.sx-c.sx)) != code.Rendering.Reflector.flipCull ) return false;')
    patch_polygon(root, 'Polygon4V.java',
                  '(a.sx - b.sx) * (b.sy - d.sy)',
                  'return false;',
                  '        if(((a.sx - b.sx) * (b.sy - d.sy) <= (a.sy - b.sy) * (b.sx - d.sx) && \n'
                  '                (c.sx - d.sx) * (d.sy - b.sy) <= (c.sy - d.sy) * (d.sx - d.sx)) != code.Rendering.Reflector.flipCull) {\n'
                  '            return false;')
    patch_texturing_affine(root)
    patch_texturing_pers(root)
    patch_gamescreen(root)
    patch_levelloader(root)

    if errors:
        print('\nОШИБКИ:')
        for e in errors:
            print(' -', e)
        sys.exit(1)
    print('\nOK: все хуки применены')


if __name__ == '__main__':
    main()
