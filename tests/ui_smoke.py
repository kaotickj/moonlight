import sys, time, tempfile, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
import desktop
import toolbox_ui
import tkinter as tk
from tkinter import ttk

def children(widget):
    result=[]
    for child in widget.winfo_children():
        result.append(child); result.extend(children(child))
    return result

def button(window, text):
    return next(w for w in children(window) if isinstance(w,ttk.Button) and w.cget('text')==text)

def pump(seconds=.4):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        root.update(); time.sleep(.02)

root=tk.Tk(); app=desktop.Moonlight(root); pump()
assert app.result and app.live
initial=app.phase.cget('text')
hours=toolbox_ui.open_hours(root); pump()
entries=[w for w in children(hours) if isinstance(w,ttk.Entry)]
for field,value in zip(entries,['40.7128','-74.006','America/New_York','2026-03-07']):
    field.delete(0,'end');field.insert(0,value)
button(hours,'Calculate date').invoke();pump(1)
output=next(w for w in children(hours) if isinstance(w,tk.Text))
assert '-0500' in output.get('1.0','end') and '-0400' in output.get('1.0','end')
assert app.live and app.phase.cget('text')==initial
entries[0].delete(0,'end');entries[0].insert(0,'bad');button(hours,'Calculate now').invoke();pump()
assert output.get('1.0','end').strip()==''
with patch('toolbox_ui.device_location.locate',return_value=(35.4,-84.6)),patch('toolbox_ui.messagebox.askokcancel',return_value=True):
    button(hours,'Use device location').invoke();pump()
assert entries[0].get()=='35.400000'
assert entries[2].get()=='America/New_York'
assert str(button(hours,'Use device location').cget('state'))=='normal'
with tempfile.TemporaryDirectory() as folder, patch('toolbox_ui.notebook_path',return_value=Path(folder)/'book.json'):
    book=toolbox_ui.open_correspondences(root);pump()
    fields=[w for w in children(book) if isinstance(w,ttk.Entry)]
    for field,value in zip(fields[1:],['Sun','Planetary sephirah','Personal test value','Personal notes','','','Do not treat this as Kraig’s table']):field.insert(0,value)
    button(book,'Save entry').invoke();pump()
    saved=json.loads((Path(folder)/'book.json').read_text())
    assert saved['entries'][0]['source']=='Personal notes'
    book.destroy();book=toolbox_ui.open_correspondences(root);pump()
    listing=next(w for w in children(book) if isinstance(w,tk.Listbox));assert listing.size()==1
    listing.selection_set(0);listing.event_generate('<<ListboxSelect>>');pump()
    with patch('toolbox_ui.messagebox.askyesno',return_value=True):button(book,'Delete entry').invoke();pump()
    assert json.loads((Path(folder)/'book.json').read_text())['entries']==[]
    book.destroy()
hours.event_generate('<<Close>>')
# Invoke the window close handler to shut down worker threads.
root.tk.call(hours.protocol('WM_DELETE_WINDOW'))
app.close()
print('PASS: Moon opening screen, hours/date/DST, invalid input, device/manual controls, time-zone retention, correspondence save/reopen/delete.')
