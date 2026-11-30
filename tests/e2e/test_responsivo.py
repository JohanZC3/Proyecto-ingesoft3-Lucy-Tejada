"""E2E CAR-12: ninguna pantalla (25) se desborda horizontalmente a 360, 768 y 1280 px.

Las tablas anchas pueden desplazarse dentro de su contenedor (.table-responsive),
pero la página como tal nunca debe obligar a desplazarse a los lados.
"""

import pytest
from playwright.sync_api import Browser

pytestmark = pytest.mark.e2e

ANCHOS = (360, 768, 1280)
PAGINAS = {
    None: ["/", "/login", "/estado", "/biblioteca/catalogo", "/biblioteca/encuestas/1/responder"],
    ("bibliotecario@lucytejada.test", "Biblioteca2026"): [
        "/biblioteca/prestamos",
        "/biblioteca/lectores",
        "/biblioteca/inventario",
        "/biblioteca/actividades",
        "/biblioteca/referencia",
        "/biblioteca/encuestas",
        "/biblioteca/informes",
    ],
    ("admin@lucytejada.test", "Admin2026"): [
        "/admin/dashboard",
        "/admin/estudiantes",
        "/admin/educadores",
        "/admin/programas",
        "/admin/grupos",
        "/admin/usuarios",
        "/admin/reportes",
        "/admin/auditoria",
        "/admin/integracion",
    ],
    ("educador1@lucytejada.test", "Educador2026"): ["/educador/grupos", "/educador/grupos/1"],
    ("estudiante001@lucytejada.test", "Estudiante2026"): [
        "/estudiante/inscripcion",
        "/estudiante/horario",
        "/estudiante/progreso",
        "/estudiante/datos",
    ],
}


@pytest.mark.parametrize("ancho", ANCHOS)
def test_sin_desborde_horizontal(browser: Browser, servidor: str, ancho: int) -> None:
    desbordadas = []
    for cuenta, rutas in PAGINAS.items():
        contexto = browser.new_context(viewport={"width": ancho, "height": 800})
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
            ancho_contenido = pagina.evaluate("document.documentElement.scrollWidth")
            if ancho_contenido > ancho + 1:
                desbordadas.append(f"{ruta}: {ancho_contenido}px")
        contexto.close()
    assert not desbordadas, f"Páginas con desborde a {ancho}px: {desbordadas}"
