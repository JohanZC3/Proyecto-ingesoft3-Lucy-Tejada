"""Estudiantes [CAR-01, CAR-03].

RN-01: documento único; el estudiante solo edita teléfono, dirección y barrio.
RN-02: al crear el estudiante se crea su usuario con clave temporal.
Ley 1581: se registra el consentimiento; menores requieren datos del acudiente.
"""

from typing import Any

from sqlalchemy import Row, or_, select
from sqlmodel import Session

from app.comun import Paginacion, aplicar_cambios, edad_en, paginar
from app.config import config
from app.errores import ErrorConflicto, ErrorNoEncontrado, ErrorValidacion
from app.modulos.estudiantes.esquemas import (
    EstudianteActualizar,
    EstudianteActualizarPropio,
    EstudianteCrear,
)
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.usuarios import servicio as usuarios
from app.modulos.usuarios.modelos import Consentimiento, Rol, Usuario

EDAD_MAYORIA = 18


def a_dict(estudiante: Estudiante, email: str) -> dict[str, Any]:
    return {**estudiante.model_dump(), "email": email}


def _fila_a_dict(fila: Row) -> dict[str, Any]:
    return a_dict(fila[0], fila[1])


def _verificar_documento_unico(sesion: Session, numero: str, excluir_id: int | None = None) -> None:
    consulta = select(Estudiante.id).where(Estudiante.numero_documento == numero)
    if excluir_id is not None:
        consulta = consulta.where(Estudiante.id != excluir_id)
    if sesion.execute(consulta).first():
        raise ErrorConflicto(
            "Ya existe un estudiante con ese número de documento.", codigo="documento_duplicado"
        )


def _verificar_acudiente(datos: Estudiante | EstudianteCrear) -> None:
    if edad_en(datos.fecha_nacimiento) < EDAD_MAYORIA and not (
        datos.nombre_acudiente and datos.telefono_acudiente
    ):
        raise ErrorValidacion(
            "Para menores de edad se requieren el nombre y el teléfono del acudiente.",
            codigo="acudiente_requerido",
        )


def validar_creacion(sesion: Session, datos: EstudianteCrear) -> None:
    """Reglas previas a crear: consentimiento (Ley 1581), documento único (RN-01), acudiente."""
    if not datos.acepta_tratamiento_datos:
        raise ErrorValidacion(
            "Se requiere la autorización de tratamiento de datos personales.",
            codigo="consentimiento_requerido",
        )
    _verificar_documento_unico(sesion, datos.numero_documento)
    _verificar_acudiente(datos)


def crear(
    sesion: Session,
    datos: EstudianteCrear,
    clave_y_hash: tuple[str, str] | None = None,
    confirmar: bool = True,
) -> dict[str, Any]:
    """Registra al estudiante. `confirmar=False` deja el commit a quien llama
    (la importación masiva confirma todo junto)."""
    clave_y_hash = clave_y_hash or usuarios.generar_clave_cifrada()  # bcrypt antes de la BD
    validar_creacion(sesion, datos)

    usuario, clave = usuarios.crear_usuario(sesion, datos.email, Rol.estudiante, clave_y_hash)
    estudiante = Estudiante(
        usuario_id=usuario.id,
        **datos.model_dump(exclude={"email", "acepta_tratamiento_datos"}),
    )
    sesion.add(estudiante)
    sesion.flush()
    sesion.add(
        Consentimiento(
            tipo_titular="estudiante",
            titular_id=estudiante.id,
            version_politica=config.version_politica_datos,
            aceptado=True,
            otorgado_por_acudiente=edad_en(datos.fecha_nacimiento) < EDAD_MAYORIA,
        )
    )
    if confirmar:
        sesion.commit()
    return {**a_dict(estudiante, usuario.email), "clave_temporal": clave}


def listar(
    sesion: Session,
    paginacion: Paginacion,
    buscar: str | None = None,
    activo: bool | None = True,
) -> dict[str, Any]:
    consulta = (
        select(Estudiante, Usuario.email)
        .join(Usuario, Usuario.id == Estudiante.usuario_id)
        .order_by(Estudiante.apellidos, Estudiante.nombres)
    )
    if activo is not None:
        consulta = consulta.where(Estudiante.activo == activo)
    if buscar:
        patron = f"%{buscar.strip()}%"
        consulta = consulta.where(
            or_(
                Estudiante.nombres.ilike(patron),
                Estudiante.apellidos.ilike(patron),
                Estudiante.numero_documento.ilike(patron),
                Usuario.email.ilike(patron),
            )
        )
    return paginar(sesion, consulta, paginacion, _fila_a_dict)


def obtener_modelo(sesion: Session, estudiante_id: int) -> Estudiante:
    estudiante = sesion.get(Estudiante, estudiante_id)
    if estudiante is None:
        raise ErrorNoEncontrado("El estudiante no existe.")
    return estudiante


def obtener(sesion: Session, estudiante_id: int) -> dict[str, Any]:
    estudiante = obtener_modelo(sesion, estudiante_id)
    return a_dict(estudiante, sesion.get(Usuario, estudiante.usuario_id).email)


def de_usuario(sesion: Session, usuario: Usuario) -> Estudiante:
    """Perfil de estudiante del usuario en sesión."""
    estudiante = sesion.execute(
        select(Estudiante).where(Estudiante.usuario_id == usuario.id)
    ).scalar_one_or_none()
    if estudiante is None:
        raise ErrorNoEncontrado("El usuario no tiene perfil de estudiante.")
    return estudiante


def actualizar(sesion: Session, estudiante_id: int, datos: EstudianteActualizar) -> dict[str, Any]:
    estudiante = obtener_modelo(sesion, estudiante_id)
    cambios = datos.model_dump(exclude_unset=True)
    if "numero_documento" in cambios:
        _verificar_documento_unico(sesion, cambios["numero_documento"], excluir_id=estudiante_id)
    aplicar_cambios(estudiante, cambios)
    _verificar_acudiente(estudiante)
    sesion.commit()
    return obtener(sesion, estudiante_id)


def actualizar_propio(
    sesion: Session, usuario: Usuario, datos: EstudianteActualizarPropio
) -> dict[str, Any]:
    estudiante = de_usuario(sesion, usuario)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(estudiante, campo, valor)
    sesion.commit()
    return a_dict(estudiante, usuario.email)


def eliminar(sesion: Session, estudiante_id: int) -> None:
    """Eliminación lógica (RN-18): se conserva el historial académico."""
    estudiante = obtener_modelo(sesion, estudiante_id)
    estudiante.activo = False
    usuarios.desactivar(sesion, estudiante.usuario_id)
    sesion.commit()
