"""Errores propios y manejadores globales.

Formato único de error de la API (sección 9):
    { "error": { "codigo": "...", "mensaje": "...", "detalles": ... } }

Los servicios lanzan estas excepciones; las rutas no capturan nada, así quedan delgadas.
En rutas de páginas (no /api) se muestra una página HTML de error, y un 401
redirige a /login.
"""

import logging
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("lucy_tejada.errores")

PREFIJO_API = "/api/"


class ErrorAplicacion(Exception):
    """Base de los errores controlados de la aplicación."""

    estado_http: int = status.HTTP_400_BAD_REQUEST
    codigo: str = "error_aplicacion"

    def __init__(self, mensaje: str, *, codigo: str | None = None, detalles: Any = None) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje
        if codigo:
            self.codigo = codigo
        self.detalles = detalles


class ErrorNegocio(ErrorAplicacion):
    """Se rompió una regla de negocio (RN-xx). Ej.: grupo sin cupo."""

    estado_http = status.HTTP_409_CONFLICT
    codigo = "regla_negocio"


class ErrorValidacion(ErrorAplicacion):
    estado_http = status.HTTP_400_BAD_REQUEST
    codigo = "validacion"


class ErrorNoAutenticado(ErrorAplicacion):
    estado_http = status.HTTP_401_UNAUTHORIZED
    codigo = "no_autenticado"


class ErrorNoAutorizado(ErrorAplicacion):
    """El usuario está autenticado pero su rol no le permite la acción."""

    estado_http = status.HTTP_403_FORBIDDEN
    codigo = "no_autorizado"


class ErrorNoEncontrado(ErrorAplicacion):
    estado_http = status.HTTP_404_NOT_FOUND
    codigo = "no_encontrado"


class ErrorConflicto(ErrorAplicacion):
    """Duplicados (documento repetido, matrícula repetida...)."""

    estado_http = status.HTTP_409_CONFLICT
    codigo = "conflicto"


def respuesta_error(
    estado_http: int, codigo: str, mensaje: str, detalles: Any = None
) -> JSONResponse:
    cuerpo: dict[str, Any] = {"codigo": codigo, "mensaje": mensaje}
    if detalles is not None:
        cuerpo["detalles"] = detalles
    return JSONResponse(status_code=estado_http, content={"error": cuerpo})


def _es_api(request: Request) -> bool:
    return request.url.path.startswith(PREFIJO_API)


def _redirigir(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=status.HTTP_303_SEE_OTHER)


def _pagina_error(
    request: Request, estado_http: int, mensaje: str, codigo: str | None = None
) -> Response:
    """En páginas HTML: 401 -> /login (volviendo luego a la página pedida);
    clave temporal pendiente -> /cambiar-clave; los demás errores, página de error."""
    if estado_http == status.HTTP_401_UNAUTHORIZED:
        return _redirigir("/login?" + urlencode({"siguiente": request.url.path}))
    if codigo == "debe_cambiar_clave":
        return _redirigir("/cambiar-clave")
    from app.paginas.plantillas import plantillas  # import tardío: evita ciclo

    return plantillas.TemplateResponse(
        request,
        "error.html",
        {"estado_http": estado_http, "mensaje": mensaje},
        status_code=estado_http,
    )


_MENSAJES_HTTP = {
    400: "Solicitud inválida.",
    401: "Debe iniciar sesión.",
    403: "No tiene permisos para esta acción.",
    404: "El recurso solicitado no existe.",
    405: "Método no permitido.",
}


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(ErrorAplicacion)
    async def _error_aplicacion(request: Request, exc: ErrorAplicacion) -> Response:
        if not _es_api(request):
            return _pagina_error(request, exc.estado_http, exc.mensaje, exc.codigo)
        return respuesta_error(exc.estado_http, exc.codigo, exc.mensaje, exc.detalles)

    @app.exception_handler(RequestValidationError)
    async def _error_validacion(request: Request, exc: RequestValidationError) -> Response:
        detalles = [
            {"campo": ".".join(str(p) for p in e["loc"]), "mensaje": e["msg"]} for e in exc.errors()
        ]
        return respuesta_error(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "datos_invalidos",
            "Los datos enviados no son válidos.",
            detalles,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _error_http(request: Request, exc: StarletteHTTPException) -> Response:
        mensaje = _MENSAJES_HTTP.get(exc.status_code, str(exc.detail))
        if not _es_api(request):
            return _pagina_error(request, exc.status_code, mensaje)
        return respuesta_error(exc.status_code, f"http_{exc.status_code}", mensaje)

    @app.exception_handler(RateLimitExceeded)
    async def _limite_excedido(request: Request, exc: RateLimitExceeded) -> Response:
        return respuesta_error(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "limite_peticiones",
            "Demasiadas solicitudes. Intente de nuevo en un momento.",
        )

    @app.exception_handler(Exception)
    async def _error_inesperado(request: Request, exc: Exception) -> Response:
        # Se registra el tipo de error y la ruta, nunca el cuerpo de la petición
        # (podría contener contraseñas o datos personales).
        logger.exception("Error no controlado en %s %s", request.method, request.url.path)
        if not _es_api(request):
            return _pagina_error(request, 500, "Ocurrió un error inesperado.")
        return respuesta_error(500, "error_interno", "Ocurrió un error inesperado.")
