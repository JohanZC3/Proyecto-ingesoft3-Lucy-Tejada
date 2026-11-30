"""E2E Release 2.0: dashboard interactivo [CAR-08] y exportación de reportes [CAR-07]."""

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def ingresar_admin(page: Page, servidor: str) -> None:
    page.goto(f"{servidor}/login")
    page.get_by_label("Correo electrónico").fill("admin@lucytejada.test")
    page.get_by_label("Clave", exact=True).fill("Admin2026")
    page.get_by_role("button", name="Ingresar").click()
    expect(page).to_have_url(f"{servidor}/admin/dashboard")


def test_dashboard_muestra_indicadores_y_responde_a_filtros(page: Page, servidor: str) -> None:
    errores: list[str] = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    ingresar_admin(page, servidor)

    kpi = page.locator("#kpi-matricula")
    expect(kpi).to_have_text(re.compile(r"^\d"))
    en_periodo_activo = kpi.inner_text()
    for grafica in (
        "matricula",
        "ocupacion",
        "asistencia",
        "desercion",
        "geografico",
        "evaluaciones",
    ):
        expect(page.locator(f"#g-{grafica}")).to_be_visible()
        expect(page.locator(f"#g-{grafica}")).to_have_attribute("aria-label", re.compile(r"\w"))

    # Filtro: todos los períodos -> incluye matrículas finalizadas de 2026-1
    page.get_by_label("Período", exact=True).select_option("")
    expect(kpi).not_to_have_text(en_periodo_activo)

    # Alternativa accesible: tabla de datos de cada gráfica
    page.locator("details:has(#tabla-matricula) summary").click()
    expect(page.locator("#tabla-matricula table")).to_be_visible()
    assert not errores


def test_menu_movil_y_exportacion_de_reporte(page: Page, servidor: str) -> None:
    page.set_viewport_size({"width": 390, "height": 800})
    ingresar_admin(page, servidor)
    page.get_by_role("button", name="Abrir menú de navegación").click()
    page.get_by_role("button", name="Informes").click()
    page.get_by_role("link", name="Reportes").click()
    expect(page).to_have_url(f"{servidor}/admin/reportes")
    expect(page.locator("#cuerpo tr").first).to_be_visible()

    with page.expect_download() as descarga:
        page.get_by_role("link", name="PDF").click()
    assert descarga.value.suggested_filename.endswith(".pdf")
