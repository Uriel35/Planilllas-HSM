"""Ejecutar con python -m scripts.build_epidemiologia_fields."""
import pymupdf as fitz

from app.forms.epidemiologia_fields import FICHAS
from app.paths import ORIGINALS_DIR, TEMPLATES_DIR


def build(ficha, directory=TEMPLATES_DIR):
    destination = directory / ficha.pdf
    with fitz.open(ORIGINALS_DIR / ficha.original) as doc:
        doc.select(list(range(ficha.pages)))
        for index, key, rect, checkbox in ficha.fields:
            widget = fitz.Widget()
            widget.field_name = key
            widget.rect = fitz.Rect(rect)
            widget.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX if checkbox else fitz.PDF_WIDGET_TYPE_TEXT
            widget.text_font = 'Helv'
            widget.text_fontsize = 0
            doc[index].add_widget(widget)
        doc.save(destination, garbage=4, deflate=True)
    return destination


if __name__ == '__main__':
    for form in FICHAS.values():
        print(build(form))
