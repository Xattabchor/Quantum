#!/usr/bin/env python3
"""gen_dynshade.py: mode 41 shade painter (texel x DirectX7.curShade, packed
mul, texel 0 = hole) + wiring: MeshImage.shade, NPC.dynLight + sceneLight()
sampled from the baked floor poly, LevelLoader DYN_LIGHT key. /tmp/wt tree."""
import sys

WT = "/tmp/wt"
FP = "        int fp = Matrix.fp;"

# ----------------------------------------------------------------- TexturingAffine
p = "src/code/Rendering/TexturingAffine.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()

LINE_SHADE = (
    "private static final void line_shade(\n"
    "        int x1,int x2,\n"
    "        int[] rgb,\n"
    "        int[] tex,int lengthBIT,int widthBIT,\n"
    "        int u,int v,\n"
    "        int du,int dv){\n"
    "final int s = DirectX7.curShade;\n"
    "while(x1 < x2) {\n"
    "int col;\n"
    "if((col=tex[((((v+=dv)>>>fp)<<widthBIT) + ((u+=du)>>>fp)) &lengthBIT])!= 0) \n"
    "    rgb[x1]= (((col & 0xFF00FF) * s) & 0xFF00FF00 | ((col & 0x00FF00) * s) & 0x00FF0000) >>> 8;\n"
    "x1++;\n"
    "}\n"
    "}\n\n"
)
anchor = "    public static void line_0(int x1, final int x2,"
i = src.index(anchor)
src = src[:i] + LINE_SHADE + src[i:]

sig = "static final void paintAffine_0(DirectX7 g3d, Texture texture,"
end = "static final void paintAffine_haze(DirectX7 g3d, Texture texture,"
i0 = src.index(sig)
i0 = src.index(sig, i0 + 10)  # second = live copy (first sits in a comment)
i1 = src.index(end)
clone = src[i0:i1]
assert len(clone) > 1000
assert "line_0(int x1" not in clone
if "    public static void line_bump(" in clone:
    clone = clone[:clone.index("    public static void line_bump(")]
assert len(clone) > 1000
call_old = "line_0(x1, x2, rgb, tex, lengthBIT, widthBIT, u, v,  du, dv);"
call_new = "line_shade(x1, x2, rgb, tex, lengthBIT, widthBIT, u, v,  du, dv);"
assert clone.count(call_old) == 1
clone = clone.replace(call_old, call_new)
assert "paintAffine_0(" in clone
clone = clone.replace("paintAffine_0(", "paintAffine_shade(")
block = clone + "\n"

src = src[:i0] + block + src[i0:]

case_anchor = ("case 38:{\n    paintAffine_bump(g3d,texture,a,au,av,b,bu,bv,c,cu,cv);\n"
               "    break;\n}\n")
assert src.count(case_anchor) == 1
case41 = ("case 41:{\n    paintAffine_shade(g3d,texture,a,au,av,b,bu,bv,c,cu,cv);\n"
          "    break;\n}\n")
src = src.replace(case_anchor, case_anchor + case41)
for name in ("line_shade", "paintAffine_shade", "case 41"):
    assert name in src, name
open(path, "w", encoding="latin-1").write(src)
print("affine OK: shade funcs + case 41")

# ----------------------------------------------------------------- TexturingPers
SH_PIXELS = (
    "du2 = du<<1; dv2 = dv<<1;\n"
    "                \n"
    "                while(x1<lineEnd)\n"
    "                {\n"
    "                if((col=tex[((((v+=dv)>>>fp)<<widthBIT) + ((u+=du)>>>fp)) &lengthBIT]) != 0) rgb[x1]= (((col & 0xFF00FF) * s) & 0xFF00FF00 | ((col & 0x00FF00) * s) & 0x00FF0000) >>> 8;\n"
    "                x1++;\n"
    "                }\n"
    "                \n"
)

p = "src/code/Rendering/TexturingPers.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()

sig = "static final void paintMiniTrianglePers_0("
end = "    static final void paintMiniTrianglePers_haze("
i0 = src.index(sig)
i1 = src.index(end)
clone = src[i0:i1]
assert len(clone) > 1000
assert clone.count("int col;") == 1
clone = clone.replace("int col;", "int col;\n        final int s = DirectX7.curShade;")
r = clone.index("du2 = du<<1;")
r_end = clone.index("x1++;", r) + len("x1++;\n}")
clone = clone[:r] + SH_PIXELS + clone[r_end:]
assert "paintMiniTrianglePers_0(" in clone
clone = clone.replace("paintMiniTrianglePers_0(", "paintMiniTrianglePers_shade(")
src = src[:i0] + clone + "\n" + src[i0:]

