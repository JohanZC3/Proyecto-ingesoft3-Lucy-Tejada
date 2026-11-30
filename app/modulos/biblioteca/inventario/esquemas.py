from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.comun import TextoCorto, TextoLargo, TextoOpcional
from app.modulos.biblioteca.inventario.modelos import EstadoEjemplar, OrigenEjemplar, TipoMaterial


class MaterialBase(BaseModel):
    titulo: TextoCorto = Field(examples=["Cien años de soledad"])
    autor: TextoOpcional = Field(default=None, examples=["Gabriel García Márquez"])
    isbn: TextoOpcional = Field(default=None, examples=["9789588886000"])
    editorial: TextoOpcional = None
    anio: int | None = Field(default=None, ge=1400, le=2100)
    clasificacion: TextoOpcional = Field(default=None, examples=["863"], description="Ej. Dewey")
    categoria: TextoCorto = Field(examples=["Literatura colombiana"])
    tipo: TipoMaterial = TipoMaterial.libro
    descripcion: TextoLargo = None


class MaterialCrear(MaterialBase):
    ejemplares: int = Field(default=1, ge=0, le=50, description="Ejemplares a ingresar (compra)")
    ubicacion: TextoOpcional = Field(default=None, examples=["Estante 4B"])


class MaterialActualizar(BaseModel):
    titulo: TextoCorto | None = None
    autor: TextoOpcional = None
    isbn: TextoOpcional = None
    editorial: TextoOpcional = None
    anio: int | None = Field(default=None, ge=1400, le=2100)
    clasificacion: TextoOpcional = None
    categoria: TextoCorto | None = None
    tipo: TipoMaterial | None = None
    descripcion: TextoLargo = None


class EjemplarLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    material_id: int
    codigo_inventario: str
    estado: EstadoEjemplar
    origen: OrigenEjemplar
    donacion_id: int | None
    ubicacion: str | None


class MaterialLeer(MaterialBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    activo: bool
    total_ejemplares: int = 0
    disponibles: int = 0


class MaterialDetalle(MaterialLeer):
    ejemplares_detalle: list[EjemplarLeer] = []


class EjemplaresCrear(BaseModel):
    cantidad: int = Field(ge=1, le=50)
    ubicacion: TextoOpcional = None


class CambioEstado(BaseModel):
    """Solo cambios manuales; prestado/descartado tienen su propio flujo."""

    estado: Literal[EstadoEjemplar.disponible, EstadoEjemplar.en_reparacion]


class DescarteCrear(BaseModel):
    motivo: TextoCorto = Field(examples=["Deterioro irreparable por humedad"])  # RN-13


class ItemDonacion(BaseModel):
    material_id: int | None = Field(default=None, description="Material existente…")
    material: MaterialBase | None = Field(default=None, description="…o datos de uno nuevo")
    cantidad: int = Field(default=1, ge=1, le=50)
    ubicacion: TextoOpcional = None

    @model_validator(mode="after")
    def _uno_u_otro(self) -> "ItemDonacion":
        if (self.material_id is None) == (self.material is None):
            raise ValueError("Indique material_id o los datos de un material nuevo (solo uno)")
        return self


class DonacionCrear(BaseModel):
    donante: TextoCorto = Field(examples=["Fundación Leer es Volar"])
    fecha: date = Field(default_factory=date.today)
    observaciones: TextoLargo = None
    items: list[ItemDonacion] = Field(min_length=1, max_length=100)


class DonacionLeer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    donante: str
    fecha: date
    observaciones: str | None
    ejemplares: int = 0
