// Test-only clock. Never packaged in the Android application.
package android.os;
public final class SystemClock {
    public static long now = 1000L;
    public static long elapsedRealtime() { return now; }
}
