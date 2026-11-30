"""Menú de navegación por rol (sección 5).

La barra de base.html se arma con `menu_para(usuario)`.
"""

from typing import Any, NamedTuple


class ItemMenu(NamedTuple):
    texto: str
    url: str = ""
    hijos: tuple["ItemMenu", ...] = ()  # si tiene hijos, se muestra como menú desplegable


MENU_PUBLICO: list[ItemMenu] = [
    ItemMenu("Inicio", "/"),
    ItemMenu("Ingresar", "/login"),
]

MENU_POR_ROL: dict[str, list[ItemMenu]] = {
    "estudiante": [
        ItemMenu("Inscripción", "/estudiante/inscripcion"),
        ItemMenu("Mi horario", "/estudiante/horario"),
        ItemMenu("Mi progreso", "/estudiante/progreso"),
        ItemMenu("Mis datos", "/estudiante/datos"),
    ],
    "educador": [
        ItemMenu("Mis grupos", "/educador/grupos"),
    ],
    "administrador": [
        ItemMenu(
            "Académico",
            hijos=(
                ItemMenu("Estudiantes", "/admin/estudiantes"),
                ItemMenu("Educadores", "/admin/educadores"),
                ItemMenu("Programas y períodos", "/admin/programas"),
                ItemMenu("Grupos y horarios", "/admin/grupos"),
            ),
        ),
        ItemMenu(
            "Informes",
            hijos=(
                ItemMenu("Dashboard", "/admin/dashboard"),
                ItemMenu("Reportes", "/admin/reportes"),
            ),
        ),
        ItemMenu(
            "Sistema",
            hijos=(
                ItemMenu("Cuentas", "/admin/usuarios"),
                ItemMenu("Auditoría", "/admin/auditoria"),
                ItemMenu("Integración Alcaldía", "/admin/integracion"),
            ),
        ),
    ],
    # Release 3.0
    "bibliotecario": [],
}

PAGINA_INICIAL_POR_ROL: dict[str, str] = {
    "estudiante": "/estudiante/inscripcion",
    "educador": "/educador/grupos",
    "administrador": "/admin/dashboard",
    "bibliotecario": "/",
}


def menu_para(usuario: Any | None) -> list[ItemMenu]:
    """Devuelve el menú según el rol del usuario (o el público si no hay sesión)."""
    if not usuario:  # None o variable no definida en la plantilla
        return MENU_PUBLICO
    if getattr(usuario, "debe_cambiar_clave", False):
        return []
    return MENU_POR_ROL.get(getattr(usuario, "rol", ""), [])
