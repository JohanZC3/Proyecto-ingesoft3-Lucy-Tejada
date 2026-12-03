# Manual técnico — Plataforma de Gestión Centro Cultural Lucy Tejada

**Versión:** 3.0.0 · **Público:** equipo de desarrollo, mantenimiento futuro y evaluación académica.
Complementa el [plan de implementación](../plan_implementacion_lucy_tejada.md) (decisiones y supuestos) y la [matriz de trazabilidad](matriz_trazabilidad.md).

## 1. Resumen de la arquitectura

**Monolito modular**: una sola aplicación FastAPI (un proceso, desplegable con `docker compose up`) que sirve:

- la **API REST** bajo `/api/v1` (JSON, documentada en `/docs`), y
- las **páginas web** (HTML con Jinja2 + Bootstrap 5 + JavaScript sin framework), que consumen esa misma API con `fetch`.

Por qué (para la sustentación): un monolito modular es lo más simple que cumple los requisitos. Un solo despliegue, una sola base de datos y transacciones locales, sin la complejidad operativa de microservicios. La separación por módulos (`app/modulos/*`) da cohesión y permite extraer un módulo en el futuro si hiciera falta.

### 1.1 Contexto (C4 nivel 1)

```mermaid
flowchart LR
    est([Estudiante]) --> P
    edu([Educador]) --> P
    adm([Administrador]) --> P
    bib([Bibliotecario]) --> P
    pub([Público / lector]) -->|catálogo y encuestas, sin login| P
    P["Plataforma de Gestión<br/>Centro Cultural Lucy Tejada"]
    P <-->|archivos CSV: importar inscritos / exportar estudiantes| ALC[(Plataforma de la<br/>Alcaldía de Pereira)]
```

### 1.2 Contenedores (C4 nivel 2)

```mermaid
flowchart TB
    nav[Navegador<br/>HTML + Bootstrap + JS fetch] -->|HTTPS| caddy[Caddy<br/>proxy inverso + TLS<br/>solo en producción]
    caddy --> app
    nav -. local/LAN HTTP .-> app
    subgraph app[Aplicación FastAPI + Uvicorn · 2–4 workers]
        pag[Páginas Jinja2] --- api[API REST /api/v1]
    end
    app -->|SQLModel / SQLAlchemy| bd[(SQLite modo WAL<br/>o PostgreSQL en la demo)]
```

### 1.3 Componentes (C4 nivel 3)

```mermaid
flowchart TB
    subgraph transversal[Transversal]
        seg[seguridad.py<br/>JWT, bcrypt, autenticar/autorizar]
        err[errores.py<br/>formato único de errores]
        mw[middleware<br/>CSP, CSRF por Origin, logs]
        bd[base_datos.py<br/>sesión, PRAGMAs, transaccion_exclusiva]
        aud[auditoria/automatica.py<br/>eventos de SQLAlchemy]
    end
    subgraph academico[Núcleo académico]
        auth --- usuarios --- estudiantes --- educadores
        programas --- matriculas --- asistencia --- evaluaciones
    end
    subgraph informacion[Información]
        reportes[reportes<br/>reportes, exportación, dashboards]
        integ[integracion_alcaldia<br/>adaptador CSV]
    end
    subgraph biblio[Biblioteca]
        lectores[usuarios_biblioteca] --- catalogo --- prestamos
        inventario --- actividades --- encuestas --- informes
    end
```

Cada módulo sigue la misma estructura en capas: **`rutas.py` → `servicio.py` → `modelos.py`** (+ `esquemas.py` para entrada y salida). Las rutas son delgadas: validan con Pydantic, verifican el rol y llaman al servicio. La lógica de negocio (RN-xx) vive en los servicios.

## 2. Stack

