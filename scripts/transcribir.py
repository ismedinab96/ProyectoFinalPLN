"""
scripts/transcribir.py
Transcribe en local un audio de entrevista con faster-whisper (modelo medium o small)
con marcas de tiempo por palabra para alinear el fragmento del dashboard.
La transcripción oficial del análisis lingüístico es siempre la revisada manualmente.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np


def _audio_a_numpy(ruta_audio: Path) -> np.ndarray:
    """Decodifica el audio a mono 16 kHz float32 evitando incompatibilidades de PyAV."""
    try:
        import av

        with av.open(str(ruta_audio), mode="r") as container:
            resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
            bloques = []
            for frame in container.decode(audio=0):
                for rf in resampler.resample(frame):
                    bloques.append(rf.to_ndarray())
        if not bloques:
            raise ValueError("El audio no contiene frames decodificables.")
        return np.concatenate(bloques).astype(np.float32) / 32768.0
    except Exception:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            try:
                import imageio_ffmpeg

                ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                ffmpeg_bin = None
        if not ffmpeg_bin:
            raise SystemExit("No se pudo decodificar el audio (PyAV) ni se encontró ffmpeg en el PATH.") from None
        raw = subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(ruta_audio), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
            capture_output=True, check=True,
        ).stdout
        return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def transcribir_audio(ruta_audio: Path, ruta_salida: Path, modelo: str = "medium", idioma: str = "es") -> None:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SystemExit(
            "faster-whisper no está instalado. Instálalo en local con: pip install faster-whisper"
        ) from exc

    model = WhisperModel(modelo, device="cpu", compute_type="int8")
    audio_np = _audio_a_numpy(ruta_audio)
    segments, info = model.transcribe(audio_np, language=idioma, word_timestamps=True)

    palabras = []
    segmentos_out = []
    for seg in segments:
        seg_pal = []
        if seg.words:
            for w in seg.words:
                item = {
                    "palabra": w.word.strip(),
                    "inicio": round(float(w.start), 3),
                    "fin": round(float(w.end), 3),
                }
                palabras.append(item)
                seg_pal.append(item)
        segmentos_out.append({
            "inicio": round(float(seg.start), 3),
            "fin": round(float(seg.end), 3),
            "texto": seg.text.strip(),
            "palabras": seg_pal,
        })

    resultado = {
        "archivo_audio": ruta_audio.name,
        "idioma_detectado": info.language,
        "duracion_seg": round(float(info.duration), 2),
        "modelo": modelo,
        "segmentos": segmentos_out,
        "palabras": palabras,
    }
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Alineación exportada: {ruta_salida} ({len(palabras)} palabras)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Alineación local por palabra con faster-whisper.")
    parser.add_argument("--audio", required=True, help="Ruta al archivo de audio (.wav/.m4a/.mp3)")
    parser.add_argument("--salida", default="resultados/alineacion_whisper.json", help="JSON de salida")
    parser.add_argument("--modelo", default="medium", choices=["small", "medium", "large-v3"])
    args = parser.parse_args()
    transcribir_audio(Path(args.audio), Path(args.salida), modelo=args.modelo)


if __name__ == "__main__":
    main()
