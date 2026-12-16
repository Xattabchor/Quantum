package java.lang;
public class UnsatisfiedLinkError extends Error {
    public UnsatisfiedLinkError() {}
    public UnsatisfiedLinkError(String message) { super(message); }
    public UnsatisfiedLinkError(String message, Throwable cause) { super(message, cause); }
    public UnsatisfiedLinkError(Throwable cause) { super(cause); }
}
