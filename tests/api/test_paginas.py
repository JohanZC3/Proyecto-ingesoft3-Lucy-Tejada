"""Protección de las páginas HTML (sección 3.3): login, cambio de clave y rol [CAR-09, CAR-03]."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.modulos.usuarios.modelos import Rol
from tests.fabricas import CLAVE, crear_usuario

PAGINAS_BIBLIOTECA = [
    "/biblioteca/prestamos",
    "/biblioteca/lectores",
    "/biblioteca/inventario",
    "/biblioteca/actividades",
    "/biblioteca/referencia",
    "/biblioteca/encuestas",
    "/biblioteca/informes",
]

PAGINAS_POR_ROL = {
    Rol.bibliotecario: PAGINAS_BIBLIOTECA,
    Rol.administrador: [
        "/admin/estudiantes",
        "/admin/educadores",
        "/admin/programas",
        "/admin/grupos",
        "/admin/usuarios",
        "/admin/dashboard",
        "/admin/reportes",
        "/admin/auditoria",
        "/admin/integracion",
    ],
    Rol.educador: ["/educador/grupos", "/educador/grupos/1"],
    Rol.estudiante: [
        "/estudiante/inscripcion",
        "/estudiante/horario",
        "/estudiante/progreso",
        "/estudiante/datos",
    ],
}


def ingresar(cliente: TestClient, email: str, clave: str = CLAVE) -> None:
    """Login real: deja la cookie HttpOnly en el cliente, como en el navegador."""
    assert (
        cliente.post("/api/v1/auth/login", json={"email": email, "clave": clave}).status_code == 200
    )


def test_sin_sesion_redirige_a_login(cliente: TestClient) -> None:
    respuesta = cliente.get("/admin/estudiantes", follow_redirects=False)
    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/login?siguiente=%2Fadmin%2Festudiantes"


@pytest.mark.parametrize("rol", list(PAGINAS_POR_ROL))
def test_cada_rol_ve_sus_paginas(cliente: TestClient, sesion: Session, rol: Rol) -> None:
    ingresar(cliente, crear_usuario(sesion, rol).email)
    for ruta in PAGINAS_POR_ROL[rol]:
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 200, ruta
        assert "Cerrar sesión" in respuesta.text


def test_estudiante_no_ve_paginas_de_administracion(cliente: TestClient, sesion: Session) -> None:
    ingresar(cliente, crear_usuario(sesion, Rol.estudiante).email)
    for ruta in PAGINAS_POR_ROL[Rol.administrador] + PAGINAS_POR_ROL[Rol.educador]:
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 403, ruta
        assert "Error 403" in respuesta.text


def test_clave_temporal_redirige_a_cambiar_clave(cliente: TestClient, sesion: Session) -> None:
    usuario = crear_usuario(sesion, Rol.estudiante, clave="Temporal123", debe_cambiar=True)
    ingresar(cliente, usuario.email, "Temporal123")
    respuesta = cliente.get("/estudiante/horario", follow_redirects=False)
    assert respuesta.headers["location"] == "/cambiar-clave"
    assert cliente.get("/cambiar-clave").status_code == 200


@pytest.mark.parametrize(
    ("rol", "destino"),
    [
        (Rol.administrador, "/admin/dashboard"),
        (Rol.educador, "/educador/grupos"),
        (Rol.estudiante, "/estudiante/inscripcion"),
        (Rol.bibliotecario, "/biblioteca/prestamos"),
    ],
)
def test_panel_lleva_a_la_pagina_del_rol(
    cliente: TestClient, sesion: Session, rol: Rol, destino: str
) -> None:
    ingresar(cliente, crear_usuario(sesion, rol).email)
    assert cliente.get("/panel", follow_redirects=False).headers["location"] == destino


def test_login_y_publicas_sin_sesion(cliente: TestClient) -> None:
    for ruta in (
        "/",
        "/login",
        "/estado",
        "/biblioteca/catalogo",
        "/biblioteca/encuestas/1/responder",
    ):
        assert cliente.get(ruta).status_code == 200, ruta
    # las de gestión de la biblioteca sí exigen sesión
    assert cliente.get("/biblioteca/prestamos", follow_redirects=False).status_code == 303
    assert cliente.get("/biblioteca/inexistente", follow_redirects=False).status_code == 303


def test_roles_academicos_no_ven_la_biblioteca(cliente: TestClient, sesion: Session) -> None:
    for rol in (Rol.estudiante, Rol.educador):
        cliente.cookies.clear()
        ingresar(cliente, crear_usuario(sesion, rol).email)
        for ruta in PAGINAS_BIBLIOTECA:
            assert cliente.get(ruta).status_code == 403, (rol, ruta)


def test_administrador_ve_la_biblioteca(cliente: TestClient, sesion: Session) -> None:
    ingresar(cliente, crear_usuario(sesion, Rol.administrador).email)
    for ruta in PAGINAS_BIBLIOTECA:
        assert cliente.get(ruta).status_code == 200, ruta
