"""Additional tools in separate windows; the Moon remains the opening screen."""
import concurrent.futures
import datetime as dt
import json
import os
from pathlib import Path
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import toolbox
import device_location


def notebook_path():
    base = Path(os.environ.get('APPDATA', Path.home() / '.config')) if sys.platform == 'win32' else Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
    return base / 'moonlight' / 'correspondences.json'


def open_hours(root):
    if getattr(root, '_hours_window', None) is not None and root._hours_window.winfo_exists():
        root._hours_window.lift(); return root._hours_window
    window = tk.Toplevel(root)
    root._hours_window = window
    window.title('Planetary hours · Moonlight')
    window.geometry('760x700')
    frame = ttk.Frame(window, padding=16)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Planetary hours', font=('', 20)).pack(anchor='w')
    ttk.Label(frame, text='Enter coordinates or use device location. Longitude: east + / west −.\nChoose the location’s IANA time zone; device location does not infer it.').pack(anchor='w')
    values = {}
    for key, default in [('Latitude', ''), ('Longitude', ''), ('Time zone', 'UTC'), ('Date (YYYY-MM-DD)', dt.date.today().isoformat())]:
        row = ttk.Frame(frame); row.pack(fill='x', pady=3)
        ttk.Label(row, text=key, width=23).pack(side='left')
        entry = ttk.Entry(row); entry.insert(0, default); entry.pack(fill='x', expand=True)
        values[key] = entry
    status = ttk.Label(frame, text='Location stays on this device. Manual entry is always available.', wraplength=700)
    status.pack(fill='x', pady=8)
    controls = ttk.Frame(frame); controls.pack(fill='x')
    output = tk.Text(frame, wrap='word', state='disabled', height=20)
    scrollbar = ttk.Scrollbar(frame, command=output.yview)
    output.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side='right', fill='y'); output.pack(fill='both', expand=True, pady=10)
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=2)
    jobs, serial, closed = [], [0], [False]
    cancel_location = threading.Event()

    def show(text):
        output.configure(state='normal'); output.delete('1.0', 'end'); output.insert('1.0', text); output.configure(state='disabled')

    def calculate(now):
        serial[0] += 1
        token = serial[0]
        try:
            lat, lon = toolbox.coordinates(values['Latitude'].get(), values['Longitude'].get())
            zone = values['Time zone'].get().strip()
            toolbox.timezone(zone)
            stamp = dt.datetime.now().timestamp()*1000 if now else toolbox.date_stamp(values['Date (YYYY-MM-DD)'].get(), zone)
        except (ValueError, OverflowError) as exc:
            show(''); status.configure(text=str(exc)); return
        show('Calculating…')
        status.configure(text='Snapshot for now.' if now else 'Selected date at noon in the chosen time zone.')
        jobs.append(('hours', token, pool.submit(toolbox.hours_text, stamp, lat, lon, zone)))

    def locate():
        explanation = ('Windows Location may use Microsoft or other system location providers under your Windows privacy settings. Allow a one-time location request?' if sys.platform == 'win32' else 'Read a fresh fix from your GPS receiver via local gpsd? No remote location service is used.')
        if not messagebox.askokcancel('Use device location', explanation, parent=window):
            return
        cancel_location.clear()
        device.configure(state='disabled'); status.configure(text='Waiting for device location… (up to 35 seconds)')
        jobs.append(('location', 0, pool.submit(device_location.locate, cancel_location)))

    device = ttk.Button(controls, text='Use device location', command=locate); device.pack(side='left')
    ttk.Button(controls, text='Calculate now', command=lambda: calculate(True)).pack(side='left', padx=8)
    ttk.Button(controls, text='Calculate date', command=lambda: calculate(False)).pack(side='left')

    def poll():
        if closed[0]: return
        for job in jobs[:]:
            kind, token, future = job
            if not future.done(): continue
            jobs.remove(job)
            if kind == 'hours' and token != serial[0]: continue
            try:
                result = future.result()
                if kind == 'hours': show(result)
                else:
                    serial[0] += 1
                    for key, value in zip(('Latitude', 'Longitude'), result):
                        values[key].delete(0, 'end'); values[key].insert(0, f'{value:.6f}')
                    show(''); status.configure(text='Device coordinates received. Confirm the time zone, then calculate.')
            except Exception as exc:
                if kind == 'hours': show('')
                status.configure(text=str(exc))
            if kind == 'location': device.configure(state='normal')
        window.after(100, poll)

    def close():
        if closed[0]: return
        closed[0] = True
        cancel_location.set()
        pool.shutdown(wait=False, cancel_futures=True)
        window.destroy()
    window.protocol('WM_DELETE_WINDOW', close)
    def destroyed(event):
        if event.widget == window and not closed[0]:
            closed[0] = True; cancel_location.set()
            pool.shutdown(wait=False, cancel_futures=True)
    window.bind('<Destroy>', destroyed)
    window.after(100, poll)
    return window


def open_correspondences(root):
    if getattr(root, '_book_window', None) is not None and root._book_window.winfo_exists():
        root._book_window.lift(); return root._book_window
    window = tk.Toplevel(root); root._book_window = window
    window.title('Ritual correspondences · Moonlight'); window.geometry('800x700')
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
    for key in ('subject', 'category', 'value', 'source', 'edition', 'page', 'notes'):
        row = ttk.Frame(window); row.pack(fill='x', padx=16, pady=2)
        ttk.Label(row, text=key.title() + (' *' if key in ('subject','category','value','source') else ''), width=12).pack(side='left')
        fields[key] = ttk.Entry(row); fields[key].pack(fill='x', expand=True)
    status = ttk.Label(window, text='* Required. Source may be “Personal notes”. Saved on this device.', wraplength=740); status.pack(pady=8)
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
            field.delete(0,'end'); field.insert(0,book['entries'][editing[0]].get(key,''))
    def new():
        editing[0] = None; listing.selection_clear(0,'end')
        for field in fields.values(): field.delete(0,'end')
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
