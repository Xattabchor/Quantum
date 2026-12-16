package javax.microedition.lcdui;
public abstract class Displayable {
    public void addCommand(Command cmd) {}
    public void removeCommand(Command cmd) {}
    public void setCommandListener(CommandListener l) {}
    public boolean isShown() { return false; }
    public void setTitle(String title) {}
    public String getTitle() { return null; }
    public int getWidth() { return 0; }
    public int getHeight() { return 0; }
}
