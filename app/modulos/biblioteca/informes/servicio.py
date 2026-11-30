"""Informe de gestión de la biblioteca [CAR-19] y datos del dashboard de biblioteca [CAR-08].

El informe cubre (plan, Release 3.0, tarea 8): préstamos del período, material más
prestado, usuarios nuevos, asistentes a actividades, atenciones en sala, movimiento de
inventario y resultados de encuestas. Todas las agregaciones se hacen en SQL.
Las fechas se interpretan en UTC (límite inclusivo en ambos extremos).
"""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import Integer, Select, case, cast, extract, func, select
from sqlmodel import Session

from app.modulos.biblioteca.actividades.modelos import (
    Actividad,
    AsistenciaActividad,
    InscripcionActividad,
)
from app.modulos.biblioteca.catalogo.modelos import ConsultaReferencia
from app.modulos.biblioteca.encuestas.modelos import (
    Encuesta,
    PreguntaEncuesta,
    RespuestaDetalle,
    RespuestaEncuesta,
    TipoPregunta,
)
from app.modulos.biblioteca.inventario.modelos import (
    Descarte,
    Ejemplar,
    EstadoEjemplar,
    Material,
    OrigenEjemplar,
)
from app.modulos.biblioteca.prestamos.modelos import EstadoPrestamo, Prestamo
from app.modulos.biblioteca.usuarios_biblioteca.modelos import AtencionSala, LectorBiblioteca
from app.modulos.reportes.dashboards import en_cache

ETIQUETAS_TIPO_ACTIVIDAD = {
    "taller": "Taller",
    "promocion_lectura": "Promoción de lectura",
    "sala_infantil": "Sala infantil",
    "extension": "Extensión",
}
ETIQUETAS_ATENCION = {
    "lectura_asistida": "Lectura asistida",
    "audiolibro": "Audiolibro",
    "braille": "Braille",
    "tecnologia_adaptada": "Tecnología adaptada",
    "orientacion": "Orientación",
    "otra": "Otra",
}


def _rango(desde: date, hasta: date) -> tuple[datetime, datetime]:
    return datetime.combine(desde, time.min, UTC), datetime.combine(
        hasta + timedelta(days=1), time.min, UTC
    )


def _entre(columna: Any, desde: date, hasta: date) -> Any:
    inicio, fin = _rango(desde, hasta)
    return (columna >= inicio) & (columna < fin)


def _contar(sesion: Session, consulta: Select) -> int:
    return sesion.execute(consulta).scalar_one() or 0


def _texto(valor: Any) -> str:
    return getattr(valor, "value", valor)


