"""Reglas de negocio de la biblioteca: RN-11, RN-12, RN-13, RN-14, RN-15 y RN-17.

Cada regla crítica tiene al menos una prueba que falla si la regla se rompe (sección 10).
"""

import threading
from datetime import date, timedelta

import pytest
from sqlmodel import Session

from app.base_datos import motor
from app.config import config
from app.errores import ErrorConflicto, ErrorNegocio, ErrorValidacion
from app.modulos.biblioteca.actividades import servicio as actividades
from app.modulos.biblioteca.actividades.modelos import Actividad, TipoActividad
from app.modulos.biblioteca.comun import categoria_por_edad
from app.modulos.biblioteca.encuestas import servicio as encuestas
from app.modulos.biblioteca.encuestas.esquemas import EncuestaCrear, RespuestaCrear
from app.modulos.biblioteca.inventario import servicio as inventario
from app.modulos.biblioteca.inventario.esquemas import DescarteCrear, DonacionCrear
from app.modulos.biblioteca.inventario.modelos import EstadoEjemplar, OrigenEjemplar
from app.modulos.biblioteca.prestamos import servicio as prestamos
from app.modulos.biblioteca.prestamos.modelos import EstadoPrestamo
from app.modulos.usuarios.modelos import Rol
from tests.fabricas import crear_lector, crear_material, crear_usuario


@pytest.fixture
def bibliotecario(sesion: Session):  # noqa: ANN201
    return crear_usuario(sesion, Rol.bibliotecario)


# ---------------------------------------------------------------- RN-11


@pytest.mark.parametrize(
    ("edad", "categoria"),
    [(5, "infantil"), (11, "infantil"), (12, "juvenil"), (17, "juvenil"), (18, "adulto")],
)
def test_categoria_por_edad(edad: int, categoria: str) -> None:
    hoy = date(2026, 6, 15)
    assert categoria_por_edad(date(2026 - edad, 6, 15), hoy) == categoria


# ---------------------------------------------------------------- RN-12 préstamos


def test_prestamo_y_devolucion_cambian_el_estado_del_ejemplar(
    sesion: Session, bibliotecario
) -> None:
    lector = crear_lector(sesion)
    _, (ejemplar,) = crear_material(sesion)
    prestamo = prestamos.prestar(sesion, bibliotecario, lector.id, ejemplar.id)
    sesion.refresh(ejemplar)
    assert ejemplar.estado == EstadoEjemplar.prestado
    assert prestamo.fecha_vencimiento == date.today() + timedelta(days=config.prestamo_plazo_dias)

    prestamos.devolver(sesion, bibliotecario, prestamo.id)
    sesion.refresh(ejemplar)
    assert ejemplar.estado == EstadoEjemplar.disponible
    with pytest.raises(ErrorNegocio):
        prestamos.devolver(sesion, bibliotecario, prestamo.id)  # no se devuelve dos veces


def test_no_se_presta_un_ejemplar_no_disponible(sesion: Session, bibliotecario) -> None:
    _, (ejemplar,) = crear_material(sesion)
    prestamos.prestar(sesion, bibliotecario, crear_lector(sesion).id, ejemplar.id)
    with pytest.raises(ErrorNegocio) as error:
        prestamos.prestar(sesion, bibliotecario, crear_lector(sesion).id, ejemplar.id)
    assert error.value.codigo == "ejemplar_no_disponible"


def test_lector_inactivo_no_recibe_prestamos(sesion: Session, bibliotecario) -> None:
    _, (ejemplar,) = crear_material(sesion)
    with pytest.raises(ErrorNegocio) as error:
        prestamos.prestar(sesion, bibliotecario, crear_lector(sesion, activo=False).id, ejemplar.id)
    assert error.value.codigo == "lector_inactivo"


def test_maximo_de_prestamos_simultaneos(sesion: Session, bibliotecario) -> None:
    lector = crear_lector(sesion)
    _, copias = crear_material(sesion, ejemplares=config.prestamo_max_simultaneos + 1)
    for ejemplar in copias[:-1]:
        prestamos.prestar(sesion, bibliotecario, lector.id, ejemplar.id)
    with pytest.raises(ErrorNegocio) as error:
        prestamos.prestar(sesion, bibliotecario, lector.id, copias[-1].id)
    assert error.value.codigo == "maximo_prestamos"


