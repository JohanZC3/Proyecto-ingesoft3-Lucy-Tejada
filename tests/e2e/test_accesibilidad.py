"""E2E ON-5: revisión automática de reglas básicas de accesibilidad (WCAG 2.1) en las 25 pantallas.

Comprueba en el DOM ya cargado (con la política CSP intacta):
- idioma del documento (lang="es") y título de la página;
- un solo <h1> y sin saltos de nivel en los encabezados;
- todo campo de formulario tiene etiqueta (label, aria-label o aria-labelledby);
- todo botón y enlace tiene nombre accesible; toda imagen tiene alt;
- ids únicos; tablas con encabezados (<th>); un enlace para saltar al contenido.

No reemplaza una auditoría con Lighthouse/axe (contraste, orden de foco, lectores de
pantalla), que debe hacerse aparte; ver docs/revision_proteccion_datos_accesibilidad.md.
"""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from tests.e2e.test_responsivo import PAGINAS

pytestmark = pytest.mark.e2e

REVISION = (Path(__file__).parent / "revision_accesibilidad.js").read_text(encoding="utf-8")


def test_reglas_basicas_de_accesibilidad(browser: Browser, servidor: str) -> None:
    hallazgos: dict[str, list[str]] = {}
    for cuenta, rutas in PAGINAS.items():
        contexto = browser.new_context()
        pagina = contexto.new_page()
        if cuenta:
            pagina.goto(f"{servidor}/login")
            pagina.fill("#email", cuenta[0])
            pagina.fill("#clave", cuenta[1])
            pagina.click("button[type=submit]")
            pagina.wait_for_load_state("networkidle")
        for ruta in rutas:
            pagina.goto(servidor + ruta)
            pagina.wait_for_load_state("networkidle")
            problemas = pagina.evaluate(REVISION)
            if problemas:
                hallazgos[ruta] = problemas
        contexto.close()
    assert not hallazgos, "\n".join(f"{r}: {p}" for r, p in hallazgos.items())
