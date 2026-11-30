"""Funciones para crear datos de prueba directamente en la BD."""

from datetime import date, time, timedelta
from itertools import count

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.modulos.educadores.modelos import Educador
from app.modulos.estudiantes.modelos import Estudiante, TipoDocumento
from app.modulos.programas.modelos import (
    Area,
    EstadoGrupo,
    Grupo,
    HorarioGrupo,
    Periodo,
    Programa,
)
from app.modulos.usuarios.modelos import Rol, Usuario
from app.seguridad import hash_clave

CLAVE = "Clave2026"
_secuencia = count(1)


def crear_usuario(
    sesion: Session,
    rol: Rol,
    email: str | None = None,
    clave: str = CLAVE,
    debe_cambiar: bool = False,
) -> Usuario:
    n = next(_secuencia)
    usuario = Usuario(
        email=email or f"{rol}{n}@prueba.test",
        rol=rol,
        password_hash=hash_clave(clave),
        debe_cambiar_clave=debe_cambiar,
    )
    sesion.add(usuario)
    sesion.commit()
    return usuario


def crear_estudiante(sesion: Session, **kwargs: object) -> Estudiante:
    usuario = crear_usuario(sesion, Rol.estudiante, **kwargs)  # type: ignore[arg-type]
    estudiante = Estudiante(
        usuario_id=usuario.id,
        tipo_documento=TipoDocumento.CC,
        numero_documento=f"10{usuario.id:08d}",
        nombres=f"Estudiante{usuario.id}",
        apellidos="Prueba",
        fecha_nacimiento=date(2000, 1, 1),
    )
    sesion.add(estudiante)
    sesion.commit()
    return estudiante


def crear_educador(sesion: Session, **kwargs: object) -> Educador:
    usuario = crear_usuario(sesion, Rol.educador, **kwargs)  # type: ignore[arg-type]
    educador = Educador(
        usuario_id=usuario.id,
        tipo_documento=TipoDocumento.CC,
        numero_documento=f"20{usuario.id:08d}",
        nombres=f"Educador{usuario.id}",
        apellidos="Prueba",
    )
    sesion.add(educador)
    sesion.commit()
    return educador


def crear_periodo(sesion: Session, activo: bool = True) -> Periodo:
    hoy = date.today()
    periodo = Periodo(
        nombre=f"Periodo {next(_secuencia)}",
        fecha_inicio=hoy - timedelta(days=30),
        fecha_fin=hoy + timedelta(days=90),
        activo=activo,
    )
    sesion.add(periodo)
    sesion.commit()
    return periodo


def crear_grupo(
    sesion: Session,
    *,
    periodo: Periodo | None = None,
    educador: Educador | None = None,
    cupo: int = 10,
    estado: EstadoGrupo = EstadoGrupo.abierto,
    horarios: list[tuple[int, str, str]] | None = None,
) -> Grupo:
    """horarios: lista de (dia_semana, "HH:MM", "HH:MM"). Por defecto lunes 08:00-10:00."""
    programa = Programa(nombre=f"Programa {next(_secuencia)}", area=Area.danza)
    sesion.add(programa)
    periodo = periodo or crear_periodo(sesion)
    sesion.commit()
    grupo = Grupo(
        programa_id=programa.id,
        periodo_id=periodo.id,
        educador_id=educador.id if educador else None,
        nombre=f"Grupo {next(_secuencia)}",
        salon="Salón 1",
        cupo_maximo=cupo,
        estado=estado,
    )
    sesion.add(grupo)
    sesion.commit()
    for dia, inicio, fin in horarios if horarios is not None else [(1, "08:00", "10:00")]:
        sesion.add(
            HorarioGrupo(
                grupo_id=grupo.id,
                dia_semana=dia,
                hora_inicio=time.fromisoformat(inicio),
                hora_fin=time.fromisoformat(fin),
            )
        )
    sesion.commit()
    return grupo


def iniciar_sesion(cliente: TestClient, email: str, clave: str = CLAVE) -> dict[str, str]:
    """Inicia sesión y devuelve la cabecera Bearer. Limpia las cookies del cliente
    para que cada petición use solo el token indicado (permite alternar usuarios)."""
    respuesta = cliente.post("/api/v1/auth/login", json={"email": email, "clave": clave})
    assert respuesta.status_code == 200, respuesta.text
    cliente.cookies.clear()
    return {"Authorization": f"Bearer {respuesta.json()['token_acceso']}"}


def email_de(sesion: Session, perfil: Estudiante | Educador) -> str:
    email = sesion.get(Usuario, perfil.usuario_id).email
    sesion.rollback()  # no deja abierta una transacción de lectura (ver base_datos.py)
    return email


# ---------------------------------------------------------------- biblioteca


def crear_lector(
    sesion: Session, *, fecha_nacimiento: date = date(1995, 5, 5), activo: bool = True
):  # noqa: ANN201
    from app.modulos.biblioteca.comun import categoria_por_edad
    from app.modulos.biblioteca.usuarios_biblioteca.modelos import LectorBiblioteca

    n = next(_secuencia)
    lector = LectorBiblioteca(
        tipo_documento=TipoDocumento.CC,
        numero_documento=f"30{n:08d}",
        nombres=f"Lector{n}",
        apellidos="Prueba",
        fecha_nacimiento=fecha_nacimiento,
        categoria=categoria_por_edad(fecha_nacimiento),
        nombre_acudiente="Acudiente",
        telefono_acudiente="3000000000",
        activo=activo,
    )
    sesion.add(lector)
    sesion.commit()
    return lector


def crear_material(sesion: Session, ejemplares: int = 1, titulo: str | None = None):  # noqa: ANN201
    """Devuelve (material, [ejemplares])."""
    from app.modulos.biblioteca.inventario.modelos import Material
    from app.modulos.biblioteca.inventario.servicio import crear_ejemplares

    material = Material(
        titulo=titulo or f"Libro {next(_secuencia)}", autor="Autora Prueba", categoria="Novela"
    )
    sesion.add(material)
    sesion.flush()
    copias = crear_ejemplares(sesion, material.id, ejemplares, ubicacion="Estante 1")
    sesion.commit()
    return material, copias
