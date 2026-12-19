package code.Rendering;

import code.Math.Matrix;
import code.Rendering.Meshes.MeshImage;
import code.Rendering.Meshes.Polygon3V;
import code.Rendering.Meshes.Polygon4V;

/**
 * SHADOWMAP + PCF: тени динамических объектов (NPC) на полу.
 * Статика и .vla-лайтмапы НЕ трогаются: тень умножается на пиксель пола
 * в TexturingFloors (только режимы 0/13/9_HQ), источники тени - NPC-меши.
 *
 * Алгоритм (см. scripts/shadow_proto.py):
 *  1. begin(): орто-базис вдоль DirectX7.lightdir*, центр = игрок.
 *  2. raster(): меши NPC -> карта глубины (min z вдоль света).
 *  3. finish(): coverage с PCF 2x2 + blur 3x3 (мягкие края) -> cov[] (16..255).
 *  4. TexturingFloors: per-pixel лукап cov[] + packed mul (rgb * sh >> 8).
 *
 * Формат каналов шейдинга: как UV-каналы (uz/vz формат TexturingPers, fp=12),
 * единица = 1/256 тайла карты (как au = 1/256 тайла текстуры).
 */
public class ShadowMap {

    public static boolean enabled = false;
    public static int smSize = 64;              // размер карты (2^n)
    public static int wBit = 6;
    public static int maskX = 63, maskY = 63;

    public static int[] cov = new int[64 * 64]; // множитель яркости 16..255
    static int[] depth = new int[64 * 64];      // min depth вдоль света
    static int dfill = 0x7fffffff;

    // орто-базис карты (fp14): right r*, up u*, light l*
    static int r0, r1, r2, u0, u1, u2, l0, l1, l2;
    static int cx, cy, cz;                      // центр (игрок)
    static int planeY;                          // высота плоскости-принимателя
    static int kScale;                          // sU(1/256 тайла) = sU * kScale
    static int dp0, dpdx, dpdy;                 // plane depth (аффинно по texel)

    // интерполяторы для TexturingFloors (формат как uz_start, fp=12)
    public static int shuStart, shvStart, shuEnd, shvEnd;
    public static int dshuStart, dshvStart, dshuEnd, dshvEnd;
    public static int dshu, dshv;
    public static boolean recv = false;

    /** sU полигона-вертекста: единица = 1/256 карты (формат канала как au), 0..256. */
    public static final int shuT(int x, int y, int z) {
        return (int) (((long) r0 * (x - cx) + (long) r1 * (y - cy) + (long) r2 * (z - cz)) >>> 18) + 128;
    }

    public static final int shvT(int x, int y, int z) {
        return (int) (((long) u0 * (x - cx) + (long) u1 * (y - cy) + (long) u2 * (z - cz)) >>> 18) + 128;
    }

    /** сдвиг канала (fp=12 формат) -> индекс тайла карты. */
    public static int shShift = 14;

    static final int isqrt(long v) {
        long r = 0, bit = 1L << 40;
        while (bit > v) bit >>= 2;
        while (bit != 0) {
            if (v >= r + bit) { v -= r + bit; r = (r >> 1) + bit; } else r >>= 1;
            bit >>= 2;
        }
        return (int) r;
    }

    public static void setSize(int size) {
        if (size < 32) size = 32;
        if (size > 256) size = 256;
        int p2 = 32;                    // привести к степени двойки (битовые маски!)
        while ((p2 << 1) <= size) p2 <<= 1;
        size = p2;
        smSize = size;
        wBit = 0; while ((1 << wBit) < smSize) wBit++;
        maskX = maskY = smSize - 1;
        cov = new int[smSize * smSize];
        depth = new int[smSize * smSize];
        shShift = 20 - wBit;
    }

    /** Начало кадра: базис из света, центр - позиция игрока. */
    public static void begin(int px, int py, int pz) {
        cx = px; cy = py; cz = pz;
        planeY = py;
        int lx = DirectX7.lightdirx, ly = DirectX7.lightdiry, lz = DirectX7.lightdirz;
        if (lx == 0 && ly == 0 && lz == 0) { lx = 0; ly = -4096; lz = 0; }
        int len = isqrt((long) lx * lx + (long) ly * ly + (long) lz * lz);
        if (len == 0) { lx = 0; ly = -4096; lz = 0; len = 4096; }
        l0 = (int) ((long) lx << 14) / len;
        l1 = (int) ((long) ly << 14) / len;
        l2 = (int) ((long) lz << 14) / len;
        // right = normalize(cross(up=(0,1,0), light))
        int rx = l2, ry = 0, rz = -l0;
        int rlen = isqrt((long) rx * rx + (long) rz * rz);
        if (rlen == 0) { rx = 1 << 14; rz = 0; rlen = 1 << 14; }
        r0 = (int) ((long) rx << 14) / rlen;
        r1 = 0;
        r2 = (int) ((long) rz << 14) / rlen;
        // up = cross(light, right)
        u0 = (int) (((long) l1 * r2 - (long) l2 * r1) >> 14);
        u1 = (int) (((long) l2 * r0 - (long) l0 * r2) >> 14);
        u2 = (int) (((long) l0 * r1 - (long) l1 * r0) >> 14);

        kScale = (smSize << 8) / 4096;          // 4096 world units = вся карта

        // plane depth по texel: аффинная функция (tx,ty)
        // луч texel'а: P0 = C + right*sU + up*sV, sU = (tx - smSize/2) * 4096/smSize
        int wpt = 4096 / smSize;                // world per texel
        dp0 = planeDepthAtTexel(0, 0, wpt);
        dpdx = planeDepthAtTexel(1, 0, wpt) - dp0;
        dpdy = planeDepthAtTexel(0, 1, wpt) - dp0;

        for (int i = 0; i < depth.length; i++) depth[i] = dfill;
    }

