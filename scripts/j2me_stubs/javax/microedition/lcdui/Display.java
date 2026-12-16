package javax.microedition.lcdui;
import javax.microedition.midlet.MIDlet;
public class Display {
    public static Display getDisplay(MIDlet m) { return new Display(); }
    public void setCurrent(Displayable nextDisplayable) {}
    public Displayable getCurrent() { return null; }
    public boolean callSerially(Runnable r) { return false; }
    public boolean isColor() { return false; }
    public int numColors() { return 0; }
    public boolean vibrate(int duration) { return false; }
    public boolean flashBacklight(int duration) { return false; }
    public int getBestImageWidth(int imageType) { return 0; }
    public int getBestImageHeight(int imageType) { return 0; }
}
