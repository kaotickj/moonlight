package app.jay.moonlight;

import android.Manifest;
import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Auxiliary tools: opening Moon screen and lunar state remain untouched. */
final class ToolboxDialog {
    static final int LOCATION_PERMISSION = 81;
    private final MainActivity activity;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private AlertDialog dialog;
    private EditText latitude, longitude, zone, day;
    private TextView result, status;
    private Button device;
    private LocationManager manager;
    private LocationListener listener;
    private int generation;
    private boolean closed;
    private final Runnable timeout = () -> {
        stopLocation();
        if (!closed) status.setText("No GPS fix within 30 seconds. Try outdoors or enter coordinates manually.");
    };

    ToolboxDialog(MainActivity activity) { this.activity = activity; }
    private LinearLayout form() {
        LinearLayout form = new LinearLayout(activity);
        form.setOrientation(LinearLayout.VERTICAL);
        int pad = (int)(20 * activity.getResources().getDisplayMetrics().density);
        form.setPadding(pad, pad, pad, pad);
        return form;
    }
    private TextView label(LinearLayout form, String text) {
        TextView view = new TextView(activity); view.setText(text); view.setTextSize(16);
        form.addView(view); return view;
    }
    private EditText field(LinearLayout form, String title, String initial) {
        label(form, title);
        EditText input = new EditText(activity); input.setSingleLine(true); input.setText(initial);
        input.setContentDescription(title); form.addView(input); return input;
    }
    private Button button(LinearLayout form, String title, Runnable action) {
        Button button = new Button(activity); button.setText(title); button.setAllCaps(false);
        button.setOnClickListener(v -> action.run()); form.addView(button); return button;
    }
    private void show(String title, LinearLayout form) {
        ScrollView scroll = new ScrollView(activity); scroll.addView(form);
        dialog = new AlertDialog.Builder(activity).setTitle(title).setView(scroll).setNegativeButton("Close", null).create();
        dialog.setOnDismissListener(v -> close()); dialog.show();
    }
    private void startPython() {
        synchronized (Python.class) {
            if (!Python.isStarted()) Python.start(new AndroidPlatform(activity.getApplicationContext()));
        }
    }
    void hours() {
        SharedPreferences prefs = activity.getSharedPreferences("toolbox", Context.MODE_PRIVATE);
        LinearLayout form = form();
        label(form, "Manual entry and device location are both available. East longitude + / west −. Location stays on this device.");
        latitude = field(form, "Latitude", prefs.getString("latitude", ""));
        longitude = field(form, "Longitude", prefs.getString("longitude", ""));
        zone = field(form, "IANA time zone (confirm for this location)", prefs.getString("zone", TimeZone.getDefault().getID()));
        day = field(form, "Date YYYY-MM-DD (calculated at noon in chosen zone)", new SimpleDateFormat("yyyy-MM-dd", Locale.US).format(new Date()));
        status = label(form, "GPS fills coordinates only. It does not infer the time zone.");
        device = button(form, "Use device location", () -> {
            new AlertDialog.Builder(activity).setTitle("Use device GPS?")
                .setMessage("Request one GPS fix for up to 30 seconds while this tool is open. Moonlight does not send coordinates to a server or use a network location provider. Your device controls assisted GPS. Manual entry always works without permission.")
                .setNegativeButton("Cancel", null).setPositiveButton("Use GPS", (d,w) -> requestLocation()).show();
        });
        button(form, "Calculate now", () -> calculate(true));
        button(form, "Calculate date", () -> calculate(false));
        button(form, "Forget saved location", () -> {
            ++generation; stopLocation(); prefs.edit().remove("latitude").remove("longitude").remove("zone").apply();
            latitude.setText(""); longitude.setText(""); zone.setText(TimeZone.getDefault().getID());
            result.setText(""); status.setText("Saved location removed. Manual entry and GPS remain available.");
        });
        result = label(form, ""); result.setTextIsSelectable(true);
        show("Planetary hours", form);
    }
    private void calculate(boolean now) {
        stopLocation();
        final String lat = latitude.getText().toString(), lon = longitude.getText().toString();
        final String tz = zone.getText().toString().trim(), date = day.getText().toString().trim();
        final int request = ++generation;
        final long instant = System.currentTimeMillis();
        result.setText(""); status.setText("Calculating…");
        worker.execute(() -> {
            try {
                startPython();
                com.chaquo.python.PyObject module = Python.getInstance().getModule("toolbox");
                double stamp = now ? instant : module.callAttr("date_stamp", date, tz).toDouble();
                String text = module.callAttr("hours_text", stamp, lat, lon, tz).toString();
                main.post(() -> {
                    if (closed || request != generation) return;
                    result.setText(text);
                    status.setText(now ? "Snapshot for now. Tap Calculate now to refresh." : "Selected date at noon in the chosen time zone.");
                    activity.getSharedPreferences("toolbox", Context.MODE_PRIVATE).edit()
                        .putString("latitude", lat).putString("longitude", lon).putString("zone", tz).apply();
                });
            } catch (Exception e) {
                main.post(() -> { if (!closed && request == generation) status.setText("Unable to calculate. Check coordinates, IANA time zone and date (2001-01-02 through 2100-12-30).\n" + e.getMessage()); });
            }
        });
    }
    private void requestLocation() {
        if (closed) return;
        if (activity.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            activity.requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, LOCATION_PERMISSION);
            return;
        }
        locationPermissionResult();
    }
    void locationPermissionResult() {
        if (closed || latitude == null) return;
        if (activity.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) != PackageManager.PERMISSION_GRANTED) {
            status.setText("GPS-only location needs precise-location permission. Approximate-only or denied permission leaves manual entry fully available; no network provider is contacted.");
            return;
        }
        stopLocation();
        manager = (LocationManager)activity.getSystemService(Context.LOCATION_SERVICE);
        try {
            if (!manager.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
                status.setText("GPS is off or unavailable. Enable it in device settings or enter coordinates manually."); return;
            }
            listener = new LocationListener() {
                @Override public void onLocationChanged(Location location) {
                    long age = SystemClock.elapsedRealtimeNanos() - location.getElapsedRealtimeNanos();
                    if (closed || age < 0 || age > 60000000000L) return;
                    ++generation; stopLocation();
                    latitude.setText(String.format(Locale.US, "%.6f", location.getLatitude()));
                    longitude.setText(String.format(Locale.US, "%.6f", location.getLongitude()));
                    result.setText("");
                    status.setText("GPS received (±" + Math.round(location.getAccuracy()) + " m). Confirm time zone, then calculate.");
                }
                @Override public void onProviderDisabled(String provider) { stopLocation(); if (!closed) status.setText("GPS disabled. Manual entry remains available."); }
                @Override public void onProviderEnabled(String provider) { }
                @Override public void onStatusChanged(String provider, int state, Bundle extras) { }
            };
            device.setEnabled(false); status.setText("Waiting for GPS… (up to 30 seconds)");
            manager.requestLocationUpdates(LocationManager.GPS_PROVIDER, 0, 0, listener, Looper.getMainLooper());
            main.postDelayed(timeout, 30000);
        } catch (SecurityException | IllegalArgumentException e) {
            stopLocation(); status.setText("Device location unavailable. Use manual entry or check system permissions.");
        }
    }
    void stopLocation() {
        main.removeCallbacks(timeout);
        if (manager != null && listener != null) {
            try { manager.removeUpdates(listener); } catch (SecurityException ignored) { }
        }
        listener = null;
        if (device != null) device.setEnabled(true);
    }
    void pause() {
        boolean pending = listener != null;
        stopLocation();
        if (pending && !closed) status.setText("Location request stopped while app is inactive. Tap Use device location to retry.");
    }
    private org.json.JSONArray entries;
    private LinearLayout entriesView;
    private EditText filter;
    void correspondences() {
        LinearLayout form = form();
        label(form, "Your source-aware correspondence notebook. No verified Kraig tables are bundled. Record book, edition and page. Keep planetary sephiroth and letter paths in separate categories.");
        SharedPreferences prefs = activity.getSharedPreferences("toolbox", Context.MODE_PRIVATE);
        try {
            entries = new org.json.JSONObject(prefs.getString("correspondences", "{\"version\":1,\"entries\":[]}")).getJSONArray("entries");
        } catch (Exception e) {
            label(form, "Notebook could not be read. Existing data has been preserved.");
            show("Ritual correspondences", form); return;
        }
        filter = field(form, "Filter by subject, category, value or source", "");
        button(form, "New correspondence", () -> editEntry(-1));
        status = label(form, "Tap an entry to edit. Changes are saved only when you tap Save.");
        entriesView = form(); form.addView(entriesView);
        filter.addTextChangedListener(new android.text.TextWatcher() {
            public void beforeTextChanged(CharSequence s,int start,int count,int after) { }
            public void onTextChanged(CharSequence s,int start,int before,int count) { renderEntries(); }
            public void afterTextChanged(android.text.Editable e) { }
        });
        renderEntries(); show("Ritual correspondences", form);
    }
    private void renderEntries() {
        entriesView.removeAllViews();
        String query = filter.getText().toString().toLowerCase(Locale.ROOT);
        int matches = 0;
        for (int i=0; i<entries.length(); i++) {
            org.json.JSONObject entry = entries.optJSONObject(i);
            if (entry == null || !entry.toString().toLowerCase(Locale.ROOT).contains(query)) continue;
            final int index = i; matches++;
            button(entriesView, entry.optString("subject") + " · " + entry.optString("category") + "\n" + entry.optString("value") + "\nSource: " + entry.optString("source"), () -> editEntry(index));
        }
        if (matches == 0) label(entriesView, "No matching entries. Add your own verified correspondences.");
    }
    private void editEntry(int index) {
        LinearLayout form = form();
        label(form, "* Required. Use Personal notes as the source for your own material.");
        String[] keys = {"subject", "category", "value", "source", "edition", "page", "notes"};
        EditText[] inputs = new EditText[keys.length];
        org.json.JSONObject entry = index < 0 ? new org.json.JSONObject() : entries.optJSONObject(index);
        for (int i=0;i<keys.length;i++) inputs[i] = field(form, keys[i] + (i<4 ? " *" : ""), entry.optString(keys[i]));
        TextView feedback = label(form, "");
        ScrollView scroll = new ScrollView(activity); scroll.addView(form);
        AlertDialog edit = new AlertDialog.Builder(activity).setTitle(index < 0 ? "New correspondence" : "Edit correspondence")
            .setView(scroll).setNegativeButton("Cancel", null).setPositiveButton("Save", null)
            .setNeutralButton(index < 0 ? "" : "Delete", null).create();
        edit.setOnShowListener(v -> {
            Button save = edit.getButton(AlertDialog.BUTTON_POSITIVE);
            Button delete = edit.getButton(AlertDialog.BUTTON_NEUTRAL);
            if (index < 0) delete.setVisibility(android.view.View.GONE);
            save.setOnClickListener(v2 -> {
                try {
                    org.json.JSONArray updated = new org.json.JSONArray(entries.toString());
                    org.json.JSONObject value = new org.json.JSONObject();
                    for (int i=0;i<keys.length;i++) value.put(keys[i], inputs[i].getText().toString().trim());
                    updated.put(index < 0 ? updated.length() : index, value);
                    saveNotebook(updated, edit, feedback, save, delete);
                } catch (Exception e) { feedback.setText("Unable to prepare entry: " + e.getMessage()); }
            });
            delete.setOnClickListener(v2 -> new AlertDialog.Builder(activity).setTitle("Delete correspondence?")
                .setMessage("Remove this entry from your local notebook?").setNegativeButton("Cancel", null)
                .setPositiveButton("Delete", (d,w) -> {
                    try {
                        org.json.JSONArray updated = new org.json.JSONArray(entries.toString()); updated.remove(index);
                        saveNotebook(updated, edit, feedback, save, delete);
                    } catch (Exception e) { feedback.setText("Unable to delete entry."); }
                }).show());
        });
        edit.show();
    }
    private void saveNotebook(org.json.JSONArray updated, AlertDialog edit, TextView feedback, Button save, Button delete) {
        save.setEnabled(false); delete.setEnabled(false); feedback.setText("Saving…");
        worker.execute(() -> {
            try {
                startPython();
                String raw = new org.json.JSONObject().put("version", 1).put("entries", updated).toString();
                String validated = Python.getInstance().getModule("toolbox").callAttr("validate_book", raw).toString();
                main.post(() -> {
                    if (closed || !edit.isShowing()) return;
                    activity.getSharedPreferences("toolbox", Context.MODE_PRIVATE).edit().putString("correspondences", validated).apply();
                    entries = updated; renderEntries(); status.setText("Notebook saved locally."); edit.dismiss();
                });
            } catch (Exception e) {
                main.post(() -> { if (!closed && edit.isShowing()) { feedback.setText("Not saved: " + e.getMessage()); save.setEnabled(true); delete.setEnabled(true); } });
            }
        });
    }
    void close() {
        if (closed) return;
        closed = true; ++generation; stopLocation(); worker.shutdownNow();
        if (dialog != null && dialog.isShowing()) dialog.dismiss();
    }
}
