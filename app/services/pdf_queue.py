"""Cola persistente de copias PDF completas, independientes de los formularios."""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import tempfile
import re

import pymupdf as fitz

from app.services.session_storage import save_session
from app.forms import hiv_fields as hiv, samo_fields as samo, tarv_fields as tarv
from app.services.pdf_orientation import portrait_tarv
from app.paths import TEMPLATES_DIR


def fill_unused_halves(document, pending):
    """Aprovecha los huecos finales con órdenes sin datos ni firma."""
    if not pending:
        return
    with fitz.open(TEMPLATES_DIR / 'SAMO_rellenable.pdf') as blank:
        page = blank[0]
        # Quitar campos y sus apariencias evita fechas, valores predeterminados
        # e indicadores de firma. No aplicar datos del paciente o profesional.
        for widget in list(page.widgets()):
            page.delete_widget(widget)
        clip = fitz.Rect(0, 0, page.rect.width, page.rect.height / 2)
        for number, _size in pending:
            sheet = document[number]
            target = fitz.Rect(0, sheet.rect.height / 2, sheet.rect.width, sheet.rect.height)
            sheet.show_pdf_page(target, blank, 0, clip=clip)


def half_page_clip(title, page):
    """Recortar únicamente formularios conocidos cuya mitad inferior está vacía."""
    eligible = title in (*samo.TEMPLATES, 'Orden de internación') or (
        title == hiv.TEMPLATE and page.number > 0)
    if not eligible or page.rotation:
        return None
    rect = page.rect
    bottom = fitz.Rect(0, rect.height / 2, rect.width, rect.height)
    # También reconoce SAMO impares dentro de paquetes ya combinados. Revisar
    # la apariencia real evita recortar una segunda orden, imágenes o firmas.
    pixels = page.get_pixmap(matrix=fitz.Matrix(0.5, 0.5), clip=bottom,
                             colorspace=fitz.csGRAY, alpha=False)
    if min(pixels.samples, default=255) < 250:
        return None
    return fitz.Rect(0, 0, rect.width, rect.height / 2)


@dataclass(frozen=True)
class QueuedPdf:
    title: str
    digest: str
    pages: int
    path: Path | None = field(default=None, compare=False, repr=False)
    content: bytes | None = field(default=None, compare=False, repr=False)

    @property
    def pdf(self):
        data = self.content if self.content is not None else self.path.read_bytes()
        if hashlib.sha256(data).hexdigest() != self.digest:
            raise ValueError('Una copia de la cola fue modificada. El archivo se conserva.')
        return data


def make_item(title, pdf):
    if not isinstance(title, str) or not title.strip() or not isinstance(pdf, bytes):
        raise ValueError('La planilla de la cola contiene datos inválidos.')
    try:
        with fitz.open(stream=pdf, filetype='pdf') as document:
            if document.needs_pass or not len(document):
                raise ValueError('La cola requiere un PDF con páginas y sin contraseña.')
            return QueuedPdf(title, hashlib.sha256(pdf).hexdigest(), len(document), content=pdf)
    except Exception as exc:
        # PyMuPDF expone distintas excepciones de formato según su versión.
        raise ValueError('No se pudo leer una planilla de la cola: el PDF es inválido o está protegido.') from exc


