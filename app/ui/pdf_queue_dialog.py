"""Lista de planillas agregadas y acciones para preparar un PDF unificado."""
import tkinter as tk
from tkinter import messagebox, ttk


class PdfQueueDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title('Cola de PDFs')
        self.geometry('780x500')
        self.minsize(640, 420)
        self.transient(app)
        panel = ttk.Frame(self, padding=16)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='Cola de PDFs', style='Title.TLabel').pack(anchor='w')
        ttk.Label(panel, text='Cada elemento conserva los datos y la firma del momento en que lo agregaste.',
                  wraplength=700).pack(anchor='w', pady=(8, 12))
        table = ttk.Frame(panel)
        table.pack(fill='both', expand=True)
        self.list = ttk.Treeview(table, columns=('order', 'title', 'pages'), show='headings', selectmode='browse')
        for key, title, width in [('order', 'Orden', 55), ('title', 'Planilla', 510), ('pages', 'Páginas', 75)]:
            self.list.heading(key, text=title)
            self.list.column(key, width=width, stretch=key == 'title', anchor='w' if key == 'title' else 'center')
        scroll = ttk.Scrollbar(table, command=self.list.yview)
        scroll.pack(side='right', fill='y')
        self.list.configure(yscrollcommand=scroll.set)
        self.list.pack(fill='both', expand=True)
        self.list.bind('<<TreeviewSelect>>', lambda _: self.update_buttons())
        self.summary = ttk.Label(panel)
        self.summary.pack(anchor='w', pady=10)
        self.compact = tk.BooleanVar(value=app.compact_queue)
        self.compact_button = ttk.Checkbutton(panel,
                        text='Ahorrar hojas: combinar medias páginas y completar con SAMO en blanco',
                        underline=1, variable=self.compact, command=self.update_compact)
        self.compact_button.pack(anchor='w', pady=(0, 10))
        actions = ttk.Frame(panel)
        actions.pack(fill='x')
        self.up = ttk.Button(actions, text='Subir', underline=0, command=lambda: self.move(-1))
        self.down = ttk.Button(actions, text='Bajar', underline=0, command=lambda: self.move(1))
        self.remove_button = ttk.Button(actions, text='Quitar', underline=0, command=self.remove)
        self.clear_button = ttk.Button(actions, text='Vaciar cola', underline=0, command=self.clear)
        self.view_button = ttk.Button(actions, text='Abrir PDF unificado', underline=0,
                                      command=app.open_queue_pdf, style='Primary.TButton')
        for button in (self.up, self.down, self.remove_button, self.clear_button):
            button.pack(side='left', padx=(0, 6))
        self.view_button.pack(side='right')
        ttk.Label(panel, text='Alt+S: subir · Alt+B: bajar · Alt+Q: quitar · Alt+V: vaciar cola\n'
                  'Alt+A: abrir PDF unificado · Alt+H: ahorrar hojas · Esc: cerrar\n'
                  'También: Alt+↑/↓, Supr, Ctrl+Shift+Supr y Ctrl+Enter · ↑/↓: seleccionar',
                  wraplength=700).pack(anchor='w', pady=(12, 0))
        for key, button in (('s', self.up), ('b', self.down), ('q', self.remove_button),
                            ('v', self.clear_button), ('a', self.view_button), ('h', self.compact_button)):
            for letter in (key, key.upper()):
                self.bind(f'<Alt-{letter}>', lambda event, target=button: self.invoke_shortcut(target))
        for sequence, button in (('<Alt-Up>', self.up), ('<Alt-Down>', self.down),
                                 ('<Delete>', self.remove_button),
                                 ('<Control-Shift-Delete>', self.clear_button),
                                 ('<Control-Return>', self.view_button),
                                 ('<Control-KP_Enter>', self.view_button)):
            self.bind(sequence, lambda event, target=button: self.invoke_shortcut(target))
        self.bind('<Escape>', self.close)
        self.refresh()

    def invoke_shortcut(self, button):
        # Usar el botón respeta su estado deshabilitado y las confirmaciones.
        button.invoke()
        return 'break'

    def close(self, _event=None):
        self.destroy()
        return 'break'

    def selected(self):
        selection = self.list.selection()
        return int(selection[0]) if selection else None

    def update_compact(self):
        self.app.compact_queue = self.compact.get()

    def refresh(self, selected=None):
        if selected is None:
            selected = self.selected()
        self.list.delete(*self.list.get_children())
        for index, item in enumerate(self.app.pdf_queue.items):
            self.list.insert('', 'end', iid=str(index), values=(index + 1, item.title, item.pages))
        count = len(self.app.pdf_queue.items)
        if count:
            index = min(selected if selected is not None else 0, count - 1)
            self.list.selection_set(str(index))
            self.list.focus(str(index))
            self.list.see(str(index))
        self.summary.configure(text=f'{count} planillas · {self.app.pdf_queue.page_count} páginas de origen')
        self.update_buttons()

    def update_buttons(self):
        index = self.selected()
        count = len(self.app.pdf_queue.items)
        for button, enabled in [(self.up, index is not None and index > 0),
                                (self.down, index is not None and index < count - 1),
                                (self.remove_button, index is not None),
                                (self.clear_button, count > 0), (self.view_button, count > 0)]:
            button.configure(state='normal' if enabled else 'disabled')

    def change(self, action):
        try:
            selected = action()
        except Exception as exc:
            messagebox.showerror('No se pudo actualizar la cola', str(exc), parent=self)
            return
        self.app.refresh_queue_controls()
        self.refresh(selected)

    def remove(self):
        index = self.selected()
        if index is not None:
            self.change(lambda: self.app.pdf_queue.remove(index))

    def move(self, offset):
        index = self.selected()
        if index is not None:
            self.change(lambda: self.app.pdf_queue.move(index, offset))

    def clear(self):
        if self.app.pdf_queue.items and messagebox.askyesno('Vaciar cola',
                '¿Quitar todas las planillas de la cola?', parent=self):
            self.change(self.app.pdf_queue.clear)
