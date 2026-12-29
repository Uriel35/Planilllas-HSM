"""Construye todos los formularios con datos sintéticos en una pantalla real."""
import os
from pathlib import Path
import tempfile
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import application
from app.services.pdf_queue import PdfQueue
import pymupdf as fitz


class ApplicationGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            root = tk.Tk()
            root.destroy()
        except tk.TclError as exc:
            if os.environ.get('REQUIRE_GUI_TESTS') == '1':
                raise
            raise unittest.SkipTest(f'Sin pantalla Tk: {exc}')

    def test_all_forms_and_preview(self):
        profile = {'surname': 'Prueba', 'given_names': 'Windows', 'signature_png': ''}
        dialog = SimpleNamespace(result=('test', {'test': profile}))
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            with patch.object(application, 'SESSION_FILE', folder / 'session.json'), \
                    patch.object(application, 'PROFILES_FILE', folder / 'profiles.json'), \
                    patch.object(application, 'OUTPUT_PDF', folder / 'salida.pdf'), \
                    patch.object(application, 'QUEUE_FILE', folder / 'cola.json'), \
                    patch.object(application, 'QUEUE_PDF', folder / 'cola.pdf'), \
                    patch.object(application, 'ensure_runtime_directories'), \
                    patch.object(application, 'ProfessionalDialog', return_value=dialog), \
                    patch.object(application.messagebox, 'showerror', side_effect=AssertionError('Error en la interfaz')):
                app = application.App()
                try:
                    for index, name in enumerate(app.visible):
                        with self.subTest(template=name):
                            app.listbox.selection_clear(0, 'end')
                            app.listbox.selection_set(index)
                            app.select_template()
                            app.update_idletasks()
                            self.assertEqual(app.current, name)
                            self.assertTrue(app.controls)
                            self.assertTrue(app.preview.images)
                            self.check_form_tab_order(app)
                            app.add_button.invoke()
                            self.assertEqual(len(app.pdf_queue.items), index + 1)
                            self.assertEqual(app.pdf_queue.items[-1].title, name)
                    snapshots = app.pdf_queue.items
                    app.reset_data()
                    self.assertEqual(app.pdf_queue.items, snapshots)
                    self.assertEqual(PdfQueue(folder / 'cola.json').items, snapshots)
                    app.show_pdf_queue()
                    app.queue_dialog.list.selection_set('1')
                    app.queue_dialog.update_buttons()
                    app.queue_dialog.up.invoke()
                    self.assertEqual(app.pdf_queue.items[0], snapshots[1])
                    app.queue_dialog.remove_button.invoke()
                    self.assertEqual(len(app.pdf_queue.items), len(snapshots) - 1)
                    # El recuento de páginas originales requiere desactivar el ahorro de hojas.
                    if app.queue_dialog.compact.get():
                        app.queue_dialog.compact_button.invoke()
                    with patch.object(app, 'open_pdf') as open_pdf:
                        app.queue_dialog.view_button.invoke()
                        open_pdf.assert_called_once_with(folder / 'cola.pdf')
                    with fitz.open(folder / 'cola.pdf') as doc:
                        self.assertEqual(len(doc), app.pdf_queue.page_count)
                    self.assertEqual(app.preview_key, 'pdf_queue')
                    self.assertTrue(app.persist_session())
                finally:
                    app.destroy()

    def check_form_tab_order(self, app):
        app.update()
        ordered = app.form_focus_order()
        self.assertTrue(ordered)
        # Un aviso vuelve a modificar geometría y apilamiento: el recorrido
        # debe seguir las posiciones visibles y excluir pestañas ocultas.
        app.feedback.attach()
        app.feedback.refresh()
        app.update()
        ordered = app.form_focus_order()
        positions = [(widget.winfo_rooty(), widget.winfo_rootx()) for widget in ordered]
        self.assertEqual(positions, sorted(positions))
        with patch.object(app, 'persist_session', return_value=True) as save:
            for first, second in zip(ordered, ordered[1:]):
                self.assertTrue(first.bind('<Tab>'))
                self.assertTrue(second.bind('<Shift-Tab>'))
                with patch.object(second, 'focus_set') as focus:
                    self.assertEqual(app.move_focus(SimpleNamespace(widget=first)), 'break')
                    focus.assert_called_once_with()
                with patch.object(first, 'focus_set') as focus:
                    self.assertEqual(app.move_focus(SimpleNamespace(widget=second), True), 'break')
                    focus.assert_called_once_with()
            if len(ordered) > 1:
                self.assertTrue(save.called)
