"""Agrega campos al escaneo de tuberculosis sin modificar el original."""

import pymupdf as fitz

from app.forms.tuberculosis_fields import FIELDS, PDF_NAME, scan_rect
from app.paths import ORIGINALS_DIR, TEMPLATES_DIR
from scripts.pdf_output import save_atomic


def build():
    with fitz.open(ORIGINALS_DIR / 'tuberculosis_planilla.pdf') as doc:
        if len(doc) != 1 or tuple(doc[0].rect) != (0, 0, 595, 842):
            raise ValueError('Se esperaba el escaneo de tuberculosis de una página A4.')
        page = doc[0]
        page.add_redact_annot(fitz.Rect(scan_rect((644, 1169, 848, 1190))), fill=(1, 1, 1))
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)
        summary = fitz.Rect(scan_rect((116, 1084, 754, 1185)))
        page.draw_rect(summary, color=(0, 0, 0), width=0.8)
        page.insert_text(summary.tl + (4, 12), 'Resumen de historia clínica', fontname='hebo', fontsize=10)
        page.draw_line(summary.tl + (0, 15), summary.tr + (0, 15), color=(0, 0, 0), width=0.5)
        for spec in FIELDS:
            widget = fitz.Widget()
            widget.field_name = spec['name']
            widget.field_label = spec['label']
            widget.rect = fitz.Rect(spec['rect'])
            widget.field_type = (fitz.PDF_WIDGET_TYPE_CHECKBOX if spec['type'] == 'checkbox'
                                 else fitz.PDF_WIDGET_TYPE_TEXT)
            widget.text_font = 'Helv'
            widget.text_fontsize = 9
            if spec['type'] == 'multiline':
                widget.field_flags = fitz.PDF_TX_FIELD_IS_MULTILINE
            widget.border_width = 0
            annotation = page.add_widget(widget)
            if spec['type'] == 'signature':
                doc.xref_set_key(annotation.xref, 'FT', '/Sig')
                doc.xref_set_key(doc.pdf_catalog(), 'AcroForm/SigFlags', '3')
        save_atomic(doc, TEMPLATES_DIR / PDF_NAME)


if __name__ == '__main__':
    build()
