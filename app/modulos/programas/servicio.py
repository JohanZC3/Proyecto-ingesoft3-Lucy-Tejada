"""Programas, períodos, grupos y horarios (insumo de CAR-02 y CAR-04)."""

from typing import Any

from sqlalchemy import func, select
from sqlmodel import Session

from app.comun import Paginacion, aplicar_cambios, paginar
from app.errores import ErrorConflicto, ErrorNoAutorizado, ErrorNoEncontrado, ErrorValidacion
from app.modulos.educadores import servicio as educadores
from app.modulos.educadores.modelos import Educador
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.matriculas.reglas import se_solapan
from app.modulos.programas.esquemas import (
    GrupoActualizar,
    GrupoCrear,
    HorarioCrear,
    PeriodoActualizar,
    PeriodoCrear,
    ProgramaActualizar,
    ProgramaCrear,
)
from app.modulos.programas.modelos import (
    Area,
    EstadoGrupo,
    Grupo,
    HorarioGrupo,
    Periodo,
    Programa,
)
from app.modulos.usuarios.modelos import Rol, Usuario


def _obtener(sesion: Session, modelo: type, id_: int, nombre: str) -> Any:
    objeto = sesion.get(modelo, id_)
    if objeto is None:
        raise ErrorNoEncontrado(f"{nombre} no existe.")
    return objeto


def _nombre_unico(sesion: Session, modelo: type, nombre: str, excluir_id: int | None) -> None:
    consulta = select(modelo.id).where(func.lower(modelo.nombre) == nombre.lower())
    if excluir_id is not None:
        consulta = consulta.where(modelo.id != excluir_id)
    if sesion.execute(consulta).first():
        raise ErrorConflicto(f"Ya existe un registro con el nombre '{nombre}'.")


# ---------------------------------------------------------------- programas
def listar_programas(
    sesion: Session, paginacion: Paginacion, activo: bool | None = True, area: Area | None = None
) -> dict:
    consulta = select(Programa).order_by(Programa.nombre)
    if activo is not None:
        consulta = consulta.where(Programa.activo == activo)
    if area:
        consulta = consulta.where(Programa.area == area)
    return paginar(sesion, consulta, paginacion)


def obtener_programa(sesion: Session, programa_id: int) -> Programa:
    return _obtener(sesion, Programa, programa_id, "El programa")


def crear_programa(sesion: Session, datos: ProgramaCrear) -> Programa:
    _nombre_unico(sesion, Programa, datos.nombre, None)
    programa = Programa(**datos.model_dump())
    sesion.add(programa)
    sesion.commit()
    return programa


def actualizar_programa(sesion: Session, programa_id: int, datos: ProgramaActualizar) -> Programa:
    programa = obtener_programa(sesion, programa_id)
    cambios = datos.model_dump(exclude_unset=True)
    if "nombre" in cambios:
        _nombre_unico(sesion, Programa, cambios["nombre"], programa_id)
    aplicar_cambios(programa, cambios)
    sesion.commit()
    return programa


def eliminar_programa(sesion: Session, programa_id: int) -> None:
    obtener_programa(sesion, programa_id).activo = False  # RN-18
    sesion.commit()


# ---------------------------------------------------------------- periodos
def listar_periodos(sesion: Session, paginacion: Paginacion, activo: bool | None = None) -> dict:
    consulta = select(Periodo).order_by(Periodo.fecha_inicio.desc())
    if activo is not None:
        consulta = consulta.where(Periodo.activo == activo)
    return paginar(sesion, consulta, paginacion)


def crear_periodo(sesion: Session, datos: PeriodoCrear) -> Periodo:
    _nombre_unico(sesion, Periodo, datos.nombre, None)
    periodo = Periodo(**datos.model_dump())
    sesion.add(periodo)
    sesion.commit()
    return periodo


def actualizar_periodo(sesion: Session, periodo_id: int, datos: PeriodoActualizar) -> Periodo:
    periodo = _obtener(sesion, Periodo, periodo_id, "El período")
    cambios = datos.model_dump(exclude_unset=True)
    if "nombre" in cambios:
        _nombre_unico(sesion, Periodo, cambios["nombre"], periodo_id)
    aplicar_cambios(periodo, cambios)
    if periodo.fecha_fin <= periodo.fecha_inicio:
        raise ErrorValidacion("La fecha de fin debe ser posterior a la de inicio.")
    sesion.commit()
    return periodo


def eliminar_periodo(sesion: Session, periodo_id: int) -> None:
    _obtener(sesion, Periodo, periodo_id, "El período").activo = False  # RN-18
    sesion.commit()


# ---------------------------------------------------------------- grupos
def _nombre_educador(educador: Educador | None) -> str | None:
    return f"{educador.nombres} {educador.apellidos}" if educador else None


