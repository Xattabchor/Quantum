package java.lang;
public class IncompatibleClassChangeError extends Error {
    public IncompatibleClassChangeError() {}
    public IncompatibleClassChangeError(String message) { super(message); }
    public IncompatibleClassChangeError(String message, Throwable cause) { super(message, cause); }
    public IncompatibleClassChangeError(Throwable cause) { super(cause); }
}
