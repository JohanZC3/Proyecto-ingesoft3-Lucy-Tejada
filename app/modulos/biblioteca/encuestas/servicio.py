"""Encuestas de satisfacción [CAR-19].

RN-17: preguntas de escala 1–5, opción única o texto libre. La tabulación calcula
frecuencias, promedio por pregunta (escalas) y total de respuestas.
Supuesto S-6: se responden de forma anónima por enlace público o asistida por el
bibliotecario (que puede asociar al lector).
"""

from typing import Any

from sqlalchemy import func, select
from sqlmodel import Session

from app.comun import Paginacion, paginar
from app.errores import ErrorNegocio, ErrorNoEncontrado, ErrorValidacion
from app.modulos.biblioteca.encuestas.esquemas import EncuestaCrear, RespuestaCrear
from app.modulos.biblioteca.encuestas.modelos import (
    Encuesta,
    PreguntaEncuesta,
    RespuestaDetalle,
    RespuestaEncuesta,
    TipoPregunta,
)
from app.modulos.biblioteca.usuarios_biblioteca.modelos import LectorBiblioteca

VALORES_ESCALA = ("1", "2", "3", "4", "5")
MAX_TEXTOS_EN_RESULTADOS = 50


def _total_respuestas(sesion: Session, encuesta_id: int) -> int:
    return sesion.execute(
        select(func.count()).where(RespuestaEncuesta.encuesta_id == encuesta_id)
    ).scalar_one()


def _preguntas(sesion: Session, encuesta_id: int) -> list[PreguntaEncuesta]:
    return list(
        sesion.execute(
            select(PreguntaEncuesta)
            .where(PreguntaEncuesta.encuesta_id == encuesta_id)
            .order_by(PreguntaEncuesta.orden, PreguntaEncuesta.id)
        ).scalars()
    )


def obtener_modelo(sesion: Session, encuesta_id: int) -> Encuesta:
    encuesta = sesion.get(Encuesta, encuesta_id)
    if encuesta is None:
        raise ErrorNoEncontrado("La encuesta no existe.")
    return encuesta


def detalle(sesion: Session, encuesta_id: int) -> dict[str, Any]:
    encuesta = obtener_modelo(sesion, encuesta_id)
    return {
        **encuesta.model_dump(),
        "total_respuestas": _total_respuestas(sesion, encuesta_id),
        "preguntas": _preguntas(sesion, encuesta_id),
    }


def formulario_publico(sesion: Session, encuesta_id: int) -> dict[str, Any]:
    encuesta = obtener_modelo(sesion, encuesta_id)
    if not encuesta.activa:
        raise ErrorNoEncontrado("La encuesta no está disponible.")
    return detalle(sesion, encuesta_id)


def crear(sesion: Session, datos: EncuestaCrear) -> dict[str, Any]:
    encuesta = Encuesta(**datos.model_dump(exclude={"preguntas"}))
    sesion.add(encuesta)
    sesion.flush()
    for orden, pregunta in enumerate(datos.preguntas, start=1):
        sesion.add(PreguntaEncuesta(encuesta_id=encuesta.id, orden=orden, **pregunta.model_dump()))
    sesion.commit()
    return detalle(sesion, encuesta.id)


def listar(sesion: Session, paginacion: Paginacion) -> dict[str, Any]:
    total = (
        select(func.count(RespuestaEncuesta.id))
        .where(RespuestaEncuesta.encuesta_id == Encuesta.id)
        .correlate(Encuesta)
        .scalar_subquery()
    )
    consulta = select(Encuesta, total).order_by(Encuesta.creado_en.desc())
    return paginar(
        sesion, consulta, paginacion, lambda f: {**f[0].model_dump(), "total_respuestas": f[1]}
    )


def cambiar_estado(sesion: Session, encuesta_id: int, activa: bool) -> dict[str, Any]:
    obtener_modelo(sesion, encuesta_id).activa = activa
    sesion.commit()
    return detalle(sesion, encuesta_id)


def validar_valor(pregunta: PreguntaEncuesta, valor: str) -> str:
    valor = valor.strip()
    if pregunta.tipo == TipoPregunta.escala_1_5 and valor not in VALORES_ESCALA:
        raise ErrorValidacion(f"«{pregunta.texto}»: responda con un valor de 1 a 5.")
    if pregunta.tipo == TipoPregunta.opcion_unica and valor not in (pregunta.opciones or []):
        raise ErrorValidacion(f"«{pregunta.texto}»: la opción no es válida.")
    return valor


