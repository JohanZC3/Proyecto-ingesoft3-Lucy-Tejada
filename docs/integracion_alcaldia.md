# Integración con la plataforma de la Alcaldía de Pereira

**Alcance (supuesto S-5):** la Alcaldía no expone una API para esta plataforma, así que el
intercambio se hace con **archivos CSV**. El componente `app/modulos/integracion_alcaldia/`
es un *adaptador*: si en el futuro existe una API real, solo se reemplaza este módulo.
**No incluye** la migración automática de datos históricos (fuera de alcance, sección 2.3).

## Endpoints (administrador)

| Método | Ruta | Qué hace |
|--------|------|----------|
| `GET` | `/api/v1/integracion-alcaldia/plantilla` | Descarga la plantilla CSV con una fila de ejemplo. |
| `POST` | `/api/v1/integracion-alcaldia/importar?simular=true\|false` | Sube un CSV de inscritos (`multipart/form-data`, campo `archivo`). |
| `GET` | `/api/v1/integracion-alcaldia/exportar?solo_activos=true` | Descarga los estudiantes en CSV con las mismas columnas. |

Pantalla: **Sistema → Integración Alcaldía** (`/admin/integracion`).

## Formato del archivo

- Codificación UTF-8 (con o sin BOM) o Latin-1 (la que usa Excel en Windows).
- Separador `,` o `;` (se detecta solo). Máximo **500 filas** y **2 MB**.
- Columnas (la primera fila son los encabezados; las marcadas con * son obligatorias):

`tipo_documento*` (CC, TI, RC, CE, PA, PPT) · `numero_documento*` · `nombres*` · `apellidos*` ·
`fecha_nacimiento*` (AAAA-MM-DD) · `email*` · `telefono` · `direccion` · `barrio` · `comuna` ·
`municipio` (por defecto Pereira) · `nombre_acudiente` · `telefono_acudiente` · `autoriza_datos*` (si/no)

## Reglas de la importación

1. Cada fila se valida con las mismas reglas del registro manual (CAR-01): formato de correo y
   documento, fecha válida, **autorización de tratamiento de datos** (`autoriza_datos = si`, Ley 1581)
   y **datos del acudiente para menores de edad**.
2. Si el documento o el correo **ya existen** en la plataforma, la fila se **omite** (no se
   sobrescriben datos). También se omiten las filas repetidas dentro del mismo archivo.
3. Por cada estudiante nuevo se crea su usuario con **clave temporal** (RN-02), que se muestra una
   sola vez en el resultado; en el primer ingreso deberá cambiarla (RN-03).
4. Una fila con error no impide importar las demás (cada fila va en su propio punto de guardado).
5. **Modo simulación** (`simular=true`, activo por defecto en la pantalla): valida todo el archivo y
   muestra qué pasaría, sin guardar nada.
6. Toda creación queda registrada en la auditoría (CAR-10).

## Resultado

```json
{
  "simulacion": false,
  "total_filas": 3,
  "creados":  [{"fila": 2, "documento": "5001", "nombre": "...", "email": "...", "clave_temporal": "..."}],
  "omitidos": [{"fila": 3, "documento": "1088...", "motivo": "Ya registrado en la plataforma"}],
  "errores":  [{"fila": 4, "documento": "5003", "errores": ["Para menores de edad se requieren ..."]}]
}
```

La numeración de filas coincide con la del archivo en Excel (la fila 1 son los encabezados).
