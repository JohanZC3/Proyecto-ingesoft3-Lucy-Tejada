"""Adaptador CSV con la Alcaldía [ON-1, S-5]."""

import csv
import io

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.modulos.usuarios.modelos import Rol
from tests.fabricas import crear_estudiante, crear_usuario, iniciar_sesion

URL = "/api/v1/integracion-alcaldia"
ENCABEZADO = (
    "tipo_documento;numero_documento;nombres;apellidos;fecha_nacimiento;email;telefono;"
    "direccion;barrio;comuna;municipio;nombre_acudiente;telefono_acudiente;autoriza_datos"
)


def csv_bytes(*filas: str, codificacion: str = "utf-8") -> bytes:
    return "\n".join([ENCABEZADO, *filas]).encode(codificacion)


def subir(cliente: TestClient, cab: dict, contenido: bytes, simular: bool = False) -> dict:
    respuesta = cliente.post(
        f"{URL}/importar",
        params={"simular": simular},
        files={"archivo": ("inscritos.csv", contenido, "text/csv")},
        headers=cab,
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def admin(cliente: TestClient, sesion: Session) -> dict[str, str]:
    return iniciar_sesion(cliente, crear_usuario(sesion, Rol.administrador).email)


ADULTO = "CC;5001;Pedro;Pérez;1985-02-01;pedro@prueba.test;3001112233;;Cuba;Cuba;Pereira;;;si"
MENOR = "TI;5002;Lina;Rojas;2014-06-01;lina@prueba.test;;;;;Pereira;Marta Rojas;3005556677;sí"
SIN_ACUDIENTE = "TI;5003;Tomás;Gil;2015-01-01;tomas@prueba.test;;;;;Pereira;;;si"
SIN_AUTORIZACION = "CC;5004;Eva;Luna;1990-01-01;eva@prueba.test;;;;;Pereira;;;no"
CORREO_MALO = "CC;5005;Raúl;Paz;1990-01-01;no-es-correo;;;;;Pereira;;;si"


def test_importar_crea_omite_y_reporta_errores(cliente: TestClient, sesion: Session) -> None:
    cab = admin(cliente, sesion)
    existente = crear_estudiante(sesion)
    ya_registrado = (
        f"CC;{existente.numero_documento};X;Y;1990-01-01;otro@prueba.test;;;;;Pereira;;;si"
    )
    resultado = subir(
        cliente,
        cab,
        csv_bytes(
            ADULTO, MENOR, SIN_ACUDIENTE, SIN_AUTORIZACION, CORREO_MALO, ya_registrado, ADULTO
        ),
    )
    assert [c["documento"] for c in resultado["creados"]] == ["5001", "5002"]
    assert all(len(c["clave_temporal"]) >= 10 for c in resultado["creados"])
    assert {o["fila"]: o["motivo"] for o in resultado["omitidos"]} == {
        7: "Ya registrado en la plataforma",
        8: "Repetido en el mismo archivo",
    }
    assert [e["fila"] for e in resultado["errores"]] == [4, 5, 6]

    # los creados pueden ingresar con su clave temporal (y deben cambiarla)
    nuevo = resultado["creados"][0]
    login = cliente.post(
        "/api/v1/auth/login", json={"email": nuevo["email"], "clave": nuevo["clave_temporal"]}
    )
    assert login.json()["usuario"]["debe_cambiar_clave"] is True


def test_simular_no_guarda_nada(cliente: TestClient, sesion: Session) -> None:
    cab = admin(cliente, sesion)
    resultado = subir(cliente, cab, csv_bytes(ADULTO), simular=True)
    assert resultado["simulacion"] and len(resultado["creados"]) == 1
    assert resultado["creados"][0]["clave_temporal"] is None
    assert cliente.get("/api/v1/estudiantes", headers=cab).json()["total"] == 0


def test_acepta_latin1_y_coma(cliente: TestClient, sesion: Session) -> None:
    cab = admin(cliente, sesion)
    contenido = "\n".join([ENCABEZADO.replace(";", ","), ADULTO.replace(";", ",")]).encode(
        "latin-1"
    )
    assert subir(cliente, cab, contenido)["creados"][0]["nombre"] == "Pedro Pérez"


def test_archivo_sin_columnas_obligatorias(cliente: TestClient, sesion: Session) -> None:
    cab = admin(cliente, sesion)
    respuesta = cliente.post(
        f"{URL}/importar",
        files={"archivo": ("x.csv", b"nombre;edad\nAna;3", "text/csv")},
        headers=cab,
    )
    assert respuesta.status_code == 400
    assert "numero_documento" in respuesta.json()["error"]["detalles"]["faltantes"]


def test_exportar_y_plantilla(cliente: TestClient, sesion: Session) -> None:
    cab = admin(cliente, sesion)
    crear_estudiante(sesion)
    exportado = cliente.get(f"{URL}/exportar", headers=cab)
    filas = list(csv.reader(io.StringIO(exportado.content.decode("utf-8-sig"))))
    assert filas[0][:2] == ["tipo_documento", "numero_documento"] and len(filas) == 2
    assert "password" not in exportado.text
    plantilla = cliente.get(f"{URL}/plantilla", headers=cab).content.decode("utf-8-sig")
    # la plantilla se puede importar tal cual
    assert subir(cliente, cab, plantilla.encode("utf-8"))["creados"][0]["documento"] == "1088123456"


def test_solo_administrador(cliente: TestClient, sesion: Session) -> None:
    cab = iniciar_sesion(cliente, crear_usuario(sesion, Rol.educador).email)
    assert cliente.get(f"{URL}/exportar", headers=cab).status_code == 403
