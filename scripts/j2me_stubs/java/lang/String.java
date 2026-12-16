package java.lang;
public final class String implements Comparable<String>, CharSequence {
    public String() {}
    public String(String original) {}
    public String(char[] value) {}
    public String(char[] value, int offset, int count) {}
    public String(byte[] bytes) {}
    public String(byte[] bytes, int offset, int length) {}
    public String(StringBuffer buffer) {}
    public String(StringBuilder builder) {}
    public int length() { return 0; }
    public char charAt(int index) { return 0; }
    public int codePointAt(int index) { return 0; }
    public CharSequence subSequence(int beginIndex, int endIndex) { return null; }
    public String substring(int beginIndex) { return null; }
    public String substring(int beginIndex, int endIndex) { return null; }
    public String concat(String str) { return null; }
    public String replace(char oldChar, char newChar) { return null; }
    public String replace(CharSequence target, CharSequence replacement) { return null; }
    public boolean matches(String regex) { return false; }
    public boolean contains(CharSequence s) { return false; }
    public boolean startsWith(String prefix) { return false; }
    public boolean startsWith(String prefix, int toffset) { return false; }
    public boolean endsWith(String suffix) { return false; }
    public int indexOf(int ch) { return 0; }
    public int indexOf(int ch, int fromIndex) { return 0; }
    public int indexOf(String str) { return 0; }
    public int indexOf(String str, int fromIndex) { return 0; }
    public int lastIndexOf(int ch) { return 0; }
    public int lastIndexOf(int ch, int fromIndex) { return 0; }
    public int lastIndexOf(String str) { return 0; }
    public int lastIndexOf(String str, int fromIndex) { return 0; }
    public String toLowerCase() { return null; }
    public String toUpperCase() { return null; }
    public String trim() { return null; }
    public char[] toCharArray() { return null; }
    public byte[] getBytes() { return null; }
    public byte[] getBytes(String charsetName) throws java.io.UnsupportedEncodingException { return null; }
    public boolean equals(Object anObject) { return false; }
    public boolean equalsIgnoreCase(String anotherString) { return false; }
    public int compareTo(String anotherString) { return 0; }
    public int compareToIgnoreCase(String str) { return 0; }
    public boolean contentEquals(CharSequence cs) { return false; }
    public String toString() { return null; }
    public int hashCode() { return 0; }
    public boolean isEmpty() { return false; }
    public String[] split(String regex) { return null; }
    public String[] split(String regex, int limit) { return null; }
    public String intern() { return null; }
    public static String valueOf(Object obj) { return null; }
    public static String valueOf(char[] data) { return null; }
    public static String valueOf(char[] data, int offset, int count) { return null; }
    public static String valueOf(boolean b) { return null; }
    public static String valueOf(char c) { return null; }
    public static String valueOf(int i) { return null; }
    public static String valueOf(long l) { return null; }
    public static String valueOf(float f) { return null; }
    public static String valueOf(double d) { return null; }
    public static String format(String format, Object... args) { return null; }
    public static String copyValueOf(char[] data) { return null; }
    public static String copyValueOf(char[] data, int offset, int count) { return null; }
    public static String join(CharSequence delimiter, CharSequence... elements) { return null; }
    public boolean regionMatches(boolean ignoreCase, int toffset, String other, int ooffset, int len) { return false; }
    public boolean regionMatches(int toffset, String other, int ooffset, int len) { return false; }
}
