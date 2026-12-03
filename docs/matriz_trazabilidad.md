# Matriz de trazabilidad

CAR → ON → endpoints → pantallas → pruebas. Se actualiza al cerrar cada fase.

**Última actualización:** Release 3.0 (módulo de Biblioteca). Todas las características CAR-01 a CAR-19 implementadas.
Endpoints con prefijo `/api/v1`. Pruebas en `tests/` (`u/` = unitarias, `api/` = API, `e2e/` = navegador).

## Release 1.0

| CAR | ON | Endpoints | Pantallas | Pruebas | Estado |
|-----|----|-----------|-----------|---------|--------|
| CAR-01 Registro y actualización de estudiantes | ON-2 | `GET/POST /estudiantes`, `GET/PUT/DELETE /estudiantes/{id}`, `GET/PUT /estudiantes/me` | `/admin/estudiantes`, `/estudiante/datos` | `api/test_estudiantes.py` (creación, documento único, consentimiento, acudiente, búsqueda, edición, desactivación, edición limitada del propio estudiante, campo obligatorio) | Implementado |
| CAR-02 Inscripción con validación de cupos | ON-2 | `POST /matriculas`, `PATCH /matriculas/{id}/retiro`, `GET /grupos` (cupos disponibles), CRUD `/programas`, `/periodos`, `/grupos`, `/grupos/{id}/horarios` | `/estudiante/inscripcion`, `/admin/grupos`, `/admin/programas` | `u/test_inscripcion.py` (cupo, grupo cerrado, período inactivo, duplicado, cruce de horario, reinscripción, **concurrencia**), `u/test_reglas.py`, `api/test_academico.py`, `e2e/test_flujos.py::test_inscripcion_en_linea` | Implementado |
| CAR-03 Credenciales y cambio de clave temporal | ON-2 | `POST /auth/cambiar-clave`, `POST /usuarios/{id}/restablecer-clave`, `POST /usuarios`; clave temporal en `POST /estudiantes` y `POST /educadores` | `/cambiar-clave`, botón "Nueva clave" en `/admin/*` | `api/test_auth.py::test_primer_ingreso_exige_cambio_de_clave`, `test_restablecer_clave_por_administrador`, `u/test_reglas.py` (política y clave temporal), `api/test_paginas.py::test_clave_temporal_redirige_a_cambiar_clave`, `e2e/test_flujos.py::test_login_con_cambio_de_clave` | Implementado |
| CAR-04 Consulta de matrícula, docente, grupo, salón, horario y progreso | ON-2 | `GET /matriculas/me`, `GET /estudiantes/me/horario`, `GET /estudiantes/me/progreso`, `GET /matriculas/{id}/evaluaciones` | `/estudiante/inscripcion` (mis matrículas), `/estudiante/horario`, `/estudiante/progreso` | `api/test_academico.py::test_flujo_completo…`, `e2e/test_flujos.py::test_inscripcion_en_linea` | Implementado |
| CAR-05 Registro y gestión de asistencia | ON-2 | `GET /educadores/me/grupos`, `GET /grupos/{id}/estudiantes`, `POST /grupos/{id}/sesiones`, `PUT /sesiones/{id}/asistencias`, `GET /grupos/{id}/asistencias` | `/educador/grupos`, `/educador/grupos/{id}` (pestañas Tomar asistencia / Historial) | `api/test_academico.py` (registro, corrección, historial, otro educador → 403) | Implementado |
| CAR-06 Evaluación cualitativa | ON-2 | `POST/PUT/GET /matriculas/{id}/evaluaciones` | `/educador/grupos/{id}` (pestaña Evaluaciones), `/estudiante/progreso` | `api/test_academico.py` (crear, duplicado 409, corregir, otro educador → 403, estudiante ajeno → 403) | Implementado |
| CAR-09 Autenticación por roles | ON-5 | `POST /auth/login`, `/auth/refresh`, `/auth/logout`, `GET /auth/me`; dependencias `autenticar` / `autorizar` en todos los endpoints | `/login`, menú por rol, protección de páginas | `api/test_auth.py` (cookies HttpOnly, 401, bloqueo RN-09, rotación de refresh, logout, CSRF), `api/test_paginas.py`, pruebas de 403 en `test_estudiantes.py` y `test_academico.py`, `e2e/test_flujos.py` | Implementado |

## Release 2.0

