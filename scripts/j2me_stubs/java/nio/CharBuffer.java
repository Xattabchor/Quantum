package java.nio;
public abstract class CharBuffer {
    public abstract char get();
    public abstract char get(int index);
    public abstract CharBuffer put(char c);
    public abstract CharBuffer put(int index, char c);
    public abstract int length();
    public abstract CharSequence subSequence(int start, int end);
    public String toString() { return null; }
}
