package javax.microedition.lcdui.game;
import javax.microedition.lcdui.Graphics;
import javax.microedition.lcdui.Image;
public class Sprite {
    public static final int TRANS_NONE = 0, TRANS_MIRROR_ROT180 = 1, TRANS_MIRROR = 2, TRANS_ROT180 = 3;
    public static final int TRANS_MIRROR_ROT270 = 4, TRANS_ROT90 = 5, TRANS_ROT270 = 6, TRANS_MIRROR_ROT90 = 7;
    public Sprite(Image image) {}
    public Sprite(Image image, int frameWidth, int frameHeight) {}
    public void defineReferencePixel(int x, int y) {}
    public void setRefPixelPosition(int x, int y) {}
    public int getRefPixelX() { return 0; }
    public int getRefPixelY() { return 0; }
    public void setPosition(int x, int y) {}
    public void move(int dx, int dy) {}
    public int getX() { return 0; }
    public int getY() { return 0; }
    public void setTransform(int transform) {}
    public void setFrame(int sequenceIndex) {}
    public void nextFrame() {}
    public void prevFrame() {}
    public void setFrameSequence(int[] sequence) {}
    public int getFrame() { return 0; }
    public int getFrameSequenceLength() { return 0; }
    public void defineCollisionRectangle(int x, int y, int width, int height) {}
    public boolean collidesWith(Sprite s, boolean pixelLevel) { return false; }
    public boolean collidesWith(Image image, int x, int y, boolean pixelLevel) { return false; }
    public void paint(Graphics g) {}
    public int getWidth() { return 0; }
    public int getHeight() { return 0; }
    public boolean isVisible() { return false; }
    public void setVisible(boolean visible) {}
    public Image getImage() { return null; }
    public void setImage(Image img, int frameWidth, int frameHeight) {}
}
