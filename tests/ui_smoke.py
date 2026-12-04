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
brief=toolbox_ui.open_brief(root); pump()
button(brief,'Create brief').invoke();pump()
output=next(w for w in children(brief) if isinstance(w,tk.Text))
assert 'WORKING BRIEF' in output.get('1.0','end')
assert 'Moon at the selected instant' in output.get('1.0','end')
assert app.live and app.phase.cget('text')==initial
assert not any(isinstance(w,ttk.Button) and 'location' in w.cget('text').lower() for w in children(brief))
with tempfile.TemporaryDirectory() as folder, patch('toolbox_ui.notebook_path',return_value=Path(folder)/'book.json'):
    book=toolbox_ui.open_correspondences(root);pump()
    fields=[w for w in children(book) if isinstance(w,ttk.Entry)]
    for field,value in zip(fields[1:],['Sun','Planetary sephirah','Personal test value','Personal notes','','','Do not treat this as Kraig’s table']):field.insert(0,value)
    fields[-3].insert(0,'Personal practice')
    fields[-2].insert(0,'Sephirah context')
    fields[-1].set('Personal practice')
    button(book,'Save entry').invoke();pump()
    saved=json.loads((Path(folder)/'book.json').read_text())
    assert saved['entries'][0]['source']=='Personal notes'
    assert saved['entries'][0]['status']=='Personal practice'
    assert saved['entries'][0]['context']=='Sephirah context'
    book.destroy();book=toolbox_ui.open_correspondences(root);pump()
    listing=next(w for w in children(book) if isinstance(w,tk.Listbox));assert listing.size()==1
    listing.selection_set(0);listing.event_generate('<<ListboxSelect>>');pump()
    reopened=[w for w in children(book) if isinstance(w,ttk.Entry)]
    assert reopened[-1].get()=='Personal practice'
    assert reopened[-2].get()=='Sephirah context'
    with patch('toolbox_ui.messagebox.askyesno',return_value=True):button(book,'Delete entry').invoke();pump()
    assert json.loads((Path(folder)/'book.json').read_text())['entries']==[]
    book.destroy()
brief.destroy()
app.close()
print('PASS: Moon opening unchanged, location-free working brief, correspondence save/reopen/delete.')
