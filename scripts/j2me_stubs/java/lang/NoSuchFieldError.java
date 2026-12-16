package java.lang;
public class NoSuchFieldError extends Error {
    public NoSuchFieldError() {}
    public NoSuchFieldError(String message) { super(message); }
    public NoSuchFieldError(String message, Throwable cause) { super(message, cause); }
    public NoSuchFieldError(Throwable cause) { super(cause); }
}
