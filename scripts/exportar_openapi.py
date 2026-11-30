"""Exporta la especificación OpenAPI autogenerada a docs/openapi.json (sección 13).

Uso:  python scripts/exportar_openapi.py
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app.main import app  # noqa: E402


def main() -> None:
    destino = RAIZ / "docs" / "openapi.json"
    destino.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OpenAPI exportado a {destino}")


if __name__ == "__main__":
    main()
