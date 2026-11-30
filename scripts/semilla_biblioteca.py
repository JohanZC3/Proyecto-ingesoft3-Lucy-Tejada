"""Datos de prueba del módulo Biblioteca (Release 3.0). Lo usa scripts/generar_semilla.py.

Los títulos son obras reales de la literatura colombiana y latinoamericana (para que la
demostración sea creíble); los ISBN, códigos, lectores y movimientos son ficticios.
"""

import random
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta

TABLAS_BIBLIOTECA = (
    "bib_usuarios",
    "bib_materiales",
    "bib_donaciones",
    "bib_ejemplares",
    "bib_descartes",
    "bib_prestamos",
    "bib_atenciones_sala",
    "bib_consultas_referencia",
    "bib_actividades",
    "bib_inscripciones_actividad",
    "bib_asistencias_actividad",
    "bib_encuestas",
    "bib_encuesta_preguntas",
    "bib_encuesta_respuestas",
    "bib_respuesta_detalle",
)

# (título, autor, categoría, clasificación Dewey, año)
OBRAS = [
    ("Cien años de soledad", "Gabriel García Márquez", "Literatura colombiana", "Co863", 1967),
    (
        "El amor en los tiempos del cólera",
        "Gabriel García Márquez",
        "Literatura colombiana",
        "Co863",
        1985,
    ),
    (
        "Crónica de una muerte anunciada",
        "Gabriel García Márquez",
        "Literatura colombiana",
        "Co863",
        1981,
    ),
    (
        "El coronel no tiene quien le escriba",
        "Gabriel García Márquez",
        "Literatura colombiana",
        "Co863",
        1961,
    ),
    ("María", "Jorge Isaacs", "Literatura colombiana", "Co863", 1867),
    ("La vorágine", "José Eustasio Rivera", "Literatura colombiana", "Co863", 1924),
    ("El olvido que seremos", "Héctor Abad Faciolince", "Literatura colombiana", "Co868", 2006),
    ("Delirio", "Laura Restrepo", "Literatura colombiana", "Co863", 2004),
    ("La virgen de los sicarios", "Fernando Vallejo", "Literatura colombiana", "Co863", 1994),
    ("Los ejércitos", "Evelio Rosero", "Literatura colombiana", "Co863", 2007),
    (
        "El ruido de las cosas al caer",
        "Juan Gabriel Vásquez",
        "Literatura colombiana",
        "Co863",
        2011,
    ),
    ("Rosario Tijeras", "Jorge Franco", "Literatura colombiana", "Co863", 1999),
    ("Que viva la música", "Andrés Caicedo", "Literatura colombiana", "Co863", 1977),
    ("Opio en las nubes", "Rafael Chaparro Madiedo", "Literatura colombiana", "Co863", 1992),
    ("La tejedora de coronas", "Germán Espinosa", "Literatura colombiana", "Co863", 1982),
    ("Pedro Páramo", "Juan Rulfo", "Literatura latinoamericana", "863", 1955),
    ("Rayuela", "Julio Cortázar", "Literatura latinoamericana", "863", 1963),
    ("Ficciones", "Jorge Luis Borges", "Literatura latinoamericana", "863", 1944),
    ("La casa de los espíritus", "Isabel Allende", "Literatura latinoamericana", "863", 1982),
    ("La ciudad y los perros", "Mario Vargas Llosa", "Literatura latinoamericana", "863", 1963),
    ("Veinte poemas de amor y una canción desesperada", "Pablo Neruda", "Poesía", "861", 1924),
    ("Antología poética", "José Asunción Silva", "Poesía", "Co861", 1908),
    ("Los poemas de la noche", "Porfirio Barba Jacob", "Poesía", "Co861", 1921),
    ("Morada al sur", "Aurelio Arturo", "Poesía", "Co861", 1963),
    ("El principito", "Antoine de Saint-Exupéry", "Literatura infantil", "843", 1943),
    ("Cuentos de la selva", "Horacio Quiroga", "Literatura infantil", "863", 1918),
    ("Rin rin renacuajo y otros cuentos", "Rafael Pombo", "Literatura infantil", "Co861", 1867),
    ("Mi día de suerte", "Keiko Kasza", "Literatura infantil", "813", 2003),
    ("Donde viven los monstruos", "Maurice Sendak", "Literatura infantil", "813", 1963),
    ("Harry Potter y la piedra filosofal", "J. K. Rowling", "Literatura juvenil", "823", 1997),
    ("Momo", "Michael Ende", "Literatura juvenil", "833", 1973),
    ("La historia interminable", "Michael Ende", "Literatura juvenil", "833", 1979),
    ("El diario de Ana Frank", "Ana Frank", "Literatura juvenil", "940", 1947),
    ("Historia de Pereira", "Hugo Ángel Jaramillo", "Historia regional", "Co986.1", 1983),
    ("El Paisaje Cultural Cafetero", "Ministerio de Cultura", "Historia regional", "Co986.1", 2011),
    (
        "Colombia: una nación a pesar de sí misma",
        "David Bushnell",
        "Historia de Colombia",
        "986.1",
        1993,
    ),
    ("Breve historia de Colombia", "Jorge Orlando Melo", "Historia de Colombia", "986.1", 2017),
    ("Cosmos", "Carl Sagan", "Ciencias", "520", 1980),
    ("Breve historia del tiempo", "Stephen Hawking", "Ciencias", "523.1", 1988),
    ("El origen de las especies", "Charles Darwin", "Ciencias", "576.8", 1859),
]
TEMAS_GENERADOS = {
    "Artes": (
        "700",
        [
            "Historia del arte",
            "Técnicas de acuarela",
            "Dibujo para principiantes",
            "Escultura y modelado",
            "Fotografía básica",
            "Artesanías del Eje Cafetero",
        ],
    ),
    "Música": (
        "780",
        [
            "Teoría musical",
            "Guitarra paso a paso",
            "Música andina colombiana",
            "Historia del bambuco",
            "Iniciación al piano",
            "Canto coral",
        ],
    ),
    "Danza y teatro": (
        "792",
        [
            "Danzas folclóricas de Colombia",
            "Expresión corporal",
            "El teatro en el aula",
            "Historia de la salsa",
            "Ballet clásico",
        ],
    ),
    "Ciencias": (
        "500",
        [
            "Experimentos para niños",
            "El agua y la vida",
            "Aves de Risaralda",
            "Introducción a la astronomía",
            "Ecología urbana",
        ],
    ),
    "Tecnología": (
        "600",
        [
            "Computación básica",
            "Internet seguro",
            "Programación para jóvenes",
            "Huertas caseras",
            "Primeros auxilios",
        ],
    ),
    "Referencia": (
        "030",
        [
            "Diccionario de la lengua española",
            "Atlas de Colombia",
            "Enciclopedia ilustrada",
            "Diccionario de sinónimos",
            "Atlas universal",
        ],
    ),
    "Revistas": (
        "050",
        [
            "Revista Credencial",
            "Revista Arcadia",
            "National Geographic en español",
            "Revista Semana",
            "Revista Muy Interesante",
        ],
    ),
}
EDITORIALES = [
    "Penguin Random House",
    "Planeta",
    "Norma",
    "Panamericana",
    "Babel",
    "Alfaguara",
    "Universidad Tecnológica de Pereira",
    "Fondo de Cultura Económica",
    "Ediciones SM",
]
NOMBRES = [
    "Andrés",
    "Camila",
    "Luisa",
    "Mateo",
    "Valeria",
    "Juan Pablo",
    "Sara",
    "Jacobo",
    "Mariana",
    "Simón",
    "Isabela",
    "Emiliano",
    "Gloria",
    "Hernán",
    "Rosa",
    "Alberto",
]
APELLIDOS = [
    "Cardona",
    "Ospina",
    "Arango",
    "Giraldo",
    "Montoya",
    "Restrepo",
    "López",
    "Henao",
    "Quintero",
    "Valencia",
    "Agudelo",
    "Marín",
    "Ríos",
    "Toro",
    "Bedoya",
    "Londoño",
]
UBICACIONES = [f"Estante {n}{letra}" for n in range(1, 13) for letra in "AB"] + [
    "Sala infantil",
    "Hemeroteca",
]
MOTIVOS_DESCARTE = [
    "Deterioro por humedad",
    "Páginas faltantes",
    "Material desactualizado",
    "Encuadernación irreparable",
    "Extraviado por el usuario",
]
TEMAS_REFERENCIA = [
    "Historia de Pereira",
    "Bibliografía para tarea de ciencias sociales",
    "Normas APA para trabajos escolares",
    "Leyendas del Eje Cafetero",
    "Autores colombianos contemporáneos",
    "Información sobre becas universitarias",
    "Plantas medicinales de la región",
    "Biografía de Lucy Tejada",
]
ACTIVIDADES = [
    ("Hora del cuento", "sala_infantil", False, "Sala infantil", 25),
    ("Club de lectura juvenil", "promocion_lectura", False, "Sala de lectura", 20),
    ("Taller de escritura creativa", "taller", False, "Aula 2", 15),
    ("Taller de cómic e ilustración", "taller", False, "Aula 1", 15),
    (
        "Lectura en voz alta para adultos mayores",
        "promocion_lectura",
        False,
        "Sala Conectando Sentidos",
        None,
    ),
    ("Biblioteca al parque: Lago Uribe", "extension", True, "Parque del Lago Uribe Uribe", None),
    (
        "Maleta viajera en la vereda La Florida",
        "extension",
        True,
        "Escuela vereda La Florida",
        None,
    ),
    ("Lectura en el hospital infantil", "extension", True, "Hospital San Jorge", None),
    ("Bebeteca: lectura para bebés", "sala_infantil", False, "Sala infantil", 12),
    ("Tertulia literaria", "promocion_lectura", False, "Auditorio", 40),
    ("Taller de poesía", "taller", False, "Aula 2", 15),
    ("Feria del libro barrial: Cuba", "extension", True, "Parque de Cuba", None),
    ("Taller de lectura en braille", "taller", False, "Sala Conectando Sentidos", 8),
    ("Cine foro: literatura en la pantalla", "promocion_lectura", False, "Auditorio", 50),
    ("Vacaciones recreativas con la lectura", "sala_infantil", False, "Sala infantil", 30),
]
TIPOS_ATENCION = [
    "lectura_asistida",
    "audiolibro",
    "braille",
    "tecnologia_adaptada",
    "orientacion",
    "otra",
]


