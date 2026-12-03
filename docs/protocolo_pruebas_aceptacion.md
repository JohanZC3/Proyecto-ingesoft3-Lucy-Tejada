# Protocolo de pruebas de aceptación

**Proyecto:** Plataforma de Gestión — Centro Cultural Lucy Tejada (incluye el módulo de la Biblioteca Pública Ramón Correa Mejía)
**Versión evaluada:** 3.0.0
**Criterio de aceptación del proyecto:** 100 % de los casos aprobados, con casos específicos del módulo de Biblioteca (sección 2.4 del plan).

## Cómo usar este protocolo

1. Prepare el entorno: `python scripts/reiniciar_bd.py` (o una instalación Docker nueva) con los **datos de demostración**. Las cuentas están en el README.
2. Ejecute cada caso siguiendo los pasos y anote el **resultado obtenido** y el **estado** (Aprobado / Fallido / Bloqueado).
3. Las personas que validan son: Dirección del Centro, el Jefe de la Biblioteca (casos CA-31 a CA-49), el representante de educadores (CA-17 a CA-19) y el representante de estudiantes (CA-10 a CA-16).

**Estado al entregar (30/11/2026):** cada caso que tiene una prueba automatizada se ejecutó y **aprobó** en el equipo de desarrollo (144 pruebas; columna *Resultado obtenido*). La **aceptación del cliente** queda pendiente hasta que los validadores ejecuten el protocolo manualmente. Los casos marcados ⚠ requieren un entorno que el equipo no tenía disponible (Docker, dominio con HTTPS, navegadores distintos de Chrome) y **no se han verificado**.

Abreviaturas de la evidencia automática: `api/` = `tests/api/`, `u/` = `tests/unitarias/`, `e2e/` = `tests/e2e/`.

## Núcleo académico (Release 1.0)

