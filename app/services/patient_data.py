"""Equivalencias explícitas de datos del paciente entre plantillas."""
import app.forms.samo_fields as samo
from app.forms import tuberculosis_fields as tuberculosis
from app.forms import sfi_fields as sfi
from app.forms.epidemiologia_fields import LEPTO, MPOX
PATIENT_FIELDS = {
    LEPTO: {
        'paciente_dni': 'dni', 'paciente_edad': 'age', 'paciente_domicilio': 'address',
        'paciente_localidad': 'city', 'paciente_sexo_f': 'female', 'paciente_sexo_m': 'male',
    },
    MPOX: {
        'paciente_dni': 'dni', 'paciente_fecha_nacimiento': 'birth_date', 'paciente_edad': 'age',
        'paciente_domicilio': 'address', 'paciente_localidad': 'city', 'paciente_provincia': 'province',
        'paciente_departamento': 'department', 'paciente_telefono': 'phone',
    },
    sfi.TEMPLATE: {
        'paciente_dni': 'dni', 'paciente_fecha_nacimiento': 'birth_date', 'paciente_edad': 'age',
        'paciente_domicilio': 'address', 'paciente_localidad': 'city', 'paciente_provincia': 'province',
        'paciente_departamento': 'department', 'paciente_telefono': 'phone',
    },
    'Film Array': {
        'text_2gmhq': 'dni', 'text_3rfbn': 'birth_date', 'text_4sctv': 'age',
    },
    'Cisticercosis — envío de muestras': {
        'paciente_dni': 'dni', 'paciente_fecha_nacimiento': 'birth_date',
        'paciente_edad': 'age', 'paciente_genero_f': 'female', 'paciente_genero_m': 'male',
        'residencia_provincia': 'province', 'residencia_localidad': 'city',
    },
    'SAMO — órdenes de laboratorio': {
        'paciente_dni': 'dni', 'paciente_edad': 'age', 'paciente_domicilio': 'address',
        'paciente_genero_f': 'female', 'paciente_genero_m': 'male',
    },
    'HIV — carga viral y CD4/CD8': {
        'paciente_dni': 'dni', 'paciente_nombres': 'given_names',
        'paciente_apellido': 'surname', 'paciente_fecha_nacimiento': 'birth_date',
        'paciente_genero_f': 'female', 'paciente_genero_m': 'male',
        'samo_sala': 'samo_ward', 'samo_cama': 'samo_bed',
    },
    'TARV — recetario': {
        'paciente_dni': 'dni', 'paciente_nombres': 'given_names',
        'paciente_apellido': 'surname', 'paciente_fecha_nacimiento': 'birth_date',
        'paciente_genero_f': 'female', 'paciente_genero_m': 'male',
    },
    tuberculosis.TEMPLATE: {
        'paciente_documento': 'dni',
        'paciente_fecha_nacimiento': 'birth_date', 'paciente_edad': 'age',
        'paciente_domicilio': 'address', 'paciente_localidad': 'city',
        'paciente_departamento': 'department', 'paciente_provincia': 'province',
        'paciente_telefono': 'phone', 'paciente_genero_f': 'female', 'paciente_genero_m': 'male',
    },
    'Hidatidosis — ficha epidemiológica': {
        'paciente_dni': 'dni', 'paciente_fecha_nacimiento': 'birth_date',
        'paciente_edad': 'age', 'paciente_domicilio_actual': 'address',
        'paciente_localidad': 'city', 'paciente_departamento': 'department',
        'paciente_provincia': 'province',
        'paciente_sexo_m': 'male', 'paciente_sexo_f': 'female',
    },
    'Toxoplasmosis — planilla': {
        'Apellido': 'surname', 'Nombre': 'given_names', 'DNI': 'dni',
        'Fecha de Nacimiento': 'birth_date', 'Edad': 'age',
        'Localidad': 'city', 'Pcia': 'province', 'TelCelular': 'phone',
        'Dirección de email': 'email',
    },
    'PCR de virus': {
        'fecha_nacimiento': 'birth_date', 'paciente_telefono': 'phone',
        'residencia_provincia': 'province', 'residencia_departamento': 'department',
        'residencia_localidad': 'city',
    },
    'Orden de internación': {
        f'{part}_{field}': shared
        for part in ('superior',)
        for field, shared in {
            'tipo_y_numero_documento': 'dni',
            'edad': 'age', 'fecha_nacimiento': 'birth_date',
            'domicilio': 'address', 'localidad': 'city',
            'sexo_m': 'male', 'sexo_f': 'female',
        }.items()
    },
}
FULL_NAME_FIELDS = {
    LEPTO: {'paciente_apellido_nombre'},
    MPOX: {'paciente_apellido_nombre'},
    sfi.TEMPLATE: {'paciente_apellido_nombre'},
    'Film Array': {'text_1obcu'},
    'Cisticercosis — envío de muestras': {'paciente_apellido_nombre'},
    'SAMO — órdenes de laboratorio': {'paciente_apellido_nombre'},
    tuberculosis.TEMPLATE: {'paciente_apellido_nombre'},
    'Hidatidosis — ficha epidemiológica': {'paciente_apellido_nombres'},
    'PCR de virus': {'paciente_apellido_nombre'},
    'Orden de internación': {'superior_apellido_y_nombre'},
}


PATIENT_FIELDS[samo.PPD_TEMPLATE] = PATIENT_FIELDS[samo.TEMPLATE].copy()
FULL_NAME_FIELDS[samo.PPD_TEMPLATE] = FULL_NAME_FIELDS[samo.TEMPLATE].copy()


class PatientSession:
    def __init__(self):
        self.values = {}

    def update(self, template, current, original):
        # Solo propagar cambios reales, incluso vacíos y False. Así un borrador
        # anterior no vuelve a introducir información que ya fue corregida.
        for field, shared in PATIENT_FIELDS.get(template, {}).items():
            if field in current and current[field] != original.get(field):
                self.values[shared] = current[field]
        for field in FULL_NAME_FIELDS.get(template, set()):
            for part in ('surname', 'given_names'):
                key = f'{field}:{part}'
                if key in current and current[key] != original.get(key):
                    self.values[part] = current[key]
        if template in samo.TEMPLATES:
            last_specified = None
            for index in range(samo.order_count(current)):
                prefix = samo.order_prefix(index)
                keys = (prefix + 'sala', prefix + 'cama')
                # Guardar el par junto: nunca mezclar la sala de una orden con
                # la cama de otra. Un cambio a vacío también debe propagarse.
                changed = any(current.get(key, '') != original.get(key, '') for key in keys)
                specified = any(str(current.get(key, '')).strip() for key in keys)
                if specified:
                    last_specified = (current.get(keys[0], ''), current.get(keys[1], ''))
                if changed:
                    self.values['samo_ward'] = current.get(keys[0], '')
                    self.values['samo_bed'] = current.get(keys[1], '')
            if last_specified is not None and 'samo_ward' not in self.values:
                self.values['samo_ward'], self.values['samo_bed'] = last_specified

    def apply(self, template, draft):
        result = dict(draft)
        for field, shared in PATIENT_FIELDS.get(template, {}).items():
            if shared in self.values:
                result[field] = self.values[shared]
        for field in FULL_NAME_FIELDS.get(template, set()):
            for part in ('surname', 'given_names'):
                result[f'{field}:{part}'] = self.values.get(part, '')
        return result

    def clear(self):
        self.values.clear()
