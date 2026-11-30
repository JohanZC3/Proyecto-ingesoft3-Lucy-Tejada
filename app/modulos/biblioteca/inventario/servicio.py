"""Inventario bibliográfico [CAR-18]: ingreso, clasificación, descarte y donaciones.

RN-13: un ejemplar descartado no se presta ni aparece disponible; el descarte exige motivo
       (y queda auditado automáticamente, CAR-10).
RN-14: una donación crea N ejemplares con origen "donacion", en una transacción exclusiva.
"""

from typing import Any
from uuid import uuid4

from sqlalchemy import case, func, select
from sqlmodel import Session

from app.base_datos import transaccion_exclusiva
from app.comun import Paginacion, aplicar_cambios, normalizar_busqueda, paginar
from app.errores import ErrorNegocio, ErrorNoEncontrado
from app.modulos.biblioteca.inventario.esquemas import (
    CambioEstado,
    DescarteCrear,
    DonacionCrear,
    MaterialActualizar,
    MaterialCrear,
)
from app.modulos.biblioteca.inventario.modelos import (
    Descarte,
    Donacion,
    Ejemplar,
    EstadoEjemplar,
    Material,
    OrigenEjemplar,
)
from app.modulos.usuarios.modelos import Usuario

PREFIJO_CODIGO = "BRCM"  # Biblioteca Ramón Correa Mejía


def crear_ejemplares(
    sesion: Session,
    material_id: int,
    cantidad: int,
    *,
    origen: OrigenEjemplar = OrigenEjemplar.compra,
    donacion_id: int | None = None,
    ubicacion: str | None = None,
) -> list[Ejemplar]:
    """Crea los ejemplares con código de inventario consecutivo BRCM-000001. No hace commit."""
    creados = []
    for _ in range(cantidad):
        ejemplar = Ejemplar(
            material_id=material_id,
            codigo_inventario=f"tmp-{uuid4().hex}",  # provisional; el definitivo usa el id
            origen=origen,
            donacion_id=donacion_id,
            ubicacion=ubicacion,
        )
        sesion.add(ejemplar)
        sesion.flush()  # asigna el id
        ejemplar.codigo_inventario = f"{PREFIJO_CODIGO}-{ejemplar.id:06d}"
        creados.append(ejemplar)
    sesion.flush()
    return creados


# ---------------------------------------------------------------- consultas de conteo

DISPONIBLES = func.coalesce(
    func.sum(case((Ejemplar.estado == EstadoEjemplar.disponible, 1), else_=0)), 0
)
NO_DESCARTADOS = func.coalesce(
    func.sum(case((Ejemplar.estado != EstadoEjemplar.descartado, 1), else_=0)), 0
)


def conteos(sesion: Session, ids_materiales: list[int]) -> dict[int, tuple[int, int]]:
    """{material_id: (ejemplares no descartados, disponibles)} en una sola consulta."""
    if not ids_materiales:
        return {}
    filas = sesion.execute(
        select(Ejemplar.material_id, NO_DESCARTADOS, DISPONIBLES)
        .where(Ejemplar.material_id.in_(ids_materiales))
        .group_by(Ejemplar.material_id)
    ).all()
    return {m: (t, d) for m, t, d in filas}


def material_a_dict(material: Material, conteo: tuple[int, int] | None) -> dict[str, Any]:
    total, disponibles = conteo or (0, 0)
    return {**material.model_dump(), "total_ejemplares": total, "disponibles": disponibles}


# ---------------------------------------------------------------- materiales


def listar_materiales(
    sesion: Session,
    paginacion: Paginacion,
    buscar: str | None = None,
    categoria: str | None = None,
    activo: bool | None = True,
) -> dict[str, Any]:
    consulta = select(Material).order_by(Material.titulo)
    if buscar:
        consulta = consulta.where(
            Material.texto_busqueda.contains(normalizar_busqueda(buscar), autoescape=True)
        )
    if categoria:
        consulta = consulta.where(Material.categoria == categoria)
    if activo is not None:
        consulta = consulta.where(Material.activo == activo)
    pagina = paginar(sesion, consulta, paginacion)
    cuentas = conteos(sesion, [m.id for m in pagina["datos"]])
    pagina["datos"] = [material_a_dict(m, cuentas.get(m.id)) for m in pagina["datos"]]
    return pagina


def obtener_material(sesion: Session, material_id: int) -> Material:
    material = sesion.get(Material, material_id)
    if material is None:
        raise ErrorNoEncontrado("El material no existe.")
    return material


def detalle_material(sesion: Session, material_id: int) -> dict[str, Any]:
    material = obtener_material(sesion, material_id)
    ejemplares = sesion.execute(
        select(Ejemplar)
        .where(Ejemplar.material_id == material_id)
        .order_by(Ejemplar.codigo_inventario)
    ).scalars()
    return {
        **material_a_dict(material, conteos(sesion, [material_id]).get(material_id)),
        "ejemplares_detalle": list(ejemplares),
    }