| ID | CAR | Precondiciones | Pasos | Resultado esperado | Resultado obtenido | Estado |
|----|-----|----------------|-------|--------------------|--------------------|--------|
| CA-01 | CAR-01, CAR-03 | Sesión de administrador | Académico → Estudiantes → Registrar estudiante adulto con autorización de datos | Se crea y aparece una clave temporal (≥ 10 caracteres) una sola vez | Automático OK: `api/test_estudiantes.py::test_crear_estudiante_genera_clave_temporal_y_consentimiento` | Pendiente cliente |
| CA-02 | CAR-01 | CA-01 hecho | Registrar otro estudiante con el mismo documento | Rechazo: "Ya existe un estudiante con ese número de documento" | Automático OK: `test_validaciones_de_creacion` | Pendiente cliente |
| CA-03 | CAR-01 | Admin | Registrar un menor (TI, 10 años) sin datos del acudiente; luego sin autorización de datos | Rechazo con mensaje claro en ambos casos | Automático OK: `test_validaciones_de_creacion` | Pendiente cliente |
| CA-04 | CAR-01 | Sesión de estudiante001 | Mis datos → cambiar teléfono y barrio | Se guardan; nombre y documento no son editables por el estudiante | Automático OK: `test_estudiante_edita_solo_su_contacto` | Pendiente cliente |
| CA-05 | CAR-03 | estudiante150 / Temporal2026 | Ingresar; intentar ir a otra página; cambiar la clave por una débil y luego por una válida | Obliga a cambiar la clave; rechaza la débil; con la válida entra a Inscripción | Automático OK: `api/test_auth.py::test_primer_ingreso_exige_cambio_de_clave`, `e2e/test_flujos.py::test_login_con_cambio_de_clave` | Pendiente cliente |
| CA-06 | CAR-03 | Admin | Sistema → Cuentas → Nueva clave temporal para un estudiante; ingresar con ella | Clave nueva funciona y exige cambio; la anterior ya no sirve | Automático OK: `test_restablecer_clave_por_administrador` | Pendiente cliente |
| CA-07 | CAR-09, CAR-10 | Cuenta existente | Ingresar 5 veces con clave errada y luego con la correcta | Bloqueo de 15 min; los intentos aparecen en Auditoría como "Inicio fallido" | Automático OK: `test_bloqueo_tras_cinco_intentos`, `test_login_incorrecto_y_auditoria` | Pendiente cliente |
| CA-08 | CAR-09 | Sesión de estudiante y de educador | Escribir en la barra de direcciones `/admin/estudiantes` y `/admin/auditoria` | "Error 403: No tiene permisos" | Automático OK: `api/test_paginas.py::test_estudiante_no_ve_paginas_de_administracion`, `test_estudiante_no_accede_a_administracion`, `test_educador_no_accede_a_administracion` | Pendiente cliente |
| CA-09 | CAR-09 | Sin sesión | Abrir `/estudiante/horario` | Redirige a Ingresar y, tras ingresar, vuelve a la página pedida | Automático OK: `test_sin_sesion_redirige_a_login` | Pendiente cliente |
| CA-10 | CAR-02 | estudiante150 con clave cambiada | Inscripción → Inscribirme en un grupo abierto | "¡Inscripción realizada!"; los cupos disponibles bajan en 1 | Automático OK: `e2e/test_flujos.py::test_inscripcion_en_linea` | Pendiente cliente |
| CA-11 | CAR-02 | Grupo con 1 cupo (admin cambia el cupo) | Inscribir 2 estudiantes | El segundo recibe "El grupo no tiene cupos disponibles" | Automático OK: `test_admin_inscribe_a_un_estudiante`, `u/test_inscripcion.py::test_sin_cupo_rechaza` | Pendiente cliente |
| CA-12 | CAR-02 | Estudiante inscrito en un grupo de lunes 8–10 | Inscribirse en otro grupo del mismo período en lunes 9–11 | Rechazo: "El horario de este grupo se cruza…" | Automático OK: `test_horario_solapado_rechaza` | Pendiente cliente |
| CA-13 | CAR-02 | — | (Automática) 8 inscripciones simultáneas a un grupo con 1 cupo | Solo 1 tiene éxito | Automático OK: `test_inscripciones_concurrentes_no_superan_el_cupo` | Aprobado (solo verificable de forma automática) |
| CA-14 | CAR-02 | Estudiante inscrito | Retirarme → motivo | Matrícula "Retirada"; el cupo se libera | Automático OK: `test_retiro_libera_cupo` | Pendiente cliente |
| CA-15 | CAR-04 | estudiante001 | Inscripción (Mis matrículas) y Mi horario | Se ven programa, grupo, docente, salón y horario semanal ordenado por día | Automático OK: `api/test_academico.py::test_flujo_completo…` | Pendiente cliente |
| CA-16 | CAR-04 | CA-17 y CA-19 hechos | Mi progreso | % de asistencia y evaluación del corte con comentario | Automático OK: `test_flujo_completo…` | Pendiente cliente |
| CA-17 | CAR-05 | educador1 | Mis grupos → grupo → Abrir lista → marcar → Guardar; luego Historial → Corregir | Asistencia guardada y corregida; se ve el % acumulado | Automático OK: `test_flujo_completo…` | Pendiente cliente |
| CA-18 | CAR-05, CAR-06 | educador2 | Abrir un grupo de educador1 por URL e intentar guardar | Rechazo: "Solo el educador asignado…" | Automático OK: `test_flujo_completo…` (403) | Pendiente cliente |
| CA-19 | CAR-06 | educador1 | Evaluaciones → "Corte 1" → nivel y comentario → Guardar; luego cambiar el nivel | Queda "Registrada"; el cambio corrige la misma evaluación | Automático OK: `test_flujo_completo…` | Pendiente cliente |

## Información, seguridad y desempeño (Release 2.0)

