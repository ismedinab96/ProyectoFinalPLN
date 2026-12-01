"""
scripts/normalizar_corpus.py
Valida las transcripciones originales (M0/T1 y M4/T2) según el protocolo estandarizado,
aplica anonimización documentada de nombres propios y normalización mecánica controlada,
y escribe las versiones normalizadas en corpus_normalizado/.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
import yaml

RAIZ = Path(__file__).resolve().parent.parent
RE_LINEA = re.compile(r"^(ENT|HAB):\s*(.*)$")
RE_TOKEN = re.compile(r"\([a-záéíóúüñ]+\)|[a-záéíóúüñ]+-?")


def cargar_config() -> dict:
    with open(RAIZ / "configuracion.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def validar_texto(nombre: str, texto: str, etiquetas_ok: set[str]) -> list[dict]:
    problemas = []
    for num_linea, linea in enumerate(texto.splitlines(), start=1):
        if not linea.strip():
            continue
        m = RE_LINEA.match(linea)
        if not m:
            problemas.append(
                {"archivo": nombre, "linea": num_linea, "problema": "La línea no empieza con ENT: o HAB:"}
            )
            continue
        cuerpo = m.group(2)
        if re.search(r"\d", cuerpo):
            problemas.append(
                {"archivo": nombre, "linea": num_linea, "problema": "Contiene dígitos; los números deben ir con letras"}
            )
        if re.search(r"[¿?¡!\"“”«»;:]|\.\.\.|…", cuerpo):
            problemas.append(
                {"archivo": nombre, "linea": num_linea, "problema": "Signos de puntuación fuera de norma (solo comas y puntos)"}
            )
        if cuerpo != cuerpo.lower():
            problemas.append(
                {"archivo": nombre, "linea": num_linea, "problema": "Mayúsculas en el cuerpo (solo ENT: y HAB: van en mayúscula)"}
            )
        for et in re.findall(r"\(([^)]*)\)", cuerpo):
            if et not in etiquetas_ok:
                problemas.append(
                    {"archivo": nombre, "linea": num_linea, "problema": f"Etiqueta no autorizada: ({et})"}
                )
        if re.search(r"\b(?:eh{2,}|ehe+|mm+|uy+|a+h{2,})\b", cuerpo):
            problemas.append(
                {"archivo": nombre, "linea": num_linea, "problema": "Muletilla fuera de norma (solo eh, este, em, ah)"}
            )
        if "'" in cuerpo or "’" in cuerpo:
            problemas.append(
                {"archivo": nombre, "linea": num_linea, "problema": "Contiene apóstrofes"}
            )
    return problemas


def normalizar_y_anonimizar(texto: str, mapa_anon: dict[str, str]) -> tuple[str, list[dict]]:
    cambios = []
    lineas_out = []
    for num_linea, linea in enumerate(texto.splitlines(), start=1):
        if not linea.strip():
            continue
        m = RE_LINEA.match(linea.strip())
        if not m:
            lineas_out.append(linea.strip())
            continue
        hablante, cuerpo = m.group(1), m.group(2)
        cuerpo_norm = re.sub(r"\s+", " ", cuerpo.strip().lower())
        for orig, reemplazo in mapa_anon.items():
            orig_low = orig.lower()
            pref = r"\b" if orig_low[0].isalnum() else ""
            suf = r"\b" if orig_low[-1].isalnum() else ""
            patron = re.compile(pref + re.escape(orig_low) + suf)
            if patron.search(cuerpo_norm):
                cuerpo_norm = patron.sub(reemplazo, cuerpo_norm)
                cambios.append(
                    {"linea": num_linea, "hablante": hablante, "original": orig, "reemplazo": reemplazo}
                )
        cuerpo_norm = re.sub(r"\s+([,.])", r"\1", cuerpo_norm)
        lineas_out.append(f"{hablante}: {cuerpo_norm}")
    return "\n".join(lineas_out) + "\n", cambios


def contar_tokens_hab(texto: str) -> dict:
    turnos_ent, turnos_hab = 0, 0
    toks_hab_total = 0
    toks_hab_palabras = 0
    for linea in texto.splitlines():
        m = RE_LINEA.match(linea.strip())
        if not m:
            continue
        hab, cuerpo = m.group(1), m.group(2)
        if hab == "ENT":
            turnos_ent += 1
        else:
            turnos_hab += 1
            toks = RE_TOKEN.findall(cuerpo.lower())
            toks_hab_total += len(toks)
            toks_hab_palabras += sum(1 for t in toks if not t.startswith("(") and not t.endswith("-"))
    return {
        "turnos_ent": turnos_ent,
        "turnos_hab": turnos_hab,
        "tokens_hab_total": toks_hab_total,
        "palabras_hab": toks_hab_palabras,
    }


def main() -> None:
    cfg = cargar_config()
    etiquetas_ok = set(cfg["reglas_transcripcion"]["etiquetas_permitidas"])
    mapa_anon = cfg["reglas_transcripcion"]["anonimizacion_mapa"]

    os.makedirs(RAIZ / cfg["rutas"]["corpus_normalizado"], exist_ok=True)
    os.makedirs(RAIZ / cfg["rutas"]["resultados"], exist_ok=True)

    informe_verif = {"participante": cfg["participante"]["codigo"], "colectas": {}}

    for clave in ("T1", "T2"):
        info = cfg["participante"]["colectas"][clave]
        ruta_orig = RAIZ / info["archivo_original"]
        ruta_norm = RAIZ / info["archivo_normalizado"]
        texto_orig = ruta_orig.read_text(encoding="utf-8")

        problemas_orig = validar_texto(ruta_orig.name, texto_orig, etiquetas_ok)
        texto_norm, cambios = normalizar_y_anonimizar(texto_orig, mapa_anon)
        ruta_norm.write_text(texto_norm, encoding="utf-8")
        problemas_norm = validar_texto(ruta_norm.name, texto_norm, etiquetas_ok)
        stats = contar_tokens_hab(texto_norm)

        informe_verif["colectas"][clave] = {
            "etiqueta": info["etiqueta"],
            "archivo_original": info["archivo_original"],
            "archivo_normalizado": info["archivo_normalizado"],
            "problemas_original": problemas_orig,
            "problemas_normalizado": problemas_norm,
            "cambios_anonimizacion": cambios,
            "estadisticas": stats,
        }

    t1_pal = informe_verif["colectas"]["T1"]["estadisticas"]["palabras_hab"]
    t2_pal = informe_verif["colectas"]["T2"]["estadisticas"]["palabras_hab"]
    diff_pct = abs(t2_pal - t1_pal) / max(t1_pal, 1) * 100.0
    informe_verif["diferencia_extension_pct"] = round(diff_pct, 2)
    informe_verif["alerta_extension_gt_30pct"] = diff_pct > 30.0

    salida_json = RAIZ / cfg["rutas"]["resultados"] / "verificacion_corpus.json"
    salida_json.write_text(json.dumps(informe_verif, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(informe_verif, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
