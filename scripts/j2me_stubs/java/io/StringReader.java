package java.io;
public class StringReader extends Reader {
    public StringReader(String s) {}
    public int read(char[] cbuf, int off, int len) throws IOException { return 0; }
    public long skip(long n) throws IOException { return 0; }
    public boolean ready() throws IOException { return false; }
    public boolean markSupported() { return true; }
    public void mark(int readAheadLimit) throws IOException {}
    public void reset() throws IOException {}
    public void close() throws IOException {}
}
