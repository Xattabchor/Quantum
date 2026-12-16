package javax.microedition.m3g;
public class Texture2D extends Object3D {
    public static final int FILTER_BASE_LEVEL = 208, FILTER_LINEAR = 209, FILTER_NEAREST = 210;
    public static final int FUNC_ADD = 224, FUNC_BLEND = 225, FUNC_DECAL = 226, FUNC_MODULATE = 227, FUNC_REPLACE = 228;
    public static final int WRAP_CLAMP = 224, WRAP_REPEAT = 225;
    public Texture2D(Image2D image) {}
    public void setFiltering(int levelFilter, int imageFilter) {}
    public void setWrapping(int axisS, int axisT) {}
    public void setBlendColor(int ARGB) {}
    public void setBlending(int srcFunc, int dstFunc) {}
    public void setBlending(int blending) {}
    public Image2D getImage() { return null; }
}
