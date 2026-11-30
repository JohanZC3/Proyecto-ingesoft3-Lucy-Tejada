"""Catálogo público y servicio de referencia [CAR-14].

RN-16: el catálogo muestra solo materiales activos con al menos un ejemplar no
descartado, con su número de ejemplares disponibles. Nunca expone datos de lectores.
"""

from typing import Any

from sqlalchemy import select
from sqlmodel import Session

from app.comun import Paginacion, normalizar_busqueda, paginar
from app.errores import ErrorNoEncontrado
from app.modulos.biblioteca.catalogo.modelos import ConsultaReferencia
from app.modulos.biblioteca.inventario.modelos import Ejemplar, EstadoEjemplar, Material
from app.modulos.biblioteca.inventario.servicio import DISPONIBLES, NO_DESCARTADOS
from app.modulos.biblioteca.usuarios_biblioteca.modelos import LectorBiblioteca
from app.modulos.usuarios.modelos import Usuario

CAMPOS_PUBLICOS = (
    "id",
    "titulo",
    "autor",
    "isbn",
    "editorial",
    "anio",
    "clasificacion",
    "categoria",
    "tipo",
    "descripcion",
)


def _publico(material: Material, total: int, disponibles: int) -> dict[str, Any]:
    return {
        **material.model_dump(include=set(CAMPOS_PUBLICOS)),
        "ejemplares": total,
        "disponibles": disponibles,
    }


def buscar(
    sesion: Session,
    paginacion: Paginacion,
    *,
    q: str | None = None,
    titulo: str | None = None,
    autor: str | None = None,
    categoria: str | None = None,
    isbn: str | None = None,
    solo_disponibles: bool = False,
) -> dict[str, Any]:
    consulta = (
        select(Material, NO_DESCARTADOS.label("total"), DISPONIBLES.label("disponibles"))
        .join(Ejemplar, Ejemplar.material_id == Material.id)
        .where(Material.activo.is_(True))
        .group_by(Material.id)
        .having(NO_DESCARTADOS > 0)  # RN-16
        .order_by(Material.titulo)
    )
    if q:
        consulta = consulta.where(
            Material.texto_busqueda.contains(normalizar_busqueda(q), autoescape=True)
        )
    if titulo:
        consulta = consulta.where(
            Material.texto_busqueda.contains(normalizar_busqueda(titulo), autoescape=True)
        )
    if autor:
        consulta = consulta.where(
            Material.texto_busqueda.contains(normalizar_busqueda(autor), autoescape=True)
        )
    if categoria:
        consulta = consulta.where(Material.categoria == categoria)
    if isbn:
        consulta = consulta.where(Material.isbn == isbn.replace("-", "").strip())
    if solo_disponibles:
        consulta = consulta.having(DISPONIBLES > 0)
    return paginar(sesion, consulta, paginacion, lambda f: _publico(f[0], f[1], f[2]))


def detalle(sesion: Session, material_id: int) -> dict[str, Any]:
    material = sesion.get(Material, material_id)
    ejemplares = (
        list(
            sesion.execute(
                select(Ejemplar)
                .where(
                    Ejemplar.material_id == material_id,
                    Ejemplar.estado != EstadoEjemplar.descartado,
                )
                .order_by(Ejemplar.codigo_inventario)
            ).scalars()
        )
        if material
        else []
    )
    if material is None or not material.activo or not ejemplares:
        raise ErrorNoEncontrado("El material no está en el catálogo.")
    disponibles = sum(e.estado == EstadoEjemplar.disponible for e in ejemplares)
    return {
        **_publico(material, len(ejemplares), disponibles),
        # Solo datos del ejemplar: código, ubicación y si está disponible. Nada del lector.
        "ejemplares_detalle": [
            {
                "codigo_inventario": e.codigo_inventario,
                "ubicacion": e.ubicacion,
                "disponible": e.estado == EstadoEjemplar.disponible,
            }
            for e in ejemplares
        ],
    }


def categorias(sesion: Session) -> list[str]:
    return list(
        sesion.execute(
            select(Material.categoria)
            .where(Material.activo.is_(True))
            .distinct()
            .order_by(Material.categoria)
        ).scalars()
    )


# ---------------------------------------------------------------- servicio de referencia


def registrar_consulta(
    sesion: Session, usuario: Usuario, tema: str, respuesta: str | None, lector_id: int | None
) -> ConsultaReferencia:
    if lector_id is not None and sesion.get(LectorBiblioteca, lector_id) is None:
        raise ErrorNoEncontrado("El lector no existe.")
    consulta = ConsultaReferencia(
        bib_usuario_id=lector_id, tema=tema, respuesta=respuesta, atendido_por=usuario.id
    )
    sesion.add(consulta)
    sesion.commit()
    return consulta


def listar_consultas(
    sesion: Session, paginacion: Paginacion, buscar: str | None = None
) -> dict[str, Any]:
    consulta = select(ConsultaReferencia).order_by(ConsultaReferencia.fecha.desc())
    if buscar:
        consulta = consulta.where(ConsultaReferencia.tema.ilike(f"%{buscar.strip()}%"))
    return paginar(sesion, consulta, paginacion)
