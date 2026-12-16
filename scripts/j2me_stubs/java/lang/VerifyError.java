package java.lang;
public class VerifyError extends Error {
    public VerifyError() {}
    public VerifyError(String message) { super(message); }
    public VerifyError(String message, Throwable cause) { super(message, cause); }
    public VerifyError(Throwable cause) { super(cause); }
}
