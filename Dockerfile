# Imagen de la plataforma (instalacion en el Centro, seccion 3.5).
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

ENV DATABASE_URL=sqlite:////var/lib/lucy_tejada/lucy_tejada.db \
    WORKERS=2

EXPOSE 8000

# Primer arranque: crea la BD y carga la semilla solo si aun no existe.
CMD ["sh", "-c", "python scripts/reiniciar_bd.py --si-no-existe && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${WORKERS} --proxy-headers --no-access-log"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/v1/salud').status==200 else 1)"
