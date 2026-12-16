package java.lang;
public class Thread implements Runnable {
    public static final int MIN_PRIORITY = 1;
    public static final int NORM_PRIORITY = 5;
    public static final int MAX_PRIORITY = 10;
    public Thread() {}
    public Thread(Runnable target) {}
    public Thread(Runnable target, String name) {}
    public Thread(String name) {}
    public Thread(ThreadGroup group, Runnable target) {}
    public Thread(ThreadGroup group, Runnable target, String name) {}
    public Thread(ThreadGroup group, String name) {}
    public synchronized void start() {}
    public void run() {}
    public void interrupt() {}
    public static boolean interrupted() { return false; }
    public boolean isInterrupted() { return false; }
    public void destroy() {}
    public final boolean isAlive() { return false; }
    public final void suspend() {}
    public final void resume() {}
    public final void setPriority(int newPriority) {}
    public final int getPriority() { return 0; }
    public final void setName(String name) {}
    public final String getName() { return null; }
    public final ThreadGroup getThreadGroup() { return null; }
    public final void setDaemon(boolean on) {}
    public final boolean isDaemon() { return false; }
    public static void yield() {}
    public static void sleep(long millis) throws InterruptedException {}
    public static void sleep(long millis, int nanos) throws InterruptedException {}
    public static Thread currentThread() { return null; }
    public int countStackFrames() { return 0; }
    public String toString() { return null; }
    public ClassLoader getContextClassLoader() { return null; }
    public void setContextClassLoader(ClassLoader cl) {}
    public static int activeCount() { return 0; }
    public static int enumerate(Thread[] tarray) { return 0; }
    public void join() throws InterruptedException {}
    public void join(long millis) throws InterruptedException {}
    public void join(long millis, int nanos) throws InterruptedException {}
    public static boolean holdsLock(Object obj) { return false; }
    public final void checkAccess() {}
}
