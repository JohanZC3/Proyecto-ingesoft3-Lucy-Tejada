"""Flujo académico por API [CAR-02, CAR-04, CAR-05, CAR-06] y pertenencia por rol."""

from datetime import date

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.modulos.usuarios.modelos import Rol
from tests.fabricas import (
    crear_educador,
    crear_estudiante,
    crear_grupo,
    crear_usuario,
    email_de,
    iniciar_sesion,
)

API = "/api/v1"


def test_admin_gestiona_programas_periodos_y_grupos(cliente: TestClient, sesion: Session) -> None:
    cab = iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)
    educador = crear_educador(sesion)
    programa = cliente.post(
        f"{API}/programas", json={"nombre": "Guitarra", "area": "musica"}, headers=cab
    ).json()
    assert (
        cliente.post(
            f"{API}/programas", json={"nombre": "guitarra", "area": "musica"}, headers=cab
        ).status_code
        == 409
    )
    periodo = cliente.post(
        f"{API}/periodos",
        json={"nombre": "2026-2", "fecha_inicio": "2026-07-01", "fecha_fin": "2026-12-15"},
        headers=cab,
    ).json()
    grupo = cliente.post(
        f"{API}/grupos",
        json={
            "programa_id": programa["id"],
            "periodo_id": periodo["id"],
            "educador_id": educador.id,
            "nombre": "Guitarra A",
            "salon": "Salón 2",
            "cupo_maximo": 15,
            "horarios": [{"dia_semana": 2, "hora_inicio": "14:00", "hora_fin": "16:00"}],
        },
        headers=cab,
    )
    assert grupo.status_code == 201, grupo.text
    g = grupo.json()
    assert g["programa"] == "Guitarra" and g["cupos_disponibles"] == 15
    assert g["educador"] == f"{educador.nombres} {educador.apellidos}"

    # horario que se cruza con el existente del mismo grupo
    cruce = {"dia_semana": 2, "hora_inicio": "15:00", "hora_fin": "17:00"}
    assert (
        cliente.post(f"{API}/grupos/{g['id']}/horarios", json=cruce, headers=cab).status_code == 400
    )
    # hora fin antes que inicio -> 422
    malo = {"dia_semana": 3, "hora_inicio": "15:00", "hora_fin": "14:00"}
    assert (
        cliente.post(f"{API}/grupos/{g['id']}/horarios", json=malo, headers=cab).status_code == 422
    )
    # S-11: PUT de período
    editado = cliente.put(f"{API}/periodos/{periodo['id']}", json={"activo": False}, headers=cab)
    assert editado.json()["activo"] is False


