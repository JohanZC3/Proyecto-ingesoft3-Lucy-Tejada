"""Auditoría automática de modificaciones [CAR-10, RN-10].

Se engancha a los eventos de la sesión de SQLAlchemy, así TODA creación,
actualización o eliminación (lógica o física) queda registrada sin escribir
código de auditoría en cada servicio:

- `after_flush`: con los cambios ya enviados a la BD (los objetos nuevos ya tienen
  id) y el historial de atributos aún disponible, se arma la lista de registros.
- `after_flush_postexec`: se agregan los registros de auditoría a la sesión; se
  guardan en la misma transacción que el cambio (si el cambio se revierte, su
  auditoría también).

Quién y desde dónde: `sesion.info["usuario_id"]` lo pone `app.seguridad.autenticar`
y `sesion.info["ip"]` lo pone `app.base_datos.obtener_sesion`.
"""

from datetime import date, datetime, time
from enum import Enum
from typing import Any

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from app.modulos.auditoria.modelos import Auditoria

TABLAS_EXCLUIDAS = {"auditoria", "refresh_tokens"}
# Cambios técnicos que no son "modificaciones de información" (evita ruido en cada login).
CAMPOS_IGNORADOS = {
    "creado_en",
    "actualizado_en",
    "ultimo_login",
    "intentos_fallidos",
    "bloqueado_hasta",
    "texto_busqueda",
}
# Nunca se copian a la auditoría (sección 11: sin secretos en registros).
CAMPOS_SECRETOS = {"password_hash", "token_hash"}
CLAVE_PENDIENTES = "_auditoria_pendiente"


def _valor(valor: Any) -> Any:
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, date | datetime | time):
        return valor.isoformat()
    return valor


def _tabla(objeto: Any) -> str | None:
    return getattr(objeto, "__tablename__", None)


def _auditable(objeto: Any) -> bool:
    tabla = _tabla(objeto)
    return tabla is not None and tabla not in TABLAS_EXCLUIDAS and not isinstance(objeto, Auditoria)


def _foto(objeto: Any) -> dict[str, Any]:
    return {
        atributo.key: "***"
        if atributo.key in CAMPOS_SECRETOS
        else _valor(getattr(objeto, atributo.key))
        for atributo in inspect(objeto).mapper.column_attrs
        if atributo.key not in CAMPOS_IGNORADOS
    }


def _diferencias(objeto: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    estado = inspect(objeto)
    antes: dict[str, Any] = {}
    despues: dict[str, Any] = {}
    for atributo in estado.mapper.column_attrs:
        clave = atributo.key
        if clave in CAMPOS_IGNORADOS:
            continue
        historial = estado.attrs[clave].history
        if not historial.has_changes():
            continue
        previo = historial.deleted[0] if historial.deleted else None
        nuevo = historial.added[0] if historial.added else None
        if previo == nuevo:
            continue
        secreto = clave in CAMPOS_SECRETOS
        antes[clave] = "***" if secreto else _valor(previo)
        despues[clave] = "***" if secreto else _valor(nuevo)
    return antes, despues


@event.listens_for(Session, "after_flush")
def _recolectar(sesion: Session, _contexto: Any) -> None:
    if sesion.info.get("sin_auditoria"):
        return
    pendientes: list[dict[str, Any]] = sesion.info.setdefault(CLAVE_PENDIENTES, [])
    for objeto in sesion.new:
        if _auditable(objeto):
            pendientes.append(
                {
                    "accion": "crear",
                    "entidad": _tabla(objeto),
                    "entidad_id": objeto.id,
                    "datos_despues": _foto(objeto),
                }
            )
    for objeto in sesion.dirty:
        if not _auditable(objeto) or not sesion.is_modified(objeto, include_collections=False):
            continue
        antes, despues = _diferencias(objeto)
        if not despues:
            continue
        # RN-18: desactivar (activo -> false) es una eliminación lógica.
        accion = "eliminar" if despues.get("activo") is False else "actualizar"
        pendientes.append(
            {
                "accion": accion,
                "entidad": _tabla(objeto),
                "entidad_id": objeto.id,
                "datos_antes": antes,
                "datos_despues": despues,
            }
        )
    for objeto in sesion.deleted:
        if _auditable(objeto):
            pendientes.append(
                {
                    "accion": "eliminar",
                    "entidad": _tabla(objeto),
                    "entidad_id": objeto.id,
                    "datos_antes": _foto(objeto),
                }
            )


@event.listens_for(Session, "after_flush_postexec")
def _guardar(sesion: Session, _contexto: Any) -> None:
    pendientes = sesion.info.pop(CLAVE_PENDIENTES, None)
    if not pendientes:
        return
    for registro in pendientes:
        sesion.add(
            Auditoria(
                usuario_id=sesion.info.get("usuario_id"), ip=sesion.info.get("ip"), **registro
            )
        )
