#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate blend modes 27-36 for TexturingAffine/TexturingPers (software
renderer). Clones paint_diff / paintPers_diff as templates and swaps the
per-channel blend ops. Usage: python3 gen_blend27.py [src_root]
  src_root must contain src/code/Rendering/Texturing{Affine,Pers}.java
Mode map: 27 exclusion, 28 divide, 29 reflect, 30 vivid, 31 linearlight,
32 grainext, 33 grainmerge, 34 hardmix, 35 negation, 36 average.
Blend note: bri = texel blue channel, pr/pg/pb = background pixel channels.
"""
import sys, os

MODES = [
    (27, 'exclusion'), (28, 'divide'), (29, 'reflect'), (30, 'vivid'),
    (31, 'linearlight'), (32, 'grainext'), (33, 'grainmerge'),
    (34, 'hardmix'), (35, 'negation'), (36, 'average'),
]

# per-channel line templates: token 'C' -> pr/pg/pb
TOK = {
    'exclusion':   ['C = C + bri - ((C * bri) >> 7);'],
    'divide':      ['if(bri == 0) C = 255; else if((C = (C * INV[bri]) >> 8) > 255) C = 255;'],
    'reflect':     ['C = (C * C) >> 8;',
                    'if(bri == 255) C = 255; else if((C = (C * INV[255 - bri]) >> 8) > 255) C = 255;'],
    'linearlight': ['if((C = C + (bri << 1) - 255) > 255) C = 255; else if(C < 0) C = 0;'],
    'grainext':    ['if((C = C - bri + 128) > 255) C = 255; else if(C < 0) C = 0;'],
    'grainmerge':  ['if((C = C + bri - 128) > 255) C = 255; else if(C < 0) C = 0;'],
    'hardmix':     ['C = ((C + bri + 1) >> 8) * 255;'],
    'negation':    ['if((C = 255 - C - bri) < 0) C = -C;', 'C = 255 - C;'],
    'average':     ['C = (C + bri) >> 1;'],
}

VIVID = [
    'if(bri == 0) { pr = 0; pg = 0; pb = 0; }',
    'else if(bri < 128) {',
    '    if((pr = 255 - (((255 - pr) * INV[bri << 1]) >> 8)) < 0) pr = 0;',
    '    if((pg = 255 - (((255 - pg) * INV[bri << 1]) >> 8)) < 0) pg = 0;',
    '    if((pb = 255 - (((255 - pb) * INV[bri << 1]) >> 8)) < 0) pb = 0;',
    '} else if(bri == 255) { pr = 255; pg = 255; pb = 255; }',
    'else {',
    '    if((pr = (pr * INV[(255 - bri) << 1]) >> 8) > 255) pr = 255;',
    '    if((pg = (pg * INV[(255 - bri) << 1]) >> 8) > 255) pg = 255;',
    '    if((pb = (pb * INV[(255 - bri) << 1]) >> 8) > 255) pb = 255;',
    '}',
]

AFF_OPS = ('                if((pr = pr - bri) < 0) pr = -pr;\n'
           '                if((pg = pg - bri) < 0) pg = -pg;\n'
           '                if((pb = pb - bri) < 0) pb = -pb;')
PER_OPS = ('                        if((pr = pr - bri) < 0) pr = -pr;\n'
           '                        if((pg = pg - bri) < 0) pg = -pg;\n'
           '                        if((pb = pb - bri) < 0) pb = -pb;')


def simple_ops(name, indent):
    if name == 'vivid':
        return '\n'.join(indent + ln for ln in VIVID)
    lines = []
    for tmpl in TOK[name]:
        for ch in ('pr', 'pg', 'pb'):
            lines.append(indent + tmpl.replace('C', ch))
    return '\n'.join(lines)


def line_start(src, i):
    return src.rfind('\n', 0, i) + 1


def extract_func(src, fname):
    """Top-level function from 'void <fname>(' line up to next 'void paint'."""
    sig = src.index('void %s(' % fname)
    i = line_start(src, sig)
    j = line_start(src, src.index('void paint', sig + 10))
    return src[i:j]


def extract_case26(src, occ):
    """occ-th 'case 26' switch block WITH leading indentation."""
    i = -1
    for _ in range(occ + 1):
        i = src.index('case 26', i + 1)
    i = line_start(src, i)
    e = src.index('break;', i)
    e = src.index('}', e) + 1
    return src[i:e]


def insert_funcs(src, fname, blocks):
    sig = src.index('void %s(' % fname)
    j = line_start(src, src.index('void paint', sig + 10))
    return src[:j] + '\n\n'.join(blocks) + '\n\n' + src[j:]


def add_cases(src, call_old, call_new, occ_total):
    out = src
    blocks = [extract_case26(src, occ) for occ in range(occ_total)]
    for occ in range(occ_total - 1, -1, -1):
        block = blocks[occ]
        assert out.count(block) == 1, 'case-26 block %d not unique' % occ
        add = []
        for num, name in MODES:
            b = block.replace('case 26', 'case %d' % num, 1)
            b = b.replace(call_old, call_new(name), 1)
            add.append(b)
        out = out.replace(block, block + '\n' + '\n'.join(add), 1)
    return out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '/tmp/wt'
    aff_p = os.path.join(root, 'src/code/Rendering/TexturingAffine.java')
    per_p = os.path.join(root, 'src/code/Rendering/TexturingPers.java')
    aff = open(aff_p, encoding='latin-1').read()
    per = open(per_p, encoding='latin-1').read()

    assert aff.count('void paint_diff(') == 1
    assert per.count('void paintPers_diff(') == 1
    assert aff.count(AFF_OPS) == 1, aff.count(AFF_OPS)
    assert per.count(PER_OPS) == 2, per.count(PER_OPS)
    assert aff.count('case 26') == 1
    assert per.count('case 26') == 2

    aff_tpl = extract_func(aff, 'paint_diff')
    per_tpl = extract_func(per, 'paintPers_diff')
    assert len(aff_tpl) > 1000, 'affine template empty'
    assert len(per_tpl) > 1000, 'pers template empty'
    aff_new, per_new = [], []
    for num, name in MODES:
        a = aff_tpl.replace('void paint_diff(', 'void paint_%s(' % name, 1)
        a = a.replace(AFF_OPS, simple_ops(name, ' ' * 16), 1)
        assert 'paint_diff' not in a
        aff_new.append(a)
        p = per_tpl.replace('void paintPers_diff(', 'void paintPers_%s(' % name, 1)
        p = p.replace(PER_OPS, simple_ops(name, ' ' * 24))
        assert 'paintPers_diff' not in p
        per_new.append(p)

    aff = insert_funcs(aff, 'paint_softlight', aff_new)
    per = insert_funcs(per, 'paintPers_softlight', per_new)

    aff = add_cases(aff, 'paint_softlight(', lambda n: 'paint_%s(' % n, 1)
    per = add_cases(per, 'paintPers_softlight(', lambda n: 'paintPers_%s(' % n, 2)

    open(aff_p, 'w', encoding='latin-1').write(aff)
    open(per_p, 'w', encoding='latin-1').write(per)

    for f, txt in ((aff_p, aff), (per_p, per)):
        print(f)
        for num, name in MODES:
            print('  case %d:%d func:%d' % (
                num, txt.count('case %d' % num),
                txt.count('void paint%s_%s(' % ('Pers' if 'Pers' in f else '', name))))
    print('OK')


if __name__ == '__main__':
    main()
