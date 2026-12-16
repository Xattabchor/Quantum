package javax.microedition.media;
import java.io.InputStream;
public interface Player {
    int UNREALIZED = 100;
    int REALIZED = 200;
    int PREFETCHED = 300;
    int STARTED = 400;
    int CLOSED = 0;
    int UNSTARTED = 500;
    long TIME_UNKNOWN = -1L;
    void realize() throws Exception;
    void prefetch() throws Exception;
    void start() throws Exception;
    void stop() throws Exception;
    void close();
    long setMediaTime(long now) throws Exception;
    long getMediaTime();
    int getState();
    long getDuration();
    String getContentType();
    void setLoopCount(int count);
    int getLoopCount();
    void addPlayerListener(PlayerListener playerListener);
    void removePlayerListener(PlayerListener playerListener);
    void setVolume(int level);
    int getVolume();
    Object getControl(String controlType);
    Object[] getControls();
}
