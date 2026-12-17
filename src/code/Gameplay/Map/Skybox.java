package code.Gameplay.Map;

import code.AI.Player;
import code.Math.MathUtils;
import code.Math.Matrix;
import code.Rendering.DirectX7;
import code.Rendering.Meshes.M3GParser;
import code.Rendering.Meshes.Mesh;
import code.Rendering.MultyTexture;
import code.Rendering.Texture;
import javax.microedition.lcdui.Graphics;
import javax.microedition.m3g.Appearance;

public class Skybox {
    private Matrix matrix;
    public MultyTexture texture;
    private Texture sky360;
    public Texture skyLighting;
    private int color;
    private byte mode = 0;
    private Mesh mesh;
    private int frame;
    private float x;
    private float y;
    public int x1;
    public int y1;
    public int x2;
    public int y2;
    private boolean resetViewport;
    public boolean skyboxAlways = false;
    public boolean draw = true;
    public boolean m3gRender = false;
    public boolean lighting = false;
    public long lastLighting = -1L;
    private M3GParser parser;
    private Appearance skyAppearance;

    // для совместимости с текущим GameScreen (ставит rotateX/Y)
    public float rotateX, rotateY;

    public Skybox() {
    }

    public Skybox(String modelPath, String texturePath, boolean m3gRender2, int xx, int yy) {
        this.matrix = new Matrix();
        this.frame = 0;
        this.resetViewport = false;
        if (!m3gRender2) {
            this.texture = new MultyTexture(texturePath, false);
        }
        this.mesh = Room.loadMeshes(modelPath, 7.0f, 7.0f, 7.0f, this.texture)[0];
        this.mode = 0;
        this.skyboxAlways = false;
        this.m3gRender = m3gRender2;
        if (this.m3gRender) {
            this.parser = new M3GParser(xx, yy);
            this.skyAppearance = M3GParser.appearanceGenerator(texturePath);
        }
    }

    // совместимость: старый Quantum звал Skybox(model,texture) без m3g флага
    public Skybox(String modelPath, String texturePath) {
        this(modelPath, texturePath, false, 0, 0);
    }

    public Skybox(int colors) {
        this.frame = 0;
        this.resetViewport = false;
        this.color = colors;
        this.mode = 1;
        this.skyboxAlways = false;
    }

    public Skybox(Texture colors, float xx, float yy) {
        this.frame = 0;
        this.resetViewport = false;
        this.sky360 = colors;
        this.x = xx;
        this.y = yy;
        this.mode = (byte)2;
        this.skyboxAlways = false;
    }

    public Skybox(Texture colors, int lowestDegree, float horizonScale) {
        this.frame = 0;
        this.resetViewport = false;
        this.sky360 = colors;
        this.y = lowestDegree;
        this.x = horizonScale;
        this.mode = (byte)3;
        this.skyboxAlways = false;
    }

    // совместимость с Quantum 214a3fc SKYBOX_2D (7 параметров) -> мапим на оригинальный x,y
    public Skybox(Texture colors, float repeatX, float repeatY, int lowestDegree, float horizonScale, float horizonOffset, int col, int groundCol) {
        this(colors, repeatX, repeatY);
        // horizon/ground игнорируются в оригинальной логике, но сохраняем для возможного расширения
        // x=repeatX, y=repeatY уже установлены
    }

    public void destroy() {
        this.matrix = null;
        this.texture = null;
        if (this.mesh != null) {
            this.mesh.destroy();
        }
        this.mesh = null;
        this.sky360 = null;
    }

    public void resetViewport() {
        this.resetViewport = true;
        this.draw = false;
    }

    public void addViewport(int ax1, int ay1, int ax2, int ay2) {
        if (this.resetViewport) {
            this.resetViewport = false;
            this.x1 = ax1;
            this.y1 = ay1;
            this.x2 = ax2;
            this.y2 = ay2;
        } else {
            if (ax1 < this.x1) this.x1 = ax1;
            if (ay1 < this.y1) this.y1 = ay1;
            if (ax2 > this.x2) this.x2 = ax2;
            if (ay2 > this.y2) this.y2 = ay2;
        }
    }

