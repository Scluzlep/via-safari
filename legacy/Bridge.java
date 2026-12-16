package mark.via.safari.legacy;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.DownloadManager;
import android.content.Context;
import android.database.Cursor;
import android.net.Uri;
import android.os.Environment;
import android.widget.Toast;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;

/** Adapter around migrated legacy methods; no Via obfuscated download API dependency. */
public final class Bridge {
    private static final int VERSION = 20261214;
    private static final String FEED = "https://raw.githubusercontent.com/Scluzlep/via-safari/main/latest_cn.json";
    private static final String BASE = "https://github.com/Scluzlep/via-safari/releases/download/via-";
    private static final AtomicBoolean checking = new AtomicBoolean();
    private static final AtomicBoolean downloading = new AtomicBoolean();

    private static String tr(String zh, String en) {
        return "zh".equals(Locale.getDefault().getLanguage()) ? zh : en;
    }
    public static String title() { return tr("新版本可用", "New version available"); }
    public static String downloadLabel() { return tr("下载", "Download"); }
    public static void noUpdate(Context context, int ignored1, int ignored2) {
        Toast.makeText(context, tr("已是最新版本", "Already up to date"), Toast.LENGTH_SHORT).show();
    }
    private static boolean alive(Activity a) {
        return !a.isFinishing() && !a.isDestroyed();
    }
    private static void message(Activity a, String text) {
        a.runOnUiThread(() -> { if (alive(a)) Toast.makeText(a, text, Toast.LENGTH_LONG).show(); });
    }
    private static boolean valid(Config config) {
        return config != null && config.i()
            && config.f().matches("[0-9a-fA-F]{32}")
            && (BASE + config.h() + "/Safari.apk").equals(config.e());
    }
    public static void check(Context context, String feed) {
        if (!(context instanceof Activity) || !FEED.equals(feed)) return;
        Activity activity = (Activity) context;
        if (!checking.compareAndSet(false, true)) return;
        message(activity, tr("正在检查更新", "Checking for updates"));
        new Thread(() -> {
            try {
                Config config = Core.k();
                if (config == null || config.h() <= 0) {
                    message(activity, tr("获取更新失败", "Could not check for updates"));
                } else if (config.h() <= VERSION) {
                    message(activity, tr("已是最新版本", "Already up to date"));
                } else if (!valid(config)) {
                    message(activity, tr("更新配置无效", "Invalid update manifest"));
                } else {
                    activity.runOnUiThread(() -> {
                        if (alive(activity)) Core.h(activity, config);
                    });
                }
            } catch (Exception e) {
                message(activity, tr("检查更新失败", "Update check failed"));
            } finally { checking.set(false); }
        }, "safari-legacy-check").start();
    }
    public static void download(Activity activity, Config config) {
        if (!valid(config) || !downloading.compareAndSet(false, true)) return;
        Context app = activity.getApplicationContext();
        new Thread(() -> {
            DownloadManager dm = (DownloadManager) app.getSystemService(Context.DOWNLOAD_SERVICE);
            long id = -1;
            try {
                if (dm == null) throw new IllegalStateException("Download manager unavailable");
                String name = "Safari-" + config.h() + "-" + System.currentTimeMillis() + ".apk";
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(config.e()));
                request.setTitle("Safari " + config.h());
                request.setMimeType("application/vnd.android.package-archive");
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                request.setDestinationInExternalFilesDir(app, Environment.DIRECTORY_DOWNLOADS, name);
                id = dm.enqueue(request);
                message(activity, tr("正在下载更新", "Downloading update"));
                long end = android.os.SystemClock.elapsedRealtime() + 900000;
                while (android.os.SystemClock.elapsedRealtime() < end) {
                    int status;
                    try (Cursor c = dm.query(new DownloadManager.Query().setFilterById(id))) {
                        if (c == null || !c.moveToFirst()) throw new IllegalStateException("Download missing");
                        status = c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
                    }
                    if (status == DownloadManager.STATUS_FAILED) throw new IllegalStateException("Download failed");
                    if (status == DownloadManager.STATUS_SUCCESSFUL) {
                        Uri uri = dm.getUriForDownloadedFile(id);
                        if (uri == null || !Core.x(app, uri, config.f())) {
                            throw new IllegalStateException("Checksum mismatch");
                        }
                        activity.runOnUiThread(() -> {
                            if (!alive(activity)) return;
                            new AlertDialog.Builder(activity)
                                .setTitle(tr("安装更新", "Install update"))
                                .setMessage(tr("下载及校验完成。", "Download verified."))
                                .setNegativeButton(android.R.string.cancel, null)
                                .setPositiveButton(tr("安装", "Install"), (dialog, which) -> {
                                    try { Core.install(activity, uri); }
                                    catch (RuntimeException e) {
                                        message(activity, tr("无法打开系统安装器", "Could not open installer"));
                                    }
                                }).show();
                        });
                        return;
                    }
                    Thread.sleep(1000);
                }
                throw new IllegalStateException("Download timed out");
            } catch (Exception e) {
                if (dm != null && id >= 0) dm.remove(id);
                message(activity, tr("下载或校验失败", "Download or checksum verification failed"));
            } finally { downloading.set(false); }
        }, "safari-legacy-download").start();
    }
}
