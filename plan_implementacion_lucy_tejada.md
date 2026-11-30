# Plan de Implementación — Plataforma de Gestión Centro Cultural Lucy Tejada (Módulo Biblioteca)

> **Documento para la IA implementadora.** Este archivo es el plan de trabajo ya definido por el equipo de desarrollo. **No debes rediseñar el plan ni cambiar el stack.** Tu trabajo es ejecutarlo fase por fase, escribiendo el código, las pruebas y la documentación que aquí se piden. Si algo es ambiguo, registra el supuesto en la sección 14 y pregunta antes de continuar.

---

## 0. Instrucciones de trabajo para la IA

1. **Sigue el orden de las fases** (sección 8). No avances a la siguiente fase hasta que yo (el equipo) confirme que la actual está terminada y probada.
2. **No agregues funcionalidades** que no estén en el alcance (sección 2). Nada de "mejoras" no pedidas.
3. **Stack fijo** (sección 3). No propongas alternativas salvo que algo sea técnicamente imposible; en ese caso explícalo y espera mi respuesta.
4. **Trazabilidad:** cada commit, tarea, endpoint y prueba debe referenciar el/los `CAR-xx` que cubre (ej. `feat(inscripciones): validar cupos [CAR-02]`).
5. **Simplicidad primero:** es un proyecto universitario. Prefiere código claro, pocas dependencias y soluciones fáciles de explicar en una sustentación. Evita sobreingeniería (sin microservicios, colas, Redis, Kubernetes, etc.).
6. **Entrega por fase:** al terminar cada fase entrégame (a) el código completo de los archivos creados/modificados, (b) cómo ejecutarlo localmente, (c) cómo probarlo (comandos y casos manuales), (d) un resumen de qué CAR quedaron cubiertos.
7. **Si una respuesta no cabe completa,** divídela en partes numeradas y avísame cuántas serán.
8. **Idioma:** responde en español. Nombres de tablas, columnas, endpoints, variables y código en **español sin tildes ni eñes** (ej. `estudiantes`, `fecha_nacimiento`, `anio`), de forma consistente en todo el proyecto. Los mensajes visibles al usuario van en español con tildes.
9. **Explica brevemente el "por qué"** de las decisiones importantes: el equipo tendrá que sustentarlas ante el profesor.

---

## 1. Contexto del proyecto

- **Curso:** Arquitectura de Software, Universidad Tecnológica de Pereira (UTP).
- **Cliente (ficticio/real del curso):** Centro Cultural Lucy Tejada, Pereira, Colombia. Principal sede administrativa que promueve y gestiona la actividad cultural y la formación artística (danza, música, teatro y artes plásticas).
- **Módulo secundario asignado a este grupo:** Biblioteca Pública Ramón Correa Mejía, que opera dentro del Centro. Facilita acceso libre e inclusivo a la información y la lectoescritura, y atiende a población en condición de discapacidad mediante la sala **Conectando Sentidos**.
- **Problema:** hoy el Centro y la Biblioteca trabajan con registros dispersos, formatos físicos y la plataforma de la Alcaldía de Pereira para inscripciones. No hay plataforma propia, la información no es trazable, no hay reportes oportunos y los procesos de la Biblioteca se documentan a mano.
- **Visión:** sistema web integral que administre de forma centralizada estudiantes, educadores y programas formativos, con reportes y dashboards en tiempo real para administración, e incorpore el módulo de Biblioteca (atención, préstamo, promoción de lectura y escritura, patrimonio documental) en la misma plataforma.

### Objetivos de negocio

| ID | Objetivo |
|----|----------|
| ON-1 | Plataforma propia que reduzca la dependencia de la plataforma de la Alcaldía. |
| ON-2 | Centralizar y automatizar registro, seguimiento y evaluación de estudiantes, educadores y programas. |
| ON-3 | Acceso a información en tiempo real con reportes filtrables y dashboards interactivos. |
| ON-4 | Digitalizar y estandarizar los procesos de la Biblioteca (atención, préstamo, promoción de lectura/escritura, actividades culturales, conservación del patrimonio bibliográfico). |
| ON-5 | Cumplir normatividad colombiana de protección de datos personales y estándares de accesibilidad web. |

### Involucrados

Dirección del Centro (aprueba visión y entregas), Jefe de la Biblioteca (valida requerimientos del módulo), representante de educadores, representante de estudiantes, personal administrativo, equipo de desarrollo (estudiantes del curso).

---

## 2. Alcance

### 2.1 Características (requerimientos) a implementar

**Núcleo académico y administrativo**

| ID | Descripción | ON |
|----|-------------|----|
| CAR-01 | Registro y actualización de datos personales de estudiantes. | ON-2 |
| CAR-02 | Inscripción en línea a programas formativos, validando disponibilidad de cupos. | ON-2 |
| CAR-03 | Generar credenciales de acceso y exigir cambio de clave temporal en el primer ingreso. | ON-2 |
| CAR-04 | Estudiantes consultan matrícula, docente, grupo, salón, horario y progreso académico. | ON-2 |
| CAR-05 | Educadores registran y gestionan la asistencia de sus estudiantes. | ON-2 |
| CAR-06 | Educadores registran evaluación cualitativa del desempeño de cada estudiante. | ON-2 |
| CAR-07 | Reportes filtrables y exportables a Excel y PDF para administración. | ON-3 |
| CAR-08 | Dashboards interactivos: matrícula, distribución geográfica, asistencia, evaluaciones, programas y deserción. | ON-3 |
| CAR-09 | Autenticación segura basada en roles (estudiante, educador, administrador). | ON-5 |
| CAR-10 | Auditoría de inicios de sesión y modificaciones de información (usuario, fecha, hora). | ON-5 |
| CAR-11 | Soportar al menos 200 usuarios concurrentes con tiempos de respuesta < 4 s. | ON-1 |
| CAR-12 | Diseño responsivo, compatible con navegadores y dispositivos móviles más usados. | ON-1 |

**Módulo Biblioteca**

| ID | Descripción | ON |
|----|-------------|----|
| CAR-13 | Registro y atención de usuarios de la biblioteca, incluida la atención especializada de la sala Conectando Sentidos (personas en condición de discapacidad). | ON-4 |
| CAR-14 | Consulta en línea del catálogo bibliográfico y servicio de referencia. | ON-4 |
| CAR-15 | Registro de préstamo y devolución de material bibliográfico y su disponibilidad. | ON-4 |
| CAR-16 | Inscripción a talleres y actividades de promoción de lectura y escritura, y de la sala infantil. | ON-4 |
| CAR-17 | Registro de asistencia a actividades culturales y de extensión bibliotecaria realizadas fuera de las instalaciones. | ON-4 |
| CAR-18 | Gestión del inventario bibliográfico: ingreso, clasificación, descarte y registro de donaciones. | ON-4 |
| CAR-19 | Aplicar y tabular encuestas de satisfacción y generar informes de gestión de la biblioteca. | ON-4, ON-3 |

### 2.2 Releases del documento de visión

| Release | Tema | Características |
|---------|------|-----------------|
| 1.0 | Núcleo de gestión académica y administrativa | CAR-01 a CAR-06, CAR-09 |
| 2.0 | Reportes, dashboards, seguridad y desempeño | CAR-07, CAR-08, CAR-10, CAR-11, CAR-12 |
| 3.0 | Módulo de Biblioteca | CAR-13 a CAR-19 |

### 2.3 Fuera de alcance (NO implementar)

- Migración automática de datos históricos de la plataforma de la Alcaldía de Pereira.
- Aplicación móvil nativa (solo web responsivo).
- Sistema de catalogación bibliográfica equivalente a Koha (el módulo cubre solo los procesos operativos de CAR-13 a CAR-19). **No implementes MARC21, Z39.50, OPAC avanzado, etc.**
- Renovaciones de préstamo, reservas de libros, multas/cobros, pagos en línea, notificaciones push, chat. (No están en los CAR.)

### 2.4 Criterios de aceptación del proyecto

