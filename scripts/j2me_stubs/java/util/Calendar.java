package java.util;
public abstract class Calendar {
    public static final int ERA = 0, YEAR = 1, MONTH = 2, WEEK_OF_YEAR = 3, WEEK_OF_MONTH = 4;
    public static final int DATE = 5, DAY_OF_MONTH = 5, DAY_OF_YEAR = 6, DAY_OF_WEEK = 7;
    public static final int DAY_OF_WEEK_IN_MONTH = 8, AM_PM = 9, HOUR = 10, HOUR_OF_DAY = 11;
    public static final int MINUTE = 12, SECOND = 13, MILLISECOND = 14, ZONE_OFFSET = 15, DST_OFFSET = 16;
    public static final int SUNDAY = 1, MONDAY = 2, TUESDAY = 3, WEDNESDAY = 4, THURSDAY = 5, FRIDAY = 6, SATURDAY = 7;
    public static final int JANUARY = 0, FEBRUARY = 1, MARCH = 2, APRIL = 3, MAY = 4, JUNE = 5, JULY = 6;
    public static final int AUGUST = 7, SEPTEMBER = 8, OCTOBER = 9, NOVEMBER = 10, DECEMBER = 11;
    public static final int AM = 0, PM = 1;
    protected Calendar() {}
    public static Calendar getInstance() { return null; }
    public static Calendar getInstance(TimeZone zone) { return null; }
    public static synchronized void setTimeZone(TimeZone zone) {}
    public Date getTime() { return null; }
    public void setTime(Date date) {}
    public int get(int field) { return 0; }
    public void set(int field, int value) {}
    public void set(int year, int month, int date) {}
    public void set(int year, int month, int date, int hourOfDay, int minute) {}
    public void set(int year, int month, int date, int hourOfDay, int minute, int second) {}
    public final void clear() {}
    public final void clear(int field) {}
    public boolean isSet(int field) { return false; }
    public void add(int field, int amount) {}
    public void roll(int field, boolean up) {}
    public int getMaximum(int field) { return 0; }
    public int getMinimum(int field) { return 0; }
    public TimeZone getTimeZone() { return null; }
}
