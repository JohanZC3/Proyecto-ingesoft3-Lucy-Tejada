"""Seguridad: contraseñas (bcrypt), tokens (JWT) y control de acceso por rol [CAR-03, CAR-09].

Dependencias para las rutas:
- `autenticar`: exige sesión válida y que el usuario ya haya cambiado su clave temporal.
- `autenticar_permitiendo_cambio_clave`: igual, pero deja pasar a quien debe cambiar
  la clave (solo la usan /auth/cambiar-clave y /auth/logout, RN-03).
- `autorizar(Rol.x, ...)`: además exige uno de los roles (el administrador siempre pasa).
"""

import hashlib
import secrets
import string
from datetime import timedelta
from functools import lru_cache
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.base_datos import ahora, liberar_turno_escritura, obtener_sesion
from app.config import config
from app.errores import ErrorNoAutenticado, ErrorNoAutorizado, ErrorValidacion
from app.modulos.usuarios.modelos import Rol, Usuario

COOKIE_ACCESO = "acceso"
COOKIE_REFRESCO = "refresco"
RUTA_COOKIE_REFRESCO = "/api/v1/auth"
ALGORITMO_JWT = "HS256"
LONGITUD_CLAVE_TEMPORAL = 12  # RN-02: mínimo 10
MAX_BYTES_BCRYPT = 72  # bcrypt ignora/rechaza lo que pase de 72 bytes

# ---------------------------------------------------------------- contraseñas


def hash_clave(clave: str) -> str:
    return bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=config.bcrypt_rondas)).decode()


def verificar_clave(clave: str, hash_guardado: str) -> bool:
    datos = clave.encode()
    if len(datos) > MAX_BYTES_BCRYPT:
        return False
    return bcrypt.checkpw(datos, hash_guardado.encode())


@lru_cache
def hash_ficticio() -> str:
    """Hash usado cuando el correo no existe, para que el tiempo de respuesta
    sea similar y no se pueda adivinar qué correos están registrados."""
    return hash_clave(secrets.token_urlsafe(16))


def generar_clave_temporal(longitud: int = LONGITUD_CLAVE_TEMPORAL) -> str:
    """Clave aleatoria (RN-02) que ya cumple la política: mayúscula, minúscula y número."""
    alfabeto = string.ascii_letters + string.digits
    while True:
        clave = "".join(secrets.choice(alfabeto) for _ in range(longitud))
        if cumple_politica(clave):
            return clave


def cumple_politica(clave: str) -> bool:
    """RN-03: mínimo 8 caracteres, con mayúscula, minúscula y número."""
    return (
        len(clave) >= 8
        and len(clave.encode()) <= MAX_BYTES_BCRYPT
        and any(c.isupper() for c in clave)
        and any(c.islower() for c in clave)
        and any(c.isdigit() for c in clave)
    )


def validar_politica_clave(clave: str) -> None:
    if not cumple_politica(clave):
        raise ErrorValidacion(
            "La clave debe tener mínimo 8 caracteres e incluir mayúscula, minúscula y número.",
            codigo="clave_debil",
        )


# ---------------------------------------------------------------- tokens


def crear_token_acceso(usuario: Usuario) -> str:
    momento = ahora()
    datos = {
        "sub": str(usuario.id),
        "rol": usuario.rol,
        "tipo": "acceso",
        "iat": momento,
        "exp": momento + timedelta(minutes=config.minutos_token_acceso),
    }
    return jwt.encode(datos, config.secreto_jwt, algorithm=ALGORITMO_JWT)


def decodificar_token_acceso(token: str) -> int:
    """Devuelve el id del usuario o lanza ErrorNoAutenticado."""
    try:
        datos = jwt.decode(token, config.secreto_jwt, algorithms=[ALGORITMO_JWT])
    except jwt.ExpiredSignatureError as exc:
        raise ErrorNoAutenticado("La sesión expiró.", codigo="token_expirado") from exc
    except jwt.InvalidTokenError as exc:
        raise ErrorNoAutenticado("Sesión no válida.") from exc
    if datos.get("tipo") != "acceso":
        raise ErrorNoAutenticado("Sesión no válida.")
    return int(datos["sub"])


def generar_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------- dependencias

esquema_bearer = HTTPBearer(
    auto_error=False,
    description="Token de acceso de POST /auth/login (para Swagger y pruebas).",
)

SesionBD = Annotated[Session, Depends(obtener_sesion)]


def _token_de_peticion(
    request: Request, credenciales: HTTPAuthorizationCredentials | None
) -> str | None:
    if credenciales is not None:
        return credenciales.credentials
    return request.cookies.get(COOKIE_ACCESO)


def cargar_usuario(sesion: Session, token: str | None) -> Usuario:
    if not token:
        raise ErrorNoAutenticado("Debe iniciar sesión.")
    usuario = sesion.get(Usuario, decodificar_token_acceso(token))
    if usuario is None or not usuario.activo:
        raise ErrorNoAutenticado("Sesión no válida.")
    return usuario


def autenticar_permitiendo_cambio_clave(
    request: Request,
    sesion: SesionBD,
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(esquema_bearer)],
) -> Usuario:
    usuario = cargar_usuario(sesion, _token_de_peticion(request, credenciales))
    request.state.usuario = usuario
    sesion.info["usuario_id"] = usuario.id  # quién hace los cambios (auditoría, CAR-10)
    liberar_turno_escritura(sesion)  # la petición vuelve a tomarlo solo cuando escriba
    return usuario


def usuario_opcional(request: Request, sesion: SesionBD) -> Usuario | None:
    """Usuario de la cookie de sesión, o None (páginas y endpoints públicos)."""
    try:
        return cargar_usuario(sesion, request.cookies.get(COOKIE_ACCESO))
    except ErrorNoAutenticado:
        return None


def autenticar(
    usuario: Annotated[Usuario, Depends(autenticar_permitiendo_cambio_clave)],
) -> Usuario:
    if usuario.debe_cambiar_clave:  # RN-03
        raise ErrorNoAutorizado(
            "Debe cambiar su clave temporal antes de continuar.", codigo="debe_cambiar_clave"
        )
    return usuario


def autorizar(*roles: Rol):  # noqa: ANN201 - devuelve una dependencia de FastAPI
    """Dependencia que exige uno de los roles. El administrador puede acceder a todo."""

    def _verificar(usuario: Annotated[Usuario, Depends(autenticar)]) -> Usuario:
        if usuario.rol != Rol.administrador and usuario.rol not in roles:
            raise ErrorNoAutorizado("No tiene permisos para esta acción.")
        return usuario

    return _verificar


UsuarioActual = Annotated[Usuario, Depends(autenticar)]
SoloAdministrador = Annotated[Usuario, Depends(autorizar(Rol.administrador))]
# Personal de la Biblioteca (supuesto S-1). El administrador también pasa.
Bibliotecario = Annotated[Usuario, Depends(autorizar(Rol.bibliotecario))]