- Plataforma instalada y funcionando, incluido el módulo de Biblioteca.
- Protocolo de pruebas de aceptación aprobado al 100 %, con casos específicos del módulo de Biblioteca.
- Manual técnico, manual de usuario y manual de administración entregados.
- Código fuente en Git.

### 2.5 Entorno de operación

- Navegadores: Chrome, Firefox, Edge y Safari (versiones vigentes). SO: Windows, macOS, Linux, iOS y Android vía diseño responsivo.
- Exportación de reportes: Excel (.xlsx), PDF y CSV.
- Hosting con SSL/TLS válido y entorno de **pre-producción (staging)** además de producción.

---

## 3. Decisiones de arquitectura y stack (FIJAS)

### 3.1 Arquitectura

- **Monolito modular** con **un solo backend (API REST)**.
- **Reportes** e **Integración con la Alcaldía** son **componentes/módulos dentro de la API**, no servicios ni contenedores aparte.
- El **módulo de Biblioteca es parte de la misma aplicación** (mismo backend, misma base de datos, mismo frontend), organizado como módulo propio en el código. No es un sistema separado.
- Arquitectura en capas dentro de cada módulo: `rutas (router) → servicios → modelos/ORM`. Las rutas son delgadas; la lógica de negocio vive en los servicios.
- Una sola aplicación FastAPI sirve **dos cosas**: la **API REST** (`/api/v1/...`, JSON) y las **páginas web** (HTML con plantillas Jinja2). El JavaScript de las páginas consume la API con `fetch`. Sin framework JS, sin Node.js y sin paso de compilación (build).

> **Integración con la Alcaldía:** la migración de datos está fuera de alcance. Implementa únicamente un componente `integracion_alcaldia` como **adaptador/stub** con una interfaz clara (por ejemplo, importar un CSV de inscritos y exportar datos de estudiantes) y documéntalo. No inventes APIs externas reales.

### 3.2 Stack (todo gratuito / open source, todo Python salvo el JS ligero del navegador)

| Capa | Tecnología | Motivo |
|------|-----------|--------|
| Lenguaje | **Python 3.12** (mínimo 3.11) con *type hints* | Conocido por el equipo. |
| Framework web/API | **FastAPI + Uvicorn** | API REST con validación y documentación OpenAPI/Swagger autogenerada en `/docs`. |
| Validación | **Pydantic v2** (viene con FastAPI) | Esquemas de entrada/salida. |
| Modelos / ORM | **SQLModel** (Pydantic + SQLAlchemy) | Una sola clase por tabla, simple de leer. |
| Base de datos | **SQLite** (módulo `sqlite3` incluido en Python) | Cero instalación, un solo archivo. Ver 3.4. |
| Plantillas HTML | **Jinja2** | Páginas por rol sin framework de frontend. |
| Estilos / UI | **Bootstrap 5** (archivos guardados localmente en `app/static/vendor/`) | Responsivo (CAR-12), accesible y sin compilar. |
| JavaScript | **JS vanilla** (`fetch`, módulos ES) | Sin dependencias ni build. |
| Gráficas | **Chart.js** (guardado localmente en `static/vendor/`) | Dashboards (CAR-08). |
| Autenticación | **PyJWT + bcrypt** (librería `bcrypt` directa), JWT en cookie `HttpOnly` | CAR-03, CAR-09. |
| Límite de peticiones | **slowapi** | Protección de `/auth/*`. |
| Caché | **cachetools** (`TTLCache`) | Caché en memoria de dashboards. |
| Exportación | **openpyxl** (xlsx), **reportlab** (pdf), `csv` de la biblioteca estándar | CAR-07. Sin dependencias del sistema. |
| Pruebas | **pytest** + `TestClient` de FastAPI (httpx); **pytest-playwright** para pocas pruebas e2e | Protocolo de aceptación. |
| Carga | **Locust** (Python) | Verificar CAR-11. |
| Calidad | **ruff** (lint + formato) | Una sola herramienta. |
| Dependencias | `venv` + `pip` con `requirements.txt` y `requirements-dev.txt` (versiones fijadas) | Lo más simple. |
| Contenedores | **Docker + docker-compose** (app + volumen para el archivo de BD) | Instalación reproducible en el Centro. |
| CI | **GitHub Actions** (ruff + pytest) | Gratuito. |

### 3.3 Una sola aplicación

- `uvicorn app.main:app`. Rutas de la API bajo `/api/v1/...`; rutas de páginas (`/`, `/login`, `/estudiante/...`, `/educador/...`, `/admin/...`, `/biblioteca/...`) que devuelven HTML.
- Las páginas se protegen igual que la API (misma dependencia `autenticar`/`autorizar`); si no hay sesión, redirigen a `/login`.
- No dupliques lógica: las páginas llaman a la API con `fetch`; no consultan la BD directamente salvo para datos iniciales de la plantilla.
- Un único repositorio Git y una sola carpeta `app/`.

### 3.4 Base de datos: SQLite (decisión D-1, FIJA)

Se usa **SQLite** y **no archivos JSON como base de datos**. Motivo (para que puedan sustentarlo): el sistema necesita escrituras concurrentes seguras (cupos de inscripción, préstamos de ejemplares, auditoría), búsquedas y agregaciones para reportes/dashboards (CAR-07, 08, 19) y soportar 200 usuarios concurrentes (CAR-11). Un archivo JSON se reescribe completo en cada cambio, no tiene transacciones y se corrompe o pierde datos con dos escrituras simultáneas. SQLite es igual de simple (un archivo, sin servidor, ya viene con Python) pero con transacciones y consultas SQL.

**JSON sí se usa** para: datos de semilla (`datos/semilla/*.json`, que `scripts/cargar_semilla.py` inserta en la BD), exportación de datos y archivos de configuración sencillos.

Reglas obligatorias:
1. Al abrir cada conexión: `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;`.
2. Archivo único `datos/lucy_tejada.db` (en `.gitignore`); la ruta sale de la variable `DATABASE_URL` (por defecto `sqlite:///datos/lucy_tejada.db`).
3. Implementa el helper `transaccion_exclusiva()` en `base_datos.py`. En SQLite emite `BEGIN IMMEDIATE` (bloquea escritores concurrentes). Se **debe** usar en: inscripción (RN-04), préstamo y devolución (RN-12), creación de ejemplares por donación (RN-14) e inscripción a actividades (RN-15).
4. Escribe el código con SQLModel/SQLAlchemy sin SQL específico de SQLite (salvo los PRAGMA y el helper), de modo que cambiar `DATABASE_URL` a PostgreSQL funcione sin tocar los módulos (ver 3.5). En PostgreSQL el helper usa bloqueo de fila (`FOR UPDATE`).
5. **Sin migraciones (sin Alembic):** el esquema se crea con `SQLModel.metadata.create_all` y `scripts/reiniciar_bd.py` borra y recrea todo con la semilla. Documenta en el manual técnico que un cambio de esquema en producción requiere un script de migración manual (limitación conocida).
6. Respaldo: `scripts/respaldo_bd.py` usa la API de respaldo de `sqlite3` (copia consistente con fecha en el nombre), no copia el archivo "a ciegas" mientras la app escribe.

### 3.5 Despliegue (decisión D-2)

- **Instalación objetivo (criterio de aceptación: "plataforma instalada en el Centro"):** `docker compose up` con un volumen que persiste `datos/`. Debe funcionar desde cero con un solo comando.
- **Demo pública / staging gratuita:** los servicios web gratuitos de Render no tienen disco persistente (un archivo SQLite se reiniciaría en cada arranque en frío) y se duermen tras un tiempo sin uso. Para la demo pública: **Render (web service gratuito) + Neon (PostgreSQL gratuito)** cambiando solo `DATABASE_URL` e instalando `requirements-postgres.txt` (`psycopg[binary]`). Antes de desplegar, verifica las condiciones vigentes de cada plan.
- **HTTPS/TLS:** lo provee el host en la demo pública; en la instalación del Centro, si hay dominio, usar **Caddy** como proxy inverso (TLS automático). Documéntalo en el manual de administración.
- Entornos: `local`, `staging` (demo pública) y `produccion` (instalación en el Centro), con un `.env` distinto cada uno.

---

## 4. Estructura del repositorio

