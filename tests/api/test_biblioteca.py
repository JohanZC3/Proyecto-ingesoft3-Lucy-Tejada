"""API del módulo Biblioteca [CAR-13 a CAR-19]: flujos, permisos por rol y catálogo público."""

import csv
import io
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlmodel import Session

from app.modulos.usuarios.modelos import Rol
from tests.fabricas import (
    crear_educador,
    crear_estudiante,
    crear_lector,
    crear_material,
    crear_usuario,
    email_de,
    iniciar_sesion,
)

API = "/api/v1/biblioteca"
LECTOR = {
    "tipo_documento": "TI",
    "numero_documento": "1099000111",
    "nombres": "Sofía",
    "apellidos": "Marín",
    "fecha_nacimiento": "2016-04-10",
    "nombre_acudiente": "Clara Marín",
    "telefono_acudiente": "3001234567",
    "requiere_atencion_especial": True,
    "acepta_tratamiento_datos": True,
}


@pytest.fixture
def bib(cliente: TestClient, sesion: Session) -> dict[str, str]:
    return iniciar_sesion(cliente, crear_usuario(sesion, Rol.bibliotecario).email)


# ---------------------------------------------------------------- CAR-13


def test_registro_de_lector_y_atencion_en_sala(cliente: TestClient, bib: dict) -> None:
    creado = cliente.post(f"{API}/usuarios", json=LECTOR, headers=bib)
    assert creado.status_code == 201, creado.text
    lector = creado.json()
    assert lector["categoria"] == "infantil"  # RN-11: calculada
    assert cliente.post(f"{API}/usuarios", json=LECTOR, headers=bib).status_code == 409

    sin_acudiente = {**LECTOR, "numero_documento": "1", "nombre_acudiente": None}
    assert cliente.post(f"{API}/usuarios", json=sin_acudiente, headers=bib).status_code in (
        400,
        422,
    )

    # al cambiar la fecha de nacimiento se recalcula la categoría
    adulto = cliente.put(
        f"{API}/usuarios/{lector['id']}", json={"fecha_nacimiento": "1980-01-01"}, headers=bib
    )
    assert adulto.json()["categoria"] == "adulto"

    url = f"{API}/usuarios/{lector['id']}/atenciones-sala"
    atencion = {"tipo_atencion": "lectura_asistida", "observaciones": "Lectura en voz alta"}
    assert cliente.post(url, json=atencion, headers=bib).status_code == 201
    assert len(cliente.get(url, headers=bib).json()) == 1
    especiales = cliente.get(f"{API}/usuarios", params={"atencion_especial": True}, headers=bib)
    assert especiales.json()["total"] == 1


# ---------------------------------------------------------------- CAR-14 catálogo público


def test_catalogo_publico_sin_login_y_sin_datos_de_lectores(
    cliente: TestClient, sesion: Session, bib: dict
) -> None:
    con_copias, (e1, e2) = crear_material(sesion, ejemplares=2, titulo="Cien años de soledad")
    solo_descartado, (e3,) = crear_material(sesion, titulo="Libro descartado")
    cliente.post(f"{API}/ejemplares/{e3.id}/descarte", json={"motivo": "Roto"}, headers=bib)
    cliente.post(
        f"{API}/prestamos",
        json={"bib_usuario_id": crear_lector(sesion).id, "ejemplar_id": e1.id},
        headers=bib,
    )
    cliente.cookies.clear()

    publico = cliente.get(f"{API}/catalogo", params={"q": "soledad"})  # sin cabeceras
    assert publico.status_code == 200
    (material,) = publico.json()["datos"]
    assert (material["ejemplares"], material["disponibles"]) == (2, 1)
    # RN-16: un material con todos sus ejemplares descartados no aparece
    titulos = [m["titulo"] for m in cliente.get(f"{API}/catalogo").json()["datos"]]
    assert "Libro descartado" not in titulos
    assert cliente.get(f"{API}/catalogo/{solo_descartado.id}").status_code == 404

    detalle = cliente.get(f"{API}/catalogo/{con_copias.id}").json()
    assert {"codigo_inventario", "ubicacion", "disponible"} == set(detalle["ejemplares_detalle"][0])
    assert "lector" not in str(detalle).lower()
    assert cliente.get(f"{API}/catalogo", params={"solo_disponibles": True}).json()["total"] == 1
    assert cliente.get(f"{API}/catalogo/categorias").json() == ["Novela"]


