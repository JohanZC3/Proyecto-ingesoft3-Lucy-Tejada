"""Lectores de la biblioteca y atenciones en la sala Conectando Sentidos [CAR-13].

RN-11: documento único; categoría calculada por la fecha de nacimiento.
Ley 1581: consentimiento registrado; menores con datos del acudiente.
"""

from typing import Any

from sqlalchemy import func, or_, select
from sqlmodel import Session

from app.comun import Paginacion, aplicar_cambios, edad_en, paginar
from app.config import config
from app.errores import ErrorConflicto, ErrorNoEncontrado, ErrorValidacion
from app.modulos.biblioteca.comun import EDAD_ADULTO, categoria_por_edad
from app.modulos.biblioteca.prestamos.modelos import EstadoPrestamo, Prestamo
from app.modulos.biblioteca.usuarios_biblioteca.esquemas import (
    AtencionCrear,
    LectorActualizar,
    LectorCrear,
)
from app.modulos.biblioteca.usuarios_biblioteca.modelos import (
    AtencionSala,
    CategoriaLector,
    LectorBiblioteca,
)
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.usuarios.modelos import Consentimiento, Usuario


def _documento_unico(sesion: Session, numero: str, excluir_id: int | None = None) -> None:
    consulta = select(LectorBiblioteca.id).where(LectorBiblioteca.numero_documento == numero)
    if excluir_id is not None:
        consulta = consulta.where(LectorBiblioteca.id != excluir_id)
    if sesion.execute(consulta).first():
        raise ErrorConflicto(
            "Ya existe un lector con ese número de documento.", codigo="documento_duplicado"
        )


def _validar(sesion: Session, lector: LectorBiblioteca | LectorCrear) -> None:
    if edad_en(lector.fecha_nacimiento) < EDAD_ADULTO and not (
        lector.nombre_acudiente and lector.telefono_acudiente
    ):
        raise ErrorValidacion(
            "Para menores de edad se requieren el nombre y el teléfono del acudiente.",
            codigo="acudiente_requerido",
        )
    if lector.estudiante_id is not None and sesion.get(Estudiante, lector.estudiante_id) is None:
        raise ErrorValidacion("El estudiante vinculado no existe.")


def a_dict(sesion: Session, lector: LectorBiblioteca) -> dict[str, Any]:
    activos = sesion.execute(
        select(func.count()).where(
            Prestamo.bib_usuario_id == lector.id, Prestamo.estado == EstadoPrestamo.activo
        )
    ).scalar_one()
    return {**lector.model_dump(), "prestamos_activos": activos}


def crear(sesion: Session, datos: LectorCrear) -> dict[str, Any]:
    if not datos.acepta_tratamiento_datos:
        raise ErrorValidacion(
            "Se requiere la autorización de tratamiento de datos personales.",
            codigo="consentimiento_requerido",
        )
    _documento_unico(sesion, datos.numero_documento)
    _validar(sesion, datos)
    lector = LectorBiblioteca(
        **datos.model_dump(exclude={"acepta_tratamiento_datos"}),
        categoria=categoria_por_edad(datos.fecha_nacimiento),
    )
    sesion.add(lector)
    sesion.flush()
    sesion.add(
        Consentimiento(
            tipo_titular="lector",
            titular_id=lector.id,
            version_politica=config.version_politica_datos,
            aceptado=True,
            otorgado_por_acudiente=edad_en(datos.fecha_nacimiento) < EDAD_ADULTO,
        )
    )
    sesion.commit()
    return a_dict(sesion, lector)


def listar(
    sesion: Session,
    paginacion: Paginacion,
    buscar: str | None = None,
    categoria: CategoriaLector | None = None,
    atencion_especial: bool | None = None,
    activo: bool | None = None,
) -> dict[str, Any]:
    consulta = select(LectorBiblioteca).order_by(
        LectorBiblioteca.apellidos, LectorBiblioteca.nombres
    )
    if buscar:
        patron = f"%{buscar.strip()}%"
        consulta = consulta.where(
            or_(
                LectorBiblioteca.nombres.ilike(patron),
                LectorBiblioteca.apellidos.ilike(patron),
                LectorBiblioteca.numero_documento.ilike(patron),
            )
        )
    if categoria:
        consulta = consulta.where(LectorBiblioteca.categoria == categoria)
    if atencion_especial is not None:
        consulta = consulta.where(LectorBiblioteca.requiere_atencion_especial == atencion_especial)
    if activo is not None:
        consulta = consulta.where(LectorBiblioteca.activo == activo)
    pagina = paginar(sesion, consulta, paginacion)
    pagina["datos"] = [a_dict(sesion, lector) for lector in pagina["datos"]]
    return pagina


def obtener_modelo(sesion: Session, lector_id: int) -> LectorBiblioteca:
    lector = sesion.get(LectorBiblioteca, lector_id)
    if lector is None:
        raise ErrorNoEncontrado("El lector no existe.")
    return lector


def actualizar(sesion: Session, lector_id: int, datos: LectorActualizar) -> dict[str, Any]:
    lector = obtener_modelo(sesion, lector_id)
    cambios = datos.model_dump(exclude_unset=True)
    if "numero_documento" in cambios:
        _documento_unico(sesion, cambios["numero_documento"], excluir_id=lector_id)
    aplicar_cambios(lector, cambios)
    lector.categoria = categoria_por_edad(lector.fecha_nacimiento)  # RN-11
    _validar(sesion, lector)
    sesion.commit()
    return a_dict(sesion, lector)


def eliminar(sesion: Session, lector_id: int) -> None:
    """Eliminación lógica (RN-18). No se permite con préstamos activos."""
    lector = obtener_modelo(sesion, lector_id)
    if a_dict(sesion, lector)["prestamos_activos"]:
        raise ErrorValidacion("El lector tiene préstamos sin devolver.", codigo="prestamos_activos")
    lector.activo = False
    sesion.commit()


# ---------------------------------------------------------------- sala Conectando Sentidos


def registrar_atencion(
    sesion: Session, usuario: Usuario, lector_id: int, datos: AtencionCrear
) -> AtencionSala:
    lector = obtener_modelo(sesion, lector_id)
    if not lector.activo:
        raise ErrorValidacion("El lector está inactivo.")
    atencion = AtencionSala(bib_usuario_id=lector_id, atendido_por=usuario.id, **datos.model_dump())
    sesion.add(atencion)
    sesion.commit()
    return atencion


def atenciones(sesion: Session, lector_id: int) -> list[AtencionSala]:
    obtener_modelo(sesion, lector_id)
    return list(
        sesion.execute(
            select(AtencionSala)
            .where(AtencionSala.bib_usuario_id == lector_id)
            .order_by(AtencionSala.fecha.desc())
        ).scalars()
    )
