package java.io;
import java.nio.CharBuffer;
public interface Readable {
    int read(CharBuffer cb) throws IOException;
}
