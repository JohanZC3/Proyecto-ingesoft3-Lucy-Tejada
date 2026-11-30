"""Prepara la base de datos (sin migraciones, sección 3.4).

Uso:
    python scripts/reiniciar_bd.py               # BORRA todo, recrea las tablas y carga la semilla
    python scripts/reiniciar_bd.py --sin-semilla # BORRA todo y recrea las tablas vacías
    python scripts/reiniciar_bd.py --si-vacia    # NUNCA borra: crea las tablas que falten y
                                                 # carga la semilla solo si no hay usuarios.
                                                 # Lo usan Docker y la demo en cada arranque.

ADVERTENCIA: sin --si-vacia se borran todos los datos. Úselo solo en desarrollo, pruebas
y para reiniciar la demostración.
"""

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sqlalchemy import func, select  # noqa: E402
from sqlmodel import Session  # noqa: E402

from app.base_datos import borrar_tablas, crear_tablas, motor  # noqa: E402
from app.modulos.usuarios.modelos import Usuario  # noqa: E402
from scripts import cargar_semilla  # noqa: E402


def hay_usuarios() -> bool:
    with Session(motor) as sesion:
        return sesion.execute(select(func.count()).select_from(Usuario)).scalar_one() > 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sin-semilla", action="store_true", help="No cargar datos de semilla")
    parser.add_argument(
        "--si-vacia", action="store_true", help="No borrar; sembrar solo si la BD está vacía"
    )
    # Nombre anterior de --si-vacia (se conserva por compatibilidad).
    parser.add_argument("--si-no-existe", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    destino = motor.url.render_as_string(hide_password=True)

    if args.si_vacia or args.si_no_existe:
        crear_tablas()  # solo crea las que falten; no toca datos existentes
        if hay_usuarios():
            print(f"La base de datos ({destino}) ya tiene datos; no se modifica.")
            return
        print(f"Base de datos vacía ({destino}): se cargan los datos iniciales.")
    else:
        print(f"Reiniciando base de datos ({destino})...")
        borrar_tablas()
        crear_tablas()
        print("Tablas creadas.")
    if not args.sin_semilla:
        cargar_semilla.main()
    print("Listo.")


if __name__ == "__main__":
    main()
