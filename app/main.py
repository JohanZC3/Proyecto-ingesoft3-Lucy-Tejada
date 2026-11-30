"""Punto de entrada: `uvicorn app.main:app`.

Una sola aplicación FastAPI sirve:
- la API REST bajo /api/v1 (JSON, documentada en /docs), y
- las páginas web (Jinja2) que consumen esa API con fetch.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from slowapi.middleware import SlowAPIMiddleware

from app.base_datos import crear_tablas, verificar_conexion
from app.config import VERSION, config
from app.errores import registrar_manejadores
from app.limitador import limitador
from app.middleware.cabeceras import (
    CabecerasSeguridadMiddleware,
    OrigenCsrfMiddleware,
    RegistroPeticionesMiddleware,
)
from app.modulos.asistencia.rutas import router as router_asistencia
from app.modulos.auditoria.rutas import router as router_auditoria
from app.modulos.auth.rutas import router as router_auth
from app.modulos.biblioteca.actividades.rutas import router as router_bib_actividades
from app.modulos.biblioteca.catalogo.rutas import router as router_bib_catalogo
from app.modulos.biblioteca.encuestas.rutas import router as router_bib_encuestas
from app.modulos.biblioteca.informes.rutas import router as router_bib_informes
from app.modulos.biblioteca.inventario.rutas import router as router_bib_inventario
from app.modulos.biblioteca.prestamos.rutas import router as router_bib_prestamos
from app.modulos.biblioteca.usuarios_biblioteca.rutas import router as router_bib_usuarios
from app.modulos.educadores.rutas import router as router_educadores
from app.modulos.estudiantes.rutas import router as router_estudiantes
from app.modulos.evaluaciones.rutas import router as router_evaluaciones
from app.modulos.integracion_alcaldia.rutas import router as router_integracion
from app.modulos.matriculas.rutas import router as router_matriculas
from app.modulos.programas.rutas import router as router_programas
from app.modulos.reportes.rutas import router as router_reportes
from app.modulos.usuarios.rutas import router as router_usuarios
from app.paginas.rutas import router as router_paginas

PREFIJO_API = "/api/v1"
DIRECTORIO_STATIC = Path(__file__).resolve().parent / "static"

logging.basicConfig(
    level=config.nivel_log,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("lucy_tejada")

# Grupos (tags) de Swagger: uno por módulo, con los CAR que cubre.
TAGS_OPENAPI = [
    {"name": "sistema", "description": "Salud y estado de la plataforma."},
    {"name": "auth", "description": "Autenticación y cambio de clave [CAR-03, CAR-09]."},
    {"name": "usuarios", "description": "Cuentas de usuario y roles [CAR-03, CAR-09]."},
    {"name": "estudiantes", "description": "Registro y consulta de estudiantes [CAR-01, CAR-04]."},
    {"name": "educadores", "description": "Gestión de educadores."},
    {"name": "programas", "description": "Programas, períodos, grupos y horarios [CAR-02]."},
    {"name": "matriculas", "description": "Inscripción y retiro [CAR-02, CAR-04]."},
    {"name": "asistencia", "description": "Asistencia por sesión de clase [CAR-05]."},
    {"name": "evaluaciones", "description": "Evaluación cualitativa [CAR-06]."},
    {
        "name": "reportes",
        "description": "Reportes exportables (xlsx/pdf/csv) y dashboards [CAR-07, CAR-08].",
    },
    {"name": "auditoria", "description": "Consulta de auditoría [CAR-10]."},
    {"name": "integracion-alcaldia", "description": "Importar/exportar CSV (stub) [ON-1]."},
    {"name": "biblioteca", "description": "Módulo Biblioteca [CAR-13 a CAR-19]."},
]


# ---------------------------------------------------------------- sistema / salud
class RespuestaSalud(BaseModel):
    estado: str = Field(examples=["ok"])
    version: str = Field(examples=[VERSION])
    entorno: str = Field(examples=["local"])
    base_datos: str = Field(examples=["ok"])


router_sistema = APIRouter(tags=["sistema"])


@router_sistema.get("/salud", response_model=RespuestaSalud, summary="Estado de la plataforma")
def salud() -> RespuestaSalud:
    """Indica si la API está activa y si la base de datos responde."""
    bd_ok = verificar_conexion()
    return RespuestaSalud(
        estado="ok" if bd_ok else "degradado",
        version=VERSION,
        entorno=config.entorno,
        base_datos="ok" if bd_ok else "error",
    )


# Routers de la API: se agregan aquí a medida que se implementa cada módulo.
ROUTERS_API: list[APIRouter] = [
    router_sistema,
    router_auth,
    router_usuarios,
    router_estudiantes,
    router_educadores,
    router_programas,
    router_matriculas,
    router_asistencia,
    router_evaluaciones,
    router_reportes,
    router_auditoria,
    router_integracion,
    # Módulo Biblioteca (Release 3.0)
    router_bib_catalogo,
    router_bib_usuarios,
    router_bib_inventario,
    router_bib_prestamos,
    router_bib_actividades,
    router_bib_encuestas,
    router_bib_informes,
]


# ---------------------------------------------------------------- aplicación
@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI) -> AsyncIterator[None]:
    # Crea las tablas que falten (no borra datos). Ver scripts/reiniciar_bd.py.
    crear_tablas()
    logger.info("Plataforma Lucy Tejada %s iniciada (entorno=%s)", VERSION, config.entorno)
    yield


def crear_app() -> FastAPI:
    app = FastAPI(
        title="Plataforma de Gestión — Centro Cultural Lucy Tejada",
        description=(
            "API REST del Centro Cultural Lucy Tejada y del módulo de la Biblioteca "
            "Pública Ramón Correa Mejía. Errores con formato "
            "`{ error: { codigo, mensaje, detalles? } }`."
        ),
        version=VERSION,
        openapi_tags=TAGS_OPENAPI,
        lifespan=ciclo_de_vida,
    )

    # Límite de peticiones (slowapi)
    app.state.limiter = limitador

    # Middleware: el último agregado es el primero en ejecutarse.
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origenes,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )
    app.add_middleware(OrigenCsrfMiddleware, origenes_permitidos=config.cors_origenes)
    app.add_middleware(CabecerasSeguridadMiddleware, hsts=config.cookie_segura)
    app.add_middleware(RegistroPeticionesMiddleware)

    registrar_manejadores(app)

    for router in ROUTERS_API:
        app.include_router(router, prefix=PREFIJO_API)
    app.include_router(router_paginas)
    app.mount("/static", StaticFiles(directory=DIRECTORIO_STATIC), name="static")
    return app


app = crear_app()