| ID | CAR | Precondiciones | Pasos | Resultado esperado | Resultado obtenido | Estado |
|----|-----|----------------|-------|--------------------|--------------------|--------|
| CA-20 | CAR-07 | Admin | Informes → Reportes → Asistencia, período 2026-2 → Consultar → exportar Excel, PDF y CSV | Tabla paginada con resumen; los 3 archivos abren y respetan los filtros | Automático OK: `api/test_reportes.py::test_exportar_en_los_tres_formatos` (5 reportes × 3 formatos), `test_exportacion_respeta_filtros`, `e2e/test_informes.py` | Pendiente cliente |
| CA-21 | CAR-07, RN-08 | Admin | Reporte Deserción | Tasa = retiradas ÷ matrículas por programa y global | Automático OK: `test_reporte_ocupacion_y_desercion` | Pendiente cliente |
| CA-22 | CAR-08 | Admin | Dashboard; cambiar período y programa; abrir "Ver tabla de datos" | Indicadores y 7 gráficas se actualizan; la tabla muestra los valores exactos | Automático OK: `test_dashboards`, `e2e/test_informes.py::test_dashboard_muestra_indicadores…` | Pendiente cliente |
| CA-23 | CAR-08 | Admin | Distribución geográfica: comuna, municipio y barrio | Estudiantes por zona; "Sin dato" al final | Automático OK: `test_dashboards` | Pendiente cliente |
| CA-24 | CAR-10 | Admin | Editar el barrio de un estudiante; Sistema → Auditoría → entidad "estudiantes" | Registro "Actualizar" con usuario, IP, fecha/hora y barrio anterior → nuevo | Automático OK: `api/test_auditoria.py::test_crear_actualizar_y_eliminar_quedan_auditados` | Pendiente cliente |
| CA-25 | CAR-10 | Admin | Crear un estudiante y revisar la auditoría de "usuarios" | La clave aparece como `***` | Automático OK: `test_la_auditoria_nunca_guarda_claves` | Pendiente cliente |
| CA-26 | CAR-11 | App en el servidor definitivo, 4 workers | Ejecutar Locust con 200 usuarios (ver informe) | p95 < 4 s | Automático OK en desarrollo: p95 1,3 s con 2 workers; la línea base anterior de 0,16 s usaba caché ([informe](informe_carga.md)). ⚠ Repetir en el servidor del Centro con 4 workers | Pendiente (servidor real) |
| CA-27 | CAR-12 | — | Abrir las 25 pantallas a 360, 768 y 1280 px de ancho; usar el menú ☰ | Sin desplazamiento horizontal; las tablas se desplazan dentro de su recuadro | Automático OK (Chromium): `e2e/test_responsivo.py` | Pendiente cliente |
| CA-28 | CAR-12 | Celular Android, iPhone y PC | Repetir CA-05, CA-10 y CA-36 en Chrome, Firefox, Edge y Safari | Funciona igual en todos | ⚠ No verificado: solo se probó en Chromium | Pendiente |
| CA-29 | ON-1 | Admin; plantilla CSV | Sistema → Integración → subir la plantilla en simulación y luego real; Exportar | La simulación no guarda; la real crea estudiantes con clave temporal; omite los ya registrados | Automático OK: `api/test_integracion_alcaldia.py` | Pendiente cliente |
| CA-30 | ON-5 | Instalación de producción | Abrir el sitio con `http://`; revisar el candado; cambiar `SECRETO_JWT` por el de ejemplo y reiniciar | Redirige a HTTPS; certificado válido; la app no arranca con el secreto de ejemplo | Automático OK: validación de configuración y cabeceras (`test_cabeceras_de_seguridad`). ⚠ HTTPS con Caddy no verificado | Pendiente (servidor real) |

## Módulo Biblioteca (Release 3.0)