def _marca(d: datetime) -> str:
    return d.astimezone(UTC).isoformat()


def _isbn(azar: random.Random) -> str:
    """ISBN-13 ficticio con dígito de control válido."""
    base = "978958" + "".join(str(azar.randint(0, 9)) for _ in range(6))
    suma = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(base))
    return base + str((10 - suma % 10) % 10)


def generar_biblioteca(
    datos: dict[str, list[dict]],
    crear_usuario: Callable[..., int],
    azar: random.Random,
    hoy: date,
) -> None:
    bibliotecario = crear_usuario(
        "bibliotecario@lucytejada.test", "bibliotecario", "Biblioteca2026"
    )
    inicio = datetime(2026, 6, 1, 8, tzinfo=UTC)

    def momento(dias_atras_max: int, dias_atras_min: int = 0) -> datetime:
        dias = azar.randint(dias_atras_min, dias_atras_max)
        return datetime(
            hoy.year, hoy.month, hoy.day, azar.randint(13, 22), azar.randint(0, 59), tzinfo=UTC
        ) - timedelta(days=dias)

    # ---- Lectores (60): 12 vinculados a estudiantes, ~8 con atención especial
    for i in range(1, 61):
        edad = azar.choice(
            [azar.randint(5, 11), azar.randint(12, 17), azar.randint(18, 80), azar.randint(18, 80)]
        )
        nacimiento = date(hoy.year - edad, azar.randint(1, 12), azar.randint(1, 28))
        categoria = "infantil" if edad < 12 else ("juvenil" if edad < 18 else "adulto")
        menor = edad < 18
        creado = momento(170, 0)
        datos["bib_usuarios"].append(
            {
                "id": i,
                "tipo_documento": "TI" if menor else "CC",
                "numero_documento": str(42100000 + i * 3571),
                "nombres": azar.choice(NOMBRES),
                "apellidos": f"{azar.choice(APELLIDOS)} {azar.choice(APELLIDOS)}",
                "fecha_nacimiento": nacimiento.isoformat(),
                "categoria": categoria,
                "telefono": f"3{azar.randint(100000000, 299999999)}",
                "estudiante_id": i * 2 if i <= 12 else None,
                "nombre_acudiente": f"{azar.choice(NOMBRES)} {azar.choice(APELLIDOS)}"
                if menor
                else None,
                "telefono_acudiente": f"31{azar.randint(10000000, 99999999)}" if menor else None,
                "requiere_atencion_especial": i % 8 == 0,
                "activo": i != 60,
                "creado_en": _marca(creado),
                "actualizado_en": _marca(creado),
            }
        )
        datos["consentimientos"].append(
            {
                "id": len(datos["consentimientos"]) + 1,
                "tipo_titular": "lector",
                "titular_id": i,
                "version_politica": "1.0",
                "aceptado": True,
                "otorgado_por_acudiente": menor,
                "fecha": _marca(creado),
            }
        )

    # ---- Materiales (~300)
    materiales = list(OBRAS)
    while len(materiales) < 300:
        categoria = azar.choice(list(TEMAS_GENERADOS))
        dewey, temas = TEMAS_GENERADOS[categoria]
        titulo = (
            f"{azar.choice(temas)}{'' if azar.random() < 0.5 else f' (vol. {azar.randint(1, 9)})'}"
        )
        materiales.append(
            (
                titulo,
                f"{azar.choice(NOMBRES)} {azar.choice(APELLIDOS)}",
                categoria,
                dewey,
                azar.randint(1985, 2025),
            )
        )
    for i, (titulo, autor, categoria, dewey, anio) in enumerate(materiales, start=1):
        datos["bib_materiales"].append(
            {
                "id": i,
                "titulo": titulo,
                "autor": autor,
                "isbn": _isbn(azar),
                "editorial": azar.choice(EDITORIALES),
                "anio": anio,
                "clasificacion": dewey,
                "categoria": categoria,
                "tipo": "revista" if categoria == "Revistas" else "libro",
                "activo": True,
            }
        )

    # ---- Donaciones (3) y ejemplares (~400)
    donaciones = [
        ("Fundación Leer es Volar", 120),
        ("Comfamiliar Risaralda", 80),
        ("Familia Botero Arango", 30),
    ]
    for i, (donante, dias) in enumerate(donaciones, start=1):
        datos["bib_donaciones"].append(
            {
                "id": i,
                "donante": donante,
                "fecha": (hoy - timedelta(days=dias)).isoformat(),
                "observaciones": "Donación de libros en buen estado",
            }
        )

    def ejemplar(
        material_id: int, origen: str = "compra", donacion_id: int | None = None, dias: int = 400
    ) -> int:
        eid = len(datos["bib_ejemplares"]) + 1
        creado = datetime.combine(hoy - timedelta(days=dias), datetime.min.time(), UTC)
        datos["bib_ejemplares"].append(
            {
                "id": eid,
                "material_id": material_id,
                "codigo_inventario": f"BRCM-{eid:06d}",
                "estado": "disponible",
                "origen": origen,
                "donacion_id": donacion_id,
                "ubicacion": azar.choice(UBICACIONES),
                "creado_en": _marca(creado),
                "actualizado_en": _marca(creado),
            }
        )
        return eid

    for material in datos["bib_materiales"]:
        ejemplar(material["id"])
    for material_id in azar.sample(range(1, 301), 70):  # segundos ejemplares
        ejemplar(material_id, dias=azar.randint(40, 400))
    for i, (_, dias) in enumerate(donaciones, start=1):
        for material_id in azar.sample(range(1, 301), 10):
            ejemplar(material_id, "donacion", i, dias)

    ejemplares = datos["bib_ejemplares"]
    # Estados: 8 en reparación, 10 descartados (con su registro de descarte)
    for e in azar.sample(ejemplares, 18)[:8]:
        e["estado"] = "en_reparacion"
    candidatos = [e for e in ejemplares if e["estado"] == "disponible"]
    for e in azar.sample(candidatos, 10):
        e["estado"] = "descartado"
        datos["bib_descartes"].append(
            {
                "id": len(datos["bib_descartes"]) + 1,
                "ejemplar_id": e["id"],
                "fecha": (hoy - timedelta(days=azar.randint(1, 150))).isoformat(),
                "motivo": azar.choice(MOTIVOS_DESCARTE),
                "autorizado_por": bibliotecario,
            }
        )

    # ---- Préstamos (~260): historial devuelto, 30 activos (8 vencidos). Respeta RN-12.
    lectores_activos = [lector["id"] for lector in datos["bib_usuarios"] if lector["activo"]]
    populares = [e for e in ejemplares if e["material_id"] <= 40 and e["estado"] == "disponible"]
    disponibles = [e for e in ejemplares if e["estado"] == "disponible"]
    for _ in range(230):
        e = azar.choice(populares if azar.random() < 0.6 else disponibles)
        prestado = momento(175, 12)
        devuelto = prestado + timedelta(days=azar.randint(1, 10))
        datos["bib_prestamos"].append(
            {
                "id": len(datos["bib_prestamos"]) + 1,
                "ejemplar_id": e["id"],
                "bib_usuario_id": azar.choice(lectores_activos),
                "fecha_prestamo": _marca(prestado),
                "fecha_vencimiento": (prestado.date() + timedelta(days=8)).isoformat(),
                "fecha_devolucion": _marca(devuelto),
                "estado": "devuelto",
                "registrado_por": bibliotecario,
                "recibido_por": bibliotecario,
            }
        )
    activos_por_lector: dict[int, int] = {}
    libres = [e for e in disponibles]
    azar.shuffle(libres)
    for n in range(30):
        e = libres.pop()
        lector = azar.choice(
            [lec for lec in lectores_activos if activos_por_lector.get(lec, 0) < 2]
        )
        activos_por_lector[lector] = activos_por_lector.get(lector, 0) + 1
        vencido = n < 8
        prestado = momento(25, 12) if vencido else momento(7, 0)
        e["estado"] = "prestado"
        datos["bib_prestamos"].append(
            {
                "id": len(datos["bib_prestamos"]) + 1,
                "ejemplar_id": e["id"],
                "bib_usuario_id": lector,
                "fecha_prestamo": _marca(prestado),
                "fecha_vencimiento": (prestado.date() + timedelta(days=8)).isoformat(),
                "fecha_devolucion": None,
                "estado": "activo",
                "registrado_por": bibliotecario,
                "recibido_por": None,
            }
        )

    # ---- Atenciones en sala Conectando Sentidos (~45) y consultas de referencia (~30)
    especiales = [
        lector["id"] for lector in datos["bib_usuarios"] if lector["requiere_atencion_especial"]
    ]
    for _ in range(45):
        datos["bib_atenciones_sala"].append(
            {
                "id": len(datos["bib_atenciones_sala"]) + 1,
                "bib_usuario_id": azar.choice(especiales),
                "fecha": _marca(momento(170)),
                "tipo_atencion": azar.choice(TIPOS_ATENCION),
                "observaciones": azar.choice(
                    [
                        None,
                        "Uso del lector de pantalla",
                        "Préstamo de audiolibro",
                        "Acompañamiento en lectura",
                    ]
                ),
                "atendido_por": bibliotecario,
            }
        )
    for _ in range(30):
        datos["bib_consultas_referencia"].append(
            {
                "id": len(datos["bib_consultas_referencia"]) + 1,
                "bib_usuario_id": azar.choice([None, *lectores_activos[:30]]),
                "fecha": _marca(momento(170)),
                "tema": azar.choice(TEMAS_REFERENCIA),
                "respuesta": "Se orientó en el catálogo y la colección de referencia.",
                "atendido_por": bibliotecario,
            }
        )

    # ---- Actividades (15) con inscripciones y asistencia
    for i, (nombre, tipo, extramuros, lugar, cupo) in enumerate(ACTIVIDADES, start=1):
        realizada = i <= 11
        fecha = (
            (inicio + timedelta(days=i * 13))
            if realizada
            else datetime(hoy.year, 12, 2 + i, 20, tzinfo=UTC)
        )
        datos["bib_actividades"].append(
            {
                "id": i,
                "nombre": nombre,
                "tipo": tipo,
                "descripcion": None,
                "fecha_inicio": _marca(fecha),
                "fecha_fin": _marca(fecha + timedelta(hours=2)),
                "lugar": lugar,
                "es_extramuros": extramuros,
                "cupo": cupo,
                "estado": "realizada" if realizada else "programada",
            }
        )
        inscritos = azar.sample(lectores_activos, min(cupo or 12, azar.randint(5, 14)))
        for lector in inscritos:
            datos["bib_inscripciones_actividad"].append(
                {
                    "id": len(datos["bib_inscripciones_actividad"]) + 1,
                    "actividad_id": i,
                    "bib_usuario_id": lector,
                }
            )
        if realizada:
            for lector in inscritos[: max(1, len(inscritos) - azar.randint(0, 3))]:
                datos["bib_asistencias_actividad"].append(
                    {
                        "id": len(datos["bib_asistencias_actividad"]) + 1,
                        "actividad_id": i,
                        "bib_usuario_id": lector,
                        "cantidad": 1,
                        "observacion": None,
                    }
                )
            if extramuros:
                datos["bib_asistencias_actividad"].append(
                    {
                        "id": len(datos["bib_asistencias_actividad"]) + 1,
                        "actividad_id": i,
                        "bib_usuario_id": None,
                        "cantidad": azar.randint(20, 80),
                        "observacion": "Conteo de público general",
                    }
                )

    # ---- Encuesta de satisfacción (1) con ~40 respuestas
    datos["bib_encuestas"].append(
        {
            "id": 1,
            "titulo": "Satisfacción con los servicios de la biblioteca",
            "descripcion": "Ayúdenos a mejorar. Sus respuestas son anónimas.",
            "activa": True,
        }
    )
    preguntas = [
        ("¿Qué tan satisfecho está con la atención del personal?", "escala_1_5", None),
        ("¿Qué tan satisfecho está con la colección disponible?", "escala_1_5", None),
        ("¿Qué tan cómodos le parecen los espacios?", "escala_1_5", None),
        (
            "¿Qué servicio usa con más frecuencia?",
            "opcion_unica",
            [
                "Préstamo de libros",
                "Sala de lectura",
                "Actividades y talleres",
                "Sala Conectando Sentidos",
                "Internet",
            ],
        ),
        ("¿Qué le gustaría que mejoráramos?", "texto_libre", None),
    ]
    for orden, (texto, tipo, opciones) in enumerate(preguntas, start=1):
        datos["bib_encuesta_preguntas"].append(
            {
                "id": orden,
                "encuesta_id": 1,
                "texto": texto,
                "tipo": tipo,
                "opciones": opciones,
                "orden": orden,
            }
        )
    comentarios = [
        "Más libros juveniles",
        "Ampliar el horario los sábados",
        "Más talleres de escritura",
        "Mejorar el internet",
        "Más actividades para niños",
        "",
    ]
    for r in range(1, 41):
        datos["bib_encuesta_respuestas"].append(
            {"id": r, "encuesta_id": 1, "bib_usuario_id": None, "fecha": _marca(momento(150))}
        )
        valores = [str(azar.choices([3, 4, 5, 2], weights=[3, 5, 4, 1])[0]) for _ in range(3)]
        valores += [azar.choice(preguntas[3][2]), azar.choice(comentarios)]
        for pregunta_id, valor in enumerate(valores, start=1):
            if valor:
                datos["bib_respuesta_detalle"].append(
                    {
                        "id": len(datos["bib_respuesta_detalle"]) + 1,
                        "respuesta_id": r,
                        "pregunta_id": pregunta_id,
                        "valor": valor,
                    }
                )
