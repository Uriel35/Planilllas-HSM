"""Validaciones de formato, código y legibilidad con las plantillas reales."""
import unittest

from app.application import TEMPLATES, read_fields, fit_text_widget, apply_form_defaults
from app.services.form_validation import validate_values
from app.forms import tarv_fields as tarv, hiv_fields as hiv, samo_fields as samo


class ValidationTests(unittest.TestCase):
    def validate(self, template, values):
        return validate_values(template, values, read_fields(TEMPLATES[template]), fit_text_widget)

    def test_empty_forms_and_defaults_remain_printable(self):
        for name in TEMPLATES:
            with self.subTest(template=name):
                self.assertFalse([issue for issue in self.validate(name, apply_form_defaults(name, {}))
                                  if issue.level == 'error'])

    def test_invalid_calendar_dates_and_blank_manual_completion(self):
        for name, key in [('Film Array', 'text_3rfbn'), ('Film Array', 'text_9wiya'),
                          ('Toxoplasmosis — planilla', 'FECHARow2'),
                          ('Tuberculosis', 'paciente_fecha_nacimiento')]:
            with self.subTest(template=name, field=key):
                self.assertEqual(self.validate(name, {key: '31/02/2026'})[0].key, key)
                self.assertFalse(self.validate(name, {key: ''}))
                self.assertFalse([i for i in self.validate(name, {key: '29/02/2024'}) if i.level == 'error'])

    def test_text_warning_then_overflow(self):
        name = 'Tuberculosis'
        spec = next(field for field in read_fields(TEMPLATES[name]) if field['name'] == 'paciente_apellido_nombre')
        import pymupdf as fitz
        width = fitz.Rect(spec['rect']).width - 4
        count = int(width / fitz.get_text_length('M', fontsize=6.5, fontname='helv'))
        self.assertEqual(self.validate(name, {'paciente_apellido_nombre': 'M' * count})[0].level, 'warning')
        self.assertEqual(self.validate(name, {'paciente_apellido_nombre': 'M' * 1000})[0].level, 'error')

    def test_patient_code_marks_missing_inputs(self):
        for name in (tarv.TEMPLATE, hiv.TEMPLATE):
            issues = self.validate(name, {'paciente_nombres': 'Ana'})
            self.assertEqual({issue.key for issue in issues},
                             {'paciente_apellido', 'paciente_fecha_nacimiento', 'paciente_genero_f'})
            complete = {'paciente_nombres': 'Ana', 'paciente_apellido': 'Prueba',
                        'paciente_fecha_nacimiento': '03/07/1985', 'paciente_genero_f': True}
            self.assertFalse(self.validate(name, complete))

    def test_hidden_second_recipe_is_not_validated(self):
        values = {'son_iguales': True, 'segunda_fecha_receta': 'fecha vieja inválida'}
        self.assertFalse(self.validate(tarv.TEMPLATE, values))
        values['son_iguales'] = False
        self.assertEqual(self.validate(tarv.TEMPLATE, values)[0].key, 'segunda_fecha_receta')

    def test_samo_extra_tabs_and_numeric_cells(self):
        issues = self.validate(samo.TEMPLATE, {'samo_2:fecha_solicitud': '31/04/2026', 'paciente_dni': 'abc'})
        self.assertEqual({issue.key for issue in issues}, {'samo_2:fecha_solicitud', 'paciente_dni'})
        self.assertFalse(self.validate(samo.TEMPLATE, {'paciente_dni': '12.345.678'}))

    def test_samo_free_text_and_vertical_location_legibility(self):
        values = {'cantidad_samo': '2', 'texto_libre': 'Texto ' * 1000,
                  'ubicacion': 'Neumotisiología', 'samo_2:solicitudes_texto_libre': True,
                  'samo_2:texto_libre': 'Texto ' * 1000, 'samo_2:ubicacion': 'Servicio ' * 100}
        self.assertEqual({issue.key for issue in self.validate(samo.TEMPLATE, values)},
                         {'samo_2:texto_libre', 'samo_2:ubicacion'})