def crear_material(sesion: Session, datos: MaterialCrear) -> dict[str, Any]:
    material = Material(**datos.model_dump(exclude={"ejemplares", "ubicacion"}))
    sesion.add(material)
    sesion.flush()
    crear_ejemplares(sesion, material.id, datos.ejemplares, ubicacion=datos.ubicacion)
    sesion.commit()
    return detalle_material(sesion, material.id)


def actualizar_material(
    sesion: Session, material_id: int, datos: MaterialActualizar
) -> dict[str, Any]:
    aplicar_cambios(obtener_material(sesion, material_id), datos.model_dump(exclude_unset=True))
    sesion.commit()
    return detalle_material(sesion, material_id)


def eliminar_material(sesion: Session, material_id: int) -> None:
    """Retira el material del catálogo (lógico, RN-18). No se permite con ejemplares prestados."""
    material = obtener_material(sesion, material_id)
    prestados = sesion.execute(
        select(func.count()).where(
            Ejemplar.material_id == material_id, Ejemplar.estado == EstadoEjemplar.prestado
        )
    ).scalar_one()
    if prestados:
        raise ErrorNegocio(
            "Hay ejemplares de este material prestados.", codigo="ejemplares_prestados"
        )
    material.activo = False
    sesion.commit()


def agregar_ejemplares(
    sesion: Session, material_id: int, cantidad: int, ubicacion: str | None
) -> dict[str, Any]:
    obtener_material(sesion, material_id)
    crear_ejemplares(sesion, material_id, cantidad, ubicacion=ubicacion)
    sesion.commit()
    return detalle_material(sesion, material_id)


# ---------------------------------------------------------------- ejemplares


def obtener_ejemplar(sesion: Session, ejemplar_id: int) -> Ejemplar:
    ejemplar = sesion.get(Ejemplar, ejemplar_id)
    if ejemplar is None:
        raise ErrorNoEncontrado("El ejemplar no existe.")
    return ejemplar


def cambiar_estado(sesion: Session, ejemplar_id: int, datos: CambioEstado) -> Ejemplar:
    """disponible <-> en_reparacion. No aplica a prestados ni descartados."""
    ejemplar = obtener_ejemplar(sesion, ejemplar_id)
    if ejemplar.estado in (EstadoEjemplar.prestado, EstadoEjemplar.descartado):
        raise ErrorNegocio(
            f"No se puede cambiar el estado de un ejemplar {ejemplar.estado.value}.",
            codigo="estado_no_modificable",
        )
    ejemplar.estado = datos.estado
    sesion.commit()
    return ejemplar


def descartar(
    sesion: Session, usuario: Usuario, ejemplar_id: int, datos: DescarteCrear
) -> Ejemplar:
    """RN-13: con motivo; nunca un ejemplar prestado; el descarte es definitivo."""
    ejemplar = obtener_ejemplar(sesion, ejemplar_id)
    if ejemplar.estado == EstadoEjemplar.prestado:
        raise ErrorNegocio(
            "El ejemplar está prestado; debe devolverse antes de descartarlo.",
            codigo="ejemplar_prestado",
        )
    if ejemplar.estado == EstadoEjemplar.descartado:
        raise ErrorNegocio("El ejemplar ya fue descartado.", codigo="ya_descartado")
    ejemplar.estado = EstadoEjemplar.descartado
    sesion.add(Descarte(ejemplar_id=ejemplar.id, motivo=datos.motivo, autorizado_por=usuario.id))
    sesion.commit()
    return ejemplar


# ---------------------------------------------------------------- donaciones (RN-14)


def registrar_donacion(sesion: Session, datos: DonacionCrear) -> dict[str, Any]:
    """Donación + todos sus ejemplares, todo o nada (transacción exclusiva)."""
    with transaccion_exclusiva(sesion):
        donacion = Donacion(**datos.model_dump(exclude={"items"}))
        sesion.add(donacion)
        sesion.flush()
        total = 0
        for item in datos.items:
            if item.material_id is not None:
                material_id = obtener_material(sesion, item.material_id).id
            else:
                material = Material(**item.material.model_dump())
                sesion.add(material)
                sesion.flush()
                material_id = material.id
            crear_ejemplares(
                sesion,
                material_id,
                item.cantidad,
                origen=OrigenEjemplar.donacion,
                donacion_id=donacion.id,
                ubicacion=item.ubicacion,
            )
            total += item.cantidad
    return {**donacion.model_dump(), "ejemplares": total}


def listar_donaciones(sesion: Session, paginacion: Paginacion) -> dict[str, Any]:
    cantidad = (
        select(func.count(Ejemplar.id))
        .where(Ejemplar.donacion_id == Donacion.id)
        .correlate(Donacion)
        .scalar_subquery()
    )
    consulta = select(Donacion, cantidad).order_by(Donacion.fecha.desc(), Donacion.id.desc())
    return paginar(
        sesion, consulta, paginacion, lambda fila: {**fila[0].model_dump(), "ejemplares": fila[1]}
    )
