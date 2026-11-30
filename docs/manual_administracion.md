# Manual de administración — Plataforma Centro Cultural Lucy Tejada

**Para:** el personal que instala, configura y opera la plataforma en el Centro (sistemas o administración).
Para el uso diario de las pantallas, vea el [manual de usuario](manual_usuario.md); para detalles internos, el [manual técnico](manual_tecnico.md).

## 1. Instalación

### 1.1 Requisitos
- Un servidor o computador con **Docker** y **Docker Compose** (Linux recomendado; también Windows o macOS con Docker Desktop).
- 2 núcleos de CPU y 2 GB de RAM como mínimo. La prueba de carga con 200 usuarios se hizo en un equipo de 8 núcleos ([informe](informe_carga.md)).
- Para HTTPS: un **dominio** que apunte a la IP pública del servidor, con los puertos 80 y 443 abiertos.

### 1.2 Instalación en red local (HTTP)
```bash
git clone <repositorio> lucy-tejada && cd lucy-tejada
docker compose up -d --build
```
Abra `http://<ip-del-servidor>:8000`. En el **primer arranque** se crea la base de datos con los datos de demostración. En los arranques siguientes **no se borra nada**.

> Antes de usar la plataforma con datos reales, cambie las claves de las cuentas de demostración o desactívelas (sección 2), o empiece con una base vacía (sección 6.3).

### 1.3 Producción con dominio y HTTPS (recomendado)
1. Copie `.env.example` como `.env` y ajuste:
   ```ini
   ENTORNO=produccion
   SECRETO_JWT=<generar con: python -c "import secrets; print(secrets.token_urlsafe(48))">
   COOKIE_SEGURA=true
   DOMINIO=plataforma.su-dominio.co
   CORS_ORIGENES=["https://plataforma.su-dominio.co"]
   ```
2. Levante la plataforma con Caddy, que obtiene y renueva el certificado TLS automáticamente:
   ```bash
   docker compose -f docker-compose.produccion.yml up -d --build
   ```
3. Abra `https://plataforma.su-dominio.co`.

En producción, la aplicación **se niega a arrancar** si el secreto JWT es el de ejemplo o si `COOKIE_SEGURA` no es `true`. Es intencional.

### 1.4 Demo pública (staging): Render + Neon
1. Cree una base PostgreSQL gratuita en **Neon** y copie su cadena de conexión.
2. En **Render**: *New → Blueprint* y seleccione el repositorio (usa `render.yaml`).
3. En el servicio defina:
   - `DATABASE_URL=postgresql+psycopg://<usuario>:<clave>@<host>/<bd>?sslmode=require`
   - `CORS_ORIGENES=["https://<servicio>.onrender.com"]`
4. El primer arranque siembra los datos de demostración. Render provee el HTTPS.
5. Revise las condiciones vigentes de los planes gratuitos: el servicio gratuito de Render se suspende sin uso y tarda en "despertar".

## 2. Usuarios y claves

| Tarea | Dónde |
|-------|-------|
| Crear estudiante o educador (genera clave temporal) | Académico → Estudiantes / Educadores |
| Crear cuenta de personal (administrador o bibliotecario) | Sistema → Cuentas |
| Generar una clave temporal nueva (clave olvidada) | Sistema → Cuentas → *Nueva clave temporal* (o desde Estudiantes / Educadores) |
| Desactivar una cuenta | Desactivar en Estudiantes / Educadores (se conserva el historial) |

- La clave temporal **se muestra una sola vez**. El usuario debe cambiarla en su primer ingreso, y no se guarda en ningún lado en texto claro.
- Una cuenta queda **bloqueada 15 minutos** tras 5 intentos fallidos. Se desbloquea sola, o al generar una clave nueva.
- Al generar una clave nueva o al cambiarla, se **cierran las demás sesiones** abiertas de ese usuario.

**Cuentas de demostración** (cámbielas o desactívelas en producción): `admin@lucytejada.test`, `educador1..8@…`, `estudiante001..150@…` y `bibliotecario@lucytejada.test`. Las claves están en el README.

## 3. Configuración

