#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate geo-shaders 37-40 for the software renderer.
  37 haze  - per-row UV wobble (heat shimmer / water)
  38 bump  - self-emboss second texel sample
  39 env   - per-polygon reflection UV (chrome matcap), routes to mode 0
  40 toon  - quantized vertex light (4 steps), routes to mode 5
Usage: python3 gen_geo37.py [src_root]  (src/code/Rendering/Texturing{Affine,Pers}.java)
"""
import re
import sys, os

ENV_INJECT = '''        if(fog == 37) hazeT = (int)(System.currentTimeMillis() >> 4);
        else if(fog == 39) {
            code.Math.Matrix ic = g3d.invCamera;
            double nnx = (nx * (long)ic.m00 + ny * (long)ic.m01 + nz * (long)ic.m02) / 16384.0;
            double nny = (nx * (long)ic.m10 + ny * (long)ic.m11 + nz * (long)ic.m12) / 16384.0;
            double nnz = (nx * (long)ic.m20 + ny * (long)ic.m21 + nz * (long)ic.m22) / 16384.0;
            double nl = Math.sqrt(nnx * nnx + nny * nny + nnz * nnz);
            if(nl < 1.0) nl = 1.0;
            nnx /= nl; nny /= nl; nnz /= nl;
            double ex = (a.sx + b.sx + c.sx) / 3 - g3d.centreX;
            double ey = -((a.sy + b.sy + c.sy) / 3 - g3d.centreY);
            double ez = -g3d.distX / 2.0;
            double el = Math.sqrt(ex * ex + ey * ey + ez * ez);
            if(el < 1.0) el = 1.0;
            ex /= el; ey /= el; ez /= el;
            double dd = ex * nnx + ey * nny + ez * nnz;
            int ru = 128 + (int)((ex - 2 * dd * nnx) * 127);
            int rv = 128 - (int)((ey - 2 * dd * nny) * 127);
            if(ru < 0) ru = 0; if(ru > 256) ru = 256;
            if(rv < 0) rv = 0; if(rv > 256) rv = 256;
            au = bu = cu = ru;
            av = bv = cv = rv;
            fog = 0;
        } else if(fog == 40) {
            af = ((af + 32) >> 6) << 6; if(af > 255) af = 255;
            bf = ((bf + 32) >> 6) << 6; if(bf > 255) bf = 255;
            cf = ((cf + 32) >> 6) << 6; if(cf > 255) cf = 255;
            ag = ((ag + 32) >> 6) << 6; if(ag > 255) ag = 255;
            bg = ((bg + 32) >> 6) << 6; if(bg > 255) bg = 255;
            cg = ((cg + 32) >> 6) << 6; if(cg > 255) cg = 255;
            ab = ((ab + 32) >> 6) << 6; if(ab > 255) ab = 255;
            bb = ((bb + 32) >> 6) << 6; if(bb > 255) bb = 255;
            cb = ((cb + 32) >> 6) << 6; if(cb > 255) cb = 255;
            fog = 5;
        }
'''

ENV_INJECT_PERS = re.sub(r'\baf\b', 'al', ENV_INJECT)
ENV_INJECT_PERS = re.sub(r'\bbf\b', 'bl', ENV_INJECT_PERS)
ENV_INJECT_PERS = re.sub(r'\bcf\b', 'cl', ENV_INJECT_PERS)
ENV_INJECT_PERS = ENV_INJECT_PERS.replace('hazeT =', 'TexturingAffine.hazeT =')
ENV_INJECT_PERS = ENV_INJECT_PERS.replace('if(fog == 37)', 'if(dmode == 37)')
ENV_INJECT_PERS = ENV_INJECT_PERS.replace('else if(fog == 39)', 'else if(dmode == 39)')
ENV_INJECT_PERS = ENV_INJECT_PERS.replace('else if(fog == 40)', 'else if(dmode == 40)')
ENV_INJECT_PERS = ENV_INJECT_PERS.replace('fog = 0;', 'dmode = 0;')
ENV_INJECT_PERS = ENV_INJECT_PERS.replace('fog = 5;', 'dmode = 5;')

HAZE_STATIC = '''    public static final byte[] HAZE_SIN = new byte[256];
    public static int hazeT = 0;
    static {
        for(int i = 0; i < 256; i++) {
            double t = i * Math.PI / 128.0;
            double x = t <= Math.PI ? t : t - Math.PI;
            double s = 16 * x * (Math.PI - x) / (5 * Math.PI * Math.PI - 4 * x * (Math.PI - x));
            if(t > Math.PI) s = -s;
            HAZE_SIN[i] = (byte)(s * 100);
        }
    }

'''

LINE_BUMP = '''    public static void line_bump(int x1, final int x2,
            final int[] rgb, final int[] tex, final int lengthBIT, final int widthBIT, 
            int u, int v, final int du, final int dv) {
        int col, col2, u2, v2, r, g, b;
        while(x1 < x2) {
            if((col = tex[((((v += dv) >>> fp) << widthBIT) + ((u += du) >>> fp)) & lengthBIT]) != 0) {
                u2 = u + ((((col >> 16) & 0xFF) - 128) << (fp - 4));
                v2 = v + ((((col >> 8) & 0xFF) - 128) << (fp - 4));
                col2 = tex[((((v2) >>> fp) << widthBIT) + ((u2) >>> fp)) & lengthBIT];
                r = ((col >> 16) & 0xFF) + ((col2 >> 16) & 0xFF) - 128;
                g = ((col >> 8) & 0xFF) + ((col2 >> 8) & 0xFF) - 128;
                b = (col & 0xFF) + (col2 & 0xFF) - 128;
                if(r < 0) r = 0; if(r > 255) r = 255;
                if(g < 0) g = 0; if(g > 255) g = 255;
                if(b < 0) b = 0; if(b > 255) b = 255;
                rgb[x1] = (r << 16) | (g << 8) | b;
            }
            x1++;
        }
    }

'''

PERS_BUMP_PIXELS = '''                while(x1<lineEnd)
                {
                if((col=tex[((((v+=dv)>>>fp)<<widthBIT) + ((u+=du)>>>fp)) &lengthBIT]) != 0) {
                u2 = u + ((((col >> 16) & 0xFF) - 128) << (fp - 4));
                v2 = v + ((((col >> 8) & 0xFF) - 128) << (fp - 4));
                col2 = tex[((((v2)>>>fp)<<widthBIT) + ((u2)>>>fp)) &lengthBIT];
                int rr = ((col >> 16) & 0xFF) + ((col2 >> 16) & 0xFF) - 128;
                int gg = ((col >> 8) & 0xFF) + ((col2 >> 8) & 0xFF) - 128;
                int bb = (col & 0xFF) + (col2 & 0xFF) - 128;
                if(rr < 0) rr = 0; if(rr > 255) rr = 255;
                if(gg < 0) gg = 0; if(gg > 255) gg = 255;
                if(bb < 0) bb = 0; if(bb > 255) bb = 255;
                rgb[x1] = (rr << 16) | (gg << 8) | bb;
                }
                x1++;
                }'''


def line_start(src, i):
    return src.rfind('\n', 0, i) + 1


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '/tmp/wt'
    aff_p = os.path.join(root, 'src/code/Rendering/TexturingAffine.java')
    per_p = os.path.join(root, 'src/code/Rendering/TexturingPers.java')
    aff = open(aff_p, encoding='latin-1').read()
    per = open(per_p, encoding='latin-1').read()

    # ---------- TexturingAffine ----------
    anchor = '    public final static int fpPosition = 14, FPPosition = 1<<fpPosition;\n'
    assert aff.count(anchor) == 1
    aff = aff.replace(anchor, anchor + '\n' + HAZE_STATIC, 1)

    anchor = ('        if(DeveloperMenu.renderPolygonsOverwrite) {\n'
              '            TexturingAffine.paintOverwrite(g3d, a, b, c);\n'
              '            return;\n'
              '        }\n')
    assert aff.count(anchor) == 1, aff.count(anchor)
    aff = aff.replace(anchor, anchor + ENV_INJECT, 1)

    ins = aff.index('    public static void line_0(')

    sig = aff.rindex('void paintAffine_0(')
    end = aff.index('public static void line_0(')
    tpl = aff[line_start(aff, sig):end]
    assert len(tpl) > 3000, len(tpl)
    assert 'line_0(' in tpl
    assert 'line_bump' not in tpl

    haze = tpl.replace('void paintAffine_0(', 'void paintAffine_haze(', 1)
    old1 = '                u = u_end;'
    old2 = '                u = u_start;'
    assert haze.count(old1) == 1 and haze.count(old2) == 1
    wob = ' + (HAZE_SIN[(y_start + hazeT) & 255] << (fp - 5));'
    haze = haze.replace(old1, '                u = u_end' + wob, 1)
    haze = haze.replace(old2, '                u = u_start' + wob, 1)

    bump = tpl.replace('void paintAffine_0(', 'void paintAffine_bump(', 1)
    assert bump.count('line_0(') == 1
    bump = bump.replace('line_0(', 'line_bump(', 1)

    aff = aff[:ins] + LINE_BUMP + '\n\n' + haze + '\n\n' + bump + '\n\n' + aff[ins:]

    blk = 'case 36:{\n    paint_average(g3d,texture,a,au,av,b,bu,bv,c,cu,cv,fogc,sz2);\n    break;\n}'
    assert aff.count(blk) == 1
    add = ('\ncase 37:{\n    paintAffine_haze(g3d,texture,a,au,av,b,bu,bv,c,cu,cv);\n    break;\n}'
           '\ncase 38:{\n    paintAffine_bump(g3d,texture,a,au,av,b,bu,bv,c,cu,cv);\n    break;\n}')
    aff = aff.replace(blk, blk + add, 1)

    # ---------- TexturingPers ----------
    anchor = '        NearClipper.set(a,au,av,b,bu,bv,c,cu,cv,al,bl,cl,ag,bg,cg,ab,bb,cb);'
    assert per.count(anchor) == 1
    per = per.replace(anchor, ENV_INJECT_PERS + '\n' + anchor, 1)

    sig = per.index('void paintMiniTrianglePers_0(')
    nxt = line_start(per, per.index('void paintMiniTrianglePers_1('))
    tpl = per[line_start(per, sig):nxt]
    assert len(tpl) > 3000, len(tpl)

    haze = tpl.replace('void paintMiniTrianglePers_0(', 'void paintMiniTrianglePers_haze(', 1)
    oldu = '            u = (int) (((long) uz_a << fp) / wz_a);'
    assert haze.count(oldu) == 1, haze.count(oldu)
    haze = haze.replace(oldu, '            u = (int) (((long) uz_a << fp) / wz_a) + (TexturingAffine.HAZE_SIN[(y + TexturingAffine.hazeT) & 255] << (fp - 5));', 1)

    bump = tpl.replace('void paintMiniTrianglePers_0(', 'void paintMiniTrianglePers_bump(', 1)
    assert bump.count('int col;') == 1
    bump = bump.replace('int col;', 'int col, col2, u2, v2;', 1)
    start = bump.index('                du2 = du<<1; dv2 = dv<<1;')
    tail = bump.index('x1++;', start)
    tail = bump.index('}', tail) + 1
    bump = bump[:start] + PERS_BUMP_PIXELS + bump[tail:]
    bump = bump.replace('        int du2, dv2;\n', '')

    per = per[:nxt] + haze + '\n\n' + bump + '\n\n' + per[nxt:]

    out = per
    for occ in range(1, -1, -1):
        i = -1
        for _ in range(occ + 1):
            i = per.index('case 36', i + 1)
        i = line_start(per, i)
        e = per.index('break;', i)
        e = per.index('}', e) + 1
        block = per[i:e]
        assert out.count(block) == 1
        add = []
        for num, name in ((37, 'paintMiniTrianglePers_haze'), (38, 'paintMiniTrianglePers_bump')):
            b = block.replace('case 36', 'case %d' % num, 1).replace('paintPers_average(', '%s(' % name, 1)
            add.append(b)
        out = out.replace(block, block + '\n' + '\n'.join(add), 1)
    per = out

    open(aff_p, 'w', encoding='latin-1').write(aff)
    open(per_p, 'w', encoding='latin-1').write(per)

    print('affine: haze=%d bump=%d line_bump=%d case37=%d case38=%d' % (
        aff.count('void paintAffine_haze('), aff.count('void paintAffine_bump('),
        aff.count('void line_bump('), aff.count('case 37'), aff.count('case 38')))
    print('pers: haze=%d bump=%d case37=%d case38=%d' % (
        per.count('void paintMiniTrianglePers_haze('), per.count('void paintMiniTrianglePers_bump('),
        per.count('case 37'), per.count('case 38')))
    print('injects: aff=%d pers=%d' % (aff.count('hazeT = (int)'), per.count('dmode == 39')))
    print('OK')


if __name__ == '__main__':
    main()
