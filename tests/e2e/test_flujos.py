"""E2E Release 1.0: (1) login con cambio de clave obligatorio [CAR-03, CAR-09];
(2) inscripción en línea y consulta del horario [CAR-02, CAR-04]."""

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

CLAVE_NUEVA = "MiClaveNueva2026"


def ingresar_y_cambiar_clave(page: Page, servidor: str, email: str, temporal: str) -> None:
    page.goto(f"{servidor}/login")
    page.get_by_label("Correo electrónico").fill(email)
    page.get_by_label("Clave", exact=True).fill(temporal)
    page.get_by_role("button", name="Ingresar").click()

    expect(page).to_have_url(f"{servidor}/cambiar-clave")
    expect(page.get_by_text("Está usando una clave temporal")).to_be_visible()
    page.get_by_label("Clave actual (temporal)").fill(temporal)
    page.get_by_label("Clave nueva", exact=True).fill(CLAVE_NUEVA)
    page.get_by_label("Confirmar clave nueva").fill(CLAVE_NUEVA)
    page.get_by_role("button", name="Guardar clave").click()
    expect(page).to_have_url(f"{servidor}/estudiante/inscripcion")


def test_login_con_cambio_de_clave(
    page: Page, servidor: str, estudiante_nuevo: tuple[str, str]
) -> None:
    email, temporal = estudiante_nuevo
    ingresar_y_cambiar_clave(page, servidor, email, temporal)

    # Cerrar sesión e ingresar con la clave nueva: ya no pide cambiarla
    page.get_by_role("button", name="Cerrar sesión").click()
    expect(page).to_have_url(re.compile(r"/login"))
    page.get_by_label("Correo electrónico").fill(email)
    page.get_by_label("Clave", exact=True).fill(CLAVE_NUEVA)
    page.get_by_role("button", name="Ingresar").click()
    expect(page).to_have_url(f"{servidor}/estudiante/inscripcion")


def test_clave_incorrecta_muestra_error(page: Page, servidor: str) -> None:
    page.goto(f"{servidor}/login")
    page.get_by_label("Correo electrónico").fill("admin@lucytejada.test")
    page.get_by_label("Clave", exact=True).fill("Incorrecta1")
    page.get_by_role("button", name="Ingresar").click()
    expect(page.get_by_role("alert")).to_contain_text("Correo o clave incorrectos")


def test_inscripcion_en_linea(page: Page, servidor: str, estudiante_nuevo: tuple[str, str]) -> None:
    email, temporal = estudiante_nuevo
    ingresar_y_cambiar_clave(page, servidor, email, temporal)
    expect(page.get_by_text("Aún no tiene matrículas")).to_be_visible()

    page.get_by_role("button", name="Inscribirme").first.click()
    expect(page.get_by_role("status")).to_contain_text("Inscripción realizada")
    mis_matriculas = page.locator("#mis-matriculas")
    expect(mis_matriculas.get_by_text("Activa")).to_be_visible()

    page.get_by_role("link", name="Mi horario").click()
    expect(page.locator("#horario .list-group-item").first).to_be_visible()
