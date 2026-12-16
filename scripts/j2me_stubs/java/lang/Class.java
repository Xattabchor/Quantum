package java.lang;
public final class Class<T> {
    public String getName() { return null; }
    public String getSimpleName() { return null; }
    public String toString() { return null; }
    public Object newInstance() throws InstantiationException, IllegalAccessException { return null; }
    public boolean isInstance(Object obj) { return false; }
    public boolean isAssignableFrom(Class<?> cls) { return false; }
    public ClassLoader getClassLoader() { return null; }
    public Class<? super T> getSuperclass() { return null; }
    public boolean isArray() { return false; }
    public boolean isInterface() { return false; }
    public boolean isPrimitive() { return false; }
    public T cast(Object obj) { return null; }
    public java.io.InputStream getResourceAsStream(String name) { return null; }
    public static Class<?> forName(String className) throws ClassNotFoundException { return null; }
}
