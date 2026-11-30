"""Servicio central de auditoría [CAR-10, RN-09, RN-10].

- `registrar()`: inicios de sesión exitosos y fallidos (RN-09).
- Creaciones, actualizaciones y eliminaciones: automáticas (ver automatica.py, RN-10).
- `listar()`: consulta con filtros para el administrador.
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import select
from sqlmodel import Session

from app.comun import Paginacion, paginar
from app.modulos.auditoria.modelos import Auditoria
from app.modulos.usuarios.modelos import Usuario


def registrar(
    sesion: Session,
    accion: str,
    entidad: str,
    *,
    entidad_id: int | None = None,
    usuario_id: int | None = None,
    datos_antes: dict[str, Any] | None = None,
    datos_despues: dict[str, Any] | None = None,
    ip: str | None = None,
) -> Auditoria:
    """Agrega un registro de auditoría a la sesión (lo confirma quien hace commit)."""
    registro = Auditoria(
        usuario_id=usuario_id,
        accion=accion,
        entidad=entidad,
        entidad_id=entidad_id,
        datos_antes=datos_antes,
        datos_despues=datos_despues,
        ip=ip,
    )
    sesion.add(registro)
    return registro


# ---------------------------------------------------------------- consulta [CAR-10]

ACCIONES = ["login", "login_fallido", "crear", "actualizar", "eliminar"]


def _fila(fila: Any) -> dict[str, Any]:
    registro, email = fila
    return {**registro.model_dump(), "usuario": email}


def listar(
    sesion: Session,
    paginacion: Paginacion,
    *,
    usuario: str | None = None,
    accion: str | None = None,
    entidad: str | None = None,
    desde: date | None = None,
    hasta: date | None = None,
) -> dict[str, Any]:
    """Más recientes primero. `desde`/`hasta` son fechas (UTC) inclusivas."""
    consulta = (
        select(Auditoria, Usuario.email)
        .outerjoin(Usuario, Usuario.id == Auditoria.usuario_id)
        .order_by(Auditoria.fecha.desc(), Auditoria.id.desc())
    )
    if usuario:
        consulta = consulta.where(Usuario.email.ilike(f"%{usuario.strip()}%"))
    if accion:
        consulta = consulta.where(Auditoria.accion == accion)
    if entidad:
        consulta = consulta.where(Auditoria.entidad == entidad)
    if desde:
        consulta = consulta.where(Auditoria.fecha >= datetime.combine(desde, time.min, UTC))
    if hasta:
        consulta = consulta.where(
            Auditoria.fecha < datetime.combine(hasta + timedelta(days=1), time.min, UTC)
        )
    return paginar(sesion, consulta, paginacion, _fila)


def entidades(sesion: Session) -> list[str]:
    return list(
        sesion.execute(select(Auditoria.entidad).distinct().order_by(Auditoria.entidad)).scalars()
    )