| Capa | Tecnología | Archivo de referencia |
|------|-----------|------------------------|
| Lenguaje | Python 3.12 (mín. 3.11) | `Dockerfile` |
| Web / API | FastAPI + Uvicorn | `app/main.py` |
| Validación | Pydantic v2 | `app/modulos/*/esquemas.py`, `app/comun.py` |
| ORM | SQLModel (SQLAlchemy 2) | `app/modulos/*/modelos.py` |
| BD | SQLite (WAL); PostgreSQL vía `DATABASE_URL` | `app/base_datos.py` |
| Plantillas | Jinja2 (autoescape) | `app/templates/` |
| UI | Bootstrap 5 y Chart.js (archivos locales) | `app/static/vendor/` |
| JS | Vanilla, módulos ES; cliente único `api.js` | `app/static/js/` |
| Autenticación | PyJWT + bcrypt (costo 12), cookies HttpOnly | `app/seguridad.py` |
| Límite de peticiones | slowapi | `app/limitador.py` |
| Caché | cachetools `TTLCache` (60 s) | `app/modulos/reportes/dashboards.py` |
| Exportación | openpyxl, reportlab, csv | `app/modulos/reportes/exportacion.py` |
| Pruebas | pytest, TestClient, pytest-playwright, Locust | `tests/` |
| Calidad | ruff (lint y formato) | `pyproject.toml` |
| Despliegue | Docker, docker compose, Caddy, Render + Neon | raíz del repositorio |
| CI | GitHub Actions | `.github/workflows/ci.yml` |

## 3. Estructura del repositorio

```
app/
  main.py            crea la app: middleware, manejadores de error, routers
  config.py          configuración (variables de entorno / .env)
  base_datos.py      motor, PRAGMAs, sesión por petición, transaccion_exclusiva()
  seguridad.py       claves, JWT, dependencias autenticar / autorizar
  errores.py         ErrorNegocio, ErrorNoAutorizado... y formato { error: {...} }
  comun.py           paginación, tipos validados, utilidades
  middleware/        cabeceras de seguridad, CSRF, registro de peticiones
  modulos/           un paquete por módulo (ver 1.3)
  paginas/           rutas HTML y menú por rol
  templates/         plantillas (base.html + carpetas por rol)
  static/            css, js, vendor
datos/semilla/       datos de prueba JSON (generados con scripts/generar_semilla.py)
scripts/             reiniciar_bd, cargar/generar semilla, respaldo, exportar OpenAPI
tests/               unitarias/, api/, e2e/, carga/
docs/                manuales, protocolo, trazabilidad, informes, openapi.json, capturas
```

## 4. Modelo de datos

29 tablas (14 del núcleo y 15 de la biblioteca), creadas con `SQLModel.metadata.create_all`. Todas tienen `id`, `creado_en` y `actualizado_en`. Las fechas se guardan en UTC.

- **Núcleo:** `usuarios`, `refresh_tokens`, `consentimientos`, `estudiantes`, `educadores`, `programas`, `periodos`, `grupos`, `horarios_grupo`, `matriculas`, `sesiones_clase`, `asistencias`, `evaluaciones`, `auditoria`.
- **Biblioteca:** `bib_usuarios`, `bib_atenciones_sala`, `bib_consultas_referencia`, `bib_materiales`, `bib_ejemplares`, `bib_donaciones`, `bib_descartes`, `bib_prestamos`, `bib_actividades`, `bib_inscripciones_actividad`, `bib_asistencias_actividad`, `bib_encuestas`, `bib_encuesta_preguntas`, `bib_encuesta_respuestas`, `bib_respuesta_detalle`.

El diagrama entidad-relación está en la sección 6.3 del plan. Diferencias respecto al plan (todas registradas como supuestos en su sección 14):

| Cambio | Motivo |
|--------|--------|
| `grupos.activo` | Eliminación lógica (RN-18) |
| `bib_usuarios.nombre_acudiente`, `telefono_acudiente` | Menores de edad (S-26) |
| `bib_materiales.activo`, `texto_busqueda` | Retiro lógico; búsqueda sin tildes (S-30) |
| `bib_prestamos.recibido_por` | Trazabilidad de la devolución |
| `evaluaciones`: único (`matricula_id`, `corte`) | Una evaluación por corte (S-14) |
| `horarios_grupo.dia_semana` como entero | Ordenar por día en SQL |

**Índices:** los de la sección 6.4 del plan, más los de las llaves foráneas consultadas con frecuencia.

**Datos sensibles:** no existe ninguna columna de diagnóstico ni de salud. Los hash de claves y de tokens nunca se copian a la auditoría.

## 5. Decisiones técnicas importantes

