"""Servicio de inscripción [CAR-02]: RN-04 (cupo, estado, período, duplicado),
RN-05 (cruce de horario) y concurrencia."""

import threading

import pytest
from sqlmodel import Session

from app.base_datos import motor
from app.errores import ErrorConflicto, ErrorNegocio
from app.modulos.matriculas import servicio
from app.modulos.matriculas.modelos import EstadoMatricula
from app.modulos.programas.modelos import EstadoGrupo
from app.modulos.programas.servicio import contar_activas
from app.modulos.usuarios.modelos import Usuario
from tests.fabricas import crear_estudiante, crear_grupo, crear_periodo


def test_inscripcion_exitosa(sesion: Session) -> None:
    estudiante = crear_estudiante(sesion)
    grupo = crear_grupo(sesion)
    matricula = servicio.inscribir(sesion, estudiante.id, grupo.id)
    assert matricula.estado == EstadoMatricula.activa
    assert contar_activas(sesion, grupo.id) == 1


def test_sin_cupo_rechaza(sesion: Session) -> None:
    grupo = crear_grupo(sesion, cupo=1)
    servicio.inscribir(sesion, crear_estudiante(sesion).id, grupo.id)
    with pytest.raises(ErrorNegocio) as error:
        servicio.inscribir(sesion, crear_estudiante(sesion).id, grupo.id)
    assert error.value.codigo == "sin_cupo"


def test_retiro_libera_cupo(sesion: Session) -> None:
    grupo = crear_grupo(sesion, cupo=1)
    primero = crear_estudiante(sesion)
    matricula = servicio.inscribir(sesion, primero.id, grupo.id)
    admin = Usuario(id=0, email="x@x.co", rol="administrador", password_hash="")
    servicio.retirar(sesion, admin, matricula.id, "Motivo")
    servicio.inscribir(sesion, crear_estudiante(sesion).id, grupo.id)
    assert contar_activas(sesion, grupo.id) == 1


@pytest.mark.parametrize("estado", [EstadoGrupo.cerrado, EstadoGrupo.finalizado])
def test_grupo_no_abierto_rechaza(sesion: Session, estado: EstadoGrupo) -> None:
    grupo = crear_grupo(sesion, estado=estado)
    with pytest.raises(ErrorNegocio) as error:
        servicio.inscribir(sesion, crear_estudiante(sesion).id, grupo.id)
    assert error.value.codigo == "grupo_cerrado"


def test_periodo_inactivo_rechaza(sesion: Session) -> None:
    grupo = crear_grupo(sesion, periodo=crear_periodo(sesion, activo=False))
    with pytest.raises(ErrorNegocio) as error:
        servicio.inscribir(sesion, crear_estudiante(sesion).id, grupo.id)
    assert error.value.codigo == "periodo_inactivo"


def test_matricula_duplicada_rechaza(sesion: Session) -> None:
    estudiante = crear_estudiante(sesion)
    grupo = crear_grupo(sesion)
    servicio.inscribir(sesion, estudiante.id, grupo.id)
    with pytest.raises(ErrorConflicto):
        servicio.inscribir(sesion, estudiante.id, grupo.id)


def test_horario_solapado_rechaza(sesion: Session) -> None:
    """RN-05: mismo período, lunes 08-10 vs lunes 09-11."""
    periodo = crear_periodo(sesion)
    estudiante = crear_estudiante(sesion)
    g1 = crear_grupo(sesion, periodo=periodo, horarios=[(1, "08:00", "10:00")])
    g2 = crear_grupo(sesion, periodo=periodo, horarios=[(1, "09:00", "11:00")])
    servicio.inscribir(sesion, estudiante.id, g1.id)
    with pytest.raises(ErrorNegocio) as error:
        servicio.inscribir(sesion, estudiante.id, g2.id)
    assert error.value.codigo == "horario_solapado"


def test_horario_contiguo_o_de_otro_periodo_se_permite(sesion: Session) -> None:
    periodo = crear_periodo(sesion)
    estudiante = crear_estudiante(sesion)
    g1 = crear_grupo(sesion, periodo=periodo, horarios=[(1, "08:00", "10:00")])
    g2 = crear_grupo(sesion, periodo=periodo, horarios=[(1, "10:00", "12:00")])
    g3 = crear_grupo(sesion, horarios=[(1, "08:00", "10:00")])  # otro período
    for grupo in (g1, g2, g3):
        servicio.inscribir(sesion, estudiante.id, grupo.id)


def test_inscripciones_concurrentes_no_superan_el_cupo(sesion: Session) -> None:
    """Sección 10: N inscripciones simultáneas a un grupo con 1 cupo -> solo una tiene éxito."""
    grupo = crear_grupo(sesion, cupo=1)
    estudiantes = [crear_estudiante(sesion).id for _ in range(8)]
    exitos: list[int] = []
    rechazos: list[str] = []
    barrera = threading.Barrier(len(estudiantes))

    def inscribir(estudiante_id: int) -> None:
        with Session(motor) as propia:
            barrera.wait()
            try:
                servicio.inscribir(propia, estudiante_id, grupo.id)
                exitos.append(estudiante_id)
            except ErrorNegocio as exc:
                rechazos.append(exc.codigo)

    hilos = [threading.Thread(target=inscribir, args=(e,)) for e in estudiantes]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    assert len(exitos) == 1
    assert rechazos == ["sin_cupo"] * (len(estudiantes) - 1)
    assert contar_activas(sesion, grupo.id) == 1