class PdfQueue:
    def __init__(self, path):
        self.path = Path(path)
        self.files = self.path.with_name(self.path.stem + '_archivos')
        self.items = ()
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
                if not isinstance(data, dict) or data.get('version') not in (1, 2) or not isinstance(data.get('items'), list):
                    raise ValueError('Formato de cola inválido.')
                loaded = []
                for item in data['items']:
                    if data['version'] == 1:
                        loaded.append(make_item(item['title'], base64.b64decode(item['pdf'], validate=True)))
                    else:
                        digest = item['digest']
                        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
                            raise ValueError('Referencia de PDF inválida.')
                        path = self.files / (digest + '.pdf')
                        verified = make_item(item['title'], path.read_bytes())
                        if verified.digest != digest or verified.pages != item['pages']:
                            raise ValueError('Una copia de la cola fue modificada.')
                        loaded.append(QueuedPdf(verified.title, digest, verified.pages, path=path))
                self.items = tuple(loaded)
            except (ValueError, TypeError, KeyError, binascii.Error, RuntimeError) as exc:
                raise ValueError(f'No se pudo leer la cola de PDFs: {self.path.name}. El archivo se conserva.') from exc

    @property
    def page_count(self):
        return sum(item.pages for item in self.items)

    def _commit(self, items):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        stored = []
        for item in items:
            path = self.files / (item.digest + '.pdf')
            if item.content is not None:
                self.files.mkdir(parents=True, exist_ok=True)
                # Escribir primero el PDF: el índice nunca apunta a una copia incompleta.
                fd, temporary = tempfile.mkstemp(suffix='.tmp', dir=self.files)
                try:
                    with os.fdopen(fd, 'wb') as stream:
                        stream.write(item.pdf)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, path)
                finally:
                    Path(temporary).unlink(missing_ok=True)
            stored.append(QueuedPdf(item.title, item.digest, item.pages, path=path))
        data = {'version': 2, 'items': [
            {'title': item.title, 'digest': item.digest, 'pages': item.pages}
            for item in stored]}
        save_session(self.path, data)
        self.items = tuple(stored)
        # Limpiar solo después del reemplazo atómico del índice.
        keep = {item.digest + '.pdf' for item in stored}
        for path in self.files.glob('*.pdf'):
            if re.fullmatch(r'[0-9a-f]{64}\.pdf', path.name) and path.name not in keep:
                try:
                    path.unlink()
                except OSError:
                    pass  # Se reintentará al modificar la cola; el índice ya está guardado.

    def add(self, title, pdf):
        item = make_item(title, pdf)
        self._commit((*self.items, item))

    def remove(self, index):
        items = list(self.items)
        del items[index]
        self._commit(items)

    def move(self, index, offset):
        target = index + offset
        if not 0 <= index < len(self.items) or not 0 <= target < len(self.items):
            return index
        items = list(self.items)
        items[index], items[target] = items[target], items[index]
        self._commit(items)
        return target

    def clear(self):
        self._commit(())

    def export(self, destination, compact=True):
        if not self.items:
            raise ValueError('La cola está vacía. Agregá al menos una planilla.')
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(suffix='.pdf', dir=destination.parent)
        os.close(fd)
        try:
            with fitz.open() as combined:
                pending = []
                for item in self.items:
                    with fitz.open(stream=item.pdf, filetype='pdf') as source:
                        if item.title == tarv.TEMPLATE:
                            # También adapta copias antiguas sin modificar los archivos de la cola.
                            portrait_tarv(source)
                        for page in source:
                            clip = half_page_clip(item.title, page) if compact else None
                            if clip is None:
                                combined.insert_pdf(source, from_page=page.number, to_page=page.number)
                                continue
                            size = (page.rect.width, page.rect.height)
                            # Completar la primera hoja compatible aunque haya otras
                            # planillas intercaladas. Guardar números, no objetos Page:
                            # PyMuPDF los invalida al insertar nuevas páginas.
                            match = next((entry for entry in pending
                                          if all(abs(a - b) < 0.1 for a, b in zip(entry[1], size))), None)
                            if match is not None:
                                sheet = combined[match[0]]
                                offset = sheet.rect.height / 2
                                target = fitz.Rect(0, offset, clip.width, offset + clip.height)
                                sheet.show_pdf_page(target, source, page.number, clip=clip)
                                pending.remove(match)
                            else:
                                sheet = combined.new_page(width=size[0], height=size[1])
                                sheet.show_pdf_page(clip, source, page.number, clip=clip)
                                pending.append((sheet.number, size))
                fill_unused_halves(combined, pending)
                combined.save(temporary, garbage=4, deflate=True)
            os.replace(temporary, destination)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return destination