| ID | CAR | Precondiciones | Pasos | Resultado esperado | Resultado obtenido | Estado |
|----|-----|----------------|-------|--------------------|--------------------|--------|
| CA-31 | CAR-13 | bibliotecario | Lectores → Registrar lector de 8 años sin acudiente; luego con acudiente y autorización | Primero se rechaza; después se crea con categoría "infantil" | Automático OK: `api/test_biblioteca.py::test_registro_de_lector_y_atencion_en_sala`, `u/test_biblioteca_reglas.py::test_categoria_por_edad` | Pendiente cliente |
| CA-32 | CAR-13 | Lector con "atención especial" | Atenciones e historial → registrar "Lectura asistida" | Queda registrada con fecha y responsable; el formulario no pide datos de salud | Automático OK: `test_registro_de_lector_y_atencion_en_sala` | Pendiente cliente |
| CA-33 | CAR-14 | **Sin sesión** | Catálogo de la biblioteca → buscar "garcia marquez" (sin tildes) → abrir un título | Aparecen las obras de García Márquez con disponibilidad; el detalle muestra códigos y ubicación, **sin datos de lectores** | Automático OK: `e2e/test_biblioteca.py::test_catalogo_publico_sin_login`, `test_busqueda_sin_tildes_ni_mayusculas` | Pendiente cliente |
| CA-34 | CAR-14, RN-16 | bibliotecario | Descartar todos los ejemplares de un material; buscarlo en el catálogo público | Ya no aparece | Automático OK: `test_catalogo_publico_sin_login_y_sin_datos_de_lectores` | Pendiente cliente |
| CA-35 | CAR-14 | bibliotecario | Más → Servicio de referencia → registrar consulta | Aparece en la lista | Automático OK: `test_servicio_de_referencia` | Pendiente cliente |
| CA-36 | CAR-15 | bibliotecario | Préstamos → buscar lector → código de un ejemplar disponible → Registrar préstamo | "Préstamo registrado… devolver a más tardar el [hoy + 8 días]" | Automático OK: `e2e/test_biblioteca.py::test_prestamo_y_devolucion` | Pendiente cliente |
| CA-37 | CAR-15, RN-12 | CA-36 hecho | Prestar el mismo ejemplar a otro lector | "El ejemplar no está disponible" | Automático OK: `test_prestamo_y_devolucion`, `u/test_biblioteca_reglas.py::test_no_se_presta_un_ejemplar_no_disponible` | Pendiente cliente |
| CA-38 | CAR-15, RN-12 | Lector con un préstamo vencido (filtro "Vencidos") | Intentar prestarle otro libro; a otro lector, prestarle más del máximo | Rechazo por préstamos vencidos; rechazo por máximo de préstamos | Automático OK: `test_prestamo_vencido_bloquea_nuevos_y_se_calcula`, `test_maximo_de_prestamos_simultaneos` | Pendiente cliente |
| CA-39 | CAR-15 | CA-36 hecho | Devolución rápida con el código; ver el historial del lector | Ejemplar disponible otra vez; el historial muestra el préstamo devuelto | Automático OK: `test_ciclo_prestamo_devolucion_e_historial` | Pendiente cliente |
| CA-40 | CAR-16, RN-15 | bibliotecario | Crear un taller con cupo 1; inscribir 2 lectores; inscribir 2 veces al mismo | El segundo: "sin cupos"; la repetición: "ya está inscrito" | Automático OK: `test_inscripcion_a_actividad_valida_cupo_y_duplicados` | Pendiente cliente |
| CA-41 | CAR-17 | bibliotecario | Crear una actividad de extensión extramuros; registrar 1 asistente identificado y un conteo de 35 | Asistentes = 36; filtro "Solo extramuros" la muestra | Automático OK: `test_actividades_inscripciones_y_asistencia_extramuros` | Pendiente cliente |
| CA-42 | CAR-18 | bibliotecario | Inventario → Ingresar material con clasificación y 2 ejemplares | Se crean 2 ejemplares con códigos BRCM-… consecutivos | Automático OK: `test_inventario_ingreso_estado_descarte_y_donacion` | Pendiente cliente |
| CA-43 | CAR-18, RN-13 | Material con un ejemplar prestado | Enviar a reparación y volver a disponible; descartar sin motivo; descartar el prestado | Reparación OK; el descarte exige motivo; no se descarta un prestado | Automático OK: `test_descarte_exige_que_no_este_prestado_y_es_definitivo` | Pendiente cliente |
| CA-44 | CAR-18, RN-14 | bibliotecario | Donaciones → donante + 1 título nuevo (3) + "Donar ejemplares" de uno existente (2) | Se registran 5 ejemplares con origen "Donación" | Automático OK: `test_donacion_crea_n_ejemplares_con_origen_donacion`, `test_donacion_es_todo_o_nada` | Pendiente cliente |
| CA-45 | CAR-19, RN-17 | bibliotecario | Encuestas → crear (escala, opción única, texto) → Abrir enlace (sin sesión) y responder → Resultados | Respuesta anónima registrada; frecuencias, promedio y comentarios correctos | Automático OK: `test_encuesta_publica_anonima_y_resultados`, `test_tabulacion_de_encuesta` | Pendiente cliente |
| CA-46 | CAR-19 | bibliotecario | Informes → período del mes → Generar → exportar PDF, Excel y CSV | 8 secciones (préstamos, material más prestado, usuarios nuevos, actividades, atenciones, inventario, encuestas) en los 3 formatos | Automático OK: `test_informe_de_gestion_y_dashboard` | Pendiente cliente |
| CA-47 | CAR-19, CAR-08 | bibliotecario | Informes e indicadores | Indicadores de préstamos activos y vencidos, disponibles y lectores; 4 gráficas con tabla | Automático OK: `test_informe_de_gestion_y_dashboard` | Pendiente cliente |
| CA-48 | CAR-09 | Sesiones de bibliotecario, estudiante y educador | Bibliotecario abre `/admin/estudiantes`; estudiante y educador abren `/biblioteca/prestamos` | 403 en todos los casos | Automático OK: `test_bibliotecario_no_accede_a_gestion_academica`, `test_roles_academicos_no_ven_la_biblioteca` | Pendiente cliente |
| CA-49 | CAR-10 | Admin, tras CA-36 | Auditoría → entidad `bib_prestamos` | El préstamo aparece con el usuario bibliotecario | Automático OK: `test_cambios_de_biblioteca_quedan_auditados` | Pendiente cliente |

