#!/usr/bin/env python3
"""gen_dynshade2.py: remaining dyn-shade wiring (DirectX7 curShade, NPC.dynLight
+ sceneLight, LevelLoader DYN_LIGHT). Run after gen_dynshade.py."""

WT = "/tmp/wt"

# ----------------------------------------------------------------- DirectX7
p = "src/code/Rendering/DirectX7.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()
if "curShade" not in src:
    a = "public static int nightVision = 0;"
    assert src.count(a) == 1
    src = src.replace(a, a + "\n   public static int curShade = 255;")
    open(path, "w", encoding="latin-1").write(src)
print("DirectX7 OK: curShade")

# ----------------------------------------------------------------- NPC
p = "src/code/AI/NPC.java"
path = f"{WT}/{p}"
src = open(path, encoding="latin-1").read()
if "dynLight" not in src:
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
if "DYN_LIGHT" not in src:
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

print("dynshade2 DONE")
