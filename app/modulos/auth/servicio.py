"""Autenticación [CAR-03, CAR-09, CAR-10].

RN-02/RN-03: primer ingreso con clave temporal -> cambio obligatorio.
RN-09: 5 intentos fallidos bloquean la cuenta 15 minutos; todo login se audita.
"""

from datetime import timedelta

from sqlalchemy import select
from sqlmodel import Session

from app.base_datos import ahora, liberar_turno_escritura
from app.config import config
from app.errores import ErrorNoAutenticado, ErrorValidacion
from app.modulos.auditoria import servicio as auditoria
from app.modulos.usuarios.modelos import RefreshToken, Usuario
from app.modulos.usuarios.servicio import revocar_refresh_tokens
from app.seguridad import (
    crear_token_acceso,
    generar_refresh_token,
    hash_clave,
    hash_ficticio,
    hash_token,
    validar_politica_clave,
    verificar_clave,
)

MENSAJE_CREDENCIALES = "Correo o clave incorrectos."


def emitir_tokens(sesion: Session, usuario: Usuario) -> tuple[str, str]:
    refresh = generar_refresh_token()
    sesion.add(
        RefreshToken(
            usuario_id=usuario.id,
            token_hash=hash_token(refresh),
            expira_en=ahora() + timedelta(days=config.dias_refresh_token),
        )
    )
    return crear_token_acceso(usuario), refresh


def iniciar_sesion(
    sesion: Session, email: str, clave: str, ip: str | None
) -> tuple[Usuario, str, str]:
    """Devuelve (usuario, token_acceso, refresh_token) o lanza ErrorNoAutenticado."""
    usuario = sesion.execute(select(Usuario).where(Usuario.email == email)).scalar_one_or_none()
    # bcrypt tarda ~0,25 s: se verifica la clave SIN retener el turno de escritura (CAR-11).
    liberar_turno_escritura(sesion)
    clave_correcta = verificar_clave(clave, usuario.password_hash if usuario else hash_ficticio())
    if usuario is not None:
        sesion.refresh(usuario)  # relee contadores dentro de la nueva transacción de escritura

    if usuario is None:
        auditoria.registrar(
            sesion, "login_fallido", "usuarios", ip=ip, datos_despues={"motivo": "no_existe"}
        )
        sesion.commit()
        raise ErrorNoAutenticado(MENSAJE_CREDENCIALES, codigo="credenciales_invalidas")

    momento = ahora()
    if usuario.bloqueado_hasta and usuario.bloqueado_hasta > momento:
        auditoria.registrar(
            sesion,
            "login_fallido",
            "usuarios",
            entidad_id=usuario.id,
            usuario_id=usuario.id,
            ip=ip,
            datos_despues={"motivo": "bloqueado"},
        )
        sesion.commit()
        minutos = int((usuario.bloqueado_hasta - momento).total_seconds() // 60) + 1
        raise ErrorNoAutenticado(
            f"Cuenta bloqueada temporalmente por intentos fallidos. Intente en {minutos} min.",
            codigo="cuenta_bloqueada",
        )

    if not usuario.activo or not clave_correcta:
        usuario.intentos_fallidos += 1
        motivo = "inactivo" if not usuario.activo else "clave_incorrecta"
        if usuario.intentos_fallidos >= config.max_intentos_login:  # RN-09
            usuario.bloqueado_hasta = momento + timedelta(minutes=config.minutos_bloqueo_login)
            usuario.intentos_fallidos = 0
            motivo = "bloqueo_por_intentos"
        auditoria.registrar(
            sesion,
            "login_fallido",
            "usuarios",
            entidad_id=usuario.id,
            usuario_id=usuario.id,
            ip=ip,
            datos_despues={"motivo": motivo},
        )
        sesion.commit()
        raise ErrorNoAutenticado(MENSAJE_CREDENCIALES, codigo="credenciales_invalidas")

    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    usuario.ultimo_login = momento
    acceso, refresh = emitir_tokens(sesion, usuario)
    auditoria.registrar(
        sesion, "login", "usuarios", entidad_id=usuario.id, usuario_id=usuario.id, ip=ip
    )
    sesion.commit()
    return usuario, acceso, refresh


def refrescar(sesion: Session, refresh: str | None) -> tuple[Usuario, str, str]:
    """Cambia un refresh token válido por un par nuevo (rotación: el viejo se revoca)."""
    if not refresh:
        raise ErrorNoAutenticado("Debe iniciar sesión.")
    registro = sesion.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh))
    ).scalar_one_or_none()
    if registro is None or registro.revocado or registro.expira_en <= ahora():
        raise ErrorNoAutenticado("La sesión expiró. Ingrese de nuevo.", codigo="sesion_expirada")
    usuario = sesion.get(Usuario, registro.usuario_id)
    if usuario is None or not usuario.activo:
        raise ErrorNoAutenticado("Sesión no válida.")
    registro.revocado = True
    acceso, nuevo_refresh = emitir_tokens(sesion, usuario)
    sesion.commit()
    return usuario, acceso, nuevo_refresh


def cerrar_sesion(sesion: Session, refresh: str | None) -> None:
    if refresh:
        registro = sesion.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh))
        ).scalar_one_or_none()
        if registro:
            registro.revocado = True
            sesion.commit()


def cambiar_clave(sesion: Session, usuario: Usuario, clave_actual: str, clave_nueva: str) -> None:
    """RN-03: valida la clave actual, la política y que la nueva sea distinta."""
    if not verificar_clave(clave_actual, usuario.password_hash):
        raise ErrorValidacion("La clave actual no es correcta.", codigo="clave_actual_incorrecta")
    validar_politica_clave(clave_nueva)
    if clave_nueva == clave_actual:
        raise ErrorValidacion(
            "La nueva clave debe ser distinta de la actual.", codigo="clave_repetida"
        )
    usuario.password_hash = hash_clave(clave_nueva)
    usuario.debe_cambiar_clave = False
    revocar_refresh_tokens(sesion, usuario.id)  # cierra otras sesiones abiertas
    sesion.commit()
