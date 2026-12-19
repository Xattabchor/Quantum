package code.Rendering;

import code.Math.Matrix;
import code.Rendering.Meshes.MeshImage;

/**
 * Отражения (см. docs/reflect.md):
 *   1) вода/мокрый пол      — drawmode 42: y-зеркало фреймбуфа вокруг горизонта + волны;
 *   3) френель-лак          — drawmode 43: glass_tex + френель-микс (по углу взгляда);
 *   2) отражения NPC        — зеркальный флип меша об опорную точку, drawmode 44 (mul-decal);
 *   7) планарное зеркало    — MIRROR=ось,координата + drawmode 45 на поверхности зеркала.
 *
 * Ключи уровня (/setting.txt): MIRROR = "y,2000" (ось x|y|z + координата плоскости),
 * REFLECTIONS = 0/1 (отражения NPC спрайтами).
 */
public final class Reflector {

    // ---- конфиг уровня (читает LevelLoader) ----
    public static boolean mirrorOn = false;
    public static int mirrorAxis = 1;          // 0=x, 1=y, 2=z
    public static int mirrorCoord = 0;
    public static boolean sprites = false;

    // ---- состояние кадра ----
    public static boolean inPass = false;      // идёт зеркальный проход (эффект 7)
    public static boolean flipCull = false;    // инверсия winding-теста (det < 0)
    public static int[] mirrorBuf = null;      // кадр зеркального прохода
    public static int horizonY = 0;            // строка горизонта для воды (эффект 1)
    public static int waveT = 0;               // фаза волн
    public static int fresK = 160;             // френель-вес 0..255 (эффект 3)

    private static int[] savedDisplay;
    private static Matrix savedCamera;
    private static float savedRotX, savedRotY;

    private Reflector() {
    }

    public static void reset() {
        mirrorOn = false;
        sprites = false;
        inPass = false;
        flipCull = false;
        mirrorBuf = null;
        fresK = 160;
    }

    /** MIRROR = "y,2000" (ось x|y|z + координата), REFLECTIONS = 0/1. */
    public static void levelConfig(String mirror, int refl) {
        reset();
        sprites = refl != 0;
        if (mirror == null) return;
        String s = mirror.trim();
        if (s.length() == 0) return;
        char ac = s.charAt(0);
        if (ac != 'x' && ac != 'X' && ac != 'y' && ac != 'Y' && ac != 'z' && ac != 'Z') return;
        int comma = s.indexOf(',');
        if (comma < 0) return;
        int axis = (ac == 'x' || ac == 'X') ? 0 : ((ac == 'z' || ac == 'Z') ? 2 : 1);
        try {
            int coord = Integer.parseInt(s.substring(comma + 1).trim());
            mirrorAxis = axis;
            mirrorCoord = coord;
            mirrorOn = true;
        } catch (Exception e) {
        }
    }

    /** Раз в кадр: фаза волн и строка горизонта воды (формула Skybox.renderGradient). */
    public static void tick(DirectX7 g3d, float pitchDeg) {
        waveT = (waveT + 3) & 255;
        horizonY = (int) (g3d.height / 2 + pitchDeg * g3d.height / g3d.fovY);
    }

    /**
     * Виртуальная камера зеркального прохода: M' = R x camera (R - отражение
     * плоскости). Детерминант отрицательный -> на время прохода flipCull = true.
     */
    public static Matrix mirrorCamera(DirectX7 g3d) {
        Matrix m = new Matrix();
        m.set(g3d.camera);
        if (mirrorAxis == 1) {
            m.m10 = -m.m10;
            m.m11 = -m.m11;
            m.m12 = -m.m12;
            m.m13 = 2 * mirrorCoord - m.m13;
        } else if (mirrorAxis == 0) {
            m.m00 = -m.m00;
            m.m01 = -m.m01;
            m.m02 = -m.m02;
            m.m03 = 2 * mirrorCoord - m.m03;
        } else {
            m.m20 = -m.m20;
            m.m21 = -m.m21;
            m.m22 = -m.m22;
            m.m23 = 2 * mirrorCoord - m.m23;
        }
        return m;
    }

