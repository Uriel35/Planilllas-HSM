"""Copias inmutables, persistencia y unión de documentos de distintas páginas."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import base64
import json

import pymupdf as fitz

from app.services.pdf_queue import PdfQueue


def pdf_bytes(*labels):
    with fitz.open() as doc:
        for index, label in enumerate(labels):
            page = doc.new_page(width=400 + index * 20, height=600 + index * 20)
            page.insert_text((30, 40), label)
        return doc.tobytes()


class PdfQueueTests(unittest.TestCase):
    def test_unused_half_gets_blank_samo_without_patient_date_or_signature(self):
        from app.forms import samo_fields as samo
        signature = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 20), False)
        signature.clear_with(0)
        original = self.add_form(samo.TEMPLATE,
            {'paciente_apellido_nombre': 'Paciente de prueba', 'paciente_dni': '12345678',
             'fecha_solicitud': '25/10/2026', 'solicitudes': 'Hemograma'}, signature.tobytes('png'))
        for attempt in range(2):
            with fitz.open(self.queue.export(self.folder / 'blanco.pdf')) as doc:
                self.assertEqual(len(doc), 1)
                page = doc[0]
                top = fitz.Rect(0, 0, page.rect.width, page.rect.height / 2)
                bottom = fitz.Rect(0, top.height, page.rect.width, page.rect.height)
                upper_text = page.get_text(clip=top)
                lower_text = page.get_text(clip=bottom)
                self.assertIn('Paciente de prueba', upper_text)
                for value in ('Paciente de prueba', '12345678', '25/10/2026', 'Hemograma'):
                    self.assertNotIn(value, lower_text)
                # El SAMO escaneado se conserva como imagen; no basta revisar texto.
                bottom_images = [image for image in page.get_image_info(hashes=True)
                                 if fitz.Rect(image['bbox']).intersects(bottom)]
                self.assertTrue(bottom_images)
                self.assertFalse(any(image['digest'] == signature.digest for image in bottom_images))
                self.assertFalse(list(page.widgets()))
            self.assertEqual(len(self.queue.items), 1)
            self.assertEqual(self.queue.items[0].pdf, original)
        with fitz.open(self.queue.export(self.folder / 'original.pdf', compact=False)) as doc:
            bottom = fitz.Rect(0, doc[0].rect.height / 2, doc[0].rect.width, doc[0].rect.height)
            self.assertEqual(min(doc[0].get_pixmap(clip=bottom).samples), 255)

    def test_tarv_portrait_handles_old_copies_without_changing_snapshots(self):
        from app.forms.tarv_fields import TEMPLATE
        from app.application import TEMPLATES, generate_pdf
        signature = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 20), False)
        signature.clear_with(0)
        path = self.folder / 'tarv.pdf'
        generate_pdf(TEMPLATES[TEMPLATE], path,
                     {'paciente_dni': '12345678', 'meses': '4'}, signature.tobytes('png'))
        with fitz.open(path) as doc:
            for page in doc:
                self.assertEqual(len(page.get_image_info()), 2)
                page.set_rotation(0)  # Copia horizontal creada por una versión anterior.
            legacy = doc.tobytes()
        self.queue.add(TEMPLATE, legacy)
        self.queue.add('Otra planilla', pdf_bytes('Siguiente'))
        for compact in (False, True):
            with fitz.open(self.queue.export(self.folder / 'vertical.pdf', compact=compact)) as doc:
                self.assertEqual(len(doc), 3)
                for page in list(doc)[:2]:
                    self.assertLess(page.rect.width, page.rect.height)
                    self.assertEqual(page.rotation, 90)
                    self.assertEqual(page.get_text().count('12345678'), 2)
                    self.assertEqual(len(page.get_image_info()), 2)
                self.assertIn('Siguiente', doc[2].get_text())
            self.assertEqual(self.queue.items[0].pdf, legacy)
        # Reexportar un TARV ya vertical no vuelve a girarlo.
        self.queue.clear()
        self.queue.add(TEMPLATE, path.read_bytes())
        with fitz.open(self.queue.export(self.folder / 'again.pdf')) as doc:
            self.assertTrue(all(page.rotation == 90 for page in doc))

    def add_form(self, name, values, signature=None):
        from app.application import generate_pdf, TEMPLATES
        target = self.folder / 'form.pdf'
        generate_pdf(TEMPLATES[name], target, values, signature)
        content = target.read_bytes()
        self.queue.add(name, content)
        return content

    def test_half_page_forms_share_sheet_without_scaling_and_option_can_disable(self):
        from app.forms import samo_fields as samo
        first = self.add_form(samo.TEMPLATE, {'solicitudes': 'Hemograma', 'sala': '8'})
        second = self.add_form('Orden de internación', {'superior_apellido_y_nombre': 'Paciente prueba'})
        output = self.queue.export(self.folder / 'compact.pdf')
        with fitz.open(output) as combined:
            self.assertEqual(len(combined), 1)
            self.assertIn('Hemograma', combined[0].get_text())
            self.assertIn('Paciente prueba', combined[0].get_text())
            for index, content in enumerate((first, second)):
                with fitz.open(stream=content, filetype='pdf') as original:
                    source_clip = fitz.Rect(0, 0, original[0].rect.width, 410)
                    offset = combined[0].rect.height / 2 if index else 0
                    target_clip = source_clip + (0, offset, 0, offset)
                    before = original[0].get_pixmap(clip=source_clip)
                    after = combined[0].get_pixmap(clip=target_clip)
                    # Diferencia de alineación de subpíxel en la mitad inferior;
                    # conservar dimensiones y el tamaño de letra de cada orden.
                    self.assertEqual(before.width, after.width)
                    marker = 'Hemograma' if index == 0 else 'Paciente prueba'
                    def font_sizes(page, clip):
                        return [span['size'] for b in page.get_text('dict', clip=clip)['blocks']
                                for line in b.get('lines', []) for span in line['spans']
                                if marker in span['text']]
                    before_text = font_sizes(original[0], source_clip)
                    self.assertTrue(before_text)
                    self.assertEqual(before_text, font_sizes(combined[0], target_clip))
        self.assertEqual(self.queue.page_count, 2)
        output = self.queue.export(self.folder / 'full.pdf', compact=False)
        with fitz.open(output) as doc:
            self.assertEqual(len(doc), 2)

    def test_compact_keeps_full_pages_and_order(self):
        from app.forms import samo_fields as samo, hiv_fields as hiv
        self.add_form(samo.TEMPLATE, {'solicitudes': 'Hemograma'})
        self.add_form(hiv.TEMPLATE, {'carga_viral': True})
        self.add_form('Orden de internación', {})
        with fitz.open(self.queue.export(self.folder / 'mixed.pdf')) as doc:
            self.assertEqual(len(doc), 3)
            self.assertIn('Hemograma', doc[0].get_text())
            self.assertIn('Carga viral plasmática', doc[0].get_text())
            self.assertIn('ORDEN DE INTERNACIÓN', doc[2].get_text())

    def test_compact_retains_both_signatures_in_their_original_positions(self):
        from app.forms import samo_fields as samo
        signature = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 20), False)
        signature.clear_with(0)
        originals = [self.add_form(name, {}, signature.tobytes('png'))
                     for name in (samo.TEMPLATE, 'Orden de internación')]
        with fitz.open(self.queue.export(self.folder / 'signed.pdf')) as combined:
            self.assertEqual(len(combined), 1)
            images = [image for image in combined[0].get_image_info(hashes=True)
                      if image['digest'] == signature.digest]
            self.assertEqual(len(images), 2)
            for index, content in enumerate(originals):
                with fitz.open(stream=content, filetype='pdf') as original:
                    expected = next(image['bbox'] for image in original[0].get_image_info(hashes=True)
                                    if image['digest'] == signature.digest)
                    offset = combined[0].rect.height / 2 if index else 0
                    expected = fitz.Rect(expected) + (0, offset, 0, offset)
                    self.assertTrue(any(all(abs(a - b) < 0.01 for a, b in zip(image['bbox'], expected))
                                        for image in images))

    def test_already_paired_samo_is_not_cropped_and_odd_last_one_can_pair(self):
        from app.forms import samo_fields as samo
        self.add_form(samo.TEMPLATE, {'cantidad_samo': '3', 'solicitudes': 'Hemograma',
                                     'samo_2:solicitudes': 'Urea', 'samo_3:solicitudes': 'Glucemia'})
        self.add_form('Orden de internación', {})
        with fitz.open(self.queue.export(self.folder / 'odd.pdf')) as doc:
            self.assertEqual(len(doc), 2)
            self.assertIn('Hemograma', doc[0].get_text())
            self.assertIn('Urea', doc[0].get_text())
            self.assertIn('Glucemia', doc[1].get_text())
            self.assertIn('ORDEN DE INTERNACIÓN', doc[1].get_text())

    def test_compact_never_crops_content_in_bottom_half_or_pairs_different_sizes(self):
        from app.forms import samo_fields as samo
        with fitz.open() as doc:
            page = doc.new_page(width=400, height=600)
            page.insert_text((30, 40), 'Arriba')
            page.insert_text((30, 500), 'Contenido inferior')
            self.queue.add(samo.TEMPLATE, doc.tobytes())
        self.queue.add(samo.TEMPLATE, pdf_bytes('Media pagina'))
        self.queue.add('Orden de internación', pdf_bytes('Otro tamaño', 'Otra pagina'))
        self.queue.add(samo.TEMPLATE, pdf_bytes('Nueva orden'))
        with fitz.open(self.queue.export(self.folder / 'safe.pdf')) as doc:
            self.assertEqual(len(doc), 4)
            self.assertIn('Contenido inferior', doc[0].get_text())
            self.assertIn('Media pagina', doc[1].get_text())
            self.assertIn('Otro tamaño', doc[1].get_text())
            self.assertIn('Otra pagina', doc[2].get_text())
            self.assertIn('Nueva orden', doc[3].get_text())

    def test_hiv_samo_pairs_across_tarv_and_preserves_snapshots(self):
        from app.forms import samo_fields as samo, hiv_fields as hiv, tarv_fields as tarv
        signature = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 20), False)
        signature.clear_with(0)
        self.add_form(hiv.TEMPLATE, {'carga_viral': True, 'cd4_cd8': True}, signature.tobytes('png'))
        self.add_form(tarv.TEMPLATE, {'meses': '2', 'paciente_dni': '12345678'})
        self.add_form(samo.TEMPLATE, {'solicitudes': 'Hemograma general'}, signature.tobytes('png'))
        snapshots = [item.pdf for item in self.queue.items]
        with fitz.open(self.queue.export(self.folder / 'ahorro.pdf')) as doc:
            self.assertEqual(len(doc), 3)
            self.assertIn('Carga viral plasmática', doc[1].get_text())
            self.assertIn('Hemograma general', doc[1].get_text())
            signatures = [image for image in doc[1].get_image_info(hashes=True)
                          if image['digest'] == signature.digest]
            self.assertEqual(len(signatures), 2)
            self.assertEqual(doc[2].get_text().count('12345678'), 2)
            self.assertLess(doc[2].rect.width, doc[2].rect.height)
        with fitz.open(self.queue.export(self.folder / 'sin_ahorro.pdf', compact=False)) as doc:
            self.assertEqual(len(doc), 4)
            self.assertNotIn('Hemograma general', doc[1].get_text())
            self.assertIn('Hemograma general', doc[3].get_text())
        self.assertEqual([item.pdf for item in self.queue.items], snapshots)

    def test_interleaved_half_pages_pair_by_size(self):
        from app.forms import samo_fields as samo
        for width, marker in ((400, 'Primera A'), (420, 'Primera B'),
                              (400, 'Segunda A'), (420, 'Segunda B')):
            with fitz.open() as source:
                page = source.new_page(width=width, height=600)
                page.insert_text((30, 40), marker)
                self.queue.add(samo.TEMPLATE, source.tobytes())
        with fitz.open(self.queue.export(self.folder / 'tamanos.pdf')) as doc:
            self.assertEqual(len(doc), 2)
            for page, suffix, width in zip(doc, ('A', 'B'), (400, 420)):
                self.assertEqual(page.rect.width, width)
                self.assertIn('Primera ' + suffix, page.get_text())
                self.assertIn('Segunda ' + suffix, page.get_text())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.path = self.folder / 'cola.json'
        self.queue = PdfQueue(self.path)

    def test_snapshot_survives_source_changes_and_restart(self):
        source = self.folder / 'source.pdf'
        original = pdf_bytes('Paciente A', 'Segunda pagina A')
        source.write_bytes(original)
        self.queue.add('Planilla A', source.read_bytes())
        source.write_bytes(pdf_bytes('Paciente B'))
        restored = PdfQueue(self.path)
        self.assertEqual(restored.items[0].pdf, original)
        self.assertEqual(restored.page_count, 2)
        self.assertEqual(restored.items[0].title, 'Planilla A')

    def test_merge_order_sizes_and_reordering(self):
        self.queue.add('A', pdf_bytes('A1', 'A2'))
        self.queue.add('B', pdf_bytes('B1'))
        self.queue.add('A duplicada', pdf_bytes('A1', 'A2'))
        self.assertEqual(self.queue.move(1, -1), 0)
        self.queue.remove(2)
        output = self.queue.export(self.folder / 'unificado.pdf')
        with fitz.open(output) as doc:
            self.assertEqual([page.get_text().strip() for page in doc], ['B1', 'A1', 'A2'])
            self.assertEqual([(page.rect.width, page.rect.height) for page in doc],
                             [(400, 600), (400, 600), (420, 620)])
        self.assertEqual(PdfQueue(self.path).items, self.queue.items)
        self.queue.clear()
        self.assertEqual(PdfQueue(self.path).items, ())
        with self.assertRaises(ValueError):
            self.queue.export(output)
        self.assertTrue(output.exists())

    def test_save_failure_preserves_previous_queue(self):
        self.queue.add('A', pdf_bytes('A'))
        previous = self.path.read_bytes()
        items = self.queue.items
        with patch('app.services.pdf_queue.save_session', side_effect=PermissionError):
            for action in (lambda: self.queue.add('B', pdf_bytes('B')),
                           lambda: self.queue.remove(0), self.queue.clear):
                with self.assertRaises(PermissionError):
                    action()
                self.assertEqual(self.queue.items, items)
                self.assertEqual(self.path.read_bytes(), previous)

    def test_export_failure_preserves_previous_pdf_and_queue(self):
        self.queue.add('A', pdf_bytes('A'))
        target = self.folder / 'output.pdf'
        original = pdf_bytes('Anterior')
        target.write_bytes(original)
        with patch('app.services.pdf_queue.os.replace', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.queue.export(target)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(len(self.queue.items), 1)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ['cola.json', 'cola_archivos', 'output.pdf'])

    def test_corrupt_queue_is_preserved(self):
        original = b'{"version": 1, "items": [{"title": "A", "pdf": "invalido!"}]}'
        self.path.write_bytes(original)
        with self.assertRaises(ValueError):
            PdfQueue(self.path)
        self.assertEqual(self.path.read_bytes(), original)

    def test_invalid_pdf_does_not_enter_queue(self):
        with self.assertRaises((ValueError, RuntimeError)):
            self.queue.add('A', b'not a PDF')
        self.assertEqual(self.queue.items, ())
        self.assertFalse(self.path.exists())

    def test_real_forms_keep_signatures_and_all_pages(self):
        from app.application import TEMPLATES, apply_form_defaults, generate_pdf
        signature = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 40, 20), False)
        signature.clear_with(0)

        # La firma debe conservar exactamente sus píxeles y ubicación.
        def signature_boxes(sheet):
            return [image['bbox'] for image in sheet.get_image_info(hashes=True)
                    if image['digest'] == signature.digest]

        originals = []
        for name in ('Cisticercosis — envío de muestras', 'TARV — recetario'):
            source = self.folder / 'individual.pdf'
            generate_pdf(TEMPLATES[name], source, apply_form_defaults(name, {}),
                         signature_png=signature.tobytes('png'))
            content = source.read_bytes()
            originals.append(content)
            self.queue.add(name, content)
        combined = self.queue.export(self.folder / 'combinado.pdf')
        with fitz.open(combined) as document:
            page_index = 0
            for content in originals:
                with fitz.open(stream=content, filetype='pdf') as original:
                    for page in original:
                        self.assertEqual(signature_boxes(page), signature_boxes(document[page_index]))
                        original_image = page.get_pixmap()
                        combined_image = document[page_index].get_pixmap()
                        self.assertEqual((original_image.width, original_image.height),
                                         (combined_image.width, combined_image.height))
                        # MuPDF puede redondear de forma distinta los colores de imágenes
                        # al unir documentos (hasta 4 niveles sobre 255 en Windows).
                        differences = [abs(a - b) for a, b in zip(original_image.samples, combined_image.samples)]
                        self.assertLessEqual(max(differences), 4)
                        self.assertLess(sum(differences) / len(differences), 0.1)
                        self.assertEqual(page.get_text(), document[page_index].get_text())
                        self.assertFalse(list(document[page_index].widgets()))
                        page_index += 1
            self.assertEqual(len(document), page_index)

    def test_legacy_migrates_only_on_successful_commit(self):
        original = pdf_bytes('Cola anterior')
        legacy = json.dumps({'version': 1, 'items': [
            {'title': 'Anterior', 'pdf': base64.b64encode(original).decode('ascii')}]})
        self.path.write_text(legacy)
        restored = PdfQueue(self.path)
        self.assertEqual(self.path.read_text(), legacy)
        with patch('app.services.pdf_queue.save_session', side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                restored.add('Nueva', pdf_bytes('Nueva'))
        self.assertEqual(self.path.read_text(), legacy)
        self.assertEqual(PdfQueue(self.path).items[0].pdf, original)
        restored.add('Nueva', pdf_bytes('Nueva'))
        self.assertEqual(json.loads(self.path.read_text())['version'], 2)
        self.assertEqual(PdfQueue(self.path).items[0].pdf, original)
        self.assertTrue(all(item.content is None for item in restored.items))

    def test_reorder_never_reads_or_rewrites_pdf_files(self):
        self.queue.add('A', pdf_bytes('A'))
        self.queue.add('B', pdf_bytes('B'))
        before = {path.name: path.stat().st_mtime_ns for path in self.queue.files.iterdir()}
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('Lectura innecesaria del PDF')):
            self.queue.move(1, -1)
        after = {path.name: path.stat().st_mtime_ns for path in self.queue.files.iterdir()}
        self.assertEqual(before, after)
        self.assertNotIn('pdf', json.loads(self.path.read_text())['items'][0])

    def test_corrupt_external_copy_and_path_escape_are_rejected(self):
        self.queue.add('A', pdf_bytes('A'))
        index = self.path.read_bytes()
        self.queue.items[0].path.write_bytes(pdf_bytes('Modificado'))
        with self.assertRaises(ValueError):
            PdfQueue(self.path)
        with self.assertRaises(ValueError):
            self.queue.export(self.folder / 'out.pdf')
        self.assertEqual(self.path.read_bytes(), index)
        self.path.write_text(json.dumps({'version': 2, 'items': [
            {'title': 'A', 'digest': '../otro', 'pages': 1}]}))
        with self.assertRaises(ValueError):
            PdfQueue(self.path)
