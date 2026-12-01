"""
scripts/exportar_dashboard.py
Convierte resultados/metricas.json y dashboard/data/fragmento.json en dashboard/data/data.js
(window.IDIO_DATA = {...}) para que el dashboard abra con doble clic (file://) sin servidor ni internet.
"""

from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def main() -> None:
    ruta_metricas = RAIZ / "resultados" / "metricas.json"
    ruta_fragmento = RAIZ / "dashboard" / "data" / "fragmento.json"
    ruta_salida = RAIZ / "dashboard" / "data" / "data.js"

    if not ruta_metricas.exists():
        raise SystemExit("No existe resultados/metricas.json. Ejecuta primero el notebook.")

    datos = json.loads(ruta_metricas.read_text(encoding="utf-8"))
    if ruta_fragmento.exists():
        datos["fragmento_audio"] = json.loads(ruta_fragmento.read_text(encoding="utf-8"))
    else:
        datos["fragmento_audio"] = None

    contenido = (
        "/* Generado automáticamente por scripts/exportar_dashboard.py desde resultados/metricas.json */\n"
        "window.IDIO_DATA = " + json.dumps(datos, ensure_ascii=False, indent=2) + ";\n"
    )
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text(contenido, encoding="utf-8")
    print(f"Datos exportados al dashboard: {ruta_salida} ({ruta_salida.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
