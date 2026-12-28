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
        TextView footnote = label(getString(R.string.footnote), 12, MUTED, false);
        footnote.setGravity(Gravity.CENTER);
        root.addView(footnote, centered(-1, -2, 20));
        setContentView(scroll);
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
