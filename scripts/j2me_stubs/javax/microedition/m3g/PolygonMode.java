package javax.microedition.m3g;
public class PolygonMode extends Object3D {
    public static final int CULL_BACK = 160, CULL_FRONT = 161, CULL_NONE = 162;
    public static final int SHADE_FLAT = 164, SHADE_SMOOTH = 165;
    public static final int WINDING_CCW = 168, WINDING_CW = 169;
    public void setCulling(int culling) {}
    public void setShading(int shading) {}
    public void setWinding(int winding) {}
    public void setTwoSidedLightingEnable(boolean enable) {}
    public void setPerspectiveCorrectionEnable(boolean enable) {}
    public void setLocalCameraLightingEnable(boolean enable) {}
}
