package javax.microedition.m3g;
public class Node extends Object3D {
    public void setTransform(Transform transform) {}
    public void getTransform(Transform transform) {}
    public void getTransformTo(Node target, Transform transform) {}
    public Node getParent() { return null; }
    public void align(Node reference) {}
    public void setScope(int scope) {}
    public int getScope() { return 0; }
    public void setAlphaFactor(float alphaFactor) {}
    public float getAlphaFactor() { return 1f; }
    public void setPickingEnable(boolean enable) {}
    public boolean isPickingEnabled() { return true; }
    public boolean preRender() { return true; }
    public void postRender() {}
}
