"""Código compartido y exportación de la solicitud VIH."""
import tempfile
import unittest
from pathlib import Path
from datetime import date
import copy
from unittest.mock import patch

import pymupdf as fitz

import app.forms.hiv_fields as hiv
import app.forms.tarv_fields as tarv
from app.application import generate_pdf, read_fields, TEMPLATES
from app.services.patient_data import PatientSession
from app.services.signature_data import SIGNATURE_AREAS
from app.forms import samo_fields as samo


class HivTests(unittest.TestCase):
    def test_companion_defaults_and_editable_location(self):
        default = hiv.samo_values({})
        self.assertEqual(default['consultorio_externo'], 'Infectologia')
        self.assertEqual(default['diagnostico'], 'OMSB24')
        values = dict(samo_consultorio_externo='Otro servicio', samo_diagnostico='Otro diagnóstico',
                      samo_sala='12', samo_cama='4')
        result = hiv.samo_values(values)
        self.assertEqual(result['consultorio_externo'], 'Otro servicio')
        self.assertEqual(result['diagnostico'], 'Otro diagnóstico')
        self.assertEqual((result['sala'], result['cama']), ('12', '4'))
        self.assertFalse(set(hiv.SAMO_INPUTS) & hiv.pdf_values(values).keys())

    def test_companion_reuses_latest_samo_room_pair_and_clears_with_patient(self):
        session = PatientSession()
        session.update(samo.TEMPLATE, dict(sala='8', cama='12'), {})
        result = hiv.samo_values(session.apply(hiv.TEMPLATE, {}))
        self.assertEqual((result['sala'], result['cama']), ('8', '12'))
        draft = {'cantidad_samo': '2', 'sala': '8', 'cama': '12',
                 'samo_2:sala': '9', 'samo_2:cama': ''}
        session.update(samo.PPD_TEMPLATE, draft, dict(sala='8', cama='12'))
        result = hiv.samo_values(session.apply(hiv.TEMPLATE, {}))
        self.assertEqual((result['sala'], result['cama']), ('9', ''))
        session.clear()
        session.update(samo.TEMPLATE, draft, draft)
        result = hiv.samo_values(session.apply(hiv.TEMPLATE, {}))
        self.assertEqual((result['sala'], result['cama']), ('9', ''))
        session.clear()
        result = hiv.samo_values(session.apply(hiv.TEMPLATE, {}))
        self.assertEqual((result['sala'], result['cama']), ('', ''))

    def test_companion_copies_identity_and_only_selected_studies(self):
        draft = dict(paciente_nombres='María Elena', paciente_apellido='Gómez',
                     paciente_fecha_nacimiento='29/02/2000', paciente_genero_f=True,
                     paciente_dni='01.234.567', fecha_solicitud='28/02/2026',
                     establecimiento='Institución de prueba', finalidad='finalidad_diagnostico')
        for viral, cd4 in ((False, False), (True, False), (False, True), (True, True)):
            with self.subTest(viral=viral, cd4=cd4):
                values = dict(draft, carga_viral=viral, cd4_cd8=cd4)
                before = copy.deepcopy(values)
                result = hiv.samo_values(values)
                self.assertEqual(values, before)
                self.assertEqual(result['paciente_apellido_nombre'], 'FMAGO29022000')
                self.assertEqual(result['paciente_dni'], '01234567')
                self.assertEqual(result['paciente_edad'], '25')
                self.assertEqual(result['establecimiento'], 'Institución de prueba')
                self.assertEqual(result['fecha_solicitud'], '28/02/2026')
                self.assertTrue(result['paciente_genero_f'])
                self.assertFalse(result['paciente_genero_m'])
                self.assertEqual('Carga viral plasmática de HIV-1' in result['solicitudes'], viral)
                self.assertEqual('Recuento de CD4' in result['solicitudes'], cd4)
                self.assertNotIn('Gómez', str(result))
        draft['fecha_solicitud'] = ''
        self.assertEqual(hiv.samo_values(draft, today=date(2026, 9, 29))['paciente_edad'], '26')
        self.assertEqual(hiv.samo_values(draft)['fecha_solicitud'], '')

    def test_samo_is_on_second_page_and_contains_no_full_name(self):
        for viral, cd4 in ((True, False), (False, True), (True, True), (False, False)):
            with self.subTest(viral=viral, cd4=cd4), tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / 'paired.pdf'
                generate_pdf(TEMPLATES[hiv.TEMPLATE], target,
                             dict(paciente_nombres='NombreSecreto', paciente_apellido='ApellidoSecreto',
                                  paciente_fecha_nacimiento='01/01/2000', paciente_genero_m=True,
                                  paciente_dni='12345678', fecha_solicitud='29/09/2026',
                                  carga_viral=viral, cd4_cd8=cd4))
                with fitz.open(target) as doc:
                    self.assertEqual(len(doc), 2)
                    with fitz.open(TEMPLATES[samo.TEMPLATE]) as template:
                        self.assertEqual(doc[1].rect, template[0].rect)
                    text = ' '.join(doc[1].get_text().split())
                    self.assertIn('MNOAP01012000', text)
                    self.assertIn('29/09/2026', text)
                    self.assertEqual('Carga viral plasmática de HIV-1' in text, viral)
                    self.assertEqual('Recuento de CD4' in text, cd4)
                    self.assertNotIn('NombreSecreto', doc[0].get_text())
                    self.assertNotIn('ApellidoSecreto', doc[0].get_text())
                    for page in doc:
                        self.assertNotIn('NombreSecreto', page.get_text())
                        self.assertNotIn('ApellidoSecreto', page.get_text())
                        self.assertFalse(list(page.widgets()))

    def test_same_signature_is_rendered_in_both_forms(self):
        signature = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 20), False)
        signature.clear_with(0)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name, png in [('signed', signature.tobytes('png')), ('unsigned', None)]:
                generate_pdf(TEMPLATES[hiv.TEMPLATE], folder / (name + '.pdf'), {}, png)
            with fitz.open(folder / 'signed.pdf') as signed, fitz.open(folder / 'unsigned.pdf') as unsigned:
                hiv_rect = SIGNATURE_AREAS[TEMPLATES[hiv.TEMPLATE].name][0][1]
                samo_rect = fitz.Rect(SIGNATURE_AREAS[TEMPLATES[samo.TEMPLATE].name][0][1])
                for page, rect in ((0, hiv_rect), (1, samo_rect)):
                    self.assertNotEqual(signed[page].get_pixmap(clip=rect).digest,
                                        unsigned[page].get_pixmap(clip=rect).digest)

    def test_companion_failure_preserves_previous_output(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'previous.pdf'
            generate_pdf(TEMPLATES[hiv.TEMPLATE], target, {})
            previous = target.read_bytes()
            with patch('app.forms.hiv_fields.samo_values', side_effect=ValueError('Datos inválidos')):
                with self.assertRaises(ValueError):
                    generate_pdf(TEMPLATES[hiv.TEMPLATE], target, {})
            self.assertEqual(target.read_bytes(), previous)

    def test_template_preserves_original_layout_and_canonical_form_tree(self):
        from pdfrw import PdfReader
        source = TEMPLATES[hiv.TEMPLATE]
        reader = PdfReader(str(source))
        names = {str(field.T.to_unicode()) for field in reader.Root.AcroForm.Fields}
        self.assertEqual(names, {field['name'] for field in hiv.FIELDS})
        self.assertEqual(len(reader.Root.AcroForm.Fields), len(hiv.FIELDS))
        with fitz.open(source) as doc:
            self.assertEqual(len(doc), 1)
            for widget in doc[0].widgets():
                self.assertTrue(doc[0].rect.contains(widget.rect))
            from app.paths import ORIGINALS_DIR
            with fitz.open(ORIGINALS_DIR / 'planilla_HIV_carga_viral_CD4.pdf') as original:
                self.assertEqual(doc[0].rect, original[0].rect)
                self.assertEqual(doc[0].get_pixmap(annots=False).digest,
                                 original[0].get_pixmap(annots=False).digest)

    def test_iua_followup_only(self):
        draft = dict(finalidad='finalidad_seguimiento', iua_carga_viral='0012345678', iua_cd4='87654321')
        result = hiv.pdf_values(draft)
        self.assertEqual(result['iua_carga_viral'], 'IUA carga viral: 0012345678')
        self.assertEqual(result['iua_cd4'], 'IUA CD4: 87654321')
        self.assertEqual(draft['iua_carga_viral'], '0012345678')
        diagnostic = hiv.pdf_values(dict(draft, finalidad='finalidad_diagnostico'))
        self.assertEqual(diagnostic['iua_carga_viral'], '')
        self.assertEqual(diagnostic['iua_cd4'], '')
        with self.assertRaises(ValueError):
            hiv.pdf_values(dict(draft, iua_cd4='123ABC'))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'iua.pdf'
            generate_pdf(TEMPLATES[hiv.TEMPLATE], path, draft)
            with fitz.open(path) as doc:
                for key in hiv.IUA_FIELDS.values():
                    spec = next(spec for spec in hiv.FIELDS if spec['name'] == key)
                    self.assertEqual(doc[0].get_text(clip=fitz.Rect(spec['rect'])).strip(), result[key])

    def test_institution_defaults_and_email(self):
        defaults = hiv.apply_defaults({})
        self.assertEqual(defaults['region_sanitaria'], 'XI')
        self.assertEqual(defaults['establecimiento'], 'Hospital San Martin de La Plata')
        self.assertEqual(defaults['servicio_correo'], '')
        for purpose, email in hiv.SERVICE_EMAILS.items():
            values = hiv.pdf_values(dict(finalidad=purpose, servicio_correo='anterior@example.org'))
            self.assertEqual(values['servicio_correo'], email)
            self.assertTrue(values[purpose])
        self.assertEqual(hiv.apply_defaults(dict(establecimiento='Otro hospital'))['establecimiento'],
                         'Otro hospital')

    def test_shared_code(self):
        values = dict(paciente_nombres='María Elena', paciente_apellido='Gómez',
                      paciente_fecha_nacimiento='29/02/2000', paciente_genero_f=True,
                      paciente_genero_m=False, paciente_dni='12345678')
        session = PatientSession()
        session.update(tarv.TEMPLATE, values, {})
        draft = session.apply(hiv.TEMPLATE, {})
        output = hiv.pdf_values(draft)
        self.assertEqual([output[key] for key in hiv.CODE_FIELDS], ['F', 'MA', 'GO', '29022000'])
        self.assertEqual(output['paciente_dni'], '12345678')
        session.update(hiv.TEMPLATE, dict(draft, paciente_nombres='Ana'), draft)
        self.assertEqual(session.apply(tarv.TEMPLATE, {})['paciente_nombres'], 'Ana')
        with self.assertRaises(ValueError):
            hiv.pdf_values(dict(values, paciente_fecha_nacimiento='29/02/2001'))

    def test_export(self):
        source = TEMPLATES[hiv.TEMPLATE]
        self.assertEqual(len(read_fields(source)), len(hiv.FIELDS))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'prueba.pdf'
            generate_pdf(source, path, dict(paciente_nombres='Juan', paciente_apellido='Pérez',
                         paciente_fecha_nacimiento='03/07/1985', paciente_genero_m=True,
                         finalidad='finalidad_diagnostico', gestante='gestante_no',
                         carga_viral=True, cd4_cd8=True))
            with fitz.open(path) as doc:
                self.assertEqual(len(doc), 2)
                self.assertFalse(list(doc[0].widgets()))
                for name, expected in zip(hiv.CODE_FIELDS, ('M', 'JU', 'PE', '03071985')):
                    spec = next(spec for spec in hiv.FIELDS if spec['name'] == name)
                    self.assertEqual(doc[0].get_text(clip=fitz.Rect(spec['rect'])).strip(), expected)
            with fitz.open(source) as doc:
                for widget in doc[0].widgets():
                    self.assertTrue(doc[0].rect.contains(widget.rect))
        result = hiv.pdf_values(dict(finalidad='finalidad_seguimiento', gestante='gestante_no'))
        self.assertTrue(result['finalidad_seguimiento'])
        self.assertFalse(result['finalidad_diagnostico'])
        self.assertTrue(result['gestante_no'])
        self.assertFalse(result['gestante_si'])


if __name__ == '__main__':
    unittest.main()
