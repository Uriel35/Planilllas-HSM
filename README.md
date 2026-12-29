# Planillas PDF

Ejecutar `main.py` desde PyCharm. Requiere Python 3.10 o posterior, Tkinter y las dependencias de `requirements.txt`.

Para distribuirla como aplicación en **Windows 10/11 x64** o probar la compilación experimental para **Windows 7 SP1 x64**, ver [la guía de Windows](docs/WINDOWS.md). El repositorio incluye la configuración de PyInstaller y un flujo de GitHub Actions para compilar y probar el ejecutable en Windows. Los usuarios del ejecutable no necesitan instalar Python.

1. Elegí tu perfil profesional o seleccioná **Registrar profesional**, completá tus datos y pulsá **Guardar e ingresar**. Después buscá una planilla por nombre (ignora tildes y mayúsculas).
2. Seleccionala y completá sus campos. Usá la barra lateral del formulario para desplazarte.
3. Pulsá **Guardar PDF** (o **Ctrl+S**) para generar `output/planilla_llena.pdf` y actualizar el visor integrado. **Abrir PDF (Ctrl+O)** abre el último archivo guardado en el visor externo, sin volver a generarlo.

El PDF conserva el diseño de la plantilla y fija los datos para visualizar e imprimir. La plantilla original se conserva. Los formularios recuperan los borradores guardados; si no hay datos previos, comienzan vacíos.

## Organización del proyecto

```text
main.py                 Entrada de la aplicación (ejecutar desde PyCharm)
app/
  application.py        Ventana principal y generación de PDFs
  paths.py              Rutas compartidas, independientes del directorio de ejecución
  forms/                Definiciones de campos y formularios específicos
  ui/                   Tema, casillas, atajos, buscadores, diálogos y visor
  services/             Datos del paciente, profesionales, firmas y guardado
resources/
  templates/            PDFs rellenables utilizados por la aplicación
  originals/            PDFs base, respaldos originales y planillas aún sin configurar
  fields/               Definiciones de campos en JSON
scripts/                Herramientas para construir las plantillas
packaging/              Configuración del ejecutable de PyInstaller
.github/workflows/      Compilación y pruebas automáticas en Windows
docs/                   Guía de distribución para Windows
tests/                 Pruebas automáticas
data/                   Borradores, perfiles y firmas locales
output/                 PDFs generados
```

Para iniciar, seguí ejecutando `main.py`; la lógica principal está en `app/application.py`. El PDF generado se guarda en `output/planilla_llena.pdf`. Los borradores y perfiles existentes se trasladaron a `data/` conservando su contenido.

Desde la raíz del proyecto, con su intérprete Python:

```bash
python main.py
python -m unittest discover -s tests -v
python -m scripts.build_cisticercosis_fields
python -m scripts.form_tools --help
```

Los generadores se ejecutan como módulos (`python -m scripts.nombre_del_script`). En una configuración de PyCharm, elegir **Module name** y escribir, por ejemplo, `scripts.build_cisticercosis_fields`, con la raíz del proyecto como directorio de trabajo. Los generadores de hidatidosis y PCR producen el JSON de campos; `scripts.form_tools add` permite aplicarlo al PDF correspondiente.

`data/`, `output/`, el entorno virtual y las cachés están excluidos de Git. Para trasladar el proyecto conservando perfiles y borradores, copiar también `data/`.

Las carpetas `build/` y `dist/` y las antiguas ubicaciones de datos personales también están excluidas. Estas reglas no retiran archivos que ya estuvieran versionados: comprobar la lista de archivos preparados antes del primer push. La configuración del ejecutable tampoco incluye datos personales. En la aplicación empaquetada para Windows, los archivos modificables se guardan en `%LOCALAPPDATA%\PlanillasPDF`; las rutas locales de esta guía corresponden a la ejecución desde el código fuente.

## Ingreso del profesional

El ingreso identifica un perfil local, sin contraseña ni autenticación. Los perfiles se guardan en `data/profesionales.json`. Apellido y nombre son obligatorios; matrícula, especialidad, contacto y establecimiento son opcionales. Podés registrar varios profesionales y usar **Cambiar / editar profesional** desde la barra lateral.

