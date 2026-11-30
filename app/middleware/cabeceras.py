"""Middleware de cabeceras de seguridad (sección 11) y registro simple de peticiones."""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("lucy_tejada.peticiones")

# CSP de la aplicación: solo recursos propios (Bootstrap y Chart.js están en static/vendor).
# Sin scripts en línea: todo el JS va en archivos de app/static/js/.
CSP_APP = (
    "default-src 'self'; "
    "img-src 'self' data:; "
    "style-src 'self'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

# Swagger UI (/docs) y ReDoc cargan sus archivos desde un CDN y usan un script en línea.
CSP_DOCS = (
    "default-src 'self'; "
    "img-src 'self' data: https://fastapi.tiangolo.com; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "frame-ancestors 'none'"
)

RUTAS_DOCS = ("/docs", "/redoc")


class CabecerasSeguridadMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, hsts: bool = False) -> None:  # noqa: ANN001
        super().__init__(app)
        self.hsts = hsts  # solo detrás de HTTPS (staging/produccion)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        respuesta = await call_next(request)
        if request.url.path.startswith("/api/"):
            # Datos personales: que ni el navegador ni proxies intermedios los guarden.
            respuesta.headers.setdefault("Cache-Control", "no-store")
        if self.hsts:
            respuesta.headers["Strict-Transport-Security"] = "max-age=31536000"
        es_docs = request.url.path.startswith(RUTAS_DOCS)
        respuesta.headers["Content-Security-Policy"] = CSP_DOCS if es_docs else CSP_APP
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["X-Frame-Options"] = "DENY"
        respuesta.headers["Referrer-Policy"] = "same-origin"
        respuesta.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return respuesta


class RegistroPeticionesMiddleware(BaseHTTPMiddleware):
    """Log de una línea por petición: método, ruta, estado y duración.

    No se registran query strings, cuerpos ni cabeceras (pueden tener datos sensibles).
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        inicio = time.perf_counter()
        respuesta = await call_next(request)
        duracion_ms = (time.perf_counter() - inicio) * 1000
        if not request.url.path.startswith("/static/"):
            logger.info(
                "%s %s -> %s (%.1f ms)",
                request.method,
                request.url.path,
                respuesta.status_code,
                duracion_ms,
            )
        return respuesta


METODOS_QUE_MODIFICAN = {"POST", "PUT", "PATCH", "DELETE"}


class OrigenCsrfMiddleware(BaseHTTPMiddleware):
    """Protección CSRF (sección 11): en peticiones que modifican datos, si el navegador
    envía el encabezado Origin, debe ser el propio sitio o un origen permitido.

    Complementa a las cookies SameSite=Strict. Clientes sin navegador (pruebas,
    Swagger con Bearer, curl) no envían Origin y no se ven afectados.
    """

    def __init__(self, app, origenes_permitidos: list[str]) -> None:  # noqa: ANN001
        super().__init__(app)
        self.origenes_permitidos = set(origenes_permitidos)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        origen = request.headers.get("origin")
        if request.method in METODOS_QUE_MODIFICAN and origen:
            propio = f"{request.url.scheme}://{request.url.netloc}"
            if origen != propio and origen not in self.origenes_permitidos:
                from app.errores import respuesta_error

                return respuesta_error(
                    403, "origen_no_permitido", "Origen de la petición no permitido."
                )
        return await call_next(request)
