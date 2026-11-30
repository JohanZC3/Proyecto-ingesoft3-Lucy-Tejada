"""Inserta en la BD los datos de prueba de datos/semilla/*.json.

Formato: un archivo por tabla, con el nombre de la tabla, que contiene una lista
de objetos. Ej.: datos/semilla/programas.json -> [{"id": 1, "nombre": "Ballet", ...}]
Los JSON se generan con scripts/generar_semilla.py.

Cada registro se valida con su modelo SQLModel (convierte fechas ISO, enums, etc.).
Los archivos se cargan en el orden de ORDEN_CARGA (respeta las llaves foráneas).

Uso:  python scripts/cargar_semilla.py
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sqlalchemy import text  # noqa: E402
from sqlmodel import Session, SQLModel  # noqa: E402

from app.base_datos import importar_modelos, motor  # noqa: E402

DIRECTORIO_SEMILLA = RAIZ / "datos" / "semilla"

# Orden de carga: primero las tablas de las que otras dependen.
ORDEN_CARGA: list[str] = [
    "usuarios",
    "educadores",
    "estudiantes",
    "consentimientos",
    "programas",
    "periodos",
    "grupos",
    "horarios_grupo",
    "matriculas",
    "sesiones_clase",
    "asistencias",
    "evaluaciones",
    # Biblioteca (Release 3.0)
    "bib_usuarios",
    "bib_materiales",
    "bib_donaciones",
    "bib_ejemplares",
    "bib_descartes",
    "bib_prestamos",
    "bib_atenciones_sala",
    "bib_consultas_referencia",
    "bib_actividades",
    "bib_inscripciones_actividad",
    "bib_asistencias_actividad",
    "bib_encuestas",
    "bib_encuesta_preguntas",
    "bib_encuesta_respuestas",
    "bib_respuesta_detalle",
]


def modelos_por_tabla() -> dict[str, type[SQLModel]]:
    importar_modelos()
    return {
        mapper.class_.__tablename__: mapper.class_
        for mapper in SQLModel._sa_registry.mappers  # noqa: SLF001
    }


def _ajustar_secuencias_postgres(sesion: Session, tablas: list[str]) -> None:
    """Los JSON traen ids explícitos; en PostgreSQL hay que avanzar las secuencias."""
    for tabla in tablas:
        sesion.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{tabla}', 'id'), "  # noqa: S608
                f"COALESCE((SELECT MAX(id) FROM {tabla}), 1))"
            )
        )


def cargar(directorio: Path = DIRECTORIO_SEMILLA) -> dict[str, int]:
    """Carga los archivos de semilla. Devuelve {tabla: registros_insertados}."""
    modelos = modelos_por_tabla()
    archivos = {p.stem: p for p in sorted(directorio.glob("*.json"))}

    sin_orden = set(archivos) - set(ORDEN_CARGA)
    if sin_orden:
        print(f"Aviso: archivos sin entrada en ORDEN_CARGA (no se cargan): {sorted(sin_orden)}")

    resumen: dict[str, int] = {}
    with Session(motor) as sesion:
        sesion.info["sin_auditoria"] = True  # la carga inicial no es una modificación de usuario
        for tabla in ORDEN_CARGA:
            if tabla not in archivos:
                continue
            if tabla not in modelos:
                raise ValueError(f"La tabla '{tabla}' no existe en los modelos.")
            registros = json.loads(archivos[tabla].read_text(encoding="utf-8"))
            sesion.add_all(modelos[tabla].model_validate(r) for r in registros)
            sesion.flush()
            resumen[tabla] = len(registros)
        if motor.dialect.name == "postgresql":
            _ajustar_secuencias_postgres(sesion, list(resumen))
        sesion.commit()
    return resumen


def main() -> None:
    resumen = cargar()
    if not resumen:
        print("No hay datos de semilla para cargar todavía.")
    for tabla, cantidad in resumen.items():
        print(f"  {tabla}: {cantidad} registros")


if __name__ == "__main__":
    main()