Se autocompletan los campos profesionales equivalentes de hidatidosis, toxoplasmosis y PCR de virus. El contacto institucional de PCR se carga separado del contacto personal. Matrícula y especialidad se conservan en el perfil para futuras plantillas; las actuales no tienen campos específicos para ellos. Orden de internación y Film Array no tienen equivalencias de texto profesional configuradas, pero admiten insertar la firma PNG.

Podés corregir los datos en cada formulario sin modificar el perfil. Al ingresar, cambiar o editar al profesional, se actualizan los campos profesionales de los borradores con el perfil elegido, incluidos los valores vacíos. Los datos del paciente y sus borradores son compartidos en este equipo, no se separan por profesional. **Nuevo paciente** limpia el paciente y vuelve a completar los datos del profesional activo; conserva todos los perfiles.

Los cambios se guardan al presionar Enter, Tab o Shift+Tab en los campos del formulario, al cambiar de planilla, al guardar el PDF y al cerrar, en `data/datos_formularios.json`. No hay un temporizador de guardado. Incluye datos compartidos, textos, casillas y la última planilla seleccionada. No hace falta generar un PDF para conservar los datos. Si falla el guardado al cerrar, la ventana permanece abierta y muestra el error. Si el JSON está dañado, el programa informa el problema y conserva el archivo sin sobrescribirlo.

Incluye hidatidosis, toxoplasmosis, orden de internación, PCR de virus, Film Array y Tuberculosis, si sus archivos están disponibles. Para agregar otra planilla, primero debe tener campos PDF configurados y luego agregarse a `TEMPLATES` en `app/application.py`. Copiar un PDF escaneado a `resources/originals/` no configura automáticamente sus casilleros.

### SAMO — órdenes de laboratorio

Cada SAMO permite elegir **Estudios en columnas** o **Texto libre**. Texto libre imprime lo escrito en todo el ancho del casillero de solicitudes, sin columnas ni agrupación de serologías, y conserva los saltos de línea (Enter). Al cambiar de modo se conservan tanto los estudios elegidos como el texto libre; solo se imprime la opción activa.

**UBICACIÓN** indica el servicio de destino, por ejemplo «Dermatología» o «Neumotisiología». Se imprime verticalmente en el margen izquierdo, en negrita de 20 puntos; los nombres más largos pueden reducirse hasta 14 puntos. Si no cabe con ese tamaño, se pide acortarlo. Cada SAMO tiene su propia ubicación y modo de solicitudes, también en **PPD y Rx de torax**. Los borradores guardan estos valores y **Nuevo paciente** los limpia.

`python -m scripts.build_samo_fields` regenera la plantilla rellenable a partir del original.

El buscador incluye **PPD + Rx de torax frente y perfil**, **PPD** y **Rx de torax frente y perfil**. Cada estudio se agrega en un SAMO dedicado: la opción combinada prepara dos órdenes, una para PPD y otra para la radiografía. Se conserva el laboratorio ya cargado y se copian la fecha y el establecimiento de la orden de origen. La ubicación predeterminada es **Neumotisiologia** para PPD e **Imagenes** para la radiografía, también en el formulario **PPD y Rx de torax**; se puede editar o dejar vacía. Una orden vacía se reutiliza; volver a elegir un estudio que ya tiene su orden dedicada no lo duplica. Las órdenes siguen imprimiéndose de a dos por página.

### Cisticercosis — envío de muestras

Incluye las dos páginas de `resources/originals/cisticercosis_planilla.pdf`: eventos sospechados, muestras, paciente, clínica, laboratorio, imágenes, epidemiología, sección de triquinosis y médico tratante. Comparte los datos equivalentes del paciente y profesional, guarda borradores y permite insertar la firma PNG. Las preguntas Sí/No permiten dejarlas sin indicar. Los estadios hepáticos elegidos se rodean con un círculo en el PDF.

Los campos están en `app/forms/cisticercosis_fields.py`. Ejecutar `python -m scripts.build_cisticercosis_fields` regenera `resources/templates/cisticercosis_planilla_rellenable.pdf` sin modificar el original.

### Tuberculosis

