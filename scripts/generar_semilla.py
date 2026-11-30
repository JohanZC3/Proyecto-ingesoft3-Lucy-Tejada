"""Genera los datos de prueba de datos/semilla/*.json (determinista: siempre los mismos).

Release 1.0: 150 estudiantes, 8 educadores, 10 programas, 2 períodos, 26 grupos
(20 del período activo), horarios, matrículas, sesiones, asistencias y evaluaciones.

Cuentas de demostración (dominio reservado .test):
    admin@lucytejada.test               Admin2026
    educador1..8@lucytejada.test        Educador2026
    estudiante001..149@lucytejada.test  Estudiante2026
    estudiante150@lucytejada.test       Temporal2026  (debe cambiar la clave: demo CAR-03)
    bibliotecario@lucytejada.test       Biblioteca2026

Release 3.0 (biblioteca): 60 lectores, ~300 materiales, ~400 ejemplares, préstamos,
donaciones, descartes, 15 actividades, atenciones en sala, referencia y 1 encuesta.

Uso:  python scripts/generar_semilla.py   (luego: python scripts/reiniciar_bd.py)
"""

import json
import random
import sys
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import bcrypt  # noqa: E402

from scripts.semilla_biblioteca import TABLAS_BIBLIOTECA, generar_biblioteca  # noqa: E402

DESTINO = RAIZ / "datos" / "semilla"
DOMINIO = "lucytejada.test"
HOY = date(2026, 11, 30)  # fecha fija para que la semilla sea reproducible
azar = random.Random(2026)  # noqa: S311 - datos de prueba, no criptografía

NOMBRES_F = [
    "María",
    "Valentina",
    "Sofía",
    "Isabella",
    "Camila",
    "Daniela",
    "Laura",
    "Manuela",
    "Juliana",
    "Sara",
    "Mariana",
    "Luciana",
    "Gabriela",
    "Natalia",
    "Paula",
    "Ana",
]
NOMBRES_M = [
    "Juan",
    "Santiago",
    "Samuel",
    "Sebastián",
    "Mateo",
    "Nicolás",
    "Alejandro",
    "Daniel",
    "Tomás",
    "Martín",
    "David",
    "Felipe",
    "Andrés",
    "Jerónimo",
    "Carlos",
    "Esteban",
]
APELLIDOS = [
    "Gómez",
    "Rodríguez",
    "López",
    "García",
    "Martínez",
    "Ramírez",
    "Osorio",
    "Cardona",
    "Restrepo",
    "Giraldo",
    "Arango",
    "Valencia",
    "Henao",
    "Ospina",
    "Zuluaga",
    "Marín",
    "Castaño",
    "Londoño",
    "Toro",
    "Montoya",
    "Ríos",
    "Quintero",
    "Bedoya",
    "Agudelo",
]
# Comunas de Pereira con algunos de sus barrios
COMUNAS = {
    "Centro": ["San Jorge", "Los Alpes", "El Lago", "San Nicolás"],
    "Cuba": ["Cuba", "Gamma", "El Remanso", "Villa Elena"],
    "Villavicencio": ["Villavicencio", "Corocito", "San Judas"],
    "Oriente": ["Álamos", "Pinares", "Los Ángeles", "Laureles"],
    "Universidad": ["Álamos de la U", "Mundo Nuevo", "La Julita"],
    "Boston": ["Boston", "La Libertad", "Santa Teresita"],
    "El Oso": ["El Oso", "Las Brisas", "Galán"],
    "Consotá": ["Consotá", "La Dulcera", "Hamburgo"],
    "San Joaquín": ["San Joaquín", "Nacederos", "2500 Lotes"],
    "Villa Santana": ["Villa Santana", "Tokio", "El Danubio"],
}
OTROS_MUNICIPIOS = ["Dosquebradas", "Santa Rosa de Cabal", "La Virginia"]
PROGRAMAS = [
    ("Ballet clásico", "danza", "Técnica clásica, postura y expresión escénica."),
    ("Danza folclórica colombiana", "danza", "Ritmos tradicionales de las regiones de Colombia."),
    ("Salsa y ritmos latinos", "danza", "Salsa caleña, merengue y bachata."),
    ("Guitarra", "musica", "Guitarra acústica desde nivel inicial."),
    ("Piano", "musica", "Lectura musical e interpretación en piano."),
    ("Técnica vocal y coro", "musica", "Respiración, afinación y canto coral."),
    ("Teatro infantil", "teatro", "Juego dramático y montaje de obras cortas."),
    ("Actuación y expresión corporal", "teatro", "Improvisación, voz y cuerpo en escena."),
    ("Dibujo y pintura", "artes_plasticas", "Dibujo, acuarela y pintura al óleo."),
    ("Cerámica y modelado", "artes_plasticas", "Modelado en arcilla y técnicas de cerámica."),
]
ESPECIALIDADES = [
    "Danza clásica",
    "Danza tradicional",
    "Música - cuerdas",
    "Música - piano y canto",
    "Teatro",
    "Artes plásticas",
    "Danza urbana y latina",
    "Teatro y expresión corporal",
]
# Franjas posibles: (días, hora inicio, hora fin)
FRANJAS = [
    ((1, 3), 8, 10),
    ((1, 3), 10, 12),
    ((1, 3), 14, 16),
    ((1, 3), 16, 18),
    ((2, 4), 8, 10),
    ((2, 4), 10, 12),
    ((2, 4), 14, 16),
    ((2, 4), 16, 18),
    ((5, 6), 8, 10),
    ((5, 6), 10, 12),
    ((5, 6), 14, 16),
]
NIVELES = ["inicial", "en_proceso", "logrado", "destacado"]
COMENTARIOS = {
    "inicial": "Está empezando a familiarizarse con los fundamentos; requiere acompañamiento.",
    "en_proceso": "Avanza de forma constante; debe reforzar la práctica fuera de clase.",
    "logrado": "Cumple los objetivos del corte con buena disposición y compromiso.",
    "destacado": "Desempeño sobresaliente; apoya a sus compañeros y propone ideas.",
}
MOTIVOS_RETIRO = [
    "Cruce con horario escolar",
    "Cambio de residencia",
    "Motivos de salud",
    "Dificultades de transporte",
    "Motivos económicos",
]


