import tempfile
import unittest
from pathlib import Path

import pymupdf as fitz

from app.application import TEMPLATES, generate_pdf, read_fields
from app.forms.epidemiologia_fields import FICHAS, LEPTO, MPOX


class EpidemiologiaTests(unittest.TestCase):
    def test_plantillas_y_paginas_exportadas(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, pages in [(LEPTO, 1), (MPOX, 3)]:
                with self.subTest(name=name):
                    ficha = FICHAS[name]
                    source = TEMPLATES[name]
                    keys = [field['name'] for field in read_fields(source)]
                    self.assertEqual(keys, list(ficha.labels))
                    self.assertEqual(len(keys), len(ficha.fields))
                    target = Path(folder) / ficha.pdf
                    values = {'paciente_apellido_nombre': 'Prueba Ana', 'paciente_dni': '12345678'}
                    if name == MPOX:
                        values.update(contacto_5_nombre='Prueba Juan', fecha_muestra_3='12/12/2026')
                    generate_pdf(source, target, values)
                    with fitz.open(target) as doc:
                        self.assertEqual(len(doc), pages)
                        self.assertIn('Prueba Ana', doc[0].get_text())
                        if name == MPOX:
                            self.assertIn('Prueba Juan', doc[1].get_text())
                            self.assertIn('12/12/2026', doc[2].get_text())
