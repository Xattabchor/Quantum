package java.lang;
public class Runtime {
    private static final Runtime instance = new Runtime();
    private Runtime() {}
    public static Runtime getRuntime() { return instance; }
    public void gc() {}
    public long freeMemory() { return 0L; }
    public long totalMemory() { return 0L; }
    public long maxMemory() { return 0L; }
    public void exit(int status) {}
    public void halt(int status) {}
    public void runFinalization() {}
    public void load(String lib) {}
    public void loadLibrary(String libname) {}
    public void traceMethodCalls(boolean on) {}
    public void traceInstructions(boolean on) {}
}
