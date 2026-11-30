"""Adaptador de intercambio con la plataforma de la Alcaldía de Pereira [ON-1, supuesto S-5].

No existe una API real de la Alcaldía: el intercambio es por archivos CSV.
- Importar: CSV de inscritos -> estudiantes nuevos (con usuario y clave temporal, RN-02).
- Exportar: estudiantes de la plataforma -> CSV con las mismas columnas.
La migración automática de datos históricos está FUERA de alcance (sección 2.3).
Ver docs/integracion_alcaldia.md.
"""

import csv
import io
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlmodel import Session

from app.base_datos import liberar_turno_escritura
from app.errores import ErrorAplicacion, ErrorValidacion
from app.modulos.estudiantes import servicio as estudiantes
from app.modulos.estudiantes.esquemas import EstudianteCrear
from app.modulos.estudiantes.modelos import Estudiante
from app.modulos.usuarios.modelos import Usuario
from app.modulos.usuarios.servicio import generar_clave_cifrada

COLUMNAS = [
    "tipo_documento",
    "numero_documento",
    "nombres",
    "apellidos",
    "fecha_nacimiento",
    "email",
    "telefono",
    "direccion",
    "barrio",
    "comuna",
    "municipio",
    "nombre_acudiente",
    "telefono_acudiente",
    "autoriza_datos",
]
OBLIGATORIAS = {
    "tipo_documento",
    "numero_documento",
    "nombres",
    "apellidos",
    "fecha_nacimiento",
    "email",
    "autoriza_datos",
}
VALORES_SI = {"si", "sí", "s", "true", "1", "x"}
MAX_FILAS = 500
MAX_BYTES = 2 * 1024 * 1024
HILOS_HASH = 4  # bcrypt libera el GIL: cifrar en paralelo acelera la importación


def _decodificar(contenido: bytes) -> str:
    if len(contenido) > MAX_BYTES:
        raise ErrorValidacion("El archivo supera el máximo de 2 MB.")
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        return contenido.decode("latin-1")  # Excel en Windows suele guardar así


def _leer_csv(texto: str) -> list[dict[str, str]]:
    try:
        dialecto = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=",;")
    except (csv.Error, IndexError) as exc:
        raise ErrorValidacion("El archivo está vacío o no es un CSV válido.") from exc
    lector = csv.DictReader(io.StringIO(texto), dialect=dialecto)
    encabezados = {(c or "").strip().lower() for c in (lector.fieldnames or [])}
    faltantes = OBLIGATORIAS - encabezados
    if faltantes:
        raise ErrorValidacion(
            "Faltan columnas obligatorias en el archivo.",
            detalles={"faltantes": sorted(faltantes), "esperadas": COLUMNAS},
        )
    filas = [
        {(k or "").strip().lower(): (v or "").strip() for k, v in fila.items()} for fila in lector
    ]
    if len(filas) > MAX_FILAS:
        raise ErrorValidacion(f"El archivo tiene {len(filas)} filas; el máximo es {MAX_FILAS}.")
    return filas


def _a_esquema(fila: dict[str, str]) -> EstudianteCrear:
    datos: dict[str, Any] = {c: (fila.get(c) or None) for c in COLUMNAS if c != "autoriza_datos"}
    datos["municipio"] = datos.get("municipio") or "Pereira"
    datos["tipo_documento"] = (datos.get("tipo_documento") or "").upper() or None
    datos["acepta_tratamiento_datos"] = (fila.get("autoriza_datos") or "").lower() in VALORES_SI
    return EstudianteCrear.model_validate(datos)


