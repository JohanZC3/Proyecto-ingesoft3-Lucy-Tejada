"""Auditoría automática de modificaciones [CAR-10, RN-10] y su consulta."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlmodel import Session

from app.modulos.auditoria.modelos import Auditoria
from app.modulos.usuarios.modelos import Rol
from tests.fabricas import crear_usuario, iniciar_sesion

API = "/api/v1"
ESTUDIANTE = {
    "email": "auditado@prueba.test",
    "tipo_documento": "CC",
    "numero_documento": "77777777",
    "nombres": "Ana",
    "apellidos": "Auditada",
    "fecha_nacimiento": "1990-01-01",
    "acepta_tratamiento_datos": True,
}


def registros(sesion: Session, entidad: str) -> list[Auditoria]:
    sesion.rollback()  # lee lo último confirmado por la app
    return list(
        sesion.execute(
            select(Auditoria).where(Auditoria.entidad == entidad).order_by(Auditoria.id)
        ).scalars()
    )


def test_crear_actualizar_y_eliminar_quedan_auditados(cliente: TestClient, sesion: Session) -> None:
    admin = crear_usuario(sesion, Rol.administrador)
    cab = iniciar_sesion(cliente, admin.email)
    creado = cliente.post(f"{API}/estudiantes", json=ESTUDIANTE, headers=cab).json()
    url = f"{API}/estudiantes/{creado['id']}"
    cliente.put(url, json={"barrio": "Cuba"}, headers=cab)
    cliente.delete(url, headers=cab)

    eventos = registros(sesion, "estudiantes")
    assert [e.accion for e in eventos] == ["crear", "actualizar", "eliminar"]
    assert all(e.usuario_id == admin.id and e.ip for e in eventos)  # quién y desde dónde
    assert eventos[0].datos_despues["numero_documento"] == "77777777"
    assert eventos[1].datos_antes == {"barrio": None}
    assert eventos[1].datos_despues == {"barrio": "Cuba"}
    assert eventos[2].datos_despues == {"activo": False}  # eliminación lógica (RN-18)


def test_la_auditoria_nunca_guarda_claves(cliente: TestClient, sesion: Session) -> None:
    admin = crear_usuario(sesion, Rol.administrador)
    cab = iniciar_sesion(cliente, admin.email)
    cliente.post(f"{API}/estudiantes", json=ESTUDIANTE, headers=cab)
    usuario = registros(sesion, "usuarios")[-1]
    assert usuario.datos_despues["password_hash"] == "***"
    # tampoco la clave temporal en claro aparece en ningún registro
    texto = str(
        [(r.datos_antes, r.datos_despues) for r in sesion.execute(select(Auditoria)).scalars()]
    )
    assert "$2b$" not in texto


def test_login_no_genera_ruido_de_actualizacion(cliente: TestClient, sesion: Session) -> None:
    """ultimo_login / intentos_fallidos no son 'modificaciones de información'."""
    usuario = crear_usuario(sesion, Rol.educador)
    iniciar_sesion(cliente, usuario.email)
    acciones = [r.accion for r in registros(sesion, "usuarios")]
    assert acciones == ["crear", "login"]


def test_consulta_con_filtros_y_paginacion(cliente: TestClient, sesion: Session) -> None:
    admin = crear_usuario(sesion, Rol.administrador, email="jefa@prueba.test")
    cab = iniciar_sesion(cliente, admin.email)
    cliente.post(f"{API}/estudiantes", json=ESTUDIANTE, headers=cab)

    def consultar(**params: object) -> dict:
        return cliente.get(f"{API}/auditoria", params=params, headers=cab).json()

    assert consultar(accion="login")["total"] == 1
    filtrado = consultar(entidad="estudiantes", usuario="jefa")
    assert filtrado["total"] == 1 and filtrado["datos"][0]["usuario"] == "jefa@prueba.test"
    hoy = date.today()
    assert consultar(desde=hoy.isoformat(), hasta=hoy.isoformat())["total"] >= 3
    assert consultar(desde=(hoy + timedelta(days=1)).isoformat())["total"] == 0
    assert len(consultar(limite=2)["datos"]) == 2
    assert "estudiantes" in cliente.get(f"{API}/auditoria/entidades", headers=cab).json()
