package javax.microedition.lcdui;
public abstract class Item {
    public static final int LAYOUT_DEFAULT = 0;
    public static final int LAYOUT_LEFT = 1;
    public static final int LAYOUT_RIGHT = 2;
    public static final int LAYOUT_CENTER = 3;
    public static final int LAYOUT_TOP = 0x10;
    public static final int LAYOUT_BOTTOM = 0x20;
    public static final int LAYOUT_VCENTER = 0x40;
    public static final int LAYOUT_NEWLINE_BEFORE = 0x80;
    public static final int LAYOUT_NEWLINE_AFTER = 0x100;
    public static final int LAYOUT_SHRINK = 0x200;
    public static final int LAYOUT_EXPAND = 0x400;
    public static final int LAYOUT_VSHRINK = 0x800;
    public static final int LAYOUT_VEXPAND = 0x1000;
    public static final int LAYOUT_2 = 0x2000;
    public static final int PLAIN = 0;
    public static final int HYPERLINK = 1;
    public static final int BUTTON = 2;
    public String getLabel() { return null; }
    public void setLabel(String label) {}
    public int getLayout() { return 0; }
    public void setLayout(int layout) {}
    public int getPreferredWidth() { return 0; }
    public int getPreferredHeight() { return 0; }
    public void setPreferredSize(int width, int height) {}
    public void notifyChanged() {}
    public Command[] getCommands() { return null; }
    public void addCommand(Command cmd) {}
    public void removeCommand(Command cmd) {}
    public void setDefaultCommand(Command cmd) {}
    public void setItemCommandListener(ItemCommandListener l) {}
}
