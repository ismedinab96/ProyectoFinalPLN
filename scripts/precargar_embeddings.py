"""
scripts/precargar_embeddings.py
Descarga y calcula en local los embeddings contextuales de BETO y mBERT para los turnos HAB
de T1 y T2, guardando el resultado en resultados/cache/embeddings_transformers.npz
para permitir la ejecución rápida y offline del notebook.
"""

from __future__ import annotations

import re
from pathlib import Path
import numpy as np
import yaml
import nltk
import torch
from transformers import AutoTokenizer, AutoModel

RAIZ = Path(__file__).resolve().parent.parent
RE_LINEA = re.compile(r"^(ENT|HAB):\s*(.*)$")


def cargar_turnos_hab_limpios(ruta: Path) -> list[str]:
    turnos = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        m = RE_LINEA.match(linea.strip())
        if not m or m.group(1) != "HAB":
            continue
        cuerpo = m.group(2).strip().lower()
        cuerpo = re.sub(r"\([^)]*\)", " ", cuerpo)
        cuerpo = re.sub(r"\b[a-záéíóúüñ]+-\s*", " ", cuerpo)
        cuerpo = re.sub(r"\s+", " ", cuerpo).strip()
        turnos.append(cuerpo)
    return turnos


def codificar_modelo(nombre_modelo: str, t1: list[str], t2: list[str], seed: int):
    torch.manual_seed(seed)
    print(f"Cargando modelo {nombre_modelo}...")
    tok = AutoTokenizer.from_pretrained(nombre_modelo)
    mod = AutoModel.from_pretrained(nombre_modelo)
    mod.eval()

    def enc_lista(lista):
        vecs = []
        with torch.no_grad():
            for txt in lista:
                enc = tok(txt, return_tensors="pt", truncation=True, max_length=512, padding=True)
                out = mod(**enc)
                mask = enc["attention_mask"].unsqueeze(-1).float()
                pooled = (out.last_hidden_state * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-6)
                v = pooled.squeeze(0).cpu().numpy()
                v = v / np.linalg.norm(v)
                vecs.append(v)
        return np.vstack(vecs)

    return enc_lista(t1), enc_lista(t2)


def main() -> None:
    nltk.download("stopwords", quiet=True)
    with open(RAIZ / "configuracion.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    seed = int(cfg["reproducibilidad"]["seed"])
    t1 = cargar_turnos_hab_limpios(RAIZ / cfg["participante"]["colectas"]["T1"]["archivo_normalizado"])
    t2 = cargar_turnos_hab_limpios(RAIZ / cfg["participante"]["colectas"]["T2"]["archivo_normalizado"])
    print(f"Turnos HAB cargados: T1={len(t1)}, T2={len(t2)}")

    beto_T1, beto_T2 = codificar_modelo(cfg["reproducibilidad"]["modelo_beto"], t1, t2, seed)
    mbert_T1, mbert_T2 = codificar_modelo(cfg["reproducibilidad"]["modelo_mbert"], t1, t2, seed)

    cache_dir = RAIZ / cfg["rutas"]["cache"]
    cache_dir.mkdir(parents=True, exist_ok=True)
    destino = cache_dir / "embeddings_transformers.npz"
    np.savez_compressed(destino, beto_T1=beto_T1, beto_T2=beto_T2, mbert_T1=mbert_T1, mbert_T2=mbert_T2)
    print(f"Caché guardada en {destino} ({destino.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
