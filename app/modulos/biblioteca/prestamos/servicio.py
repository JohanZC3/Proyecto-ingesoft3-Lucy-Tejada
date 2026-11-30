"""Préstamos y devoluciones [CAR-15].

RN-12: el ejemplar debe estar disponible; el lector activo y sin préstamos vencidos;
máximo de préstamos simultáneos y plazo en días configurables (por defecto 3 y 8,
supuesto S-3). Préstamo -> ejemplar "prestado"; devolución -> "disponible". Todo en
una transacción exclusiva: dos bibliotecarios no pueden prestar el mismo ejemplar a la vez.
"""

from datetime import date, timedelta
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlmodel import Session

from app.base_datos import ahora, transaccion_exclusiva
from app.comun import Paginacion, paginar
from app.config import config
from app.errores import ErrorNegocio, ErrorNoEncontrado, ErrorValidacion
from app.modulos.biblioteca.inventario.modelos import Ejemplar, EstadoEjemplar, Material
from app.modulos.biblioteca.prestamos.modelos import EstadoPrestamo, Prestamo
from app.modulos.biblioteca.usuarios_biblioteca.modelos import LectorBiblioteca
from app.modulos.usuarios.modelos import Usuario


def hoy() -> date:
    return date.today()


def esta_vencido(prestamo: Prestamo, referencia: date | None = None) -> bool:
    return prestamo.estado == EstadoPrestamo.activo and prestamo.fecha_vencimiento < (
        referencia or hoy()
    )


def estado_efectivo(prestamo: Prestamo) -> EstadoPrestamo:
    """ "Vencido" se calcula: activo con la fecha de vencimiento ya pasada."""
    return EstadoPrestamo.vencido if esta_vencido(prestamo) else prestamo.estado


def _buscar_ejemplar(
    sesion: Session, ejemplar_id: int | None, codigo: str | None
) -> Ejemplar | None:
    consulta = select(Ejemplar).with_for_update()
    if ejemplar_id is not None:
        consulta = consulta.where(Ejemplar.id == ejemplar_id)
    else:
        consulta = consulta.where(Ejemplar.codigo_inventario == (codigo or "").strip().upper())
    return sesion.execute(consulta).scalar_one_or_none()


def prestar(
    sesion: Session,
    usuario: Usuario,
    lector_id: int,
    ejemplar_id: int | None = None,
    codigo_inventario: str | None = None,
) -> Prestamo:
    if ejemplar_id is None and not codigo_inventario:
        raise ErrorValidacion("Indique el ejemplar (id o código de inventario).")
    with transaccion_exclusiva(sesion):
        ejemplar = _buscar_ejemplar(sesion, ejemplar_id, codigo_inventario)
        if ejemplar is None:
            raise ErrorNoEncontrado("El ejemplar no existe.")
        if ejemplar.estado != EstadoEjemplar.disponible:
            raise ErrorNegocio(
                "El ejemplar no está disponible "
                f"(estado: {ejemplar.estado.value.replace('_', ' ')}).",
                codigo="ejemplar_no_disponible",
            )
        material = sesion.get(Material, ejemplar.material_id)
        if not material.activo:
            raise ErrorNegocio(
                "El material fue retirado del catálogo.", codigo="ejemplar_no_disponible"
            )

        lector = sesion.get(LectorBiblioteca, lector_id)
        if lector is None:
            raise ErrorNoEncontrado("El lector no existe.")
        if not lector.activo:
            raise ErrorNegocio("El lector está inactivo.", codigo="lector_inactivo")

        activos = list(
            sesion.execute(
                select(Prestamo).where(
                    Prestamo.bib_usuario_id == lector_id, Prestamo.estado == EstadoPrestamo.activo
                )
            ).scalars()
        )
        if any(esta_vencido(p) for p in activos):
            raise ErrorNegocio(
                "El lector tiene préstamos vencidos; debe devolverlos antes de un nuevo préstamo.",
                codigo="prestamos_vencidos",
            )
        if len(activos) >= config.prestamo_max_simultaneos:
            raise ErrorNegocio(
                f"El lector ya tiene {len(activos)} préstamos activos "
                f"(máximo {config.prestamo_max_simultaneos}).",
                codigo="maximo_prestamos",
            )

        prestamo = Prestamo(
            ejemplar_id=ejemplar.id,
            bib_usuario_id=lector_id,
            fecha_vencimiento=hoy() + timedelta(days=config.prestamo_plazo_dias),
            registrado_por=usuario.id,
        )
        ejemplar.estado = EstadoEjemplar.prestado
        sesion.add(prestamo)
    return prestamo


