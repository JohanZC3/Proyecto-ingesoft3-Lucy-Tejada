"""Autenticación [CAR-03, CAR-09] y auditoría de login [CAR-10]."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlmodel import Session

from app.modulos.auditoria.modelos import Auditoria
from app.modulos.usuarios.modelos import Rol
from tests.fabricas import CLAVE, crear_usuario, iniciar_sesion

LOGIN = "/api/v1/auth/login"


def test_login_correcto_pone_cookies_httponly(cliente: TestClient, sesion: Session) -> None:
    usuario = crear_usuario(sesion, Rol.administrador)
    respuesta = cliente.post(LOGIN, json={"email": usuario.email, "clave": CLAVE})
    assert respuesta.status_code == 200
    assert respuesta.json()["usuario"]["rol"] == "administrador"
    cookies = respuesta.headers.get_list("set-cookie")
    assert any(
        c.startswith("acceso=") and "HttpOnly" in c and "SameSite=strict" in c for c in cookies
    )
    assert any(c.startswith("refresco=") and "Path=/api/v1/auth" in c for c in cookies)
    # la cookie basta para acceder
    assert cliente.get("/api/v1/auth/me").json()["email"] == usuario.email


def test_login_incorrecto_y_auditoria(cliente: TestClient, sesion: Session) -> None:
    usuario = crear_usuario(sesion, Rol.estudiante)
    malo = cliente.post(LOGIN, json={"email": usuario.email, "clave": "Equivocada1"})
    assert malo.status_code == 401
    assert malo.json()["error"]["codigo"] == "credenciales_invalidas"
    inexistente = cliente.post(LOGIN, json={"email": "nadie@prueba.test", "clave": "X"})
    assert inexistente.status_code == 401
    # mismo mensaje: no revela si el correo existe
    assert malo.json()["error"]["mensaje"] == inexistente.json()["error"]["mensaje"]
    iniciar_sesion(cliente, usuario.email)

    acciones = (
        sesion.execute(
            select(Auditoria.accion)
            .where(Auditoria.accion.in_(["login", "login_fallido"]))
            .order_by(Auditoria.id)
        )
        .scalars()
        .all()
    )
    assert acciones == ["login_fallido", "login_fallido", "login"]


def test_bloqueo_tras_cinco_intentos(cliente: TestClient, sesion: Session) -> None:
    """RN-09: tras 5 fallos la cuenta se bloquea aunque luego se use la clave correcta."""
    usuario = crear_usuario(sesion, Rol.estudiante)
    for _ in range(5):
        cliente.post(LOGIN, json={"email": usuario.email, "clave": "Equivocada1"})
    respuesta = cliente.post(LOGIN, json={"email": usuario.email, "clave": CLAVE})
    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "cuenta_bloqueada"


def test_sin_sesion_responde_401(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/programas")
    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["codigo"] == "no_autenticado"


def test_token_invalido_responde_401(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/programas", headers={"Authorization": "Bearer basura"})
    assert respuesta.status_code == 401


def test_primer_ingreso_exige_cambio_de_clave(cliente: TestClient, sesion: Session) -> None:
    """RN-03: con clave temporal solo se permite cambiar la clave (y logout)."""
    usuario = crear_usuario(sesion, Rol.estudiante, clave="Temporal123", debe_cambiar=True)
    cabeceras = iniciar_sesion(cliente, usuario.email, "Temporal123")

    bloqueado = cliente.get("/api/v1/programas", headers=cabeceras)
    assert bloqueado.status_code == 403
    assert bloqueado.json()["error"]["codigo"] == "debe_cambiar_clave"

    def cambiar(actual: str, nueva: str) -> int:
        return cliente.post(
            "/api/v1/auth/cambiar-clave",
            json={"clave_actual": actual, "clave_nueva": nueva},
            headers=cabeceras,
        ).status_code

    assert cambiar("Incorrecta1", "NuevaClave1") == 400  # clave actual errada
    assert cambiar("Temporal123", "sinmayuscula1") == 400  # política
    assert cambiar("Temporal123", "Temporal123") == 400  # igual a la temporal
    assert cambiar("Temporal123", "NuevaClave1") == 204

    assert cliente.get("/api/v1/programas", headers=cabeceras).status_code == 200
    iniciar_sesion(cliente, usuario.email, "NuevaClave1")


def test_refresh_rota_y_logout_revoca(cliente: TestClient, sesion: Session) -> None:
    usuario = crear_usuario(sesion, Rol.educador)
    cliente.post(LOGIN, json={"email": usuario.email, "clave": CLAVE})
    refresh_original = cliente.cookies.get("refresco")

    renovado = cliente.post("/api/v1/auth/refresh")
    assert renovado.status_code == 200
    assert cliente.cookies.get("refresco") != refresh_original

    # el refresh token anterior quedó revocado (rotación)
    cliente.cookies.clear()
    cliente.cookies.set("refresco", refresh_original, path="/api/v1/auth")
    assert cliente.post("/api/v1/auth/refresh").status_code == 401
    cliente.cookies.clear()

    cliente.post(LOGIN, json={"email": usuario.email, "clave": CLAVE})
    refresh = cliente.cookies.get("refresco")
    assert cliente.post("/api/v1/auth/logout").status_code == 204
    cliente.cookies.set("refresco", refresh, path="/api/v1/auth")
    assert cliente.post("/api/v1/auth/refresh").status_code == 401


def test_restablecer_clave_por_administrador(cliente: TestClient, sesion: Session) -> None:
    admin = crear_usuario(sesion, Rol.administrador)
    estudiante = crear_usuario(sesion, Rol.estudiante)
    cabeceras = iniciar_sesion(cliente, admin.email)
    respuesta = cliente.post(
        f"/api/v1/usuarios/{estudiante.id}/restablecer-clave", headers=cabeceras
    )
    assert respuesta.status_code == 200
    temporal = respuesta.json()["clave_temporal"]
    nuevo = cliente.post(LOGIN, json={"email": estudiante.email, "clave": temporal}).json()
    assert nuevo["usuario"]["debe_cambiar_clave"] is True


def test_crear_cuenta_de_personal(cliente: TestClient, sesion: Session) -> None:
    admin = crear_usuario(sesion, Rol.administrador)
    cabeceras = iniciar_sesion(cliente, admin.email)
    datos = {"email": "Auxiliar@Prueba.test", "rol": "bibliotecario"}
    creado = cliente.post("/api/v1/usuarios", json=datos, headers=cabeceras)
    assert creado.status_code == 201
    assert creado.json()["email"] == "auxiliar@prueba.test"  # se normaliza
    duplicado = cliente.post("/api/v1/usuarios", json=datos, headers=cabeceras)
    assert duplicado.status_code == 409
    # no se pueden crear estudiantes por esta vía
    otro = {"email": "e@prueba.test", "rol": "estudiante"}
    assert cliente.post("/api/v1/usuarios", json=otro, headers=cabeceras).status_code == 422


def test_csrf_origen_extranio_rechazado(cliente: TestClient, sesion: Session) -> None:
    usuario = crear_usuario(sesion, Rol.administrador)
    datos = {"email": usuario.email, "clave": CLAVE}
    ajeno = cliente.post(LOGIN, json=datos, headers={"Origin": "https://sitio-malicioso.test"})
    assert ajeno.status_code == 403
    propio = cliente.post(LOGIN, json=datos, headers={"Origin": "http://testserver"})
    assert propio.status_code == 200
