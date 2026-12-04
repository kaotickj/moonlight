package app.jay.moonlight;

import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.widget.Button;
import android.widget.Spinner;
import android.widget.ArrayAdapter;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Auxiliary tools: opening Moon screen and lunar state remain untouched. */
final class ToolboxDialog {
    private final MainActivity activity;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private AlertDialog dialog;
    private TextView status;
    private boolean closed;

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
    private Spinner choices(LinearLayout form, String title, String[] values) {
        label(form, title);
        Spinner input = new Spinner(activity);
        ArrayAdapter<String> adapter = new ArrayAdapter<>(activity, android.R.layout.simple_spinner_item, values);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        input.setAdapter(adapter); input.setContentDescription(title); form.addView(input); return input;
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
    void brief() {
        LinearLayout form = form();
        label(form, "Organize your intention and source-based notes with the current lunar phase. No location is used.");
        EditText intention = field(form, "Working intention (optional)", "");
        Spinner focus = choices(form, "Planetary correspondence focus", new String[]{"Any planet", "Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"});
        TextView output = label(form, ""); output.setTextIsSelectable(true);
        Button generate = button(form, "Create brief", () -> { });
        generate.setOnClickListener(v -> {
            String intent = intention.getText().toString();
            String planet = focus.getSelectedItemPosition() == 0 ? "" : focus.getSelectedItem().toString();
            String raw = activity.getSharedPreferences("toolbox", Context.MODE_PRIVATE)
                .getString("correspondences", "{\"version\":1,\"entries\":[]}");
            long instant = System.currentTimeMillis();
            generate.setEnabled(false); output.setText("Preparing…");
            worker.execute(() -> {
                try {
                    startPython();
                    String text = Python.getInstance().getModule("toolbox")
                        .callAttr("ritual_brief", instant, raw, intent, planet).toString();
                    main.post(() -> { if (!closed) { output.setText(text); generate.setEnabled(true); } });
                } catch (Exception e) {
                    main.post(() -> { if (!closed) { output.setText("Unable to prepare brief: " + e.getMessage()); generate.setEnabled(true); } });
                }
            });
        });
        show("Working brief", form);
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
        String[] keys = {"subject", "category", "value", "source", "edition", "page", "notes", "tradition", "context"};
        EditText[] inputs = new EditText[keys.length];
        org.json.JSONObject entry = index < 0 ? new org.json.JSONObject() : entries.optJSONObject(index);
        for (int i=0;i<keys.length;i++) inputs[i] = field(form, keys[i] + (i<4 ? " *" : ""), entry.optString(keys[i]));
        label(form, "Use a planet name as subject for a focused brief. Context records color scale, sephirah or letter path. Useful categories include Intention, Color, Incense, Symbol or sigil, Ritual tool, Divine name, Material, Planetary sephirah and Planetary letter path.");
        String[] statuses = {"Unverified note", "Checked against source", "Personal practice"};
        Spinner sourceStatus = choices(form, "Source status (your assessment)", statuses);
        for (int i=0; i<statuses.length; i++) if (statuses[i].equals(entry.optString("status"))) sourceStatus.setSelection(i);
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
                    value.put("status", sourceStatus.getSelectedItem().toString());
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
        closed = true; worker.shutdownNow();
        if (dialog != null && dialog.isShowing()) dialog.dismiss();
    }
}
