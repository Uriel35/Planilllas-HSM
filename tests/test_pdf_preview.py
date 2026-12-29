"""El coste de rasterizar depende de las páginas visibles, no del tamaño de la cola."""
import os
import tkinter as tk
import unittest
from unittest.mock import patch

import pymupdf as fitz
from app.ui.pdf_preview import PdfPreview


class PreviewTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            if os.environ.get('REQUIRE_GUI_TESTS') == '1':
                raise
            self.skipTest(str(exc))
        self.addCleanup(self.root.destroy)
        self.root.geometry('700x650')
        self.preview = PdfPreview(self.root)
        self.preview.pack(fill='both', expand=True)
        self.root.update_idletasks()

    def test_large_document_scroll_cache_zoom_and_reload(self):
        with fitz.open() as doc:
            for index in range(80):
                doc.new_page(width=400 if index % 2 else 500, height=650)
            data = doc.tobytes()
        rendered = []
        original = fitz.Page.get_pixmap

        def record(page, *args, **kwargs):
            rendered.append(page.number)
            return original(page, *args, **kwargs)

        with patch.object(fitz.Page, 'get_pixmap', record):
            self.preview.load(data, 'Prueba', reset=True)
            self.root.update_idletasks()
            self.assertLessEqual(len(rendered), 3)
            first = len(rendered)
            self.preview.render()
            self.assertEqual(len(rendered), first)
            self.preview.canvas.yview_moveto(0.04)
            self.root.update_idletasks()
            self.assertGreater(len(rendered), first)
            cached = len(rendered)
            self.preview.canvas.yview_moveto(0)
            self.root.update_idletasks()
            self.assertEqual(len(rendered), cached)
            self.preview.change_zoom(1.25)
            self.root.update_idletasks()
            self.assertGreater(len(rendered), cached)
            self.assertLessEqual(len(self.preview.images), 3)
            self.assertLessEqual(self.preview.cache_pixels, 12_000_000)
            self.preview.load(data, 'Otro documento', reset=True)
            self.assertIn(0, self.preview.images)
            self.assertTrue(all(key[1] == self.preview.scale for key in self.preview.cache))
