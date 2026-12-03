"""Prueba de carga [CAR-11]: 200 usuarios concurrentes, meta p95 < 4 s.

Requiere la app corriendo con la BD de semilla y SIN límite de peticiones (todos los
usuarios simulados salen de la misma IP; ver docs/informe_carga.md):

    python scripts/reiniciar_bd.py
    LIMITE_PETICIONES_HABILITADO=false uvicorn app.main:app --workers 4 --port 8000
    locust -f tests/carga/locustfile.py --host http://127.0.0.1:8000 \
        --headless -u 200 -r 10 -t 3m --csv docs/carga/resultado

Escenarios (sección 8, Release 2.0, tarea 4): login, consulta de horario,
inscripción y dashboard. Proporción aproximada al uso real: muchos estudiantes,
pocos administradores.
"""

import random

from locust import HttpUser, between, task

ESTUDIANTES = [f"estudiante{i:03d}@lucytejada.test" for i in range(1, 150)]
CLAVE_ESTUDIANTE = "Estudiante2026"


def iniciar_sesion(usuario: HttpUser, email: str, clave: str) -> None:
    """Login real: la cookie HttpOnly queda en la sesión del usuario simulado."""
    with usuario.client.post(
        "/api/v1/auth/login",
        json={"email": email, "clave": clave},
        name="POST /auth/login",
        catch_response=True,
    ) as r:
        if r.status_code != 200:
            r.failure(f"login {r.status_code}")


class Estudiante(HttpUser):
    """Consulta su horario, matrículas y progreso; a veces intenta inscribirse."""

    weight = 9
    wait_time = between(1, 4)

    def on_start(self) -> None:
        iniciar_sesion(self, random.choice(ESTUDIANTES), CLAVE_ESTUDIANTE)  # noqa: S311
        self.grupos: list[int] = []

    @task(4)
    def horario(self) -> None:
        self.client.get("/api/v1/estudiantes/me/horario", name="GET /estudiantes/me/horario")

    @task(2)
    def matriculas(self) -> None:
        self.client.get("/api/v1/matriculas/me", name="GET /matriculas/me")

    @task(2)
    def progreso(self) -> None:
        self.client.get("/api/v1/estudiantes/me/progreso", name="GET /estudiantes/me/progreso")

    @task(2)
    def oferta(self) -> None:
        r = self.client.get(
            "/api/v1/grupos?estado=abierto&solo_periodos_activos=true&limite=20",
            name="GET /grupos (oferta)",
        )
        if r.status_code == 200:
            self.grupos = [g["id"] for g in r.json()["datos"] if g["cupos_disponibles"] > 0]

    @task(1)
    def inscribirse(self) -> None:
        """Escritura concurrente (RN-04, transacción exclusiva). Un 409 es regla de negocio."""
        if not self.grupos:
            return
        with self.client.post(
            "/api/v1/matriculas",
            json={"grupo_id": random.choice(self.grupos)},  # noqa: S311
            name="POST /matriculas",
            catch_response=True,
        ) as r:
            if r.status_code in (201, 409):
                r.success()
            else:
                r.failure(f"inscripcion {r.status_code}")

    @task(1)
    def pagina_inscripcion(self) -> None:
        self.client.get("/estudiante/inscripcion", name="GET página inscripción")


class Administrador(HttpUser):
    """Mira el dashboard y reportes (agregaciones consultadas directamente en SQL)."""

    weight = 1
    wait_time = between(2, 6)

    def on_start(self) -> None:
        iniciar_sesion(self, "admin@lucytejada.test", "Admin2026")

    @task(3)
    def dashboard(self) -> None:
        for nombre in ("matricula", "asistencia", "evaluaciones", "programas", "desercion"):
            self.client.get(
                f"/api/v1/dashboards/{nombre}?periodo_id=2", name=f"GET /dashboards/{nombre}"
            )
        self.client.get(
            "/api/v1/dashboards/geografico?periodo_id=2&nivel=comuna",
            name="GET /dashboards/geografico",
        )

    @task(1)
    def reporte(self) -> None:
        self.client.get("/api/v1/reportes/asistencia?periodo_id=2", name="GET /reportes/asistencia")