```
lucy-tejada/
├── README.md
├── requirements.txt
├── requirements-dev.txt
├── requirements-postgres.txt       # solo para la demo publica con Neon
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore                      # incluye datos/*.db y .env
├── .github/workflows/ci.yml
├── datos/
│   └── semilla/                    # JSON con datos de prueba (estudiantes, programas, libros...)
├── scripts/
│   ├── reiniciar_bd.py             # borra y recrea tablas
│   ├── cargar_semilla.py           # inserta datos desde datos/semilla/*.json
│   └── respaldo_bd.py
├── docs/
│   ├── manual_tecnico.md
│   ├── manual_usuario.md
│   ├── manual_administracion.md
│   ├── protocolo_pruebas_aceptacion.md
│   ├── matriz_trazabilidad.md      # CAR -> endpoints -> pantallas -> pruebas
│   └── openapi.json                # exportado desde /openapi.json
├── app/
│   ├── main.py                     # crea la app, registra routers, middleware
│   ├── config.py                   # lee .env, constantes (plazo prestamo, etc.)
│   ├── base_datos.py               # engine, PRAGMAs, sesion, transaccion_exclusiva()
│   ├── seguridad.py                # hash, JWT, dependencias autenticar/autorizar
│   ├── errores.py                  # ErrorNegocio, ErrorNoAutorizado, manejadores
│   ├── middleware/                 # auditoria, cabeceras de seguridad
│   ├── modulos/
│   │   ├── auth/
│   │   ├── usuarios/
│   │   ├── estudiantes/
│   │   ├── educadores/
│   │   ├── programas/              # programas, periodos, grupos, horarios
│   │   ├── matriculas/
│   │   ├── asistencia/
│   │   ├── evaluaciones/
│   │   ├── reportes/               # reportes + exportacion + dashboards
│   │   ├── auditoria/
│   │   ├── integracion_alcaldia/
│   │   └── biblioteca/
│   │       ├── usuarios_biblioteca/
│   │       ├── catalogo/
│   │       ├── prestamos/
│   │       ├── actividades/
│   │       ├── inventario/
│   │       └── encuestas/
│   ├── paginas/                    # rutas que devuelven HTML (Jinja2), por rol
│   ├── templates/                  # base.html, auth/, estudiante/, educador/, admin/, biblioteca/
│   └── static/                     # css/, js/ (fetch + graficas), vendor/ (bootstrap, chartjs)
└── tests/
    ├── unitarias/
    ├── api/
    ├── e2e/
    └── carga/locustfile.py
```

Cada módulo de `app/modulos/` tiene: `rutas.py` (router FastAPI), `servicio.py` (lógica de negocio), `modelos.py` (tablas SQLModel) y `esquemas.py` (Pydantic de entrada/salida). Las pruebas de cada módulo van en `tests/`.

---

## 5. Roles y permisos

| Rol | Descripción | Accesos principales |
|-----|-------------|---------------------|
| `estudiante` | Usuario del portal académico | Su perfil, sus matrículas, horario, asistencia y progreso (solo lectura de lo suyo), inscripción a programas. |
| `educador` | Personal docente | Sus grupos, asistencia y evaluaciones de **sus** estudiantes. |
| `administrador` | Personal administrativo / dirección | Gestión completa del núcleo académico, usuarios, reportes, dashboards, auditoría. |
| `bibliotecario` | Personal de la Biblioteca (jefe y auxiliares) | Todo el módulo Biblioteca (gestión), reportes e informes de biblioteca. |
| Público (sin login) | Cualquier visitante | Solo consulta del catálogo bibliográfico (CAR-14). |

> **Supuesto S-1:** el documento define tres roles en CAR-09, pero el módulo de Biblioteca requiere personal que lo opere. Se añade el rol `bibliotecario`. El `administrador` puede acceder a todo.
>
> **Supuesto S-2:** los **usuarios de la biblioteca** (lectores) NO necesariamente tienen cuenta en el sistema: los registra el bibliotecario. Un lector puede estar vinculado opcionalmente a un `estudiante`.

---

## 6. Modelo de datos

Define los modelos con SQLModel (una clase Python por tabla). Todas las tablas con `id` (entero autoincremental), `creado_en`, `actualizado_en`. Los campos `json` se declaran con columna `JSON` de SQLAlchemy. Los nombres abajo son orientativos pero deben respetarse en lo esencial.

### 6.1 Núcleo académico

| Tabla | Campos clave |
|-------|--------------|
| `usuarios` | email (único), password_hash, rol (enum), debe_cambiar_clave (bool), activo, ultimo_login, intentos_fallidos, bloqueado_hasta |
| `refresh_tokens` | usuario_id, token_hash, expira_en, revocado |
| `estudiantes` | usuario_id (único), tipo_documento, numero_documento (único), nombres, apellidos, fecha_nacimiento, telefono, direccion, barrio, comuna, municipio, nombre_acudiente, telefono_acudiente, activo |
| `educadores` | usuario_id (único), tipo_documento, numero_documento, nombres, apellidos, telefono, especialidad, activo |
| `programas` | nombre, area (enum: danza, musica, teatro, artes_plasticas, otra), descripcion, activo |
| `periodos` | nombre, fecha_inicio, fecha_fin, activo |
| `grupos` | programa_id, periodo_id, educador_id, nombre, salon, cupo_maximo, estado (abierto, cerrado, finalizado) |
| `horarios_grupo` | grupo_id, dia_semana, hora_inicio, hora_fin |
| `matriculas` | estudiante_id, grupo_id, estado (activa, retirada, finalizada), fecha_matricula, fecha_retiro, motivo_retiro; **único (estudiante_id, grupo_id)** |
| `sesiones_clase` | grupo_id, fecha, tema (opcional); único (grupo_id, fecha) |
| `asistencias` | sesion_id, matricula_id, estado (presente, ausente, excusa); único (sesion_id, matricula_id) |
| `evaluaciones` | matricula_id, educador_id, corte (texto, ej. "Corte 1"), nivel_desempeno (enum: inicial, en_proceso, logrado, destacado), comentario, fecha |
| `auditoria` | usuario_id (nullable), accion (login, login_fallido, crear, actualizar, eliminar), entidad, entidad_id, datos_antes (json), datos_despues (json), ip, fecha |
| `consentimientos` | usuario_id o persona, version_politica, fecha, aceptado |

### 6.2 Módulo Biblioteca

| Tabla | Campos clave |
|-------|--------------|
| `bib_usuarios` | tipo_documento, numero_documento (único), nombres, apellidos, fecha_nacimiento, telefono, email, direccion, categoria (infantil, juvenil, adulto), estudiante_id (nullable), requiere_atencion_especial (bool), activo |
| `bib_atenciones_sala` | bib_usuario_id, fecha, tipo_atencion, observaciones, atendido_por (usuario_id) — sala Conectando Sentidos |
| `bib_consultas_referencia` | bib_usuario_id (nullable), fecha, tema, respuesta, atendido_por |
| `bib_materiales` | titulo, autor, isbn, editorial, anio, clasificacion (texto, ej. Dewey), categoria, tipo (libro, revista, otro), descripcion |
| `bib_ejemplares` | material_id, codigo_inventario (único), estado (disponible, prestado, en_reparacion, descartado), origen (compra, donacion), donacion_id (nullable), ubicacion |
| `bib_donaciones` | donante, fecha, observaciones |
| `bib_descartes` | ejemplar_id, fecha, motivo, autorizado_por |
| `bib_prestamos` | ejemplar_id, bib_usuario_id, fecha_prestamo, fecha_vencimiento, fecha_devolucion (nullable), estado (activo, devuelto, vencido), registrado_por |
| `bib_actividades` | nombre, tipo (taller, promocion_lectura, sala_infantil, extension), descripcion, fecha_inicio, fecha_fin, lugar, es_extramuros (bool), cupo (nullable), estado |
| `bib_inscripciones_actividad` | actividad_id, bib_usuario_id; único (actividad_id, bib_usuario_id) |
| `bib_asistencias_actividad` | actividad_id, bib_usuario_id (nullable), cantidad (int, default 1), observacion — permite registrar asistentes identificados o conteos en actividades de extensión |
| `bib_encuestas` | titulo, descripcion, activa |
| `bib_encuesta_preguntas` | encuesta_id, texto, tipo (escala_1_5, opcion_unica, texto_libre), opciones (json), orden |
| `bib_encuesta_respuestas` | encuesta_id, bib_usuario_id (nullable), fecha |
| `bib_respuesta_detalle` | respuesta_id, pregunta_id, valor |

