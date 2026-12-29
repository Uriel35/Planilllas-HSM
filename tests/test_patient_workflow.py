"""Flujos de paciente y avisos con datos sintéticos, sin tocar los datos locales."""
from contextlib import contextmanager, ExitStack
import copy
import os
from pathlib import Path
import tempfile
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import application
from app.services.session_storage import load_session


@contextmanager
def test_app():
    with tempfile.TemporaryDirectory() as folder, ExitStack() as stack:
        folder = Path(folder)
        for key in ('SESSION_FILE', 'PROFILES_FILE', 'QUEUE_FILE', 'OUTPUT_PDF', 'QUEUE_PDF'):
            stack.enter_context(patch.object(application, key, folder / key.lower()))
        stack.enter_context(patch.object(application, 'ensure_runtime_directories'))
        profile = {'surname': 'Profesional', 'given_names': 'Prueba', 'signature_png': ''}
        stack.enter_context(patch.object(application, 'ProfessionalDialog', return_value=
            SimpleNamespace(result=('test', {'test': profile}))))
        stack.enter_context(patch.object(application.messagebox, 'showerror',
                                        side_effect=AssertionError('Error inesperado en la interfaz')))
        app = application.App()
        try:
            yield app, folder
        finally:
            app.destroy()


def select(app, name):
    app.listbox.selection_clear(0, 'end')
    app.listbox.selection_set(app.visible.index(name))
    app.select_template()
    app.update_idletasks()


class PatientWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            root = tk.Tk()
            root.destroy()
        except tk.TclError as exc:
            if os.environ.get('REQUIRE_GUI_TESTS') == '1':
                raise
            raise unittest.SkipTest(str(exc))

    def test_tuberculosis_exports_other_detail_and_clinical_summary(self):
        import pymupdf as fitz

        with test_app() as (app, folder):
            select(app, 'Tuberculosis')
            self.assertNotIn('sello', app.controls)
            app.controls['otro_antecedente'].set(True)
            app.controls['otro_antecedente_detalle'].set('Aclaración de prueba')
            app.controls['resumen_historia_clinica'].insert('1.0', 'Primera línea\nSegunda línea')
            app.save_pdf()
            with fitz.open(folder / 'output_pdf') as pdf:
                self.assertEqual(len(pdf), 1)
                text = pdf[0].get_text()
                for value in ('Aclaración de prueba', 'Resumen de historia clínica',
                              'Primera línea', 'Segunda línea'):
                    self.assertIn(value, text)

    def test_samo_free_text_mode_restore_extra_tabs_and_reset(self):
        from app.forms import samo_fields as samo
        with test_app() as (app, _):
            select(app, samo.TEMPLATE)
            app.controls['solicitudes'].set('Hemograma')
            text = app.controls['texto_libre']
            text.insert('1.0', 'Consulta por Dermatología; traer estudios.')
            app.controls['solicitudes_texto_libre'].set(True)
            app.controls['ubicacion'].set('Dermatología')
            app.update_idletasks()
            self.assertTrue(text.winfo_ismapped())
            app.samo_form.add_order()
            app.controls['samo_2:solicitudes'].set('Urea')
            app.controls['samo_2:ubicacion'].set('Neumotisiología')
            app.persist_session()
            select(app, 'Tuberculosis')
            select(app, samo.TEMPLATE)
            self.assertTrue(app.controls['solicitudes_texto_libre'].get())
            self.assertTrue(app.controls['texto_libre'].winfo_ismapped())
            self.assertEqual(app.controls['texto_libre'].get('1.0', 'end-1c'),
                             'Consulta por Dermatología; traer estudios.')
            self.assertEqual(app.controls['samo_2:ubicacion'].get(), 'Neumotisiología')
            app.controls['solicitudes_texto_libre'].set(False)
            app.update_idletasks()
            self.assertFalse(app.controls['texto_libre'].winfo_ismapped())
            self.assertEqual(app.controls['solicitudes'].get(), 'Hemograma')
            app.add_to_queue()
            self.assertEqual(len(app.pdf_queue.items), 1)
            app.reset_data()
            self.assertFalse(app.controls['solicitudes_texto_libre'].get())
            self.assertEqual(app.controls['texto_libre'].get('1.0', 'end-1c'), '')
            self.assertEqual(app.controls['ubicacion'].get(), '')
            self.assertNotIn('samo_2:ubicacion', app.controls)

    def test_ctrl_enter_adds_once_and_does_not_insert_a_newline(self):
        from unittest.mock import Mock
        with test_app() as (app, _):
            app.add_to_queue = Mock()
            select(app, 'Toxoplasmosis — planilla')
            app.install_shortcuts(app)
            app.update()
            observations = app.controls['Observaciones']
            # Win32 usa VK_RETURN para ambos Enter. event_generate no puede
            # reproducir el bit extendido que distingue el teclado numérico.
            keypad = '<Control-KP_Enter>'
            self.assertTrue(observations.bind(keypad))
            if app.tk.call('tk', 'windowingsystem') == 'win32':
                # Ejecutar el enlace real de KP_Enter mediante un evento virtual.
                observations.tk.call('bind', str(observations), '<<TestKeypadEnter>>',
                                     observations.bind(keypad))
                keypad = '<<TestKeypadEnter>>'
            for widget, key in [(app.feedback.targets['DNI'], '<Control-Return>'),
                                (observations, '<Control-Return>'),
                                (observations, keypad)]:
                widget.focus_force()
                app.update()
                previous = app.add_to_queue.call_count
                widget.event_generate(key)
                app.update()
                self.assertEqual(app.add_to_queue.call_count, previous + 1)
            self.assertEqual(app.controls['Observaciones'].get('1.0', 'end-1c'), '')
            self.assertIn('Ctrl + Enter', app.add_button.cget('text'))

    def test_hiv_save_and_queue_include_samo_without_changing_independent_draft(self):
        import pymupdf as fitz
        from app.forms import hiv_fields as hiv
        with test_app() as (app, folder):
            select(app, 'SAMO — órdenes de laboratorio')
            app.controls['solicitudes'].set('Hemograma')
            app.controls['sala'].set('8')
            app.controls['cama'].set('12')
            app.persist_session()
            original = copy.deepcopy(app.drafts[app.current])
            select(app, hiv.TEMPLATE)
            self.assertEqual(app.controls['samo_consultorio_externo'].get(), 'Infectologia')
            self.assertEqual(app.controls['samo_diagnostico'].get(), 'OMSB24')
            self.assertEqual(app.controls['samo_sala'].get(), '8')
            self.assertEqual(app.controls['samo_cama'].get(), '12')
            for key, value in {'paciente_nombres': 'Ana', 'paciente_apellido': 'Prueba',
                               'paciente_fecha_nacimiento': '01/01/2000', 'paciente_genero_f': 'F',
                               'carga_viral': True, 'cd4_cd8': False}.items():
                app.controls[key].set(value)
            app.save_pdf()
            app.add_to_queue()
            self.assertEqual(app.drafts['SAMO — órdenes de laboratorio'], original)
            self.assertEqual(len(app.pdf_queue.items), 1)
            with fitz.open(folder / 'output_pdf') as saved, \
                    fitz.open(stream=app.pdf_queue.items[0].pdf, filetype='pdf') as queued:
                for doc in (saved, queued):
                    text = ' '.join(doc[1].get_text().split())
                    self.assertEqual(len(doc), 2)
                    self.assertIn('FANPR01012000', text)
                    self.assertIn('Carga viral plasmática de HIV-1', text)
                    self.assertIn('Infectologia', text)
                    self.assertIn('OMSB24', text)
                    self.assertNotIn('Recuento de CD4', text)

    def test_new_patient_restores_all_drafts_and_keeps_queue(self):
        with test_app() as (app, folder):
            select(app, 'Tuberculosis')
            app.name_parts['paciente_apellido_nombre']['surname'].set('Paciente')
            app.name_parts['paciente_apellido_nombre']['given_names'].set('Ejemplo')
            app.controls['paciente_documento'].set('12345678')
            app.feedback.refresh()
            self.assertIn('Paciente, Ejemplo', app.patient_header.cget('text'))
            self.assertIn('12345678', app.patient_header.cget('text'))
            app.add_to_queue()
            app.controls['paciente_telefono'].set('5551234')
            app.persist_session()
            expected = copy.deepcopy(app.drafts)
            queue = app.pdf_queue.items
            app.reset_data()
            self.assertIn('Sin identificar', app.patient_header.cget('text'))
            self.assertFalse(app.controls['paciente_telefono'].get())
            self.assertEqual(app.pdf_queue.items, queue)
            app.reset_data()  # Un segundo clic no pierde el paciente recuperable.
            app.undo_new_patient()
            self.assertEqual(app.drafts, expected)
            self.assertEqual(app.controls['paciente_telefono'].get(), '5551234')
            self.assertEqual(app.pdf_queue.items, queue)
            self.assertEqual(load_session(folder / 'session_file')['drafts'], expected)
            self.assertEqual(str(app.undo_patient_button.cget('state')), 'disabled')

    def test_undo_does_not_discard_new_edits_without_confirmation(self):
        with test_app() as (app, _):
            select(app, 'Tuberculosis')
            app.controls['paciente_documento'].set('11111111')
            app.reset_data()
            app.controls['paciente_documento'].set('22222222')
            with patch.object(application.messagebox, 'askyesno', return_value=False) as confirm:
                app.undo_new_patient()
                confirm.assert_called_once()
            self.assertEqual(app.controls['paciente_documento'].get(), '22222222')
            with patch.object(application.messagebox, 'askyesno', return_value=True):
                app.undo_new_patient()
            self.assertEqual(app.controls['paciente_documento'].get(), '11111111')

    def test_inline_date_error_blocks_export_but_keeps_draft(self):
        with test_app() as (app, folder):
            select(app, 'Tuberculosis')
            key = 'paciente_fecha_nacimiento'
            app.controls[key].set('31/02/2026')
            app.feedback.refresh()
            hint = app.feedback.hints[key][0]
            self.assertIn('Fecha inválida', hint.cget('text'))
            self.assertEqual(hint.winfo_manager(), 'grid')
            app.feedback.focus_first()
            target = app.feedback.targets[key]
            app.update()
            self.assertIs(app.winfo_containing(target.winfo_rootx() + target.winfo_width() // 2,
                                               target.winfo_rooty() + target.winfo_height() // 2), target)
            app.save_pdf()
            app.add_to_queue()
            self.assertFalse((folder / 'output_pdf').exists())
            self.assertFalse(app.pdf_queue.items)
            self.assertTrue(app.persist_session())
            self.assertEqual(load_session(folder / 'session_file')['drafts'][app.current][key], '31/02/2026')
            app.controls[key].set('')
            app.feedback.refresh()
            self.assertEqual(hint.winfo_manager(), '')
            app.save_pdf()
            self.assertTrue((folder / 'output_pdf').exists())

    def test_dynamic_samo_field_hint_and_focus(self):
        with test_app() as (app, _):
            select(app, 'SAMO — órdenes de laboratorio')
            app.samo_form.add_order()
            app.controls['samo_2:fecha_solicitud'].set('31/02/2026')
            app.feedback.refresh()
            app.samo_form.tabs.select(0)
            app.feedback.focus_first()
            self.assertEqual(app.samo_form.tabs.index('current'), 1)
            self.assertIn('samo_2:fecha_solicitud', app.feedback.hints)
            app.samo_form.remove_order()
            self.assertFalse(app.feedback.refresh())

    def test_code_validation_and_multiline_feedback(self):
        with test_app() as (app, _):
            select(app, 'TARV — recetario')
            app.controls['paciente_nombres'].set('Ana')
            self.assertFalse(app.check_form())
            self.assertIn('paciente_apellido', {i.key for i in app.feedback.issues})
            app.reset_data()
            select(app, 'Toxoplasmosis — planilla')
            widget = app.controls['Observaciones']
            widget.insert('1.0', 'Texto demasiado largo ' * 1000)
            app.update_idletasks()
            issues = app.feedback.refresh()
            self.assertIn('Observaciones', {i.key for i in issues})

    def test_reset_multiline_event_does_not_replace_undo_snapshot(self):
        with test_app() as (app, _):
            select(app, 'Toxoplasmosis — planilla')
            app.controls['Observaciones'].insert('1.0', 'Borrador anterior')
            app.reset_data()
            app.update()
            self.assertFalse(app.reset_edited)
            app.reset_data()
            app.undo_new_patient()
            self.assertEqual(app.controls['Observaciones'].get('1.0', 'end-1c'), 'Borrador anterior')