    static int planeDepthAtTexel(int tx, int ty, int wpt) {
        long su = (long) (tx - (smSize >> 1)) * wpt;
        long sv = (long) (ty - (smSize >> 1)) * wpt;
        // P0 = C + right*su + up*sv
        long p0x = cx + ((r0 * su + u0 * sv) >> 14);
        long p0y = cy + ((r1 * su + u1 * sv) >> 14);
        long p0z = cz + ((r2 * su + u2 * sv) >> 14);
        // луч P0 + unit*t пересекает planeY: t = (planeY - p0y)/unit_y (fp14)
        long t = 0;
        if (l1 != 0) t = (((long) planeY - p0y) << 14) / l1;
        long qx = p0x + ((l0 * t) >> 14);
        long qz = p0z + ((l2 * t) >> 14);
        // глубина = расстояние ОТ солнца = dot(C - Q, unit)
        long d = ((cx - qx) * l0 + (cy - planeY) * l1 + (cz - qz) * l2) >> 14;
        return (int) d;
    }

    /**
     * Depth-пасс одного меша: world = m * model-vertex (формат Matrix fp14),
     * растер min-depth в карту.
     */
    public static void raster(MeshImage mesh, Matrix m) {
        try {
            if (mesh == null || m == null) return;
            code.Rendering.Meshes.Mesh me = mesh.getMesh();
            if (me == null) return;
            RenderObject[] ps = me.getPolygons();
            if (ps == null) return;
            final int fp = Matrix.fp - 2;
            final int m00 = m.m00 >> 2, m01 = m.m01 >> 2, m02 = m.m02 >> 2, m03 = m.m03;
            final int m10 = m.m10 >> 2, m11 = m.m11 >> 2, m12 = m.m12 >> 2, m13 = m.m13;
            final int m20 = m.m20 >> 2, m21 = m.m21 >> 2, m22 = m.m22 >> 2, m23 = m.m23;

            for (int i = 0; i < ps.length; i++) {
                Polygon3V p;
                Vertex a, b, c;
                if (ps[i] instanceof Polygon3V) {
                    p = (Polygon3V) ps[i];
                    a = p.a; b = p.b; c = p.c;
                } else if (ps[i] instanceof Polygon4V) {
                    Polygon4V q = (Polygon4V) ps[i];
                    tri(m, q.a, q.b, q.c, fp, m00, m01, m02, m03, m10, m11, m12, m13, m20, m21, m22, m23);
                    tri(m, q.a, q.c, q.d, fp, m00, m01, m02, m03, m10, m11, m12, m13, m20, m21, m22, m23);
                    continue;
                } else continue;
                tri(m, a, b, c, fp, m00, m01, m02, m03, m10, m11, m12, m13, m20, m21, m22, m23);
            }
        } catch (Throwable t) { /* тень не должна ронять игру */ }
    }

