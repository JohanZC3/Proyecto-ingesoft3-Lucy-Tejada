"""Reportes [CAR-07] y dashboards [CAR-08] con un conjunto de datos conocido."""

import csv
import io
from datetime import date

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlmodel import Session

from app.base_datos import ahora
from app.modulos.asistencia.modelos import Asistencia, EstadoAsistencia, SesionClase
from app.modulos.evaluaciones.modelos import Evaluacion, NivelDesempeno
from app.modulos.matriculas.modelos import EstadoMatricula, Matricula
from app.modulos.usuarios.modelos import Rol
from tests.fabricas import (
    crear_educador,
    crear_estudiante,
    crear_grupo,
    crear_periodo,
    crear_usuario,
    email_de,
    iniciar_sesion,
)

API = "/api/v1"


@pytest.fixture
def datos(sesion: Session) -> dict:
    """Grupo A (cupo 4): 3 matrículas, 1 retirada. Grupo B (cupo 2): 1 matrícula.
    Asistencia en A: 2 sesiones x 2 activos = 3 presentes y 1 ausente (75 %)."""
    periodo = crear_periodo(sesion)
    educador = crear_educador(sesion)
    a = crear_grupo(sesion, periodo=periodo, educador=educador, cupo=4)
    b = crear_grupo(sesion, periodo=periodo, cupo=2, horarios=[(2, "08:00", "10:00")])
    e1, e2, e3, e4 = (crear_estudiante(sesion) for _ in range(4))
    e1.comuna, e2.comuna, e3.comuna, e4.comuna = "Cuba", "Cuba", "Boston", None
    m1 = Matricula(estudiante_id=e1.id, grupo_id=a.id)
    m2 = Matricula(estudiante_id=e2.id, grupo_id=a.id)
    m3 = Matricula(
        estudiante_id=e3.id, grupo_id=a.id, estado=EstadoMatricula.retirada, fecha_retiro=ahora()
    )
    m4 = Matricula(estudiante_id=e4.id, grupo_id=b.id)
    sesion.add_all([m1, m2, m3, m4])
    sesion.commit()
    for dia, estados in ((1, ("presente", "presente")), (2, ("presente", "ausente"))):
        clase = SesionClase(grupo_id=a.id, fecha=date(2026, 9, dia))
        sesion.add(clase)
        sesion.commit()
        for matricula, estado in zip((m1, m2), estados, strict=True):
            sesion.add(
                Asistencia(
                    sesion_id=clase.id, matricula_id=matricula.id, estado=EstadoAsistencia(estado)
                )
            )
    sesion.add_all(
        [
            Evaluacion(
                matricula_id=m1.id,
                educador_id=educador.id,
                corte="Corte 1",
                nivel_desempeno=NivelDesempeno.logrado,
            ),
            Evaluacion(
                matricula_id=m2.id,
                educador_id=educador.id,
                corte="Corte 1",
                nivel_desempeno=NivelDesempeno.destacado,
            ),
        ]
    )
    sesion.commit()
    return {"periodo": periodo, "a": a, "b": b, "educador": educador, "estudiante": e1}


@pytest.fixture
def admin(cliente: TestClient, sesion: Session) -> dict[str, str]:
    return iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)


def test_catalogo_de_reportes(cliente: TestClient, admin: dict) -> None:
    catalogo = cliente.get(f"{API}/reportes", headers=admin).json()
    assert set(catalogo) == {"matriculados", "asistencia", "evaluaciones", "ocupacion", "desercion"}


def test_reporte_matriculados_con_filtros(cliente: TestClient, admin: dict, datos: dict) -> None:
    todos = cliente.get(f"{API}/reportes/matriculados", headers=admin).json()
    assert todos["total"] == 4 and todos["resumen"]["matriculas"] == 4
    activos = cliente.get(
        f"{API}/reportes/matriculados",
        params={"estado": "activa", "grupo_id": datos["a"].id},
        headers=admin,
    ).json()
    assert activos["total"] == 2
    assert {c["clave"] for c in activos["columnas"]} >= {"documento", "estudiante", "programa"}
    pagina = cliente.get(
        f"{API}/reportes/matriculados", params={"limite": 1, "pagina": 2}, headers=admin
    ).json()
    assert len(pagina["datos"]) == 1 and pagina["total"] == 4


def test_reporte_asistencia_calcula_porcentajes(
    cliente: TestClient, admin: dict, datos: dict
) -> None:
    r = cliente.get(
        f"{API}/reportes/asistencia",
        params={"grupo_id": datos["a"].id, "estado": "activa"},
        headers=admin,
    ).json()
    porcentajes = sorted(f["porcentaje"] for f in r["datos"])
    assert porcentajes == [50.0, 100.0]
    assert r["resumen"]["porcentaje_global"] == 75.0


