"""Avisos de formato y legibilidad; no interpreta información clínica."""
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from types import SimpleNamespace
import unicodedata

import pymupdf as fitz

from app.forms import film_array_fields as film, tarv_fields as tarv, hiv_fields as hiv
from app.forms import samo_fields as samo


@dataclass(frozen=True)
class FieldIssue:
    key: str
    level: str
    message: str


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text.casefold())
                   if not unicodedata.combining(c))


@lru_cache(maxsize=256)
def text_size(rect, multiline, text, fitter):
    widget = SimpleNamespace(rect=rect, field_flags=4096 if multiline else 0, field_name='texto')
    try:
        fitter(widget, text)
        return widget.text_fontsize
    except ValueError:
        return 0


@lru_cache(maxsize=256)
def samo_layout_error(kind, text):
    with fitz.open() as doc:
        page = doc.new_page()
        try:
            if kind == 'ubicacion':
                samo.location_shape(page, samo.RECTS['ubicacion'][0], text)
            else:
                samo.free_text_shape(page, samo.RECTS['solicitudes'][0], text)
        except ValueError as exc:
            return str(exc)
    return ''


def validate_values(template, values, fields, fitter):
    issues = []
    specs = {field['name']: field for field in fields}
    for key, value in values.items():
        base = key.split(':')[-1] if template in samo.TEMPLATES else key
        if template == tarv.TEMPLATE and key.startswith(tarv.SECOND_PREFIX) and tarv.same_prescriptions(values):
            continue  # El borrador oculto no se imprime.
        if not isinstance(value, str) or not value.strip():
            continue  # Los campos vacíos se pueden completar a mano.
        if template in samo.TEMPLATES and base in ('texto_libre', 'ubicacion'):
            prefix = key[:-len(base)]
            if base == 'texto_libre' and not values.get(prefix + 'solicitudes_texto_libre', False):
                continue
            error = samo_layout_error(base, value)
            if error:
                issues.append(FieldIssue(key, 'error', error))
            continue
        title = film.LABELS.get(key, key) if template == 'Film Array' else base
        is_date = 'fecha' in normalized(title)
        if template == 'Film Array' and key in {row[i] for row in film.ANTIBIOTIC_ROWS for i in (1, 2)}:
            is_date = True
        if is_date:
            try:
                datetime.strptime(value.strip(), '%d/%m/%Y')
            except ValueError:
                issues.append(FieldIssue(key, 'error', 'Fecha inválida. Usá DD/MM/AAAA o dejá el campo vacío.'))
                continue
        if ((template in samo.TEMPLATES and base in samo.NUMERIC_CELLS)
                or (template == hiv.TEMPLATE and base == 'paciente_dni')):
            try:
                samo.numeric_value(base, value)
            except ValueError as exc:
                issues.append(FieldIssue(key, 'error', str(exc)))
            continue
        if template in samo.TEMPLATES and base == 'solicitudes':
            continue  # Las solicitudes usan su propio dibujo según el modo elegido.
        spec = specs.get(base)
        if not spec or spec['type'] != fitz.PDF_WIDGET_TYPE_TEXT or 'rect' not in spec:
            continue
        size = text_size(tuple(spec['rect']), spec['multiline'], value, fitter)
        if size == 0:
            issues.append(FieldIssue(key, 'error', 'El texto no entra de forma legible en el PDF. Acortalo.'))
        elif size < 7:
            issues.append(FieldIssue(key, 'warning', 'Se imprimirá con letra pequeña. Revisá el PDF o acortá el texto.'))
    if template in (tarv.TEMPLATE, hiv.TEMPLATE):
        names = values.get('paciente_nombres', '')
        surname = values.get('paciente_apellido', '')
        birth = values.get('paciente_fecha_nacimiento', '')
        sex = 'F' if values.get('paciente_genero_f') else 'M' if values.get('paciente_genero_m') else ''
        try:
            tarv.patient_code(names, surname, birth, sex)
        except ValueError:
            missing = []
            first_names = tarv.normalize(names).strip().split()
            if not first_names or len(first_names[0]) < 2:
                missing.append('paciente_nombres')
            if len(tarv.normalize(surname).strip()) < 2:
                missing.append('paciente_apellido')
            if not birth.strip():
                missing.append('paciente_fecha_nacimiento')
            if not sex:
                missing.append('paciente_genero_f')
            for key in missing:
                issues.append(FieldIssue(key, 'error', 'Completá este dato para calcular el código del paciente.'))
    return issues
