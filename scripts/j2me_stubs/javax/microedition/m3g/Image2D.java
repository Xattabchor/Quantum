package javax.microedition.m3g;
public class Image2D extends Object3D {
    public static final int ALPHA = 96, LUMINANCE = 97, LUMINANCE_ALPHA = 98, RGB = 99, RGBA = 100;
    public Image2D(int format, int width, int height) {}
    public Image2D(int format, int width, int height, byte[] imageData) {}
    public Image2D(int format, Image2D image) {}
    public Image2D(int format, javax.microedition.lcdui.Image image) {}
    public void set(int format, int width, int height, byte[] imageData) {}
    public void set(Image2D image) {}
    public int getWidth() { return 0; }
    public int getHeight() { return 0; }
    public int getFormat() { return 0; }
    public boolean isMutable() { return false; }
}
