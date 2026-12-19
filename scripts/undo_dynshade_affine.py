#!/usr/bin/env python3
"""Undo partial gen_dynshade affine edits in /tmp/wt TexturingAffine (idempotent)."""
p = "/tmp/wt/src/code/Rendering/TexturingAffine.java"
src = open(p, encoding="latin-1").read()

case41 = ("case 41:{\n    paintAffine_shade(g3d,texture,a,au,av,b,bu,bv,c,cu,cv);\n"
          "    break;\n}\n")
if src.count(case41) == 1:
    src = src.replace(case41, "")

a = "static final void paintAffine_shade(DirectX7 g3d, Texture texture,"
if a in src:
    b = "static final void paintAffine_0(DirectX7 g3d, Texture texture,"
    i0 = src.index(a)
    i1 = src.index(b, i0)
    assert 0 < i1 - i0 < 30000
    src = src[:i0] + src[i1:]

a = "private static final void line_shade("
if a in src:
    b = "    public static void line_0(int x1, final int x2,"
    i0 = src.index(a)
    i1 = src.index(b, i0)
    assert 0 < i1 - i0 < 2000
    src = src[:i0] + src[i1:]

assert "line_shade" not in src
assert "paintAffine_shade" not in src
assert "case 41" not in src
assert src.count("static final void paintAffine_0(") == 2
assert "public static void line_0(" in src
open(p, "w", encoding="latin-1").write(src)
print("undo OK")