La planilla **Tuberculosis** reúne baciloscopía, cultivo, prueba de sensibilidad y Gene Xpert. Comparte los datos del paciente y del médico y permite insertar la firma PNG. Incluye una aclaración junto a «Otro» y un resumen de historia clínica al pie. La respuesta sobre tratamiento previo se imprime en los dos lugares previstos en el escaneo.

Ejecutá `python -m scripts.build_tuberculosis_fields` para regenerar la plantilla rellenable a partir de `resources/originals/tuberculosis_planilla.pdf`.

### TARV — recetario

Ingresá nombre(s), apellido(s), sexo M/F y fecha de nacimiento (DD/MM/AAAA). El código se calcula automáticamente: sexo + primeras dos letras del primer nombre + primeras dos letras del apellido + nacimiento en DDMMYYYY, en mayúsculas y sin tildes. Por ejemplo, Juan Carlos Pérez, M, 03/07/1985 produce **MJUPE03071985**. Estos datos se guardan y se comparten con los campos equivalentes de las demás planillas. El código aparece como solo lectura; si faltan datos o la fecha es inválida, se indica qué completar. Los nombres completos se conservan en el borrador; en el PDF se imprime el código.

Código y DNI se comparten entre las dos recetas; el DNI también se reutiliza con las planillas equivalentes. Con **Son iguales** activado, se copia la medicación, otros medicamentos y las casillas de la primera receta a la segunda, cuya fecha es un mes calendario posterior. Si el día no existe en el mes siguiente, se usa el último día de ese mes. La fecha se ingresa como DD/MM/AAAA; si se deja vacía, ambas fechas quedan vacías.

Al desactivar **Son iguales**, aparece el formulario de la segunda receta con su propia fecha, motivo y medicación. Ese borrador se conserva al volver a activar la opción y al cerrar la aplicación. **Nuevo paciente** vacía ambas recetas y activa nuevamente **Son iguales**.

**Inicio**, **Cambio de tratamiento**, **Continuación** y **Excepción al PUCO** son botones de selección única. Con recetas iguales, Inicio y Cambio de tratamiento pasan a Continuación en las siguientes recetas; Continuación y Excepción al PUCO se mantienen.

**Meses** indica el total de recetas: 2 genera una hoja, 4 genera dos, 6 genera tres, 8 genera cuatro, 10 genera cinco y 12 genera seis. Las fechas se calculan desde la fecha original para conservar el día cuando existe en el mes correspondiente. Con recetas diferentes, cada hoja adicional repite las dos medicaciones y suma dos meses a sus fechas; Inicio y Cambio pasan a Continuación en las hojas siguientes. El borrador conserva la selección de meses; reiniciar vuelve a 2.

Cada fila de medicación tiene un buscador por nombre o dosis: escribí, seleccioná un resultado con clic o con ↓ y Enter, y usá **Agregar medicamento** para otra fila. **Quitar** desmarca el medicamento. No se permiten selecciones duplicadas dentro de una receta; escribir una búsqueda sin elegir un resultado no cambia la selección previa.

Los medicamentos elegidos se marcan con **X** en la columna «Comprimidos/mes» de la receta correspondiente. La presentación impresa se muestra como referencia; no se calculan cantidades ni dosis. Los cuatro renglones de **Otros medicamentos** permiten cargar medicamento, dosis diaria y días de tratamiento. Las selecciones se guardan en el borrador, se recuperan al volver y se eliminan con **Nuevo paciente**. La firma PNG se inserta en cada receta de todas las hojas, ampliada y desplazada sobre el rótulo «Firma y sello del médico», que conserva su ubicación original.

`python -m scripts.build_tarv_fields` genera `resources/templates/TARV_recetario_rellenable.pdf` a partir de `resources/originals/TARV_recetario.pdf`, sin modificar el original. El catálogo y las posiciones están en `app/forms/tarv_fields.py`.

### HIV — carga viral y CD4/CD8

Incluye institución, documento, código automático, diagnóstico o seguimiento, gestación, carga viral, CD4/CD8, datos de laboratorio, observaciones, fecha y firma PNG. El código usa la misma regla de TARV y se imprime separado en los cuatro casilleros del PDF. Nombre(s), apellido(s), sexo, nacimiento y DNI se comparten con las planillas equivalentes. La región sanitaria predeterminada es **XI** y el establecimiento **Hospital San Martin de La Plata**; ambos se pueden editar. Diagnóstico/seguimiento y gestante sí/no usan botones de selección única. El correo se calcula automáticamente: **resultadoshivsanmartin@gmail.com** para diagnóstico y **seguimientohivhsm@gmail.com** para seguimiento; queda vacío sin selección. El perfil profesional no reemplaza estos valores. Carga viral y CD4/CD8 se pueden marcar juntos. Los campos de laboratorio pueden dejarse vacíos.