def test_servicio_de_referencia(cliente: TestClient, bib: dict) -> None:
    datos = {"tema": "Historia de Pereira", "respuesta": "Se recomendó la colección local"}
    assert cliente.post(f"{API}/referencia", json=datos, headers=bib).status_code == 201
    assert cliente.get(f"{API}/referencia", headers=bib).json()["total"] == 1


# ---------------------------------------------------------------- CAR-15


def test_ciclo_prestamo_devolucion_e_historial(
    cliente: TestClient, sesion: Session, bib: dict
) -> None:
    lector = crear_lector(sesion)
    _, (ejemplar,) = crear_material(sesion)
    prestamo = cliente.post(
        f"{API}/prestamos",
        json={"bib_usuario_id": lector.id, "codigo_inventario": ejemplar.codigo_inventario.lower()},
        headers=bib,
    )
    assert prestamo.status_code == 201, prestamo.text
    datos = prestamo.json()
    assert datos["estado"] == "activo" and datos["codigo_inventario"] == ejemplar.codigo_inventario

    ocupado = cliente.post(
        f"{API}/prestamos",
        json={"bib_usuario_id": lector.id, "ejemplar_id": ejemplar.id},
        headers=bib,
    )
    assert ocupado.json()["error"]["codigo"] == "ejemplar_no_disponible"

    devuelto = cliente.patch(f"{API}/prestamos/{datos['id']}/devolucion", headers=bib)
    assert devuelto.json()["estado"] == "devuelto"
    historial = cliente.get(f"{API}/prestamos", params={"lector_id": lector.id}, headers=bib).json()
    assert historial["total"] == 1
    por_ejemplar = cliente.get(f"{API}/prestamos", params={"ejemplar_id": ejemplar.id}, headers=bib)
    assert por_ejemplar.json()["total"] == 1


# ---------------------------------------------------------------- CAR-18


def test_inventario_ingreso_estado_descarte_y_donacion(cliente: TestClient, bib: dict) -> None:
    material = cliente.post(
        f"{API}/materiales",
        json={
            "titulo": "María",
            "autor": "Jorge Isaacs",
            "categoria": "Novela",
            "clasificacion": "863",
            "ejemplares": 2,
        },
        headers=bib,
    ).json()
    assert material["total_ejemplares"] == 2
    e1, e2 = material["ejemplares_detalle"]
    assert e1["codigo_inventario"].startswith("BRCM-")

    reparacion = cliente.patch(
        f"{API}/ejemplares/{e1['id']}/estado", json={"estado": "en_reparacion"}, headers=bib
    )
    assert reparacion.json()["estado"] == "en_reparacion"
    no_permitido = cliente.patch(
        f"{API}/ejemplares/{e1['id']}/estado", json={"estado": "prestado"}, headers=bib
    )
    assert no_permitido.status_code == 422
    assert (
        cliente.post(
            f"{API}/ejemplares/{e2['id']}/descarte", json={"motivo": ""}, headers=bib
        ).status_code
        == 422
    )
    assert (
        cliente.post(
            f"{API}/ejemplares/{e2['id']}/descarte", json={"motivo": "Hongos"}, headers=bib
        ).status_code
        == 200
    )

    donacion = cliente.post(
        f"{API}/donaciones",
        json={"donante": "Comfamiliar", "items": [{"material_id": material["id"], "cantidad": 3}]},
        headers=bib,
    )
    assert donacion.status_code == 201 and donacion.json()["ejemplares"] == 3
    detalle = cliente.get(f"{API}/materiales/{material['id']}", headers=bib).json()
    assert detalle["total_ejemplares"] == 4  # 2 + 3 donados - 1 descartado
    assert cliente.get(f"{API}/donaciones", headers=bib).json()["datos"][0]["ejemplares"] == 3


# ---------------------------------------------------------------- CAR-16 / CAR-17