def secciones_informe(sesion: Session, desde: date, hasta: date) -> list[dict[str, Any]]:
    en_periodo = _entre(Prestamo.fecha_prestamo, desde, hasta)

    # ---- Resumen
    prestamos = _contar(sesion, select(func.count()).where(en_periodo))
    devoluciones = _contar(
        sesion, select(func.count()).where(_entre(Prestamo.fecha_devolucion, desde, hasta))
    )
    vencidos = _contar(
        sesion,
        select(func.count()).where(
            Prestamo.estado == EstadoPrestamo.activo, Prestamo.fecha_vencimiento < date.today()
        ),
    )
    lectores_nuevos = _contar(
        sesion, select(func.count()).where(_entre(LectorBiblioteca.creado_en, desde, hasta))
    )
    asistentes = _contar(
        sesion,
        select(func.coalesce(func.sum(AsistenciaActividad.cantidad), 0))
        .join(Actividad, Actividad.id == AsistenciaActividad.actividad_id)
        .where(_entre(Actividad.fecha_inicio, desde, hasta)),
    )
    atenciones = _contar(
        sesion, select(func.count()).where(_entre(AtencionSala.fecha, desde, hasta))
    )
    referencias = _contar(
        sesion, select(func.count()).where(_entre(ConsultaReferencia.fecha, desde, hasta))
    )
    encuestas = _contar(
        sesion, select(func.count()).where(_entre(RespuestaEncuesta.fecha, desde, hasta))
    )
    resumen = [
        ("Préstamos realizados", prestamos),
        ("Devoluciones registradas", devoluciones),
        ("Préstamos vencidos sin devolver (a hoy)", vencidos),
        ("Usuarios (lectores) nuevos", lectores_nuevos),
        ("Asistentes a actividades", asistentes),
        ("Atenciones en sala Conectando Sentidos", atenciones),
        ("Consultas de referencia", referencias),
        ("Encuestas respondidas", encuestas),
    ]

    # ---- Material más prestado
    mas_prestado = sesion.execute(
        select(Material.titulo, Material.autor, Material.categoria, func.count(Prestamo.id))
        .join(Ejemplar, Ejemplar.material_id == Material.id)
        .join(Prestamo, Prestamo.ejemplar_id == Ejemplar.id)
        .where(en_periodo)
        .group_by(Material.id, Material.titulo, Material.autor, Material.categoria)
        .order_by(func.count(Prestamo.id).desc(), Material.titulo)
        .limit(10)
    ).all()

    # ---- Préstamos por categoría de material
    por_categoria = sesion.execute(
        select(Material.categoria, func.count(Prestamo.id))
        .join(Ejemplar, Ejemplar.material_id == Material.id)
        .join(Prestamo, Prestamo.ejemplar_id == Ejemplar.id)
        .where(en_periodo)
        .group_by(Material.categoria)
        .order_by(func.count(Prestamo.id).desc())
    ).all()

    # ---- Usuarios nuevos por categoría
    nuevos = sesion.execute(
        select(LectorBiblioteca.categoria, func.count())
        .where(_entre(LectorBiblioteca.creado_en, desde, hasta))
        .group_by(LectorBiblioteca.categoria)
    ).all()

    # ---- Actividades realizadas en el período
    inscritos = (
        select(func.count(InscripcionActividad.id))
        .where(InscripcionActividad.actividad_id == Actividad.id)
        .correlate(Actividad)
        .scalar_subquery()
    )
    asistentes_act = (
        select(func.coalesce(func.sum(AsistenciaActividad.cantidad), 0))
        .where(AsistenciaActividad.actividad_id == Actividad.id)
        .correlate(Actividad)
        .scalar_subquery()
    )
    actividades = sesion.execute(
        select(Actividad, inscritos, asistentes_act)
        .where(_entre(Actividad.fecha_inicio, desde, hasta))
        .order_by(Actividad.fecha_inicio)
    ).all()

    # ---- Atenciones en sala por tipo
    por_atencion = sesion.execute(
        select(AtencionSala.tipo_atencion, func.count())
        .where(_entre(AtencionSala.fecha, desde, hasta))
        .group_by(AtencionSala.tipo_atencion)
        .order_by(func.count().desc())
    ).all()

    # ---- Movimiento de inventario
    ingresos = dict(
        sesion.execute(
            select(Ejemplar.origen, func.count())
            .where(_entre(Ejemplar.creado_en, desde, hasta))
            .group_by(Ejemplar.origen)
        ).all()
    )
    descartes = _contar(
        sesion,
        select(func.count()).where(Descarte.fecha >= desde, Descarte.fecha <= hasta),
    )
    en_reparacion = _contar(
        sesion, select(func.count()).where(Ejemplar.estado == EstadoEjemplar.en_reparacion)
    )

    # ---- Encuestas: promedio de las preguntas de escala
    promedios = sesion.execute(
        select(
            Encuesta.titulo,
            PreguntaEncuesta.texto,
            func.count(RespuestaDetalle.id),
            func.avg(cast(RespuestaDetalle.valor, Integer)),
        )
        .join(PreguntaEncuesta, PreguntaEncuesta.encuesta_id == Encuesta.id)
        .join(RespuestaDetalle, RespuestaDetalle.pregunta_id == PreguntaEncuesta.id)
        .join(RespuestaEncuesta, RespuestaEncuesta.id == RespuestaDetalle.respuesta_id)
        .where(
            PreguntaEncuesta.tipo == TipoPregunta.escala_1_5,
            _entre(RespuestaEncuesta.fecha, desde, hasta),
        )
        .group_by(
            Encuesta.id,
            Encuesta.titulo,
            PreguntaEncuesta.id,
            PreguntaEncuesta.texto,
            PreguntaEncuesta.orden,
        )
        .order_by(Encuesta.id, PreguntaEncuesta.orden)
    ).all()

    return [
        {
            "titulo": "Resumen del período",
            "columnas": [("indicador", "Indicador", "texto"), ("valor", "Valor", "numero")],
            "filas": [{"indicador": i, "valor": v} for i, v in resumen],
        },
        {
            "titulo": "Material más prestado",
            "columnas": [
                ("titulo", "Título", "texto"),
                ("autor", "Autor", "texto"),
                ("categoria", "Categoría", "texto"),
                ("prestamos", "Préstamos", "numero"),
            ],
            "filas": [
                {"titulo": t, "autor": a, "categoria": c, "prestamos": n}
                for t, a, c, n in mas_prestado
            ],
        },
        {
            "titulo": "Préstamos por categoría",
            "columnas": [("categoria", "Categoría", "texto"), ("prestamos", "Préstamos", "numero")],
            "filas": [{"categoria": c, "prestamos": n} for c, n in por_categoria],
        },
        {
            "titulo": "Usuarios nuevos por categoría",
            "columnas": [("categoria", "Categoría", "texto"), ("lectores", "Lectores", "numero")],
            "filas": [{"categoria": _texto(c).capitalize(), "lectores": n} for c, n in nuevos],
        },
        {
            "titulo": "Actividades y asistentes",
            "columnas": [
                ("nombre", "Actividad", "texto"),
                ("tipo", "Tipo", "texto"),
                ("fecha", "Fecha", "fecha"),
                ("lugar", "Lugar", "texto"),
                ("extramuros", "Extramuros", "texto"),
                ("estado", "Estado", "texto"),
                ("inscritos", "Inscritos", "numero"),
                ("asistentes", "Asistentes", "numero"),
            ],
            "filas": [
                {
                    "nombre": a.nombre,
                    "tipo": ETIQUETAS_TIPO_ACTIVIDAD[_texto(a.tipo)],
                    "fecha": a.fecha_inicio,
                    "lugar": a.lugar,
                    "extramuros": "Sí" if a.es_extramuros else "No",
                    "estado": _texto(a.estado),
                    "inscritos": i,
                    "asistentes": n,
                }
                for a, i, n in actividades
            ],
        },
        {
            "titulo": "Atenciones en sala Conectando Sentidos",
            "columnas": [
                ("tipo", "Tipo de atención", "texto"),
                ("cantidad", "Atenciones", "numero"),
            ],
            "filas": [
                {"tipo": ETIQUETAS_ATENCION[_texto(t)], "cantidad": n} for t, n in por_atencion
            ],
        },
        {
            "titulo": "Movimiento de inventario",
            "columnas": [("concepto", "Concepto", "texto"), ("cantidad", "Ejemplares", "numero")],
            "filas": [
                {
                    "concepto": "Ingreso por compra",
                    "cantidad": ingresos.get(OrigenEjemplar.compra, 0),
                },
                {
                    "concepto": "Ingreso por donación",
                    "cantidad": ingresos.get(OrigenEjemplar.donacion, 0),
                },
                {"concepto": "Descartes", "cantidad": descartes},
                {"concepto": "En reparación (a hoy)", "cantidad": en_reparacion},
            ],
        },
        {
            "titulo": "Resultados de encuestas (escala 1 a 5)",
            "columnas": [
                ("encuesta", "Encuesta", "texto"),
                ("pregunta", "Pregunta", "texto"),
                ("respuestas", "Respuestas", "numero"),
                ("promedio", "Promedio", "texto"),
            ],
            "filas": [
                {
                    "encuesta": e,
                    "pregunta": p,
                    "respuestas": n,
                    "promedio": f"{float(prom):.2f}".replace(".", ","),
                }
                for e, p, n, prom in promedios
            ],
        },
    ]


