package javax.microedition.lcdui;
public class Image {
    private Image() {}
    public static Image createImage(String name) throws java.io.IOException { return null; }
    public static Image createImage(byte[] data, int offset, int length) { return null; }
    public static Image createImage(int width, int height) { return null; }
    public static Image createImage(Image source) { return null; }
    public static Image createImage(java.io.InputStream is) throws java.io.IOException { return null; }
    public static Image createImage(Image image, int x, int y, int width, int height, int transform) { return null; }
    public static Image createRGBImage(int[] rgb, int width, int height, boolean processAlpha) { return null; }
    public int getWidth() { return 0; }
    public int getHeight() { return 0; }
    public void getRGB(int[] rgbData, int offset, int scanlength, int x, int y, int width, int height) {}
    public boolean isMutable() { return false; }
    public Graphics getGraphics() { return null; }
}
