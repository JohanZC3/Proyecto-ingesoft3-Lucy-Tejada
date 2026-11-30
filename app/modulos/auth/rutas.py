"""Rutas /auth [CAR-03, CAR-09]. Límite de peticiones más estricto (sección 11)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.config import config
from app.limitador import limitador
from app.modulos.auth import servicio
from app.modulos.auth.esquemas import (
    RespuestaLogin,
    SolicitudCambioClave,
    SolicitudLogin,
    UsuarioSesion,
)
from app.modulos.usuarios.modelos import Usuario
from app.seguridad import (
    COOKIE_ACCESO,
    COOKIE_REFRESCO,
    RUTA_COOKIE_REFRESCO,
    SesionBD,
    autenticar_permitiendo_cambio_clave,
)

router = APIRouter(prefix="/auth", tags=["auth"])

UsuarioPermitiendoCambio = Annotated[Usuario, Depends(autenticar_permitiendo_cambio_clave)]


def _poner_cookies(respuesta: Response, acceso: str, refresh: str) -> None:
    """Cookies HttpOnly + SameSite=Strict (+ Secure en HTTPS), sección 11."""
    comunes = {"httponly": True, "samesite": "strict", "secure": config.cookie_segura}
    respuesta.set_cookie(
        COOKIE_ACCESO, acceso, max_age=config.minutos_token_acceso * 60, path="/", **comunes
    )
    respuesta.set_cookie(
        COOKIE_REFRESCO,
        refresh,
        max_age=config.dias_refresh_token * 86400,
        path=RUTA_COOKIE_REFRESCO,
        **comunes,
    )


def _borrar_cookies(respuesta: Response) -> None:
    respuesta.delete_cookie(COOKIE_ACCESO, path="/")
    respuesta.delete_cookie(COOKIE_REFRESCO, path=RUTA_COOKIE_REFRESCO)


@router.post("/login", response_model=RespuestaLogin, summary="Iniciar sesión [CAR-09]")
@limitador.limit(config.limite_peticiones_auth)
def login(
    request: Request, response: Response, datos: SolicitudLogin, sesion: SesionBD
) -> RespuestaLogin:
    """Bloquea la cuenta 15 min tras 5 intentos fallidos (RN-09). Todo intento se audita."""
    ip = request.client.host if request.client else None
    usuario, acceso, refresh = servicio.iniciar_sesion(sesion, datos.email, datos.clave, ip)
    _poner_cookies(response, acceso, refresh)
    return RespuestaLogin(usuario=UsuarioSesion.model_validate(usuario), token_acceso=acceso)


@router.post("/refresh", response_model=RespuestaLogin, summary="Renovar sesión [CAR-09]")
@limitador.limit(config.limite_peticiones_auth)
def refresh(request: Request, response: Response, sesion: SesionBD) -> RespuestaLogin:
    """Usa la cookie de refresh token (7 días) para emitir un nuevo token de acceso."""
    usuario, acceso, nuevo = servicio.refrescar(sesion, request.cookies.get(COOKIE_REFRESCO))
    _poner_cookies(response, acceso, nuevo)
    return RespuestaLogin(usuario=UsuarioSesion.model_validate(usuario), token_acceso=acceso)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión [CAR-09]")
def logout(
    request: Request, response: Response, sesion: SesionBD, _usuario: UsuarioPermitiendoCambio
) -> None:
    servicio.cerrar_sesion(sesion, request.cookies.get(COOKIE_REFRESCO))
    _borrar_cookies(response)


@router.post(
    "/cambiar-clave",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cambiar clave (obligatorio en el primer ingreso) [CAR-03]",
)
def cambiar_clave(
    response: Response,
    datos: SolicitudCambioClave,
    sesion: SesionBD,
    usuario: UsuarioPermitiendoCambio,
) -> None:
    """Revoca las demás sesiones y emite tokens nuevos para la sesión actual."""
    servicio.cambiar_clave(sesion, usuario, datos.clave_actual, datos.clave_nueva)
    acceso, refresh = servicio.emitir_tokens(sesion, usuario)
    sesion.commit()
    _poner_cookies(response, acceso, refresh)


@router.get("/me", response_model=UsuarioSesion, summary="Usuario de la sesión actual")
def yo(usuario: UsuarioPermitiendoCambio) -> Usuario:
    return usuario