def test_actividades_inscripciones_y_asistencia_extramuros(
    cliente: TestClient, sesion: Session, bib: dict
) -> None:
    actividad = cliente.post(
        f"{API}/actividades",
        json={
            "nombre": "Lectura en el parque",
            "tipo": "extension",
            "fecha_inicio": "2026-12-05T09:00",
            "fecha_fin": "2026-12-05T11:00",
            "lugar": "Parque Olaya Herrera",
            "es_extramuros": True,
            "cupo": 1,
        },
        headers=bib,
    )
    assert actividad.status_code == 201, actividad.text
    a = actividad.json()
    # sin zona horaria = hora de Colombia: 9:00 COT es 14:00 UTC
    inicio = datetime.fromisoformat(a["fecha_inicio"])
    assert inicio == datetime(2026, 12, 5, 14, tzinfo=UTC)
    l1, l2 = crear_lector(sesion), crear_lector(sesion)
    url = f"{API}/actividades/{a['id']}"
    assert (
        cliente.post(
            f"{url}/inscripciones", json={"bib_usuario_id": l1.id}, headers=bib
        ).status_code
        == 201
    )
    lleno = cliente.post(f"{url}/inscripciones", json={"bib_usuario_id": l2.id}, headers=bib)
    assert lleno.json()["error"]["codigo"] == "sin_cupo"

    assert (
        cliente.post(f"{url}/asistencias", json={"bib_usuario_id": l1.id}, headers=bib).status_code
        == 201
    )
    conteo = {"cantidad": 35, "observacion": "Público general del parque"}
    assert cliente.post(f"{url}/asistencias", json=conteo, headers=bib).status_code == 201
    assert cliente.get(url, headers=bib).json()["asistentes"] == 36
    assert cliente.delete(f"{url}/inscripciones/{l1.id}", headers=bib).status_code == 204
    assert (
        cliente.get(f"{API}/actividades", params={"es_extramuros": True}, headers=bib).json()[
            "total"
        ]
        == 1
    )


# ---------------------------------------------------------------- CAR-19


def test_encuesta_publica_anonima_y_resultados(
    cliente: TestClient, sesion: Session, bib: dict
) -> None:
    encuesta = cliente.post(
        f"{API}/encuestas",
        json={"titulo": "Satisfacción", "preguntas": [{"texto": "Atención", "tipo": "escala_1_5"}]},
        headers=bib,
    ).json()
    pregunta = encuesta["preguntas"][0]["id"]
    cliente.cookies.clear()
    # público, sin login (S-6)
    assert cliente.get(f"{API}/encuestas/{encuesta['id']}").status_code == 200
    respuesta = {"respuestas": [{"pregunta_id": pregunta, "valor": "5"}]}
    assert (
        cliente.post(f"{API}/encuestas/{encuesta['id']}/respuestas", json=respuesta).status_code
        == 201
    )
    # anónima: el público no puede asociar un lector
    con_lector = {**respuesta, "bib_usuario_id": crear_lector(sesion).id}
    assert (
        cliente.post(f"{API}/encuestas/{encuesta['id']}/respuestas", json=con_lector).status_code
        == 400
    )
    # el público no ve resultados
    assert cliente.get(f"{API}/encuestas/{encuesta['id']}/resultados").status_code == 401

    resultados = cliente.get(f"{API}/encuestas/{encuesta['id']}/resultados", headers=bib).json()
    assert resultados["total_respuestas"] == 1 and resultados["preguntas"][0]["promedio"] == 5.0