    public final void render(Graphics g, DirectX7 g3d) {
        if (this.skyboxAlways) {
            this.x1 = 0;
            this.y1 = 0;
            this.x2 = g3d.width;
            this.y2 = g3d.height;
        }
        if (this.lighting) {
            if (this.skyLighting == null) {
                g3d.clearDisplay(0xE5E5E5);
            } else if (this.mode == 3) {
                this.renderGradient(g3d, this.skyLighting, this.x, this.y);
            } else {
                this.renderGradient(g3d, this.skyLighting, 1.0f, -91.0f);
            }
            if (this.lighting) {
                this.drawLighting(g3d);
            }
            this.lighting = false;
        } else if (this.mode == 0 && this.m3gRender) {
            this.renderM3G(g, g3d);
        } else if (this.mode == 0) {
            this.matrix.setIdentity();
            // g3d.camera is instance field in Quantum, not static
            Matrix cam = g3d.getCamera();
            if (cam == null) cam = g3d.camera;
            this.matrix.setPosition(cam.m03, cam.m13, cam.m23);
            Matrix fm = g3d.computeFinalMatrix(this.matrix);
            if (this.mesh != null && this.mesh.getTexture() != null) this.mesh.getTexture().updateAnimation();
            g3d.transformAndProjectVertices(this.mesh, fm);
            g3d.addMesh(this.mesh, this.x1, this.y1, this.x2, this.y2);
        } else if (this.mode == 1) {
            g3d.clearDisplay(this.color);
        } else if (this.mode == 2) {
            if (this.x2 - this.x1 == 0 || this.y2 - this.y1 == 0) return;
            this.render2DSkybox(g3d);
        } else if (this.mode == 3) {
            this.renderGradient(g3d, this.sky360, this.x, this.y);
        }
    }

    void renderGradient(DirectX7 g3d, Texture texs, float yScale, float horizonLine) {
        int col;
        int gradientBegin;
        if (this.x2 - this.x1 == 0 || this.y2 - this.y1 == 0) return;
        // в оригинале Player.rotateX static, в Quantum ставим через skybox.rotateX
        float prx = this.rotateX;
        // fallback к g3d.camera pitch если rotateX 0? но оставляем как в классе
        int horizonY = (int)((float)(g3d.height / 2) + prx * (float)g3d.height / (float)g3d.fovY);
        horizonY = (horizonY - g3d.centreY) * g3d.distY / (11 + g3d.distY) + g3d.centreY;
        int ySize = (int)(90.0f * yScale * (float)g3d.height / (float)g3d.fovY);
        int rx1 = this.y1 * g3d.width;
        // int yy2 = this.y2; // unused
        if (horizonLine != -91.0f) {
            int horCrop = (int)((float)(g3d.height / 2) - horizonLine * (float)g3d.height / (float)g3d.fovY + prx * (float)g3d.height / (float)g3d.fovY);
            horCrop = (horCrop - g3d.centreY) * g3d.distY / (11 + g3d.distY) + g3d.centreY;
            if (this.y2 > horCrop) this.y2 = horCrop;
        }
        int rx2 = this.y2 * g3d.width;
        int[] rgb = g3d.display;
        int[] tex = texs.rImg.img;
        int step = ySize / texs.rImg.h;
        if (step == 0) step = 1;
        if ((gradientBegin = horizonY - ySize) >= g3d.height) return;
        if (gradientBegin > 0 && gradientBegin < this.y2) {
            int rx3 = gradientBegin * g3d.width;
            col = ((tex[0] & 0xFF00FF) * 255 & 0xFF00FF00 | (tex[0] & 0xFF00) * 255 & 0xFF0000) >>> 8;
            while (rx3 - rx1 > 6) {
                int n = col;
                rgb[rx1 + 5] = n; rgb[rx1 + 4] = n; rgb[rx1 + 3] = n; rgb[rx1 + 2] = n; rgb[rx1 + 1] = n; rgb[rx1] = n;
                rx1 += 6;
            }
            while (rx1 < rx3) { rgb[rx1] = col; ++rx1; }
        }
        if ((gradientBegin = horizonY + ySize) > 0 && gradientBegin < this.y2) {
            rx2 = gradientBegin * g3d.width;
        }
        while (rx1 < rx2) {
            int yy = rx1 / g3d.width;
            int mix2 = yy - horizonY;
            if (mix2 < 0) mix2 = -mix2;
            int yp = texs.rImg.h - mix2 / step;
            int yp2 = yp - 1;
            if (yp >= texs.rImg.h) yp = texs.rImg.h - 1;
            if (yp2 >= texs.rImg.h) yp2 = yp;
            if (yp < 0) yp = 0;
            if (yp2 < 0) yp2 = 0;
            mix2 = mix2 % step * 255 / step;
            int mix = 255 - mix2;
            col = ((tex[yp] & 0xFF00FF) * mix + (tex[yp2] & 0xFF00FF) * mix2 & 0xFF00FF00 | (tex[yp] & 0xFF00) * mix + (tex[yp2] & 0xFF00) * mix2 & 0xFF0000) >>> 8;
            int rx3 = rx1 + g3d.width;
            // unrolled 6
            while (rx3 - rx1 >= 6) {
                rgb[rx1] = col; rgb[rx1 + 1] = col; rgb[rx1 + 2] = col; rgb[rx1 + 3] = col; rgb[rx1 + 4] = col; rgb[rx1 + 5] = col;
                rx1 += 6;
            }
            while (rx1 < rx3) { rgb[rx1] = col; ++rx1; }
        }
        if (gradientBegin > 0 && gradientBegin < this.y2) {
            rx2 = this.y2 * g3d.width;
            col = ((tex[0] & 0xFF00FF) * 255 & 0xFF00FF00 | (tex[0] & 0xFF00) * 255 & 0xFF0000) >>> 8;
            while (rx2 - rx1 >= 6) {
                int n = col;
                rgb[rx1 + 5] = n; rgb[rx1 + 4] = n; rgb[rx1 + 3] = n; rgb[rx1 + 2] = n; rgb[rx1 + 1] = n; rgb[rx1] = n;
                rx1 += 6;
            }
            while (rx1 < rx2) { rgb[rx1] = col; ++rx1; }
        }
    }