# ---------------------------------------------------------------- dashboard de biblioteca


def dashboard(sesion: Session) -> dict[str, Any]:
    return en_cache(("biblioteca",), lambda: _calcular_dashboard(sesion))


def _calcular_dashboard(sesion: Session) -> dict[str, Any]:
    hoy = date.today()
    activos = _contar(sesion, select(func.count()).where(Prestamo.estado == EstadoPrestamo.activo))
    vencidos = _contar(
        sesion,
        select(func.count()).where(
            Prestamo.estado == EstadoPrestamo.activo, Prestamo.fecha_vencimiento < hoy
        ),
    )
    lectores = _contar(sesion, select(func.count()).where(LectorBiblioteca.activo.is_(True)))
    total_ejemplares, disponibles = sesion.execute(
        select(
            func.count(),
            func.coalesce(
                func.sum(case((Ejemplar.estado == EstadoEjemplar.disponible, 1), else_=0)), 0
            ),
        ).where(Ejemplar.estado != EstadoEjemplar.descartado)
    ).one()

    inicio_6_meses = datetime.combine(
        (hoy.replace(day=1) - timedelta(days=150)).replace(day=1), time.min, UTC
    )
    anio = extract("year", Prestamo.fecha_prestamo)
    mes = extract("month", Prestamo.fecha_prestamo)
    por_mes = {
        (int(a), int(m)): n
        for a, m, n in sesion.execute(
            select(anio, mes, func.count())
            .where(Prestamo.fecha_prestamo >= inicio_6_meses)
            .group_by(anio, mes)
        ).all()
    }
    meses = []
    cursor = inicio_6_meses.date()
    nombres = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    while cursor <= hoy:
        meses.append(
            {
                "etiqueta": f"{nombres[cursor.month - 1]} {cursor.year}",
                "valor": por_mes.get((cursor.year, cursor.month), 0),
            }
        )
        cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)

    por_categoria = sesion.execute(
        select(Material.categoria, func.count(Prestamo.id))
        .join(Ejemplar, Ejemplar.material_id == Material.id)
        .join(Prestamo, Prestamo.ejemplar_id == Ejemplar.id)
        .where(Prestamo.fecha_prestamo >= inicio_6_meses)
        .group_by(Material.categoria)
        .order_by(func.count(Prestamo.id).desc())
        .limit(8)
    ).all()
    por_tipo_actividad = sesion.execute(
        select(Actividad.tipo, func.coalesce(func.sum(AsistenciaActividad.cantidad), 0))
        .join(AsistenciaActividad, AsistenciaActividad.actividad_id == Actividad.id)
        .group_by(Actividad.tipo)
    ).all()
    por_atencion = sesion.execute(
        select(AtencionSala.tipo_atencion, func.count())
        .group_by(AtencionSala.tipo_atencion)
        .order_by(func.count().desc())
    ).all()
    return {
        "prestamos_activos": activos,
        "prestamos_vencidos": vencidos,
        "lectores_activos": lectores,
        "ejemplares": total_ejemplares,
        "ejemplares_disponibles": disponibles,
        "prestamos_por_mes": meses,
        "prestamos_por_categoria": [{"etiqueta": c, "valor": n} for c, n in por_categoria],
        "asistentes_por_tipo": [
            {"etiqueta": ETIQUETAS_TIPO_ACTIVIDAD[_texto(t)], "valor": int(n)}
            for t, n in por_tipo_actividad
        ],
        "atenciones_por_tipo": [
            {"etiqueta": ETIQUETAS_ATENCION[_texto(t)], "valor": n} for t, n in por_atencion
        ],
    }