> **Dato sensible:** en `bib_usuarios`, **no almacenes diagnóstico, tipo de discapacidad ni datos de salud**. Solo el indicador booleano `requiere_atencion_especial` y observaciones operativas mínimas en `bib_atenciones_sala`. Si se requiere más, debe consultarse al equipo (los datos de salud son datos sensibles bajo la Ley 1581 de 2012). Ver sección 11.

### 6.3 Diagrama entidad-relación (Mermaid)

```mermaid
erDiagram
    usuarios ||--o| estudiantes : "tiene perfil"
    usuarios ||--o| educadores : "tiene perfil"
    programas ||--o{ grupos : "ofrece"
    periodos ||--o{ grupos : "contiene"
    educadores ||--o{ grupos : "dicta"
    grupos ||--o{ horarios_grupo : "tiene"
    estudiantes ||--o{ matriculas : "se inscribe"
    grupos ||--o{ matriculas : "recibe"
    grupos ||--o{ sesiones_clase : "programa"
    sesiones_clase ||--o{ asistencias : "registra"
    matriculas ||--o{ asistencias : "de"
    matriculas ||--o{ evaluaciones : "recibe"
    usuarios ||--o{ auditoria : "genera"

    bib_usuarios ||--o{ bib_prestamos : "solicita"
    bib_materiales ||--o{ bib_ejemplares : "tiene"
    bib_ejemplares ||--o{ bib_prestamos : "se presta"
    bib_donaciones ||--o{ bib_ejemplares : "origina"
    bib_ejemplares ||--o| bib_descartes : "se descarta"
    bib_actividades ||--o{ bib_inscripciones_actividad : "recibe"
    bib_usuarios ||--o{ bib_inscripciones_actividad : "se inscribe"
    bib_actividades ||--o{ bib_asistencias_actividad : "registra"
    bib_usuarios ||--o{ bib_atenciones_sala : "es atendido"
    bib_encuestas ||--o{ bib_encuesta_preguntas : "tiene"
    bib_encuestas ||--o{ bib_encuesta_respuestas : "recibe"
    bib_encuesta_respuestas ||--o{ bib_respuesta_detalle : "contiene"
```

### 6.4 Índices obligatorios (rendimiento, CAR-11)

Índices en: `estudiantes.numero_documento`, `matriculas(grupo_id, estado)`, `matriculas(estudiante_id)`, `asistencias(matricula_id)`, `grupos(periodo_id, programa_id)`, `auditoria(fecha)`, `auditoria(usuario_id)`, `bib_ejemplares(material_id, estado)`, `bib_prestamos(bib_usuario_id, estado)`, `bib_materiales(titulo)` (la búsqueda del catálogo usa `LIKE` sin distinguir mayúsculas; si hace falta, tabla virtual FTS5 de SQLite).

---

## 7. Reglas de negocio

| ID | Regla | CAR |
|----|-------|-----|
| RN-01 | Número de documento único por estudiante. Datos personales editables por el administrador y por el propio estudiante (campos limitados: teléfono, dirección, barrio). | 01 |
| RN-02 | Al crear un estudiante/educador se genera un usuario con **clave temporal aleatoria** (mín. 10 caracteres). Se muestra **una sola vez** al administrador; se guarda solo el hash. `debe_cambiar_clave = true`. | 03 |
| RN-03 | Mientras `debe_cambiar_clave = true`, el único endpoint permitido (aparte de logout) es el de cambio de clave. La nueva clave debe cumplir política (mín. 8 caracteres, mayúscula, minúscula y número) y ser distinta de la temporal. | 03 |
| RN-04 | **Inscripción:** se permite solo si el grupo está `abierto`, el período activo y hay cupo (`matriculas activas < cupo_maximo`). La validación y el insert van en **una transacción exclusiva** (`transaccion_exclusiva()`, ver 3.4) para evitar sobrecupo concurrente. No se permite matrícula duplicada. | 02 |
| RN-05 | Un estudiante no puede tener dos grupos activos con horarios solapados en el mismo período. | 02 |
| RN-06 | La asistencia se registra por sesión de clase. Solo el educador asignado al grupo (o el administrador) puede registrar/modificar. | 05 |
| RN-07 | La evaluación es **cualitativa** (nivel + comentario), registrada solo por el educador del grupo. | 06 |
| RN-08 | **Deserción** = matrículas con estado `retirada` ÷ total de matrículas del período (por programa y global). | 08 |
| RN-09 | Login: bloqueo temporal tras 5 intentos fallidos (15 min). Todo login (exitoso o fallido) se audita. | 09, 10 |
| RN-10 | Toda creación, actualización o eliminación (lógica) en entidades del sistema se audita con usuario, fecha/hora, datos antes/después. Implementar con middleware/servicio central, no a mano en cada controlador. | 10 |
| RN-11 | Usuarios de biblioteca: documento único; categoría (infantil/juvenil/adulto) calculada o validada según fecha de nacimiento. | 13 |
| RN-12 | **Préstamo:** el ejemplar debe estar `disponible`; el usuario debe estar activo y sin préstamos vencidos; máximo de préstamos simultáneos y plazo en días **configurables** (por defecto 3 préstamos y 8 días). Al prestar → ejemplar `prestado`; al devolver → `disponible`. Todo en transacción. | 15 |
| RN-13 | Un ejemplar descartado no se puede prestar y deja de aparecer como disponible. El descarte exige motivo y queda auditado. | 18 |
| RN-14 | Donaciones: al registrar una donación se pueden crear N ejemplares asociados con `origen = donacion`. | 18 |
| RN-15 | Inscripción a actividades de biblioteca: valida cupo si existe, no duplica inscripción. | 16 |
| RN-16 | El catálogo público muestra solo materiales con al menos un ejemplar no descartado; indica disponibilidad (n.º de ejemplares disponibles). Sin datos de lectores. | 14 |
| RN-17 | Encuestas: preguntas de escala 1–5, opción única o texto libre. La tabulación calcula frecuencias, promedio por pregunta y total de respuestas. | 19 |
| RN-18 | Eliminaciones son **lógicas** (`activo = false` / estado) para conservar trazabilidad. | 10 |

> **Supuesto S-3:** los valores de RN-12 (plazo y máximo de préstamos) deben validarse con el Jefe de la Biblioteca según el manual de procedimientos vigente. Impleméntalos como configuración (`config/constantes.ts` o tabla `configuracion`) y no los quemes en el código.

---

## 8. Plan de implementación por fases

Cada fase tiene: **objetivo, tareas ordenadas, entregable y criterio de terminado.** Marca cada tarea con los CAR que cubre.

### Fase 0 — Preparación (sin CAR funcionales)

**Objetivo:** dejar el esqueleto del proyecto, entornos y calidad listos.

Tareas:
1. Crear la estructura de la sección 4, entorno virtual (`venv`), `requirements.txt` / `requirements-dev.txt` con versiones fijadas, `.gitignore` y `.env.example`.
2. `app/main.py` con FastAPI: registro de routers por módulo, manejo global de errores (`errores.py`), middleware de cabeceras de seguridad, CORS, `slowapi`, `GZipMiddleware` y logging simple. Endpoint `GET /api/v1/salud`.
3. `base_datos.py`: motor SQLite con los PRAGMA de la sección 3.4, sesión por dependencia y `transaccion_exclusiva()`. Scripts `reiniciar_bd.py` y `cargar_semilla.py` (esqueleto leyendo JSON).
4. Plantillas Jinja2: `base.html` con Bootstrap 5 local (en `static/vendor/`), barra de navegación responsiva que cambia según el rol, y una página de ejemplo.
5. Configurar `ruff` (lint y formato) y `pytest`, con una prueba de ejemplo para `/api/v1/salud`.
6. `Dockerfile` y `docker-compose.yml` (volumen para `datos/`).
7. GitHub Actions: `ruff check` + `pytest` en cada push/PR.
8. Verificar que `/docs` (Swagger autogenerado) funcione y que los endpoints estén agrupados por *tags* de módulo.
9. `README.md` con instalación y ejecución local.