    void render2DSkybox(DirectX7 g3d) {
        Matrix cam = g3d.getCamera();
        if (cam == null) cam = g3d.camera;
        int direction = cam.getRotZHQ();
        int sizex = g3d.fovX * 1024 / 180;
        int sizey = g3d.fovY * 1024 / 180;
        int beginx = (int)((float)((direction - sizex / 2) * this.sky360.rImg.w) * this.x / 2048.0f);
        int endx = (int)((float)((direction + sizex / 2) * this.sky360.rImg.w) * this.x / 2048.0f);
        int directiony = Math.min(Math.max(2048 - (1024 - cam.m12 * 1024 / 16384), sizey / 2), 2048 - sizey / 2);
        int beginy = (int)((float)((directiony - sizey / 2) * this.sky360.rImg.h / 2048));
        int endy = (int)((float)((directiony + sizey / 2) * this.sky360.rImg.h) * this.y / 2048.0f);
        int fp = 12;
        int sx = beginx << 12;
        int sy = beginy << 12;
        int width = g3d.width;
        int height = g3d.height;
        int xstep = ((endx << 12) - sx) / width;
        int ystep = ((endy << 12) - sy) / height;
        this.render2D(g3d, sx, sy, xstep, ystep);
    }

    void renderM3G(Graphics g, DirectX7 g3d) {
        g3d.clearDisplay(0);
        g3d.flushAlpha = true;
        this.matrix.setIdentity();
        Matrix cam = g3d.getCamera();
        if (cam == null) cam = g3d.camera;
        this.matrix.setPosition(cam.m03, cam.m13, cam.m23);
        Matrix fm = g3d.computeFinalMatrix(this.matrix);
        g3d.transformAndProjectVertices(this.mesh, fm);
        this.parser.meshRender(this.mesh, this.x1, this.y1, this.x2, this.y2, this.skyAppearance, g3d, g);
    }

