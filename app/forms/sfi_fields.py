"""Ficha SFI. Coordenadas medidas con cada página a 800 píxeles de alto."""
TEMPLATE = 'SFI — síndrome febril inespecífico'
FIELDS = []
LABELS = {}
SECTIONS = {}
YES_NO_PAIRS = {}


def section(page, key, title):
    global current_page
    current_page = page
    SECTIONS[key] = title


def field(key, title, x, y, right, height=10, kind='text'):
    scale = 841.92 / 800
    rect = [v * scale for v in (x, y-height/2, right, y+height/2)]
    FIELDS.append(dict(name=key, page=current_page, rect=rect, type=kind, multiline=height > 20))
    LABELS[key] = title


def check(key, title, x, y):
    field(key, title, x-5, y, x+5, kind='checkbox')


def pair(key, title, yes, no, y):
    check(key+'_si', title, yes, y)
    check(key+'_no', title+' (no)', no, y)
    YES_NO_PAIRS[key+'_si'] = key+'_no'


section(0, 'institucion', 'Establecimiento notificador')
field('institucion', 'Establecimiento', 109, 190, 243)
field('provincia', 'Provincia', 278, 190, 374)
field('departamento', 'Departamento', 426, 190, 535)
field('fecha_notificacion', 'Fecha de notificación', 91, 201, 139)
field('profesional_apellido_nombre', 'Apellido y nombre del notificador', 258, 201, 518)
field('profesional_telefono', 'Teléfono', 52, 216, 176)
field('profesional_email', 'Correo electrónico', 241, 216, 520)
section(0, 'paciente_apellido_nombre', 'Identificación del caso')
field('paciente_apellido_nombre', 'Nombre y apellido', 84, 255, 322)
field('tipo_documento', 'Tipo de documento', 388, 255, 409)
field('paciente_dni', 'Número de documento', 419, 255, 520)
field('paciente_provincia', 'Provincia', 118, 266, 208)
field('paciente_departamento', 'Departamento', 259, 266, 378)
field('paciente_localidad', 'Localidad', 410, 266, 537)
field('paciente_domicilio', 'Calle o manzana', 109, 276, 308)
field('numero', 'Número', 318, 276, 349)
field('piso', 'Piso', 365, 276, 386)
field('depto', 'Departamento del domicilio', 413, 276, 466)
field('cp', 'Código postal', 505, 276, 539)
field('paciente_telefono', 'Teléfono', 52, 288, 135)
field('paciente_fecha_nacimiento', 'Fecha de nacimiento', 206, 288, 258)
field('paciente_edad', 'Edad', 280, 288, 312)
RADIO_GROUPS = {}
RADIO_KEYS = set()
for prefix, title, y, choices in [
    ('nacer', 'Sexo al nacer', 289, [('Femenino',401), ('Masculino',449), ('Indeterminado',511)]),
    ('legal', 'Sexo legal', 300, [('Femenino',98), ('Masculino',145), ('No binario',194)]),
    ('genero', 'Género', 300, [('Mujer cis',272), ('Varón cis',316), ('Mujer trans',367),
                              ('Varón trans',419), ('Desconocido u otro',493)])]:
    options = {}
    for option, x in choices:
        key = prefix+'_'+option.lower().replace(' ', '_')
        options[key] = option
        check(key, title+' · '+option, x, y)
    RADIO_GROUPS[next(iter(options))] = (title, options)
    RADIO_KEYS.update(options)
field('ocupacion', 'Ocupación', 55, 309, 269)
check('indigena', 'Se declara pueblo indígena', 125, 321)
field('etnia', 'Etnia', 156, 320, 267)
section(0, 'fecha_inicio_sintomas', 'Información clínica y tratamiento')
field('fecha_inicio_sintomas', 'Inicio de síntomas', 111, 371, 159)
field('fecha_inicio_fiebre', 'Inicio de fiebre', 249, 371, 301)
check('ambulatorio', 'Ambulatorio', 353, 371)
check('internado', 'Internado', 411, 371)
check('gestante', 'Persona gestante', 485, 371)
field('fecha_consulta', 'Fecha de consulta', 80, 384, 128)
field('primera_consulta', 'Establecimiento de primera consulta', 230, 384, 493)
pair('consulta_previa', '¿Consultó previamente?', 141, 117, 400)
field('fecha_previa', 'Fecha de consulta previa', 168, 398, 226)
pair('hidratacion', 'Hidratación parenteral', 120, 166, 427)
pair('tratamiento', 'Tratamiento previo a la muestra', 208, 235, 437)
check('tratamiento_desconocido', 'Tratamiento previo desconocido', 275, 437)
field('tratamiento_detalle', '¿Qué tratamiento?', 308, 436, 539)
section(0, 'fecha_fum', 'Embarazo y producto de la concepción')
field('fecha_fum', 'Última menstruación', 119, 508, 167)
field('fecha_probable', 'Fecha probable de parto', 258, 508, 307)
field('edad_gestacional', 'Edad gestacional', 377, 508, 413)
pair('multiple', 'Embarazo múltiple', 108, 144, 528)
pair('vivos', 'Nacidos vivos', 107, 145, 547)
field('fecha_parto', 'Fecha de parto', 228, 546, 276)
field('edad_nacer', 'Edad gestacional al nacer', 405, 546, 453)
check('aborto', 'Aborto', 126, 565)
check('mortinato', 'Mortinato', 195, 566)

