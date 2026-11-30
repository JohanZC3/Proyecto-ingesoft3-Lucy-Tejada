"""Pruebas end-to-end: levantan la app real (Uvicorn) con una BD temporal cargada con
la semilla y la recorren con un navegador (pytest-playwright).

Ejecutar:  playwright install chromium   (una sola vez)
           pytest -m e2e
"""

import os
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import bcrypt
import pytest

RAIZ = Path(__file__).resolve().parents[2]


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def bd_e2e(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("e2e") / "e2e.db"


@pytest.fixture(scope="session")
def servidor(bd_e2e: Path) -> Iterator[str]:
    puerto = _puerto_libre()
    entorno = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{bd_e2e.as_posix()}",
        "ENTORNO": "pruebas",
        "LIMITE_PETICIONES_HABILITADO": "false",
        "CORS_ORIGENES": f'["http://127.0.0.1:{puerto}"]',
    }
    subprocess.run(
        [sys.executable, "scripts/reiniciar_bd.py"],
        cwd=RAIZ,
        env=entorno,
        check=True,
        capture_output=True,
    )
    proceso = subprocess.Popen(  # noqa: S603
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(puerto)],
        cwd=RAIZ,
        env=entorno,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{puerto}"
    for _ in range(50):
        try:
            urllib.request.urlopen(f"{url}/api/v1/salud")  # noqa: S310
            break
        except OSError:
            time.sleep(0.2)
    yield url
    proceso.terminate()
    proceso.wait(timeout=10)


@pytest.fixture
def estudiante_nuevo(bd_e2e: Path) -> tuple[str, str]:
    """Deja a estudiante150 (semilla) como recién creado: clave temporal y sin matrículas."""
    clave = "Temporal2026"
    with sqlite3.connect(bd_e2e) as c:
        c.execute(
            "UPDATE usuarios SET password_hash=?, debe_cambiar_clave=1, intentos_fallidos=0,"
            " bloqueado_hasta=NULL WHERE email='estudiante150@lucytejada.test'",
            (bcrypt.hashpw(clave.encode(), bcrypt.gensalt(4)).decode(),),
        )
        c.execute("DELETE FROM matriculas WHERE estudiante_id=150")
    return "estudiante150@lucytejada.test", clave