    void render2D(DirectX7 g3d, int sx, int sy, int xstep, int ystep) {
        int texw = this.sky360.rImg.w;
        int texh = this.sky360.rImg.h;
        int texs = this.sky360.getPixels().length - 1;
        // int fp = 12;
        while (sy < 0) sy += texh << 12;
        sy += ystep * this.y1;
        while (sx < 0) sx += texw << 12;
        int sxx = sx;
        int width = g3d.width;
        int height = g3d.height;
        int[] rgb = g3d.display;
        int[] tex = this.sky360.rImg.img;
        for (int scry = this.y1; scry < this.y2; ++scry) {
            int rx1 = width * scry;
            int rx2 = width + rx1;
            sx = sxx - xstep;
            int ysa = (sy >>> 12) % texh * texw;
            if (this.x1 > 0) {
                rx1 += this.x1;
                sx += xstep * this.x1;
            }
            if (this.x2 < width) rx2 -= width - this.x2;
            while (rx2 - rx1 >= 4) {
                rgb[rx1] = tex[(((sx += xstep) >>> 12) % texw + ysa) % texs];
                rgb[rx1 + 1] = tex[(((sx += xstep) >>> 12) % texw + ysa) % texs];
                rgb[rx1 + 2] = tex[(((sx += xstep) >>> 12) % texw + ysa) % texs];
                rgb[rx1 + 3] = tex[(((sx += xstep) >>> 12) % texw + ysa) % texs];
                rx1 += 4;
            }
            while (rx1 < rx2) {
                rgb[rx1] = tex[(((sx += xstep) >>> 12) % texw + ysa) % texs];
                ++rx1;
            }
            sy += ystep;
        }
    }

    public Mesh getMesh() {
        return this.mesh;
    }

    public void drawLighting(DirectX7 g3d) {
        MathUtils.randomCall = 0;
        if (MathUtils.preudoRandom(this.lastLighting, 8) == 0) return;
        float prx = this.rotateX;
        int horizonY = (int)((float)(g3d.height / 2) + prx * (float)g3d.height / (float)g3d.fovY);
        horizonY = (horizonY - g3d.centreY) * g3d.distY / (11 + g3d.distY) + g3d.centreY;
        int ySize = 90 * g3d.height / g3d.fovY;
        int fat = 222 / g3d.fovY;
        if (fat < 1) fat = 1;
        int by = horizonY - ySize;
        int bx = MathUtils.preudoRandom(this.lastLighting, g3d.width);
        int deg20 = g3d.width * 20 / g3d.fovX;
        int mx = bx + (MathUtils.preudoRandom(this.lastLighting, 100) - 50) * deg20 / 100;
        int my = horizonY - ySize / 3 + MathUtils.preudoRandom(this.lastLighting, 100) * g3d.height * 10 / g3d.fovY / 100;
        g3d.drawLine(bx, by, mx, my, fat, 0xFFFFFF);
        if (MathUtils.preudoRandom(this.lastLighting, 4) == 0) {
            int rnd = (MathUtils.preudoRandom(this.lastLighting, 100) - 50) * deg20 / 25;
            g3d.drawLine(mx / 2 + bx / 2, my / 2 + by / 2, mx + rnd, horizonY, fat, 0xFFFFFF);
        }
        int sparksCount = 2 + MathUtils.preudoRandom(this.lastLighting, 3);
        int fat2 = fat - 1;
        if (fat2 < 1) fat2 = 1;
        for (int i = 0; i < sparksCount; ++i) {
            int rnd = (MathUtils.preudoRandom(this.lastLighting, 100) - 50) * deg20 / 50;
            if (MathUtils.preudoRandom(this.lastLighting, 4) == 0) {
                int rnd2 = (MathUtils.preudoRandom(this.lastLighting, 100) - 50) * deg20 / 150;
                g3d.drawLine(mx, my, mx + rnd / 2, horizonY / 2 + my / 2, fat2, 0xFDFDFD);
                g3d.drawLine(mx + rnd / 2, horizonY / 2 + my / 2, mx + rnd / 2 + rnd2 / 2, horizonY, fat2, 0xFDFDFD);
                g3d.drawLine(mx + rnd / 2, horizonY / 2 + my / 2, mx + rnd / 2 - rnd2 / 2, horizonY, fat2, 0xFDFDFD);
                continue;
            }
            g3d.drawLine(mx, my, mx + rnd, horizonY, fat2, 0xFDFDFD);
        }
    }
}
