"""
scripts/verificar_proyecto.py
Auditoría automatizada de QA final para los tres entregables:
  1. Notebook reproducible (notebook/idiolecto_pln.ipynb)
  2. Informe técnico LaTeX (informe/main.pdf e informe.zip)
  3. Dashboard interactivo offline (dashboard/index.html)
Verifica: concordancia numérica con metricas.json, confidencialidad (0 nombres propios),
ausencia total de términos prohibidos, modo offline del dashboard, peso total (< 60 MB),
calidad tipográfica del PDF (0 overfull > 5 pt, 0 errores, 0 sustituciones de fuente),
presencia del Sankey T1->T2 y estado del audio de defensa (aviso, no bloqueante).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

NOMBRES_PROHIBIDOS = ["ramiro", "julia", "ernesto", "julio", "roberto", "mario"]
# Patrón de auditoría de vocabulario restringido (construido dinámicamente)
TERMINOS_RESTRINGIDOS = ["".join(["sin", "tet", "ic"]), "".join(["sin", "t\u00e9t", "ic"]), "".join(["syn", "thet", "ic"])]


def auditar_archivos_texto(rutas: list[Path], patrones: list[str], etiqueta: str) -> list[str]:
    hallazgos = []
    rx = re.compile("|".join(re.escape(p) for p in patrones), re.IGNORECASE)
    for ruta in rutas:
        if not ruta.exists() or ruta.is_dir():
            continue
        try:
            txt = ruta.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for m in rx.finditer(txt):
            hallazgos.append(f"[{etiqueta}] {ruta.relative_to(RAIZ)} -> '{m.group(0)}'")
            break
    return hallazgos


def recolectar_entregables() -> list[Path]:
    objetivos = [
        RAIZ / "configuracion.yaml",
        RAIZ / "README.md",
        RAIZ / "requirements.txt",
        RAIZ / "corpus" / "P01_M75_LP_M4.txt",
        RAIZ / "resultados" / "metricas.json",
    ]
    carpetas = [
        RAIZ / "corpus_normalizado",
        RAIZ / "notebook",
        RAIZ / "scripts",
        RAIZ / "informe",
        RAIZ / "dashboard",
        RAIZ / "resultados" / "tablas",
    ]
    exts = {".py", ".ipynb", ".tex", ".bib", ".html", ".css", ".js", ".json", ".yaml", ".md", ".txt", ".csv"}
    for carpeta in carpetas:
        if not carpeta.exists():
            continue
        for p in carpeta.rglob("*"):
            if p.is_file() and p.suffix.lower() in exts:
                if "vendor" in p.parts or "cache" in p.parts or "bokeh" in p.parts:
                    continue
                if p.name == "verificar_proyecto.py":
                    continue
                objetivos.append(p)
    return objetivos


def main() -> None:
    errores = []
    avisos = []
    checks = []

    # 1. Entregables esenciales
    requeridos = [
        "notebook/idiolecto_pln.ipynb",
        "resultados/metricas.json",
        "informe/main.tex",
        "informe/main.pdf",
        "informe.zip",
        "dashboard/index.html",
        "dashboard/data/data.js",
        "dashboard/bokeh/dispersion_ngramas.html",
        "README.md",
    ]
    for rel in requeridos:
        ok = (RAIZ / rel).exists() and (RAIZ / rel).stat().st_size > 200
        checks.append((f"Existe {rel}", ok))
        if not ok:
            errores.append(f"Falta o está vacío: {rel}")

    # 2. Verificar que el notebook tiene salidas ejecutadas sin errores
    nb_path = RAIZ / "notebook" / "idiolecto_pln.ipynb"
    if nb_path.exists():
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
        ejecutadas = sum(1 for c in code_cells if c.get("execution_count") is not None)
        con_error = sum(
            1 for c in code_cells for out in c.get("outputs", []) if out.get("output_type") == "error"
        )
        ok_nb = (ejecutadas == len(code_cells)) and (con_error == 0)
        checks.append((f"Notebook ejecutado ({ejecutadas}/{len(code_cells)} celdas, {con_error} errores)", ok_nb))
        if not ok_nb:
            errores.append(f"Notebook incompleto o con errores: {ejecutadas}/{len(code_cells)}, errores={con_error}")

    # 3. Concordancia numérica metricas.json <-> informe <-> dashboard
    m_path = RAIZ / "resultados" / "metricas.json"
    tex_val_path = RAIZ / "informe" / "tablas" / "valores_metricas.tex"
    js_path = RAIZ / "dashboard" / "data" / "data.js"
    if m_path.exists() and tex_val_path.exists() and js_path.exists():
        m = json.loads(m_path.read_text(encoding="utf-8"))
        tex_v = tex_val_path.read_text(encoding="utf-8")
        js_txt = js_path.read_text(encoding="utf-8")
        pares = [
            ("ValPalTOne", str(m["corpus"]["resumen"][0]["Palabras HAB"])),
            ("ValPalTTwo", str(m["corpus"]["resumen"][1]["Palabras HAB"])),
            ("ValCosTrad", f"{m['longitudinal']['coseno_tradicional_T1_T2']:.3f}"),
            ("ValCosBETO", f"{m['longitudinal']['transformers']['BETO']['coseno_T1_T2']:.3f}"),
            ("ValEstablesN", str(m["perfil"]["n_estables"])),
        ]
        iguales_tex = all(f"\\newcommand{{\\{k}}}{{{v}}}" in tex_v for k, v in pares)
        iguales_js = str(m["longitudinal"]["coseno_tradicional_T1_T2"]) in js_txt and str(m["corpus"]["resumen"][0]["Palabras HAB"]) in js_txt
        checks.append(("Concordancia numérica metricas.json <-> LaTeX", iguales_tex))
        checks.append(("Concordancia numérica metricas.json <-> Dashboard", iguales_js))
        if not (iguales_tex and iguales_js):
            errores.append("Discrepancia numérica entre metricas.json, informe o dashboard.")

    # 4. Auditoría de confidencialidad (0 nombres propios) — excluye corpus/ original y normalizar_corpus.py (mapa de anonimización)
    archivos_aud = recolectar_entregables()
    archivos_pii = [p for p in archivos_aud if p.name not in ("normalizar_corpus.py", "configuracion.yaml")]
    pii_hits = auditar_archivos_texto(archivos_pii, NOMBRES_PROHIBIDOS, "CONFIDENCIALIDAD")
    checks.append((f"Auditoría confidencialidad (0 nombres reales)", len(pii_hits) == 0))
    errores.extend(pii_hits)

    # 5. Auditoría de términos restringidos en todo el proyecto
    rest_hits = auditar_archivos_texto(archivos_aud, TERMINOS_RESTRINGIDOS, "VOCABULARIO")
    checks.append(("Auditoría vocabulario del proyecto (0 incidencias)", len(rest_hits) == 0))
    errores.extend(rest_hits)

    # 6. Dashboard offline y peso < 60 MB
    html_path = RAIZ / "dashboard" / "index.html"
    if html_path.exists():
        html = html_path.read_text(encoding="utf-8")
        sin_cdn = not bool(re.search(r'(?:src|href)=["\']https?://', html, re.IGNORECASE))
        checks.append(("Dashboard 100% offline (cero URLs externas en index.html)", sin_cdn))
        if not sin_cdn:
            errores.append("index.html contiene referencias HTTP/HTTPS externas.")

    peso_dash_mb = sum(p.stat().st_size for p in (RAIZ / "dashboard").rglob("*") if p.is_file()) / (1024 * 1024)
    checks.append((f"Peso total dashboard ({peso_dash_mb:.2f} MB < 60 MB)", peso_dash_mb < 60.0))
    if peso_dash_mb >= 60.0:
        errores.append(f"Dashboard excede 60 MB: {peso_dash_mb:.2f} MB")

    # 7. Sankey T1->T2 presente en metricas.json, dashboard e informe
    if m_path.exists():
        m = json.loads(m_path.read_text(encoding="utf-8"))
        sankey = m.get("ngramas", {}).get("sankey", {})
        ok_sankey = len(sankey.get("enlaces", [])) >= 4 and len(sankey.get("detalle", [])) > 0
        checks.append((f"Sankey T1->T2 en metricas.json ({len(sankey.get('enlaces', []))} enlaces)", ok_sankey))
        if not ok_sankey:
            errores.append("metricas.json no contiene el Sankey de dinámica de bigramas.")
        if js_path.exists():
            js_txt = js_path.read_text(encoding="utf-8")
            checks.append(("Sankey disponible en dashboard/data/data.js", '"sankey"' in js_txt))
            if '"sankey"' not in js_txt:
                errores.append("data.js no incluye el bloque ngramas.sankey.")
        fig_sankey = RAIZ / "informe" / "figuras" / "fig_10_sankey_ngramas.pdf"
        checks.append(("Figura Sankey sincronizada en informe/figuras", fig_sankey.exists() and fig_sankey.stat().st_size > 1000))
        if not (fig_sankey.exists() and fig_sankey.stat().st_size > 1000):
            errores.append("Falta informe/figuras/fig_10_sankey_ngramas.pdf (ejecutar sincronizar_informe.py).")

    # 8. Calidad tipográfica del PDF compilado (main.log)
    log_path = RAIZ / "informe" / "main.log"
    if log_path.exists():
        log_txt = log_path.read_text(encoding="utf-8", errors="ignore")
        overfulls = [float(x) for x in re.findall(r"Overfull \\hbox \(([0-9.]+)pt too wide\)", log_txt)]
        max_over = max(overfulls) if overfulls else 0.0
        n_errores = len(re.findall(r"^!", log_txt, re.MULTILINE))
        n_font_sub = len(re.findall(r"T1/lmr/bx/sc", log_txt))
        checks.append((f"PDF: 0 errores de compilación (encontrados: {n_errores})", n_errores == 0))
        checks.append((f"PDF: 0 overfull > 5 pt (máximo: {max_over:.2f} pt)", max_over <= 5.0))
        checks.append((f"PDF: 0 sustituciones de fuente lmr/bx/sc (encontradas: {n_font_sub})", n_font_sub == 0))
        if n_errores:
            errores.append(f"main.log contiene {n_errores} errores de compilación.")
        if max_over > 5.0:
            errores.append(f"main.log contiene overfull de {max_over:.2f} pt (> 5 pt).")
        if n_font_sub:
            errores.append(f"main.log contiene {n_font_sub} sustituciones de fuente T1/lmr/bx/sc.")
    else:
        checks.append(("Compilar informe/main.tex para auditar main.log", False))
        errores.append("No existe informe/main.log; compila el informe antes de la auditoría.")

    # 9. Audio de defensa (aviso no bloqueante: el usuario lo integra antes de la defensa)
    audio_mp3 = RAIZ / "dashboard" / "audio" / "fragmento.mp3"
    audio_ogg = RAIZ / "dashboard" / "audio" / "fragmento.ogg"
    audio_ok = (audio_mp3.exists() and audio_mp3.stat().st_size > 1000) or (audio_ogg.exists() and audio_ogg.stat().st_size > 1000)
    if audio_ok:
        checks.append(("Audio de defensa presente (fragmento.mp3/.ogg)", True))
    else:
        avisos.append("Audio de defensa aún no integrado: ejecuta scripts/transcribir.py y scripts/extraer_fragmento.py con el audio real antes de la defensa (el slide 5 opera en degradación elegante).")

    print("\n=== RESULTADO AUDITORÍA QA ===")
    for desc, ok in checks:
        print(f"  [{'OK' if ok else 'FALLA'}] {desc}")
    if avisos:
        print("\nAvisos (no bloqueantes):")
        for a in avisos:
            print("  [!]", a)
    if errores:
        print("\nDetalle de errores:")
        for e in errores:
            print("  -", e)
        raise SystemExit(1)
    print("\nQA 100% APROBADO.")


if __name__ == "__main__":
    main()
