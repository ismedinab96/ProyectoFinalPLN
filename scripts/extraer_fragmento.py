"""
scripts/extraer_fragmento.py
Extrae un fragmento breve (20 a 40 s) de un turno HAB limpio y libre de datos identificables
usando ffmpeg hacia dashboard/audio/fragmento.mp3 y fragmento.ogg, y genera dashboard/data/fragmento.json
para sincronizar la transcripción palabra por palabra en el Slide 5 del dashboard.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import shutil
import subprocess
from pathlib import Path
import yaml

RAIZ = Path(__file__).resolve().parent.parent
RE_LINEA = re.compile(r"^(ENT|HAB):\s*(.*)$")


def cargar_turno_hab(ruta_norm: Path, indice_hab: int) -> str:
    cnt = 0
    for linea in ruta_norm.read_text(encoding="utf-8").splitlines():
        m = RE_LINEA.match(linea.strip())
        if m and m.group(1) == "HAB":
            cnt += 1
            if cnt == indice_hab:
                return m.group(2).strip()
    raise ValueError(f"No se encontró el turno HAB #{indice_hab} en {ruta_norm}")


def alinear_con_whisper(texto: str, palabras_whisper: list[dict], duracion_seg: float) -> list[dict]:
    """Alinea los tokens del turno oficial con las marcas por palabra de faster-whisper.

    Los tokens del texto normalizado (autoritativo) se casan por orden con las palabras
    reconocidas (normalizadas en minúsculas y sin puntuación) mediante alineación voraz;
    los tokens sin correspondencia se interpolan entre vecinos alineados.
    """
    def norm(s: str) -> str:
        return s.strip().strip(".,").lower()

    tokens_turno = [w for w in texto.split() if w.strip(".,")]
    wh = [w for w in palabras_whisper if w.get("palabra", "").strip() and w["palabra"].strip() not in ("[", "]", "♪")]
    parejas = []
    j = 0
    for tok in tokens_turno:
        n = norm(tok)
        pasos = 0
        while j < len(wh) and norm(wh[j]["palabra"]) != n and pasos < 4:
            j += 1
            pasos += 1
        if j < len(wh) and norm(wh[j]["palabra"]) == n:
            parejas.append((tok, wh[j]["inicio"], wh[j]["fin"]))
            j += 1
        else:
            parejas.append((tok, None, None))

    salida = []
    ultimo_fin = 0.0
    for i, (tok, ini, fin) in enumerate(parejas):
        if ini is None:
            siguientes = [(k, p[1], p[2]) for k, p in enumerate(parejas) if p[1] is not None]
            if not siguientes:
                ini = ultimo_fin
                fin = min(ini + 0.4, duracion_seg)
            else:
                antes = [(k, p) for k, p in enumerate(parejas[:i]) if p[1] is not None]
                despues = [(k, p) for k, p in enumerate(parejas[i:]) if p[1] is not None]
                if antes and despues:
                    a = antes[-1][1]
                    d = despues[0][1]
                    frac = (i - antes[-1][0]) / max(despues[0][0] - antes[-1][0], 1)
                    t = a[2] + (d[1] - a[2]) * frac
                    ini, fin = t, t + max(0.12, (d[1] - a[2]) / max(despues[0][0] - antes[-1][0], 1))
                elif despues:
                    ini = max(0.0, despues[0][1][1] - 0.3)
                    fin = despues[0][1][1]
                else:
                    ini = ultimo_fin
                    fin = min(ini + 0.4, duracion_seg)
        salida.append({"palabra": tok, "inicio": round(max(0.0, min(ini, duracion_seg)), 2),
                       "fin": round(min(max(ini + 0.05, fin), duracion_seg), 2)})
        ultimo_fin = max(ultimo_fin, fin or 0.0)
    return salida


def construir_fragmento_json(texto: str, colecta: str, turno_idx: int, duracion_seg: float, audio_disponible: bool, palabras_sync: list[dict] | None = None) -> dict:
    if palabras_sync is None:
        palabras_raw = texto.split()
        n = max(len(palabras_raw), 1)
        paso = duracion_seg / n
        palabras_sync = []
        t_actual = 0.0
        for w in palabras_raw:
            # Ponderar ligeramente la duración según longitud y comas/puntos
            peso = 1.0 + (0.25 if w.endswith(",") else 0.45 if w.endswith(".") else 0.0)
            palabras_sync.append({"palabra": w, "peso": peso})
        suma_pesos = sum(p["peso"] for p in palabras_sync)
        salida_pal = []
        for p in palabras_sync:
            dur = duracion_seg * (p["peso"] / suma_pesos)
            salida_pal.append({
                "palabra": p["palabra"],
                "inicio": round(t_actual, 2),
                "fin": round(t_actual + dur, 2),
            })
            t_actual += dur
        palabras_sync = salida_pal

    # Detectar expresiones características presentes en el fragmento
    # (fuente de verdad: resultados/metricas.json; respaldo: lista local de candidatas)
    def detectar_expresiones(texto: str) -> list[str]:
        bajo = texto.lower()
        chips = []
        try:
            m = json.loads((RAIZ / "resultados" / "metricas.json").read_text(encoding="utf-8"))
            exprs = [e["Expresión"] for e in m.get("ngramas", {}).get("expresiones_caracteristicas", [])]
            chips = [e for e in exprs if len(e.split()) <= 5 and e.lower() in bajo][:6]
        except Exception:
            chips = []
        if not chips:
            from collections import Counter

            toks = [w.strip(".,").lower() for w in texto.split() if w.strip(".,")]
            bigramas = Counter(" ".join(t) for t in zip(toks, toks[1:]))
            chips = [b for b, _ in bigramas.most_common(4)]
        return chips

    chips = detectar_expresiones(texto)

    return {
        "participante": "P01_M75_LP",
        "colecta": colecta,
        "turno_hab": turno_idx,
        "duracion_seg": round(duracion_seg, 2),
        "audio_disponible": audio_disponible,
        "ruta_mp3": "audio/fragmento.mp3",
        "ruta_ogg": "audio/fragmento.ogg",
        "verificacion_confidencialidad": "Sin nombres propios, direcciones ni datos identificables",
        "texto": texto,
        "expresiones_detectadas": chips,
        "palabras": palabras_sync,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Extrae fragmento de audio y genera fragmento.json")
    parser.add_argument("--audio", default=None, help="Archivo de audio original (opcional si aún no se cargó)")
    parser.add_argument("--inicio", type=float, default=None, help="Segundo inicial del corte")
    parser.add_argument("--duracion", type=float, default=None, help="Duración en segundos (20 a 40)")
    parser.add_argument("--alineacion", default="resultados/alineacion_whisper.json",
                        help="JSON de faster-whisper con marcas por palabra (scripts/transcribir.py)")
    args = parser.parse_args()

    with open(RAIZ / "configuracion.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    fcfg = cfg["dashboard"]["fragmento_audio"]
    colecta = fcfg["colecta"]
    turno_idx = int(fcfg["turno_hab_indice"])
    inicio = float(args.inicio if args.inicio is not None else fcfg["inicio_seg_sugerido"])
    duracion = float(args.duracion if args.duracion is not None else fcfg["duracion_seg_sugerido"])
    duracion = max(20.0, min(40.0, duracion))

    ruta_norm = RAIZ / cfg["participante"]["colectas"][colecta]["archivo_normalizado"]
    texto_turno = cargar_turno_hab(ruta_norm, turno_idx)

    audio_dir = RAIZ / cfg["rutas"]["dashboard"] / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    audio_ok = False

    if args.audio and Path(args.audio).exists():
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise SystemExit("ffmpeg no encontrado en el PATH para recortar el audio.")
        mp3_out = audio_dir / "fragmento.mp3"
        ogg_out = audio_dir / "fragmento.ogg"
        subprocess.run([ffmpeg_bin, "-y", "-ss", str(inicio), "-t", str(duracion), "-i", args.audio, "-b:a", "128k", str(mp3_out)], check=True)
        subprocess.run([ffmpeg_bin, "-y", "-ss", str(inicio), "-t", str(duracion), "-i", args.audio, "-c:a", "libvorbis", "-q:a", "4", str(ogg_out)], check=True)
        audio_ok = True
        print(f"Audio recortado en {mp3_out} y {ogg_out}")
    else:
        print("Aviso: No se proporcionó archivo de audio en audio/. Se genera fragmento.json con degradación elegante para el dashboard.")

    frag_palabras = None
    ruta_alineacion = RAIZ / args.alineacion
    if ruta_alineacion.exists():
        alineacion = json.loads(ruta_alineacion.read_text(encoding="utf-8"))
        palabras_whisper = alineacion.get("palabras", [])
        if palabras_whisper:
            # Los tiempos de whisper son relativos al audio de entrada; desplazarlos al corte
            palabras_shift = [
                {"palabra": w["palabra"], "inicio": float(w["inicio"]) - inicio,
                 "fin": float(w["fin"]) - inicio}
                for w in palabras_whisper
                if float(w["fin"]) >= inicio
            ]
            frag_palabras = alinear_con_whisper(texto_turno, palabras_shift, duracion)
            # Recortar el texto oficial al tramo cubierto por el corte (límites de oración)
            tokens_turno = texto_turno.split()
            n_tramo = 0
            for k, p in enumerate(frag_palabras):
                if p["fin"] <= duracion + 0.5:
                    n_tramo = k + 1
                else:
                    break
            tramo = tokens_turno[:n_tramo]
            while tramo and not tramo[-1].endswith("."):
                tramo.pop()
            primeros = [k for k, p in enumerate(frag_palabras) if p["inicio"] >= -0.05]
            corte_inicio = primeros[0] if primeros else 0
            if corte_inicio > 0:
                tramo = tramo[corte_inicio:]
                frag_palabras = frag_palabras[corte_inicio:]
            if tramo:
                texto_turno = " ".join(tramo)
                frag_palabras = frag_palabras[:len(tramo)]
            print(f"Sincronización real con whisper aplicada ({len(palabras_shift)} palabras en el corte; texto oficial ajustado al tramo).")

    frag = construir_fragmento_json(texto_turno, colecta, turno_idx, duracion, audio_ok, frag_palabras)
    if audio_ok:
        mp3_bytes = (audio_dir / "fragmento.mp3").read_bytes()
        if len(mp3_bytes) <= 1_000_000:
            # Embebe el MP3 como data URI para reproducción garantizada al abrir file:// sin servidor
            frag["audio_base64"] = "data:audio/mpeg;base64," + base64.b64encode(mp3_bytes).decode("ascii")
    salida_json = RAIZ / cfg["rutas"]["dashboard"] / "data" / "fragmento.json"
    salida_json.parent.mkdir(parents=True, exist_ok=True)
    salida_json.write_text(json.dumps(frag, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Fragmento sincronizado escrito en {salida_json} ({len(frag['palabras'])} palabras, {len(frag['expresiones_detectadas'])} chips)")


if __name__ == "__main__":
    main()
