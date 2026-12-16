package java.lang;
public class IllegalThreadStateException extends RuntimeException {
    public IllegalThreadStateException() {}
    public IllegalThreadStateException(String message) { super(message); }
    public IllegalThreadStateException(String message, Throwable cause) { super(message, cause); }
    public IllegalThreadStateException(Throwable cause) { super(cause); }
}
