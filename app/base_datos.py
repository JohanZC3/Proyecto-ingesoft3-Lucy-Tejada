"""Acceso a la base de datos (decisión D-1: SQLite; compatible con PostgreSQL).

- `motor`: engine de SQLAlchemy creado a partir de DATABASE_URL.
- PRAGMAs obligatorios en cada conexión SQLite (WAL, foreign_keys, busy_timeout).
- `obtener_sesion()`: dependencia FastAPI, una sesión por petición.
- `transaccion_exclusiva()`: transacción que bloquea a otros escritores. Se usa en
  inscripciones (RN-04), préstamos/devoluciones (RN-12), donaciones (RN-14) e
  inscripción a actividades (RN-15).
- `ModeloBase`: campos comunes id, creado_en, actualizado_en.
"""

import importlib
import pkgutil
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path

from fastapi import Request
from sqlalchemy import event, text
from sqlalchemy.engine import Engine, make_url
from sqlmodel import Field, Session, SQLModel, create_engine

from app.config import config


def ahora() -> datetime:
    """Fecha y hora actual en UTC, con zona horaria.

    SQLModel guarda los campos `datetime` en UTC y los devuelve con zona horaria
    (también en SQLite), así todas las comparaciones de fechas son consistentes.
    """
    return datetime.now(UTC)


class ModeloBase(SQLModel):
    """Campos que llevan todas las tablas (sección 6)."""

    id: int | None = Field(default=None, primary_key=True)
    creado_en: datetime = Field(default_factory=ahora, nullable=False)
    actualizado_en: datetime = Field(
        default_factory=ahora, sa_column_kwargs={"onupdate": ahora}, nullable=False
    )


# Opción de ejecución que marca las conexiones de peticiones que escriben.
OPCION_ESCRITURA = "lucy_escritura"
METODOS_ESCRITURA = {"POST", "PUT", "PATCH", "DELETE"}

# Indica (por hilo/petición) si el próximo BEGIN debe ser "BEGIN IMMEDIATE".
_begin_inmediato: ContextVar[bool] = ContextVar("_begin_inmediato", default=False)


def es_sqlite(motor: Engine) -> bool:
    return motor.dialect.name == "sqlite"


def _configurar_sqlite(motor: Engine) -> None:
    """Registra los eventos que aplican los PRAGMA y controlan el BEGIN en SQLite.

    El driver sqlite3 de Python inicia transacciones a su manera; lo desactivamos
    (isolation_level=None) y emitimos nosotros el BEGIN, para poder pedir
    BEGIN IMMEDIATE cuando se necesita exclusividad de escritura.
    """

    @event.listens_for(motor, "connect")
    def _al_conectar(conexion_dbapi, _registro) -> None:
        conexion_dbapi.isolation_level = None
        cursor = conexion_dbapi.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.close()

    @event.listens_for(motor, "begin")
    def _al_iniciar(conexion) -> None:
        inmediato = _begin_inmediato.get() or conexion.get_execution_options().get(
            OPCION_ESCRITURA, False
        )
        conexion.exec_driver_sql("BEGIN IMMEDIATE" if inmediato else "BEGIN")


def crear_motor(url: str) -> Engine:
    url_obj = make_url(url)
    argumentos: dict = {}
    if url_obj.get_backend_name() == "sqlite":
        # La misma conexión puede usarse desde los hilos del servidor.
        argumentos["connect_args"] = {"check_same_thread": False}
        if url_obj.database and url_obj.database != ":memory:":
            Path(url_obj.database).parent.mkdir(parents=True, exist_ok=True)
    motor = create_engine(url, echo=config.mostrar_sql, **argumentos)
    if es_sqlite(motor):
        _configurar_sqlite(motor)
    return motor


motor = crear_motor(config.database_url)
# Mismo motor (mismo pool de conexiones), pero sus transacciones empiezan con
# BEGIN IMMEDIATE en SQLite. Ver obtener_sesion().
motor_escritura = motor.execution_options(**{OPCION_ESCRITURA: True})


def obtener_sesion(request: Request) -> Iterator[Session]:
    """Dependencia FastAPI: una sesión por petición, cerrada al final.

    Peticiones que modifican datos (POST/PUT/PATCH/DELETE) usan `motor_escritura`:
    en SQLite su transacción toma el turno de escritura desde el inicio. Así, si el
    servicio lee y luego escribe, no falla con "database is locked" cuando otra
    petición escribió entre medio (una transacción de lectura de SQLite no puede
    convertirse en escritura si su foto de los datos ya quedó vieja). Los GET
    usan el motor normal y leen en paralelo (modo WAL).
    """
    bind = motor_escritura if request.method in METODOS_ESCRITURA else motor
    with Session(bind, expire_on_commit=False) as sesion:
        sesion.info["ip"] = request.client.host if request.client else None  # auditoría
        yield sesion


def liberar_turno_escritura(sesion: Session) -> None:
    """Cierra la transacción actual (sin cambios pendientes) para soltar el turno de
    escritura de SQLite antes de un trabajo lento de CPU, como calcular un hash bcrypt.

    Regla: nunca hacer trabajo pesado mientras se tiene el turno de escritura; las demás
    peticiones que escriben esperarían y, con carga, fallarían con "database is locked".
    """
    if sesion.in_transaction():
        sesion.commit()


@contextmanager
def transaccion_exclusiva(sesion: Session) -> Iterator[Session]:
    """Ejecuta el bloque dentro de una transacción con bloqueo de escritura.

    - SQLite: emite `BEGIN IMMEDIATE`; ningún otro escritor puede entrar hasta el
      COMMIT, así "validar cupo + insertar" es atómico (evita sobrecupo).
    - PostgreSQL: transacción normal; los servicios deben leer las filas críticas
      con `.with_for_update()` (bloqueo de fila). En SQLite ese FOR UPDATE se ignora.

    Si la sesión ya tenía una transacción abierta (p. ej. lecturas de la
    autenticación), se confirma antes para poder iniciar la exclusiva.
    Hace COMMIT al salir sin errores y ROLLBACK si ocurre una excepción.
    """
    if sesion.in_transaction():
        sesion.commit()
    token = _begin_inmediato.set(True)
    try:
        with sesion.begin():
            sesion.connection()  # fuerza el BEGIN (IMMEDIATE) ahora mismo
            _begin_inmediato.reset(token)
            token = None
            yield sesion
    finally:
        if token is not None:
            _begin_inmediato.reset(token)


def importar_modelos() -> None:
    """Importa todos los `modelos.py` de app/modulos para registrar sus tablas."""
    import app.modulos as paquete

    for info in pkgutil.walk_packages(paquete.__path__, prefix="app.modulos."):
        if info.name.endswith(".modelos"):
            importlib.import_module(info.name)
    # Auditoría automática de cambios (CAR-10): se registra junto con los modelos.
    importlib.import_module("app.modulos.auditoria.automatica")


def crear_tablas(motor_bd: Engine = motor) -> None:
    importar_modelos()
    SQLModel.metadata.create_all(motor_bd)


def borrar_tablas(motor_bd: Engine = motor) -> None:
    importar_modelos()
    SQLModel.metadata.drop_all(motor_bd)


def verificar_conexion(motor_bd: Engine = motor) -> bool:
    try:
        with motor_bd.connect() as conexion:
            conexion.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


__all__ = [
    "ModeloBase",
    "ahora",
    "crear_motor",
    "crear_tablas",
    "borrar_tablas",
    "motor",
    "obtener_sesion",
    "transaccion_exclusiva",
    "verificar_conexion",
]
