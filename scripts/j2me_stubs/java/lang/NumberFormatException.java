package java.lang;
public class NumberFormatException extends RuntimeException {
    public NumberFormatException() {}
    public NumberFormatException(String message) { super(message); }
    public NumberFormatException(String message, Throwable cause) { super(message, cause); }
    public NumberFormatException(Throwable cause) { super(cause); }
}
