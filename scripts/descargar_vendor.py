"""
scripts/descargar_vendor.py
Descarga las versiones fijadas exactas de las librerías JS en dashboard/vendor/
junto con el registro de versiones y licencias para funcionamiento 100% offline (file://).
"""

from __future__ import annotations

from pathlib import Path
import urllib.request

RAIZ = Path(__file__).resolve().parent.parent
VENDOR = RAIZ / "dashboard" / "vendor"
VENDOR.mkdir(parents=True, exist_ok=True)

LIBS = [
    ("plotly-2.35.2.min.js", "https://cdn.plot.ly/plotly-2.35.2.min.js", "Plotly.js 2.35.2 — MIT License"),
    ("three-0.128.0.min.js", "https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js", "Three.js r128 (0.128.0) — MIT License"),
    ("d3-7.9.0.min.js", "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js", "D3.js 7.9.0 — ISC License"),
    ("wavesurfer-7.8.11.min.js", "https://cdn.jsdelivr.net/npm/wavesurfer.js@7.8.11/dist/wavesurfer.min.js", "wavesurfer.js 7.8.11 — BSD-3-Clause License"),
    ("gsap-3.12.5.min.js", "https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js", "GSAP 3.12.5 — GreenSock Standard No-Charge License"),
]


def main() -> None:
    licencias = ["Librerías JS vendorizadas (versiones exactas fijadas para ejecución offline):\n"]
    for nombre, url, lic in LIBS:
        destino = VENDOR / nombre
        if not destino.exists() or destino.stat().st_size < 1000:
            print(f"Descargando {nombre}...")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=45) as resp:
                destino.write_bytes(resp.read())
        kb = destino.stat().st_size / 1024
        print(f"  OK {nombre} ({kb:.1f} KB)")
        licencias.append(f"- {nombre}: {lic} | Origen: {url}")
    (VENDOR / "LICENSES.txt").write_text("\n".join(licencias) + "\n", encoding="utf-8")
    print("Registro de licencias escrito en dashboard/vendor/LICENSES.txt")


if __name__ == "__main__":
    main()
