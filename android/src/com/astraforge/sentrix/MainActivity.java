package com.astraforge.sentrix;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.pm.FeatureInfo;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

public final class MainActivity extends Activity {
    private static final String SETTINGS = "renderDistance:6\nsimulationDistance:4\ngraphicsMode:0\nparticles:2\nentityDistanceScaling:0.5\nmaxFps:60\nmipmapLevels:2\nbiomeBlendRadius:2\n";

    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Color.rgb(10, 16, 28));
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        int pad = (int)(20 * getResources().getDisplayMetrics().density);
        root.setPadding(pad, pad, pad, pad);
        scroll.addView(root);

        TextView title = text("SENTRIX", 30, Color.rgb(45, 212, 191), true);
        TextView subtitle = text("Android renderer plugin • v" + appVersion(), 16, Color.rgb(148, 163, 184), false);
        TextView device = text(deviceInfo(), 14, Color.rgb(226, 232, 240), false);
        TextView instructions = text(getString(R.string.instructions), 15, Color.rgb(203, 213, 225), false);
        root.addView(title);
        root.addView(subtitle);
        root.addView(device);
        root.addView(instructions);

        Button copy = new Button(this);
        copy.setText("Copy 4 GB settings");
        copy.setTextColor(Color.rgb(10, 16, 28));
        copy.setBackgroundColor(Color.rgb(45, 212, 191));
        copy.setOnClickListener(new android.view.View.OnClickListener() {
            @Override public void onClick(android.view.View view) {
                ClipboardManager clipboard = (ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);
                clipboard.setPrimaryClip(ClipData.newPlainText("Sentrix 4 GB settings", SETTINGS));
                Toast.makeText(MainActivity.this, "Copied. Apply only the listed keys in options.txt.", Toast.LENGTH_LONG).show();
            }
        });
        root.addView(copy);
        setContentView(scroll);
    }

    private String appVersion() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception ignored) {
            return "unknown";
        }
    }

    private TextView text(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(null, android.graphics.Typeface.BOLD);
        view.setLineSpacing(3f, 1.15f);
        view.setPadding(0, 0, 0, (int)(16 * getResources().getDisplayMetrics().density));
        view.setGravity(Gravity.START);
        return view;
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
        return "Android " + Build.VERSION.RELEASE + " • " + Build.MANUFACTURER + " " + Build.MODEL + "\nABI: " + abi + " • RAM: " + String.format(java.util.Locale.US, "%.1f", gib) + " GiB\nSystem GLES: " + driver + " (3.0+ required).";
    }
}
