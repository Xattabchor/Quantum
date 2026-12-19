#!/usr/bin/env python3
"""gen_shadows.py: SHADOWMAP+PCF для Quantum.
1. ShadowMap.java -> src/code/Rendering/ShadowMap.java
2. TexturingPers.paint: recv + теневые UV-каналы (статики, формат как uz).
3. TexturingFloors: paintFloor/_9_HQ/_13 - теневые span-setup + пиксельные
   клоны с mul (ветка на спан: оригинал нетронут при recv=false).
4. GameScreen: теневой проход (begin + raster NPC + finish) перед scene.render.
5. LevelLoader: ключи SHADOWMAP / SHADOWMAP_SIZE.
"""
import re
import shutil

WT = "/tmp/wt"

# ---------------------------------------------------------------- 1. ShadowMap.java
shutil.copy("scripts/gen_files/ShadowMap.java", f"{WT}/src/code/Rendering/ShadowMap.java")
print("ShadowMap.java copied")

# ---------------------------------------------------------------- 2. TexturingPers
p = f"{WT}/src/code/Rendering/TexturingPers.java"
src = open(p, encoding="latin-1").read()

a = "        final int W_UNIT = texture.rImg.W_UNIT;"
assert src.count(a) == 1
src = src.replace(a, "        ShadowMap.recv = ShadowMap.enabled && ny <= -4000 && q > 999;\n" + a)

a = ("        int auz = au*awz; int avz = av*awz;\n"
     "        int buz = bu*bwz; int bvz = bv*bwz;\n"
     "        int cuz = cu*cwz; int cvz = cv*cwz;")
assert src.count(a) == 1
src = src.replace(a, a + """

        int ashu = 0, ashv = 0, bshu = 0, bshv = 0, cshu = 0, cshv = 0;
        if(ShadowMap.recv) {
            ashu = ShadowMap.shuT(a.x, a.y, a.z) * awz; ashv = ShadowMap.shvT(a.x, a.y, a.z) * awz;
            bshu = ShadowMap.shuT(b.x, b.y, b.z) * bwz; bshv = ShadowMap.shvT(b.x, b.y, b.z) * bwz;
            cshu = ShadowMap.shuT(c.x, c.y, c.z) * cwz; cshv = ShadowMap.shvT(c.x, c.y, c.z) * cwz;
        }""")

a = "        int dvz_start = ((cvz - avz)<<fp) / tempI;"
assert src.count(a) == 1
src = src.replace(a, a + """
        int dshu_start = ((cshu - ashu)<<fp) / tempI;
        int dshv_start = ((cshv - ashv)<<fp) / tempI;""")

a = "        int dx_end=0, dwz_end=0, duz_end=0, dvz_end=0, df_end=0, dg_end=0, db_end=0;"
assert src.count(a) == 1
src = src.replace(a, a + "\n        int dshu_end=0, dshv_end=0;")

a = "            dvz_end = ((bvz - avz)<<fp) / tempI ;"
assert src.count(a) == 1
src = src.replace(a, a + """
            dshu_end = ((bshu - ashu)<<fp) / tempI;
            dshv_end = ((bshv - ashv)<<fp) / tempI;""")

a = "        int vz_start = (avz<<fp) + dvz_start* tempI;"
assert src.count(a) == 1
src = src.replace(a, a + """
        int shu_start = (ashu<<fp) + dshu_start* tempI;
        int shv_start = (ashv<<fp) + dshv_start* tempI;""")

a = "        int vz_end = bvz<<fp;"
assert src.count(a) == 1
src = src.replace(a, a + "\n        int shu_end = bshu<<fp;\n        int shv_end = bshv<<fp;")

a = "        final int dwz = (wz_start - wz_end)/ tempI;"
assert src.count(a) == 1
src = src.replace(a, a + """
        final int dshu = (shu_start - shu_end)/ tempI;
        final int dshv = (shv_start - shv_end)/ tempI;""")

a = "        vz_start = vz_end = avz<<fp;"
assert src.count(a) == 1
src = src.replace(a, a + "\n        shu_start = shu_end = ashu<<fp;\n        shv_start = shv_end = ashv<<fp;")

a = "        int dwz_start2=dwz_start;"
assert src.count(a) == 1
src = src.replace(a, a + "\n        int dshu_start2=dshu_start;\n        int dshv_start2=dshv_start;")

# y-adjust (2 места, разные отступы)
pat = re.compile(r"\n(\s*)(vz_start -= dvz_start\*y_start;)")
src, n = pat.subn(r"\n\1\2\n\1shu_start -= dshu_start*y_start;\n\1shv_start -= dshv_start*y_start;", src)
assert n == 2, n
pat = re.compile(r"\n(\s*)(vz_end -= dvz_end\*y_start;)")
src, n = pat.subn(r"\n\1\2\n\1shu_end -= dshu_end*y_start;\n\1shv_end -= dshv_end*y_start;", src)
assert n == 2, n

