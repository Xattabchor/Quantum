package java.lang;
public class TypeNotPresentException extends RuntimeException {
    public TypeNotPresentException() {}
    public TypeNotPresentException(String message) { super(message); }
    public TypeNotPresentException(String message, Throwable cause) { super(message, cause); }
    public TypeNotPresentException(Throwable cause) { super(cause); }
}