def importar(sesion: Session, contenido: bytes, simular: bool = False) -> dict[str, Any]:
    """Crea los estudiantes válidos. Las filas con error o ya existentes se reportan.

    `simular=True` valida todo sin guardar nada (para revisar el archivo antes).
    Numeración de filas: la 2 es la primera de datos (la 1 son los encabezados).
    """
    filas = _leer_csv(_decodificar(contenido))
    creados: list[dict[str, Any]] = []
    omitidos: list[dict[str, Any]] = []
    errores: list[dict[str, Any]] = []

    validas: list[tuple[int, EstudianteCrear]] = []
    for numero, fila in enumerate(filas, start=2):
        try:
            validas.append((numero, _a_esquema(fila)))
        except ValidationError as exc:
            errores.append(
                {
                    "fila": numero,
                    "documento": fila.get("numero_documento"),
                    "errores": [
                        f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()
                    ],
                }
            )

    # Los que ya existen en la plataforma se omiten (no se sobrescriben).
    documentos = {d.numero_documento for _, d in validas}
    correos = {d.email for _, d in validas}
    existentes_doc = set(
        sesion.execute(
            select(Estudiante.numero_documento).where(Estudiante.numero_documento.in_(documentos))
        ).scalars()
    )
    existentes_email = set(
        sesion.execute(select(Usuario.email).where(Usuario.email.in_(correos))).scalars()
    )
    por_crear = []
    vistos_doc: set[str] = set()
    vistos_email: set[str] = set()
    for numero, datos in validas:
        if datos.numero_documento in existentes_doc or datos.email in existentes_email:
            motivo = "Ya registrado en la plataforma"
        elif datos.numero_documento in vistos_doc or datos.email in vistos_email:
            motivo = "Repetido en el mismo archivo"
        else:
            motivo = None
            por_crear.append((numero, datos))
        if motivo:
            omitidos.append({"fila": numero, "documento": datos.numero_documento, "motivo": motivo})
        vistos_doc.add(datos.numero_documento)
        vistos_email.add(datos.email)

    claves = [None] * len(por_crear)
    liberar_turno_escritura(sesion)  # el cifrado (lento) se hace sin retener el turno
    if not simular and por_crear:
        with ThreadPoolExecutor(max_workers=HILOS_HASH) as ejecutor:
            claves = list(ejecutor.map(lambda _: generar_clave_cifrada(), por_crear))

    for (numero, datos), clave_y_hash in zip(por_crear, claves, strict=True):
        punto = sesion.begin_nested()  # una fila con error no tumba las demás
        try:
            if simular:
                estudiantes.validar_creacion(sesion, datos)
                creado = {"email": datos.email, "clave_temporal": None}
            else:
                creado = estudiantes.crear(sesion, datos, clave_y_hash, confirmar=False)
            punto.commit()
            creados.append(
                {
                    "fila": numero,
                    "documento": datos.numero_documento,
                    "nombre": f"{datos.nombres} {datos.apellidos}",
                    "email": creado["email"],
                    "clave_temporal": creado["clave_temporal"],
                }
            )
        except ErrorAplicacion as exc:
            punto.rollback()
            errores.append(
                {"fila": numero, "documento": datos.numero_documento, "errores": [exc.mensaje]}
            )

    if simular:
        sesion.rollback()
    else:
        sesion.commit()
    return {
        "simulacion": simular,
        "total_filas": len(filas),
        "creados": creados,
        "omitidos": omitidos,
        "errores": sorted(errores, key=lambda e: e["fila"]),
    }


def exportar(sesion: Session, solo_activos: bool = True) -> bytes:
    """Estudiantes en CSV (mismas columnas que la importación). Sin claves ni hashes."""
    consulta = (
        select(Estudiante, Usuario.email)
        .join(Usuario, Usuario.id == Estudiante.usuario_id)
        .order_by(Estudiante.apellidos, Estudiante.nombres)
    )
    if solo_activos:
        consulta = consulta.where(Estudiante.activo.is_(True))
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow([*COLUMNAS[:-1], "activo"])
    for estudiante, email in sesion.execute(consulta).all():
        datos = {**estudiante.model_dump(), "email": email}
        escritor.writerow(
            [_valor_csv(datos.get(c)) for c in COLUMNAS[:-1]]
            + ["si" if estudiante.activo else "no"]
        )
    return ("﻿" + salida.getvalue()).encode("utf-8")


def plantilla() -> bytes:
    ejemplo = [
        "TI",
        "1088123456",
        "María José",
        "Gómez Arango",
        "2012-05-14",
        "maria.gomez@correo.test",
        "3001234567",
        "Cra 7 # 20-15",
        "Álamos",
        "Universidad",
        "Pereira",
        "Luz Arango",
        "3109876543",
        "si",
    ]
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(COLUMNAS)
    escritor.writerow(ejemplo)
    return ("﻿" + salida.getvalue()).encode("utf-8")


def _valor_csv(valor: Any) -> str:
    if valor is None:
        return ""
    return getattr(valor, "value", None) or (
        valor.isoformat() if hasattr(valor, "isoformat") else str(valor)
    )