def test_reporte_ocupacion_y_desercion(cliente: TestClient, admin: dict, datos: dict) -> None:
    ocupacion = cliente.get(f"{API}/reportes/ocupacion", headers=admin).json()
    por_grupo = {f["grupo"]: f for f in ocupacion["datos"]}
    grupo_a = por_grupo[datos["a"].nombre]
    assert (grupo_a["inscritos"], grupo_a["disponibles"], grupo_a["porcentaje"]) == (2, 2, 50.0)
    assert ocupacion["resumen"] == {"cupos": 6, "inscritos": 3, "porcentaje_global": 50.0}

    desercion = cliente.get(f"{API}/reportes/desercion", headers=admin).json()
    assert desercion["resumen"] == {"matriculas": 4, "retiradas": 1, "tasa_global": 25.0}


def test_filtro_no_admitido_o_estado_invalido(cliente: TestClient, admin: dict) -> None:
    assert (
        cliente.get(f"{API}/reportes/desercion", params={"grupo_id": 1}, headers=admin).status_code
        == 400
    )
    assert (
        cliente.get(
            f"{API}/reportes/matriculados", params={"estado": "x"}, headers=admin
        ).status_code
        == 400
    )
    assert cliente.get(f"{API}/reportes/inventado", headers=admin).status_code == 422


@pytest.mark.parametrize(
    "tipo", ["matriculados", "asistencia", "evaluaciones", "ocupacion", "desercion"]
)
def test_exportar_en_los_tres_formatos(
    cliente: TestClient, admin: dict, datos: dict, tipo: str
) -> None:
    """Sección 2.5 / CAR-07: el archivo se genera, no está vacío y es del formato pedido."""
    base = f"{API}/reportes/{tipo}/exportar"
    pdf = cliente.get(base, params={"formato": "pdf"}, headers=admin)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF") and len(pdf.content) > 1000
    assert "attachment" in pdf.headers["content-disposition"]

    xlsx = cliente.get(base, params={"formato": "xlsx"}, headers=admin)
    hoja = load_workbook(io.BytesIO(xlsx.content)).active
    assert "Lucy Tejada" in hoja["A1"].value and hoja.max_row > 4

    texto = cliente.get(base, params={"formato": "csv"}, headers=admin).content.decode("utf-8-sig")
    filas = list(csv.reader(io.StringIO(texto)))
    assert len(filas) >= 2  # encabezado + datos


def test_exportacion_respeta_filtros(cliente: TestClient, admin: dict, datos: dict) -> None:
    texto = cliente.get(
        f"{API}/reportes/matriculados/exportar",
        params={"formato": "csv", "grupo_id": datos["b"].id},
        headers=admin,
    ).content.decode("utf-8-sig")
    assert len(list(csv.reader(io.StringIO(texto)))) == 2  # encabezado + 1 matrícula


def test_dashboards(cliente: TestClient, admin: dict, datos: dict) -> None:
    filtros = {"periodo_id": datos["periodo"].id}
    get = lambda nombre, **extra: cliente.get(  # noqa: E731
        f"{API}/dashboards/{nombre}", params={**filtros, **extra}, headers=admin
    ).json()

    assert get("matricula")["total"] == 3  # no cuenta la retirada
    geo = {d["etiqueta"]: d["valor"] for d in get("geografico", nivel="comuna")["datos"]}
    assert geo == {"Cuba": 2, "Sin dato": 1}
    assert get("asistencia")["global"] == 75.0
    niveles = {d["etiqueta"]: d["valor"] for d in get("evaluaciones")["datos"]}
    assert niveles == {"Inicial": 0, "En proceso": 0, "Logrado": 1, "Destacado": 1}
    assert get("programas")["global"] == 50.0
    assert get("desercion")["global"] == 25.0


def test_dashboard_refleja_cambios_confirmados_sin_cache(
    cliente: TestClient, admin: dict, datos: dict, sesion: Session
) -> None:
    url = f"{API}/dashboards/matricula"
    assert cliente.get(url, headers=admin).json()["total"] == 3
    nueva = Matricula(estudiante_id=crear_estudiante(sesion).id, grupo_id=datos["b"].id)
    sesion.add(nueva)
    sesion.commit()
    assert cliente.get(url, headers=admin).json()["total"] == 4
    nueva.estado = EstadoMatricula.retirada
    sesion.commit()
    assert cliente.get(url, headers=admin).json()["total"] == 3
    nueva.estado = EstadoMatricula.activa
    sesion.commit()
    assert cliente.get(url, headers=admin).json()["total"] == 4
    sesion.delete(nueva)
    sesion.commit()
    assert cliente.get(url, headers=admin).json()["total"] == 3


def test_solo_administrador(cliente: TestClient, sesion: Session, datos: dict) -> None:
    cab = iniciar_sesion(cliente, email_de(sesion, datos["estudiante"]))
    for ruta in (
        "/reportes/matriculados",
        "/reportes/asistencia/exportar",
        "/dashboards/matricula",
        "/auditoria",
    ):
        assert cliente.get(API + ruta, headers=cab).status_code == 403, ruta
    cab_edu = iniciar_sesion(cliente, email_de(sesion, datos["educador"]))
    assert cliente.get(f"{API}/dashboards/desercion", headers=cab_edu).status_code == 403
