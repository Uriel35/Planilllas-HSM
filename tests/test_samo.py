"""Órdenes independientes, paquetes y protección ante solicitudes demasiado largas."""
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call
from pathlib import Path

import pymupdf as fitz

import app.forms.samo_fields as samo
from app.application import TEMPLATES, apply_form_defaults, generate_pdf, read_fields
from app.services.patient_data import PatientSession
from app.services.professional_data import apply_professional
from app.ui.laboratory_picker import LaboratoryPicker, merge_studies
from app.services.session_storage import save_session, load_session
from app.forms.samo_form import SamoForm


class SamoTests(unittest.TestCase):
    def test_new_order_copies_diagnosis(self):
        diagnosis = Mock()
        diagnosis.get.return_value = 'Diagnóstico compartido inicialmente'
        form = SimpleNamespace(
            app=SimpleNamespace(controls={'diagnostico': diagnosis}, professional={},
                                install_shortcuts=Mock(), install_form_navigation=Mock(),
                                canvas=Mock(), persist_session=Mock()),
            orders=[(Mock(), None)], build_order=Mock(), update_buttons=Mock(), tabs=Mock())
        SamoForm.add_order(form)
        index, draft = form.build_order.call_args.args
        self.assertEqual(index, 1)
        self.assertEqual(draft['samo_2:diagnostico'], diagnosis.get())

    def test_independent_diagnoses_survive_session_and_pdf(self):
        values = {'cantidad_samo': '4', 'diagnostico': 'Diagnóstico inicial',
                  'samo_2:diagnostico': 'Diagnóstico diferente', 'samo_3:diagnostico': ''}
        with tempfile.TemporaryDirectory() as folder:
            session = Path(folder) / 'session.json'
            save_session(session, dict(version=1, patient={}, drafts={samo.TEMPLATE: values}, saved={}))
            restored = load_session(session)['drafts'][samo.TEMPLATE]
            expected = ['Diagnóstico inicial', 'Diagnóstico diferente', '', 'Diagnóstico inicial']
            self.assertEqual([page['diagnostico'] for page in samo.prescription_pages(restored)], expected)
            output = Path(folder) / 'diagnosticos.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output, restored)
            with fitz.open(output) as doc:
                for index, diagnosis in enumerate(expected):
                    page = doc[index // 2]
                    offset = page.rect.height / 2 if index % 2 else 0
                    rect = fitz.Rect(samo.RECTS['diagnostico'][0]) + (0, offset, 0, offset)
                    self.assertEqual(page.get_text(clip=rect).strip(), diagnosis)

    def test_larger_requests_without_rp_and_legacy_xray_name(self):
        for old_name in ('Rx de torax frente y perfil', 'Rx de torax de frente y perfil'):
            self.assertEqual(samo.format_studies(old_name), samo.XRAY_STUDY)
            self.assertEqual(samo.study_location(old_name), 'Imagenes')
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'legible.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output,
                         {'solicitudes': 'Hemograma; Urea'})
            with fitz.open(output) as doc:
                rect = fitz.Rect(samo.RECTS['solicitudes'][0])
                text = doc[0].get_text(clip=rect)
                self.assertNotIn('Rp./', text)
                self.assertIn('Hemograma', text)
                spans = [span for block in doc[0].get_text('dict', clip=rect)['blocks']
                         for line in block.get('lines', []) for span in line['spans']
                         if span['text'].strip() in ('- Hemograma', '- Urea')]
                self.assertEqual(len(spans), 2)
                self.assertTrue(all(span['size'] == 11 for span in spans))

    def test_picker_routes_ppd_and_xray_to_separate_orders(self):
        from app.ui.laboratory_picker import SEARCH_OPTIONS
        for option, studies in samo.SEPARATE_STUDIES.items():
            with self.subTest(option=option):
                self.assertIn(option, SEARCH_OPTIONS)
                picker = SimpleNamespace(query=Mock(), suggestions=Mock(), separate_orders=Mock(),
                                         append_studies=Mock(), filter_options=Mock(), search=Mock())
                picker.query.get.return_value = option.upper()
                picker.suggestions.curselection.return_value = ()
                self.assertEqual(LaboratoryPicker.add_study(picker), 'break')
                picker.separate_orders.assert_called_once_with(studies)
                picker.append_studies.assert_not_called()
                picker.query.set.assert_called_once_with('')

    def test_ppd_and_xray_selection_creates_dedicated_orders(self):
        class Value:
            def __init__(self, value=''):
                self.value = value
            def get(self, *_):
                return self.value
            def set(self, value):
                self.value = value

        for selected, studies in samo.SEPARATE_STUDIES.items():
            for existing in ('', 'Hemograma; Urea'):
                with self.subTest(selected=selected, existing=existing):
                    controls = {}
                    form = SimpleNamespace(app=SimpleNamespace(controls=controls, persist_session=Mock()),
                                           orders=[], tabs=Mock(), update_buttons=Mock())
                    def add_order(persist=False):
                        prefix = samo.order_prefix(len(form.orders))
                        for key in samo.RECTS:
                            controls[prefix + key] = Value()
                        controls[prefix + 'solicitudes_texto_libre'] = Value(False)
                        controls[prefix + 'texto_libre'] = Value()
                        form.orders.append((f'frame{len(form.orders)}', None))
                    form.add_order = add_order
                    add_order()
                    controls['solicitudes'].set(existing)
                    controls['ubicacion'].set('Neumotisiología')
                    controls['fecha_solicitud'].set('30/09/2026')
                    SamoForm.add_separate_studies(form, '', studies)
                    expected = ([existing] if existing else []) + list(studies)
                    self.assertEqual([controls[samo.order_prefix(i) + 'solicitudes'].get()
                                      for i in range(len(form.orders))], expected)
                    for i in range(len(form.orders)):
                        prefix = samo.order_prefix(i)
                        self.assertEqual(controls[prefix + 'ubicacion'].get(),
                                         samo.STUDY_LOCATIONS.get(expected[i], 'Neumotisiología'))
                        self.assertEqual(controls[prefix + 'fecha_solicitud'].get(), '30/09/2026')
                    SamoForm.add_separate_studies(form, '', studies)
                    self.assertEqual(len(form.orders), len(expected))
                    values = {key: value.get() for key, value in controls.items()}
                    values['cantidad_samo'] = str(len(form.orders))
                    self.assertEqual([page['solicitudes'] for page in samo.prescription_pages(values)],
                                     [samo.format_studies(value) for value in expected])

    def test_study_locations_default_and_remain_editable(self):
        values = apply_form_defaults(samo.PPD_TEMPLATE, {})
        self.assertEqual(values['ubicacion'], 'Neumotisiologia')
        self.assertEqual(values['samo_2:ubicacion'], 'Imagenes')
        values.update(ubicacion='Otro servicio', **{'samo_2:ubicacion': ''})
        self.assertEqual(apply_form_defaults(samo.PPD_TEMPLATE, values), values)

    def test_free_text_and_locations_are_independent_and_survive_session(self):
        text = 'Solicito evaluación por Dermatología; traer estudios previos.\nControl en consultorio.'
        values = {'cantidad_samo': '3', 'solicitudes': 'Hemograma; Urea',
                  'solicitudes_texto_libre': True, 'texto_libre': text, 'ubicacion': 'Dermatología',
                  'samo_2:solicitudes': 'Hepatograma; Creatinina',
                  'samo_2:texto_libre': 'Texto oculto', 'samo_2:ubicacion': 'Neumotisiología',
                  'samo_3:solicitudes_texto_libre': True,
                  'samo_3:texto_libre': 'Consulta de control', 'samo_3:ubicacion': 'Clínica médica'}
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            session = folder / 'session.json'
            save_session(session, dict(version=1, patient={}, drafts={samo.TEMPLATE: values}, saved={}))
            restored = load_session(session)['drafts'][samo.TEMPLATE]
            self.assertEqual(restored, values)
            output = folder / 'ordenes.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output, restored)
            with fitz.open(output) as doc:
                self.assertEqual(len(doc), 2)
                for i, location in enumerate(('Dermatología', 'Neumotisiología', 'Clínica médica')):
                    page = doc[i // 2]
                    offset = page.rect.height / 2 if i % 2 else 0
                    rect = fitz.Rect(samo.RECTS['ubicacion'][0]) + (0, offset, 0, offset)
                    lines = [line for block in page.get_text('dict', clip=rect)['blocks']
                             for line in block.get('lines', [])
                             if any(span['text'].strip() for span in line['spans'])]
                    self.assertEqual(len(lines), 1)
                    self.assertEqual(lines[0]['dir'], (0, -1))
                    span = lines[0]['spans'][0]
                    self.assertEqual(span['text'], location)
                    self.assertEqual(span['font'], 'Helvetica-Bold')
                    self.assertEqual(span['size'], 20)
                    self.assertTrue(rect.contains(fitz.Rect(span['bbox'])))
                rect = fitz.Rect(samo.RECTS['solicitudes'][0])
                actual = ' '.join(doc[0].get_text(clip=rect).split())
                self.assertEqual(actual, ' '.join(text.split()))
                # La oración atraviesa el centro del bloque sin convertirse en dos columnas.
                spans = [span for block in doc[0].get_text('dict', clip=rect)['blocks']
                         for line in block.get('lines', []) for span in line['spans']]
                self.assertTrue(any(span['bbox'][0] < rect.x0 + 10 and
                                    span['bbox'][2] > (rect.x0 + rect.x1) / 2 for span in spans))
                for page in doc:
                    self.assertFalse(list(page.widgets()))
                    self.assertNotIn('Texto oculto', page.get_text())
                self.assertNotIn('Hemograma', doc[0].get_text(clip=rect))
            # Cambiar a estudios conserva el borrador libre y recupera las columnas.
            values['solicitudes_texto_libre'] = False
            page_values = samo.prescription_pages(values)[0]
            self.assertEqual(page_values['solicitudes'], 'Hemograma\nUrea')
            self.assertEqual(values['texto_libre'], text)

    def test_free_text_and_location_overflow_preserve_previous_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'orden.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output, {})
            before = output.read_bytes()
            for values in ({'solicitudes_texto_libre': True, 'texto_libre': 'Texto largo ' * 1000},
                           {'ubicacion': 'Servicio extenso ' * 100}):
                with self.subTest(values=values), self.assertRaises(ValueError):
                    generate_pdf(TEMPLATES[samo.TEMPLATE], output, values)
                self.assertEqual(output.read_bytes(), before)
            # Un borrador oculto largo no bloquea el modo de estudios.
            generate_pdf(TEMPLATES[samo.TEMPLATE], output,
                         {'texto_libre': 'Texto largo ' * 1000, 'solicitudes': 'Hemograma'})

    def test_ppd_and_xray_preset(self):
        template = samo.PPD_TEMPLATE
        values = apply_form_defaults(template, {})
        self.assertEqual(values['cantidad_samo'], '2')
        self.assertEqual(values['solicitudes'], 'PPD')
        self.assertEqual(values['samo_2:solicitudes'], samo.XRAY_STUDY)
        self.assertEqual(values['fecha_solicitud'], values['samo_2:fecha_solicitud'])
        values = apply_professional(template, values,
                                    {'surname': 'Uno', 'given_names': 'Dos', 'institution': 'Hospital'})
        self.assertEqual(values['establecimiento'], 'Hospital')
        self.assertEqual(values['samo_2:establecimiento'], 'Hospital')
        patient = PatientSession()
        patient.values = {'dni': '12345678', 'surname': 'Pérez', 'given_names': 'Ana'}
        restored = patient.apply(template, values)
        self.assertEqual(restored['paciente_dni'], '12345678')
        self.assertEqual(restored['paciente_apellido_nombre:surname'], 'Pérez')
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'ppd_rx.pdf'
            generate_pdf(TEMPLATES[template], output, values)
            with fitz.open(output) as doc:
                self.assertEqual(len(doc), 1)
                for index, expected in enumerate(('PPD', samo.XRAY_STUDY)):
                    rect = fitz.Rect(samo.RECTS['solicitudes'][0])
                    offset = index * doc[0].rect.height / 2
                    rect += (0, offset, 0, offset)
                    self.assertEqual(' '.join(doc[0].get_text(clip=rect).split()), '- ' + expected)
        values['solicitudes'] = ''
        values['samo_2:solicitudes'] = 'Otro estudio'
        self.assertEqual(apply_form_defaults(template, values), values)
        self.assertEqual(samo.order_count(apply_form_defaults(samo.TEMPLATE, {})), 1)

    def test_clear_all_studies(self):
        picker = SimpleNamespace(query=Mock(), value=Mock(), search=Mock(), app=Mock())
        LaboratoryPicker.clear_studies(picker)
        picker.query.set.assert_called_once_with('')
        picker.value.set.assert_called_once_with('')
        picker.app.persist_session.assert_called_once_with()

    def test_studies_in_two_columns_with_serologies_together(self):
        studies = ('Hemograma', 'Hepatograma', 'Urea', 'Creatinina')
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'columnas.pdf'
            for items in (studies, studies + samo.PACKAGES['Serología control de HIV']):
                generate_pdf(TEMPLATES[samo.TEMPLATE], output, {'solicitudes': '; '.join(items)})
                with fitz.open(output) as doc:
                    rect = fitz.Rect(samo.RECTS['solicitudes'][0])
                    middle = (rect.x0 + rect.x1) / 2
                    left = doc[0].get_text(clip=fitz.Rect(rect.x0, rect.y0, middle, rect.y1))
                    right = doc[0].get_text(clip=fitz.Rect(middle, rect.y0, rect.x1, rect.y1))
                    self.assertTrue(left.strip())
                    self.assertTrue(right.strip())
                    for study in studies:
                        self.assertIn('- ' + study, (left + right).splitlines())
                    self.assertNotIn(';', left + right)
                    if len(items) > len(studies):
                        self.assertNotIn('Serología', left)
                        self.assertIn('Serología: VDRL,', right)
                        for study in ('HSV-1', 'Chagas', 'EBV'):
                            self.assertIn(study, right)

    def test_shortcuts_select_samo_tabs_directly(self):
        tabs = Mock()
        tabs.tabs.return_value = ('samo1', 'samo2', 'samo3')
        tabs.index.side_effect = (0, 1, 2, 0)
        form = SimpleNamespace(tabs=tabs)
        for direction in (1, 1, 1, -1):
            self.assertEqual(SamoForm.change_tab(form, direction), 'break')
        self.assertEqual(tabs.select.call_args_list,
                         [call('samo2'), call('samo3'), call('samo1'), call('samo3')])
        self.assertEqual(tabs.focus_set.call_count, 4)
        tabs.event_generate.assert_not_called()

    def test_even_counts_fill_both_halves(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'pares.pdf'
            for count in (2, 4):
                with self.subTest(count=count):
                    values = {'cantidad_samo': str(count)}
                    values.update({samo.order_prefix(i) + 'solicitudes': f'Estudio {i + 1}'
                                   for i in range(count)})
                    generate_pdf(TEMPLATES[samo.TEMPLATE], output, values)
                    with fitz.open(output) as doc:
                        self.assertEqual(len(doc), count // 2)
                        for i in range(count):
                            page = doc[i // 2]
                            offset = page.rect.height / 2 if i % 2 else 0
                            rect = fitz.Rect(samo.RECTS['solicitudes'][0]) + (0, offset, 0, offset)
                            self.assertEqual(page.get_text(clip=rect).strip(), f'- Estudio {i + 1}')
                            self.assertFalse(list(page.widgets()))

    def test_single_order_and_overflow(self):
        source = TEMPLATES[samo.TEMPLATE]
        original = source.read_bytes()
        self.assertEqual(len(read_fields(source)), len(samo.RECTS))
        values = dict(paciente_apellido_nombre='Pérez Ana', paciente_dni='12345678',
                      solicitudes='Hemograma; Hepatograma; Urea; Creatinina')
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'orden.pdf'
            generate_pdf(source, output, values)
            with fitz.open(output) as doc:
                self.assertEqual(len(doc), 1)
                self.assertFalse(list(doc[0].widgets()))
                bottom = doc[0].get_pixmap(clip=fitz.Rect(0, 421, 595, 841), colorspace=fitz.csGRAY)
                self.assertEqual(set(bottom.samples), {255})
                for key, value in values.items():
                    for rect in samo.RECTS[key]:
                        separator = '' if key in samo.NUMERIC_CELLS else ' '
                        expected = (' '.join('- ' + item.strip() for item in value.split(';'))
                                    if key == 'solicitudes' else value)
                        self.assertEqual(separator.join(doc[0].get_text(clip=fitz.Rect(rect)).split()), expected)
            saved = output.read_bytes()
            with self.assertRaises(ValueError):
                generate_pdf(source, output, dict(values, solicitudes='Hemograma; ' * 500))
            self.assertEqual(output.read_bytes(), saved)
        self.assertEqual(source.read_bytes(), original)

    def test_independent_orders_and_session(self):
        values = {'cantidad_samo': '3', 'paciente_apellido_nombre': 'Paciente Uno',
                  'solicitudes': 'Hemograma', 'samo_2:paciente_apellido_nombre': 'Paciente Dos',
                  'samo_2:solicitudes': 'Urea', 'samo_3:paciente_apellido_nombre': 'Paciente Tres',
                  'samo_3:solicitudes': 'Creatinina'}
        with tempfile.TemporaryDirectory() as folder:
            session = Path(folder) / 'session.json'
            save_session(session, dict(version=1, patient={}, drafts={samo.TEMPLATE: values}, saved={}))
            restored = load_session(session)['drafts'][samo.TEMPLATE]
            self.assertEqual(restored, values)
            output = Path(folder) / 'ordenes.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output, restored)
            with fitz.open(output) as doc:
                self.assertEqual(len(doc), 2)
                for index, (name, study) in enumerate(zip(('Paciente Uno', 'Paciente Uno', 'Paciente Uno'),
                                                        ('Hemograma', 'Urea', 'Creatinina'))):
                    page = doc[index // 2]
                    offset = page.rect.height / 2 if index % 2 else 0
                    for key, expected in (('paciente_apellido_nombre', name), ('solicitudes', study)):
                        rect = fitz.Rect(samo.RECTS[key][0]) + (0, offset, 0, offset)
                        self.assertEqual(page.get_text(clip=rect).strip(),
                                         '- ' + expected if key == 'solicitudes' else expected)
                bottom = doc[1].get_pixmap(clip=fitz.Rect(0, doc[1].rect.height / 2, doc[1].rect.width,
                                                       doc[1].rect.height), colorspace=fitz.csGRAY)
                self.assertEqual(set(bottom.samples), {255})
            before = output.read_bytes()
            with self.assertRaises(ValueError):
                generate_pdf(TEMPLATES[samo.TEMPLATE], output, dict(values, **{'samo_3:solicitudes': 'Texto ' * 1000}))
            self.assertEqual(output.read_bytes(), before)

    def test_shared_patient_overrides_old_drafts(self):
        values = {'cantidad_samo': '3', 'solicitudes': 'Hemograma',
                  'samo_2:solicitudes': 'Urea', 'samo_3:solicitudes': 'Creatinina'}
        for key in samo.PATIENT_FIELDS:
            values[key] = key == 'paciente_genero_f' if key in samo.CHECKBOX_FIELDS else 'Dato común'
            values['samo_2:' + key] = 'Dato anterior'
        pages = samo.prescription_pages(values)
        for page in pages:
            for key in samo.PATIENT_FIELDS:
                self.assertEqual(page[key], values[key])
        self.assertEqual([page['solicitudes'] for page in pages], ['Hemograma', 'Urea', 'Creatinina'])
        values['paciente_domicilio'] = ''
        self.assertTrue(all(page['paciente_domicilio'] == '' for page in samo.prescription_pages(values)))

    def test_packages(self):
        self.assertEqual(samo.PACKAGES['Laboratorio general'], ('Hemograma', 'Hepatograma', 'Urea', 'Creatinina'))
        ets = samo.PACKAGES['Serología ETS']
        self.assertEqual(ets, ('Serología HIV', 'VDRL', 'HBV (AgS, Ac-S, Ac-core)', 'HCV'))
        hiv = samo.PACKAGES['Serología control de HIV']
        self.assertEqual(hiv, ('VDRL', 'HBV (AgS, Ac-S, Ac-core)', 'HCV', 'HAV',
                               'HSV-1', 'HSV-2', 'Chagas', 'Toxoplasmosis', 'CMV', 'VZV', 'EBV'))
        merged = merge_studies('Estudio propio; serologia hiv', ets)
        self.assertEqual(merged, 'Estudio propio; serologia hiv; VDRL; HBV (AgS, Ac-S, Ac-core); HCV')
        self.assertEqual(merge_studies(merged, ets), merged)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'paquete.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output, {'solicitudes': merge_studies('', hiv)})
            with fitz.open(output) as doc:
                actual = ' '.join(doc[0].get_text(clip=fitz.Rect(samo.RECTS['solicitudes'][0])).split())
                self.assertEqual(actual, '- Serología: ' + ', '.join(hiv))

    def test_serology_heading_survives_removing_studies(self):
        studies = list(samo.PACKAGES['Serología control de HIV'])
        while studies:
            text = '; '.join(studies)
            page = samo.prescription_pages({'solicitudes': text})[0]
            self.assertEqual(page['solicitudes'], 'Serología: ' + ', '.join(studies))
            studies.pop(0)
        self.assertEqual(samo.format_studies('Hemograma'), 'Hemograma')
        self.assertEqual(samo.format_studies(''), '')
        self.assertEqual(samo.format_studies('Serología VDRL; HSV-1; Hemograma'),
                         'Hemograma\nSerología: VDRL, HSV-1')
        self.assertEqual(merge_studies('Serología VDRL; Serología HSV-1', ('VDRL', 'HSV-1')),
                         'Serología VDRL; Serología HSV-1')

    def test_digits_centered_and_new_fields(self):
        values = dict(paciente_edad='7', paciente_dni='12.345.678',
                      numero_afiliado='001234567890', consultorio_externo='12',
                      sala='3', cama='24', condicion='B', obra_social='Mutual de ejemplo',
                      paciente_genero_f=True)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'orden.pdf'
            generate_pdf(TEMPLATES[samo.TEMPLATE], output, values)
            with fitz.open(output) as doc:
                page = doc[0]
                for name, count in samo.NUMERIC_CELLS.items():
                    expected = samo.numeric_value(name, values[name])
                    for coords in samo.RECTS[name]:
                        rect = fitz.Rect(coords)
                        chars = [char for block in page.get_text('rawdict', clip=rect)['blocks']
                                 for line in block.get('lines', []) for span in line['spans']
                                 for char in span['chars'] if char['c'].isdigit()]
                        self.assertEqual(''.join(char['c'] for char in chars), expected)
                        offset = count - len(expected) if name == 'paciente_edad' else 0
                        for index, char in enumerate(chars, offset):
                            center = (char['bbox'][0] + char['bbox'][2]) / 2
                            self.assertAlmostEqual(center, rect.x0 + (index + .5) * rect.width / count, places=2)
                for name in ('consultorio_externo', 'sala', 'cama', 'condicion', 'obra_social'):
                    for rect in samo.RECTS[name]:
                        self.assertEqual(page.get_text(clip=fitz.Rect(rect)).strip(), values[name])
                for rect in samo.RECTS['paciente_genero_f']:
                    self.assertTrue(any(fitz.Rect(rect).contains(drawing['rect'])
                                        for drawing in page.get_drawings()))

    def test_invalid_numbers(self):
        for name, value in (('paciente_edad', '100'), ('paciente_dni', '123456789'),
                            ('numero_afiliado', '1234567890123'), ('numero_afiliado', '12A')):
            with self.subTest(name=name, value=value), self.assertRaises(ValueError):
                samo.numeric_value(name, value)


if __name__ == '__main__':
    unittest.main()