| CAR | ON | Endpoints | Pantallas | Pruebas | Estado |
|-----|----|-----------|-----------|---------|--------|
| CAR-07 Reportes filtrables y exportables (Excel, PDF, CSV) | ON-3 | `GET /reportes`, `GET /reportes/{tipo}` (matriculados, asistencia, evaluaciones, ocupacion, desercion), `GET /reportes/{tipo}/exportar?formato=xlsx\|pdf\|csv` | `/admin/reportes` | `api/test_reportes.py` (valores, filtros, paginación, resumen, 5 reportes × 3 formatos, exportación con filtros, permisos), `e2e/test_informes.py::test_menu_movil_y_exportacion_de_reporte` | Implementado |
| CAR-08 Dashboards interactivos | ON-3 | `GET /dashboards/matricula`, `/geografico`, `/asistencia`, `/evaluaciones`, `/programas`, `/desercion` | `/admin/dashboard` (4 indicadores, 7 gráficas con tabla equivalente, filtros por período y programa) | `api/test_reportes.py::test_dashboards`, `test_dashboard_refleja_cambios_confirmados_sin_cache`, `e2e/test_informes.py::test_dashboard_muestra_indicadores_y_responde_a_filtros`, `test_dashboard_actualiza_solo_con_pestana_visible` | Implementado |
| CAR-10 Auditoría de inicios de sesión y modificaciones | ON-5 | Automática (eventos de SQLAlchemy, `app/modulos/auditoria/automatica.py`); `GET /auditoria`, `GET /auditoria/entidades` | `/admin/auditoria` (filtros usuario, acción, entidad, fechas; detalle antes/después) | `api/test_auditoria.py` (crear/actualizar/eliminar con usuario, IP y diferencias; sin claves; sin ruido de login; filtros), `api/test_auth.py::test_login_incorrecto_y_auditoria` | Implementado |
| CAR-11 200 usuarios concurrentes, < 4 s | ON-1 | Índices (sección 6.4), paginación, agregaciones en SQL sin caché de dashboard, polling visible cada 5 s, `GZipMiddleware`, WAL, turno de escritura sin trabajo pesado | — | `tests/carga/locustfile.py`; [informe_carga.md](informe_carga.md): p95 1,3 s con 200 usuarios y 2 workers | Implementado (repetir en el servidor del Centro con 4 workers) |
| CAR-12 Diseño responsivo | ON-1 | — | Todas; menú agrupado y hamburguesa, tablas con scroll, etiquetas abreviadas en gráficas móviles | `e2e/test_responsivo.py` (18 pantallas × 360/768/1280 px sin desborde), `e2e/test_informes.py` (menú móvil) | Implementado (falta verificación manual en Firefox, Edge y Safari) |
| ON-1 Integración Alcaldía (stub CSV) | ON-1 | `POST /integracion-alcaldia/importar`, `GET /integracion-alcaldia/exportar`, `GET /integracion-alcaldia/plantilla` | `/admin/integracion` | `api/test_integracion_alcaldia.py` | Implementado ([documentación](integracion_alcaldia.md)) |

## Release 3.0 — Módulo Biblioteca

Endpoints con prefijo `/api/v1/biblioteca`. Rol `bibliotecario` (supuesto S-1); el administrador también accede.

