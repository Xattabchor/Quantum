package code.AI.misc;

import code.Rendering.DirectX7;
import code.Rendering.Vertex;
import code.Rendering.Texture;
import code.utils.QFPS;

public class Splinter {

    public static Texture texture = null;
    private int wx, wy, wz;
    private int sx, sy;
    private int frame = Integer.MAX_VALUE;
    private boolean visible = false;

    public Splinter() {}

    public static void cache() {
        // точка не требует текстуры — заглушка для Main совместимости
    }

    public final void set(int x, int y, int z) {
        wx = x; wy = y; wz = z;
        frame = 0;
        visible = false;
    }

    public final void project(DirectX7 g3d) {
        if (frame >= 30) { visible = false; return; }
        Vertex v = new Vertex(wx, wy, wz);
        v.transformFE(g3d.getInvCamera());
        v.project(g3d);
        if (v.rz <= 0) { visible = false; return; }
        if (v.sx < 0 || v.sx >= g3d.width || v.sy < 0 || v.sy >= g3d.height) { visible = false; return; }
        sx = v.sx; sy = v.sy;
        visible = true;
    }

    public final void render(DirectX7 g3d, int sz) {
        frame += QFPS.frameTime / 5;
        project(g3d);
        // отрисовка отложена до GameScreen после g3d.render() — здесь только проекция
    }

    public final boolean isShatters() {
        return frame < 30;
    }

    // вызывается из GameScreen после g3d.render() до flush — рисует точку в display[]
    public final void drawDot(DirectX7 g3d) {
        if (!visible || frame >= 30) return;
        int[] scr = g3d.getDisplay();
        int w = g3d.width;
        int h = g3d.height;
        int cx = sx;
        int cy = sy;
        // оранжевая точка 4x4, дешевле спрайта с текстурой
        int col = 0xFFFF8C00; // darkorange
        for (int dy = -1; dy <= 2; dy++) {
            int y = cy + dy;
            if (y < 0 || y >= h) continue;
            int base = y * w;
            for (int dx = -1; dx <= 2; dx++) {
                int x = cx + dx;
                if (x < 0 || x >= w) continue;
                scr[base + x] = col;
            }
        }
    }
}
