"""Motor de plantillas Jinja2 (autoescape activo para .html, sección 11)."""

from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.config import VERSION, config
from app.paginas.menu import menu_para

DIRECTORIO_PLANTILLAS = Path(__file__).resolve().parent.parent / "templates"

plantillas = Jinja2Templates(directory=DIRECTORIO_PLANTILLAS)
plantillas.env.globals.update(
    menu_para=menu_para,
    version=VERSION,
    entorno=config.entorno,
)
