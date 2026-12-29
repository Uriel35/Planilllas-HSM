"""Visor PDF integrado con navegación, zoom y desplazamiento independiente."""
import tkinter as tk
from tkinter import ttk
from collections import OrderedDict

from app.ui.platform_support import UI_FONT, wheel_events

import pymupdf as fitz


class PdfPreview(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=(20, 20), style='Preview.TFrame')
        self.document = None
        self.images = {}
        self.cache = OrderedDict()
        self.cache_pixels = 0
        self.layout = []
        self.visible_job = None
        self.layout_key = None
        self.zoom = 1.0
        self.render_job = None
        ttk.Label(self, text='DOCUMENTO', style='Preview.TLabel', font=(UI_FONT, 9, 'bold')).pack(anchor='w', pady=(0, 6))
        ttk.Label(self, text='Vista previa', style='PreviewTitle.TLabel').pack(anchor='w')
        toolbar = ttk.Frame(self, style='Preview.TFrame')
        toolbar.pack(fill='x', pady=10)
        self.page_label = ttk.Label(toolbar, text='Sin planilla', width=14, anchor='w', style='Preview.TLabel')
        self.page_label.pack(side='top', anchor='w', pady=(0, 6))
        ttk.Button(toolbar, text='−', width=3, command=lambda: self.change_zoom(0.8)).pack(side='left')
        ttk.Button(toolbar, text='+', width=3, command=lambda: self.change_zoom(1.25)).pack(side='left')
        ttk.Button(toolbar, text='Ajustar', command=self.fit_width).pack(side='left', padx=6)
        self.info = ttk.Label(self, text='Seleccioná una planilla.', wraplength=420, style='Preview.TLabel')
        self.info.pack(fill='x', pady=(0, 10))
        self.bind('<Configure>', lambda event: self.info.configure(wraplength=max(120, event.width - 28)))
        area = ttk.Frame(self)
        area.pack(fill='both', expand=True)
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(area, background='#dce5ec', highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky='nsew')
        vertical = ttk.Scrollbar(area, orient='vertical', command=self.canvas.yview)
        vertical.grid(row=0, column=1, sticky='ns')
        horizontal = ttk.Scrollbar(area, orient='horizontal', command=self.canvas.xview)
        horizontal.grid(row=1, column=0, sticky='ew')
        self.vertical = vertical
        self.canvas.configure(yscrollcommand=self.on_scroll, xscrollcommand=horizontal.set)
        self.canvas.bind('<Configure>', self.schedule_render)
        for event in wheel_events(self):
            self.canvas.bind(event, self.scroll)

    def scroll(self, event):
        direction = -1 if event.num == 4 or getattr(event, 'delta', 0) > 0 else 1
        self.canvas.yview_scroll(direction * 3, 'units')
        return 'break'

    def load(self, data, message, reset=False):
        document = fitz.open(stream=data, filetype='pdf')
        if self.document:
            self.document.close()
        self.document = document
        self.cache.clear()
        self.cache_pixels = 0
        self.layout_key = None
        self.page_sizes = [(page.rect.width, page.rect.height) for page in document]
        if reset:
            self.zoom = 1.0
            self.canvas.yview_moveto(0)
            self.canvas.xview_moveto(0)
        self.info.configure(text=message)
        self.render()

    def schedule_render(self, _event=None):
        if self.render_job:
            self.after_cancel(self.render_job)
        self.render_job = self.after(150, self.render)

    def render(self):
        if self.render_job:
            self.after_cancel(self.render_job)
        self.render_job = None
        if self.document is None:
            return
        width = max(200, self.canvas.winfo_width() - 24)
        # Una escala común conserva las proporciones entre páginas de distinto tamaño.
        widest = max(size[0] for size in self.page_sizes)
        scale = min(3.0, width / widest * self.zoom)
        layout_key = (width, scale)
        if self.layout_key == layout_key:
            self.render_visible()
            return
        self.layout_key = layout_key
        self.scale = scale
        position = self.canvas.yview()[0]
        self.canvas.delete('all')
        self.images = {}
        self.layout = []
        top = 12
        content_width = max(width, round(widest * scale))
        for page_width, page_height in self.page_sizes:
            height = round(page_height * scale)
            left = 12 + (content_width - round(page_width * scale)) // 2
            item = self.canvas.create_image(left, top, anchor='nw')
            self.layout.append((top, top + height, item))
            top += height + 20
        self.canvas.configure(scrollregion=(0, 0, content_width + 24, top))
        self.canvas.yview_moveto(position)
        count = len(self.document)
        self.page_label.configure(text=f'{count} página' if count == 1 else f'{count} páginas')
        self.render_visible()

    def on_scroll(self, first, last):
        self.vertical.set(first, last)
        if self.visible_job is None:
            self.visible_job = self.after_idle(self.render_visible)

    def render_visible(self):
        if self.visible_job is not None:
            self.after_cancel(self.visible_job)
            self.visible_job = None
        if self.document is None or not self.layout:
            return
        top = self.canvas.canvasy(0)
        bottom = top + max(1, self.canvas.winfo_height())
        visible = {index for index, (start, end, _) in enumerate(self.layout)
                   if end >= top - 100 and start <= bottom + 100}
        for index in set(self.images) - visible:
            self.canvas.itemconfigure(self.layout[index][2], image='')
            del self.images[index]
        for index in sorted(visible):
            if index in self.images:
                continue
            key = (index, self.scale)
            cached = self.cache.pop(key, None)
            if cached is None:
                pixmap = self.document[index].get_pixmap(matrix=fitz.Matrix(self.scale, self.scale), alpha=False)
                image = tk.PhotoImage(master=self, data=pixmap.tobytes('ppm'))
                pixels = pixmap.width * pixmap.height
                cached = (image, pixels)
                self.cache_pixels += pixels
            self.cache[key] = cached
            self.images[index] = cached[0]
            self.canvas.itemconfigure(self.layout[index][2], image=cached[0])
            # Aproximadamente 48 MB de imágenes RGBA, más las páginas visibles.
            while self.cache and (self.cache_pixels > 12_000_000 or len(self.cache) > 6):
                _, (_, pixels) = self.cache.popitem(last=False)
                self.cache_pixels -= pixels

    def change_zoom(self, factor):
        self.zoom = min(3.0, max(0.5, self.zoom * factor))
        self.render()

    def fit_width(self):
        self.zoom = 1.0
        self.render()

    def destroy(self):
        if self.render_job:
            self.after_cancel(self.render_job)
        if self.visible_job:
            self.after_cancel(self.visible_job)
        if self.document:
            self.document.close()
        super().destroy()
