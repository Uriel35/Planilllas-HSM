"""Campos medidos sobre el escaneo renderizado a 848 × 1200 px."""

TEMPLATE = 'Tuberculosis'
PDF_NAME = 'tuberculosis_planilla_rellenable.pdf'

FIELDS = []


def scan_rect(rect):
    x0, y0, x1, y1 = rect
    return (x0 * 595 / 848, y0 * 842 / 1200, x1 * 595 / 848, y1 * 842 / 1200)


def field(name, label, rect, kind='text'):
    FIELDS.append({'name': name, 'label': label, 'type': kind, 'rect': scan_rect(rect)})


field('institucion', 'Hospital', (209, 146, 440, 166))
field('consultorio_externo', 'Consultorio externo (C/E)', (470, 146, 514, 167))
field('sala', 'Sala', (570, 148, 623, 169))
field('cama', 'Cama', (680, 146, 742, 167))
field('paciente_apellido_nombre', 'Apellido y nombres', (249, 199, 556, 219))
field('fecha_solicitud', 'Fecha', (608, 201, 736, 222))
field('paciente_documento', 'Documento (tipo y número)', (255, 225, 379, 245))
field('paciente_fecha_nacimiento', 'Fecha de nacimiento', (460, 228, 551, 250))
field('paciente_edad', 'Edad', (593, 227, 623, 247))
field('paciente_genero_f', 'Sexo femenino', (679, 236, 690, 247), 'checkbox')
field('paciente_genero_m', 'Sexo masculino', (714, 236, 725, 247), 'checkbox')
field('paciente_nacionalidad', 'Nacionalidad', (208, 254, 314, 273))
field('paciente_domicilio', 'Domicilio', (391, 254, 741, 273))
field('paciente_localidad', 'Localidad', (188, 282, 316, 301))
field('paciente_departamento', 'Partido / departamento', (405, 282, 522, 301))
field('paciente_provincia', 'Provincia', (594, 280, 745, 299))
field('paciente_obra_social', 'Obra social', (198, 310, 413, 330))
field('paciente_numero_afiliado', 'Número de afiliado', (518, 308, 716, 329))
field('paciente_pais_anterior', 'País de residencia anterior', (287, 346, 528, 365))
field('paciente_telefono', 'Teléfono del paciente', (594, 344, 744, 365))
field('tratamiento_previo_si', 'Tratamiento previo para tuberculosis', (366, 387, 386, 401), 'checkbox')
field('tratamiento_previo_no', 'Sin tratamiento previo', (443, 387, 463, 401), 'checkbox')
field('baciloscopia', 'Baciloscopía', (222, 473, 242, 487), 'checkbox')
field('cultivo', 'Cultivo', (326, 473, 347, 486), 'checkbox')
field('prueba_sensibilidad', 'Prueba de sensibilidad', (531, 471, 552, 484), 'checkbox')
field('gene_xpert', 'Gene Xpert', (670, 469, 689, 483), 'checkbox')
field('baciloscopia_diagnostico', 'Para diagnóstico', (239, 524, 251, 536), 'checkbox')
field('muestra_primera', 'Primera muestra', (492, 522, 503, 534), 'checkbox')
field('muestra_segunda', 'Segunda muestra', (540, 522, 552, 534), 'checkbox')
field('muestra_tercera', 'Tercera muestra', (590, 521, 602, 533), 'checkbox')
field('baciloscopia_control', 'Para control de tratamiento', (301, 560, 313, 572), 'checkbox')
field('mes_tratamiento', 'Mes de tratamiento', (515, 546, 732, 567))
field('muestra_tipo', 'Muestra', (188, 598, 407, 617))
field('resultado_baciloscopia', 'Resultado de la baciloscopía', (600, 595, 726, 614))
field('profesional_apellido_nombre', 'Nombre y apellido del médico', (315, 642, 726, 662))
field('profesional_telefono', 'Teléfono del médico', (185, 677, 418, 697))
field('profesional_email', 'Correo electrónico del médico', (472, 675, 731, 696))
field('cultivo_sintomatico_respiratorio',
      'Sintomático respiratorio con dos o más baciloscopías de esputo negativas',
      (589, 777, 601, 789), 'checkbox')
field('cultivo_extrapulmonar', 'Enfermedad extrapulmonar', (301, 800, 313, 812), 'checkbox')
field('antecedente_tratamiento_no', 'Sin tratamiento previo', (367, 822, 379, 834), 'checkbox')
field('antecedente_tratamiento_si', 'Tratamiento previo', (398, 823, 410, 835), 'checkbox')
field('retratamiento_abandono', 'Recuperado a la pérdida de seguimiento', (473, 823, 485, 835), 'checkbox')
field('falla_tratamiento', 'Falla de tratamiento', (471, 845, 483, 857), 'checkbox')
field('tratamiento_completo', 'Tratamiento completo', (471, 867, 483, 879), 'checkbox')
field('curado', 'Curado', (471, 890, 483, 902), 'checkbox')
field('personal_salud', 'Personal de salud', (125, 913, 137, 925), 'checkbox')
field('privado_libertad', 'Privado de libertad', (310, 913, 322, 925), 'checkbox')
field('nino', 'Niño', (496, 912, 508, 925), 'checkbox')
field('contacto_tb_resistente', 'Contacto de paciente con TB resistente a drogas', (125, 936, 137, 948), 'checkbox')
field('inmunocomprometido', 'Inmunocomprometido', (495, 935, 507, 948), 'checkbox')
field('adiccion_alcohol_drogas', 'Consumo problemático de alcohol y drogas', (125, 958, 137, 971), 'checkbox')
field('diabetico', 'Diabético', (496, 958, 508, 971), 'checkbox')
field('control_foco', 'Control de foco', (125, 981, 138, 994), 'checkbox')
field('otro_antecedente', 'Otro', (495, 982, 507, 994), 'checkbox')
field('otro_antecedente_detalle', 'Aclaración de otro antecedente', (546, 975, 743, 995))
field('firma_solicitante', 'Firma del solicitante', (334, 1000, 553, 1037), 'signature')
field('resumen_historia_clinica', 'Resumen de historia clínica', (121, 1108, 749, 1179), 'multiline')

LABELS = {spec['name']: spec['label'] for spec in FIELDS}
SECTIONS = {
    'institucion': 'Datos del paciente',
    'baciloscopia': 'Estudios requeridos',
    'profesional_apellido_nombre': 'Médico solicitante',
    'cultivo_sintomatico_respiratorio': 'Antecedentes del paciente',
}
YES_NO_PAIRS = {'tratamiento_previo_si': 'tratamiento_previo_no'}
REPEATED_FIELDS = {
    'antecedente_tratamiento_si': 'tratamiento_previo_si',
    'antecedente_tratamiento_no': 'tratamiento_previo_no',
}