def test_informe_de_gestion_y_dashboard(cliente: TestClient, sesion: Session, bib: dict) -> None:
    lector = crear_lector(sesion)
    _, (ejemplar,) = crear_material(sesion, titulo="El olvido que seremos")
    prestamo = cliente.post(
        f"{API}/prestamos",
        json={"bib_usuario_id": lector.id, "ejemplar_id": ejemplar.id},
        headers=bib,
    ).json()
    hoy = date.today().isoformat()

    informe = cliente.get(
        f"{API}/informes/gestion", params={"desde": hoy, "hasta": hoy}, headers=bib
    ).json()
    secciones = {s["titulo"]: s for s in informe["secciones"]}
    resumen = {f["indicador"]: f["valor"] for f in secciones["Resumen del período"]["filas"]}
    assert resumen["Préstamos realizados"] == 1 and resumen["Usuarios (lectores) nuevos"] == 1
    assert secciones["Material más prestado"]["filas"][0]["titulo"] == "El olvido que seremos"
    assert len(informe["secciones"]) == 8

    base = f"{API}/informes/gestion/exportar"
    pdf = cliente.get(base, params={"formato": "pdf"}, headers=bib)
    assert pdf.content.startswith(b"%PDF")
    libro = load_workbook(
        io.BytesIO(cliente.get(base, params={"formato": "xlsx"}, headers=bib).content)
    )
    assert len(libro.sheetnames) == 8
    texto = cliente.get(base, params={"formato": "csv"}, headers=bib).content.decode("utf-8-sig")
    assert "Material más prestado" in texto and list(csv.reader(io.StringIO(texto)))

    tablero = cliente.get(f"{API}/dashboard", headers=bib).json()
    assert tablero["prestamos_activos"] == 1 and tablero["ejemplares_disponibles"] == 0
    devolucion = cliente.patch(f"{API}/prestamos/{prestamo['id']}/devolucion", headers=bib)
    assert devolucion.status_code == 200
    tablero_actualizado = cliente.get(f"{API}/dashboard", headers=bib).json()
    assert tablero_actualizado["prestamos_activos"] == 0
    assert tablero_actualizado["ejemplares_disponibles"] == 1
    assert (
        cliente.get(
            f"{API}/informes/gestion", params={"desde": hoy, "hasta": "2000-01-01"}, headers=bib
        ).status_code
        == 400
    )


# ---------------------------------------------------------------- permisos (sección 10)


def test_estudiantes_y_educadores_no_acceden_a_la_biblioteca(
    cliente: TestClient, sesion: Session
) -> None:
    for perfil in (crear_estudiante(sesion), crear_educador(sesion)):
        cab = iniciar_sesion(cliente, email_de(sesion, perfil))
        for ruta in (
            "/usuarios",
            "/prestamos",
            "/materiales",
            "/actividades",
            "/encuestas",
            "/dashboard",
        ):
            assert cliente.get(API + ruta, headers=cab).status_code == 403, ruta


def test_bibliotecario_no_accede_a_gestion_academica(cliente: TestClient, bib: dict) -> None:
    for ruta in ("/estudiantes", "/auditoria", "/reportes/matriculados", "/usuarios"):
        assert cliente.get("/api/v1" + ruta, headers=bib).status_code == 403, ruta


def test_administrador_accede_a_la_biblioteca(cliente: TestClient, sesion: Session) -> None:
    cab = iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)
    assert cliente.get(f"{API}/usuarios", headers=cab).status_code == 200


def test_cambios_de_biblioteca_quedan_auditados(
    cliente: TestClient, sesion: Session, bib: dict
) -> None:
    lector = crear_lector(sesion)
    _, (ejemplar,) = crear_material(sesion)
    cliente.post(
        f"{API}/prestamos",
        json={"bib_usuario_id": lector.id, "ejemplar_id": ejemplar.id},
        headers=bib,
    )
    admin = iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)
    for entidad in ("bib_prestamos", "bib_ejemplares"):
        registros = cliente.get(
            "/api/v1/auditoria", params={"entidad": entidad}, headers=admin
        ).json()
        assert registros["total"] >= 1, entidad


def test_busqueda_sin_tildes_ni_mayusculas(cliente: TestClient, sesion: Session) -> None:
    """Quien busca "garcia marquez" o "GARCÍA" debe encontrar a "Gabriel García Márquez"."""
    from app.modulos.biblioteca.inventario.modelos import Material
    from app.modulos.biblioteca.inventario.servicio import crear_ejemplares

    material = Material(
        titulo="Crónica de una muerte anunciada", autor="Gabriel García Márquez", categoria="Novela"
    )
    sesion.add(material)
    sesion.flush()
    crear_ejemplares(sesion, material.id, 1)
    sesion.commit()
    for consulta in ("garcia marquez", "GARCÍA", "cronica", "MUERTE ANUNCIADA"):
        total = cliente.get(f"{API}/catalogo", params={"q": consulta}).json()["total"]
        assert total == 1, consulta
    assert cliente.get(f"{API}/catalogo", params={"q": "100%"}).json()["total"] == 0  # % literal