**Entregable:** proyecto corriendo localmente y con Docker, CI en verde, `GET /api/v1/salud` responde.
**Terminado cuando:** un compañero puede clonar el repo y, siguiendo el README, ejecutar `pip install -r requirements.txt`, `python scripts/reiniciar_bd.py` y `uvicorn app.main:app --reload` (o `docker compose up`) sin ayuda.

---

### Release 1.0 — Núcleo académico (CAR-01 a 06, CAR-09)

**Objetivo:** autenticación por roles y flujo académico completo.

Tareas (en orden):
1. **Autenticación y roles [CAR-09, CAR-03]:** modelo `usuarios`, registro interno por administrador, login con bcrypt + JWT (access 15 min) y refresh token (7 días, almacenado con hash, revocable), logout, middleware `autenticar` y `autorizar(...roles)`, cambio de clave obligatorio en primer ingreso (RN-02, RN-03), bloqueo por intentos (RN-09).
2. **Auditoría base [CAR-10 parcial]:** servicio central de auditoría y registro de login/login_fallido desde ya, para no reescribir después.
3. **Estudiantes [CAR-01]:** CRUD (lógico) por administrador; edición limitada de datos de contacto por el propio estudiante; creación genera usuario con clave temporal (RN-01, RN-02).
4. **Educadores:** CRUD por administrador con creación de usuario y clave temporal.
5. **Programas, períodos, grupos y horarios:** CRUD por administrador (insumo necesario para CAR-02/04).
6. **Inscripción [CAR-02]:** endpoint transaccional con validación de cupo, estado del grupo/período, duplicados y solapamiento de horarios (RN-04, RN-05); retiro de matrícula con motivo.
7. **Portal del estudiante [CAR-04]:** vista de matrícula(s), docente, grupo, salón, horario semanal, asistencia (% por grupo) y evaluaciones recibidas (progreso).
8. **Asistencia [CAR-05]:** el educador crea la sesión de clase y registra presente/ausente/excusa por estudiante; puede corregir; vista de historial.
9. **Evaluación cualitativa [CAR-06]:** el educador registra nivel y comentario por estudiante y corte.
10. **Frontend:** pantallas de login, cambio de clave, panel admin (estudiantes, educadores, programas, grupos), panel educador (mis grupos, asistencia, evaluaciones), panel estudiante (inscripción, mi horario, mi progreso).
11. **Pruebas:** unitarias de servicios críticos (cupos, solapamiento, clave temporal) + pruebas de API por rol + 2 pruebas e2e (login con cambio de clave; inscripción).
12. **Semilla de datos** realista (≈ 150 estudiantes, 8 educadores, 10 programas, 20 grupos) para poder demostrar y probar rendimiento.
13. Completar la documentación OpenAPI autogenerada (tags, descripciones, ejemplos en los esquemas) y actualizar `docs/matriz_trazabilidad.md`.

**Entregable:** flujo completo: admin crea estudiante → estudiante entra, cambia clave, se inscribe → educador toma asistencia y evalúa → estudiante consulta su progreso.
**Terminado cuando:** todos los casos de prueba de CAR-01 a 06 y 09 pasan y el equipo los valida manualmente.

---

### Release 2.0 — Reportes, dashboards, seguridad y desempeño (CAR-07, 08, 10, 11, 12)

**Objetivo:** información para la toma de decisiones y endurecimiento del sistema.

Tareas:
1. **Auditoría completa [CAR-10]:** middleware que registre automáticamente creaciones/actualizaciones/eliminaciones lógicas con datos antes/después (RN-10); pantalla de consulta de auditoría para el administrador con filtros (usuario, acción, entidad, rango de fechas) y paginación.
2. **Módulo `reportes` [CAR-07]:** reportes filtrables (por período, programa, grupo, educador, estado):
   - Listado de estudiantes matriculados.
   - Asistencia por grupo/estudiante.
   - Evaluaciones por grupo/programa.
   - Ocupación de cupos por programa.
   - Deserción por programa/período.
   Cada reporte se consulta en pantalla y se **exporta a Excel (.xlsx), PDF y CSV** con el mismo conjunto de filtros.
3. **Dashboards [CAR-08]:** endpoints agregados + gráficas con Chart.js: matrícula por programa y período; **distribución geográfica** (por municipio/comuna/barrio, en gráfico de barras o tabla — no se requiere mapa); asistencia promedio por programa; distribución de niveles de evaluación; ocupación de cupos; tasa de deserción (RN-08). Filtros interactivos por período y programa.
4. **Rendimiento [CAR-11]:** revisar índices (sección 6.4), paginación obligatoria en listados, consultas agregadas en SQL (no en memoria), caché en memoria con TTL corto (60 s) para dashboards, compresión (`GZipMiddleware`), y un script de **Locust** (`tests/carga/locustfile.py`) que simule 200 usuarios concurrentes sobre login, consulta de horario, inscripción y dashboard. Meta: p95 < 4 s.
5. **Responsividad [CAR-12]:** revisar todas las pantallas en 360 px, 768 px y 1280 px; tablas con scroll horizontal/colapso en móvil; navegación tipo menú hamburguesa; probar en Chrome, Firefox, Edge y Safari.
6. **Endurecimiento de seguridad:** revisión de la sección 11 (headers, rate limiting, validación Pydantic en todos los endpoints, sanitización, CORS restrictivo, sin datos sensibles en logs).
7. **Accesibilidad base (ON-5):** etiquetas en formularios, contraste suficiente, navegación por teclado, `alt`, roles ARIA donde apliquen, revisión con Lighthouse/axe (objetivo ≥ 90 en accesibilidad).
8. **Componente `integracion_alcaldia`:** adaptador con importación de CSV de inscritos y exportación de estudiantes, documentado. **Sin** migración histórica automática.
9. **Pruebas:** API de reportes y exportación (verificar que el archivo se genera y no está vacío), prueba de carga con Locust, e2e de un dashboard.

**Entregable:** reportes exportables, dashboards, auditoría consultable e informe de la prueba de carga.
**Terminado cuando:** Locust con 200 usuarios simulados cumple p95 < 4 s en el entorno de pruebas definido y los reportes exportan correctamente en los 3 formatos.

> **Nota sobre la prueba de carga:** ejecútala contra la app ya activa (local con Docker o el servidor del Centro), con Uvicorn con 2–4 *workers* y SQLite en modo WAL, y documenta las condiciones (CPU, RAM, n.º de workers). Si SQLite resulta ser un cuello de botella en escrituras, repórtalo con los números **antes** de cambiar nada.

---

### Release 3.0 — Módulo de Biblioteca (CAR-13 a 19)

**Objetivo:** digitalizar los procesos operativos de la Biblioteca Pública Ramón Correa Mejía dentro de la misma plataforma.

