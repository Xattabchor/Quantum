package java.lang;
public class InterruptedException extends Exception {
    public InterruptedException() {}
    public InterruptedException(String message) { super(message); }
    public InterruptedException(String message, Throwable cause) { super(message, cause); }
    public InterruptedException(Throwable cause) { super(cause); }
}
