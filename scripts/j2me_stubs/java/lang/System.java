package java.lang;
public final class System {
    public static final java.io.PrintStream out = new java.io.PrintStream();
    public static final java.io.PrintStream err = new java.io.PrintStream();
    public static final java.io.InputStream in = new java.io.ByteArrayInputStream(new byte[0]);
    public static long currentTimeMillis() { return 0; }
    public static long nanoTime() { return 0; }
    public static void arraycopy(Object src, int srcPos, Object dest, int destPos, int length) {}
    public static int identityHashCode(Object x) { return 0; }
    public static String getProperty(String key) { return null; }
    public static String getProperty(String key, String def) { return null; }
    public static String setProperty(String key, String value) { return null; }
    public static void exit(int status) {}
    public static void gc() {}
    public static void runFinalization() {}
    public static void loadLibrary(String libname) {}
    public static void load(String filename) {}
    public static java.util.Properties getProperties() { return null; }
    public static void setProperties(java.util.Properties props) {}
}
