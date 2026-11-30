"""Rutas /usuarios (administrador) [CAR-03, CAR-09]."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.comun import Pagina, Paginacion
from app.modulos.usuarios import servicio
from app.modulos.usuarios.esquemas import ClaveTemporal, UsuarioCrear, UsuarioLeer
from app.modulos.usuarios.modelos import Rol
from app.seguridad import SesionBD, SoloAdministrador

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.get("", response_model=Pagina[UsuarioLeer], summary="Listar cuentas [CAR-09]")
def listar(
    sesion: SesionBD,
    _admin: SoloAdministrador,
    paginacion: Annotated[Paginacion, Depends()],
    rol: Rol | None = None,
) -> dict:
    return servicio.listar(sesion, paginacion, rol)


@router.post(
    "",
    response_model=ClaveTemporal,
    status_code=status.HTTP_201_CREATED,
    summary="Crear cuenta de personal (administrador/bibliotecario) [CAR-03, CAR-09]",
)
def crear(datos: UsuarioCrear, sesion: SesionBD, _admin: SoloAdministrador) -> ClaveTemporal:
    usuario, clave = servicio.crear_usuario(sesion, datos.email, datos.rol)
    sesion.commit()
    return ClaveTemporal(usuario_id=usuario.id, email=usuario.email, clave_temporal=clave)


@router.post(
    "/{usuario_id:int}/restablecer-clave",
    response_model=ClaveTemporal,
    summary="Generar nueva clave temporal [CAR-03]",
)
def restablecer_clave(
    usuario_id: int, sesion: SesionBD, _admin: SoloAdministrador
) -> ClaveTemporal:
    usuario, clave = servicio.restablecer_clave(sesion, usuario_id)
    return ClaveTemporal(usuario_id=usuario.id, email=usuario.email, clave_temporal=clave)