La configuración se hace con variables en el archivo `.env`. Tras cambiarlas, reinicie con `docker compose up -d`. La lista completa está en el [manual técnico, sección 7](manual_tecnico.md#7-configuración-variables-de-entorno). Las más usadas por el Centro:

| Variable | Defecto | Uso |
|----------|---------|-----|
| `PRESTAMO_PLAZO_DIAS` | 8 | Días de préstamo de la biblioteca (RN-12). |
| `PRESTAMO_MAX_SIMULTANEOS` | 3 | Préstamos simultáneos por lector. |
| `MAX_INTENTOS_LOGIN` / `MINUTOS_BLOQUEO_LOGIN` | 5 / 15 | Bloqueo por intentos fallidos. |
| `LIMITE_PETICIONES_DEFECTO` | 1000/minute | Peticiones por IP. Súbalo si todo el Centro sale a Internet por una sola IP. |
| `WORKERS` | 2 (4 en producción) | Procesos de la aplicación (≈ núcleos de CPU). |
| `VERSION_POLITICA_DATOS` | 1.0 | Cámbiela cuando se publique una nueva política de tratamiento de datos. |

## 4. Respaldo y restauración

La base de datos es **un solo archivo SQLite** dentro del volumen `datos_bd`. El respaldo usa la API de copia de SQLite, así que es consistente aunque la plataforma esté en uso.

### 4.1 Hacer un respaldo
```bash
docker compose exec app python scripts/respaldo_bd.py
# -> /var/lib/lucy_tejada/respaldos/lucy_tejada_AAAAMMDD_HHMMSS.db (dentro del volumen)

# Copiarlo fuera del servidor (¡imprescindible!):
docker compose cp app:/var/lib/lucy_tejada/respaldos ./respaldos
```
(Con `docker-compose.produccion.yml`, agregue `-f docker-compose.produccion.yml` a cada comando.)

### 4.2 Respaldo programado (recomendado: diario)
- **Linux (cron),** todos los días a las 2:00 a. m.:
  ```cron
  0 2 * * * cd /ruta/lucy-tejada && docker compose exec -T app python scripts/respaldo_bd.py && docker compose cp app:/var/lib/lucy_tejada/respaldos /respaldos/lucy-tejada
  ```
- **Windows:** el Programador de tareas, con los mismos dos comandos.
- Guarde copias **fuera del servidor** (otro disco o la nube institucional) y conserve al menos 30 días. Borre las copias viejas de la carpeta `respaldos` periódicamente.

### 4.3 Restaurar un respaldo
1. Detenga la aplicación: `docker compose stop app`.
2. Copie el respaldo sobre la base de datos (los archivos `-wal` y `-shm` viejos deben borrarse):
   ```bash
   docker compose run --rm --entrypoint sh app -c "rm -f /var/lib/lucy_tejada/lucy_tejada.db-wal /var/lib/lucy_tejada/lucy_tejada.db-shm"
   docker compose cp ./respaldos/lucy_tejada_AAAAMMDD_HHMMSS.db app:/var/lib/lucy_tejada/lucy_tejada.db
   ```
3. Inicie: `docker compose start app` y verifique `https://<sitio>/estado`.
4. **Practique la restauración** en un equipo de pruebas al menos una vez antes de necesitarla.

### 4.4 Demo con PostgreSQL (Neon)
Use las copias automáticas de Neon o `pg_dump` / `pg_restore`. El script `respaldo_bd.py` es solo para SQLite.

## 5. Auditoría

**Sistema → Auditoría** registra:
- cada **inicio de sesión** (exitoso o fallido, con IP);
- cada **creación, actualización o eliminación** (incluidas las desactivaciones y los cambios de la biblioteca), con usuario, fecha y hora (UTC, mostrada en hora de Colombia), IP y **datos antes/después**.

Cómo leerla:
- **Acción:** Crear, Actualizar, Eliminar (desactivación o borrado), Inicio de sesión o Inicio fallido.
- **Entidad:** la tabla afectada, por ejemplo `estudiantes #12` o `bib_prestamos #301`.
- **Detalle:** despliegue los campos. En "Actualizar" se ve `valor anterior → valor nuevo`.
- Las claves **nunca** se registran (aparecen como `***`).
- Muchos *Inicio fallido* seguidos de una misma IP pueden indicar un intento de adivinar claves; la cuenta se bloquea sola.

La auditoría no se puede editar ni borrar desde la plataforma.

## 6. Protección de datos personales (Ley 1581 de 2012)

- Al registrar estudiantes y lectores se exige la **autorización de tratamiento de datos**. Se guarda la versión de la política y la fecha; en los menores, se marca que la otorgó el acudiente.
- **No se registran datos de salud ni diagnósticos.** En la biblioteca solo existe el indicador "requiere atención especial".
- **Consulta y rectificación:** el estudiante ve sus datos en *Mis datos* y corrige su contacto. Los demás datos los corrige la administración.

### 6.1 Procedimiento de supresión (solicitud del titular)
1. Reciba la solicitud por escrito y verifique la identidad del titular (o del acudiente).
2. **Desactive** al estudiante o lector: deja de usarse y no puede ingresar.
3. Si la solicitud es de supresión total y no hay una obligación legal de conservar el registro académico (consúltelo con la Dirección o el área jurídica), haga un **respaldo** y luego **anonimice** sus datos personales con el administrador técnico, por ejemplo:
   ```sql
   UPDATE estudiantes SET nombres='Suprimido', apellidos='Suprimido', numero_documento='SUPR-'||id,
          telefono=NULL, direccion=NULL, barrio=NULL, nombre_acudiente=NULL, telefono_acudiente=NULL
   WHERE id = <id>;
   UPDATE usuarios SET email='suprimido-'||id||'@invalido', activo=0 WHERE id = <usuario_id>;
   ```
   Así se conservan las estadísticas (matrículas y asistencia) sin datos que identifiquen a la persona.
4. Responda al titular dentro de los plazos de ley y archive la solicitud.

### 6.2 Aviso de privacidad
Publique en el Centro y en el sitio el aviso de privacidad y la política de tratamiento de datos. La plataforma guarda la versión aceptada (`VERSION_POLITICA_DATOS`).

### 6.3 Empezar con datos reales (sin datos de demostración)
Con la plataforma detenida y en una instalación nueva, cree la base vacía:
```bash
docker compose run --rm app python scripts/reiniciar_bd.py --sin-semilla
docker compose run --rm app python -c "from sqlmodel import Session; from app.base_datos import motor; from app.modulos.usuarios.servicio import crear_usuario; from app.modulos.usuarios.modelos import Rol; s=Session(motor); u,c=crear_usuario(s,'admin@su-dominio.co',Rol.administrador); s.commit(); print('Clave temporal:', c)"
```
El primer comando **borra todo**: úselo solo al instalar. Con la clave temporal que imprime el segundo, ingrese y cree las demás cuentas.

## 7. Actualizar la plataforma

1. **Haga un respaldo** (sección 4.1).
2. Descargue la nueva versión: `git pull`.
3. Reconstruya y reinicie: `docker compose up -d --build`.
4. Verifique `/estado` y un inicio de sesión.

> **Cambios de esquema:** la plataforma no tiene migraciones automáticas. Si una versión nueva agrega columnas a tablas existentes, sus notas incluirán un script SQL que debe ejecutarse **después del respaldo y antes** del paso 3. Las tablas nuevas sí se crean solas.

## 8. Monitoreo y solución de problemas

| Síntoma | Qué revisar |
|---------|-------------|
| La página no carga | `docker compose ps` (estado *healthy*) y `docker compose logs app --tail 100` |
| `/estado` dice "La plataforma responde con fallas" | El volumen de la BD (espacio en disco, permisos) |
| Ningún usuario puede guardar cambios (error 403 "Origen no permitido") | `CORS_ORIGENES` debe tener el dominio exacto con `https://` |
| El certificado HTTPS no se emite | El DNS del dominio, los puertos 80 y 443, y `docker compose -f docker-compose.produccion.yml logs caddy` |
| Error 429 "Demasiadas solicitudes" | Suba `LIMITE_PETICIONES_DEFECTO` si muchos usuarios comparten IP |
| Un usuario no puede ingresar | ¿Bloqueo por intentos? Espere 15 min o genere una clave nueva; ¿cuenta desactivada? |

Los registros (logs) muestran una línea por petición (método, ruta, estado y duración) y nunca contienen claves, tokens ni datos de formularios.

## 9. Lista de verificación de salida a producción

- [ ] `.env` con `ENTORNO=produccion`, un `SECRETO_JWT` aleatorio propio, `COOKIE_SEGURA=true`, `DOMINIO` y `CORS_ORIGENES`.
- [ ] `.env` **fuera del control de versiones** (ya está en `.gitignore`) y con permisos restringidos.
- [ ] HTTPS activo (candado en el navegador) y `http://` redirige a `https://` (Caddy lo hace solo).
- [ ] Cuentas de demostración desactivadas o con claves cambiadas, o instalación sin semilla (6.3).
- [ ] Respaldo diario programado **y una restauración de prueba realizada**.
- [ ] Copias guardadas fuera del servidor.
- [ ] Plazo y máximo de préstamos validados con el Jefe de la Biblioteca (supuesto S-3).
- [ ] Aviso de privacidad publicado (6.2).
- [ ] Prueba de carga repetida en el servidor definitivo ([informe](informe_carga.md)).
- [ ] Protocolo de pruebas de aceptación ejecutado y firmado ([protocolo](protocolo_pruebas_aceptacion.md)).
