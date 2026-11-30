"""Rutas de páginas (HTML). Se protegen igual que la API (sección 3.3).

Las páginas solo entregan la estructura; los datos se cargan desde el navegador con
fetch a /api/v1 (static/js/api.js), así no se duplica la lógica de negocio.
"""

from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.errores import ErrorNoAutenticado, ErrorNoAutorizado, ErrorNoEncontrado
from app.modulos.usuarios.modelos import Rol, Usuario
from app.paginas.menu import PAGINA_INICIAL_POR_ROL
from app.paginas.plantillas import plantillas
from app.seguridad import usuario_opcional

router = APIRouter(include_in_schema=False)


def pagina_para(*roles: Rol, permitir_clave_temporal: bool = False) -> Callable[..., Usuario]:
    """Dependencia de página: exige sesión, clave ya cambiada (RN-03) y rol.

    Sin sesión -> redirige a /login; con clave temporal -> a /cambiar-clave
    (ver errores._pagina_error). El administrador puede ver todo.
    """

    def _dependencia(
        usuario: Annotated[Usuario | None, Depends(usuario_opcional)],
    ) -> Usuario:
        if usuario is None:
            raise ErrorNoAutenticado("Debe iniciar sesión.")
        if usuario.debe_cambiar_clave and not permitir_clave_temporal:
            raise ErrorNoAutorizado("Debe cambiar su clave.", codigo="debe_cambiar_clave")
        if roles and usuario.rol != Rol.administrador and usuario.rol not in roles:
            raise ErrorNoAutorizado("No tiene permisos para ver esta página.")
        return usuario

    return _dependencia


UsuarioOpcional = Annotated[Usuario | None, Depends(usuario_opcional)]
Administrador = Annotated[Usuario, Depends(pagina_para(Rol.administrador))]
Educador = Annotated[Usuario, Depends(pagina_para(Rol.educador))]
Estudiante = Annotated[Usuario, Depends(pagina_para(Rol.estudiante))]
Bibliotecario = Annotated[Usuario, Depends(pagina_para(Rol.bibliotecario))]


def render(
    request: Request, plantilla: str, usuario: Usuario | None, **contexto: Any
) -> HTMLResponse:
    return plantillas.TemplateResponse(request, plantilla, {"usuario": usuario, **contexto})


# ---------------------------------------------------------------- públicas


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request, usuario: UsuarioOpcional) -> HTMLResponse:
    panel = PAGINA_INICIAL_POR_ROL.get(usuario.rol) if usuario else None
    return render(request, "inicio.html", usuario, panel=panel)


@router.get("/estado", response_class=HTMLResponse)
def estado(request: Request, usuario: UsuarioOpcional) -> HTMLResponse:
    """Página de ejemplo: consulta GET /api/v1/salud con fetch."""
    return render(request, "estado.html", usuario)


@router.get("/login", response_class=HTMLResponse)
def login(request: Request) -> HTMLResponse:
    return render(request, "auth/login.html", None)


@router.get("/cambiar-clave", response_class=HTMLResponse)
def cambiar_clave(
    request: Request,
    usuario: Annotated[Usuario, Depends(pagina_para(permitir_clave_temporal=True))],
) -> HTMLResponse:
    return render(request, "auth/cambiar_clave.html", usuario)


@router.get("/panel")
def panel(usuario: Annotated[Usuario, Depends(pagina_para())]) -> Response:
    """Lleva a cada usuario a la página inicial de su rol."""
    return RedirectResponse(PAGINA_INICIAL_POR_ROL.get(usuario.rol, "/"), status_code=303)


# ---------------------------------------------------------------- administrador


