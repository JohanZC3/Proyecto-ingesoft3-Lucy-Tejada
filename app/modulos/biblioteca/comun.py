"""Piezas compartidas del módulo Biblioteca."""

from datetime import date

from app.comun import edad_en
from app.modulos.biblioteca.usuarios_biblioteca.modelos import CategoriaLector

# RN-11: categoría del lector según su edad (supuesto S-25: límites 0-11, 12-17, 18+).
EDAD_JUVENIL = 12
EDAD_ADULTO = 18


def categoria_por_edad(fecha_nacimiento: date, hoy: date | None = None) -> CategoriaLector:
    edad = edad_en(fecha_nacimiento, hoy)
    if edad < EDAD_JUVENIL:
        return CategoriaLector.infantil
    if edad < EDAD_ADULTO:
        return CategoriaLector.juvenil
    return CategoriaLector.adulto
