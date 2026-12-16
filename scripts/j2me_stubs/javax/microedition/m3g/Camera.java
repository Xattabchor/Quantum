package javax.microedition.m3g;
public class Camera extends Node {
    public static final int GENERIC = 48, PARALLEL = 49, PERSPECTIVE = 50;
    public void setPerspective(float fovy, float aspect, float near, float far) {}
    public void setParallel(float height, float aspect, float near, float far) {}
    public int getMode() { return 0; }
    public void getProjection(float[] transform) {}
}
