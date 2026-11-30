"""Pruebas de la Fase 0: salud, formato de errores, cabeceras, páginas y OpenAPI."""

from fastapi.testclient import TestClient


def test_salud_responde_ok(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/salud")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["estado"] == "ok"
    assert datos["base_datos"] == "ok"
    assert datos["entorno"] == "pruebas"


def test_ruta_api_inexistente_usa_formato_de_error(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/no-existe")
    assert respuesta.status_code == 404
    error = respuesta.json()["error"]
    assert error["codigo"] == "http_404"
    assert error["mensaje"]


def test_cabeceras_de_seguridad(cliente: TestClient) -> None:
    respuesta = cliente.get("/api/v1/salud")
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"
    assert respuesta.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in respuesta.headers["Content-Security-Policy"]


def test_pagina_inicio_y_estado_renderizan_html(cliente: TestClient) -> None:
    for ruta in ("/", "/estado"):
        respuesta = cliente.get(ruta)
        assert respuesta.status_code == 200
        assert "text/html" in respuesta.headers["content-type"]
        assert 'lang="es"' in respuesta.text
        assert "/static/vendor/bootstrap/bootstrap.min.css" in respuesta.text


def test_pagina_inexistente_muestra_html_de_error(cliente: TestClient) -> None:
    respuesta = cliente.get("/pagina-que-no-existe")
    assert respuesta.status_code == 404
    assert "text/html" in respuesta.headers["content-type"]
    assert "Error 404" in respuesta.text


def test_archivos_estaticos_locales(cliente: TestClient) -> None:
    for ruta in (
        "/static/vendor/bootstrap/bootstrap.min.css",
        "/static/vendor/bootstrap/bootstrap.bundle.min.js",
        "/static/vendor/chartjs/chart.umd.min.js",
        "/static/js/api.js",
    ):
        assert cliente.get(ruta).status_code == 200, ruta


def test_openapi_agrupa_por_tags(cliente: TestClient) -> None:
    especificacion = cliente.get("/openapi.json").json()
    assert especificacion["paths"]["/api/v1/salud"]["get"]["tags"] == ["sistema"]
    nombres_tags = {t["name"] for t in especificacion["tags"]}
    assert {"sistema", "auth", "biblioteca"} <= nombres_tags
    assert cliente.get("/docs").status_code == 200
