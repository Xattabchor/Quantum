package java.lang;
public abstract class ClassLoader {
    protected ClassLoader() {}
    public static ClassLoader getSystemClassLoader() { return null; }
    public Class<?> loadClass(String name) throws ClassNotFoundException { return null; }
    public java.io.InputStream getResourceAsStream(String name) { return null; }
}
