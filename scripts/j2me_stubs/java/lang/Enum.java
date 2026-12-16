package java.lang;
public abstract class Enum<E extends Enum<E>> implements Comparable<E> {
    protected Enum(String name, int ordinal) {}
    public final String name() { return null; }
    public final int ordinal() { return 0; }
    public final String toString() { return null; }
    public final boolean equals(Object other) { return false; }
    public final int hashCode() { return 0; }
    protected final Object clone() throws CloneNotSupportedException { return null; }
    public final int compareTo(E o) { return 0; }
    public final Class<E> getDeclaringClass() { return null; }
    public static <T extends Enum<T>> T valueOf(Class<T> enumType, String name) { return null; }
}
