"""E2E Release 3.0: catálogo público [CAR-14] y ciclo préstamo -> devolución [CAR-15]."""

import re

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def test_catalogo_publico_sin_login(page: Page, servidor: str) -> None:
    page.goto(f"{servidor}/")
    page.get_by_role("link", name="Catálogo de la biblioteca").click()
    expect(page).to_have_url(f"{servidor}/biblioteca/catalogo")

    page.get_by_label("Título, autor o ISBN").fill("García Márquez")
    page.get_by_role("button", name="Buscar").click()
    expect(page.locator("#resumen")).to_have_text(re.compile(r"^[1-9]\d* resultado"))
    expect(page.locator("#resultados")).to_contain_text("Cien años de soledad")

    page.get_by_role("button", name="Cien años de soledad").click()
    dialogo = page.get_by_role("dialog")
    expect(dialogo).to_be_visible()
    expect(dialogo).to_contain_text("BRCM-")
    expect(dialogo).not_to_contain_text("Lector")  # RN-16: sin datos de lectores
    dialogo.get_by_role("button", name="Cerrar").click()


def test_prestamo_y_devolucion(page: Page, servidor: str) -> None:
    page.goto(f"{servidor}/login")
    page.get_by_label("Correo electrónico").fill("bibliotecario@lucytejada.test")
    page.get_by_label("Clave", exact=True).fill("Biblioteca2026")
    page.get_by_role("button", name="Ingresar").click()
    expect(page).to_have_url(f"{servidor}/biblioteca/prestamos")

    # Un ejemplar disponible del catálogo (por la API pública, como lo vería el bibliotecario)
    material = page.request.get(
        f"{servidor}/api/v1/biblioteca/catalogo?solo_disponibles=true&limite=1"
    ).json()["datos"][0]
    detalle = page.request.get(f"{servidor}/api/v1/biblioteca/catalogo/{material['id']}").json()
    codigo = next(e["codigo_inventario"] for e in detalle["ejemplares_detalle"] if e["disponible"])

    # Lector: el primero de la lista (documento de la semilla)
    lector = page.request.get(
        f"{servidor}/api/v1/biblioteca/usuarios?activo=true&limite=50"
    ).json()["datos"]
    documento = next(lec["numero_documento"] for lec in lector if lec["prestamos_activos"] == 0)

    formulario = page.locator("#form-prestar")
    formulario.get_by_label("Lector").fill(documento)
    formulario.get_by_role("button", name="Buscar").click()
    expect(formulario.locator("[id^=sel-lector-elegido]")).to_contain_text("Seleccionado")
    formulario.get_by_label("Código de inventario del ejemplar").fill(codigo)
    formulario.get_by_role("button", name="Registrar préstamo").click()
    expect(page.get_by_role("status")).to_contain_text("Préstamo registrado")

    # El mismo ejemplar ya no se puede prestar (RN-12)
    formulario.get_by_label("Lector").fill(documento)
    formulario.get_by_role("button", name="Buscar").click()
    formulario.get_by_label("Código de inventario del ejemplar").fill(codigo)
    formulario.get_by_role("button", name="Registrar préstamo").click()
    expect(page.get_by_role("alert")).to_contain_text("no está disponible")

    # Devolución rápida por código
    devolucion = page.locator("#form-devolver")
    devolucion.get_by_label("Código de inventario").fill(codigo)
    devolucion.get_by_role("button", name="Registrar devolución").click()
    expect(page.get_by_role("status")).to_contain_text("Devolución registrada")
    disponible = page.request.get(f"{servidor}/api/v1/biblioteca/catalogo/{material['id']}").json()
    assert any(
        e["codigo_inventario"] == codigo and e["disponible"]
        for e in disponible["ejemplares_detalle"]
    )


def test_indicadores_biblioteca_consultan_periodicamente(page: Page, servidor: str) -> None:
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
            if r.method == "GET" and "/api/v1/biblioteca/dashboard" in r.url
            else None
        ),
    )
    page.goto(f"{servidor}/login")
    page.get_by_label("Correo electrónico").fill("bibliotecario@lucytejada.test")
    page.get_by_label("Clave", exact=True).fill("Biblioteca2026")
    page.get_by_role("button", name="Ingresar").click()
    expect(page).to_have_url(f"{servidor}/biblioteca/prestamos")
    page.goto(f"{servidor}/biblioteca/informes")
    expect(page.locator("#kpi-activos")).not_to_have_text("—")
    expect(page.locator("#carga-inicial")).to_be_hidden()
    assert page.evaluate("() => window.estadosCargaDashboard") == [False, True]
    expect(page.locator("#estado-dashboard")).to_have_count(0)
    expect(page.locator("body")).not_to_contain_text("Indicadores actualizados cada 5 segundos")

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
          const observador = new MutationObserver((mutaciones) =>
            window.mutacionesDashboard.push(...mutaciones)
          );
          for (const selector of ["#kpi-activos", "#kpi-vencidos", "#kpi-disponibles",
                                  "#kpi-ejemplares", "#kpi-lectores", "#kpi-atenciones",
                                  "#c-mes", "#c-categoria", "#c-actividades", "#c-atenciones",
                                  "#tabla-mes", "#tabla-categoria", "#tabla-actividades",
                                  "#tabla-atenciones"]) {
            observador.observe(document.querySelector(selector), {
              subtree: true, childList: true, characterData: true, attributes: true
            });
          }
        }"""
    )
    page.wait_for_timeout(5500)
    assert len(solicitudes) == iniciales + 1
    assert page.evaluate("() => window.mutacionesDashboard.length") == 0
    assert page.evaluate("() => Object.keys(window.actualizacionesGraficas).length") == 0


def test_mutacion_de_otra_pestana_actualiza_indicadores(page: Page, servidor: str) -> None:
    page.goto(f"{servidor}/login")
    page.get_by_label("Correo electrónico").fill("bibliotecario@lucytejada.test")
    page.get_by_label("Clave", exact=True).fill("Biblioteca2026")
    page.get_by_role("button", name="Ingresar").click()
    expect(page).to_have_url(f"{servidor}/biblioteca/prestamos")
    page.goto(f"{servidor}/biblioteca/informes")

    indicador = page.locator("#kpi-atenciones")
    expect(indicador).to_have_text(re.compile(r"^\d"))
    total_inicial = int(indicador.inner_text().replace(".", "").replace(",", ""))
    otra_pestana = page.context.new_page()
    otra_pestana.goto(f"{servidor}/biblioteca/lectores")
    lectores = otra_pestana.request.get(f"{servidor}/api/v1/biblioteca/usuarios?limite=1").json()[
        "datos"
    ]
    otra_pestana.evaluate(
        """async (lectorId) => {
          const api = await import("/static/js/api_biblioteca.js");
          return api.registrarAtencion(lectorId, { tipo_atencion: "orientacion" });
        }""",
        lectores[0]["id"],
    )
    expect(indicador).to_have_text(str(total_inicial + 1), timeout=3000)
    otra_pestana.close()