    /** Начало зеркального прохода (эффект 7): рендер в mirrorBuf виртуальной камерой. */
    public static void beginPass(DirectX7 g3d, code.Gameplay.Map.Skybox sky) {
        int n = g3d.width * g3d.height;
        if (mirrorBuf == null || mirrorBuf.length != n) mirrorBuf = new int[n];
        savedDisplay = g3d.display;
        g3d.display = mirrorBuf;
        g3d.clearDisplay(0);
        savedCamera = new Matrix();
        savedCamera.set(g3d.camera);
        g3d.setCamera(mirrorCamera(g3d));
        inPass = true;
        flipCull = true;
        if (sky != null) {
            savedRotX = sky.rotateX;
            savedRotY = sky.rotateY;
            if (mirrorAxis == 1) sky.rotateX = -sky.rotateX;
            else if (mirrorAxis == 0) sky.rotateY = 180f - sky.rotateY;
            else sky.rotateY = -sky.rotateY;
        }
    }

    /** Конец зеркального прохода: восстановление дисплея, камеры и неба. */
    public static void endPass(DirectX7 g3d, code.Gameplay.Map.Skybox sky) {
        g3d.display = savedDisplay;
        savedDisplay = null;
        if (savedCamera != null) {
            g3d.setCamera(savedCamera);
            savedCamera = null;
        }
        inPass = false;
        flipCull = false;
        if (sky != null) {
            sky.rotateX = savedRotX;
            sky.rotateY = savedRotY;
        }
    }

    /**
     * Отражение NPC-меша (эффект 2): флип Y об опорную точку (m13 матрицы),
     * drawmode 44 (mul-decal) переключается на время рендера, яркость dim.
     */
    public static void drawSpriteReflection(DirectX7 g3d, MeshImage mi, Matrix worldMat, MultyTexture mt, int dim) {
        if (inPass || mi == null || worldMat == null) return;
        Matrix m = new Matrix();
        m.set(worldMat);
        m.m10 = -m.m10;
        m.m11 = -m.m11;
        m.m12 = -m.m12;
        Texture[] tx = (mt != null) ? mt.textures : null;
        int n = (tx != null) ? tx.length : 0;
        byte[] modes = new byte[n];
        for (int i = 0; i < n; i++) {
            modes[i] = tx[i].drawmode;
            tx[i].drawmode = 44;
        }
        int sh = mi.shade;
        mi.shade = dim;
        boolean fc = flipCull;
        flipCull = true;
        try {
            mi.setMatrix(g3d.computeFinalMatrix(m));
            mi.render(g3d, null);
        } catch (Throwable t) {
        } finally {
            flipCull = fc;
            mi.shade = sh;
            for (int i = 0; i < n; i++) tx[i].drawmode = modes[i];
        }
    }

    /**
     * Френель-вес (эффект 3): 0..255, больше на косых гранях.
     * n - нормаль полигона (fp12), взгляд - от камеры к вершине.
     */
    public static int fresnel(Vertex a, DirectX7 g3d, int nx, int ny, int nz) {
        long dx = (long) a.x - g3d.camera.m03;
        long dy = (long) a.y - g3d.camera.m13;
        long dz = (long) a.z - g3d.camera.m23;
        long d2 = dx * dx + dy * dy + dz * dz;
        if (d2 <= 0) return 160;
        long adot = dx * nx + dy * ny + dz * nz;
        if (adot < 0) adot = -adot;
        long r = 1;
        while (r * r < d2 && r < 1000000) r <<= 1;
        long x = r;
        long y = (x + d2 / x) >> 1;
        while (y < x) {
            x = y;
            y = (x + d2 / x) >> 1;
        }
        long len = x;
        if (len <= 0) return 160;
        long cos = adot / len; // 0..4096
        if (cos > 4096) cos = 4096;
        long t = 4096 - cos;
        long k = 48 + ((207 * t >> 12) * t >> 12);
        if (k > 255) k = 255;
        return (int) k;
    }
}
