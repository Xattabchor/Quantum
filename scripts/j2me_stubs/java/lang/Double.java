package java.lang;
public final class Double extends Number implements Comparable<Double> {
    public static final double MIN_VALUE = 4.9E-324, MAX_VALUE = 1.7976931348623157E308;
    public static final double NaN = 0d/0d, POSITIVE_INFINITY = 1d/0d, NEGATIVE_INFINITY = -1d/0d;
    public static final int SIZE = 64;
    public Double(double value) {}
    public Double(String s) throws NumberFormatException {}
    public int intValue() { return 0; }
    public long longValue() { return 0; }
    public float floatValue() { return 0; }
    public double doubleValue() { return 0; }
    public String toString() { return null; }
    public int hashCode() { return 0; }
    public boolean equals(Object obj) { return false; }
    public int compareTo(Double anotherDouble) { return 0; }
    public static Double valueOf(double d) { return null; }
    public static Double valueOf(String s) throws NumberFormatException { return null; }
    public static double parseDouble(String s) throws NumberFormatException { return 0; }
    public static String toString(double d) { return null; }
    public static long doubleToLongBits(double d) { return 0; }
    public static double longBitsToDouble(long l) { return 0; }
    public static boolean isNaN(double v) { return false; }
    public static boolean isInfinite(double v) { return false; }
    public boolean isNaN() { return false; }
    public boolean isInfinite() { return false; }
    public static int compare(double d1, double d2) { return 0; }
}
