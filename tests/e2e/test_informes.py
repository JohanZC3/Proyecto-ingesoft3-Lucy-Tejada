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


def test_dashboard_actualiza_solo_con_pestana_visible(page: Page, servidor: str) -> None:
    page.add_init_script(
        """(() => {
          window.estadosCargaDashboard = [];
          new MutationObserver(() => {
            const carga = document.querySelector("#carga-inicial");
            if (carga && !window.estadosCargaDashboard.includes(carga.hidden)) {
              window.estadosCargaDashboard.push(carga.hidden);
            }
          }).observe(document, {
            subtree: true, childList: true, attributes: true, attributeFilter: ["hidden"]
          });
        })()"""
    )
    solicitudes: list[str] = []
    page.on(
        "request",
        lambda r: (
            solicitudes.append(r.url)
            if r.method == "GET" and "/api/v1/dashboards/" in r.url
            else None
        ),
    )
    ingresar_admin(page, servidor)
    expect(page.locator("#kpi-matricula")).to_have_text(re.compile(r"^\d"))
    expect(page.locator("#carga-inicial")).to_be_hidden()
    assert page.evaluate("() => window.estadosCargaDashboard") == [False, True]
    expect(page.locator("#estado-dashboard")).to_have_count(0)
    expect(page.locator("body")).not_to_contain_text("Se actualizan cada 5 segundos")

    iniciales = len(solicitudes)
    page.evaluate(
        """() => {
          window.mutacionesDashboard = [];
          window.actualizacionesGraficas = {};
          for (const canvas of document.querySelectorAll("canvas")) {
            const grafica = Chart.getChart(canvas);
            if (!grafica) continue;
            const actualizar = grafica.update.bind(grafica);
            grafica.update = (...argumentos) => {
              window.actualizacionesGraficas[canvas.id] =
                (window.actualizacionesGraficas[canvas.id] || 0) + 1;
              return actualizar(...argumentos);
            };
          }
          new MutationObserver((mutaciones) => window.mutacionesDashboard.push(...mutaciones))
            .observe(document.querySelector("main"), {
              subtree: true, childList: true, characterData: true, attributes: true
            });
        }"""
    )
    page.wait_for_timeout(5500)
    assert len(solicitudes) == iniciales + 6
    assert page.evaluate("() => window.mutacionesDashboard.length") == 0
    assert page.evaluate("() => Object.keys(window.actualizacionesGraficas).length") == 0

    page.evaluate(
        """() => {
          Object.defineProperty(document, "hidden", { configurable: true, get: () => true });
          document.dispatchEvent(new Event("visibilitychange"));
        }"""
    )
    ocultas = len(solicitudes)
    page.wait_for_timeout(5500)
    assert len(solicitudes) == ocultas

    page.evaluate(
        """() => {
          Object.defineProperty(document, "hidden", { configurable: true, get: () => false });
          document.dispatchEvent(new Event("visibilitychange"));
        }"""
    )
    page.wait_for_timeout(300)
    assert len(solicitudes) == ocultas + 6

    page.route("**/api/v1/dashboards/**", lambda ruta: ruta.abort())
    valor_previo = page.locator("#kpi-matricula").inner_text()
    page.evaluate(
        """() => window.dispatchEvent(
          new CustomEvent("lucy:dashboard-actualizado", { detail: { dominio: "academico" } })
        )"""
    )
    expect(page.locator("#mensaje-dashboard")).to_be_visible()
    expect(page.locator("#mensaje-dashboard")).not_to_be_empty()
    expect(page.locator("#kpi-matricula")).to_have_text(valor_previo)
    expect(page.locator("#carga-inicial")).to_be_hidden()
    page.unroute("**/api/v1/dashboards/**")
    with page.expect_response(lambda r: "/api/v1/dashboards/matricula" in r.url):
        page.evaluate(
            """() => window.dispatchEvent(
              new CustomEvent("lucy:dashboard-actualizado", { detail: { dominio: "academico" } })
            )"""
        )
    expect(page.locator("#mensaje-dashboard")).to_be_hidden()


def test_dashboard_solo_actualiza_la_grafica_que_cambio(page: Page, servidor: str) -> None:
    ingresar_admin(page, servidor)
    tabla = page.locator("#tabla-matricula tbody tr").first.locator("td").first
    valor_inicial = tabla.inner_text()
    asistencia_inicial = page.locator("#kpi-asistencia").inner_text()

    def cambiar_matricula(route) -> None:
        respuesta = route.fetch()
        datos = respuesta.json()
        datos["por_programa"][0]["valor"] += 1
        route.fulfill(response=respuesta, json=datos)

    page.route("**/api/v1/dashboards/matricula*", cambiar_matricula)
    page.evaluate(
        """() => {
          window.actualizacionesGraficas = {};
          for (const canvas of document.querySelectorAll("canvas")) {
            const grafica = Chart.getChart(canvas);
            if (!grafica) continue;
            const actualizar = grafica.update.bind(grafica);
            grafica.update = (...argumentos) => {
              window.actualizacionesGraficas[canvas.id] =
                (window.actualizacionesGraficas[canvas.id] || 0) + 1;
              return actualizar(...argumentos);
            };
          }
        }"""
    )
    with page.expect_response(lambda r: "/api/v1/dashboards/matricula" in r.url):
        page.evaluate(
            """() => window.dispatchEvent(
              new CustomEvent("lucy:dashboard-actualizado", { detail: { dominio: "academico" } })
            )"""
        )
    expect(tabla).not_to_have_text(valor_inicial)
    expect(page.locator("#kpi-asistencia")).to_have_text(asistencia_inicial)
    assert page.evaluate("() => window.actualizacionesGraficas") == {"g-matricula": 1}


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
