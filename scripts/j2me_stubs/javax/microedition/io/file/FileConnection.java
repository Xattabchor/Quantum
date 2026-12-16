package javax.microedition.io.file;
import javax.microedition.io.StreamConnection;
public interface FileConnection extends StreamConnection {
    boolean isDirectory();
    boolean exists();
    void create() throws java.io.IOException;
    void delete() throws java.io.IOException;
    boolean mkdir() throws java.io.IOException;
    long fileSize() throws java.io.IOException;
    long directorySize(boolean includeSubDirs) throws java.io.IOException;
    java.util.Enumeration list() throws java.io.IOException;
    String getName();
    String getPath();
    String getURL();
    void setFileConnection(String fileName) throws java.io.IOException;
    void truncate(long byteOffset) throws java.io.IOException;
    boolean canRead();
    boolean canWrite();
    boolean isHidden();
    void rename(String newName) throws java.io.IOException;
}
