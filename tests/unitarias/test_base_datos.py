"""Pruebas de base_datos.py: PRAGMAs obligatorios y transaccion_exclusiva() (sección 3.4)."""

import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.base_datos import crear_motor, transaccion_exclusiva


@pytest.fixture
def motor_temporal(tmp_path: Path) -> Engine:
    motor = crear_motor(f"sqlite:///{(tmp_path / 'tx.db').as_posix()}")
    with motor.begin() as conexion:
        conexion.execute(text("CREATE TABLE contador (id INTEGER PRIMARY KEY, valor INTEGER)"))
        conexion.execute(text("INSERT INTO contador (id, valor) VALUES (1, 0)"))
    return motor


def test_pragmas_aplicados(motor_temporal: Engine) -> None:
    with motor_temporal.connect() as conexion:
        assert conexion.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert conexion.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert conexion.execute(text("PRAGMA busy_timeout")).scalar() == 5000


def test_transaccion_exclusiva_bloquea_otros_escritores(motor_temporal: Engine) -> None:
    archivo = motor_temporal.url.database
    with Session(motor_temporal) as sesion, transaccion_exclusiva(sesion):
        # Otra conexión intenta escribir mientras la transacción exclusiva está abierta.
        otra = sqlite3.connect(archivo, timeout=0.1, isolation_level=None)
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            otra.execute("BEGIN IMMEDIATE")
        otra.close()


def test_transaccion_exclusiva_confirma_al_terminar(motor_temporal: Engine) -> None:
    with Session(motor_temporal) as sesion:
        with transaccion_exclusiva(sesion):
            sesion.execute(text("UPDATE contador SET valor = 5 WHERE id = 1"))
        assert sesion.execute(text("SELECT valor FROM contador")).scalar() == 5


def test_transaccion_exclusiva_revierte_si_hay_error(motor_temporal: Engine) -> None:
    with Session(motor_temporal) as sesion:
        with pytest.raises(RuntimeError), transaccion_exclusiva(sesion):
            sesion.execute(text("UPDATE contador SET valor = 99 WHERE id = 1"))
            raise RuntimeError("falla simulada")
        assert sesion.execute(text("SELECT valor FROM contador")).scalar() == 0


def test_transaccion_exclusiva_tras_lectura_previa(motor_temporal: Engine) -> None:
    """Simula una petición que primero lee (p. ej. el usuario autenticado)."""
    with Session(motor_temporal) as sesion:
        sesion.execute(text("SELECT valor FROM contador")).scalar()
        assert sesion.in_transaction()
        with transaccion_exclusiva(sesion):
            sesion.execute(text("UPDATE contador SET valor = 7 WHERE id = 1"))
        assert sesion.execute(text("SELECT valor FROM contador")).scalar() == 7


def test_leer_y_luego_escribir_falla_con_begin_normal(motor_temporal: Engine) -> None:
    """El problema que evita el motor de escritura: con BEGIN normal, si otra conexión
    escribe entre la lectura y la escritura, SQLite responde "database is locked"."""
    with Session(motor_temporal) as sesion:
        sesion.execute(text("SELECT valor FROM contador")).scalar()
        with motor_temporal.begin() as otra:
            otra.execute(text("UPDATE contador SET valor = 1"))
        with pytest.raises(OperationalError, match="locked"):
            sesion.execute(text("UPDATE contador SET valor = 2"))


def test_motor_de_escritura_toma_el_turno_desde_la_primera_lectura(
    motor_temporal: Engine,
) -> None:
    """Las peticiones POST/PUT/PATCH/DELETE usan BEGIN IMMEDIATE: los demás escritores
    esperan su turno (busy_timeout) en vez de provocar el error anterior."""
    escritura = motor_temporal.execution_options(lucy_escritura=True)
    with Session(escritura) as sesion:
        sesion.execute(text("SELECT valor FROM contador")).scalar()
        otra = sqlite3.connect(motor_temporal.url.database, timeout=0.1, isolation_level=None)
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            otra.execute("BEGIN IMMEDIATE")
        otra.close()
        sesion.execute(text("UPDATE contador SET valor = 2"))
        sesion.commit()
