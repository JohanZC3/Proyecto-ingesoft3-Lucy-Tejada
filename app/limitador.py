"""Límite de peticiones con slowapi (sección 11).

Límite general para toda la app y uno más estricto que se aplicará en /auth/*
con el decorador `@limitador.limit(config.limite_peticiones_auth)` (Release 1.0).
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import config

limitador = Limiter(
    key_func=get_remote_address,
    default_limits=[config.limite_peticiones_defecto],
    enabled=config.limite_peticiones_habilitado,
)
