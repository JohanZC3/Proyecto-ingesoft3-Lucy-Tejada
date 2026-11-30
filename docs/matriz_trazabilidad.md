# Matriz de trazabilidad

CAR → ON → endpoints → pantallas → pruebas. Se actualiza al cerrar cada fase.

**Última actualización:** Release 2.0 (reportes, dashboards, seguridad y desempeño).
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
| CAR-08 Dashboards interactivos | ON-3 | `GET /dashboards/matricula`, `/geografico`, `/asistencia`, `/evaluaciones`, `/programas`, `/desercion` | `/admin/dashboard` (4 indicadores, 7 gráficas con tabla equivalente, filtros por período y programa) | `api/test_reportes.py::test_dashboards`, `test_dashboard_usa_cache`, `e2e/test_informes.py::test_dashboard_muestra_indicadores_y_responde_a_filtros` | Implementado |
| CAR-10 Auditoría de inicios de sesión y modificaciones | ON-5 | Automática (eventos de SQLAlchemy, `app/modulos/auditoria/automatica.py`); `GET /auditoria`, `GET /auditoria/entidades` | `/admin/auditoria` (filtros usuario, acción, entidad, fechas; detalle antes/después) | `api/test_auditoria.py` (crear/actualizar/eliminar con usuario, IP y diferencias; sin claves; sin ruido de login; filtros), `api/test_auth.py::test_login_incorrecto_y_auditoria` | Implementado |
| CAR-11 200 usuarios concurrentes, < 4 s | ON-1 | Índices (sección 6.4), paginación, agregaciones en SQL, caché TTL 60 s en dashboards, `GZipMiddleware`, WAL, turno de escritura sin trabajo pesado | — | `tests/carga/locustfile.py`; [informe_carga.md](informe_carga.md): p95 0,16 s con 200 usuarios | Implementado (repetir en el servidor del Centro) |
| CAR-12 Diseño responsivo | ON-1 | — | Todas; menú agrupado y hamburguesa, tablas con scroll, etiquetas abreviadas en gráficas móviles | `e2e/test_responsivo.py` (18 pantallas × 360/768/1280 px sin desborde), `e2e/test_informes.py` (menú móvil) | Implementado (falta verificación manual en Firefox, Edge y Safari) |
| ON-1 Integración Alcaldía (stub CSV) | ON-1 | `POST /integracion-alcaldia/importar`, `GET /integracion-alcaldia/exportar`, `GET /integracion-alcaldia/plantilla` | `/admin/integracion` | `api/test_integracion_alcaldia.py` | Implementado ([documentación](integracion_alcaldia.md)) |

## Releases siguientes

| CAR | ON | Release | Estado |
|-----|----|---------|--------|
| CAR-13 a CAR-19 Biblioteca | ON-4 | 3.0 | Pendiente |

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
