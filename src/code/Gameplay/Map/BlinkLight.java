package code.Gameplay.Map;

import code.Rendering.Meshes.ColorLightedPolygon3V;
import code.Rendering.Meshes.ColorLightedPolygon4V;
import code.Rendering.Meshes.LightedPolygon3V;
import code.Rendering.Meshes.LightedPolygon4V;

/**
 * Blinking bulb: dynamic colored lighting on top of a baked lightmap
 * (render modes 9 and 13). Two baked maps are used: base (lamp off) and
 * the map baked with the lamp on. At load time delta = on - base; then
 * per-vertex coefficients are rewritten as f = base + (I * delta >> 8),
 * I = 0..255. Only vertices with a nonzero delta are updated.
 *
 * Map options (level txt):
 *   LIGHTMAP_BLINK=<file>  -- lightmap baked with the lamp on
 *   BLINK_SPEED=<frames>   -- blink period, default 30
 *   BLINK_MIN=<0..255>     -- minimum brightness, default 40
 *   BLINK_STYLE=<0|1|2>    -- 0 rectangle, 1 sine, 2 flicker (default)
 *
 * The update pattern lives in this class, the span painters are untouched.
 */
public final class BlinkLight {

    private static Object[] polys;
    private static short[][] base;
    private static short[][] delta;
    private static byte[] kind; // 3,4 -- greyscale (LightedPolygon), 13,14 -- colored
    private static int count;
    private static int frame;
    private static int lastI = -1;

    public static int period = 30;
    public static int minLevel = 40;
    public static int style = 2;

    private static int rnd = 12345;
    private static final short[] SIN = new short[64];

    static {
        for (int i = 0; i < 64; i++) {
            SIN[i] = (short) (127.0 * Math.sin(i * 6.283185307179586 / 64.0));
        }
    }

    private BlinkLight() {}

    public static void clear() {
        polys = null; base = null; delta = null; kind = null;
        count = 0; frame = 0; lastI = -1;
    }

    public static void alloc(int n) {
        polys = new Object[n]; base = new short[n][];
        delta = new short[n][]; kind = new byte[n]; count = 0;
    }

    public static void set(Object pol, byte k, short[] b, short[] d) {
        polys[count] = pol; base[count] = b;
        delta[count] = d; kind[count] = k; count++;
    }

    public static int intensity() {
        int p = period < 1 ? 1 : period;
        int span = 255 - minLevel;
        int I;
        if (style == 0) {
            I = (((frame / p) & 1) == 0) ? 255 : minLevel;
        } else {
            int t = frame % p;
            int s = ((SIN[(t << 6) / p & 63]) + 128) & 255;
            I = minLevel + (s * span >> 8);
            if (style == 2) { // random dips, like a bad contact
                rnd = rnd * 1103515245 + 12345;
                if ((rnd & 31) == 0) I = minLevel;
            }
        }
        return I;
    }

    /** Called once per frame before the scene is rendered. */
    public static void tick() {
        if (polys == null || count == 0) return;
        frame++;
        int I = intensity();
        if (I == lastI) return;
        lastI = I;
        for (int i = 0; i < count; i++) {
            short[] b = base[i], d = delta[i];
            int k = kind[i];
            if (k == 3) {
                LightedPolygon3V p = (LightedPolygon3V) polys[i];
                p.la = b[0] + (d[0] * I >> 8);
                p.lb = b[1] + (d[1] * I >> 8);
                p.lc = b[2] + (d[2] * I >> 8);
            } else if (k == 4) {
                LightedPolygon4V p = (LightedPolygon4V) polys[i];
                p.la = b[0] + (d[0] * I >> 8);
                p.lb = b[1] + (d[1] * I >> 8);
                p.lc = b[2] + (d[2] * I >> 8);
                p.ld = b[3] + (d[3] * I >> 8);
            } else if (k == 13) {
                ColorLightedPolygon3V p = (ColorLightedPolygon3V) polys[i];
                p.ar = b[0] + (d[0] * I >> 8); p.ag = b[1] + (d[1] * I >> 8); p.ab = b[2] + (d[2] * I >> 8);
                p.br = b[3] + (d[3] * I >> 8); p.bg = b[4] + (d[4] * I >> 8); p.bb = b[5] + (d[5] * I >> 8);
                p.cr = b[6] + (d[6] * I >> 8); p.cg = b[7] + (d[7] * I >> 8); p.cb = b[8] + (d[8] * I >> 8);
            } else if (k == 14) {
                ColorLightedPolygon4V p = (ColorLightedPolygon4V) polys[i];
                p.ar = b[0] + (d[0] * I >> 8); p.ag = b[1] + (d[1] * I >> 8); p.ab = b[2] + (d[2] * I >> 8);
                p.br = b[3] + (d[3] * I >> 8); p.bg = b[4] + (d[4] * I >> 8); p.bb = b[5] + (d[5] * I >> 8);
                p.cr = b[6] + (d[6] * I >> 8); p.cg = b[7] + (d[7] * I >> 8); p.cb = b[8] + (d[8] * I >> 8);
                p.dr = b[9] + (d[9] * I >> 8); p.dg = b[10] + (d[10] * I >> 8); p.db = b[11] + (d[11] * I >> 8);
            }
        }
    }
}
