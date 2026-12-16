package javax.microedition.lcdui;
public abstract class Screen extends Displayable {
    public String getTitle() { return null; }
    public void setTitle(String title) {}
    public Ticker getTicker() { return null; }
    public void setTicker(Ticker ticker) {}
}