def test_prestamo_vencido_bloquea_nuevos_y_se_calcula(sesion: Session, bibliotecario) -> None:
    lector = crear_lector(sesion)
    _, (e1, e2) = crear_material(sesion, ejemplares=2)
    prestamo = prestamos.prestar(sesion, bibliotecario, lector.id, e1.id)
    prestamo.fecha_vencimiento = date.today() - timedelta(days=1)
    sesion.commit()
    assert prestamos.estado_efectivo(prestamo) == EstadoPrestamo.vencido
    with pytest.raises(ErrorNegocio) as error:
        prestamos.prestar(sesion, bibliotecario, lector.id, e2.id)
    assert error.value.codigo == "prestamos_vencidos"


def test_plazo_y_maximo_son_configurables(sesion: Session, bibliotecario, monkeypatch) -> None:
    """Supuesto S-3: los valores salen de la configuración, no están quemados."""
    monkeypatch.setattr(config, "prestamo_plazo_dias", 15)
    monkeypatch.setattr(config, "prestamo_max_simultaneos", 1)
    lector = crear_lector(sesion)
    _, (e1, e2) = crear_material(sesion, ejemplares=2)
    prestamo = prestamos.prestar(sesion, bibliotecario, lector.id, e1.id)
    assert prestamo.fecha_vencimiento == date.today() + timedelta(days=15)
    with pytest.raises(ErrorNegocio):
        prestamos.prestar(sesion, bibliotecario, lector.id, e2.id)


def test_prestamos_concurrentes_del_mismo_ejemplar(sesion: Session, bibliotecario) -> None:
    """Transacción exclusiva: 6 préstamos simultáneos del mismo ejemplar -> solo 1."""
    _, (ejemplar,) = crear_material(sesion)
    lectores = [crear_lector(sesion).id for _ in range(6)]
    exitos, barrera = [], threading.Barrier(len(lectores))

    def prestar(lector_id: int) -> None:
        with Session(motor) as propia:
            barrera.wait()
            try:
                prestamos.prestar(propia, bibliotecario, lector_id, ejemplar.id)
                exitos.append(lector_id)
            except ErrorNegocio:
                pass

    hilos = [threading.Thread(target=prestar, args=(l,)) for l in lectores]  # noqa: E741
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert len(exitos) == 1


# ---------------------------------------------------------------- RN-13 descarte


def test_descarte_exige_que_no_este_prestado_y_es_definitivo(
    sesion: Session, bibliotecario
) -> None:
    _, (ejemplar,) = crear_material(sesion)
    prestamo = prestamos.prestar(sesion, bibliotecario, crear_lector(sesion).id, ejemplar.id)
    with pytest.raises(ErrorNegocio) as error:
        inventario.descartar(sesion, bibliotecario, ejemplar.id, DescarteCrear(motivo="Roto"))
    assert error.value.codigo == "ejemplar_prestado"

    prestamos.devolver(sesion, bibliotecario, prestamo.id)
    inventario.descartar(sesion, bibliotecario, ejemplar.id, DescarteCrear(motivo="Roto"))
    with pytest.raises(ErrorNegocio):  # descartado no se presta (RN-13)
        prestamos.prestar(sesion, bibliotecario, crear_lector(sesion).id, ejemplar.id)
    with pytest.raises(ErrorNegocio):
        inventario.descartar(sesion, bibliotecario, ejemplar.id, DescarteCrear(motivo="Otra vez"))


def test_descarte_sin_motivo_es_invalido() -> None:
    with pytest.raises(ValueError):
        DescarteCrear(motivo="   ")


# ---------------------------------------------------------------- RN-14 donaciones


def test_donacion_crea_n_ejemplares_con_origen_donacion(sesion: Session) -> None:
    existente, _ = crear_material(sesion)
    donacion = inventario.registrar_donacion(
        sesion,
        DonacionCrear(
            donante="Fundación Prueba",
            items=[
                {"material_id": existente.id, "cantidad": 2},
                {"material": {"titulo": "Libro donado", "categoria": "Poesía"}, "cantidad": 3},
            ],
        ),
    )
    assert donacion["ejemplares"] == 5
    detalle = inventario.detalle_material(sesion, existente.id)
    donados = [e for e in detalle["ejemplares_detalle"] if e.origen == OrigenEjemplar.donacion]
    assert len(donados) == 2 and all(e.donacion_id == donacion["id"] for e in donados)
    assert all(e.codigo_inventario.startswith("BRCM-") for e in donados)