def responder(
    sesion: Session, encuesta_id: int, datos: RespuestaCrear, permitir_lector: bool
) -> dict[str, Any]:
    """Escala y opción única son obligatorias; el texto libre es opcional."""
    encuesta = obtener_modelo(sesion, encuesta_id)
    if not encuesta.activa:
        raise ErrorNegocio("La encuesta está cerrada.", codigo="encuesta_cerrada")
    if datos.bib_usuario_id is not None:
        if not permitir_lector:  # en el enlace público las respuestas son anónimas (S-6)
            raise ErrorValidacion("Las respuestas por enlace público son anónimas.")
        if sesion.get(LectorBiblioteca, datos.bib_usuario_id) is None:
            raise ErrorNoEncontrado("El lector no existe.")

    preguntas = {p.id: p for p in _preguntas(sesion, encuesta_id)}
    valores: dict[int, str] = {}
    for respuesta in datos.respuestas:
        pregunta = preguntas.get(respuesta.pregunta_id)
        if pregunta is None:
            raise ErrorValidacion("Hay respuestas a preguntas que no son de esta encuesta.")
        if respuesta.valor.strip():
            valores[pregunta.id] = validar_valor(pregunta, respuesta.valor)
    faltantes = [
        p.texto
        for p in preguntas.values()
        if p.tipo != TipoPregunta.texto_libre and p.id not in valores
    ]
    if faltantes:
        raise ErrorValidacion("Faltan respuestas obligatorias.", detalles={"preguntas": faltantes})

    registro = RespuestaEncuesta(encuesta_id=encuesta_id, bib_usuario_id=datos.bib_usuario_id)
    sesion.add(registro)
    sesion.flush()
    for pregunta_id, valor in valores.items():
        sesion.add(RespuestaDetalle(respuesta_id=registro.id, pregunta_id=pregunta_id, valor=valor))
    sesion.commit()
    return {"respuesta_id": registro.id, "mensaje": "¡Gracias por responder la encuesta!"}


def resultados(sesion: Session, encuesta_id: int) -> dict[str, Any]:
    """RN-17: frecuencias, promedio por pregunta de escala y total de respuestas."""
    encuesta = obtener_modelo(sesion, encuesta_id)
    preguntas = _preguntas(sesion, encuesta_id)
    conteos: dict[int, dict[str, int]] = {p.id: {} for p in preguntas}
    for pregunta_id, valor, cantidad in sesion.execute(
        select(RespuestaDetalle.pregunta_id, RespuestaDetalle.valor, func.count())
        .where(RespuestaDetalle.pregunta_id.in_(list(conteos)))
        .group_by(RespuestaDetalle.pregunta_id, RespuestaDetalle.valor)
    ).all():
        conteos[pregunta_id][valor] = cantidad

    resultado_preguntas = []
    for p in preguntas:
        frecuencia = conteos[p.id]
        total = sum(frecuencia.values())
        item: dict[str, Any] = {
            "pregunta_id": p.id,
            "texto": p.texto,
            "tipo": p.tipo,
            "respuestas": total,
        }
        if p.tipo == TipoPregunta.escala_1_5:
            item["frecuencias"] = {v: frecuencia.get(v, 0) for v in VALORES_ESCALA}
            suma = sum(int(v) * n for v, n in frecuencia.items())
            item["promedio"] = round(suma / total, 2) if total else None
        elif p.tipo == TipoPregunta.opcion_unica:
            item["frecuencias"] = {o: frecuencia.get(o, 0) for o in p.opciones or []}
        else:
            item["textos"] = list(
                sesion.execute(
                    select(RespuestaDetalle.valor)
                    .where(RespuestaDetalle.pregunta_id == p.id)
                    .order_by(RespuestaDetalle.id.desc())
                    .limit(MAX_TEXTOS_EN_RESULTADOS)
                ).scalars()
            )
        resultado_preguntas.append(item)
    return {
        "encuesta_id": encuesta.id,
        "titulo": encuesta.titulo,
        "total_respuestas": _total_respuestas(sesion, encuesta_id),
        "preguntas": resultado_preguntas,
    }