1. **SQLite con transacciones exclusivas (D-1).** Activa WAL, `foreign_keys` y `busy_timeout=5000` en cada conexión. `transaccion_exclusiva()` emite `BEGIN IMMEDIATE` en SQLite; en PostgreSQL los servicios usan `with_for_update()`. Se usa en inscripción (RN-04), préstamo y devolución (RN-12), donaciones (RN-14) e inscripción a actividades (RN-15). Hay pruebas de concurrencia: 8 inscripciones y 6 préstamos simultáneos, y solo uno tiene éxito.
2. **Turno de escritura en peticiones que modifican datos (S-18).** Todo POST, PUT, PATCH y DELETE abre su transacción con `BEGIN IMMEDIATE`. Así se evita el error *database is locked* de SQLite cuando una transacción lee y luego escribe con concurrencia. Los GET leen en paralelo.
3. **Nunca trabajo pesado con el turno tomado (S-19).** bcrypt se calcula fuera de la transacción de escritura (`liberar_turno_escritura()`). Este hallazgo salió de la prueba de carga ([informe](informe_carga.md)).
4. **Auditoría automática (CAR-10, RN-10).** Los eventos `after_flush` y `after_flush_postexec` de la sesión registran cada creación, actualización o eliminación con usuario, IP y datos antes/después. Se guarda en la misma transacción que el cambio y no hay código de auditoría en los servicios.
5. **Sesión en cookies HttpOnly.** El token de acceso dura 15 min y el refresh token 7 días; este último se guarda con hash, rota en cada uso y se puede revocar. Las cookies llevan `SameSite=Strict` y `Secure` en HTTPS. Además, las peticiones que modifican datos verifican el encabezado `Origin` (CSRF). La API acepta `Authorization: Bearer` para Swagger y pruebas (S-12).
6. **CSP estricta:** `script-src 'self'` y `style-src 'self'`. No hay scripts ni estilos en línea. Las barras de progreso usan `<progress>` y los anchos se fijan desde JavaScript.
7. **"Vencido" calculado:** un préstamo está vencido si sigue activo y su fecha de vencimiento pasó. No hace falta un proceso programado (S-27).
8. **Caché de dashboards en memoria (60 s, por worker).** Sin Redis, por simplicidad. El efecto es que un dato nuevo puede tardar hasta un minuto en verse en los tableros.

## 6. API

- **Swagger UI:** `/docs` (agrupado por módulo). **Especificación:** [`docs/openapi.json`](openapi.json), que se regenera con `python scripts/exportar_openapi.py`. Son 74 rutas y 108 operaciones.
- **Listados paginados:** `?pagina=1&limite=20` (máximo 100), respuesta `{ datos, total, pagina, limite }`.
- **Errores:** `{ "error": { "codigo", "mensaje", "detalles?" } }` con 400, 401, 403, 404, 409, 422, 429 o 500. Los 409 traen un `codigo` de negocio, por ejemplo `sin_cupo`, `horario_solapado`, `ejemplar_no_disponible` o `prestamos_vencidos`.
- **Rutas públicas (sin login):** `/api/v1/salud`, `/api/v1/auth/login`, `/api/v1/auth/refresh`, catálogo (`/api/v1/biblioteca/catalogo*`), formulario y respuesta de encuestas activas.

## 7. Configuración (variables de entorno)

Se leen de variables de entorno o de un archivo `.env` (plantilla: `.env.example`).

