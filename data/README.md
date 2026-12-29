# Datos locales

- `datos_formularios.json`: paciente actual, borradores y última planilla seleccionada.
- `profesionales.json`: perfiles profesionales y firmas cargadas.
- `cola_pdfs.json`: índice y orden de las planillas agregadas a la cola de impresión.
- `cola_pdfs_archivos/`: copias PDF referenciadas por la cola. Copiar junto con el JSON al respaldar o trasladar los datos. Los JSON antiguos con copias incorporadas se convierten al modificar la cola.
- `signatures/`: imágenes de firma conservadas del proyecto anterior.
- `examples/`: archivos de datos de ejemplo conservados del proyecto anterior.

Estos archivos son locales y están excluidos de Git. La aplicación crea los JSON cuando se guardan datos. Para conservar pacientes, borradores y perfiles al trasladar el proyecto, copiar también esta carpeta.