El PDF conserva **HIV a su tamaño y diseño originales en la primera hoja y agrega un SAMO en la segunda hoja**. El PDF original se conserva sin cambios.

Al **Guardar PDF** o **Agregar** a la cola, el SAMO se completa automáticamente con el código del paciente en «Apellido y nombres», documento, sexo, establecimiento y fecha de solicitud. La edad se calcula desde el nacimiento a la fecha de solicitud, o a la fecha actual si aquella está vacía. El nombre y apellido completos no se imprimen en ninguno de los dos formularios. Los campos del SAMO que no tienen equivalencia se dejan vacíos; los borradores SAMO independientes no se modifican.

- **Carga viral** marcada: solicita «Carga viral plasmática de HIV-1».
- **CD4/CD8** marcado: solicita «Recuento de CD4».
- Ambas marcadas: solicita ambos estudios en el mismo SAMO. Sin marcas, los estudios quedan vacíos para completar a mano.

La opción de firma PNG se aplica a ambos formularios. La cola conserva las dos hojas como una única copia. `python -m scripts.build_hiv_fields` regenera la plantilla VIH a partir del PDF original; las posiciones y correspondencias están en `app/forms/hiv_fields.py`.

El **SAMO acompañante** usa **Infectologia** en C.E. y **OMSB24** en diagnóstico por defecto. Sala y cama se recuperan juntas del último SAMO donde se hayan indicado para el paciente actual, incluidas las órdenes adicionales y PPD. Los cuatro campos se pueden editar en el formulario HIV. **Nuevo paciente** limpia sala y cama.

Al elegir **Seguimiento**, aparecen **IUA carga viral** e **IUA CD4** junto a cada estudio. Admiten códigos numéricos, conservan ceros iniciales y se imprimen junto a la determinación como «IUA carga viral: 12345678» o «IUA CD4: 12345678». Son opcionales. En Diagnóstico se ocultan y no se imprimen; sus valores se conservan en el borrador por si volvés a Seguimiento.

Revisá el PDF generado antes de utilizarlo, especialmente textos extensos en casilleros pequeños. Podés insertar una imagen de firma o firmar a mano; no se realiza firma digital criptográfica.

## Cola de PDFs para imprimir

1. Completá una planilla y pulsá **Agregar** o **Ctrl+Enter**, debajo del formulario. No hace falta guardar antes el PDF individual.
2. Seguí completando y agregando otras planillas. Cada clic agrega una copia independiente con los datos y la firma de ese momento, incluidas todas sus páginas.
3. Abrí **Ver cola (N)** en la barra lateral o pulsá **Ctrl+L**. Dentro de la ventana, **↑ / ↓** seleccionan una planilla, **Alt+↑ / Alt+↓** la suben o bajan, **Supr** la quita y **Ctrl+Shift+Supr** vacía la cola con confirmación. **Esc** cierra la ventana.
4. Pulsá **Abrir PDF unificado** o **Ctrl+Enter** dentro de la ventana de cola. Se genera `output/cola_planillas.pdf`, se muestra en la vista previa y se abre en el visor externo para imprimirlo.

Cada botón de la cola también tiene un atajo con **Alt**: **Alt+S** sube, **Alt+B** baja, **Alt+Q** quita, **Alt+V** vacía la cola (con confirmación), **Alt+A** abre el PDF unificado y **Alt+H** activa o desactiva el ahorro de hojas. Funcionan desde cualquier control de esa ventana y respetan los botones deshabilitados.

La cola se guarda automáticamente y se recupera al abrir la aplicación. `data/cola_pdfs.json` contiene el orden y las referencias; las copias PDF se guardan en `data/cola_pdfs_archivos/`. Reordenar escribe solo el índice y los PDFs se cargan de a uno al exportar. Las colas antiguas con PDFs dentro del JSON se leen y se convierten al nuevo formato al modificarlas por primera vez. Para trasladar la cola, copiar el índice y su carpeta de archivos juntos.

