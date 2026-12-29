"""Coordenadas en puntos desde la esquina superior izquierda de cada página."""
LEPTO = 'Leptospirosis — ficha epidemiológica'
MPOX = 'Viruela del mono (Mpox) — ficha epidemiológica'


class Ficha:
    def __init__(self, original, pdf, pages):
        self.original, self.pdf, self.pages = original, pdf, pages
        self.fields = []
        self.labels = {}
        self.sections = {}
        self.pairs = {}
        self.groups = {}
        self.hidden = set()

    def section(self, title, page=0):
        self.heading = title
        self.page = page

    def text(self, key, title, left, y, right, height=11, checkbox=False):
        if self.heading:
            self.sections[key] = self.heading
            self.heading = None
        self.labels[key] = title
        self.fields.append((self.page, key, (left, y-height/2, right, y+height/2), checkbox))

    def check(self, key, title, x, y):
        self.text(key, title, x-5, y, x+5, 10, True)

    def pair(self, key, title, yes, no, y, no_y=None):
        self.check(key+'_si', title, yes, y)
        self.check(key+'_no', title+' (no)', no, no_y or y)
        self.pairs[key+'_si'] = key+'_no'

    def group(self, key, title, y, choices):
        options = {}
        for i, (label, x) in enumerate(choices):
            name = f'{key}_{i}'
            self.check(name, title, x, y)
            options[name] = label
            if i:
                self.hidden.add(name)
        self.groups[key+'_0'] = options


lepto = Ficha('Leptospirosis ficha epidemiologica.pdf', 'leptospirosis_rellenable.pdf', 1)
mpox = Ficha('viruela_mono_ficha.pdf', 'viruela_mono_rellenable.pdf', 3)
FICHAS = {LEPTO: lepto, MPOX: mpox}

lepto.section('Datos del paciente')
lepto.text('paciente_apellido_nombre', 'Apellido y nombres', 164, 237, 385, 14)
lepto.text('paciente_edad', 'Edad', 416, 237, 459)
lepto.check('paciente_sexo_f', 'Sexo', 527, 239)
lepto.check('paciente_sexo_m', 'Sexo', 550, 239)
lepto.pairs['paciente_sexo_f'] = 'paciente_sexo_m'
lepto.text('paciente_domicilio', 'Domicilio', 118, 265, 384, 14)
lepto.text('paciente_dni', 'DNI', 412, 265, 565, 14)
lepto.text('paciente_localidad', 'Localidad', 113, 293, 386, 14)
for key, title, x in [('rural','Tareas rurales',210), ('frigorifico','Empleado de frigorífico',339),
                      ('construccion','Obrero de construcción',455), ('otra','Otra',528)]:
    lepto.check('ocupacion_'+key, 'Ocupación · '+title, x, 324)
lepto.section('Síntomas')
lepto.text('fecha_inicio_sintomas', 'Primeros síntomas', 247, 373, 316)
lepto.text('fecha_muestra', 'Toma de muestra', 421, 373, 550)
lepto.pair('hospitalizado', 'Hospitalizado', 265, 297, 390)
lepto.pair('antibiotico', 'Tratamiento antibiótico', 539, 568, 390)
for x, symptoms in [
    (209, ['Ictericia','Inyección conjuntival bilateral','Mialgias en pantorrillas','Mialgias en el resto del cuerpo','Diarrea']),
    (371, ['Cefalea intensa','Síndrome meníngeo','Fiebre de 39 °C o más','Neumonía','Hemorragia pulmonar']),
    (543, ['Insuficiencia renal','Náuseas o vómitos','Anorexia','Erupción cutánea'])]:
    for i, symptom in enumerate(symptoms):
        lepto.check(f'sintoma_{x}_{i}', symptom, x, 414+13*i)
lepto.text('otros_sintomas', 'Otros síntomas', 420, 466, 552)
lepto.section('Datos del laboratorio')
lepto.text('ers', 'ERS (1 hora)', 120, 510, 241)
lepto.text('leucocitos', 'Leucocitos', 126, 533, 241)
lepto.text('plaquetas', 'Plaquetas', 155, 556, 243)
for i, title in enumerate(['Uremia','Bilirrubina directa','TGP','CPK']):
    lepto.group(f'lab_{i}', title, 588+11*i, [('Normal',209), ('Elevada',299)])