# swap (2 места)
pat = re.compile(r"\n(\s*)(tmp=vz_start; vz_start=vz_end; vz_end = tmp;)")
src, n = pat.subn(r"\n\1\2\n\1tmp=shu_start; shu_start=shu_end; shu_end = tmp;\n\1tmp=shv_start; shv_start=shv_end; shv_end = tmp;", src)
assert n == 2, n

# statics load перед каждым switch
pat = re.compile(r"\n(\s*)(switch \(dmode\) \{)")
load = (r"\n\1ShadowMap.shuStart = shu_start; ShadowMap.shvStart = shv_start;"
        r"\n\1ShadowMap.shuEnd = shu_end; ShadowMap.shvEnd = shv_end;"
        r"\n\1ShadowMap.dshuStart = dshu_start; ShadowMap.dshvStart = dshv_start;"
        r"\n\1ShadowMap.dshuEnd = dshu_end; ShadowMap.dshvEnd = dshv_end;"
        r"\n\1ShadowMap.dshu = dshu; ShadowMap.dshv = dshv;"
        r"\n\1\2")
src, n = pat.subn(load, src)
assert n == 2, n

# второй sub-triangle
a = "        duz_start = duz_start2;"
assert src.count(a) == 1
src = src.replace(a, a + "\n        dshu_start = dshu_start2;\n        dshv_start = dshv_start2;")

a = "        vz_start = (avz<<fp) + dvz_start* tempI;"
assert src.count(a) == 1  # без int - второй блок
src = src.replace(a, a + "\n        shu_start = (ashu<<fp) + dshu_start* tempI;\n        shv_start = (ashv<<fp) + dshv_start* tempI;")

a = "        vz_end = bvz<<fp;"
assert src.count(a) == 1  # без int - второй блок
src = src.replace(a, a + "\n        shu_end = bshu<<fp;\n        shv_end = bshv<<fp;")

a = "        dvz_end = ((cvz - bvz)<<fp) / tempI;"
assert src.count(a) == 1
src = src.replace(a, a + "\n        dshu_end = ((cshu - bshu)<<fp) / tempI;\n        dshv_end = ((cshv - bshv)<<fp) / tempI;")

open(p, "w", encoding="latin-1").write(src)
print("TexturingPers OK: recv + channels threaded")

# ---------------------------------------------------------------- 3. TexturingFloors
p = f"{WT}/src/code/Rendering/TexturingFloors.java"
src = open(p, encoding="latin-1").read()

defs = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r'static final void (paintFloor[a-zA-Z0-9_]*)\(', src)]
defs.sort()
bounds = {}
for k in range(len(defs)):
    i0 = defs[k][0]
    i1 = defs[k + 1][0] if k + 1 < len(defs) else len(src)
    bounds[defs[k][2]] = (i0, i1)

SPAN_SETUP = """        int shu = 0, shv = 0, dshus = 0, dshvs = 0, shres, shs;
        if(ShadowMap.recv) {
            shu = (int)(((long) ShadowMap.shuStart << fp) / wz_a);
            shv = (int)(((long) ShadowMap.shvStart << fp) / wz_a);
            dshus = ((int)(((long) ShadowMap.shuEnd << fp) / wz_b) - shu) / length;
            dshvs = ((int)(((long) ShadowMap.shvEnd << fp) / wz_b) - shv) / length;
        }
"""

PX = re.compile(r"if\(\(col=\s*tex\[(?P<t>.*?)\]\)\s*!=\s*0\)\s*rgb\[(?P<o>x1(?:\+\d+)?)\]=(?P<e>.*?);", re.S)

def shadow_pixel(m):
    t = m.group("t")
    o = m.group("o")
    e = m.group("e")
    return ("if((col=tex[" + t + "]) != 0) { shres=" + e + "; shu+=dshus; shv+=dshvs; "
            "shs=ShadowMap.cov[((shv>>>ShadowMap.shShift)&ShadowMap.maskY)<<ShadowMap.wBit"
            "|((shu>>>ShadowMap.shShift)&ShadowMap.maskX)]; "
            "rgb[" + o + "]=(((shres&0xFF00FF)*shs)&0xFF00FF00|((shres&0x00FF00)*shs)&0x00FF0000)>>>8; }")

