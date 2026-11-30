"""Estudiantes y educadores [CAR-01, CAR-03] con permisos por rol."""

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlmodel import Session

from app.modulos.usuarios.modelos import Consentimiento, Rol
from tests.fabricas import crear_estudiante, crear_usuario, email_de, iniciar_sesion


def datos_estudiante(**cambios: object) -> dict:
    datos = {
        "email": "laura@prueba.test",
        "tipo_documento": "CC",
        "numero_documento": "1088000111",
        "nombres": "Laura",
        "apellidos": "Ospina",
        "fecha_nacimiento": "1999-03-02",
        "telefono": "3001234567",
        "barrio": "Cuba",
        "comuna": "Cuba",
        "municipio": "Pereira",
        "acepta_tratamiento_datos": True,
    }
    return {**datos, **cambios}


def admin(cliente: TestClient, sesion: Session) -> dict[str, str]:
    return iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)


def test_crear_estudiante_genera_clave_temporal_y_consentimiento(
    cliente: TestClient, sesion: Session
) -> None:
    respuesta = cliente.post(
        "/api/v1/estudiantes", json=datos_estudiante(), headers=admin(cliente, sesion)
    )
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert len(cuerpo["clave_temporal"]) >= 10
    assert cuerpo["email"] == "laura@prueba.test"
    consentimiento = sesion.execute(select(Consentimiento)).scalar_one()
    assert consentimiento.titular_id == cuerpo["id"] and consentimiento.aceptado

    # Con la clave temporal entra, pero debe cambiarla (CAR-03)
    login = cliente.post(
        "/api/v1/auth/login",
        json={"email": "laura@prueba.test", "clave": cuerpo["clave_temporal"]},
    )
    assert login.json()["usuario"]["debe_cambiar_clave"] is True


def test_validaciones_de_creacion(cliente: TestClient, sesion: Session) -> None:
    cabeceras = admin(cliente, sesion)
    url = "/api/v1/estudiantes"
    assert cliente.post(url, json=datos_estudiante(), headers=cabeceras).status_code == 201
    # RN-01: documento único
    duplicado = cliente.post(
        url, json=datos_estudiante(email="otra@prueba.test"), headers=cabeceras
    )
    assert duplicado.status_code == 409
    assert duplicado.json()["error"]["codigo"] == "documento_duplicado"
    # correo único
    otro_doc = datos_estudiante(numero_documento="999999")
    assert cliente.post(url, json=otro_doc, headers=cabeceras).status_code == 409
    # sin consentimiento
    sin = datos_estudiante(
        email="c@prueba.test", numero_documento="111111", acepta_tratamiento_datos=False
    )
    assert (
        cliente.post(url, json=sin, headers=cabeceras).json()["error"]["codigo"]
        == "consentimiento_requerido"
    )
    # menor de edad sin acudiente
    menor = datos_estudiante(
        email="m@prueba.test",
        numero_documento="222222",
        tipo_documento="TI",
        fecha_nacimiento=date(date.today().year - 10, 1, 1).isoformat(),
    )
    assert (
        cliente.post(url, json=menor, headers=cabeceras).json()["error"]["codigo"]
        == "acudiente_requerido"
    )
    # datos inválidos -> 422 con detalle por campo
    invalido = cliente.post(url, json=datos_estudiante(email="no-es-correo"), headers=cabeceras)
    assert invalido.status_code == 422
    assert invalido.json()["error"]["detalles"][0]["campo"].endswith("email")


def test_listar_buscar_actualizar_y_desactivar(cliente: TestClient, sesion: Session) -> None:
    cabeceras = admin(cliente, sesion)
    creado = cliente.post("/api/v1/estudiantes", json=datos_estudiante(), headers=cabeceras).json()
    lista = cliente.get("/api/v1/estudiantes?buscar=ospina&limite=5", headers=cabeceras).json()
    assert lista["total"] == 1 and lista["limite"] == 5 and lista["pagina"] == 1

    url = f"/api/v1/estudiantes/{creado['id']}"
    actualizado = cliente.put(url, json={"barrio": "Boston"}, headers=cabeceras)
    assert actualizado.json()["barrio"] == "Boston"

    assert cliente.delete(url, headers=cabeceras).status_code == 204
    assert cliente.get(url, headers=cabeceras).json()["activo"] is False
    # el usuario desactivado ya no puede ingresar
    login = cliente.post(
        "/api/v1/auth/login", json={"email": creado["email"], "clave": creado["clave_temporal"]}
    )
    assert login.status_code == 401


def test_estudiante_no_accede_a_administracion(cliente: TestClient, sesion: Session) -> None:
    estudiante = crear_estudiante(sesion)
    cabeceras = iniciar_sesion(cliente, email_de(sesion, estudiante))
    assert cliente.get("/api/v1/estudiantes", headers=cabeceras).status_code == 403
    assert cliente.get(f"/api/v1/estudiantes/{estudiante.id}", headers=cabeceras).status_code == 403
    assert cliente.post("/api/v1/programas", json={}, headers=cabeceras).status_code in (403, 422)
    assert cliente.get("/api/v1/educadores", headers=cabeceras).status_code == 403


def test_estudiante_edita_solo_su_contacto(cliente: TestClient, sesion: Session) -> None:
    """RN-01: teléfono, dirección y barrio; los demás campos se ignoran."""
    estudiante = crear_estudiante(sesion)
    cabeceras = iniciar_sesion(cliente, email_de(sesion, estudiante))
    respuesta = cliente.put(
        "/api/v1/estudiantes/me",
        json={"telefono": "3109998877", "nombres": "Hackeado", "numero_documento": "1"},
        headers=cabeceras,
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["telefono"] == "3109998877"
    assert respuesta.json()["nombres"] == estudiante.nombres
    assert respuesta.json()["numero_documento"] == estudiante.numero_documento


def test_crear_educador(cliente: TestClient, sesion: Session) -> None:
    cabeceras = admin(cliente, sesion)
    datos = {
        "email": "profe@prueba.test",
        "numero_documento": "42000111",
        "nombres": "Ana",
        "apellidos": "Mejía",
        "especialidad": "Teatro",
    }
    respuesta = cliente.post("/api/v1/educadores", json=datos, headers=cabeceras)
    assert respuesta.status_code == 201
    assert respuesta.json()["clave_temporal"]
    assert cliente.get("/api/v1/educadores", headers=cabeceras).json()["total"] == 1


def test_no_se_puede_vaciar_un_campo_obligatorio(cliente: TestClient, sesion: Session) -> None:
    cabeceras = admin(cliente, sesion)
    estudiante = crear_estudiante(sesion)
    respuesta = cliente.put(
        f"/api/v1/estudiantes/{estudiante.id}", json={"nombres": None}, headers=cabeceras
    )
    assert respuesta.status_code == 400
    assert respuesta.json()["error"]["codigo"] == "campo_obligatorio"