lepto.section('Fuente probable de infección')
for i, title in enumerate(['Animales domésticos','Roedores','Alcantarillas','Inundaciones','Ríos o arroyos','Laguna']):
    lepto.check(f'fuente_{i}', title, [263,390,517][i%3], 679+29*(i//3))
lepto.text('otros_contactos', 'Otros contactos', 180, 729, 361)
lepto.section('Notificación')
lepto.text('institucion', 'Establecimiento', 123, 774, 337)
lepto.text('institucion_telefono', 'Teléfono / fax', 404, 774, 543)
lepto.text('institucion_domicilio', 'Domicilio', 94, 794, 316)
lepto.text('institucion_localidad', 'Localidad', 365, 794, 544)
lepto.text('institucion_email', 'Correo electrónico', 87, 815, 301)
lepto.text('profesional_apellido_nombre', 'Médico tratante', 163, 919, 269)

mpox.section('Identificación de la institución')
mpox.text('institucion', 'Establecimiento notificador', 131, 120, 280)
mpox.text('provincia', 'Provincia', 316, 120, 401)
mpox.text('departamento', 'Departamento', 458, 120, 577)
mpox.text('fecha_notificacion', 'Fecha de notificación', 109, 139, 183)
mpox.text('profesional_apellido_nombre', 'Apellido y nombre del notificador', 325, 138, 574)
mpox.text('profesional_telefono', 'Teléfono', 65, 154, 172)
mpox.text('profesional_email', 'Correo electrónico', 246, 154, 575)
mpox.section('Identificación del caso')
mpox.group('documento', 'Tipo de documento', 210, [('DNI',134),('D.E.',165),('Indeterminado',199)])
mpox.text('paciente_dni', 'Número de documento', 221, 211, 280)
mpox.text('paciente_apellido_nombre', 'Apellido y nombre', 354, 209, 580)
mpox.text('paciente_telefono', 'Teléfono', 66, 231, 164)
mpox.text('paciente_fecha_nacimiento', 'Fecha de nacimiento', 247, 234, 313)
mpox.text('paciente_edad', 'Edad', 341, 231, 365)
mpox.text('paciente_provincia', 'Provincia', 139, 259, 249)
mpox.text('paciente_departamento', 'Departamento', 308, 259, 406)
mpox.text('paciente_localidad', 'Localidad', 447, 259, 574)
mpox.group('legal', 'Sexo legal', 279, [('Femenino',126),('Masculino',198),('No binario',269)])
mpox.group('nacer', 'Sexo al nacer', 279, [('Femenino',390),('Masculino',463),('Indeterminado',535)])
mpox.group('genero', 'Género', 299, [('Mujer cis',108),('Varón cis',162),('Mujer trans',226),('Varón trans',290),('Desconocido',356)])
mpox.text('otro_genero', 'Otro género', 385, 298, 577)
mpox.text('paciente_domicilio', 'Calle / manzana', 130, 315, 306)
for key, title, left, right in [('numero','Número',318,355),('piso','Piso',374,399),
                                ('depto','Departamento del domicilio',430,492),('cp','Código postal',541,575)]:
    mpox.text(key, title, left, 315, right)
mpox.section('Información clínica')
mpox.text('fecha_consulta', 'Primera consulta', 129, 362, 199)
mpox.text('fecha_inicio_sintomas', 'Inicio de síntomas', 339, 362, 405)
mpox.pair('exantemas', 'Exantemas', 130, 95, 379)
mpox.text('fecha_exantemas', 'Inicio de exantemas', 226, 381, 297)
mpox.pair('proctitis', 'Proctitis', 444, 410, 379)
mpox.group('lesiones', 'Número de lesiones', 399, [('Menos de 5',137),('Entre 5 y 20',199),('Más de 20',254)])
for prefix, title, x, labels in [
    ('tipo','Tipo de exantema',114,['Máculas','Pápulas','Vesículas','Pústulas','Costra','Otro']),
    ('ubicacion','Ubicación del exantema',229,['Rostro','Miembro superior','Miembro inferior','Torso','Conjuntivas','Mucosa oral','Perianales','Genitales','Otro']),
    ('signo','Otros signos y síntomas',370,['Fiebre >38,5 °C','Cefalea','Mialgias','Dolor lumbar','Astenia','Linfadenopatía','Dolor anorrectal','Sangrado rectal','Tenesmo']),
    ('comorbilidad','Comorbilidades',569,['VIH en tratamiento con CV indetectable','VIH en tratamiento con CV detectable','VIH sin tratamiento','Inmunocomprometido sin VIH','Embarazo'])]:
    mpox.section(title)
    for i, label in enumerate(labels):
        mpox.check(f'{prefix}_{i}', label, x, [463,491,511,525,539,553,567,581,595][i])
mpox.text('observaciones', 'Observaciones / especificar', 151, 609, 578)
mpox.section('Internación')
for key, title, x, y, left in [('internado','Internación',90,649,171),('uti','UTI',291,649,363),
                               ('arm','Asistencia respiratoria mecánica',186,669,258),('fallecido','Fallecimiento',85,689,164)]:
    mpox.pair(key, title, x, x+30, y)
    mpox.text('fecha_'+key, 'Fecha · '+title, left, y+2, left+68)

mpox.section('Antecedentes epidemiológicos', 1)
mpox.pair('caso', 'Contacto con caso sospechoso o confirmado', 58, 57, 177, 163)
mpox.text('fecha_caso', 'Fecha del contacto', 95, 176, 135)
mpox.check('caso_fisico', 'Contacto físico directo, incluido sexual', 227, 203)
mpox.check('caso_material', 'Contacto con materiales contaminados', 291, 217)
mpox.check('caso_estrecho', 'Contacto estrecho sin protección respiratoria', 209, 230)
mpox.text('otro_contacto', 'Otro tipo de contacto', 108, 242, 295)
mpox.pair('viajero', 'Contacto con viajero de otro país', 58, 57, 321, 307)
mpox.text('fecha_viajero', 'Fecha del contacto con viajero', 98, 320, 140)
mpox.text('procedencia', 'Procedencia', 197, 320, 295)
mpox.check('viajero_estrecho', 'Contacto estrecho sin protección respiratoria', 209, 347)
mpox.check('viajero_material', 'Contacto con materiales contaminados', 289, 361)
mpox.check('viajero_fisico', 'Contacto físico directo, incluido sexual', 246, 375)
mpox.pair('viaje', 'Viajes en los últimos 21 días', 53, 57, 418, 404)
mpox.text('lugar', 'Lugar del viaje', 90, 418, 141)
mpox.text('fecha_arribo', 'Arribo a la Argentina', 107, 430, 190)
mpox.pair('relaciones', 'Relaciones sexuales en los últimos 21 días', 51, 57, 485, 471)
mpox.pair('parejas', 'Parejas sexuales nuevas, múltiples u ocasionales', 349, 383, 150)
for i, title in enumerate(['Hombres cis','Mujeres cis','Mujeres trans','Varones trans']):
    mpox.check(f'pareja_{i}', 'Relaciones con · '+title, [393,392,400,400][i], 201+14*i)
mpox.pair('prep', 'Profilaxis preexposición para VIH', 349, 383, 308)
mpox.pair('salud', 'Personal de salud con exposición laboral', 349, 383, 361)
mpox.pair('cuidado', 'Personal de cuidado con exposición laboral', 349, 383, 428)
mpox.group('vacuna', 'Vacunación contra la viruela', 483, [('Sí',349),('No',383),('No sabe',434)])
for row in range(1, 6):
    mpox.section(f'Contacto {row} desde el inicio de síntomas', 1)
    for key, title, left, right in [
        ('nombre','Nombre y apellido',15,140),('dni','DNI',141,198),('telefono','Teléfono',199,276),
        ('domicilio','Domicilio',277,461),('fecha','Fecha del último contacto',462,517),
        ('riesgo','Riesgo alto, medio o bajo',518,595)]:
        mpox.text(f'contacto_{row}_{key}', title, left, 562+25*row, right, 16)
mpox.section('Muestras de laboratorio', 2)
for i, title in enumerate(['Hisopado del contenido vesicular','Hisopado del lecho de una lesión ulcerada',
                           'Costras de lesiones','Hisopado rectal']):
    y = 140+12.7*i
    mpox.pair(f'muestra_{i}', title, 308, 347, y)
    mpox.text(f'fecha_muestra_{i}', 'Fecha de toma · '+title, 370, y, 594)
mpox.section('Firma del notificador', 2)
mpox.text('notificador_nombre', 'Apellido y nombre', 101, 606, 438)
mpox.text('notificador_telefono', 'Teléfono', 475, 606, 594)
