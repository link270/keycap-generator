"""Small Tkinter interface for the existing keycap generator. Run: python scripts/ui.py"""
import argparse
from pathlib import Path
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from uuid import uuid4

import export
from ui_model import Document, export_job, parse_fields, preview_job

CHOICES = {
    'legend_mode': ('blank', 'recessed', 'raised', 'multicolor', 'insert', 'window'),
    'construction': ('single', 'split'), 'orientation': ('front', 'upright'),
    'dish_shape': ('cylindrical', 'spherical'), 'corner_shape': ('round', 'chamfered'),
    'stabilizer_axis': ('x', 'y'),
}
GROUPS = {
    'Key & legend': ('row', 'width_u', 'depth_u', 'legend', 'legend_mode', 'construction', 'legend_font',
                     'legend_size', 'legend_width', 'legend_depth', 'legend_height', 'legend_x', 'legend_y', 'orientation'),
    'Shape': ('height', 'top_tilt', 'dish_shape', 'dish_depth', 'corner_shape', 'corner_radius',
              'wall', 'roof', 'base_width', 'base_depth', 'top_width', 'top_depth', 'key_pitch'),
    'Switch fit': ('socket_fit', 'socket_span', 'socket_arm', 'socket_depth', 'stem_diameter', 'stem_bottom',
                   'entry_chamfer', 'stabilizer_spacing', 'stabilizer_axis', 'stabilizer_fit'),
    'Assembly': ('assembly_clearance', 'glue_gap', 'carrier_thickness', 'bridge_width', 'bridge_pitch'),
}