Tareas (en orden):
1. **Rol y permisos:** añadir rol `bibliotecario`; rutas y menú propios.
2. **Usuarios de biblioteca y sala Conectando Sentidos [CAR-13]:** CRUD de lectores (RN-11), indicador `requiere_atencion_especial`, registro de atenciones en la sala (fecha, tipo, observaciones mínimas, quién atendió). Consentimiento de tratamiento de datos registrado.
3. **Catálogo y referencia [CAR-14]:** CRUD de materiales/ejemplares (se solapa con inventario); **catálogo público sin login** con búsqueda por título, autor, categoría, ISBN y filtro de disponibilidad (RN-16), con paginación; registro de consultas de servicio de referencia.
4. **Préstamos y devoluciones [CAR-15]:** préstamo transaccional (RN-12), devolución, estado vencido calculado, listado de préstamos activos/vencidos, historial por lector y por ejemplar.
5. **Actividades e inscripciones [CAR-16]:** CRUD de actividades (taller, promoción de lectura/escritura, sala infantil), inscripción de lectores con validación de cupo (RN-15), listado de inscritos.
6. **Actividades de extensión [CAR-17]:** marcar actividades `es_extramuros`, registrar asistencia (identificada o por conteo) y observaciones.
7. **Inventario [CAR-18]:** ingreso de materiales y ejemplares, clasificación, descarte con motivo (RN-13), registro de donaciones y creación de ejemplares asociados (RN-14), cambio de estado (en reparación).
8. **Encuestas e informes [CAR-19]:** constructor simple de encuestas, aplicación (formulario público o asistido por bibliotecario), tabulación (RN-17) y **informe de gestión** de la biblioteca exportable a PDF/Excel/CSV con: préstamos del período, material más prestado, usuarios nuevos, asistentes a actividades, atenciones en sala, movimiento de inventario y resultados de encuestas. Integrar los indicadores principales como un dashboard de biblioteca.
9. **Frontend:** panel `bibliotecario` (usuarios, préstamos, inventario, actividades, encuestas, informes) + página pública del catálogo.
10. **Auditoría y reportes:** asegurar que las entidades de biblioteca queden auditadas (RN-10) y reutilizar el módulo de exportación de la Release 2.0.
11. **Pruebas:** unitarias de reglas de préstamo, descarte, cupos de actividades; pruebas de API por rol; e2e del ciclo préstamo → devolución y del catálogo público.
12. **Semilla** de biblioteca (≈ 300 materiales, 400 ejemplares, 60 lectores, 15 actividades, 1 encuesta).
13. Completar la documentación OpenAPI autogenerada y actualizar la matriz de trazabilidad.

**Entregable:** módulo de Biblioteca operativo dentro de la misma app.
**Terminado cuando:** todos los casos de prueba de CAR-13 a 19 pasan y el Jefe de la Biblioteca (o su equivalente en la simulación) valida los flujos.

---

### Fase final — Aceptación, documentación y entrega

Tareas:
1. **Protocolo de pruebas de aceptación** (`docs/protocolo_pruebas_aceptacion.md`): una tabla con ID de caso, CAR, precondiciones, pasos, resultado esperado, resultado obtenido y estado. Debe haber **casos específicos del módulo Biblioteca**. Meta: 100 % aprobados.
2. **Matriz de trazabilidad** final (`docs/matriz_trazabilidad.md`): CAR → ON → endpoints → pantallas → pruebas.
3. **Manual técnico:** arquitectura (resumen C4), stack, modelo de datos, API, despliegue, variables de entorno, backups, CI.
4. **Manual de usuario:** guía por rol (estudiante, educador, administrador, bibliotecario) con pasos y capturas.
5. **Manual de administración:** gestión de usuarios y claves, configuración (plazos de préstamo), respaldo/restauración, lectura de auditoría, despliegue y actualización.
6. **Despliegue:** empaquetado Docker verificado (`docker compose up` desde cero con datos de semilla), demo pública/staging según la sección 3.5 con HTTPS y checklist de salida a producción (variables de entorno, secretos, respaldo programado).
7. **Revisión de accesibilidad y protección de datos** (sección 11) con evidencia.
8. Verificar que el repositorio Git tenga historial limpio, README actualizado y etiquetas (`v1.0.0`, `v2.0.0`, `v3.0.0`).

**Terminado cuando:** se cumplen los criterios de aceptación de la sección 2.4.

---

## 9. Contrato de la API REST

**Convenciones:** prefijo `/api/v1`; JSON; fechas ISO 8601; listados paginados (`?pagina=1&limite=20`) con respuesta `{ datos: [], total, pagina, limite }`; errores con formato `{ error: { codigo, mensaje, detalles? } }` y códigos HTTP correctos (400, 401, 403, 404, 409, 422, 500). Autenticación con JWT en cookie `HttpOnly` (la que usa el frontend); también se acepta `Authorization: Bearer <token>` para Swagger y pruebas.

### Autenticación y usuarios

| Método | Ruta | Rol | CAR |
|--------|------|-----|-----|
| POST | `/auth/login` | público | 09 |
| POST | `/auth/refresh` | público (con refresh token) | 09 |
| POST | `/auth/logout` | autenticado | 09 |
| POST | `/auth/cambiar-clave` | autenticado | 03 |
| POST | `/usuarios/:id/restablecer-clave` | administrador | 03 |

### Estudiantes, educadores y académico

| Método | Ruta | Rol | CAR |
|--------|------|-----|-----|
| GET/POST | `/estudiantes` | administrador | 01 |
| GET/PUT/DELETE | `/estudiantes/:id` | administrador | 01 |
| GET/PUT | `/estudiantes/me` | estudiante | 01 |
| GET/POST | `/educadores` | administrador | — |
| GET/PUT/DELETE | `/educadores/:id` | administrador | — |
| GET/POST | `/programas` | GET autenticado / POST administrador | 02 |
| PUT/DELETE | `/programas/:id` | administrador | 02 |
| GET/POST | `/periodos` | administrador | 02 |
| GET/POST | `/grupos` | GET autenticado / POST administrador | 02 |
| GET/PUT/DELETE | `/grupos/:id` | administrador | 02 |
| POST/PUT/DELETE | `/grupos/:id/horarios` | administrador | 02, 04 |
| POST | `/matriculas` | estudiante / administrador | 02 |
| PATCH | `/matriculas/:id/retiro` | estudiante / administrador | 02 |
| GET | `/matriculas/me` | estudiante | 04 |
| GET | `/estudiantes/me/horario` | estudiante | 04 |
| GET | `/estudiantes/me/progreso` | estudiante | 04 |
| GET | `/educadores/me/grupos` | educador | 05 |
| POST | `/grupos/:id/sesiones` | educador / administrador | 05 |
| PUT | `/sesiones/:id/asistencias` | educador / administrador | 05 |
| GET | `/grupos/:id/asistencias` | educador / administrador | 05 |
| POST/PUT | `/matriculas/:id/evaluaciones` | educador | 06 |
| GET | `/matriculas/:id/evaluaciones` | educador / estudiante (propias) / administrador | 06, 04 |

### Reportes, dashboards y auditoría

| Método | Ruta | Rol | CAR |
|--------|------|-----|-----|
| GET | `/reportes/:tipo` (con filtros) | administrador | 07 |
| GET | `/reportes/:tipo/exportar?formato=xlsx\|pdf\|csv` | administrador | 07 |
| GET | `/dashboards/matricula`, `/geografico`, `/asistencia`, `/evaluaciones`, `/programas`, `/desercion` | administrador | 08 |
| GET | `/auditoria` (filtros) | administrador | 10 |
| POST | `/integracion-alcaldia/importar` | administrador | ON-1 |
| GET | `/integracion-alcaldia/exportar` | administrador | ON-1 |

### Biblioteca

| Método | Ruta | Rol | CAR |
|--------|------|-----|-----|
| GET/POST | `/biblioteca/usuarios` | bibliotecario / administrador | 13 |
| GET/PUT/DELETE | `/biblioteca/usuarios/:id` | bibliotecario / administrador | 13 |
| POST/GET | `/biblioteca/usuarios/:id/atenciones-sala` | bibliotecario | 13 |
| GET | `/biblioteca/catalogo` (búsqueda y filtros) | **público** | 14 |
| GET | `/biblioteca/catalogo/:id` | **público** | 14 |
| POST/GET | `/biblioteca/referencia` | bibliotecario | 14 |
| POST | `/biblioteca/prestamos` | bibliotecario | 15 |
| PATCH | `/biblioteca/prestamos/:id/devolucion` | bibliotecario | 15 |
| GET | `/biblioteca/prestamos` (filtros: estado, lector, ejemplar) | bibliotecario | 15 |
| GET/POST | `/biblioteca/actividades` | GET bibliotecario / POST bibliotecario | 16, 17 |
| PUT/DELETE | `/biblioteca/actividades/:id` | bibliotecario | 16 |
| POST/DELETE | `/biblioteca/actividades/:id/inscripciones` | bibliotecario | 16 |
| POST/GET | `/biblioteca/actividades/:id/asistencias` | bibliotecario | 17 |
| GET/POST | `/biblioteca/materiales` | bibliotecario | 18 |
| PUT/DELETE | `/biblioteca/materiales/:id` | bibliotecario | 18 |
| POST | `/biblioteca/materiales/:id/ejemplares` | bibliotecario | 18 |
| PATCH | `/biblioteca/ejemplares/:id/estado` | bibliotecario | 18 |
| POST | `/biblioteca/ejemplares/:id/descarte` | bibliotecario | 18 |
| GET/POST | `/biblioteca/donaciones` | bibliotecario | 18 |
| GET/POST | `/biblioteca/encuestas` | bibliotecario | 19 |
| POST | `/biblioteca/encuestas/:id/respuestas` | bibliotecario (o público con enlace) | 19 |
| GET | `/biblioteca/encuestas/:id/resultados` | bibliotecario | 19 |
| GET | `/biblioteca/informes/gestion` (+ `/exportar`) | bibliotecario / administrador | 19 |
| GET | `/biblioteca/dashboard` | bibliotecario / administrador | 19, 08 |

