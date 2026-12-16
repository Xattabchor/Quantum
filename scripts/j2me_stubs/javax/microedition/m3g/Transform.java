package javax.microedition.m3g;
public class Transform {
    public Transform() {}
    public Transform(Transform transform) {}
    public void set(Transform transform) {}
    public void set(float[] matrix) {}
    public void get(float[] matrix) {}
    public void setIdentity() {}
    public void invert() {}
    public void postMultiply(Transform post) {}
    public void preMultiply(Transform pre) {}
    public void rotate(float angle, float ax, float ay, float az) {}
    public void scale(float x, float y, float z) {}
    public void translate(float x, float y, float z) {}
}