def test_flujo_completo_inscripcion_asistencia_evaluacion_y_progreso(
    cliente: TestClient, sesion: Session
) -> None:
    educador = crear_educador(sesion)
    otro_educador = crear_educador(sesion)
    estudiante = crear_estudiante(sesion)
    grupo = crear_grupo(sesion, educador=educador, cupo=5)

    # --- Estudiante: se inscribe (CAR-02) y consulta su matrícula/horario (CAR-04)
    cab_est = iniciar_sesion(cliente, email_de(sesion, estudiante))
    abiertos = cliente.get(
        f"{API}/grupos?estado=abierto&solo_periodos_activos=true", headers=cab_est
    )
    assert [g["id"] for g in abiertos.json()["datos"]] == [grupo.id]
    matricula = cliente.post(f"{API}/matriculas", json={"grupo_id": grupo.id}, headers=cab_est)
    assert matricula.status_code == 201
    matricula_id = matricula.json()["id"]
    repetida = cliente.post(f"{API}/matriculas", json={"grupo_id": grupo.id}, headers=cab_est)
    assert repetida.json()["error"]["codigo"] == "matricula_duplicada"

    mias = cliente.get(f"{API}/matriculas/me", headers=cab_est).json()
    assert mias[0]["grupo"]["salon"] == "Salón 1"
    assert mias[0]["grupo"]["educador"] is not None
    horario = cliente.get(f"{API}/estudiantes/me/horario", headers=cab_est).json()
    assert horario[0]["dia_semana"] == 1 and horario[0]["hora_inicio"] == "08:00:00"

    # --- Educador: ve su grupo, crea sesión y toma asistencia (CAR-05)
    cab_edu = iniciar_sesion(cliente, email_de(sesion, educador))
    mis_grupos = cliente.get(f"{API}/educadores/me/grupos", headers=cab_edu).json()
    assert [g["id"] for g in mis_grupos] == [grupo.id]
    inscritos = cliente.get(f"{API}/grupos/{grupo.id}/estudiantes", headers=cab_edu).json()
    assert inscritos[0]["matricula_id"] == matricula_id

    clase = cliente.post(
        f"{API}/grupos/{grupo.id}/sesiones",
        json={"fecha": date.today().isoformat(), "tema": "Calentamiento"},
        headers=cab_edu,
    )
    assert clase.status_code == 201
    sesion_id = clase.json()["id"]
    url_asistencia = f"{API}/sesiones/{sesion_id}/asistencias"
    registro = {"registros": [{"matricula_id": matricula_id, "estado": "ausente"}]}
    assert cliente.put(url_asistencia, json=registro, headers=cab_edu).status_code == 200
    # corrección
    registro["registros"][0]["estado"] = "presente"
    corregido = cliente.put(url_asistencia, json=registro, headers=cab_edu).json()
    assert corregido["registros"][0]["estado"] == "presente"
    historial = cliente.get(f"{API}/grupos/{grupo.id}/asistencias", headers=cab_edu).json()
    assert len(historial) == 1 and len(historial[0]["registros"]) == 1

    # --- Educador evalúa (CAR-06)
    url_eval = f"{API}/matriculas/{matricula_id}/evaluaciones"
    evaluacion = {"corte": "Corte 1", "nivel_desempeno": "logrado", "comentario": "Buen avance"}
    assert cliente.post(url_eval, json=evaluacion, headers=cab_edu).status_code == 201
    assert cliente.post(url_eval, json=evaluacion, headers=cab_edu).status_code == 409
    evaluacion["nivel_desempeno"] = "destacado"
    assert (
        cliente.put(url_eval, json=evaluacion, headers=cab_edu).json()["nivel_desempeno"]
        == "destacado"
    )

    # --- Otro educador NO puede tocar este grupo (RN-06, RN-07)
    cab_otro = iniciar_sesion(cliente, email_de(sesion, otro_educador))
    assert cliente.put(url_asistencia, json=registro, headers=cab_otro).status_code == 403
    assert cliente.get(f"{API}/grupos/{grupo.id}/asistencias", headers=cab_otro).status_code == 403
    assert (
        cliente.post(
            url_eval, json={**evaluacion, "corte": "Corte 2"}, headers=cab_otro
        ).status_code
        == 403
    )

    # --- Estudiante consulta su progreso (CAR-04)
    progreso = cliente.get(f"{API}/estudiantes/me/progreso", headers=cab_est).json()
    assert progreso[0]["asistencia"]["porcentaje_asistencia"] == 100.0
    assert progreso[0]["evaluaciones"][0]["nivel_desempeno"] == "destacado"
    assert cliente.get(url_eval, headers=cab_est).status_code == 200

    # --- Otro estudiante no ve evaluaciones ajenas ni se puede retirar por él
    intruso = iniciar_sesion(cliente, email_de(sesion, crear_estudiante(sesion)))
    assert cliente.get(url_eval, headers=intruso).status_code == 403
    retiro_ajeno = cliente.patch(
        f"{API}/matriculas/{matricula_id}/retiro", json={"motivo": "x"}, headers=intruso
    )
    assert retiro_ajeno.status_code == 403
    # el estudiante sí puede crear asistencias? no
    assert cliente.put(url_asistencia, json=registro, headers=cab_est).status_code == 403

    # --- Retiro propio con motivo
    retiro = cliente.patch(
        f"{API}/matriculas/{matricula_id}/retiro", json={"motivo": "Viaje"}, headers=cab_est
    )
    assert retiro.json()["estado"] == "retirada"


def test_estudiante_no_puede_inscribir_a_otro(cliente: TestClient, sesion: Session) -> None:
    estudiante, otro = crear_estudiante(sesion), crear_estudiante(sesion)
    grupo = crear_grupo(sesion)
    cab = iniciar_sesion(cliente, email_de(sesion, estudiante))
    respuesta = cliente.post(
        f"{API}/matriculas", json={"grupo_id": grupo.id, "estudiante_id": otro.id}, headers=cab
    )
    assert respuesta.status_code == 403


def test_admin_inscribe_a_un_estudiante(cliente: TestClient, sesion: Session) -> None:
    cab = iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)
    estudiante, grupo = crear_estudiante(sesion), crear_grupo(sesion, cupo=1)
    ok = cliente.post(
        f"{API}/matriculas",
        json={"grupo_id": grupo.id, "estudiante_id": estudiante.id},
        headers=cab,
    )
    assert ok.status_code == 201
    lleno = cliente.post(
        f"{API}/matriculas",
        json={"grupo_id": grupo.id, "estudiante_id": crear_estudiante(sesion).id},
        headers=cab,
    )
    assert lleno.status_code == 409 and lleno.json()["error"]["codigo"] == "sin_cupo"


def test_educador_no_accede_a_administracion(cliente: TestClient, sesion: Session) -> None:
    cab = iniciar_sesion(cliente, email_de(sesion, crear_educador(sesion)))
    assert cliente.get(f"{API}/estudiantes", headers=cab).status_code == 403
    assert cliente.get(f"{API}/periodos", headers=cab).status_code == 403
    assert cliente.get(f"{API}/usuarios", headers=cab).status_code == 403
    assert cliente.post(f"{API}/matriculas", json={"grupo_id": 1}, headers=cab).status_code == 403
