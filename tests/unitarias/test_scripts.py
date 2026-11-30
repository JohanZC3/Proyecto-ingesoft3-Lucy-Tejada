"""Pruebas de los scripts de mantenimiento."""

import sqlite3
from pathlib import Path

from scripts.respaldo_bd import respaldar


def test_respaldo_crea_copia_consistente(tmp_path: Path) -> None:
    origen = tmp_path / "original.db"
    with sqlite3.connect(origen) as conexion:
        conexion.execute("CREATE TABLE t (x INTEGER)")
        conexion.execute("INSERT INTO t VALUES (42)")

    copia = respaldar(origen, tmp_path / "respaldos")

    assert copia.exists()
    with sqlite3.connect(copia) as conexion:
        assert conexion.execute("SELECT x FROM t").fetchone() == (42,)
