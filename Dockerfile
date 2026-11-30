# Imagen de la plataforma (instalación en el Centro, sección 3.5).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY datos/semilla ./datos/semilla

# Usuario sin privilegios; la BD vive en un volumen aparte (/var/lib/lucy_tejada).
RUN useradd --create-home --uid 1000 lucy \
    && mkdir -p /var/lib/lucy_tejada \
    && chown -R lucy:lucy /var/lib/lucy_tejada
USER lucy

# FORWARDED_ALLOW_IPS: desde qué IP se aceptan los encabezados X-Forwarded-* (proxy HTTPS).
# Por defecto solo localhost; docker-compose.produccion.yml lo abre porque ahí la app
# solo es accesible a través de Caddy.
ENV DATABASE_URL=sqlite:////var/lib/lucy_tejada/lucy_tejada.db \
    WORKERS=2 \
    FORWARDED_ALLOW_IPS=127.0.0.1

EXPOSE 8000

# Cada arranque: crea las tablas que falten y siembra SOLO si la BD está vacía (nunca borra).
CMD ["sh", "-c", "python scripts/reiniciar_bd.py --si-vacia && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${WORKERS} --proxy-headers --no-access-log"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/v1/salud').status==200 else 1)"