section(1, 'signo_0', 'Signos, síntomas y otros antecedentes clínicos')
for i, (row, y) in enumerate([
    ('Fiebre ≥ 38 °C|Exantema|Disnea|Síndrome meníngeo', 62),
    ('Cefalea|Prurito|Taquipnea (FR > 25)|Síndrome confusional', 96),
    ('Mialgias|Púrpura|Hipotensión postural o lipotimia|Letargo o irritabilidad', 118),
    ('Artralgia|Petequias|Shock hipovolémico|Aumento progresivo del hematocrito', 164),
    ('Dolor retroocular|Epistaxis|Oligoanuria|Dolor abdominal intenso y continuo', 198),
    ('Dolor abdominal|Gingivorragia|Miocarditis|Vómitos persistentes', 232),
    ('Anorexia|Hemoptisis|Esplenomegalia|Derrame seroso', 265),
    ('Náuseas o vómitos|Hematemesis|Hepatomegalia > 2 cm|Malestar general (astenia)', 288),
    ('Diarrea|Melena|Trombocitopenia|Metrorragia', 322),
    ('Inyección conjuntival|Leucopenia|Ictericia', 345),
    ('Acumulación de líquidos|Choque o dificultad respiratoria|Sangrado grave', 372),
    ('Sangrado de mucosas|Daño orgánico importante|Encefalitis', 415)]):
    for j, title in enumerate(row.split('|')):
        x = [125, 253, [347,347,347,347,347,363,363,364,365,366,367,369][i],
             [531,532,534,534,533,533,535,537,539][min(i,8)]][j]
        dy = {2:12, 3:11, 4:11, 5:4, 7:11, 10:7}.get(i, 0) if j == 2 else 0
        if j == 3:
            dy = [1,2,9,5,4,2,1,4,1][i]
        check(f'signo_{4*i+j}', title, x, y+dy)
field('rx', 'Radiografía de tórax', 104, 450, 543, 18)
field('otros_signos', 'Otros signos y síntomas', 40, 494, 531, 37)

section(2, 'antecedente_0', 'Comorbilidades')
for i, row in enumerate([
    'Sin comorbilidades|Diabetes|Obesidad|Hipertensión arterial',
    'Enfermedad cardíaca|Enfermedad neurológica crónica|Enfermedad respiratoria crónica|Insuficiencia renal crónica',
    'VIH/SIDA|Inmunocomprometido sin VIH|Enfermedad oncológica|Enfermedad endocrinológica',
    'Enfermedad oncohematológica|Alcoholismo|Abuso de drogas|Hemoglobinopatía',
    'Otra enfermedad metabólica|Enfermedad reumatológica']):
    for j, title in enumerate(row.split('|')):
        check(f'antecedente_{4*i+j}', title, [142,274,410,540][j], [61,91,121,146,170][i])
field('otra_enfermedad', 'Otra enfermedad', 308, 171, 401)
section(2, 'hto', 'Laboratorio clínico')
for key, title, x, end in [('hto','Hematocrito (%)',32,51), ('gb','Glóbulos blancos',85,136),
                           ('plaquetas','Plaquetas',357,422), ('vsg','VSG',490,515)]:
    field(key, title, x, 218, end)
for key, x, end in [('N',194,215), ('L',222,239), ('M',248,270), ('B',277,296), ('E',303,324)]:
    field('formula_'+key, 'Fórmula · '+key, x, 218, end)
for key, x, end in [('Urea',36,59), ('Creatinina',123,149), ('ALT-GPT',216,246),
                    ('AST-GOT',305,335), ('FAL',385,420)]:
    field(key.lower(), key, x, 238, end)
