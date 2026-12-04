"""Additional tools in separate windows; the Moon remains the opening screen."""
import datetime as dt
import json
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk, messagebox
import toolbox


def notebook_path():
    base = Path(os.environ.get('APPDATA', Path.home() / '.config')) if sys.platform == 'win32' else Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
    return base / 'moonlight' / 'correspondences.json'


def open_brief(root):
    window = tk.Toplevel(root)
    window.title('Working brief · Moonlight'); window.geometry('760x650')
    frame = ttk.Frame(window, padding=16); frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Working intention (optional)').pack(anchor='w')
    intention = ttk.Entry(frame); intention.pack(fill='x')
    focus = ttk.Combobox(frame, values=('Any planet',) + toolbox.ORDER, state='readonly')
    focus.set('Any planet'); focus.pack(fill='x', pady=8)
    ttk.Label(frame, text='Planetary focus selects your notes. No location is used.').pack(anchor='w')
    output = tk.Text(frame, wrap='word', state='disabled')
    def generate():
        try:
            path = notebook_path()
            raw = path.read_text(encoding='utf-8') if path.exists() else toolbox.EMPTY_BOOK
            text = toolbox.ritual_brief(dt.datetime.now().timestamp()*1000, raw,
                intention.get(), '' if focus.get() == 'Any planet' else focus.get())
        except (ValueError, OSError) as exc:
            text = 'Unable to prepare brief: ' + str(exc)
        output.configure(state='normal'); output.delete('1.0','end')
        output.insert('1.0',text); output.configure(state='disabled')
    ttk.Button(frame, text='Create brief', command=generate).pack(anchor='w', pady=8)
    scrollbar = ttk.Scrollbar(frame, command=output.yview)
    output.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side='right', fill='y'); output.pack(fill='both', expand=True)
    return window


def open_correspondences(root):
    if getattr(root, '_book_window', None) is not None and root._book_window.winfo_exists():
        root._book_window.lift(); return root._book_window
    window = tk.Toplevel(root); root._book_window = window
    window.title('Ritual correspondences · Moonlight'); window.geometry('800x800')
    ttk.Label(window, text='Your correspondence notebook', font=('', 20)).pack(pady=10)
    ttk.Label(window, text='No verified Kraig tables are bundled. Record the book, edition and page.\nKeep planetary sephiroth and letter paths in separate categories.', wraplength=740).pack()
    path = notebook_path()
    try:
        raw = path.read_text(encoding='utf-8') if path.exists() else toolbox.EMPTY_BOOK
        book = json.loads(toolbox.validate_book(raw))
    except (OSError, ValueError) as exc:
        messagebox.showerror('Notebook could not be read', str(exc), parent=window)
        window.destroy(); return
    search = ttk.Entry(window); search.pack(fill='x', padx=16, pady=8)
    ttk.Label(window, text='Filter by subject, category, value or source').pack()
    listing = tk.Listbox(window, height=7, exportselection=False); listing.pack(fill='both', expand=True, padx=16)
    fields = {}
    for key in ('subject', 'category', 'value', 'source', 'edition', 'page', 'notes', 'tradition', 'context', 'status'):
        row = ttk.Frame(window); row.pack(fill='x', padx=16, pady=2)
        ttk.Label(row, text=key.title() + (' *' if key in ('subject','category','value','source') else ''), width=12).pack(side='left')
        if key == 'status':
            fields[key] = ttk.Combobox(row, values=toolbox.ENTRY_STATUSES, state='readonly')
            fields[key].set('Unverified note')
        elif key == 'category':
            fields[key] = ttk.Combobox(row, values=toolbox.CATEGORIES)
        else:
            fields[key] = ttk.Entry(row)
        fields[key].pack(fill='x', expand=True)
    status = ttk.Label(window, text='* Required. Subject: use a planet name to include it in a focused working brief.\nContext: record color scale, sephirah or letter path. Status is your own assessment.', wraplength=740); status.pack(pady=8)
    indices, editing = [], [None]
    def refresh(*args):
        query = search.get().casefold(); listing.delete(0, 'end'); indices.clear()
        for i, entry in enumerate(book['entries']):
            if query in ' '.join(entry.values()).casefold():
                indices.append(i); listing.insert('end', f"{entry['subject']} · {entry['category']} · {entry['value']} — {entry['source']}")
    def select(event=None):
        if not listing.curselection(): return
        editing[0] = indices[listing.curselection()[0]]
        for key, field in fields.items():
            value = book['entries'][editing[0]].get(key, 'Unverified note' if key == 'status' else '')
            if isinstance(field, ttk.Combobox): field.set(value)
            else: field.delete(0,'end'); field.insert(0,value)
    def new():
        editing[0] = None; listing.selection_clear(0,'end')
        for key, field in fields.items():
            if isinstance(field, ttk.Combobox): field.set('Unverified note' if key == 'status' else '')
            else: field.delete(0,'end')
        fields['subject'].focus_set(); status.configure(text='New entry. Fill required fields, then Save entry.')
    def persist(candidate):
        raw = toolbox.validate_book(json.dumps(candidate))
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(raw, encoding='utf-8'); temporary.replace(path)
        book['entries'] = candidate['entries']; refresh()
    def save():
        candidate = {'version': 1, 'entries': list(book['entries'])}
        entry = {key: field.get().strip() for key,field in fields.items()}
        if editing[0] is None: candidate['entries'].append(entry)
        else: candidate['entries'][editing[0]] = entry
        try:
            persist(candidate); new(); status.configure(text='Entry saved locally.')
        except (ValueError,OSError) as exc: messagebox.showerror('Unable to save',str(exc),parent=window)
    def delete():
        if editing[0] is None: return
        if not messagebox.askyesno('Delete entry', 'Delete this correspondence from your notebook?', parent=window): return
        candidate = {'version':1, 'entries':list(book['entries'])}; del candidate['entries'][editing[0]]
        try: persist(candidate); new(); status.configure(text='Entry deleted.')
        except (ValueError,OSError) as exc: messagebox.showerror('Unable to delete',str(exc),parent=window)
    listing.bind('<<ListboxSelect>>',select); search.bind('<KeyRelease>',refresh)
    buttons = ttk.Frame(window); buttons.pack(pady=10)
    for label,command in [('New entry',new),('Save entry',save),('Delete entry',delete)]:
        ttk.Button(buttons,text=label,command=command).pack(side='left',padx=4)
    refresh()
    return window
