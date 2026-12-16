package code.AI.misc;

import code.Rendering.DirectX7;
import code.Rendering.Vertex;
import code.utils.QFPS;

public final class BloodDot {

    private static final int MAX = 8;
    private static final int LIFE = 28; // чуть быстрее исчезает чем splinter

    private static final int[] wx = new int[MAX];
    private static final int[] wy = new int[MAX];
    private static final int[] wz = new int[MAX];
    private static final int[] sx = new int[MAX];
    private static final int[] sy = new int[MAX];
    private static final int[] frame = new int[MAX];
    private static final boolean[] visible = new boolean[MAX];

    static {
        for (int i = 0; i < MAX; i++) frame[i] = Integer.MAX_VALUE;
    }

    private BloodDot() {}

    public static void spawn(int x, int y, int z) {
        int idx = 0;
        int oldest = frame[0];
        for (int i = 1; i < MAX; i++) {
            if (frame[i] >= LIFE) { idx = i; break; }
            if (frame[i] > oldest) { oldest = frame[i]; idx = i; }
        }
        wx[idx] = x; wy[idx] = y; wz[idx] = z;
        frame[idx] = 0;
        visible[idx] = false;
    }

    public static void updateAndProject(DirectX7 g3d) {
        int ft = QFPS.frameTime / 5;
        for (int i = 0; i < MAX; i++) {
            if (frame[i] >= LIFE) { visible[i] = false; continue; }
            frame[i] += ft;
            if (frame[i] >= LIFE) { visible[i] = false; continue; }
            Vertex v = new Vertex(wx[i], wy[i], wz[i]);
            v.transform(g3d.getInvCamera());
            v.project(g3d);
            if (v.rz >= 0 || v.sx < -4 || v.sx >= g3d.width + 4 || v.sy < -4 || v.sy >= g3d.height + 4) {
                visible[i] = false;
            } else {
                sx[i] = v.sx; sy[i] = v.sy;
                visible[i] = true;
            }
        }
    }

    public static void drawAll(DirectX7 g3d) {
        updateAndProject(g3d);
        int[] scr = g3d.getDisplay();
        int w = g3d.width;
        int h = g3d.height;
        int col = 0xFFFF0000; // красный
        int col2 = 0xFFCC0000; // окантовка темнее для заметности
        for (int i = 0; i < MAX; i++) {
            if (!visible[i] || frame[i] >= LIFE) continue;
            int cx = sx[i];
            int cy = sy[i];
            // 5x5 крестик дешевле заливки: центр 3x3 ярко-красный, углы темнее
            for (int dy = -2; dy <= 2; dy++) {
                int y = cy + dy;
                if (y < 0 || y >= h) continue;
                int base = y * w;
                for (int dx = -2; dx <= 2; dx++) {
                    int x = cx + dx;
                    if (x < 0 || x >= w) continue;
                    if (dx == -2 || dx == 2 || dy == -2 || dy == 2) {
                        if (Math.abs(dx) == 2 && Math.abs(dy) == 2) continue;
                        scr[base + x] = col2;
                    } else {
                        scr[base + x] = col;
                    }
                }
            }
        }
    }
}