## Instalación y entrega

| ID | Criterio | Pasos | Resultado esperado | Resultado obtenido | Estado |
|----|----------|-------|--------------------|--------------------|--------|
| CA-50 | Plataforma instalada | En un servidor limpio con Docker: `docker compose up -d --build` | La plataforma responde en `:8000` con los datos de demostración; reiniciar el contenedor no borra datos | ⚠ No verificado (Docker no disponible en el equipo de desarrollo). La lógica de arranque (`--si-vacia`) se probó fuera de Docker | Pendiente |
| CA-51 | Respaldo y restauración | Seguir el manual de administración, secciones 4.1 y 4.3 | Se restaura el respaldo y los datos coinciden | Automático OK (copia consistente): `u/test_scripts.py`. ⚠ La restauración en Docker no se verificó | Pendiente |
| CA-52 | Accesibilidad (ON-5) | Lighthouse (Chrome DevTools) en las pantallas principales | Puntaje de accesibilidad ≥ 90 | Automático OK, reglas básicas en 25 pantallas: `e2e/test_accesibilidad.py`. ⚠ Lighthouse/axe pendiente | Pendiente |
| CA-53 | Documentación | Revisar los manuales técnico, de usuario y de administración | Completos y coherentes con la plataforma | Entregados en `docs/` | Pendiente cliente |

## Resumen

| Concepto | Casos |
|----------|------:|
| Total | 53 |
| Con evidencia automática aprobada | 49 |
| Con verificación pendiente en un entorno real (⚠) | 7 (CA-26, 28, 30, 50, 51, 52 y parcialmente 27) |
| Específicos del módulo Biblioteca | 19 (CA-31 a CA-49) |
| **Aceptación del cliente** | **Pendiente de ejecución** |

## Firmas de aceptación

| Rol | Nombre | Fecha | Firma |
|-----|--------|-------|-------|
| Dirección del Centro Cultural Lucy Tejada | | | |
| Jefe de la Biblioteca Pública Ramón Correa Mejía | | | |
| Representante de educadores | | | |
| Representante de estudiantes | | | |
| Equipo de desarrollo | | | |