def devolver(sesion: Session, usuario: Usuario, prestamo_id: int) -> Prestamo:
    with transaccion_exclusiva(sesion):
        prestamo = sesion.execute(
            select(Prestamo).where(Prestamo.id == prestamo_id).with_for_update()
        ).scalar_one_or_none()
        if prestamo is None:
            raise ErrorNoEncontrado("El préstamo no existe.")
        if prestamo.estado != EstadoPrestamo.activo:
            raise ErrorNegocio("El préstamo ya fue devuelto.", codigo="prestamo_devuelto")
        prestamo.estado = EstadoPrestamo.devuelto
        prestamo.fecha_devolucion = ahora()
        prestamo.recibido_por = usuario.id
        ejemplar = sesion.get(Ejemplar, prestamo.ejemplar_id)
        ejemplar.estado = EstadoEjemplar.disponible
    return prestamo


# ---------------------------------------------------------------- consultas


def _fila(fila: Any) -> dict[str, Any]:
    prestamo, codigo, titulo, nombres, apellidos, documento = fila
    efectivo = estado_efectivo(prestamo)
    return {
        **prestamo.model_dump(),
        "estado": efectivo,
        "dias_vencido": (hoy() - prestamo.fecha_vencimiento).days
        if efectivo == EstadoPrestamo.vencido
        else 0,
        "codigo_inventario": codigo,
        "titulo": titulo,
        "lector": f"{nombres} {apellidos}",
        "documento_lector": documento,
    }


def _consulta_base() -> Any:
    return (
        select(
            Prestamo,
            Ejemplar.codigo_inventario,
            Material.titulo,
            LectorBiblioteca.nombres,
            LectorBiblioteca.apellidos,
            LectorBiblioteca.numero_documento,
        )
        .join(Ejemplar, Ejemplar.id == Prestamo.ejemplar_id)
        .join(Material, Material.id == Ejemplar.material_id)
        .join(LectorBiblioteca, LectorBiblioteca.id == Prestamo.bib_usuario_id)
    )


def detalle(sesion: Session, prestamo_id: int) -> dict[str, Any]:
    fila = sesion.execute(_consulta_base().where(Prestamo.id == prestamo_id)).first()
    if fila is None:
        raise ErrorNoEncontrado("El préstamo no existe.")
    return _fila(fila)


def listar(
    sesion: Session,
    paginacion: Paginacion,
    *,
    estado: EstadoPrestamo | None = None,
    lector_id: int | None = None,
    ejemplar_id: int | None = None,
    buscar: str | None = None,
) -> dict[str, Any]:
    """Filtros: estado (activo, vencido, devuelto), lector y ejemplar.
    Con lector_id o ejemplar_id sirve como historial de ese lector o ejemplar."""
    consulta = _consulta_base().order_by(Prestamo.fecha_prestamo.desc(), Prestamo.id.desc())
    activo = Prestamo.estado == EstadoPrestamo.activo
    if estado == EstadoPrestamo.vencido:
        consulta = consulta.where(and_(activo, Prestamo.fecha_vencimiento < hoy()))
    elif estado == EstadoPrestamo.activo:
        consulta = consulta.where(activo)  # incluye los vencidos (siguen sin devolver)
    elif estado == EstadoPrestamo.devuelto:
        consulta = consulta.where(Prestamo.estado == EstadoPrestamo.devuelto)
    if lector_id:
        consulta = consulta.where(Prestamo.bib_usuario_id == lector_id)
    if ejemplar_id:
        consulta = consulta.where(Prestamo.ejemplar_id == ejemplar_id)
    if buscar:
        patron = f"%{buscar.strip()}%"
        consulta = consulta.where(
            or_(
                Material.titulo.ilike(patron),
                Ejemplar.codigo_inventario.ilike(patron),
                LectorBiblioteca.numero_documento.ilike(patron),
                LectorBiblioteca.apellidos.ilike(patron),
            )
        )
    return paginar(sesion, consulta, paginacion, _fila)


def contar_vencidos(sesion: Session) -> int:
    return sesion.execute(
        select(func.count()).where(
            Prestamo.estado == EstadoPrestamo.activo, Prestamo.fecha_vencimiento < hoy()
        )
    ).scalar_one()
