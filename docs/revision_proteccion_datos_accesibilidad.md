# Revisión de protección de datos personales y accesibilidad (ON-5)

**Fecha:** 30/11/2026 · **Versión:** 3.0.0 · **Referencias:** sección 11 del plan, Ley 1581 de 2012, Decreto 1377 de 2013, WCAG 2.1 AA.

Cada punto indica su evidencia (código o prueba automatizada) y su estado. Los pendientes requieren acción del Centro o un entorno que el equipo no tenía disponible.

## 1. Protección de datos personales

| # | Requisito | Implementación | Evidencia | Estado |
|---|-----------|----------------|-----------|--------|
| D1 | Consentimiento informado con versión de la política y fecha | Tabla `consentimientos`; obligatorio al registrar estudiantes y lectores (también en la importación CSV) | `api/test_estudiantes.py::test_crear_estudiante_genera_clave_temporal_y_consentimiento`, `api/test_biblioteca.py::test_registro_de_lector_y_atencion_en_sala`, `test_integracion_alcaldia.py` | ✅ |
| D2 | Menores de edad: autorización del representante legal | Nombre y teléfono del acudiente obligatorios para menores; el consentimiento queda marcado `otorgado_por_acudiente` | `test_validaciones_de_creacion` (`acudiente_requerido`), CA-31 | ✅ |
| D3 | Minimización | Solo los campos de las secciones 6.1 y 6.2; contacto opcional | Modelos en `app/modulos/*/modelos.py` | ✅ |
| D4 | Datos sensibles (salud/discapacidad) | No existe ninguna columna de diagnóstico; solo `requiere_atencion_especial` y tipos de **servicio** en sala; aviso visible en el formulario | `app/modulos/biblioteca/usuarios_biblioteca/modelos.py`, `templates/biblioteca/lectores.html` | ✅ |
| D5 | Acceso restringido al indicador de atención especial | Solo bibliotecario y administrador (todas las rutas `/biblioteca/usuarios*`); el catálogo público no expone lectores | `test_estudiantes_y_educadores_no_acceden_a_la_biblioteca`, `test_catalogo_publico_sin_login_y_sin_datos_de_lectores` | ✅ |
| D6 | Consulta y rectificación por el titular | *Mis datos* (estudiante); corrección por la administración | `test_estudiante_edita_solo_su_contacto` | ✅ |
| D7 | Procedimiento de supresión documentado | Desactivación más anonimización, según el procedimiento | [Manual de administración, 6.1](manual_administracion.md#61-procedimiento-de-supresión-solicitud-del-titular) | ✅ documentado |
| D8 | Auditoría de accesos y modificaciones (CAR-10) | Automática, con usuario, IP y antes/después; las claves se guardan como `***` | `api/test_auditoria.py` (4 pruebas) | ✅ |
| D9 | Contraseñas seguras | bcrypt costo 12; política de clave; clave temporal mostrada una vez; bloqueo por intentos | `u/test_reglas.py`, `api/test_auth.py` | ✅ |
| D10 | Sin datos sensibles en los logs | El log registra método, ruta, estado y duración; sin cuerpos, query strings ni cabeceras | `app/middleware/cabeceras.py`, `app/errores.py` | ✅ |
| D11 | Transporte cifrado (HTTPS) y cookies seguras | Caddy (producción) o Render (demo); `COOKIE_SEGURA` obligatorio fuera de local; HSTS | `docker-compose.produccion.yml`, `app/config.py` | ⚠ Configurado; no verificado en un servidor real |
| D12 | Exportaciones sin secretos | El CSV de integración y los reportes no incluyen hashes ni claves | `test_exportar_y_plantilla` (sin "password") | ✅ |
| D13 | Aviso de privacidad publicado | Texto de autorización en los formularios; versión configurable | `VERSION_POLITICA_DATOS` | ⚠ **El Centro debe redactar y publicar la política oficial** |
| D14 | Respaldo de la información | Copia consistente con la API de SQLite; procedimiento de restauración | `u/test_scripts.py`, manual de administración, sección 4 | ⚠ Programar respaldos y practicar la restauración en el servidor |

## 2. Seguridad (sección 11)

| # | Requisito | Evidencia | Estado |
|---|-----------|-----------|--------|
| S1 | Cabeceras: CSP sin scripts ni estilos en línea, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `no-store` en la API | `test_cabeceras_de_seguridad`; sin errores de CSP en la consola en todas las pantallas (revisión con Playwright) | ✅ |
| S2 | CSRF: SameSite=Strict más verificación de `Origin` | `test_csrf_origen_extranio_rechazado` | ✅ |
| S3 | Límite de peticiones (más estricto en `/auth/*` y en las respuestas públicas de encuestas) | `app/limitador.py`, decoradores en `auth/rutas.py` y `encuestas/rutas.py` | ✅ |
| S4 | Validación con Pydantic de toda entrada; consultas sin SQL concatenado | Esquemas en todos los módulos; SQLAlchemy con parámetros; `contains(..., autoescape=True)` | ✅ |
| S5 | Control de acceso en el backend y verificación de pertenencia | Educador solo en **sus** grupos; estudiante solo en **sus** datos | `test_flujo_completo…` (403), `test_estudiante_no_puede_inscribir_a_otro` | ✅ |
| S6 | Escape de HTML en el frontend (XSS) | Jinja2 con autoescape; en JS, la plantilla `html` escapa todo valor y `crudo()` solo se usa con HTML ya escapado | `app/static/js/ui.js` | ✅ |
| S7 | Sin secretos en el repositorio | `.env` en `.gitignore`; la app no arranca en producción con el secreto de ejemplo | `app/config.py` | ✅ |
| S8 | Confianza en `X-Forwarded-*` solo detrás del proxy | `FORWARDED_ALLOW_IPS=127.0.0.1` por defecto; `*` solo en el compose con Caddy (la app no se publica) | `Dockerfile`, `docker-compose.produccion.yml` | ✅ |

## 3. Accesibilidad (WCAG 2.1 AA como referencia)

**Revisión automática de reglas básicas** (`tests/e2e/test_accesibilidad.py`), aplicada a las **25 pantallas** (públicas y de los cuatro roles):

| Regla | Resultado |
|-------|-----------|
| `lang="es"` y título en cada página | ✅ 25/25 |
| Un solo `<h1>` y sin saltos de nivel en los encabezados | ✅ 25/25 |
| Todo campo con etiqueta asociada (`label`, `aria-label`, `aria-labelledby`) | ✅ 25/25 |
| Todo botón y enlace con nombre accesible | ✅ 25/25 |
| Imágenes con `alt` | ✅ (no hay imágenes informativas sin texto) |
| Ids únicos | ✅ 25/25 |
| Tablas con encabezados `<th>` | ✅ 25/25 |
| Enlace "Saltar al contenido principal" | ✅ 25/25 |

Se comprobó que la revisión sí detecta fallos: en una página con 9 errores plantados, los reportó todos.

**Prácticas aplicadas en el diseño:**
- Foco visible reforzado (contorno amarillo de 3 px).
- Mensajes con `role="alert"` y `role="status"` y regiones `aria-live`.
- Grupos de opciones con `fieldset`/`legend` (asistencia, encuestas).
- Ventanas `<dialog>` nativas (teclado y Esc).
- Barras de progreso nativas `<progress>`.
- **Gráficas con texto alternativo (`aria-label`) y tabla de datos equivalente.**
- Paleta validada para daltonismo (azul y naranja: ΔE CVD 26,6).
- Color de marca `#6a1b4d` sobre blanco con contraste mayor que 4,5:1.
- Diseño sin desbordes a 360 px (CAR-12).
- Catálogo público con búsqueda que no exige tildes.

**Pendientes (no cubiertos por la revisión automática):**

| Pendiente | Responsable | Cómo |
|-----------|-------------|------|
| Puntaje **Lighthouse ≥ 90** (contraste real, orden de foco y demás reglas de axe) | Equipo, antes de la sustentación | Chrome → DevTools → Lighthouse → Accesibilidad, en: catálogo, inscripción, préstamos, dashboard. Anotar el puntaje en CA-52. Alternativa: autorizar la integración de axe-core en las pruebas e2e (supuesto S-24). |
| Prueba con lector de pantalla (NVDA en Windows, VoiceOver en iOS) en el catálogo y en el formulario de encuestas | Equipo con la sala Conectando Sentidos | Recorrer CA-33 y CA-45 solo con teclado y lector de pantalla |
| Zoom al 200 % | Equipo | Repetir las pantallas principales con zoom del navegador al 200 % |
