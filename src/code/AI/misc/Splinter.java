package code.AI.misc;

import code.Rendering.DirectX7;
import code.Rendering.Meshes.Sprite;
import code.Rendering.Texture;
import code.utils.QFPS;

public class Splinter {

    public static Texture texture = null;
    private int frame = Integer.MAX_VALUE;
    public static Sprite sprite = new Sprite(5);

    public Splinter() {}

    public static void cache() {
        sprite.setTextures(new Texture[]{texture});
        sprite.setScale(5);
        sprite.mode = (byte) (texture.rImg.alphaMixing ? 3 : 0);
    }

    public final void set(int x, int y, int z) {
        sprite.getPosition().set(x, y, z);
        frame = 0;
    }

    public final void project(DirectX7 g3d) {
        // удешевлено: без float splinterscale и без mir, только int
        sprite.setScale(5 + frame / 2);
        sprite.setOffset(0, -sprite.getHeight() / 2 - frame * 4);
        sprite.project(g3d.getInvCamera(), g3d);
        sprite.isVisible(0, 0, g3d.width, g3d.height);
    }

    public final void render(DirectX7 g3d, int sz) {
        frame += QFPS.frameTime / 5;
        project(g3d);
        g3d.addRenderObject(sprite);
        sprite.sz += sz;
    }

    public final boolean isShatters() {
        return frame < 30;
    }
}