def describir_grupos(sesion: Session, grupos: list[Grupo]) -> list[dict[str, Any]]:
    """Arma la vista completa de varios grupos con pocas consultas (no una por grupo)."""
    if not grupos:
        return []
    ids = [g.id for g in grupos]
    programas = {
        p.id: p
        for p in sesion.execute(
            select(Programa).where(Programa.id.in_({g.programa_id for g in grupos}))
        ).scalars()
    }
    periodos = {
        p.id: p
        for p in sesion.execute(
            select(Periodo).where(Periodo.id.in_({g.periodo_id for g in grupos}))
        ).scalars()
    }
    ids_educadores = {g.educador_id for g in grupos if g.educador_id}
    educadores = {
        e.id: e
        for e in sesion.execute(select(Educador).where(Educador.id.in_(ids_educadores))).scalars()
    }
    horarios: dict[int, list[HorarioGrupo]] = {i: [] for i in ids}
    for h in sesion.execute(
        select(HorarioGrupo)
        .where(HorarioGrupo.grupo_id.in_(ids))
        .order_by(HorarioGrupo.dia_semana, HorarioGrupo.hora_inicio)
    ).scalars():
        horarios[h.grupo_id].append(h)
    inscritos = dict(
        sesion.execute(
            select(Matricula.grupo_id, func.count())
            .where(Matricula.grupo_id.in_(ids), Matricula.estado == EstadoMatricula.activa)
            .group_by(Matricula.grupo_id)
        ).all()
    )

    resultado = []
    for g in grupos:
        programa, periodo = programas[g.programa_id], periodos[g.periodo_id]
        n = inscritos.get(g.id, 0)
        resultado.append(
            {
                "id": g.id,
                "nombre": g.nombre,
                "salon": g.salon,
                "cupo_maximo": g.cupo_maximo,
                "inscritos": n,
                "cupos_disponibles": max(g.cupo_maximo - n, 0),
                "estado": g.estado,
                "activo": g.activo,
                "programa_id": g.programa_id,
                "programa": programa.nombre,
                "area": programa.area,
                "periodo_id": g.periodo_id,
                "periodo": periodo.nombre,
                "periodo_activo": periodo.activo,
                "educador_id": g.educador_id,
                "educador": _nombre_educador(educadores.get(g.educador_id)),
                "horarios": horarios[g.id],
            }
        )
    return resultado


def listar_grupos(
    sesion: Session,
    paginacion: Paginacion,
    *,
    periodo_id: int | None = None,
    programa_id: int | None = None,
    educador_id: int | None = None,
    estado: EstadoGrupo | None = None,
    solo_periodos_activos: bool = False,
) -> dict:
    consulta = select(Grupo).where(Grupo.activo.is_(True)).order_by(Grupo.nombre)
    if periodo_id:
        consulta = consulta.where(Grupo.periodo_id == periodo_id)
    if programa_id:
        consulta = consulta.where(Grupo.programa_id == programa_id)
    if educador_id:
        consulta = consulta.where(Grupo.educador_id == educador_id)
    if estado:
        consulta = consulta.where(Grupo.estado == estado)
    if solo_periodos_activos:
        consulta = consulta.join(Periodo, Periodo.id == Grupo.periodo_id).where(
            Periodo.activo.is_(True)
        )
    pagina = paginar(sesion, consulta, paginacion)
    pagina["datos"] = describir_grupos(sesion, pagina["datos"])
    return pagina


def obtener_grupo_modelo(sesion: Session, grupo_id: int) -> Grupo:
    grupo = sesion.get(Grupo, grupo_id)
    if grupo is None or not grupo.activo:
        raise ErrorNoEncontrado("El grupo no existe.")
    return grupo


def obtener_grupo(sesion: Session, grupo_id: int) -> dict[str, Any]:
    return describir_grupos(sesion, [obtener_grupo_modelo(sesion, grupo_id)])[0]


def _validar_referencias(
    sesion: Session, programa_id: int, periodo_id: int, educador_id: int | None
) -> None:
    _obtener(sesion, Programa, programa_id, "El programa")
    _obtener(sesion, Periodo, periodo_id, "El período")
    if educador_id is not None:
        educador = _obtener(sesion, Educador, educador_id, "El educador")
        if not educador.activo:
            raise ErrorValidacion("El educador está inactivo.")


def crear_grupo(sesion: Session, datos: GrupoCrear) -> dict[str, Any]:
    _validar_referencias(sesion, datos.programa_id, datos.periodo_id, datos.educador_id)
    validar_horarios_internos(datos.horarios)
    grupo = Grupo(**datos.model_dump(exclude={"horarios"}))
    sesion.add(grupo)
    sesion.flush()
    for h in datos.horarios:
        sesion.add(HorarioGrupo(grupo_id=grupo.id, **h.model_dump()))
    sesion.commit()
    return obtener_grupo(sesion, grupo.id)


