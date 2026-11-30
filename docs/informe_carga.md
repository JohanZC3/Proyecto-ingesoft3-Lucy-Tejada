# Informe de prueba de carga — CAR-11

**Requisito:** soportar al menos 200 usuarios concurrentes con tiempos de respuesta < 4 s.
**Criterio de terminado (plan, Release 2.0):** Locust con 200 usuarios simulados, p95 < 4 s.
**Resultado:** ✅ **cumple** — p95 global **0,16 s**, p99 **1,1 s**, 0,01 % de fallas (1 de 10.421).

## Condiciones de la prueba

| Elemento | Valor |
|----------|-------|
| Fecha | 30/11/2026 |
| Equipo | Intel Core i5-12450HX (8 núcleos / 12 hilos), 23,7 GB RAM, Windows 11 Pro |
| Aplicación | `uvicorn app.main:app --workers 4 --no-access-log` (local, sin Docker) |
| Base de datos | SQLite en modo WAL, `busy_timeout=5000`, datos de semilla (150 estudiantes, 26 grupos, 265 matrículas) |
| Generador de carga | Locust 2.47 en el **mismo equipo** (comparte CPU con la app: escenario pesimista) |
| Usuarios | 200 (ramp-up 10 usuarios/s), duración 2 min |
| Mezcla | 90 % estudiantes (horario, matrículas, progreso, oferta, inscripción, página HTML) y 10 % administradores (6 dashboards + reporte) |
| Límite de peticiones | Desactivado (`LIMITE_PETICIONES_HABILITADO=false`): todos los usuarios simulados salen de la misma IP |
| Comando | `locust -f tests/carga/locustfile.py --host http://127.0.0.1:8766 --headless -u 200 -r 10 -t 2m --csv docs/carga/resultado` |

Resultados detallados: [carga/resultado_stats.csv](carga/resultado_stats.csv) y [carga/resultado_failures.csv](carga/resultado_failures.csv).

## Resultados (corrida final)

| Endpoint | Peticiones | Mediana | p95 | p99 | Máx. |
|----------|-----------:|--------:|----:|----:|-----:|
| `POST /auth/login` | 200 | 440 ms | 1.100 ms | 1.100 ms | 1.083 ms |
| `GET /estudiantes/me/horario` | 2.582 | 20 ms | 90 ms | 1.400 ms | 2.517 ms |
| `POST /matriculas` (escritura con `BEGIN IMMEDIATE`) | 531 | 24 ms | 87 ms | 730 ms | 2.187 ms |
| `GET /dashboards/matricula` | 420 | 12 ms | 95 ms | 910 ms | 1.670 ms |
| **Total** | **10.421** | **18 ms** | **160 ms** | **1.100 ms** | 2.730 ms |

Rendimiento sostenido: ~87 peticiones/s. El login es lo más lento a propósito: bcrypt con costo 12 (~0,25 s de CPU) es una protección contra ataques de fuerza bruta (sección 11).

## Hallazgo y corrección (primera corrida)

Tal como pide el plan, se reporta con números. La **primera corrida falló**:

| Métrica | 1.ª corrida | Corrida final |
|---------|------------:|--------------:|
| Logins con error 500 | 131 de 200 | 0 de 200 |
| Errores `database is locked` en el servidor | 262 | 0 |
| p95 login | 6,1 s | 1,1 s |
| p95 global | 5,6 s | 0,16 s |

**Causa:** no era un límite de SQLite sino el alcance de las transacciones. Las peticiones POST toman el turno de escritura de SQLite (`BEGIN IMMEDIATE`, supuesto S-18) desde su primera consulta, y el login **calculaba el bcrypt (~0,25 s) mientras retenía ese turno**. Con 200 logins casi simultáneos (en total ~50 s de CPU en fila), la espera superaba el `busy_timeout` de 5 s.

**Corrección (sin cambiar SQLite ni el stack):** regla "nunca hacer trabajo pesado de CPU mientras se tiene el turno de escritura" (`liberar_turno_escritura()` en `app/base_datos.py`):

- `autenticar` cierra su transacción de lectura apenas carga al usuario.
- El login lee al usuario, suelta el turno, verifica la clave y vuelve a leer al usuario justo antes de escribir.
- Las claves temporales (estudiantes, educadores, cuentas, restablecimientos, importación) se cifran **antes** de tocar la base de datos.

## Limitaciones y recomendaciones

- La prueba se hizo con la app y Locust en el mismo equipo; en el servidor del Centro los tiempos deberían ser iguales o mejores. **Repetir la prueba en el servidor real** antes de la entrega (mismo comando, cambiando `--host`).
- 1 petición de 10.421 terminó con `ConnectionAbortedError` (10053) de Windows al cerrar la prueba; no hubo errores en el servidor. En Linux/Docker no se espera.
- **Límite de peticiones en producción:** el límite general es de 1.000 peticiones/min **por IP**. Si todos los usuarios del Centro salen a Internet por una misma IP (NAT), ajustar `LIMITE_PETICIONES_DEFECTO` según la cantidad real de usuarios.
- SQLite serializa las escrituras: con la carga medida (≈4,5 inscripciones/s simultáneas a las lecturas) no fue un cuello de botella. Si el uso real creciera mucho más, la ruta prevista es PostgreSQL cambiando solo `DATABASE_URL` (sección 3.5).
