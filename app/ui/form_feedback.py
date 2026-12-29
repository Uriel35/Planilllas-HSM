"""Mensajes junto a los campos y navegación al primer problema del formulario."""
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace


class FormFeedback:
    def __init__(self, app):
        self.app = app
        self.job = None
        self.traces = {}
        self.targets = {}
        self.hints = {}
        self.wrapped = set()
        self.containers = {}
        self.issues = []
        self.attach()

    def attach(self):
        self.wrapped = {widget for widget in self.wrapped if widget.winfo_exists()}
        self.containers = {widget: frame for widget, frame in self.containers.items() if widget.winfo_exists()}
        self.targets = {key: widget for key, widget in self.targets.items() if widget.winfo_exists()}
        self.hints = {key: [hint for hint in hints if hint.winfo_exists()] for key, hints in self.hints.items()}
        controls = dict(self.app.controls)
        for key, parts in self.app.name_parts.items():
            for part, control in parts.items():
                controls[f'{key}:{part}'] = control
        variables = {}
        for key, control in controls.items():
            if isinstance(control, tk.Variable):
                variables.setdefault(str(control), []).append(key)
                if str(control) not in self.traces:
                    self.traces[str(control)] = (control, control.trace_add('write', self.changed))
        for name in set(self.traces) - set(variables):
            control, token = self.traces.pop(name)
            control.trace_remove('write', token)

        def visit(parent):
            for widget in list(parent.winfo_children()):
                if isinstance(widget, (ttk.Entry, tk.Entry, tk.Text, ttk.Radiobutton)):
                    keys = ([key for key, control in controls.items() if control is widget]
                            if isinstance(widget, tk.Text) else
                            variables.get(str(widget.cget('variable' if isinstance(widget, ttk.Radiobutton)
                                                         else 'textvariable')), []))
                    if keys:
                        for key in keys:
                            self.targets[key] = widget
                            if ':' in key and key.rsplit(':', 1)[1] in ('surname', 'given_names'):
                                self.targets[key.rsplit(':', 1)[0]] = widget
                        if widget not in self.wrapped:
                            self.wrapped.add(widget)
                            if isinstance(widget, tk.Text):
                                widget.edit_modified(False)
                                widget.bind('<<Modified>>', self.text_changed, add='+')
                            if not isinstance(widget, ttk.Radiobutton):
                                self.add_hint(widget, keys)
                            elif widget.master not in self.wrapped:
                                self.wrapped.add(widget.master)
                                self.add_hint(widget.master, keys)
                visit(widget)
        visit(self.app.form)

    def add_hint(self, widget, keys):
        # Un contenedor en el mismo padre conserva la geometría y el orden de Tab.
        manager = widget.winfo_manager()
        if manager not in ('grid', 'pack'):
            return
        options = widget.grid_info() if manager == 'grid' else widget.pack_info()
        options.pop('in', None)
        frame = ttk.Frame(widget.master)
        if manager == 'grid':
            widget.grid_forget()
            frame.grid(**options)
        else:
            # Solo entradas empaquetadas al final (código/IUA); mantener su posición.
            siblings = widget.master.pack_slaves()
            index = siblings.index(widget)
            if index + 1 < len(siblings):
                options['before'] = siblings[index + 1]
            widget.pack_forget()
            frame.pack(**options)
        frame.columnconfigure(0, weight=1)
        widget.grid(in_=frame, row=0, column=0, sticky='ew')
        # El widget sigue siendo hermano del contenedor en la jerarquía Tk.
        # Levantarlo evita que el fondo del contenedor tape la entrada.
        widget.lift(frame)
        self.containers[widget] = frame
        hint = ttk.Label(frame, wraplength=180, justify='left')
        frame.bind('<Configure>', lambda event: hint.configure(wraplength=max(80, event.width - 4)))
        hint.grid(row=1, column=0, sticky='w', pady=(2, 0))
        hint.grid_remove()
        for key in keys:
            self.hints.setdefault(key, []).append(hint)
            if ':' in key and key.rsplit(':', 1)[1] in ('surname', 'given_names'):
                self.hints.setdefault(key.rsplit(':', 1)[0], []).append(hint)

    def text_changed(self, event):
        if event.widget.edit_modified():
            event.widget.edit_modified(False)
            self.changed()

    def changed(self, *_):
        if self.app.reset_snapshot is not None:
            self.app.reset_edited = True
        self.schedule()

    def schedule(self):
        if self.job is not None:
            self.app.after_cancel(self.job)
        self.job = self.app.after(250, self.refresh)

    def refresh(self):
        if self.job is not None:
            self.app.after_cancel(self.job)
            self.job = None
        self.app.update_patient_header()
        self.issues = self.app.validate_form()
        for hints in self.hints.values():
            for hint in hints:
                if hint.winfo_exists():
                    hint.grid_remove()
        for issue in self.issues:
            for hint in self.hints.get(issue.key, ()):
                if hint.winfo_exists():
                    hint.configure(text=('Error: ' if issue.level == 'error' else 'Aviso: ') + issue.message,
                                   foreground='#b42318' if issue.level == 'error' else '#805400')
                    hint.grid()
        errors = sum(issue.level == 'error' for issue in self.issues)
        warnings = len(self.issues) - errors
        self.app.validation_summary.configure(
            text=(f'{errors} error(es) · {warnings} aviso(s) · Ir al primero' if self.issues else
                  'Sin errores de formato'),
            state='normal' if self.issues else 'disabled')
        return self.issues

    def focus_first(self, errors_only=False):
        for issue in sorted(self.issues, key=lambda item: item.level != 'error'):
            if errors_only and issue.level != 'error':
                continue
            widget = self.targets.get(issue.key)
            if widget is None or not widget.winfo_exists():
                continue
            # Revelar una pestaña SAMO antes de desplazar el formulario.
            child = widget
            while child.master is not self.app.form and child.master is not None:
                if isinstance(child.master, ttk.Notebook):
                    child.master.select(child)
                child = child.master
            # El mensaje puede ocupar varias líneas y reducir el área visible.
            self.app.status.configure(text=issue.message)
            widget.focus_set()
            self.app.reveal_field(SimpleNamespace(widget=widget), center=True)
            return

    def close(self):
        if self.job is not None:
            self.app.after_cancel(self.job)
            self.job = None
        for control, token in self.traces.values():
            control.trace_remove('write', token)
        self.traces.clear()