def actualizar_grupo(sesion: Session, grupo_id: int, datos: GrupoActualizar) -> dict[str, Any]:
    grupo = obtener_grupo_modelo(sesion, grupo_id)
    cambios = datos.model_dump(exclude_unset=True)
    aplicar_cambios(grupo, cambios)
    _validar_referencias(sesion, grupo.programa_id, grupo.periodo_id, grupo.educador_id)
    if "cupo_maximo" in cambios:
        inscritos = contar_activas(sesion, grupo_id)
        if grupo.cupo_maximo < inscritos:
            raise ErrorValidacion(
                f"El cupo no puede ser menor que los {inscritos} estudiantes inscritos."
            )
    sesion.commit()
    return obtener_grupo(sesion, grupo_id)


def eliminar_grupo(sesion: Session, grupo_id: int) -> None:
    grupo = obtener_grupo_modelo(sesion, grupo_id)
    grupo.activo = False  # RN-18
    grupo.estado = EstadoGrupo.cerrado
    sesion.commit()


def verificar_docente_del_grupo(sesion: Session, usuario: Usuario, grupo: Grupo) -> None:
    """Sección 11 / RN-06: solo el educador asignado (o el administrador) gestiona el grupo."""
    if usuario.rol == Rol.administrador:
        return
    educador = educadores.de_usuario(sesion, usuario) if usuario.rol == Rol.educador else None
    if educador is None or grupo.educador_id != educador.id:
        raise ErrorNoAutorizado("Solo el educador asignado puede gestionar este grupo.")


def grupos_del_educador(sesion: Session, usuario: Usuario) -> list[dict[str, Any]]:
    """Grupos activos asignados al educador en sesión (CAR-05)."""
    educador = educadores.de_usuario(sesion, usuario)
    if educador is None:
        raise ErrorNoEncontrado("El usuario no tiene perfil de educador.")
    grupos = sesion.execute(
        select(Grupo)
        .join(Periodo, Periodo.id == Grupo.periodo_id)
        .where(Grupo.educador_id == educador.id, Grupo.activo.is_(True))
        .order_by(Periodo.fecha_inicio.desc(), Grupo.nombre)
    ).scalars()
    return describir_grupos(sesion, list(grupos))


def contar_activas(sesion: Session, grupo_id: int) -> int:
    return sesion.execute(
        select(func.count())
        .select_from(Matricula)
        .where(Matricula.grupo_id == grupo_id, Matricula.estado == EstadoMatricula.activa)
    ).scalar_one()


# ---------------------------------------------------------------- horarios
def validar_horarios_internos(horarios: list[HorarioCrear]) -> None:
    """Los horarios de un mismo grupo no pueden solaparse entre sí."""
    for i, a in enumerate(horarios):
        for b in horarios[i + 1 :]:
            if se_solapan(a, b):
                raise ErrorValidacion("Los horarios del grupo se solapan entre sí.")


def _horarios_grupo(sesion: Session, grupo_id: int) -> list[HorarioGrupo]:
    return list(
        sesion.execute(select(HorarioGrupo).where(HorarioGrupo.grupo_id == grupo_id)).scalars()
    )


def agregar_horario(sesion: Session, grupo_id: int, datos: HorarioCrear) -> dict[str, Any]:
    obtener_grupo_modelo(sesion, grupo_id)
    validar_horarios_internos([*_horarios_grupo(sesion, grupo_id), datos])
    sesion.add(HorarioGrupo(grupo_id=grupo_id, **datos.model_dump()))
    sesion.commit()
    return obtener_grupo(sesion, grupo_id)


def _obtener_horario(sesion: Session, grupo_id: int, horario_id: int) -> HorarioGrupo:
    horario = sesion.get(HorarioGrupo, horario_id)
    if horario is None or horario.grupo_id != grupo_id:
        raise ErrorNoEncontrado("El horario no existe en este grupo.")
    return horario


def actualizar_horario(
    sesion: Session, grupo_id: int, horario_id: int, datos: HorarioCrear
) -> dict[str, Any]:
    horario = _obtener_horario(sesion, grupo_id, horario_id)
    otros = [h for h in _horarios_grupo(sesion, grupo_id) if h.id != horario_id]
    validar_horarios_internos([*otros, datos])
    for campo, valor in datos.model_dump().items():
        setattr(horario, campo, valor)
    sesion.commit()
    return obtener_grupo(sesion, grupo_id)


def eliminar_horario(sesion: Session, grupo_id: int, horario_id: int) -> dict[str, Any]:
    """Los horarios son parte de la configuración del grupo: se borran físicamente."""
    sesion.delete(_obtener_horario(sesion, grupo_id, horario_id))
    sesion.commit()
    return obtener_grupo(sesion, grupo_id)