def iso(valor: date | time | datetime) -> str:
    return valor.isoformat()


def marca(dia: date, hora: int = 9) -> str:
    return datetime(dia.year, dia.month, dia.day, hora, 0, tzinfo=UTC).isoformat()


def direccion_aleatoria() -> str:
    return f"Cra {azar.randint(1, 30)} # {azar.randint(1, 90)}-{azar.randint(1, 99)}"


def hash_clave(clave: str) -> str:
    return bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=12)).decode()


def generar() -> dict[str, list[dict]]:
    hashes = {
        c: hash_clave(c)
        for c in ("Admin2026", "Educador2026", "Estudiante2026", "Temporal2026", "Biblioteca2026")
    }
    datos: dict[str, list[dict]] = {
        k: []
        for k in (
            "usuarios",
            "educadores",
            "estudiantes",
            "consentimientos",
            "programas",
            "periodos",
            "grupos",
            "horarios_grupo",
            "matriculas",
            "sesiones_clase",
            "asistencias",
            "evaluaciones",
            *TABLAS_BIBLIOTECA,
        )
    }

    def usuario(email: str, rol: str, clave: str, debe_cambiar: bool = False) -> int:
        uid = len(datos["usuarios"]) + 1
        datos["usuarios"].append(
            {
                "id": uid,
                "email": email,
                "rol": rol,
                "password_hash": hashes[clave],
                "debe_cambiar_clave": debe_cambiar,
                "activo": True,
            }
        )
        return uid

    usuario(f"admin@{DOMINIO}", "administrador", "Admin2026")

    # --- Educadores
    for i in range(1, 9):
        uid = usuario(f"educador{i}@{DOMINIO}", "educador", "Educador2026")
        nombres = azar.choice(NOMBRES_F + NOMBRES_M)
        datos["educadores"].append(
            {
                "id": i,
                "usuario_id": uid,
                "tipo_documento": "CC",
                "numero_documento": str(42000000 + i * 1137),
                "nombres": nombres,
                "apellidos": f"{azar.choice(APELLIDOS)} {azar.choice(APELLIDOS)}",
                "telefono": f"31{azar.randint(10000000, 99999999)}",
                "especialidad": ESPECIALIDADES[i - 1],
                "activo": True,
            }
        )

    # --- Estudiantes (60 % menores de edad, con acudiente)
    for i in range(1, 151):
        clave, cambiar = ("Temporal2026", True) if i == 150 else ("Estudiante2026", False)
        uid = usuario(f"estudiante{i:03d}@{DOMINIO}", "estudiante", clave, cambiar)
        mujer = azar.random() < 0.55
        edad = azar.randint(7, 17) if azar.random() < 0.6 else azar.randint(18, 65)
        nacimiento = date(HOY.year - edad, azar.randint(1, 12), azar.randint(1, 28))
        en_pereira = azar.random() < 0.82
        comuna = azar.choice(list(COMUNAS)) if en_pereira else None
        acudiente = edad < 18
        datos["estudiantes"].append(
            {
                "id": i,
                "usuario_id": uid,
                "tipo_documento": "TI" if acudiente else "CC",
                "numero_documento": str(1088000000 + i * 7919),
                "nombres": azar.choice(NOMBRES_F if mujer else NOMBRES_M),
                "apellidos": f"{azar.choice(APELLIDOS)} {azar.choice(APELLIDOS)}",
                "fecha_nacimiento": iso(nacimiento),
                "telefono": f"3{azar.randint(100000000, 299999999)}",
                "direccion": direccion_aleatoria(),
                "barrio": azar.choice(COMUNAS[comuna]) if comuna else None,
                "comuna": comuna,
                "municipio": "Pereira" if en_pereira else azar.choice(OTROS_MUNICIPIOS),
                "nombre_acudiente": (
                    f"{azar.choice(NOMBRES_F + NOMBRES_M)} {azar.choice(APELLIDOS)}"
                    if acudiente
                    else None
                ),
                "telefono_acudiente": f"31{azar.randint(10000000, 99999999)}"
                if acudiente
                else None,
                "activo": True,
            }
        )
        datos["consentimientos"].append(
            {
                "id": i,
                "tipo_titular": "estudiante",
                "titular_id": i,
                "version_politica": "1.0",
                "aceptado": True,
                "otorgado_por_acudiente": acudiente,
                "fecha": marca(date(2026, 1, 20)),
            }
        )

    # --- Programas y períodos
    for i, (nombre, area, descripcion) in enumerate(PROGRAMAS, start=1):
        datos["programas"].append(
            {"id": i, "nombre": nombre, "area": area, "descripcion": descripcion, "activo": True}
        )
    p1 = {
        "id": 1,
        "nombre": "2026-1",
        "fecha_inicio": "2026-02-02",
        "fecha_fin": "2026-06-12",
        "activo": False,
    }
    p2 = {
        "id": 2,
        "nombre": "2026-2",
        "fecha_inicio": "2026-07-13",
        "fecha_fin": "2026-12-11",
        "activo": True,
    }
    datos["periodos"] += [p1, p2]

    # --- Grupos: 20 en 2026-2 (2 por programa) + 6 finalizados en 2026-1
    ocupacion_educador: dict[tuple[int, int], set[int]] = {}  # (periodo, educador) -> franjas

    def asignar_franja(periodo_id: int, educador_id: int) -> int:
        usadas = ocupacion_educador.setdefault((periodo_id, educador_id), set())
        libres = [i for i in range(len(FRANJAS)) if i not in usadas]
        elegida = azar.choice(libres)
        usadas.add(elegida)
        return elegida

    franja_de_grupo: dict[int, int] = {}
    planes = [(2, programa, letra) for programa in range(1, 11) for letra in "AB"]
    planes += [(1, programa, "A") for programa in (1, 3, 4, 7, 9, 10)]
    for gid, (periodo_id, programa_id, letra) in enumerate(planes, start=1):
        educador_id = (programa_id - 1) % 8 + 1 if letra == "A" else (programa_id + 3) % 8 + 1
        indice = asignar_franja(periodo_id, educador_id)
        franja_de_grupo[gid] = indice
        # 2026-1 terminó; en 2026-2 dos grupos ya cerraron inscripciones
        estado = "finalizado" if periodo_id == 1 else ("cerrado" if gid in (5, 14) else "abierto")
        datos["grupos"].append(
            {
                "id": gid,
                "programa_id": programa_id,
                "periodo_id": periodo_id,
                "educador_id": educador_id,
                "nombre": f"{PROGRAMAS[programa_id - 1][0]} {letra}"
                + (" (2026-1)" if periodo_id == 1 else ""),
                "salon": f"Salón {azar.randint(1, 8)}",
                "cupo_maximo": azar.choice([12, 15, 18, 20, 25]),
                "estado": estado,
                "activo": True,
            }
        )
        dias, inicio, fin = FRANJAS[indice]
        for dia in dias:
            datos["horarios_grupo"].append(
                {
                    "id": len(datos["horarios_grupo"]) + 1,
                    "grupo_id": gid,
                    "dia_semana": dia,
                    "hora_inicio": iso(time(inicio)),
                    "hora_fin": iso(time(fin)),
                }
            )

    # --- Matrículas sin sobrecupo ni cruces de horario (RN-04, RN-05)
    inscritos: dict[int, int] = {g["id"]: 0 for g in datos["grupos"]}
    cupo = {g["id"]: g["cupo_maximo"] for g in datos["grupos"]}
    grupos_por_periodo = {
        p: [g["id"] for g in datos["grupos"] if g["periodo_id"] == p] for p in (1, 2)
    }

    def matricular(estudiante_id: int, periodo_id: int, cantidad: int, estado: str) -> None:
        franjas_usadas: set[int] = set()
        candidatos = grupos_por_periodo[periodo_id][:]
        azar.shuffle(candidatos)
        for gid in candidatos:
            if cantidad == 0:
                break
            dias, inicio, _ = FRANJAS[franja_de_grupo[gid]]
            choca = any(
                set(dias) & set(FRANJAS[f][0]) and FRANJAS[f][1] == inicio for f in franjas_usadas
            )
            if choca or inscritos[gid] >= cupo[gid]:
                continue
            retirada = estado == "activa" and azar.random() < 0.10
            inicio_periodo = date.fromisoformat((p1 if periodo_id == 1 else p2)["fecha_inicio"])
            fecha_mat = inicio_periodo - timedelta(days=azar.randint(1, 15))
            datos["matriculas"].append(
                {
                    "id": len(datos["matriculas"]) + 1,
                    "estudiante_id": estudiante_id,
                    "grupo_id": gid,
                    "estado": "retirada" if retirada else estado,
                    "fecha_matricula": marca(fecha_mat),
                    "fecha_retiro": marca(inicio_periodo + timedelta(days=azar.randint(20, 80)))
                    if retirada
                    else None,
                    "motivo_retiro": azar.choice(MOTIVOS_RETIRO) if retirada else None,
                }
            )
            if not retirada:
                inscritos[gid] += 1
            franjas_usadas.add(franja_de_grupo[gid])
            cantidad -= 1

    for estudiante_id in range(1, 150):  # el 150 queda sin matrícula (demo de inscripción)
        matricular(estudiante_id, 2, 2 if azar.random() < 0.35 else 1, "activa")
        if azar.random() < 0.4:
            matricular(estudiante_id, 1, 1, "finalizada")

    # --- Sesiones de clase (últimas 8 semanas) y asistencias de 2026-2
    for grupo in (g for g in datos["grupos"] if g["periodo_id"] == 2):
        dia_clase = FRANJAS[franja_de_grupo[grupo["id"]]][0][0]
        matriculas = [m for m in datos["matriculas"] if m["grupo_id"] == grupo["id"]]
        fecha = HOY - timedelta(days=(HOY.isoweekday() - dia_clase) % 7 or 7)
        for _ in range(8):
            sid = len(datos["sesiones_clase"]) + 1
            datos["sesiones_clase"].append(
                {"id": sid, "grupo_id": grupo["id"], "fecha": iso(fecha), "tema": None}
            )
            for m in matriculas:
                if m["estado"] == "retirada":
                    continue
                r = azar.random()
                estado = "presente" if r < 0.82 else ("ausente" if r < 0.94 else "excusa")
                datos["asistencias"].append(
                    {
                        "id": len(datos["asistencias"]) + 1,
                        "sesion_id": sid,
                        "matricula_id": m["id"],
                        "estado": estado,
                    }
                )
            fecha -= timedelta(days=7)

    # --- Evaluaciones: Corte 1 para todas las matrículas no retiradas; Corte 2 a la mitad
    educador_de = {g["id"]: g["educador_id"] for g in datos["grupos"]}
    for m in datos["matriculas"]:
        if m["estado"] == "retirada":
            continue
        cortes = ["Corte 1"] + (["Corte 2"] if azar.random() < 0.5 else [])
        for numero, corte in enumerate(cortes, start=1):
            nivel = azar.choices(NIVELES, weights=[1, 3, 4, 2])[0]
            datos["evaluaciones"].append(
                {
                    "id": len(datos["evaluaciones"]) + 1,
                    "matricula_id": m["id"],
                    "educador_id": educador_de[m["grupo_id"]],
                    "corte": corte,
                    "nivel_desempeno": nivel,
                    "comentario": COMENTARIOS[nivel],
                    "fecha": iso(date(2026, 9 if numero == 1 else 11, 15)),
                }
            )
    generar_biblioteca(datos, usuario, azar, HOY)
    return datos


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    for tabla, registros in generar().items():
        (DESTINO / f"{tabla}.json").write_text(
            json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print(f"  {tabla}: {len(registros)}")


if __name__ == "__main__":
    main()
