package java.util;
public abstract class TimeZone {
    public TimeZone() {}
    public static synchronized TimeZone getDefault() { return null; }
    public static synchronized void setDefault(TimeZone zone) {}
    public static TimeZone getTimeZone(String ID) { return null; }
    public String getID() { return null; }
    public void setID(String ID) {}
    public int getOffset(int era, int year, int month, int day, int dayOfWeek, int milliseconds) { return 0; }
    public int getRawOffset() { return 0; }
    public void setRawOffset(int offsetMillis) {}
    public boolean useDaylightTime() { return false; }
    public boolean inDaylightTime(Date date) { return false; }
}