section(2, 'hospital', 'Internación')
field('hospital', 'Establecimiento de internación', 110, 286, 321)
field('fecha_internacion', 'Fecha de internación', 391, 286, 451)
pair('uti', 'Terapia intensiva', 122, 97, 297)
field('fecha_uti', 'Ingreso a UTI', 207, 297, 255)
pair('arm', 'Requerimiento de ARM', 381, 355, 297)
field('fecha_arm', 'Fecha de ARM', 423, 297, 468)
field('medico', 'Médico tratante', 80, 308, 305)
field('telefono_medico', 'Teléfono del médico', 408, 308, 523)
pair('fallecio', 'Falleció', 92, 69, 319)
field('fecha_fallecimiento', 'Fecha de fallecimiento', 177, 319, 225)
section(2, 'toma', 'Muestras para diagnóstico etiológico')
field('toma', 'Establecimiento de toma', 141, 361, 534)
field('fecha_muestra_1', 'Primera muestra', 141, 372, 186)
field('fecha_muestra_2', 'Segunda muestra', 418, 372, 464)
for title, x in zip(['Suero','Tejidos','Sangre entera','Plasma','Suero pareado','LCR','Orina','Coágulo'],
                    [83,126,191,233,297,329,363,409]):
    check('muestra_'+title.lower().replace(' ', '_'), title, x, 383)
field('otra_muestra', 'Otra muestra', 436, 382, 511)
PRIORITIES = []
section(2, 'orden_0', 'Sospecha clínica · marcá primero la principal y luego las demás en orden')
for i, title in enumerate(['Dengue','Zika','Fiebre amarilla','Hantavirus','Leptospirosis',
                           'Chikungunya','Encefalitis de San Luis','Fiebre hemorrágica argentina',
                           'Rickettsiosis','Encefalitis equina del oeste','Fiebre del Nilo Occidental',
                           'Paludismo','Otros']):
    x = [142,263,412,546][(i-1)%4] if i else 142
    PRIORITIES.append(f'orden_{i}')
    field(f'orden_{i}', title, x-1, 456+20.5*((i+3)//4), x+11, 16)
check('dssa', 'Dengue sin signos de alarma', 302, 455)
check('dcsa', 'Dengue con signos de alarma', 448, 455)
check('dg', 'Dengue grave', 540, 455)
field('especificar', 'Especificar', 58, 535, 546)
section(2, 'viaje_si', 'Epidemiología y antecedentes')
pair('viaje', 'Viaje en los últimos 45 días', 172, 146, 601)
field('fecha_viaje', 'Fecha de viaje', 225, 601, 273)
field('destino', 'Destinos', 313, 601, 402)
field('fecha_regreso', 'Fecha de regreso', 457, 601, 505)
check('autoctono', 'Autóctono', 173, 622)
check('investigacion', 'En investigación', 263, 622)
check('importado', 'Importado', 323, 622)
for title, x in zip(['País','Provincia','Departamento','Localidad'], [22,156,289,423]):
    field('sitio_'+title.lower(), 'Sitio probable · '+title, x, 659, x+130, 15)
pair('brote', 'Monitoreo de brote en curso', 247, 224, 674)
field('brote_localidad', 'Localidad del brote', 321, 674, 417)
check('vive', 'Vive en el campo, monte o lugar de recreación', 66, 685)
check('trabaja', 'Trabaja allí', 104, 685)
check('actividad', 'Realiza actividades recreativas allí', 181, 685)
pair('campo', 'Estuvo en el campo, monte o lugar de recreación', 368, 338, 685)
field('fecha_campo', 'Fecha de exposición', 402, 685, 450)
field('lugar', 'Lugar de exposición', 477, 685, 518)
pair('animales', 'Contacto con animales', 171, 147, 696)
field('animales_detalle', 'Especificar animales', 236, 696, 334)
pair('similares', 'Conoce casos similares', 141, 115, 706)
field('quienes', '¿Quiénes?', 190, 706, 287)
pair('dengue_previo', 'Tuvo dengue previamente', 157, 128, 740)
field('anio', 'Año del dengue previo', 177, 739, 284)
section(3, 'vacuna_dengue_si', 'Vacunación')
pair('vacuna_dengue', 'Vacunación contra dengue', 298, 272, 63)
field('dosis', 'Número de dosis', 371, 63, 424)
field('fecha_dengue', 'Fecha de vacunación contra dengue', 457, 63, 502)
for key, title, x, y, start in [('amarilla','Fiebre amarilla',105,86,134),
                                ('fha','Fiebre hemorrágica argentina',156,106,191),
                                ('lepto','Leptospirosis',107,117,137)]:
    check('vacuna_'+key, title, x, y)
    field('fecha_'+key, 'Fecha de vacunación · '+title, start, y-1, start+45)
field('fecha_firma', 'Fecha de firma', 274, 141, 327)
