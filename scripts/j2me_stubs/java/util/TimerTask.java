package java.util;
public abstract class TimerTask {
    protected TimerTask() {}
    public abstract void run();
    public boolean cancel() { return false; }
    public long scheduledExecutionTime() { return 0; }
}
