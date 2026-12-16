package java.lang;
public final class Boolean implements Comparable<Boolean> {
    public static final Boolean TRUE = new Boolean(true), FALSE = new Boolean(false);
    public Boolean(boolean value) {}
    public Boolean(String s) {}
    public boolean booleanValue() { return false; }
    public String toString() { return null; }
    public int hashCode() { return 0; }
    public boolean equals(Object obj) { return false; }
    public int compareTo(Boolean b) { return 0; }
    public static Boolean valueOf(boolean b) { return null; }
    public static Boolean valueOf(String s) { return null; }
    public static boolean parseBoolean(String s) { return false; }
    public static String toString(boolean b) { return null; }
}
