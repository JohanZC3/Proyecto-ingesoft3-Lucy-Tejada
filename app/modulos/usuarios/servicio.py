"""Cuentas de usuario [CAR-03, CAR-09]."""

from sqlalchemy import select, update
from sqlmodel import Session

from app.comun import Paginacion, paginar
from app.errores import ErrorConflicto, ErrorNoEncontrado
from app.modulos.usuarios.modelos import RefreshToken, Rol, Usuario
from app.seguridad import generar_clave_temporal, hash_clave


def crear_usuario(
    sesion: Session, email: str, rol: Rol, clave_y_hash: tuple[str, str] | None = None
) -> tuple[Usuario, str]:
    """Crea la cuenta con clave temporal aleatoria (RN-02). No hace commit.

    Devuelve (usuario, clave_temporal). La clave en claro no se guarda en ningún lado.
    `clave_y_hash` permite pasar una clave ya cifrada (importación masiva en paralelo).
    """
    clave, hash_ = clave_y_hash or generar_clave_cifrada()  # bcrypt antes de consultar la BD
    if sesion.execute(select(Usuario.id).where(Usuario.email == email)).first():
        raise ErrorConflicto("Ya existe una cuenta con ese correo.", codigo="email_duplicado")
    usuario = Usuario(email=email, rol=rol, password_hash=hash_, debe_cambiar_clave=True)
    sesion.add(usuario)
    sesion.flush()  # asigna el id
    return usuario, clave


def generar_clave_cifrada() -> tuple[str, str]:
    """(clave temporal, hash bcrypt)."""
    clave = generar_clave_temporal()
    return clave, hash_clave(clave)


def obtener(sesion: Session, usuario_id: int) -> Usuario:
    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise ErrorNoEncontrado("El usuario no existe.")
    return usuario


def listar(sesion: Session, paginacion: Paginacion, rol: Rol | None = None) -> dict:
    consulta = select(Usuario).order_by(Usuario.email)
    if rol:
        consulta = consulta.where(Usuario.rol == rol)
    return paginar(sesion, consulta, paginacion)


def revocar_refresh_tokens(sesion: Session, usuario_id: int) -> None:
    sesion.execute(
        update(RefreshToken)
        .where(RefreshToken.usuario_id == usuario_id, RefreshToken.revocado.is_(False))
        .values(revocado=True)
    )


def restablecer_clave(sesion: Session, usuario_id: int) -> tuple[Usuario, str]:
    """Genera una nueva clave temporal, exige cambiarla y cierra las sesiones abiertas."""
    clave, hash_ = generar_clave_cifrada()  # bcrypt antes de tomar el turno de escritura
    usuario = obtener(sesion, usuario_id)
    usuario.password_hash = hash_
    usuario.debe_cambiar_clave = True
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta = None
    revocar_refresh_tokens(sesion, usuario.id)
    sesion.commit()
    return usuario, clave


def desactivar(sesion: Session, usuario_id: int) -> None:
    """Eliminación lógica (RN-18): la cuenta deja de poder ingresar. No hace commit."""
    usuario = obtener(sesion, usuario_id)
    usuario.activo = False
    revocar_refresh_tokens(sesion, usuario_id)
