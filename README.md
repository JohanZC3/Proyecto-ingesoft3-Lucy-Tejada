# Plataforma de Gestión — Centro Cultural Lucy Tejada

Sistema web del Centro Cultural Lucy Tejada (Pereira) con el módulo de la
**Biblioteca Pública Ramón Correa Mejía**. Proyecto del curso Arquitectura de Software (UTP).

- **Arquitectura:** monolito modular — una sola app FastAPI sirve la API REST (`/api/v1`) y las páginas web (Jinja2 + Bootstrap 5 + JS vanilla).
- **Base de datos:** SQLite (modo WAL) con SQLModel; compatible con PostgreSQL cambiando `DATABASE_URL`.
- Plan de trabajo: [plan_implementacion_lucy_tejada.md](plan_implementacion_lucy_tejada.md) · Visión: [vision_alcance_lucy_tejada_biblioteca.md](vision_alcance_lucy_tejada_biblioteca.md)

**Estado actual:** versión 3.0.0. Las 19 características del documento de visión implementadas
(núcleo académico, reportes y dashboards, auditoría, desempeño, responsividad y módulo de Biblioteca),
con 144 pruebas automatizadas. Documentación de entrega en [docs/](docs/):

| Documento | Para |
|-----------|------|
| [Manual de usuario](docs/manual_usuario.md) | Estudiantes, educadores, administración y biblioteca (con capturas) |
| [Manual de administración](docs/manual_administracion.md) | Instalación, HTTPS, respaldos, auditoría, protección de datos y salida a producción |
| [Manual técnico](docs/manual_tecnico.md) | Arquitectura (C4), stack, modelo de datos, API y despliegue |
| [Protocolo de pruebas de aceptación](docs/protocolo_pruebas_aceptacion.md) | 53 casos (19 de la Biblioteca) y firmas |
| [Matriz de trazabilidad](docs/matriz_trazabilidad.md) | CAR → endpoints → pantallas → pruebas |
| [Informe de carga](docs/informe_carga.md) · [Revisión de datos y accesibilidad](docs/revision_proteccion_datos_accesibilidad.md) | CAR-11 · ON-5 |
| [Integración con la Alcaldía](docs/integracion_alcaldia.md) · [OpenAPI](docs/openapi.json) | Adaptador CSV · Especificación de la API |

---

## Requisitos

- Python **3.12** (mínimo 3.11)
- Git
- Opcional: Docker Desktop (para la instalación con `docker compose`)

## Ejecución local

```bash
# 1. Entorno virtual
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Linux / macOS:         source .venv/bin/activate

# 2. Dependencias (use requirements-dev.txt si va a desarrollar o probar)
pip install -r requirements-dev.txt

# 3. Configuración
cp .env.example .env          # Windows: copy .env.example .env

# 4. Crear la base de datos (borra y recrea; carga la semilla)
python scripts/reiniciar_bd.py

# 5. Iniciar
uvicorn app.main:app --reload
```

Abra:

| URL | Qué es |
|-----|--------|
| http://localhost:8000/ | Página de inicio |
| http://localhost:8000/estado | Página de ejemplo que consulta la API con `fetch` |
| http://localhost:8000/docs | Documentación Swagger (OpenAPI autogenerada) |
| http://localhost:8000/api/v1/salud | Estado de la API y la base de datos |

### Cuentas de demostración (datos de semilla)

| Rol | Usuario | Clave |
|-----|---------|-------|
| Administrador | `admin@lucytejada.test` | `Admin2026` |
| Educador | `educador1@lucytejada.test` … `educador8@…` | `Educador2026` |
| Estudiante | `estudiante001@lucytejada.test` … `estudiante149@…` | `Estudiante2026` |
| Estudiante nuevo (primer ingreso, debe cambiar la clave) | `estudiante150@lucytejada.test` | `Temporal2026` |
| Bibliotecario | `bibliotecario@lucytejada.test` | `Biblioteca2026` |

El catálogo de la biblioteca es público: http://localhost:8000/biblioteca/catalogo

La semilla (`datos/semilla/*.json`) se regenera con `python scripts/generar_semilla.py` y se carga con
`python scripts/reiniciar_bd.py`. **Son datos ficticios solo para pruebas y demostración.**
En Swagger (`/docs`) haga login con `POST /auth/login`, copie `token_acceso` y péguelo en **Authorize**.

## Instalación con Docker (instalación en el Centro)

```bash
docker compose up --build                                        # red local, HTTP
docker compose -f docker-compose.produccion.yml up -d --build     # con dominio y HTTPS (Caddy)
```
Detalles en el [manual de administración](docs/manual_administracion.md). Demo pública: `render.yaml` (Render + Neon).

La base de datos vive en el volumen `datos_bd` (sobrevive a reinicios y actualizaciones de la imagen).
En el primer arranque se crea la BD y se carga la semilla; los arranques siguientes no borran datos.
Número de procesos: variable `WORKERS` (por defecto 2).

## Pruebas y calidad

```bash
pytest                    # unitarias + API (usa una BD temporal, no la de desarrollo)
pytest -m e2e             # end-to-end con navegador (requiere: playwright install chromium)
# Prueba de carga (CAR-11): ver docs/informe_carga.md
locust -f tests/carga/locustfile.py --host http://127.0.0.1:8000 --headless -u 200 -r 10 -t 3m
ruff check .              # lint
ruff format .             # formato
```

GitHub Actions ejecuta `ruff check`, `ruff format --check` y `pytest` en cada push y pull request.

## Scripts

| Script | Uso |
|--------|-----|
| `python scripts/reiniciar_bd.py` | Borra y recrea las tablas y carga `datos/semilla/*.json`. Opciones: `--sin-semilla`; `--si-vacia` (no borra: siembra solo si la BD está vacía; lo usan Docker y la demo). |
| `python scripts/generar_semilla.py` | Regenera los JSON de semilla (determinista). |
| `python scripts/cargar_semilla.py` | Solo carga la semilla. |
| `python scripts/respaldo_bd.py` | Copia consistente de la BD SQLite en `datos/respaldos/`. |
| `python scripts/exportar_openapi.py` | Exporta la especificación a `docs/openapi.json`. |

## Estructura

```
app/
  main.py            crea la app, middleware y routers
  config.py          configuración desde .env
  base_datos.py      motor, PRAGMAs, sesión, transaccion_exclusiva()
  errores.py         errores propios y formato único de error
  limitador.py       límite de peticiones (slowapi)
  middleware/        cabeceras de seguridad y registro de peticiones
  modulos/           un paquete por módulo: rutas -> servicio -> modelos
  paginas/           rutas HTML (Jinja2) y menú por rol
  templates/         plantillas
  static/            css, js (api.js centraliza fetch), vendor (Bootstrap, Chart.js)
datos/semilla/       datos de prueba en JSON (un archivo por tabla)
scripts/             mantenimiento
tests/               unitarias, api, e2e, carga
docs/                manuales, protocolo de pruebas, trazabilidad, openapi.json
```

## Convenciones

- Código, tablas y endpoints en español **sin tildes ni eñes**; textos visibles con tildes.
- Commits: Conventional Commits + CAR, p. ej. `feat(matriculas): validar cupo con transaccion [CAR-02]`.
- Ramas: `main` (producción), `develop` (staging), `feature/<modulo>-<descripcion>`.
