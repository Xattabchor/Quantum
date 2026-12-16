package java.lang;
public class ExceptionInInitializerError extends Error {
    public ExceptionInInitializerError() {}
    public ExceptionInInitializerError(String message) { super(message); }
    public ExceptionInInitializerError(String message, Throwable cause) { super(message, cause); }
    public ExceptionInInitializerError(Throwable cause) { super(cause); }
}
