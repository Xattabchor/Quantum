package javax.microedition.m3g;
public class Graphics3D {
    public static final int ANTIALIAS = 2, DEPTH_BUFFER = 4, DITHER = 16, RENDER_OVERLAY = 128;
    public static Graphics3D getInstance() { return new Graphics3D(); }
    public void bindTarget(Object target) {}
    public void bindTarget(Object target, boolean depthBuffer, boolean stencilBuffer) {}
    public void releaseTarget() {}
    public Object getTarget() { return null; }
    public void setViewport(int x, int y, int width, int height) {}
    public void setDepthRange(float near, float far) {}
    public void setCamera(Camera camera) {}
    public void setCamera(Camera camera, Transform transform) {}
    public void setLight(int index, Light light) {}
    public void clear(Background background) {}
    public void render(Node node) {}
    public void render(VertexBuffer vb, IndexBuffer ib, Appearance appearance, Transform transform) {}
    public void render(Node node, Transform transform) {}
    public void render(World world) {}
    public void render(World world, Transform transform) {}
    public int getTargetWidth() { return 0; }
    public int getTargetHeight() { return 0; }
    public void setProperties(int flags) {}
    public void addLight(Light light, Transform transform) {}
}