c38a = "\n                case 38: {"
c38b = "\n            case 38: {"
assert src.count(c38a) == 1 and src.count(c38b) == 1

def case41(ind):
    s = " " * ind
    return (f"{s}case 41: {{\n"
            f"{s}    paintMiniTrianglePers_shade(g3d, texture, y_start, y_end,\n"
            f"{s}            x_start, wz_start, uz_start, vz_start,\n"
            f"{s}            x_end, wz_end, uz_end, vz_end,\n"
            f"{s}            dx_start, dwz_start, duz_start, dvz_start,\n"
            f"{s}            dx_end, dwz_end, duz_end, dvz_end,\n"
            f"{s}            dwz, duz, dvz, fogc, q);\n"
            f"{s}    break;\n"
            f"{s}}}\n")

src = src.replace(c38a, "\n" + case41(16) + c38a)
src = src.replace(c38b, "\n" + case41(12) + c38b)
assert src.count("paintMiniTrianglePers_shade(") == 3  # 1 def + 2 calls
open(path, "w", encoding="latin-1").write(src)
print("pers OK: shade painter + case 41 x2")

# ----------------------------------------------------------------- MeshImage
p = "src/code/Rendering/Meshes/MeshImage.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()
a = "    private int frame=0;"
assert src.count(a) == 1
src = src.replace(a, a + "\n    public int shade = 255;")
a = "        mesh.render(g3d, x1, y1, x2, y2);"
assert src.count(a) == 2
src = src.replace(a, "        DirectX7.curShade = shade;\n" + a)
open(path, "w", encoding="latin-1").write(src)
print("MeshImage OK: shade field + 2 writes")

# ----------------------------------------------------------------- DirectX7
p = "src/code/Rendering/DirectX7.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()
a = "public static int nightVision = 0;"
assert src.count(a) == 1
src = src.replace(a, a + "\n   public static int curShade = 255;")
open(path, "w", encoding="latin-1").write(src)
print("DirectX7 OK: curShade")

# ----------------------------------------------------------------- NPC
p = "src/code/AI/NPC.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()

a = "    public final boolean checkVisiblity(DirectX7 g3d, int x, int y, int z, int x1, int y1, int x2, int y2) {"
assert src.count(a) == 1
hdr = (
    "    public int dynLight = 0;\n\n"
    "    private final int sceneLight() {\n"
    "        code.Rendering.RenderObject fp = character.oldFloorPoly;\n"
    "        if(fp instanceof code.Rendering.Meshes.LightedPolygon4V) {\n"
    "            code.Rendering.Meshes.LightedPolygon4V p = (code.Rendering.Meshes.LightedPolygon4V) fp;\n"
    "            return (p.la + p.lb + p.lc + p.ld) >> 2;\n"
    "        }\n"
    "        if(fp instanceof code.Rendering.Meshes.LightedPolygon3V) {\n"
    "            code.Rendering.Meshes.LightedPolygon3V p = (code.Rendering.Meshes.LightedPolygon3V) fp;\n"
    "            return (p.la + p.lb + p.lc) / 3;\n"
    "        }\n"
    "        return 255;\n"
    "    }\n\n"
)
src = src.replace(a, hdr + a)

a = "            g3d.addRenderObject(meshImage, x1, y1, x2, y2);"
assert src.count(a) == 1
src = src.replace(a, "            if(dynLight != 0) meshImage.shade = sceneLight();\n" + a)
open(path, "w", encoding="latin-1").write(src)
print("NPC OK: dynLight + sceneLight + render block")

# ----------------------------------------------------------------- LevelLoader
p = "src/code/Gameplay/LevelLoader.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()
a = "        NPC t = new NPC(new Vector3D(ps[0], ps[1], ps[2]), meim, hp, mt);"
assert src.count(a) == 1
add = (
    "\n        t.dynLight = getInt(\"DYN_LIGHT\", obj, Main.settings, key, 0);\n"
    "        if (t.dynLight != 0 && mt != null) {\n"
    "            for (int di = 0; di < mt.textures.length; di++) mt.textures[di].drawmode = 41;\n"
    "        }"
)
src = src.replace(a, a + add)
open(path, "w", encoding="latin-1").write(src)
print("LevelLoader OK: DYN_LIGHT + drawmode 41")

print("dynshade DONE")
