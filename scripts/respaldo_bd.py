"""Copia de seguridad consistente de la BD SQLite (sección 3.4, regla 6).

Usa la API de respaldo de sqlite3 (`Connection.backup`), que produce una copia
coherente aunque la aplicación esté escribiendo; no copia el archivo "a ciegas".

Uso:
    python scripts/respaldo_bd.py                     # -> datos/respaldos/
    python scripts/respaldo_bd.py --destino /ruta/dir

Restaurar: detener la app y reemplazar el archivo de la BD por la copia
(ver docs/manual_administracion.md).
"""

import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from sqlalchemy.engine import make_url  # noqa: E402

from app.config import config  # noqa: E402


def respaldar(origen: Path, directorio_destino: Path) -> Path:
    if not origen.exists():
        raise FileNotFoundError(f"No existe la base de datos {origen}")
    directorio_destino.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = directorio_destino / f"{origen.stem}_{marca}.db"
    with sqlite3.connect(origen) as fuente, sqlite3.connect(destino) as copia:
        fuente.backup(copia)
    return destino


def main() -> None:
    url = make_url(config.database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        sys.exit("Este script solo respalda SQLite. En PostgreSQL use pg_dump.")
    origen = Path(url.database)

    parser = argparse.ArgumentParser(description="Respaldo de la base de datos SQLite")
    parser.add_argument("--destino", type=Path, default=origen.parent / "respaldos")
    args = parser.parse_args()

    destino = respaldar(origen, args.destino)
    print(f"Respaldo creado: {destino}")


if __name__ == "__main__":
    main()