> Si necesitas un endpoint adicional para que algo funcione, agrégalo, documéntalo en OpenAPI y reporta el cambio. No elimines ni renombres los listados aquí sin avisar.

---

## 10. Estrategia de pruebas

| Tipo | Herramienta | Qué cubre |
|------|-------------|-----------|
| Unitarias | pytest | Reglas de negocio de los servicios (RN-xx). |
| API / integración | pytest + `TestClient` de FastAPI sobre una BD SQLite temporal | Endpoints, permisos por rol, validaciones y códigos HTTP. |
| End-to-end | pytest-playwright | Pocos flujos críticos: login + cambio de clave, inscripción, toma de asistencia, préstamo y devolución, catálogo público. |
| Carga | Locust | CAR-11: 200 usuarios concurrentes, p95 < 4 s. |
| Accesibilidad | Lighthouse / axe | ON-5: puntaje ≥ 90 y sin errores críticos. |
| Aceptación | Manual, según `protocolo_pruebas_aceptacion.md` | 100 % de casos aprobados, con casos específicos de Biblioteca. |

Reglas:
- Cada RN crítica (cupos, clave temporal, solapamiento, préstamo, descarte) debe tener al menos una prueba que **falle si la regla se rompe**.
- Probar siempre el caso negativo de permisos (ej. un estudiante intentando acceder a `/auditoria` debe recibir 403).
- Prueba de concurrencia para la inscripción: lanzar N inscripciones simultáneas a un grupo con 1 cupo restante y verificar que solo una tiene éxito.
- Las pruebas de API usan una base de datos distinta a la de desarrollo, reiniciada con semilla.

---

## 11. Seguridad, protección de datos y accesibilidad (ON-5)

**Seguridad**
- Contraseñas con bcrypt (cost ≥ 10); nunca registrar contraseñas ni tokens en logs.
- JWT de acceso corto, refresh token con hash y revocación; secretos en variables de entorno.
- Validación con Pydantic de **todo** input; consultas siempre mediante SQLModel/SQLAlchemy (sin SQL concatenado con datos del usuario). Plantillas Jinja2 con autoescape activo.
- Cabeceras de seguridad (`Content-Security-Policy` básica, `X-Content-Type-Options`, `X-Frame-Options`) con un middleware propio, CORS restringido y `slowapi` para limitar peticiones (más estricto en `/auth/*`).
- Control de acceso verificado en backend siempre (no confiar en el frontend); verificar pertenencia (un educador solo accede a **sus** grupos; un estudiante solo a **sus** datos).
- HTTPS/TLS en staging y producción (ver 3.5). Tokens **solo** en cookies `HttpOnly` + `Secure` (en HTTPS) + `SameSite=Strict`; protección CSRF verificando el encabezado `Origin` en POST/PUT/PATCH/DELETE.
- Copias de seguridad con `scripts/respaldo_bd.py` (ver 3.4); documentar el procedimiento de restauración en el manual de administración.

**Protección de datos personales (Ley 1581 de 2012 y Decreto 1377 de 2013, Colombia)**
- Registrar **consentimiento informado** (versión de la política, fecha) al crear estudiantes y lectores; mostrar aviso de privacidad y finalidad del tratamiento.
- **Minimización:** pedir solo los datos necesarios.
- **Datos de menores de edad:** tratamiento con autorización del representante legal (campo de acudiente/autorización); interés superior del menor.
- **Datos sensibles (salud/discapacidad):** no almacenar diagnósticos (ver sección 6.2). Restringir el acceso al indicador de atención especial al rol `bibliotecario`/`administrador`.
- Derechos del titular: la plataforma debe permitir consultar y rectificar datos; documentar en el manual el procedimiento para supresión.
- La auditoría (CAR-10) es parte del cumplimiento.

**Accesibilidad (WCAG 2.1 AA como referencia)**
- HTML semántico, etiquetas asociadas a campos, mensajes de error claros y asociados al campo.
- Navegación completa por teclado, foco visible, orden lógico.
- Contraste mínimo 4.5:1 en textos, no depender solo del color.
- `alt` en imágenes informativas, texto alternativo para gráficas (tabla/resumen equivalente).
- Diseño que funcione hasta 200 % de zoom y en 360 px de ancho.
- Atención especial al catálogo público y a pantallas usadas por la sala Conectando Sentidos.

---

## 12. Convenciones de código y Git

- **Ramas:** `main` (producción), `develop` (staging), `feature/<modulo>-<descripcion>`. Pull requests hacia `develop`.
- **Commits** (Conventional Commits + CAR): `feat(matriculas): validar cupo con transaccion [CAR-02]`, `fix`, `test`, `docs`, `chore`.
- **Backend:** Python con *type hints* en funciones públicas, formato y lint con `ruff`; rutas delgadas, lógica en `servicio.py`; errores propios (`ErrorNegocio`, `ErrorNoAutorizado`, etc.) manejados globalmente en `errores.py`; nombres en español sin tildes.
- **Frontend:** plantillas Jinja2 que extienden `base.html`, carpetas por rol; JavaScript en `static/js/` organizado por módulos ES, con todas las llamadas a la API centralizadas en un único `api.js`; sin lógica de negocio en el navegador (solo presentación y validación básica).
- **Configuración:** nada "quemado": variables de entorno y constantes centralizadas.
- **Documentación en código:** comentarios breves en español donde la regla de negocio no sea obvia (referenciando el RN-xx).

---

## 13. Entregables finales

1. Código fuente en Git (monorepo) con historial y etiquetas de release.
2. Plataforma ejecutable con `docker compose up` (instalación en el Centro) y demo pública (staging) con HTTPS.
3. Documentación OpenAPI autogenerada (`/docs`) y exportada a `docs/openapi.json`.
4. `docs/protocolo_pruebas_aceptacion.md` (100 % aprobado) y `docs/matriz_trazabilidad.md`.
5. Informe de prueba de carga (Locust) y de accesibilidad (Lighthouse/axe).
6. Manual técnico, manual de usuario y manual de administración.
7. Datos de semilla y script para reiniciar el entorno de demostración.

---

## 14. Supuestos abiertos (para validar con el equipo)

