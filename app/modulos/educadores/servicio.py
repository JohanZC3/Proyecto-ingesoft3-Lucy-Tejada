"""Educadores: gestión por el administrador, con usuario y clave temporal (RN-02)."""

from typing import Any

from sqlalchemy import Row, or_, select
from sqlmodel import Session

from app.comun import Paginacion, aplicar_cambios, paginar
from app.errores import ErrorConflicto, ErrorNoEncontrado
from app.modulos.educadores.esquemas import EducadorActualizar, EducadorCrear
from app.modulos.educadores.modelos import Educador
from app.modulos.usuarios import servicio as usuarios
from app.modulos.usuarios.modelos import Rol, Usuario


def a_dict(educador: Educador, email: str) -> dict[str, Any]:
    return {**educador.model_dump(), "email": email}


def _fila_a_dict(fila: Row) -> dict[str, Any]:
    return a_dict(fila[0], fila[1])


def _verificar_documento_unico(sesion: Session, numero: str, excluir_id: int | None = None) -> None:
    consulta = select(Educador.id).where(Educador.numero_documento == numero)
    if excluir_id is not None:
        consulta = consulta.where(Educador.id != excluir_id)
    if sesion.execute(consulta).first():
        raise ErrorConflicto(
            "Ya existe un educador con ese número de documento.", codigo="documento_duplicado"
        )


def crear(sesion: Session, datos: EducadorCrear) -> dict[str, Any]:
    clave_y_hash = usuarios.generar_clave_cifrada()  # bcrypt antes de tomar el turno de escritura
    _verificar_documento_unico(sesion, datos.numero_documento)
    usuario, clave = usuarios.crear_usuario(sesion, datos.email, Rol.educador, clave_y_hash)
    educador = Educador(usuario_id=usuario.id, **datos.model_dump(exclude={"email"}))
    sesion.add(educador)
    sesion.commit()
    return {**a_dict(educador, usuario.email), "clave_temporal": clave}


def listar(
    sesion: Session, paginacion: Paginacion, buscar: str | None = None, activo: bool | None = True
) -> dict[str, Any]:
    consulta = (
        select(Educador, Usuario.email)
        .join(Usuario, Usuario.id == Educador.usuario_id)
        .order_by(Educador.apellidos, Educador.nombres)
    )
    if activo is not None:
        consulta = consulta.where(Educador.activo == activo)
    if buscar:
        patron = f"%{buscar.strip()}%"
        consulta = consulta.where(
            or_(
                Educador.nombres.ilike(patron),
                Educador.apellidos.ilike(patron),
                Educador.numero_documento.ilike(patron),
            )
        )
    return paginar(sesion, consulta, paginacion, _fila_a_dict)


def obtener_modelo(sesion: Session, educador_id: int) -> Educador:
    educador = sesion.get(Educador, educador_id)
    if educador is None:
        raise ErrorNoEncontrado("El educador no existe.")
    return educador


def obtener(sesion: Session, educador_id: int) -> dict[str, Any]:
    educador = obtener_modelo(sesion, educador_id)
    return a_dict(educador, sesion.get(Usuario, educador.usuario_id).email)


def de_usuario(sesion: Session, usuario: Usuario) -> Educador | None:
    return sesion.execute(
        select(Educador).where(Educador.usuario_id == usuario.id)
    ).scalar_one_or_none()


def actualizar(sesion: Session, educador_id: int, datos: EducadorActualizar) -> dict[str, Any]:
    educador = obtener_modelo(sesion, educador_id)
    cambios = datos.model_dump(exclude_unset=True)
    if "numero_documento" in cambios:
        _verificar_documento_unico(sesion, cambios["numero_documento"], excluir_id=educador_id)
    aplicar_cambios(educador, cambios)
    sesion.commit()
    return obtener(sesion, educador_id)


def eliminar(sesion: Session, educador_id: int) -> None:
    """Eliminación lógica (RN-18)."""
    educador = obtener_modelo(sesion, educador_id)
    educador.activo = False
    usuarios.desactivar(sesion, educador.usuario_id)
    sesion.commit()