| Variable | Por defecto | Descripción |
|----------|-------------|-------------|
| `ENTORNO` | `local` | `local`, `staging` o `produccion`. En staging y producción la app **no arranca** si `SECRETO_JWT` es el de ejemplo o si `COOKIE_SEGURA` no es `true`. |
| `DATABASE_URL` | `sqlite:///datos/lucy_tejada.db` | En PostgreSQL: `postgresql+psycopg://usuario:clave@host/bd?sslmode=require`. |
| `SECRETO_JWT` | (ejemplo) | Valor aleatorio de 32 caracteres o más: `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `COOKIE_SEGURA` | `false` | `true` detrás de HTTPS (activa también HSTS). |
| `CORS_ORIGENES` | localhost | Lista JSON con el dominio público. |
| `MINUTOS_TOKEN_ACCESO` / `DIAS_REFRESH_TOKEN` | 15 / 7 | Duración de la sesión. |
| `MAX_INTENTOS_LOGIN` / `MINUTOS_BLOQUEO_LOGIN` | 5 / 15 | RN-09. |
| `BCRYPT_RONDAS` | 12 | Costo del hash (mínimo 10 en producción). |
| `LIMITE_PETICIONES_HABILITADO` / `_DEFECTO` / `_AUTH` | true / 1000/minute / 10/minute | slowapi, por IP. |
| `PRESTAMO_PLAZO_DIAS` / `PRESTAMO_MAX_SIMULTANEOS` | 8 / 3 | RN-12 (S-3). |
| `VERSION_POLITICA_DATOS` | 1.0 | Versión del aviso de privacidad que se registra con cada consentimiento. |
| `NIVEL_LOG` | INFO | Nivel de los logs. |
| `WORKERS` (Docker) | 2 (4 en producción) | Procesos de Uvicorn. |
| `FORWARDED_ALLOW_IPS` (Docker) | 127.0.0.1 | Desde dónde se confía en `X-Forwarded-*`. Solo `*` detrás de Caddy o Render. |
| `DOMINIO` (producción) | — | Dominio para Caddy y el certificado TLS. |

## 8. Ejecución, pruebas y calidad

```bash
python -m venv .venv && .venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/reiniciar_bd.py                     # BORRA y carga la semilla
uvicorn app.main:app --reload
pytest                                             # unitarias y API (BD temporal)
playwright install chromium && pytest -m e2e       # navegador: flujos, responsividad, accesibilidad básica
ruff check . && ruff format --check .
```

**CI (GitHub Actions):** el job 1 corre `ruff check`, `ruff format --check` y `pytest`; el job 2 corre las pruebas e2e con Chromium.

**Prueba de carga:** ver [informe_carga.md](informe_carga.md).

## 9. Despliegue

| Entorno | Cómo | BD | HTTPS |
|---------|------|----|-------|
| Local | `uvicorn app.main:app --reload` | SQLite `datos/` | No |
| Instalación en el Centro (LAN) | `docker compose up -d --build` | SQLite en el volumen `datos_bd` | No |
| Producción con dominio | `docker compose -f docker-compose.produccion.yml up -d --build` | SQLite en volumen | Caddy (Let's Encrypt) |
| Demo pública (staging) | Render Blueprint (`render.yaml`) | Neon PostgreSQL (`requirements-postgres.txt`) | La provee Render |

En cada arranque, `scripts/reiniciar_bd.py --si-vacia` crea las tablas que falten y siembra solo si la BD está vacía; **nunca borra datos**. Los pasos detallados y la lista de verificación de salida a producción están en el [manual de administración](manual_administracion.md).

## 10. Limitaciones conocidas

- **Sin migraciones automáticas (sección 3.4).** Un cambio de esquema en producción requiere un script SQL manual y un respaldo previo. `create_all` solo crea tablas nuevas; no modifica las existentes.
- **SQLite serializa las escrituras.** Con la carga medida no fue cuello de botella. Si el uso crece mucho, se migra a PostgreSQL cambiando `DATABASE_URL` (y llevando los datos con un script de exportación).
- **Verificaciones pendientes en un entorno real:** Docker, PostgreSQL y los navegadores Firefox, Edge y Safari no se pudieron probar en el equipo de desarrollo (ver el [protocolo de aceptación](protocolo_pruebas_aceptacion.md)).
- **Dashboards sin caché de servidor:** cada consulta lee los datos confirmados en la base de datos, por lo que varios workers no mantienen copias divergentes. El navegador actualiza los indicadores cada 5 segundos mientras la pestaña está visible; al volver a ella consulta de inmediato. Las mutaciones relacionadas en otras pestañas del mismo navegador también disparan una actualización inmediata.
- **El límite de peticiones es por IP:** si todo el Centro sale a Internet por una sola IP (NAT), ajuste `LIMITE_PETICIONES_DEFECTO`.

## 11. Cómo agregar un módulo nuevo

1. Cree `app/modulos/<nombre>/` con `__init__.py`, `modelos.py`, `esquemas.py`, `servicio.py` y `rutas.py`.
2. Las tablas se registran solas: `importar_modelos()` recorre los `modelos.py`.
3. Agregue el `router` a `ROUTERS_API` en `app/main.py` y, si hace falta, un tag en `TAGS_OPENAPI`.
4. Proteja cada ruta con `autorizar(Rol.x)` y ponga la lógica en el servicio. Use `ErrorNegocio` y los demás errores propios.
5. Escriba las pruebas en `tests/` y actualice la matriz de trazabilidad.
6. La auditoría de las tablas nuevas es automática.