def test_donacion_es_todo_o_nada(sesion: Session) -> None:
    from app.errores import ErrorNoEncontrado

    with pytest.raises(ErrorNoEncontrado):
        inventario.registrar_donacion(
            sesion,
            DonacionCrear(
                donante="X",
                items=[
                    {"material": {"titulo": "Válido", "categoria": "Cuento"}, "cantidad": 1},
                    {"material_id": 99999, "cantidad": 1},
                ],
            ),
        )
    assert inventario.listar_donaciones(sesion, _pag())["total"] == 0


def _pag():  # noqa: ANN202
    from app.comun import Paginacion

    return Paginacion(pagina=1, limite=20)


# ---------------------------------------------------------------- RN-15 actividades


def _actividad(sesion: Session, cupo: int | None) -> Actividad:
    from datetime import UTC, datetime

    actividad = Actividad(
        nombre="Taller",
        tipo=TipoActividad.taller,
        lugar="Sala",
        fecha_inicio=datetime(2026, 12, 1, 20, tzinfo=UTC),
        fecha_fin=datetime(2026, 12, 1, 22, tzinfo=UTC),
        cupo=cupo,
    )
    sesion.add(actividad)
    sesion.commit()
    return actividad


def test_inscripcion_a_actividad_valida_cupo_y_duplicados(sesion: Session) -> None:
    actividad = _actividad(sesion, cupo=1)
    primero = crear_lector(sesion)
    actividades.inscribir(sesion, actividad.id, primero.id)
    with pytest.raises(ErrorConflicto):
        actividades.inscribir(sesion, actividad.id, primero.id)
    with pytest.raises(ErrorNegocio) as error:
        actividades.inscribir(sesion, actividad.id, crear_lector(sesion).id)
    assert error.value.codigo == "sin_cupo"


def test_actividad_sin_cupo_definido_no_tiene_limite(sesion: Session) -> None:
    actividad = _actividad(sesion, cupo=None)
    for _ in range(5):
        actividades.inscribir(sesion, actividad.id, crear_lector(sesion).id)
    assert len(actividades.inscritos(sesion, actividad.id)) == 5


# ---------------------------------------------------------------- RN-17 encuestas


def test_tabulacion_de_encuesta(sesion: Session) -> None:
    encuesta = encuestas.crear(
        sesion,
        EncuestaCrear(
            titulo="Satisfacción",
            preguntas=[
                {"texto": "Atención", "tipo": "escala_1_5"},
                {
                    "texto": "Servicio usado",
                    "tipo": "opcion_unica",
                    "opciones": ["Préstamo", "Sala"],
                },
                {"texto": "Comentarios", "tipo": "texto_libre"},
            ],
        ),
    )
    p1, p2, p3 = (p.id for p in encuesta["preguntas"])
    for valor, servicio, texto in (
        ("5", "Préstamo", "Excelente"),
        ("4", "Préstamo", ""),
        ("3", "Sala", ""),
    ):
        encuestas.responder(
            sesion,
            encuesta["id"],
            RespuestaCrear(
                respuestas=[
                    {"pregunta_id": p1, "valor": valor},
                    {"pregunta_id": p2, "valor": servicio},
                    {"pregunta_id": p3, "valor": texto},
                ]
            ),
            permitir_lector=False,
        )
    r = encuestas.resultados(sesion, encuesta["id"])
    escala, opcion, libre = r["preguntas"]
    assert r["total_respuestas"] == 3
    assert escala["promedio"] == 4.0 and escala["frecuencias"] == {
        "1": 0,
        "2": 0,
        "3": 1,
        "4": 1,
        "5": 1,
    }
    assert opcion["frecuencias"] == {"Préstamo": 2, "Sala": 1}
    assert libre["textos"] == ["Excelente"]


def test_respuestas_invalidas(sesion: Session) -> None:
    encuesta = encuestas.crear(
        sesion,
        EncuestaCrear(titulo="E", preguntas=[{"texto": "Atención", "tipo": "escala_1_5"}]),
    )
    pregunta = encuesta["preguntas"][0].id
    for valor in ("6", "0", "bien"):
        with pytest.raises(ErrorValidacion):
            encuestas.responder(
                sesion,
                encuesta["id"],
                RespuestaCrear(respuestas=[{"pregunta_id": pregunta, "valor": valor}]),
                permitir_lector=False,
            )
    encuestas.cambiar_estado(sesion, encuesta["id"], activa=False)
    with pytest.raises(ErrorNegocio):
        encuestas.responder(
            sesion,
            encuesta["id"],
            RespuestaCrear(respuestas=[{"pregunta_id": pregunta, "valor": "5"}]),
            permitir_lector=False,
        )