Cambiar datos, cambiar de profesional o **Nuevo paciente** no modifica las copias agregadas. Para corregir una copia, quitála y agregá nuevamente el formulario corregido. **Vaciar cola** pide confirmación. Generar o abrir el PDF no vacía la cola. Las copias que ya no se usan se eliminan después de guardar correctamente el índice.

La opción **Ahorrar hojas** está activada por defecto: combina en una hoja dos medias páginas de SAMO, PPD u orden de internación, incluido el SAMO acompañante de HIV, aunque haya otras planillas entre ellas. Completa la primera hoja compatible que tenga espacio libre y conserva el orden relativo de las páginas completas. Por ejemplo, CV/CD4 con su SAMO + TARV de una hoja + SAMO de laboratorio ocupa tres hojas: CV/CD4, ambos SAMO juntos y TARV. Conserva el tamaño de los formularios y las firmas. Solo combina páginas de tamaño compatible cuya mitad inferior esté vacía; una hoja con dos SAMO ya impresos se conserva completa. Podés desactivar la opción para exportar cada página original por separado y respetar estrictamente el orden de la lista. La vista previa indica las hojas finales; la lista indica las páginas de origen.

Si el visor externo bloquea `cola_planillas.pdf`, cerralo antes de regenerarlo. El PDF unificado ya generado se conserva aunque quites elementos o vacíes la cola; se actualiza la próxima vez que abras una cola no vacía. Los datos de la cola están excluidos de Git y del paquete distribuible.

Con **Ahorrar hojas** activado, las medias hojas que sigan libres después de combinar todas las planillas se completan automáticamente con un SAMO en blanco, sin datos del paciente, fecha ni firma, para rellenar a mano. No agrega hojas ni elementos a la cola. Al desactivar la opción se conservan las páginas originales sin estos SAMO adicionales.

## Visor integrado

A la derecha se muestra la plantilla de referencia al seleccionar un formulario. Al pulsar **Guardar PDF**, el visor muestra el archivo generado. Enter y Tab guardan únicamente los datos: no generan ni actualizan el PDF. Los cambios de profesional o firma tampoco actualizan el visor hasta guardar el PDF. Todas las páginas se muestran una debajo de otra y se recorren con scroll; **+**, **−** y **Ajustar** controlan el zoom. Arrastrá el divisor para distribuir el espacio. Cada panel se desplaza por separado.

El visor lee directamente la plantilla o el PDF guardado. **Guardar PDF** no abre ventanas externas; usá **Abrir PDF (Ctrl+O)** cuando lo necesites.

Las páginas se convierten en imágenes solo al acercarse a la zona visible. El visor conserva una caché limitada para volver a páginas recientes sin renderizarlas nuevamente. El desplazamiento y el zoom mantienen la disposición de todas las páginas, incluidas las de distinto tamaño.

## Firma PNG

En **Cambiar / editar profesional**, usá **Cargar PNG de firma** y después **Guardar e ingresar**. Podés ver, reemplazar o quitar la imagen desde el mismo perfil. El PNG se guarda dentro de `data/profesionales.json`, por lo que no depende de conservar el archivo original en su ubicación. Admite hasta 2 MB y 16 millones de píxeles; conviene usar una imagen recortada alrededor de la firma, con fondo transparente.

La opción **Incluir firma PNG en el PDF** permite generar cada PDF con o sin la imagen. Al ingresar o cambiar de profesional, se activa si ese perfil tiene una firma. Se inserta conservando sus proporciones en hidatidosis, PCR, las dos copias de la orden de internación y el casillero del profesional solicitante de Film Array. El casillero de autorización de Film Array se deja libre. Toxoplasmosis no tiene un espacio de firma y la opción queda deshabilitada. En PCR se conserva el campo de aclaración y la imagen se coloca debajo.

Reiniciar los datos del paciente conserva la firma del perfil. Las plantillas originales no se modifican.

## Atajos de teclado

