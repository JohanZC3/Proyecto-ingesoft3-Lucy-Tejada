# Informe de prueba de carga — CAR-11

**Requisito:** soportar al menos 200 usuarios concurrentes con tiempos de respuesta < 4 s.
**Criterio de terminado (plan, Release 2.0):** Locust con 200 usuarios simulados, p95 < 4 s.
**Línea base histórica (antes de quitar la caché):** p95 global **0,16 s**, p99 **1,1 s**, 0,01 % de fallas (1 de 10.421). Esta cifra no representa la versión actual.

## Línea base anterior (caché TTL de 60 s)

La corrida descrita en esta sección es la medición previa al cambio. Para los resultados actuales, ver [Verificación tras quitar la caché de dashboards](#verificación-tras-quitar-la-caché-de-dashboards-03122026).

## Condiciones de la línea base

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

## Verificación tras quitar la caché de dashboards (03/12/2026)

Esta corrida complementaria se hizo después de cambiar los dashboards a consultas directas y añadir polling en el navegador. No es una comparación exacta con la corrida anterior: se usaron 2 workers en lugar de 4 y el generador y la aplicación compartieron el equipo.

| Elemento | Valor |
|----------|-------|
| Base de datos | SQLite WAL temporal, semilla (265 matrículas, 1.488 asistencias, 373 evaluaciones, 260 préstamos) |
| Workers | 2 |
| Usuarios Locust | 200 (20 administradores y 180 estudiantes) |
| Duración | 2 min |
| Resultado agregado | 6.968 solicitudes, 69,7 solicitudes/s, p95 1,3 s, p99 1,8 s |
| Errores de transporte | 2 `ConnectionResetError(10054)` en matrícula (0,03 %); sin respuestas HTTP fallidas adicionales ni errores de aplicación en los logs |
| Memoria de los workers | 132–135 MiB de working set por proceso en la muestra |
| CPU de los workers | Aproximadamente 234–236 % de un núcleo por proceso, muestreados durante 25 s de carga |

| Endpoint de dashboard | Solicitudes | p95 |
|-----------------------|------------:|----:|
| Matrícula | 234 | 1.000 ms |
| Asistencia | 236 | 1.100 ms |
| Evaluaciones | 233 | 1.000 ms |
| Programas | 230 | 980 ms |
| Deserción | 228 | 1.100 ms |
| Geográfico | 226 | 1.000 ms |

Con carga aislada (20 solicitudes por endpoint), los endpoints respondieron en p95 de 15–24 ms; una instrumentación temporal de SQLAlchemy observó entre 4 y 11 sentencias por solicitud y un p95 máximo de 1,28 ms por sentencia. Estas cifras son mediciones de desarrollo, no una garantía de producción.

Las pruebas de navegador verificaron que el dashboard académico genera seis GET por ciclo y el de biblioteca uno; el temporizador se suspende con la pestaña oculta y refresca inmediatamente al volver. También se verificó la actualización cruzada entre pestañas y la recuperación después de interrumpir temporalmente la API.

La corrida anterior de 4 workers mantenía caché de 60 s y obtuvo p95 global de 160 ms; la cifra no describe el código actual. La nueva corrida cumple p95 < 4 s, pero mostró dos reinicios de conexión del cliente Windows que conviene volver a medir en el servidor definitivo con cuatro workers y el navegador real.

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
