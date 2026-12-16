package java.lang;
public final class StringBuilder implements CharSequence {
    public StringBuilder() {}
    public StringBuilder(int capacity) {}
    public StringBuilder(String str) {}
    public StringBuilder(CharSequence seq) {}
    public int length() { return 0; }
    public int capacity() { return 0; }
    public StringBuilder append(Object obj) { return this; }
    public StringBuilder append(String str) { return this; }
    public StringBuilder append(CharSequence s) { return this; }
    public StringBuilder append(char[] str) { return this; }
    public StringBuilder append(char[] str, int offset, int len) { return this; }
    public StringBuilder append(boolean b) { return this; }
    public StringBuilder append(char c) { return this; }
    public StringBuilder append(int i) { return this; }
    public StringBuilder append(long lng) { return this; }
    public StringBuilder append(float f) { return this; }
    public StringBuilder append(double d) { return this; }
    public StringBuilder append(CharSequence s, int start, int end) { return this; }
    public StringBuilder delete(int start, int end) { return this; }
    public StringBuilder deleteCharAt(int index) { return this; }
    public StringBuilder replace(int start, int end, String str) { return this; }
    public String substring(int start) { return null; }
    public String substring(int start, int end) { return null; }
    public CharSequence subSequence(int start, int end) { return null; }
    public StringBuilder insert(int index, char[] str, int offset, int len) { return this; }
    public StringBuilder insert(int offset, Object obj) { return this; }
    public StringBuilder insert(int offset, String str) { return this; }
    public StringBuilder insert(int offset, char[] str) { return this; }
    public StringBuilder insert(int offset, boolean b) { return this; }
    public StringBuilder insert(int offset, char c) { return this; }
    public StringBuilder insert(int offset, int i) { return this; }
    public StringBuilder insert(int offset, long l) { return this; }
    public StringBuilder insert(int offset, float f) { return this; }
    public StringBuilder insert(int offset, double d) { return this; }
    public StringBuilder reverse() { return this; }
    public char charAt(int index) { return 0; }
    public void setCharAt(int index, char ch) {}
    public void setLength(int newLength) {}
    public String toString() { return null; }
}