class App:
    def __init__(self, root, config):
        self.root = root
        self.doc = Document(config)
        self.selected = []
        self.changed = set()
        self.loading = False
        self.busy = False
        self.events = queue.Queue()
        self.image = None
        self.saved_states = []
        root.title('Keycap Generator')
        root.geometry('1180x850')
        root.minsize(1020, 760)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.status = tk.StringVar()
        self.profile = tk.StringVar(value=self.profile_label())
        self.output = tk.StringVar(value=str(export.ROOT/'output/ui'))
        self.executable = tk.StringVar()
        self.replace = tk.BooleanVar(value=False)
        self.part = tk.StringVar(value='assembled')
        self.upright = tk.BooleanVar(value=True)
        self.preset = tk.StringVar(value='calibration')
        self.variables = {}
        self.build()
        self.refresh(list(self.doc.resolved())[:1])
        self.poll_id = root.after(100, self.poll)

    def profile_label(self):
        path = self.doc.profile_path
        return path.stem if path.parent == export.ROOT/'configs/profiles' else str(path)

    def button(self, parent, text, command):
        button = ttk.Button(parent, text=text, command=lambda: self.guard(command))
        button.pack(side='left', padx=3, pady=3)
        return button

    def build(self):
        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill='both', expand=True)
        toolbar = ttk.Frame(outer); toolbar.pack(fill='x')
        self.button(toolbar, 'Open configuration…', self.open_config)
        presets = [p.stem for p in (export.ROOT/'configs').glob('*.json')]
        ttk.Combobox(toolbar, textvariable=self.preset, values=presets, state='readonly', width=18).pack(side='left', padx=4)
        self.button(toolbar, 'Load preset', lambda: self.open_config(export.ROOT/'configs'/f'{self.preset.get()}.json'))
        self.button(toolbar, 'Save as…', self.save)
        profiles = ttk.Frame(outer); profiles.pack(fill='x')
        ttk.Label(profiles, text='Profile').pack(side='left', padx=4)
        values = [p.stem for p in (export.ROOT/'configs/profiles').glob('*.json')]
        picker = ttk.Combobox(profiles, textvariable=self.profile, values=values, state='readonly', width=72)
        picker.pack(side='left', fill='x', expand=True, padx=4)
        picker.bind('<<ComboboxSelected>>', lambda _: self.guard(self.change_profile))
        self.button(profiles, 'Custom profile…', self.custom_profile)
        ttk.Label(outer, text='Profiles are approximate. Start with 0.4 mm nozzle / 0.2 mm layers and calibrated MX fit.').pack(anchor='w', pady=5)
        panes = ttk.Panedwindow(outer, orient='horizontal'); panes.pack(fill='both', expand=True)
        left = ttk.Frame(panes); middle = ttk.Frame(panes); right = ttk.Frame(panes)
        panes.add(left, weight=1); panes.add(middle, weight=2); panes.add(right, weight=3)
        ttk.Label(left, text='Keys — Ctrl/Shift selects several').pack(anchor='w')
        treebox = ttk.Frame(left); treebox.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(treebox, show='tree', selectmode='extended', height=19)
        self.tree.column('#0', width=155)
        scroll = ttk.Scrollbar(treebox, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side='left', fill='both', expand=True); scroll.pack(side='right', fill='y')
        self.tree.bind('<<TreeviewSelect>>', self.selection_changed)
        self.count = ttk.Label(left); self.count.pack(anchor='w')
        buttons = ttk.Frame(left); buttons.pack(fill='x')
        self.button(buttons, 'Select all', lambda: self.tree.selection_set(self.tree.get_children()))
        self.button(buttons, 'Duplicate', self.duplicate)
        self.button(left, 'Remove selected', self.remove)
        ttk.Label(middle, text='Edit selected keys; only changed fields are applied.').pack(anchor='w')
        notebook = ttk.Notebook(middle); notebook.pack(fill='both', expand=True)
        for title, fields in GROUPS.items():
            page = ttk.Frame(notebook); notebook.add(page, text=title)
            canvas = tk.Canvas(page, highlightthickness=0, width=340)
            scrollbar = ttk.Scrollbar(page, orient='vertical', command=canvas.yview)
            canvas.configure(yscrollcommand=scrollbar.set)
            canvas.pack(side='left', fill='both', expand=True); scrollbar.pack(side='right', fill='y')
            tab = ttk.Frame(canvas, padding=8)
            window = canvas.create_window(0, 0, window=tab, anchor='nw')
            canvas.bind('<Configure>', lambda event, c=canvas, w=window: c.itemconfigure(w, width=event.width))
            tab.bind('<Configure>', lambda event, c=canvas: c.configure(scrollregion=c.bbox('all')))
            tab.columnconfigure(1, weight=1)
            for row, name in enumerate(fields):
                ttk.Label(tab, text=name.replace('_', ' ')).grid(row=row, column=0, sticky='w', pady=3, padx=(0, 8))
                variable = tk.StringVar()
                self.variables[name] = variable
                variable.trace_add('write', lambda *_, field=name: self.mark_changed(field))
                if name in CHOICES:
                    field = ttk.Combobox(tab, textvariable=variable, values=CHOICES[name], state='readonly', width=18)
                else:
                    field = ttk.Entry(tab, textvariable=variable, width=21)
                field.grid(row=row, column=1, sticky='ew', pady=3)
        edits = ttk.Frame(middle); edits.pack(fill='x')
        self.button(edits, 'Apply edits', self.apply)
        self.button(edits, 'Reset pending edits', self.show_fields)
        ttk.Label(middle, text='Mixed fields show <mixed>. Values are mm, except row,\nkey units, and tilt in degrees. Changes become per-key overrides.').pack(anchor='w', pady=5)
        previewbar = ttk.Frame(right); previewbar.pack(fill='x')
        self.button(previewbar, 'Preview first selected', self.preview)
        self.parts = ttk.Combobox(previewbar, textvariable=self.part, values=['assembled'], state='readonly', width=10)
        self.parts.pack(side='left', padx=3)
        ttk.Checkbutton(right, text='Preview upright assembly (uncheck for print orientation)', variable=self.upright).pack(anchor='w')
        self.preview_label = ttk.Label(right, text='Generate an OpenSCAD preview to inspect a key.', anchor='center')
        self.preview_label.pack(fill='both', expand=True)
        for variable in (self.part, self.upright):
            variable.trace_add('write', lambda *_: self.preview_label.configure(image='', text='View changed - generate a new preview.'))
        ttk.Label(right, text='Preview only: export performs mesh checks.\nMulticolor parts share coordinates; split parts print separately.').pack(anchor='w', pady=5)
        for label, variable, callback in (('Export folder', self.output, self.choose_output), ('OpenSCAD (blank = auto)', self.executable, self.choose_executable)):
            line = ttk.Frame(outer); line.pack(fill='x', pady=2)
            ttk.Label(line, text=label, width=25).pack(side='left')
            ttk.Entry(line, textvariable=variable).pack(side='left', fill='x', expand=True)
            self.button(line, 'Browse…', callback)
        actions = ttk.Frame(outer); actions.pack(fill='x')
        self.button(actions, 'Export selected keys', self.export_selected)
        ttk.Checkbutton(actions, text='Replace matching exports after successful rendering', variable=self.replace).pack(side='left', padx=8)
        self.progress = ttk.Progressbar(actions, mode='indeterminate', length=130); self.progress.pack(side='right')
        ttk.Label(outer, textvariable=self.status, wraplength=1100).pack(anchor='w', pady=4)
        logframe = ttk.Frame(outer); logframe.pack(fill='x')
        self.log = tk.Text(logframe, height=5, wrap='word', state='disabled')
        scroll = ttk.Scrollbar(logframe, command=self.log.yview); self.log.configure(yscrollcommand=scroll.set)
        self.log.pack(side='left', fill='x', expand=True); scroll.pack(side='right', fill='y')

    def guard(self, action):
        try:
            return action()
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            self.status.set(str(exc))
            messagebox.showerror('Check settings', str(exc), parent=self.root)
            return False

    def mark_changed(self, name):
        if not self.loading:
            self.changed.add(name)
            self.root.title('Keycap Generator — unsaved edits')
            self.preview_label.configure(image='', text='Settings changed — generate a new preview.')

    def refresh(self, selected):
        self.loading = True
        for item in self.tree.get_children(): self.tree.delete(item)
        for key in self.doc.resolved(): self.tree.insert('', 'end', iid=key, text=key)
        self.tree.selection_set(selected)
        self.selected = list(selected)
        self.profile.set(self.profile_label())
        self.loading = False
        self.show_fields()

    def show_fields(self):
        self.loading = True
        resolved = self.doc.resolved()
        for name, variable in self.variables.items():
            values = [resolved[key][name] for key in self.selected]
            variable.set(str(values[0]) if values and all(value == values[0] for value in values) else '<mixed>')
        self.changed.clear()
        self.loading = False
        choices = ['assembled']
        if self.selected:
            choices += [p for p in export.export_parts('preview', resolved[self.selected[0]]) if p != 'assembled']
        self.parts.configure(values=choices)
        if self.part.get() not in choices: self.part.set('assembled')
        self.count.configure(text=f'{len(self.selected)} selected / {len(resolved)} keys')
        self.root.title(f'Keycap Generator — {self.doc.path.name}' + (' *' if self.doc.dirty else ''))
        self.preview_label.configure(image='', text='Generate a preview for the current selection.')

    def apply(self):
        if self.changed:
            if not self.selected: raise ValueError('Select a key before editing settings.')
            changes = parse_fields({name: self.variables[name].get() for name in self.changed})
            self.doc.edit(self.selected, changes)
            self.show_fields()
            self.status.set('Edits applied. Save as a configuration to keep them.')
        return True

    def selection_changed(self, _=None):
        if self.loading: return
        if self.busy:
            if list(self.tree.selection()) != self.selected:
                self.tree.selection_set(self.selected)
            return
        selected = list(self.tree.selection())
        if selected == self.selected: return
        if not self.guard(self.apply):
            self.tree.selection_set(self.selected)
            return
        self.selected = selected
        self.show_fields()

    def save(self):
        self.apply()
        path = filedialog.asksaveasfilename(parent=self.root, title='Save configuration', defaultextension='.json',
                                          initialfile=self.doc.path.stem+'-custom.json', filetypes=[('JSON configuration', '*.json')])
        if not path: return False
        self.doc.save(path)
        self.show_fields()
        self.status.set(f'Saved {path}')
        return True

    def may_discard(self):
        if not (self.doc.dirty or self.changed): return True
        answer = messagebox.askyesnocancel('Unsaved settings', 'Save your changes before continuing?', parent=self.root)
        if answer is None: return False
        return self.save() if answer else True

    def open_config(self, path=None):
        if not self.may_discard(): return
        path = path or filedialog.askopenfilename(parent=self.root, filetypes=[('JSON configuration', '*.json')])
        if not path: return
        document = Document(path)
        self.doc = document
        self.refresh(list(document.resolved())[:1])
        self.status.set(f'Loaded {path}')

    def change_profile(self):
        try:
            self.apply()
            self.doc.change_profile(export.resolve_profile(self.profile.get()))
        finally:
            self.profile.set(self.profile_label())
        self.show_fields()
        self.status.set('Profile changed. Batch and per-key overrides retain precedence.')

    def custom_profile(self):
        path = filedialog.askopenfilename(parent=self.root, title='Choose profile JSON', filetypes=[('JSON profile', '*.json')])
        if path:
            self.profile.set(path)
            self.change_profile()

    def duplicate(self):
        self.apply()
        if len(self.selected) != 1: raise ValueError('Select exactly one key to duplicate.')
        name = simpledialog.askstring('Duplicate key', 'New key ID (lowercase letters, numbers, hyphens, underscores):', parent=self.root)
        if name:
            self.doc.duplicate(self.selected[0], name)
            self.refresh([name])

    def remove(self):
        self.apply()
        if not self.selected: raise ValueError('Select keys to remove.')
        self.doc.remove(self.selected)
        self.refresh(list(self.doc.resolved())[:1])

    def choose_output(self):
        path = filedialog.askdirectory(parent=self.root, title='Export destination')
        if path: self.output.set(path)

    def choose_executable(self):
        path = filedialog.askopenfilename(parent=self.root, title='OpenSCAD executable (openscad.com on Windows)')
        if path: self.executable.set(path)

    def job_inputs(self):
        self.apply()
        if not self.selected: raise ValueError('Select at least one key.')
        executable = export.find_openscad(self.executable.get().strip() or None)
        folder = export.ROOT/'work/ui'/uuid4().hex
        config = self.doc.snapshot(folder)
        return executable, folder, config

    def preview(self):
        executable, folder, _ = self.job_inputs()
        params = self.doc.resolved()[self.selected[0]]
        part, upright = self.part.get(), self.upright.get()
        destination = folder/'preview.png'
        def work(emit):
            emit(preview_job(params, part, upright, destination, executable))
            return destination
        self.start_job('Preview', work)

    def export_selected(self):
        if not self.output.get().strip(): raise ValueError('Choose an export destination.')
        executable, _, config = self.job_inputs()
        ids, output, replace = list(self.selected), Path(self.output.get()).resolve(), self.replace.get()
        def work(emit):
            export_job(config, ids, output, executable, replace, emit)
            return output
        self.start_job('Export', work)

    def widgets(self, parent):
        for child in parent.winfo_children():
            yield child
            yield from self.widgets(child)

    def start_job(self, kind, work):
        self.busy = True
        self.saved_states = []
        for widget in self.widgets(self.root):
            if 'state' in widget.keys():
                self.saved_states.append((widget, str(widget.cget('state'))))
                widget.configure(state='disabled')
        self.progress.start(12)
        self.status.set(f'{kind} running…')
        def run():
            try:
                result = work(lambda line: self.events.put(('log', line)))
                self.events.put(('done', (kind, result, None)))
            except Exception as exc:
                self.events.put(('done', (kind, None, str(exc))))
        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        try:
            while True:
                event, value = self.events.get_nowait()
                if event == 'log':
                    self.log.configure(state='normal'); self.log.insert('end', value+'\n')
                    self.log.see('end'); self.log.configure(state='disabled')
                    if value.startswith('Rendering '): self.status.set(value)
                else:
                    kind, result, error = value
                    self.progress.stop()
                    for widget, state in self.saved_states: widget.configure(state=state)
                    self.busy = False
                    if error:
                        self.status.set(error)
                        messagebox.showerror(f'{kind} failed', error, parent=self.root)
                    elif kind == 'Preview':
                        try:
                            self.image = tk.PhotoImage(file=str(result))
                            width, height = self.preview_label.winfo_width(), self.preview_label.winfo_height()
                            if width > 1 and height > 1:
                                factor = max(1, (self.image.width()+width-1)//width, (self.image.height()+height-1)//height)
                                self.image = self.image.subsample(factor)
                            self.preview_label.configure(image=self.image, text='')
                            self.status.set('Preview ready. Export to perform mesh checks; physical fit remains unverified.')
                        except tk.TclError as exc:
                            self.status.set(f'Could not display preview: {exc}')
                    else:
                        self.status.set(f'Export complete: {result}. Inspect slicer toolpaths before printing.')
        except queue.Empty:
            pass
        self.poll_id = self.root.after(100, self.poll)

    def close(self):
        if self.busy:
            messagebox.showinfo('Operation running', 'Please wait for the current operation to finish before closing.', parent=self.root)
        elif self.guard(self.may_discard):
            self.root.after_cancel(self.poll_id)
            self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=export.ROOT/'configs/calibration.json')
    args = parser.parse_args()
    root = tk.Tk()
    try:
        App(root, args.config)
    except (ValueError, OSError) as exc:
        messagebox.showerror('Cannot open configuration', str(exc), parent=root)
        root.destroy()
        return 1
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
