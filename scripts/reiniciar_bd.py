"""Borra y recrea todas las tablas y carga la semilla (sin migraciones, sección 3.4).

ADVERTENCIA: borra todos los datos. Úselo en desarrollo, pruebas y demostraciones.

Uso:
    python scripts/reiniciar_bd.py               # borra, recrea y carga semilla
    python scripts/reiniciar_bd.py --sin-semilla # solo recrea las tablas
    python scripts/reiniciar_bd.py --si-no-existe
        # solo actúa si la BD SQLite aún no existe (lo usa Docker en el primer arranque)
"""

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sqlalchemy.engine import make_url  # noqa: E402

from app.base_datos import borrar_tablas, crear_tablas, motor  # noqa: E402
from app.config import config  # noqa: E402
from scripts import cargar_semilla  # noqa: E402


def bd_sqlite_existe() -> bool:
    url = make_url(config.database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        return False
    archivo = Path(url.database)
    return archivo.exists() and archivo.stat().st_size > 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sin-semilla", action="store_true", help="No cargar datos de semilla")
    parser.add_argument("--si-no-existe", action="store_true", help="Solo si la BD no existe")
    args = parser.parse_args()

    if args.si_no_existe and bd_sqlite_existe():
        print("La base de datos ya existe; no se modifica.")
        return

    print(f"Reiniciando base de datos ({motor.url.render_as_string(hide_password=True)})...")
    borrar_tablas()
    crear_tablas()
    print("Tablas creadas.")
    if not args.sin_semilla:
        cargar_semilla.main()
    print("Listo.")


if __name__ == "__main__":
    main()