- **Ctrl+F**: enfocar el buscador y seleccionar su texto.
- **Ctrl+A**: seleccionar todo el texto del campo activo, incluidos campos de varias líneas, buscadores, diálogos y campos creados dinámicamente.
- **Ctrl+← / Ctrl+→**: mover el cursor palabra por palabra en todos los campos de texto, incluidos buscadores y diálogos.
- **Ctrl+Shift+← / Ctrl+Shift+→**: seleccionar texto por palabras.
- **Ctrl+R**: iniciar un nuevo paciente; **Deshacer nuevo paciente** permite recuperar los borradores anteriores durante la misma sesión.
- **↓** desde el buscador: entrar a los resultados; **↑ / ↓** para recorrerlos.
- **Enter** desde el buscador o la lista: comenzar a completar el formulario.
- **Esc** en el buscador: limpiar la búsqueda.
- **Tab / Shift+Tab**: campo siguiente / anterior; el formulario se desplaza para mostrar el campo enfocado.
- **Espacio**: marcar o desmarcar la casilla enfocada.
- **Enter** en un campo de varias líneas: insertar una nueva línea.
- **Enter** en un campo de una línea: guardar los datos y avanzar como con Tab. Tab y Shift+Tab también guardan; Enter en campos de varias líneas guarda después de insertar el salto.
- **Ctrl+S**: guardar PDF.
- **Ctrl+Enter**: agregar la planilla actual a la cola. Funciona también con Enter del teclado numérico y desde campos de varias líneas, sin insertar un salto de línea.
- **Ctrl+O**: abrir el último PDF guardado en el visor externo.
- **Ctrl+L**: abrir la cola de PDFs y enfocar su lista.
- **Ctrl+Q**: guardar los datos y cerrar.
- **F1**: mostrar la ayuda de atajos.

## Datos compartidos del paciente

Los datos personales se reutilizan al cambiar de planilla, incluso antes de guardar. Las equivalencias están en `app/services/patient_data.py`: hidatidosis, toxoplasmosis, PCR de virus y orden de internación comparten los campos identificados como equivalentes. Film Array mantiene su borrador independiente.

Film Array muestra los rótulos del PDF y se organiza por secciones. El tratamiento antibiótico se carga en una tabla de tres filas; el tratamiento inmunosupresor usa botones Sí / No / Sin indicar, y los paneles y tipos de muestra usan casillas. Las correspondencias están en `app/forms/film_array_fields.py`, conservando las claves originales para recuperar borradores anteriores. Al exportar también se corrigen los valores antiguos incrustados en los campos de fecha, nombre y DNI de la plantilla.

Los campos que combinan apellido y nombres se muestran como dos entradas: **Apellido(s)** y **Nombre(s)**. Se unen al generar el PDF. Las correcciones y los borrados se transmiten a las demás planillas al abrirlas; los datos clínicos y otros campos particulares conservan su propio borrador.

La cabecera del formulario muestra el paciente, documento y profesional activo y se actualiza mientras completás los datos. **Nuevo paciente**, debajo de la cabecera, vacía todos los borradores, los datos compartidos y las casillas. Conserva los datos del profesional y la cola de impresión, actualiza el JSON y vuelve a mostrar la plantilla de referencia. No borra el PDF ya generado; el próximo guardado lo reemplaza.

**Deshacer nuevo paciente** recupera el paciente y todos los borradores previos, incluso si cambiaste de planilla. Si ya ingresaste datos nuevos, pide confirmación antes de reemplazarlos. Esta recuperación está disponible mientras la aplicación siga abierta y conserva un único paso de deshacer.

## Avisos junto a los campos

Las fechas completas se verifican con el formato DD/MM/AAAA, incluidos días imposibles del calendario. También se señalan los datos faltantes para calcular el código HIV/TARV, los valores inválidos en casilleros numéricos SAMO y los textos que no entran de forma legible en los campos PDF de texto. Los errores impiden guardar el PDF o agregarlo a la cola; el borrador se sigue guardando para poder corregirlo.

Los avisos de letra pequeña permiten continuar. El botón de resumen lleva al primer problema y abre la pestaña SAMO correspondiente si hace falta. Los campos vacíos se pueden completar a mano; para un código HIV/TARV, dejá vacíos todos sus datos de origen o completá el conjunto. Los bloques con dibujo especial, como los estudios SAMO, mantienen sus comprobaciones al generar el PDF.
