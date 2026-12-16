package javax.microedition.m3g;
public class CompositingMode extends Object3D {
    public static final int ALPHA = 32, ALPHA_ADD = 33, MODULATE = 34, MODULATE_X2 = 35, REPLACE = 36, DECAL = 48;
    public void setBlending(int blending) {}
    public int getBlending() { return 0; }
    public void setAlphaTest(float threshold) {}
    public void setAlphaWriteEnable(boolean enable) {}
    public void setDepthWriteEnable(boolean enable) {}
    public void setDepthTestEnable(boolean enable) {}
    public void setColorWriteEnable(boolean enable) {}
    public void setBlending(int func, int src, int dst) {}
}