| CAR | ON | Endpoints | Pantallas | Pruebas | Estado |
|-----|----|-----------|-----------|---------|--------|
| CAR-13 Registro y atención de lectores, sala Conectando Sentidos | ON-4 | `GET/POST /usuarios`, `GET/PUT/DELETE /usuarios/{id}`, `POST/GET /usuarios/{id}/atenciones-sala` | `/biblioteca/lectores` | `u/test_biblioteca_reglas.py::test_categoria_por_edad` (RN-11), `api/test_biblioteca.py::test_registro_de_lector_y_atencion_en_sala` | Implementado |
| CAR-14 Catálogo en línea y servicio de referencia | ON-4 | `GET /catalogo` (**público**), `GET /catalogo/{id}` (**público**), `GET /catalogo/categorias`, `POST/GET /referencia` | `/biblioteca/catalogo` (pública), `/biblioteca/referencia` | `api/test_biblioteca.py::test_catalogo_publico_sin_login_y_sin_datos_de_lectores` (RN-16), `test_busqueda_sin_tildes_ni_mayusculas`, `test_servicio_de_referencia`, `e2e/test_biblioteca.py::test_catalogo_publico_sin_login` | Implementado |
| CAR-15 Préstamo, devolución y disponibilidad | ON-4 | `POST /prestamos`, `PATCH /prestamos/{id}/devolucion`, `GET /prestamos` (estado, lector, ejemplar) | `/biblioteca/prestamos` | `u/test_biblioteca_reglas.py` (RN-12: disponibilidad, lector inactivo, máximo, vencidos, configurable, **concurrencia**), `api/test_biblioteca.py::test_ciclo_prestamo_devolucion_e_historial`, `e2e/test_biblioteca.py::test_prestamo_y_devolucion` | Implementado |
| CAR-16 Talleres, promoción de lectura y sala infantil | ON-4 | `GET/POST /actividades`, `GET/PUT/DELETE /actividades/{id}`, `GET/POST /actividades/{id}/inscripciones`, `DELETE /actividades/{id}/inscripciones/{lector_id}` | `/biblioteca/actividades` | `u/test_biblioteca_reglas.py` (RN-15: cupo, duplicado, sin límite), `api/test_biblioteca.py::test_actividades_inscripciones_y_asistencia_extramuros` | Implementado |
| CAR-17 Asistencia a actividades de extensión (extramuros) | ON-4 | `POST/GET /actividades/{id}/asistencias` (identificada o por conteo); filtro `es_extramuros` | `/biblioteca/actividades` | `api/test_biblioteca.py::test_actividades_inscripciones_y_asistencia_extramuros` | Implementado |
| CAR-18 Inventario: ingreso, clasificación, descarte, donaciones | ON-4 | `GET/POST /materiales`, `GET/PUT/DELETE /materiales/{id}`, `POST /materiales/{id}/ejemplares`, `PATCH /ejemplares/{id}/estado`, `POST /ejemplares/{id}/descarte`, `GET/POST /donaciones` | `/biblioteca/inventario` | `u/test_biblioteca_reglas.py` (RN-13 descarte, RN-14 donación todo o nada), `api/test_biblioteca.py::test_inventario_ingreso_estado_descarte_y_donacion` | Implementado |
| CAR-19 Encuestas de satisfacción e informes de gestión | ON-4, ON-3 | `GET/POST /encuestas`, `GET /encuestas/{id}` (**público** si activa), `PATCH /encuestas/{id}/estado`, `POST /encuestas/{id}/respuestas` (público anónimo o asistido), `GET /encuestas/{id}/resultados`, `GET /informes/gestion` (+ `/exportar?formato=pdf\|xlsx\|csv`), `GET /dashboard` | `/biblioteca/encuestas`, `/biblioteca/encuestas/{id}/responder` (pública), `/biblioteca/informes` | `u/test_biblioteca_reglas.py` (RN-17 tabulación y validación), `api/test_biblioteca.py::test_encuesta_publica_anonima_y_resultados`, `test_informe_de_gestion_y_dashboard` | Implementado |

Transversales de la Release 3.0: permisos por rol (`api/test_biblioteca.py::test_estudiantes_y_educadores_no_acceden…`, `test_bibliotecario_no_accede_a_gestion_academica`, `api/test_paginas.py`), auditoría de las entidades de biblioteca (`test_cambios_de_biblioteca_quedan_auditados`) y responsividad de las 9 pantallas nuevas (`e2e/test_responsivo.py`).

## Infraestructura transversal

| Elemento | Archivo | Pruebas |
|----------|---------|---------|
| `GET /salud` | `app/main.py` | `api/test_salud.py` |
| Formato único de errores | `app/errores.py` | `api/test_salud.py` |
| Cabeceras de seguridad (CSP, HSTS en HTTPS, `no-store` en la API) y CSRF por `Origin` | `app/middleware/cabeceras.py` | `test_cabeceras_de_seguridad`, `test_csrf_origen_extranio_rechazado` |
| Arranque bloqueado con secretos por defecto en staging/producción | `app/config.py` | — |
| PRAGMAs, `transaccion_exclusiva()`, motor de escritura | `app/base_datos.py` | `u/test_base_datos.py` |
| Respaldo consistente | `scripts/respaldo_bd.py` | `u/test_scripts.py` |
| Semilla | `scripts/generar_semilla.py`, `scripts/cargar_semilla.py` | usada por `e2e/` |