def wrap_loops(seg):
    """обернуть все while-циклы с rgb[x1]= в if(!ShadowMap.recv){ориг}else{клон}"""
    out = []
    pos = 0
    wrapped = 0
    while True:
        w = seg.find("while(", pos)
        if w < 0:
            out.append(seg[pos:])
            break
        brace = seg.find("{", w)
        ok = brace >= 0
        j = brace if ok else 0
        depth = 0
        while ok and j < len(seg):
            if seg[j] == "{":
                depth += 1
            elif seg[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if not ok or j >= len(seg):
            out.append(seg[pos:w + 6])
            pos = w + 6
            continue
        block = seg[w:j + 1]
        if "rgb[" in block:
            clone = PX.sub(shadow_pixel, block)
            assert clone.count("]=(((shres") == clone.count("rgb["), "untransformed pixel"
            wrapped += 1
            out.append(seg[pos:w])
            out.append("if(!ShadowMap.recv){")
            out.append(block)
            out.append("}else{")
            out.append(clone)
            out.append("}")
        else:
            out.append(seg[pos:j + 1])
        pos = j + 1
    return "".join(out), wrapped

total_wrap = 0
for name in ("paintFloor_13", "paintFloor_9_HQ", "paintFloor"):  # задом наперёд: индексы не сдвигаются
    i0, i1 = bounds[name]
    seg = src[i0:i1]
    # for-comma per-row advance
    a = "vz_end += dvz_end,"
    assert seg.count(a) == 1
    seg = seg.replace(a, a + (" ShadowMap.shuStart += ShadowMap.dshuStart,"
                              " ShadowMap.shvStart += ShadowMap.dshvStart,"
                              " ShadowMap.shuEnd += ShadowMap.dshuEnd,"
                              " ShadowMap.shvEnd += ShadowMap.dshvEnd,"))
    # span setup перед первым while с rgb[x1]=
    loops = [m.start() for m in re.finditer(r"while\(", seg)]
    first_px = None
    for lp in loops:
        brace = seg.find("{", lp)
        ok = brace >= 0
        j = brace if ok else 0
        depth = 0
        while ok and j < len(seg):
            if seg[j] == "{":
                depth += 1
            elif seg[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if not ok or j >= len(seg):
            continue
        if "rgb[" in seg[lp:j + 1]:
            first_px = lp
            break
    assert first_px is not None
    # если между присвоениями du/dv и циклами стоит if(Main.s60Optimization) —
    # setup должен быть ПЕРЕД ним (хвостовой цикл живёт вне s60-блока)
    ins = first_px
    anchor = seg.rfind("dv = ((int", 0, first_px)
    if anchor < 0:
        anchor = 0
    last = None
    for m in re.finditer(r"\n\s*if\(Main\.s60Optimization", seg[anchor:first_px]):
        last = m
    if last:
        ins = anchor + last.start() + 1
    seg = seg[:ins] + SPAN_SETUP + seg[ins:]
    # wrap loops
    seg, wcount = wrap_loops(seg)
    assert wcount == 2, (name, wcount)
    total_wrap += wcount
    src = src[:i0] + seg + src[i1:]

assert total_wrap == 6
open(p, "w", encoding="latin-1").write(src)
print("TexturingFloors OK: 3 functions x (span + 2 loops)")

# ---------------------------------------------------------------- 4. GameScreen
p = f"{WT}/src/code/Gameplay/GameScreen.java"
src = open(p, encoding="latin-1").read()
a = "            code.Gameplay.Map.BlinkLight.tick();"
assert src.count(a) == 1
hook = a + """
            if(code.Rendering.ShadowMap.enabled) {
                try {
                    if(player.getCharacter() != null && scene.getHouse() != null) {
                        code.Rendering.ShadowMap.begin(player.getCharacter().getTransform().m03,
                                player.getCharacter().getTransform().m13, player.getCharacter().getTransform().m23);
                        java.util.Vector shobjs = Main.updateOnlyNear ? scene.getHouse().getNearObjects(player.getPart()) : scene.getHouse().getObjects();
                        for(int shi = 0; shi < shobjs.size(); shi++) {
                            Object sho = shobjs.elementAt(shi);
                            if(sho instanceof code.AI.NPC) {
                                code.AI.NPC shn = (code.AI.NPC) sho;
                                if(shn.meshImage != null && shn.getCharacter() != null)
                                    code.Rendering.ShadowMap.raster(shn.meshImage, shn.getCharacter().getTransform());
                            }
                        }
                        code.Rendering.ShadowMap.finish();
                    }
                } catch (Throwable t) { code.Rendering.ShadowMap.enabled = false; }
            }"""
src = src.replace(a, hook)
open(p, "w", encoding="latin-1").write(src)
print("GameScreen OK: shadow pass hook")

# ---------------------------------------------------------------- 5. LevelLoader
p = f"{WT}/src/code/Gameplay/LevelLoader.java"
src = open(p, encoding="latin-1").read()
a = '        String postStr = getString("POST", lvl, setting); // post-frame effect'
assert src.count(a) == 1
src = src.replace(a, a + """
        try {
            code.Rendering.ShadowMap.enabled = getInt("SHADOWMAP", lvl, setting, 0) != 0;
            if(code.Rendering.ShadowMap.enabled) code.Rendering.ShadowMap.setSize(getInt("SHADOWMAP_SIZE", lvl, setting, 64));
        } catch (Throwable t) { code.Rendering.ShadowMap.enabled = false; }""")
open(p, "w", encoding="latin-1").write(src)
print("LevelLoader OK: SHADOWMAP keys")

print("gen_shadows DONE")
