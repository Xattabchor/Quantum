package java.lang;
public class ThreadGroup {
    public ThreadGroup(String name) {}
    public ThreadGroup(ThreadGroup parent, String name) {}
    public String getName() { return null; }
    public ThreadGroup getParent() { return null; }
    public int activeCount() { return 0; }
    public int enumerate(Thread[] list) { return 0; }
    public void interrupt() {}
    public String toString() { return null; }
    public void uncaughtException(Thread t, Throwable e) {}
    public boolean isDestroyed() { return false; }
    public void destroy() {}
}
