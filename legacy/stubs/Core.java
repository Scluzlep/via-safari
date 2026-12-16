package mark.via.safari.legacy;
import android.app.Activity;
import android.content.Context;
import android.net.Uri;
/** Compile-only ABI declaration; never include in bridge DEX. */
public final class Core {
    public static Config k() { throw new AssertionError(); }
    public static void h(Activity a, Config c) { throw new AssertionError(); }
    public static boolean x(Context c, Uri u, String m) { throw new AssertionError(); }
    public static void install(Activity a, Uri u) { throw new AssertionError(); }
}
