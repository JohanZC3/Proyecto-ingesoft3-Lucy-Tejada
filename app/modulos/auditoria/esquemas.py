from datetime import datetime
from typing import Any

from pydantic import BaseModel


class RegistroAuditoria(BaseModel):
    id: int
    fecha: datetime
    usuario_id: int | None
    usuario: str | None
    accion: str
    entidad: str
    entidad_id: int | None
    datos_antes: dict[str, Any] | None
    datos_despues: dict[str, Any] | None
    ip: str | None