@router.get("/admin/estudiantes", response_class=HTMLResponse)
def admin_estudiantes(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/estudiantes.html", usuario)


@router.get("/admin/educadores", response_class=HTMLResponse)
def admin_educadores(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/educadores.html", usuario)


@router.get("/admin/programas", response_class=HTMLResponse)
def admin_programas(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/programas.html", usuario)


@router.get("/admin/grupos", response_class=HTMLResponse)
def admin_grupos(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/grupos.html", usuario)


@router.get("/admin/usuarios", response_class=HTMLResponse)
def admin_usuarios(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/usuarios.html", usuario)


@router.get("/admin/dashboard", response_class=HTMLResponse)
def admin_dashboard(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/dashboard.html", usuario)


@router.get("/admin/reportes", response_class=HTMLResponse)
def admin_reportes(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/reportes.html", usuario)


@router.get("/admin/auditoria", response_class=HTMLResponse)
def admin_auditoria(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/auditoria.html", usuario)


@router.get("/admin/integracion", response_class=HTMLResponse)
def admin_integracion(request: Request, usuario: Administrador) -> HTMLResponse:
    return render(request, "admin/integracion.html", usuario)


# ---------------------------------------------------------------- educador


@router.get("/educador/grupos", response_class=HTMLResponse)
def educador_grupos(request: Request, usuario: Educador) -> HTMLResponse:
    return render(request, "educador/grupos.html", usuario)


@router.get("/educador/grupos/{grupo_id:int}", response_class=HTMLResponse)
def educador_grupo(request: Request, grupo_id: int, usuario: Educador) -> HTMLResponse:
    """La pertenencia del grupo la valida la API en cada llamada (RN-06)."""
    return render(request, "educador/grupo.html", usuario, grupo_id=grupo_id)


# ---------------------------------------------------------------- estudiante


@router.get("/estudiante/inscripcion", response_class=HTMLResponse)
def estudiante_inscripcion(request: Request, usuario: Estudiante) -> HTMLResponse:
    return render(request, "estudiante/inscripcion.html", usuario)


@router.get("/estudiante/horario", response_class=HTMLResponse)
def estudiante_horario(request: Request, usuario: Estudiante) -> HTMLResponse:
    return render(request, "estudiante/horario.html", usuario)


@router.get("/estudiante/progreso", response_class=HTMLResponse)
def estudiante_progreso(request: Request, usuario: Estudiante) -> HTMLResponse:
    return render(request, "estudiante/progreso.html", usuario)


@router.get("/estudiante/datos", response_class=HTMLResponse)
def estudiante_datos(request: Request, usuario: Estudiante) -> HTMLResponse:
    return render(request, "estudiante/datos.html", usuario)


# ---------------------------------------------------------------- biblioteca (Release 3.0)


@router.get("/biblioteca/catalogo", response_class=HTMLResponse)
def biblioteca_catalogo(request: Request, usuario: UsuarioOpcional) -> HTMLResponse:
    """Público, sin login (CAR-14)."""
    return render(request, "biblioteca/catalogo.html", usuario)


@router.get("/biblioteca/encuestas/{encuesta_id:int}/responder", response_class=HTMLResponse)
def biblioteca_encuesta_publica(
    request: Request, encuesta_id: int, usuario: UsuarioOpcional
) -> HTMLResponse:
    """Enlace público y anónimo para responder una encuesta (CAR-19, S-6)."""
    return render(request, "biblioteca/responder_encuesta.html", usuario, encuesta_id=encuesta_id)


PAGINAS_BIBLIOTECA = {
    "prestamos": "biblioteca/prestamos.html",
    "lectores": "biblioteca/lectores.html",
    "inventario": "biblioteca/inventario.html",
    "actividades": "biblioteca/actividades.html",
    "referencia": "biblioteca/referencia.html",
    "encuestas": "biblioteca/encuestas.html",
    "informes": "biblioteca/informes.html",
}


@router.get("/biblioteca/{pagina}", response_class=HTMLResponse)
def biblioteca_gestion(request: Request, pagina: str, usuario: Bibliotecario) -> HTMLResponse:
    """Páginas de gestión de la biblioteca (bibliotecario o administrador)."""
    plantilla = PAGINAS_BIBLIOTECA.get(pagina)
    if plantilla is None:
        raise ErrorNoEncontrado("La página no existe.")
    return render(request, plantilla, usuario)
