"""
scripts/capturar_dashboard.py
Toma capturas de verificación visual (1920x1080 escritorio y 390x844 móvil) del dashboard
abierto directamente vía file:// usando Google Chrome en modo headless.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def capturar(url: str, destino: Path, ancho: int, alto: int) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(CHROME),
        "--headless=new",
        "--disable-gpu",
        "--allow-file-access-from-files",
        "--virtual-time-budget=4000",
        f"--window-size={ancho},{alto}",
        f"--screenshot={destino}",
        url,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Captura generada: {destino} ({destino.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    if not CHROME.exists():
        raise SystemExit(f"No se encontró Chrome en {CHROME}")
    index_url = (RAIZ / "dashboard" / "index.html").resolve().as_uri()
    out_dir = RAIZ / "resultados" / "capturas"
    capturar(index_url + "#slide=1", out_dir / "slide01_desktop_1920x1080.png", 1920, 1080)
    capturar(index_url + "#slide=5", out_dir / "slide05_audio_1920x1080.png", 1920, 1080)
    capturar(index_url + "#slide=13", out_dir / "slide13_perfil_1920x1080.png", 1920, 1080)
    capturar(index_url + "#slide=15", out_dir / "slide15_transformers_1920x1080.png", 1920, 1080)
    capturar(index_url + "#slide=13", out_dir / "slide13_mobile_390x844.png", 390, 844)


if __name__ == "__main__":
    main()
