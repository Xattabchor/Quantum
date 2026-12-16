package java.lang;
public final class Float extends Number implements Comparable<Float> {
    public static final float MIN_VALUE = 1.4E-45f, MAX_VALUE = 3.4028235E38f;
    public static final float NaN = 0f/0f, POSITIVE_INFINITY = 1f/0f, NEGATIVE_INFINITY = -1f/0f;
    public static final int SIZE = 32;
    public Float(float value) {}
    public Float(double value) {}
    public Float(String s) throws NumberFormatException {}
    public int intValue() { return 0; }
    public long longValue() { return 0; }
    public float floatValue() { return 0; }
    public double doubleValue() { return 0; }
    public String toString() { return null; }
    public int hashCode() { return 0; }
    public boolean equals(Object obj) { return false; }
    public int compareTo(Float anotherFloat) { return 0; }
    public static Float valueOf(float f) { return null; }
    public static Float valueOf(String s) throws NumberFormatException { return null; }
    public static float parseFloat(String s) throws NumberFormatException { return 0; }
    public static String toString(float f) { return null; }
    public static int floatToIntBits(float f) { return 0; }
    public static float intBitsToFloat(int i) { return 0; }
    public static boolean isNaN(float v) { return false; }
    public static boolean isInfinite(float v) { return false; }
    public boolean isNaN() { return false; }
    public boolean isInfinite() { return false; }
    public static float valueOf(int i) { return 0; }
    public static int compare(float f1, float f2) { return 0; }
}
