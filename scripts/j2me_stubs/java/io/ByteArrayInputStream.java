package java.io;
public class ByteArrayInputStream extends InputStream {
    public ByteArrayInputStream(byte[] buf) {}
    public ByteArrayInputStream(byte[] buf, int offset, int length) {}
    public int read() { return 0; }
    public int read(byte[] b, int off, int len) { return 0; }
    public long skip(long n) { return 0; }
    public int available() { return 0; }
    public boolean markSupported() { return true; }
    public void mark(int readAheadLimit) {}
    public void reset() {}
    public void close() {}
}
