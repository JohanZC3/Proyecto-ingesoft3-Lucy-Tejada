"""Configuración centralizada: se lee de variables de entorno / archivo .env.

Nada queda "quemado" en el código: los valores de negocio configurables
(por ejemplo el plazo de préstamo, RN-12 / S-3) viven aquí.
"""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

VERSION = "3.0.0"


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- General ---
    entorno: Literal["local", "staging", "produccion", "pruebas"] = "local"
    nivel_log: str = "INFO"

    # --- Base de datos (sección 3.4) ---
    database_url: str = "sqlite:///datos/lucy_tejada.db"
    mostrar_sql: bool = False

    # --- Seguridad (Release 1.0 usará estos valores) ---
    secreto_jwt: str = "cambiar-este-secreto-en-produccion-con-32-caracteres-o-mas"
    bcrypt_rondas: int = 12  # costo >= 10 (sección 11); las pruebas usan 4 por velocidad
    version_politica_datos: str = "1.0"  # Ley 1581 de 2012: versión del aviso aceptado
    max_intentos_login: int = 5  # RN-09
    minutos_bloqueo_login: int = 15  # RN-09
    minutos_token_acceso: int = 15
    dias_refresh_token: int = 7
    cookie_segura: bool = False  # True en staging/produccion (HTTPS)
    cors_origenes: list[str] = ["http://localhost:8000", "http://127.0.0.1:8000"]

    # --- Límite de peticiones (slowapi) ---
    limite_peticiones_habilitado: bool = True
    limite_peticiones_defecto: str = "1000/minute"
    limite_peticiones_auth: str = "10/minute"

    # --- Biblioteca (RN-12, supuesto S-3: validar con el Jefe de la Biblioteca) ---
    prestamo_plazo_dias: int = 8
    prestamo_max_simultaneos: int = 3

    @model_validator(mode="after")
    def _seguridad_en_servidores(self) -> "Configuracion":
        """En staging/producción no se permite arrancar con valores inseguros (sección 11)."""
        if self.entorno in ("staging", "produccion"):
            if self.secreto_jwt.startswith("cambiar-este-secreto") or len(self.secreto_jwt) < 32:
                raise ValueError(
                    "SECRETO_JWT debe cambiarse por un valor aleatorio de 32+ caracteres."
                )
            if not self.cookie_segura:
                raise ValueError("COOKIE_SEGURA debe ser true en staging/produccion (HTTPS).")
        return self


@lru_cache
def obtener_configuracion() -> Configuracion:
    return Configuracion()


config = obtener_configuracion()