    static void tri(Matrix m, Vertex a, Vertex b, Vertex c,
            int fp, int m00, int m01, int m02, int m03,
            int m10, int m11, int m12, int m13,
            int m20, int m21, int m22, int m23) {
        if (a == null || b == null || c == null) return;
        // world coords
        long ax = ((long) a.x * m00 + (long) a.y * m01 + (long) a.z * m02 >> fp) + m03;
        long ay = ((long) a.x * m10 + (long) a.y * m11 + (long) a.z * m12 >> fp) + m13;
        long az = ((long) a.x * m20 + (long) a.y * m21 + (long) a.z * m22 >> fp) + m23;
        long bx = ((long) b.x * m00 + (long) b.y * m01 + (long) b.z * m02 >> fp) + m03;
        long by = ((long) b.x * m10 + (long) b.y * m11 + (long) b.z * m12 >> fp) + m13;
        long bz = ((long) b.x * m20 + (long) b.y * m21 + (long) b.z * m22 >> fp) + m23;
        long cxx = ((long) c.x * m00 + (long) c.y * m01 + (long) c.z * m02 >> fp) + m03;
        long cyy = ((long) c.x * m10 + (long) c.y * m11 + (long) c.z * m12 >> fp) + m13;
        long czz = ((long) c.x * m20 + (long) c.y * m21 + (long) c.z * m22 >> fp) + m23;

        // light space
        int wpt = 4096 / smSize;
        int half = smSize >> 1;
        long au = ((r0 * (ax - cx) + r1 * (ay - cy) + r2 * (az - cz)) >> 14) / wpt + half;
        long av = ((u0 * (ax - cx) + u1 * (ay - cy) + u2 * (az - cz)) >> 14) / wpt + half;
        long ad = (l0 * (cx - ax) + l1 * (cy - ay) + l2 * (cz - az)) >> 14;
        long bu = ((r0 * (bx - cx) + r1 * (by - cy) + r2 * (bz - cz)) >> 14) / wpt + half;
        long bv = ((u0 * (bx - cx) + u1 * (by - cy) + u2 * (bz - cz)) >> 14) / wpt + half;
        long bd = (l0 * (cx - bx) + l1 * (cy - by) + l2 * (cz - bz)) >> 14;
        long cu = ((r0 * (cxx - cx) + r1 * (cyy - cy) + r2 * (czz - cz)) >> 14) / wpt + half;
        long cv = ((u0 * (cxx - cx) + u1 * (cyy - cy) + u2 * (czz - cz)) >> 14) / wpt + half;
        long cd = (l0 * (cx - cxx) + l1 * (cy - cyy) + l2 * (cz - czz)) >> 14;

        // bbox
        int minx = (int) Math.min(au, Math.min(bu, cu));
        int maxx = (int) Math.max(au, Math.max(bu, cu));
        int miny = (int) Math.min(av, Math.min(bv, cv));
        int maxy = (int) Math.max(av, Math.max(bv, cv));
        if (maxx < 0 || maxy < 0 || minx >= smSize || miny >= smSize) return;
        if (minx < 0) minx = 0; if (miny < 0) miny = 0;
        if (maxx >= smSize) maxx = smSize - 1; if (maxy >= smSize) maxy = smSize - 1;

        long den = (bv - cv) * (au - cu) + (cu - bu) * (av - cv);
        if (den == 0) return;
        for (int py = miny; py <= maxy; py++) {
            for (int px = minx; px <= maxx; px++) {
                long w0 = ((bv - cv) * (px - cu) + (cu - bu) * (py - cv));
                long w1 = ((cv - av) * (px - cu) + (au - cu) * (py - cv));
                long w2 = den - w0 - w1;
                if ((den > 0 && w0 >= 0 && w1 >= 0 && w2 >= 0) ||
                    (den < 0 && w0 <= 0 && w1 <= 0 && w2 <= 0)) {
                    long d = (w0 * ad + w1 * bd + w2 * cd) / den;
                    int idx = py * smSize + px;
                    if (d < depth[idx]) depth[idx] = (int) d;
                }
            }
        }
    }

    /** Coverage + PCF 2x2 + blur 3x3. cov: 16 (тень) .. 255 (свет). */
    public static void finish() {
        int wpt = 4096 / smSize;
        int half = smSize >> 1;
        int[] tmp = new int[smSize * smSize];
        for (int ty = 0; ty < smSize; ty++) {
            for (int tx = 0; tx < smSize; tx++) {
                int dp = dp0 + dpdx * tx + dpdy * ty;
                int acc = 0;
                // PCF 2x2: 4 суб-луча со смещением +/-0.25 тайла
                for (int q = 0; q < 4; q++) {
                    int ox = (q & 1) == 0 ? -1 : 1;
                    int oy = (q < 2) ? -1 : 1;
                    int sx2 = tx + (ox > 0 ? 1 : 0);
                    int sy2 = ty + (oy > 0 ? 1 : 0);
                    if (sx2 < 0) sx2 = 0; if (sy2 < 0) sy2 = 0;
                    if (sx2 >= smSize) sx2 = smSize - 1;
                    if (sy2 >= smSize) sy2 = smSize - 1;
                    int dd = depth[sy2 * smSize + sx2];
                    if (dd >= dp - 64) acc++;    // 64 = bias
                }
                tmp[ty * smSize + tx] = acc * 255 / 4;
            }
        }
        // blur 3x3 (1-2-1 по осям)
        for (int ty = 0; ty < smSize; ty++) {
            for (int tx = 0; tx < smSize; tx++) {
                int s = tmp[ty * smSize + tx] * 2;
                s += tmp[ty * smSize + (tx > 0 ? tx - 1 : 0)];
                s += tmp[ty * smSize + (tx < smSize - 1 ? tx + 1 : smSize - 1)];
                s += tmp[(ty > 0 ? ty - 1 : 0) * smSize + tx] * 2;
                s += tmp[(ty < smSize - 1 ? ty + 1 : smSize - 1) * smSize + tx] * 2;
                s += tmp[(ty > 0 ? ty - 1 : 0) * smSize + (tx > 0 ? tx - 1 : 0)];
                s += tmp[(ty < smSize - 1 ? ty + 1 : smSize - 1) * smSize + (tx < smSize - 1 ? tx + 1 : smSize - 1)];
                s /= 10;
                cov[ty * smSize + tx] = 16 + (s * 239 >> 8);  // 16..255
            }
        }
    }
}
