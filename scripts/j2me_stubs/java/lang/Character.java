package java.lang;
public final class Character implements Comparable<Character> {
    public static final int MIN_VALUE = 0, MAX_VALUE = 0xffff;
    public static final char MIN_HIGH_SURROGATE = 0xD800, MAX_HIGH_SURROGATE = 0xDBFF;
    public static final char MIN_LOW_SURROGATE = 0xDC00, MAX_LOW_SURROGATE = 0xDFFF;
    public Character(char value) {}
    public char charValue() { return 0; }
    public String toString() { return null; }
    public int hashCode() { return 0; }
    public boolean equals(Object obj) { return false; }
    public int compareTo(Character anotherCharacter) { return 0; }
    public static Character valueOf(char c) { return null; }
    public static boolean isDigit(char ch) { return false; }
    public static boolean isLetter(char ch) { return false; }
    public static boolean isLetterOrDigit(char ch) { return false; }
    public static boolean isLowerCase(char ch) { return false; }
    public static boolean isUpperCase(char ch) { return false; }
    public static boolean isWhitespace(char ch) { return false; }
    public static boolean isSpaceChar(char ch) { return false; }
    public static boolean isISOControl(char ch) { return false; }
    public static boolean isDefined(char ch) { return false; }
    public static int digit(char ch, int radix) { return 0; }
    public static char toLowerCase(char ch) { return 0; }
    public static char toUpperCase(char ch) { return 0; }
    public static int getNumericValue(char ch) { return 0; }
    public static int getType(char ch) { return 0; }
    public static char forDigit(int digit, int radix) { return 0; }
}
