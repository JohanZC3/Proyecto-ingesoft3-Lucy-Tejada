"""Configuración común de pytest.

Las pruebas usan una BD SQLite temporal, distinta de la de desarrollo (sección 10),
que se vacía y recrea antes de cada prueba. Las variables de entorno se fijan ANTES
de importar la app, porque la configuración y el motor de BD se crean al importar.
"""

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

_DIR_PRUEBAS = Path(tempfile.mkdtemp(prefix="lucy_tejada_pruebas_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_DIR_PRUEBAS / 'pruebas.db').as_posix()}"
os.environ["ENTORNO"] = "pruebas"
os.environ["LIMITE_PETICIONES_HABILITADO"] = "false"
os.environ["BCRYPT_RONDAS"] = "4"  # solo en pruebas, para que sean rápidas

from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session  # noqa: E402

from app.base_datos import borrar_tablas, crear_tablas, motor  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def directorio_pruebas() -> Path:
    return _DIR_PRUEBAS


@pytest.fixture(autouse=True)
def bd_limpia() -> Iterator[None]:
    borrar_tablas()
    crear_tablas()
    yield


@pytest.fixture
def sesion() -> Iterator[Session]:
    with Session(motor, expire_on_commit=False) as s:
        yield s


@pytest.fixture
def cliente() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c
