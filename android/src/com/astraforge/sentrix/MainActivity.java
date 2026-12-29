package com.astraforge.sentrix;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.pm.FeatureInfo;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public final class MainActivity extends Activity {
    private static final String SETTINGS = "renderDistance:6\nsimulationDistance:4\ngraphicsMode:0\nparticles:2\nentityDistanceScaling:0.5\nmaxFps:60\nmipmapLevels:2\nbiomeBlendRadius:2\n";

    private static final int BACKGROUND = Color.rgb(10, 16, 28);
    private static final int CARD = Color.rgb(19, 28, 46);
    private static final int ACCENT = Color.rgb(45, 212, 191);
    private static final int BRIGHT = Color.rgb(241, 245, 249);
    private static final int BODY = Color.rgb(203, 213, 225);
    private static final int MUTED = Color.rgb(148, 163, 184);

    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().setStatusBarColor(BACKGROUND);
        getWindow().setNavigationBarColor(BACKGROUND);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(BACKGROUND);
        scroll.setFillViewport(true);
        LinearLayout root = column();
        root.setPadding(dp(20), dp(32), dp(20), dp(24));
        scroll.addView(root);

        ImageView icon = new ImageView(this);
        icon.setImageResource(R.mipmap.ic_launcher);
        root.addView(icon, centered(dp(84), dp(84), 0));
        root.addView(label("SENTRIX", 32, ACCENT, true), centered(-2, -2, 12));
        root.addView(label(getString(R.string.tagline), 14, MUTED, false), centered(-2, -2, 4));
        TextView version = label("Version " + appVersion(), 12, ACCENT, true);
        version.setPadding(dp(14), dp(5), dp(14), dp(5));
        version.setBackground(rounded(CARD, 20));
        root.addView(version, centered(-2, -2, 12));

        card(root, "Your device", deviceInfo());
        card(root, getString(R.string.steps_title), getString(R.string.steps));
        LinearLayout settings = card(root, getString(R.string.settings_title), getString(R.string.settings));

        Button copy = new Button(this);
        copy.setText("Copy these settings");
        copy.setAllCaps(false);
        copy.setTextSize(15);
        copy.setTextColor(BACKGROUND);
        copy.setBackground(rounded(ACCENT, 12));
        copy.setStateListAnimator(null);
        copy.setOnClickListener(new android.view.View.OnClickListener() {
            @Override public void onClick(android.view.View view) {
                ClipboardManager clipboard = (ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);
                clipboard.setPrimaryClip(ClipData.newPlainText("Sentrix settings", SETTINGS));
                Toast.makeText(MainActivity.this, "Copied. Apply only the listed keys in options.txt.", Toast.LENGTH_LONG).show();
            }
        });
        LinearLayout.LayoutParams button = new LinearLayout.LayoutParams(-1, dp(48));
        button.topMargin = dp(14);
        settings.addView(copy, button);

        card(root, getString(R.string.help_title), getString(R.string.help));
        actions(root);
        TextView footnote = label(getString(R.string.footnote), 12, MUTED, false);
        footnote.setGravity(Gravity.CENTER);
        root.addView(footnote, centered(-1, -2, 20));
        setContentView(scroll);
    }

    private void actions(LinearLayout root) {
        final String repo = getString(R.string.github_repo).trim();
        final String discord = getString(R.string.discord_invite).trim();
        if (!repo.isEmpty()) {
            final Button update = action(root, "Check for updates");
            update.setOnClickListener(new android.view.View.OnClickListener() {
                @Override public void onClick(android.view.View view) { checkForUpdates(update, repo); }
            });
            action(root, "Report a bug").setOnClickListener(new android.view.View.OnClickListener() {
                @Override public void onClick(android.view.View view) {
                    String info = "Sentrix " + appVersion() + "\n" + deviceInfo() + "\nMinecraft version: \nLauncher: \nMods: ";
                    ((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE))
                            .setPrimaryClip(ClipData.newPlainText("Sentrix bug report", info));
                    toast("Device info copied. Paste it into the issue and attach latest.log.");
                    open("https://github.com/" + repo + "/issues/new");
                }
            });
        }
        if (!discord.isEmpty()) {
            action(root, "Join our Discord").setOnClickListener(new android.view.View.OnClickListener() {
                @Override public void onClick(android.view.View view) { open(discord); }
            });
        }
    }

    private Button action(LinearLayout root, String title) {
        Button button = new Button(this);
        button.setText(title);
        button.setAllCaps(false);
        button.setTextSize(15);
        button.setTextColor(BRIGHT);
        button.setBackground(rounded(CARD, 12));
        button.setStateListAnimator(null);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, dp(52));
        params.topMargin = dp(12);
        root.addView(button, params);
        return button;
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    private void open(String url) {
        try {
            startActivity(new android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url)));
        } catch (android.content.ActivityNotFoundException missing) {
            toast("No browser found.");
        }
    }

    private void checkForUpdates(final Button button, final String repo) {
        button.setEnabled(false);
        button.setText("Checking\u2026");
        new Thread(new Runnable() {
            @Override public void run() {
                String tag = null;
                String link = "https://github.com/" + repo + "/releases/latest";
                java.net.HttpURLConnection connection = null;
                try {
                    connection = (java.net.HttpURLConnection)new java.net.URL(
                            "https://api.github.com/repos/" + repo + "/releases/latest").openConnection();
                    connection.setConnectTimeout(10000);
                    connection.setReadTimeout(10000);
                    connection.setRequestProperty("Accept", "application/vnd.github+json");
                    connection.setRequestProperty("User-Agent", "Sentrix");
                    if (connection.getResponseCode() == 200) {
                        java.util.Scanner scanner = new java.util.Scanner(connection.getInputStream(), "UTF-8").useDelimiter("\\A");
                        org.json.JSONObject release = new org.json.JSONObject(scanner.hasNext() ? scanner.next() : "");
                        scanner.close();
                        tag = release.getString("tag_name");
                        org.json.JSONArray assets = release.optJSONArray("assets");
                        for (int i = 0; assets != null && i < assets.length(); i++) {
                            org.json.JSONObject asset = assets.getJSONObject(i);
                            if (asset.getString("name").endsWith(".apk")) {
                                link = asset.getString("browser_download_url");
                                break;
                            }
                        }
                    }
                } catch (java.io.IOException failed) {
                    tag = null;
                } catch (org.json.JSONException failed) {
                    tag = null;
                } finally {
                    if (connection != null) connection.disconnect();
                }
                final String latest = tag;
                final String download = link;
                runOnUiThread(new Runnable() {
                    @Override public void run() { showUpdate(button, latest, download); }
                });
            }
        }).start();
    }

    private void showUpdate(Button button, String latest, final String download) {
        if (isFinishing()) return;
        button.setEnabled(true);
        button.setText("Check for updates");
        if (latest == null) {
            toast("Could not check. Connect to the internet and try again.");
        } else if (compareVersions(latest, appVersion()) <= 0) {
            button.setText("Sentrix is up to date \u2713");
        } else {
            button.setText("Update available: " + latest);
            new android.app.AlertDialog.Builder(this)
                    .setTitle("Update available")
                    .setMessage("Sentrix " + latest + " is available. You have " + appVersion() + ".")
                    .setPositiveButton("Download", new android.content.DialogInterface.OnClickListener() {
                        @Override public void onClick(android.content.DialogInterface dialog, int which) { open(download); }
                    })
                    .setNegativeButton("Later", null)
                    .show();
        }
    }

    static int compareVersions(String left, String right) {
        String[] a = left.replaceFirst("^[vV]", "").split("[^0-9]+");
        String[] b = right.replaceFirst("^[vV]", "").split("[^0-9]+");
        for (int i = 0; i < Math.max(a.length, b.length); i++) {
            int x = i < a.length && !a[i].isEmpty() && a[i].length() < 10 ? Integer.parseInt(a[i]) : 0;
            int y = i < b.length && !b[i].isEmpty() && b[i].length() < 10 ? Integer.parseInt(b[i]) : 0;
            if (x != y) return x < y ? -1 : 1;
        }
        return 0;
    }

    private int dp(int value) {
        return (int)(value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private LinearLayout column() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        return layout;
    }

    private GradientDrawable rounded(int color, int radius) {
        GradientDrawable shape = new GradientDrawable();
        shape.setColor(color);
        shape.setCornerRadius(dp(radius));
        return shape;
    }

    private LinearLayout.LayoutParams centered(int width, int height, int top) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(width, height);
        params.gravity = Gravity.CENTER_HORIZONTAL;
        params.topMargin = dp(top);
        return params;
    }

    private TextView label(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(null, android.graphics.Typeface.BOLD);
        view.setLineSpacing(0f, 1.2f);
        return view;
    }

    private LinearLayout card(LinearLayout root, String title, String body) {
        LinearLayout card = column();
        card.setPadding(dp(18), dp(16), dp(18), dp(18));
        card.setBackground(rounded(CARD, 16));
        card.addView(label(title, 16, BRIGHT, true));
        TextView text = label(body, 14, BODY, false);
        text.setPadding(0, dp(8), 0, 0);
        card.addView(text);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.topMargin = dp(16);
        root.addView(card, params);
        return card;
    }

    private String appVersion() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception ignored) {
            return "unknown";
        }
    }

    private String deviceInfo() {
        ActivityManager manager = (ActivityManager)getSystemService(Context.ACTIVITY_SERVICE);
        ActivityManager.MemoryInfo memory = new ActivityManager.MemoryInfo();
        manager.getMemoryInfo(memory);
        double gib = memory.totalMem / 1073741824.0;
        int gles = 0;
        FeatureInfo[] features = getPackageManager().getSystemAvailableFeatures();
        if (features != null) for (int i = 0; i < features.length; i++) if (features[i].name == null) gles = features[i].reqGlEsVersion;
        String driver = gles == 0 ? "unknown" : (gles >> 16) + "." + (gles & 0xffff);
        String abi = Build.SUPPORTED_ABIS != null && Build.SUPPORTED_ABIS.length > 0 ? Build.SUPPORTED_ABIS[0] : "unknown";
        return Build.MANUFACTURER + " " + Build.MODEL + "  •  Android " + Build.VERSION.RELEASE + "\n" + String.format(java.util.Locale.US, "%.1f", gib) + " GB RAM  •  " + abi + "\nOpenGL ES " + driver + (gles >= 0x30000 ? "  •  Supported" : "  •  3.0 or newer needed");
    }
}