| ID | Supuesto | Estado |
|----|----------|--------|
| S-1 | Se agrega el rol `bibliotecario` (el documento solo menciona estudiante, educador y administrador en CAR-09). | Pendiente de confirmar |
| S-2 | Los lectores de la biblioteca no necesariamente tienen cuenta; los registra el bibliotecario. | Pendiente de confirmar |
| S-3 | Plazo de préstamo (8 días) y máximo de préstamos simultáneos (3) son valores por defecto y configurables; deben validarse con el Jefe de la Biblioteca. | Pendiente de confirmar |
| S-4 | La "distribución geográfica" se muestra por municipio/comuna/barrio en gráficas de barras/tablas, sin mapa interactivo. | Pendiente de confirmar |
| S-5 | La integración con la Alcaldía se limita a importar/exportar CSV; no hay API real ni migración histórica. | Pendiente de confirmar |
| S-6 | Las encuestas de satisfacción pueden responderse de forma asistida por el bibliotecario o con un enlace público, de forma anónima. | Pendiente de confirmar |
| S-7 | Base de datos SQLite (no JSON puro), con JSON solo para semilla/configuración/exportación (ver 3.4). | Decidido por el equipo de desarrollo; confirmar con el profesor si exige otra cosa |
| S-8 | Despliegue: instalación con Docker en el Centro + demo pública con Render y Neon (PostgreSQL) cambiando `DATABASE_URL` (ver 3.5). Sin migraciones automáticas de esquema. | Pendiente de confirmar |
| S-9 | La nota de S-3 menciona `config/constantes.ts` (TypeScript), que no corresponde al stack Python. Los valores de RN-12 se implementan en `app/config.py` (variables `PRESTAMO_PLAZO_DIAS`, `PRESTAMO_MAX_SIMULTANEOS`). | Aplicado en Fase 0; confirmar |
| S-10 | En Docker la BD se guarda en un volumen montado en `/var/lib/lucy_tejada/` (vía `DATABASE_URL`) y no en `datos/`, para que el volumen no oculte `datos/semilla/` de la imagen. En local sigue siendo `datos/lucy_tejada.db`. | Aplicado en Fase 0; confirmar |
| S-11 | La sección 9 lista `/periodos` solo con GET/POST, pero la tarea 5 de la Release 1.0 pide CRUD; se agregaron `PUT/DELETE /periodos/:id` (administrador). | Aplicado en Release 1.0 |
| S-12 | Las sesiones se manejan con cookie `HttpOnly` (sección 11) y además se acepta `Authorization: Bearer` (sección 9) solo para Swagger y pruebas; por eso `POST /auth/login` también devuelve `token_acceso` en el cuerpo. | Aplicado en Release 1.0 |
| S-13 | Endpoints adicionales necesarios para las pantallas (sección 9, nota final): `GET /auth/me`, `GET/POST /usuarios` (cuentas de personal: administrador/bibliotecario), `GET /grupos/:id/estudiantes` (inscritos, para asistencia y evaluación), `PUT/DELETE /grupos/:id/horarios/:horario_id`. | Aplicado en Release 1.0; confirmar |
| S-14 | Una evaluación por matrícula y corte: `POST` crea (409 si ya existe) y `PUT` corrige la del mismo corte. | Aplicado en Release 1.0; confirmar |
| S-15 | Menores de edad (sección 11): al registrar un estudiante menor de 18 años se exigen nombre y teléfono del acudiente, y el consentimiento queda marcado como otorgado por el acudiente. | Aplicado en Release 1.0; confirmar |
| S-16 | Una matrícula retirada puede reactivarse si el estudiante se vuelve a inscribir en el mismo grupo (sujeto a cupo y horario), porque la tabla exige único (estudiante_id, grupo_id). | Aplicado en Release 1.0; confirmar |
| S-17 | El "% de asistencia" del estudiante = presentes ÷ sesiones registradas × 100 (la excusa se muestra aparte y no suma como presente). | Aplicado en Release 1.0; confirmar |
| S-18 | Las peticiones POST/PUT/PATCH/DELETE abren su transacción con `BEGIN IMMEDIATE` en SQLite (no solo las de `transaccion_exclusiva`), para evitar errores "database is locked" cuando una transacción lee y luego escribe con concurrencia. Los GET siguen leyendo en paralelo. | Aplicado en Release 1.0 |
| S-19 | Regla de rendimiento descubierta en la prueba de carga: nunca hacer trabajo pesado de CPU (bcrypt) mientras se retiene el turno de escritura de SQLite; `autenticar` cierra su transacción de lectura y el login verifica la clave fuera de la transacción (ver `docs/informe_carga.md`). | Aplicado en Release 2.0 |
| S-20 | Definiciones de indicadores: "matrícula vigente" = activa o finalizada (no retirada); "% asistencia" = presentes ÷ registros; "ocupación" = inscritos activos ÷ suma de cupos de grupos activos; deserción según RN-08 sobre todas las matrículas del filtro. | Aplicado en Release 2.0; confirmar |
| S-21 | En el reporte de evaluaciones el filtro `estado` se interpreta como nivel de desempeño; el reporte de deserción solo admite filtros de período y programa. | Aplicado en Release 2.0; confirmar |
| S-22 | Importación de la Alcaldía: filas ya registradas (documento o correo) se omiten sin sobrescribir; máximo 500 filas / 2 MB por archivo; modo simulación. | Aplicado en Release 2.0; confirmar |
| S-23 | Auditoría: no se registran como "modificación" los cambios técnicos de login (`ultimo_login`, `intentos_fallidos`, `bloqueado_hasta`) ni la carga de la semilla; las claves y hashes nunca se copian (se guardan como `***`). | Aplicado en Release 2.0; confirmar |
| S-24 | Accesibilidad: Lighthouse requiere Node/Chrome DevTools, no incluidos en el stack. La revisión automática se hará con axe-core (mismo motor de reglas) inyectado en las pruebas e2e; queda pendiente de habilitar (ver entrega de la Release 2.0). | Pendiente |
| S-25 | RN-11: categoría del lector por edad: infantil 0–11 años, juvenil 12–17, adulto 18+. Se recalcula al cambiar la fecha de nacimiento. | Aplicado en Release 3.0; validar con el Jefe de la Biblioteca |
| S-26 | Lectores menores de edad: se exigen nombre y teléfono del acudiente (se agregaron esas columnas a `bib_usuarios`, sección 11). | Aplicado en Release 3.0; confirmar |
| S-27 | El préstamo guarda los estados `activo`/`devuelto`; "vencido" se calcula al consultar (activo con vencimiento pasado), sin proceso nocturno. | Aplicado en Release 3.0 |
| S-28 | Códigos de inventario automáticos y consecutivos `BRCM-000001` (Biblioteca Ramón Correa Mejía). | Aplicado en Release 3.0; confirmar formato con la biblioteca |
| S-29 | Endpoints agregados (sección 9, nota final): `GET /biblioteca/catalogo/categorias`, `GET /biblioteca/materiales/{id}`, `GET /biblioteca/actividades/{id}`, `GET /biblioteca/actividades/{id}/inscripciones`, `GET /biblioteca/encuestas/{id}` (formulario público), `PATCH /biblioteca/encuestas/{id}/estado`. La cancelación de inscripción es `DELETE /biblioteca/actividades/{id}/inscripciones/{lector_id}`. | Aplicado en Release 3.0; confirmar |
| S-30 | Búsqueda del catálogo sin distinguir tildes ni mayúsculas mediante una columna normalizada `texto_busqueda` (portable a PostgreSQL; alternativa más simple que FTS5). | Aplicado en Release 3.0 |
| S-31 | Fechas y horas sin zona que llegan a la API (p. ej. de `<input type="datetime-local">`) se interpretan como hora de Colombia (UTC−5); en la BD se guardan en UTC. | Aplicado en Release 3.0 |
| S-32 | Tipos de atención en sala Conectando Sentidos (lectura asistida, audiolibro, braille, tecnología adaptada, orientación, otra): describen el servicio prestado, no la condición de la persona. | Aplicado en Release 3.0; validar con la biblioteca |
| S-33 | Arranque seguro en Docker y en la demo: `reiniciar_bd.py --si-vacia` nunca borra; crea las tablas que falten y siembra solo si no hay usuarios (el modo anterior habría borrado la BD PostgreSQL de la demo en cada reinicio). | Aplicado en la fase final |
| S-34 | Producción con Caddy (`docker-compose.produccion.yml`, `Caddyfile`): la app no se publica y se confía en `X-Forwarded-*` solo desde el proxy (`FORWARDED_ALLOW_IPS`). Demo con `render.yaml`. | Aplicado en la fase final; ⚠ no verificado en un servidor real |
| S-35 | Accesibilidad: mientras se decide S-24, una prueba e2e propia revisa reglas básicas de WCAG en las 25 pantallas sin desactivar la CSP; el puntaje Lighthouse queda como verificación manual (CA-52). | Aplicado en la fase final |
