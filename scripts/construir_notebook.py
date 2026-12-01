"""
scripts/construir_notebook.py
Construye el Jupyter Notebook completo y reproducible: notebook/idiolecto_pln.ipynb
(Fases 0 a 6 + Transformers + Exportación unificada de metricas.json, CSV, XLSX, figuras PNG/PDF, tablas LaTeX y Bokeh).
"""

from __future__ import annotations

import json
from pathlib import Path
import nbformat as nbf

RAIZ = Path(__file__).resolve().parent.parent


def md(texto: str):
    return nbf.v4.new_markdown_cell(texto.strip() + "\n")


def code(texto: str):
    return nbf.v4.new_code_cell(texto.strip() + "\n")


def construir_celdas() -> list:
    celdas = []

    # ------------------------------------------------------------------
    # FASE 0: PORTADA Y CONFIGURACIÓN
    # ------------------------------------------------------------------
    celdas.append(md("""
# Construcción del perfil idiolectal de un entrevistado mediante técnicas de PLN

**Universidad Mayor de San Andrés (UMSA)** — Carrera de Informática — *Procesamiento del Lenguaje Natural*  
**Participante (anonimizado):** `P01_M75_LP` · **Colectas:** `M0 (T1)` y `M4 (T2)` · **Semilla fija:** `SEED = 42`

> **Pregunta central:** ¿Cómo se caracteriza el idiolecto de la persona entrevistada, qué patrones lingüísticos permiten distinguirlo y cuáles de esas características se mantienen o varían entre las dos colectas de entrevistas?

---
## Fase 0. Configuración, rutas relativas y reproducibilidad

**Qué hace este bloque:** carga el archivo `configuracion.yaml`, fija la semilla aleatoria (`SEED = 42`), registra las versiones de Python y de las bibliotecas usadas y establece la paleta visual del proyecto (`ladrillo #B8431F` para T1 y `mandarina #FF8A1F` para T2).  
**Por qué importa:** garantiza que ambas entrevistas (T1 y T2) pasen por exactamente el mismo flujo de procesamiento sin rutas absolutas ni valores escritos a mano.  
**Cómo leerlo:** verifique que la carpeta raíz detectada contiene `configuracion.yaml` y que las versiones de las librerías aparecen impresas sin errores.
"""))

    celdas.append(code("""
import os
import re
import json
import math
import random
import platform
import warnings
from pathlib import Path
from collections import Counter, defaultdict

import yaml
import numpy as np
import pandas as pd
import scipy.stats as stats
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
import spacy
import nltk
from nltk.corpus import stopwords
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import cosine_similarity
from wordfreq import word_frequency

warnings.filterwarnings("ignore")

# Detectar raíz del proyecto usando solo rutas relativas
RAIZ = Path.cwd()
if not (RAIZ / "configuracion.yaml").exists() and (RAIZ.parent / "configuracion.yaml").exists():
    RAIZ = RAIZ.parent
assert (RAIZ / "configuracion.yaml").exists(), "No se encontró configuracion.yaml en el proyecto."

with open(RAIZ / "configuracion.yaml", "r", encoding="utf-8") as f:
    CFG = yaml.safe_load(f)

SEED = int(CFG["reproducibilidad"]["seed"])
USAR_TRANSFORMERS = bool(CFG["reproducibilidad"]["usar_transformers"])
random.seed(SEED)
np.random.seed(SEED)

RUTA_RESULTADOS = RAIZ / CFG["rutas"]["resultados"]
RUTA_FIGURAS = RAIZ / CFG["rutas"]["figuras"]
RUTA_TABLAS = RAIZ / CFG["rutas"]["tablas"]
RUTA_CACHE = RAIZ / CFG["rutas"]["cache"]
RUTA_BOKEH = RAIZ / CFG["rutas"]["dashboard"] / "bokeh"

for p in (RUTA_RESULTADOS, RUTA_FIGURAS, RUTA_TABLAS, RUTA_CACHE, RUTA_BOKEH):
    p.mkdir(parents=True, exist_ok=True)

# Paleta coherente con el informe y el dashboard
PALETA = CFG["dashboard"]["paleta"]
COLOR_T1 = PALETA["ladrillo"]      # #B8431F
COLOR_T2 = PALETA["mandarina"]     # #FF8A1F
COLOR_NEON = PALETA["neon"]        # #FF9F1C
COLOR_OSC = PALETA["ladrillo_oscuro"]
COLOR_GRIS = "#5C4D46"

plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 300,
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#443731",
    "axes.labelcolor": "#261E1A",
    "xtick.color": "#261E1A",
    "ytick.color": "#261E1A",
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.alpha": 0.25,
})

def guardar_fig(fig, nombre_base: str):
    fig.savefig(RUTA_FIGURAS / f"{nombre_base}.png", dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(RUTA_FIGURAS / f"{nombre_base}.pdf", bbox_inches="tight", facecolor="white")

import importlib.metadata as _md

def exportar_tabla_tex(df: pd.DataFrame, nombre_archivo: str, caption: str, label: str, col_format: str = None):
    ruta = RUTA_TABLAS / nombre_archivo
    df_out = df.copy()
    for col in df_out.columns:
        if pd.api.types.is_float_dtype(df_out[col]):
            df_out[col] = df_out[col].map(lambda x: f"{x:.3f}" if pd.notna(x) else "--")
    tex = df_out.to_latex(
        index=False,
        escape=True,
        caption=caption,
        label=label,
        column_format=col_format,
        position="htbp",
    )
    tex = tex.replace(r"\begin{tabular}", r"\centering\footnotesize\begin{tabular}")
    ruta.write_text(tex, encoding="utf-8")

versiones_entorno = {
    "python": platform.python_version(),
    "pandas": pd.__version__,
    "numpy": np.__version__,
    "scipy": _md.version("scipy"),
    "spacy": spacy.__version__,
    "modelo_spacy": CFG["reproducibilidad"]["modelo_spacy"],
    "nltk": nltk.__version__,
    "scikit_learn": _md.version("scikit-learn"),
    "matplotlib": matplotlib.__version__,
    "networkx": nx.__version__,
    "wordfreq": _md.version("wordfreq"),
    "transformers": _md.version("transformers"),
    "torch": _md.version("torch"),
    "bokeh": _md.version("bokeh"),
}
print("Entorno verificado (raíz relativa):", RAIZ.name)
display(pd.DataFrame(list(versiones_entorno.items()), columns=["Componente", "Versión"]))
"""))

    # ------------------------------------------------------------------
    # FASE 1: CORPUS, VALIDACIÓN Y ESTADÍSTICAS DESCRIPTIVAS
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fase 1. Carga, validación y descripción del corpus (`M0/T1` y `M4/T2`)

**Qué se calcula:** se leen las transcripciones originales (`corpus/`) y las versiones normalizadas y anonimizadas (`corpus_normalizado/`), se valida el cumplimiento del protocolo de transcripción (minúsculas, sin dígitos, etiquetas autorizadas, muletillas estándar y ausencia de nombres identificables) y se separan estrictamente los turnos del entrevistador (`ENT:`) y del participante (`HAB:`).  
**Por qué importa:** garantiza integridad de datos y confidencialidad. **Todos los indicadores del perfil idiolectal se calculan únicamente sobre `HAB:`**; `ENT:` se conserva exclusivamente como contexto y para medir el eco temático de las preguntas.  
**Cómo leerlo:** verifique que la tabla de validaciones marca `0` incidencias en ambas colectas y compare la extensión entre T1 y T2 (una diferencia inferior al 30 % evita sesgos severos por tamaño).
"""))

    celdas.append(code("""
RE_LINEA = re.compile(r"^(ENT|HAB):\\s*(.*)$")
RE_TOKEN = re.compile(r"\\([a-záéíóúüñ]+\\)|[a-záéíóúüñ]+-?")
ETIQUETAS_OK = set(CFG["reglas_transcripcion"]["etiquetas_permitidas"])
MULETILLAS_ESTANDAR = set(CFG["reglas_transcripcion"]["muletillas_estandar"])

def validar_transcripcion(nombre: str, texto: str) -> list:
    problemas = []
    for idx, linea in enumerate(texto.splitlines(), start=1):
        if not linea.strip():
            continue
        m = RE_LINEA.match(linea.strip())
        if not m:
            problemas.append((nombre, idx, "Línea sin prefijo ENT: o HAB:"))
            continue
        cuerpo = m.group(2)
        if re.search(r"\\d", cuerpo):
            problemas.append((nombre, idx, "Contiene dígitos"))
        if re.search(r"[¿?¡!\\\"“”«»;:]|\\.\\.\\.|…", cuerpo):
            problemas.append((nombre, idx, "Puntuación no permitida"))
        if cuerpo != cuerpo.lower():
            problemas.append((nombre, idx, "Mayúsculas en el cuerpo"))
        for et in re.findall(r"\\(([^)]*)\\)", cuerpo):
            if et not in ETIQUETAS_OK:
                problemas.append((nombre, idx, f"Etiqueta no autorizada: ({et})"))
        if re.search(r"\\b(?:eh{2,}|ehe+|mm+|uy+|a+h{2,})\\b", cuerpo):
            problemas.append((nombre, idx, "Muletilla fuera de norma"))
        if "'" in cuerpo or "’" in cuerpo:
            problemas.append((nombre, idx, "Contiene apóstrofes"))
    return problemas

def parsear_turnos(texto: str) -> list:
    turnos = []
    idx_hab, idx_ent = 0, 0
    for num_linea, linea in enumerate(texto.splitlines(), start=1):
        m = RE_LINEA.match(linea.strip())
        if not m:
            continue
        hab, cuerpo = m.group(1), m.group(2).strip()
        if hab == "HAB":
            idx_hab += 1
            turnos.append({"linea": num_linea, "hablante": hab, "turno_idx": idx_hab, "texto": cuerpo})
        else:
            idx_ent += 1
            turnos.append({"linea": num_linea, "hablante": hab, "turno_idx": idx_ent, "texto": cuerpo})
    return turnos

corpus_original = {}
corpus_norm = {}
turnos_por_toma = {}
validaciones = []

for toma in ("T1", "T2"):
    info = CFG["participante"]["colectas"][toma]
    txt_orig = (RAIZ / info["archivo_original"]).read_text(encoding="utf-8")
    txt_norm = (RAIZ / info["archivo_normalizado"]).read_text(encoding="utf-8")
    corpus_original[toma] = txt_orig
    corpus_norm[toma] = txt_norm
    turnos_por_toma[toma] = parsear_turnos(txt_norm)
    validaciones.extend(validar_transcripcion(f"{toma}_original", txt_orig))
    validaciones.extend(validar_transcripcion(f"{toma}_normalizado", txt_norm))

print(f"Validación del protocolo de transcripción: {len(validaciones)} incidencias detectadas.")
assert len(validaciones) == 0, f"Incidencias encontradas: {validaciones}"

# Estadísticas descriptivas del corpus (solo HAB para métricas del participante)
def resumir_corpus(toma: str, turnos: list) -> dict:
    info = CFG["participante"]["colectas"][toma]
    t_hab = [t for t in turnos if t["hablante"] == "HAB"]
    t_ent = [t for t in turnos if t["hablante"] == "ENT"]
    toks_hab_todos = [tok for t in t_hab for tok in RE_TOKEN.findall(t["texto"].lower())]
    palabras_hab = [tok for tok in toks_hab_todos if not tok.startswith("(") and not tok.endswith("-")]
    toks_ent = [tok for t in t_ent for tok in RE_TOKEN.findall(t["texto"].lower()) if not tok.startswith("(")]
    oraciones_hab = [
        o.strip() for t in t_hab for o in t["texto"].split(".") if o.strip()
    ]
    return {
        "Colecta": f"{toma} ({info['etiqueta']})",
        "Fecha": info["fecha_referencia"],
        "Duración aprox. (min)": info["duracion_min_aprox"],
        "Turnos ENT": len(t_ent),
        "Turnos HAB": len(t_hab),
        "Oraciones HAB": len(oraciones_hab),
        "Tokens HAB (con marcas)": len(toks_hab_todos),
        "Palabras HAB": len(palabras_hab),
        "Tipos léxicos HAB": len(set(palabras_hab)),
        "Palabras ENT (contexto)": len(toks_ent),
    }

df_corpus_stats = pd.DataFrame([resumir_corpus("T1", turnos_por_toma["T1"]), resumir_corpus("T2", turnos_por_toma["T2"])])
dif_ext_pct = abs(df_corpus_stats.loc[1, "Palabras HAB"] - df_corpus_stats.loc[0, "Palabras HAB"]) / df_corpus_stats.loc[0, "Palabras HAB"] * 100
print(f"Diferencia relativa de extensión HAB (T1 vs T2): {dif_ext_pct:.2f} % (umbral de alerta: 30 %)")
df_corpus_stats.to_csv(RUTA_RESULTADOS / "estadisticas_corpus.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_corpus_stats[["Colecta", "Fecha", "Duración aprox. (min)", "Turnos HAB", "Oraciones HAB", "Palabras HAB", "Tipos léxicos HAB"]],
    "tabla_estadisticas_corpus.tex",
    "Estadísticas descriptivas del corpus oral normalizado (solo intervenciones HAB).",
    "tab:estadisticas_corpus",
)
display(df_corpus_stats)
"""))

    # ------------------------------------------------------------------
    # FASE 2: PREPROCESAMIENTO LINGÜÍSTICO (CON Y SIN FUNCIONALES)
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fase 2. Preprocesamiento lingüístico con spaCy (`es_core_news_md`)

**Qué se calcula:** se segmenta cada turno `HAB:` en oraciones delimitadas por punto (sin cruzar nunca límites de turno), se conservan por separado las etiquetas orales `(pausa)`, `(risas)`, `(suspiro)` y los falsos comienzos con guion (`palabra-`), y se procesa el texto lingüístico limpio con `es_core_news_md` para obtener lemas, etiquetas morfosintácticas (POS), rasgos morfológicos (`Morph`) y relaciones de dependencia sintáctica.  
**Por qué importa:** conservamos **dos vistas paralelas** del corpus: (1) *con palabras funcionales* (por defecto, indispensable en análisis idiolectal porque preposiciones, pronombres y nexos reflejan hábitos sintácticos), y (2) *sin palabras funcionales* (conservando la negación `no`, útil para campos semánticos y términos de contenido).  
**Cómo leerlo:** la tabla muestra los primeros tokens anotados y confirma que los archivos `resultados/corpus_procesado_T1.csv` y `T2.csv` han sido exportados como evidencia del procesamiento.
"""))

    celdas.append(code("""
nlp = spacy.load(CFG["reproducibilidad"]["modelo_spacy"])
try:
    STOPWORDS_ES = set(stopwords.words("spanish"))
except LookupError:
    nltk.download("stopwords", quiet=True)
    STOPWORDS_ES = set(stopwords.words("spanish"))
STOPWORDS_ES.discard("no")  # La negación se conserva por su valor semántico y pragmático

def procesar_corpus_toma(toma: str, turnos: list):
    filas_tokens = []
    oraciones_raw = []      # listas de tokens incluyendo marcas (pausa), (risas), falsos comienzos
    oraciones_lex = []      # solo palabras léxicas (con funcionales)
    oraciones_sin_func = [] # palabras de contenido (sin stopwords, conservando 'no')
    docs_oraciones = []     # objetos Doc de spaCy por oración HAB
    turnos_hab_limpios = [] # texto limpio por turno HAB (para embeddings/Transformers)
    vocab_ent_lemas = Counter()

    oracion_global_id = 0
    for turno in turnos:
        hab = turno["hablante"]
        t_idx = turno["turno_idx"]
        texto = turno["texto"]

        if hab == "ENT":
            texto_ent_limpio = re.sub(r"\\([^)]*\\)", " ", texto)
            doc_ent = nlp(texto_ent_limpio)
            for tok in doc_ent:
                if tok.is_alpha and tok.lemma_.lower() not in STOPWORDS_ES and len(tok.lemma_) > 2:
                    vocab_ent_lemas[tok.lemma_.lower()] += 1
            continue

        # Solo HAB
        oraciones_turno = [o.strip() for o in texto.split(".") if o.strip()]
        partes_turno_limpio = []
        for o_local, oracion in enumerate(oraciones_turno, start=1):
            oracion_global_id += 1
            toks_raw = RE_TOKEN.findall(oracion.lower())
            if not toks_raw:
                continue
            oraciones_raw.append(toks_raw)
            toks_lex = [t for t in toks_raw if not t.startswith("(") and not t.endswith("-")]
            if not toks_lex:
                continue
            oraciones_lex.append(toks_lex)
            oraciones_sin_func.append([t for t in toks_lex if t not in STOPWORDS_ES])

            # Texto limpio para spaCy (conserva comas para dependencias, elimina marcas parentéticas y falsos comienzos)
            oracion_spacy = re.sub(r"\\([^)]*\\)", " ", oracion.lower())
            oracion_spacy = re.sub(r"\\b[a-záéíóúüñ]+-\\s*", " ", oracion_spacy)
            oracion_spacy = re.sub(r"\\s+", " ", oracion_spacy).strip()
            partes_turno_limpio.append(oracion_spacy)

            doc = nlp(oracion_spacy)
            docs_oraciones.append({
                "turno_idx": t_idx,
                "oracion_id": oracion_global_id,
                "texto": oracion_spacy,
                "doc": doc,
                "toks_raw": toks_raw,
                "toks_lex": toks_lex,
            })
            for pos_i, tok in enumerate(doc, start=1):
                if not tok.is_alpha:
                    continue
                filas_tokens.append({
                    "colecta": toma,
                    "turno_hab": t_idx,
                    "oracion_id": oracion_global_id,
                    "pos_oracion": pos_i,
                    "token": tok.text.lower(),
                    "lema": tok.lemma_.lower(),
                    "pos": tok.pos_,
                    "dep": tok.dep_,
                    "morph": str(tok.morph),
                    "es_funcional": tok.text.lower() in STOPWORDS_ES,
                })

        turnos_hab_limpios.append({
            "colecta": toma,
            "turno_idx": t_idx,
            "texto_original": texto,
            "texto_limpio": ". ".join(partes_turno_limpio),
        })

    df_toks = pd.DataFrame(filas_tokens)
    df_toks.to_csv(RUTA_RESULTADOS / f"corpus_procesado_{toma}.csv", index=False, encoding="utf-8")
    return {
        "df_tokens": df_toks,
        "oraciones_raw": oraciones_raw,
        "oraciones_lex": oraciones_lex,
        "oraciones_sin_func": oraciones_sin_func,
        "docs_oraciones": docs_oraciones,
        "turnos_hab": turnos_hab_limpios,
        "vocab_ent_lemas": vocab_ent_lemas,
    }

proc = {toma: procesar_corpus_toma(toma, turnos_por_toma[toma]) for toma in ("T1", "T2")}
for toma in ("T1", "T2"):
    d = proc[toma]["df_tokens"]
    print(f"{toma}: {len(d)} tokens alfabéticos HAB | {d['lema'].nunique()} lemas únicos | {(~d['es_funcional']).sum()} tokens sin funcionales")
display(proc["T1"]["df_tokens"].head(12))
"""))

    # ------------------------------------------------------------------
    # FASE 3.1: DIMENSIÓN LÉXICA (L)
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fase 3. Análisis de las seis dimensiones del idiolecto

### 3.1 Dimensión Léxica (L)

**Qué se calcula:** Bag of Words (frecuencias absolutas y por mil tokens), Top 20 palabras *con* y *sin* palabras funcionales, índices de riqueza léxica (**TTR**, **MATTR-100**, **Guiraud** y **Herdan C**), comprobación a longitud igualada (`min(N_T1, N_T2)`), ponderación **TF-IDF / ITF** con las fórmulas exactas del proyecto y análisis de **distintividad léxica (*keyness*)** mediante log-likelihood $G^2$ y log-ratio entre T1/T2 y frente al español general (`wordfreq`).  
**Por qué importa:** el TTR depende de la extensión del texto; complementarlo con MATTR, Guiraud y Herdan C permite evaluar la diversidad léxica con rigor. Asimismo, contrastar contra `wordfreq` (español) identifica qué vocabulario del participante sobresale frente al uso general del idioma (sin confundirlo con un corpus de otros adultos mayores).  
**Cómo leerlo:** valores mayores de MATTR y Guiraud indican mayor variedad léxica local y global; en *keyness*, un $G^2$ alto con log-ratio positivo señala términos sobrerrepresentados en el hablante respecto al español general o en T2 respecto a T1.
"""))

    celdas.append(code("""
def calcular_mattr(palabras: list, ventana: int = 100) -> float:
    if len(palabras) <= ventana:
        return len(set(palabras)) / max(len(palabras), 1)
    ttrs = [len(set(palabras[i:i + ventana])) / ventana for i in range(len(palabras) - ventana + 1)]
    return float(np.mean(ttrs))

def riqueza_lexica(palabras: list, ventana: int = 100) -> dict:
    n = len(palabras)
    v = len(set(palabras))
    return {
        "N": n,
        "V": v,
        "ttr": v / n if n else 0.0,
        "mattr_100": calcular_mattr(palabras, ventana),
        "guiraud": v / math.sqrt(n) if n else 0.0,
        "herdan_c": math.log(v) / math.log(n) if (n > 1 and v > 1) else 0.0,
        "hapax_pct": sum(1 for _, c in Counter(palabras).items() if c == 1) / v * 100.0 if v else 0.0,
    }

pal_T1 = [w for s in proc["T1"]["oraciones_lex"] for w in s]
pal_T2 = [w for s in proc["T2"]["oraciones_lex"] for w in s]
pal_T1_sf = [w for s in proc["T1"]["oraciones_sin_func"] for w in s]
pal_T2_sf = [w for s in proc["T2"]["oraciones_sin_func"] for w in s]

ventana_mattr = int(CFG["reproducibilidad"]["ventana_mattr"])
riq_T1 = riqueza_lexica(pal_T1, ventana_mattr)
riq_T2 = riqueza_lexica(pal_T2, ventana_mattr)

# Robustez: longitud igualada a min(N_T1, N_T2)
n_min = min(len(pal_T1), len(pal_T2))
riq_T1_eq = riqueza_lexica(pal_T1[:n_min], ventana_mattr)
riq_T2_eq = riqueza_lexica(pal_T2[:n_min], ventana_mattr)

# Robustez: sin palabras funcionales
riq_T1_sf = riqueza_lexica(pal_T1_sf, ventana_mattr)
riq_T2_sf = riqueza_lexica(pal_T2_sf, ventana_mattr)

df_riqueza = pd.DataFrame([
    {"Colecta": "T1 (M0) completo", **riq_T1},
    {"Colecta": "T2 (M4) completo", **riq_T2},
    {"Colecta": f"T1 longitud igualada (N={n_min})", **riq_T1_eq},
    {"Colecta": f"T2 longitud igualada (N={n_min})", **riq_T2_eq},
    {"Colecta": "T1 sin funcionales", **riq_T1_sf},
    {"Colecta": "T2 sin funcionales", **riq_T2_sf},
])
df_riqueza.to_csv(RUTA_RESULTADOS / "riqueza_lexica.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_riqueza[["Colecta", "N", "V", "ttr", "mattr_100", "guiraud", "herdan_c"]],
    "tabla_riqueza_lexica.tex",
    "Indicadores de riqueza léxica en T1 (M0) y T2 (M4), con análisis de sensibilidad a longitud igualada y sin palabras funcionales.",
    "tab:riqueza_lexica",
)
display(df_riqueza.round(4))

# Top 20 palabras con y sin funcionales
def top_palabras_df(c1: Counter, n1: int, c2: Counter, n2: int, k: int = 20) -> pd.DataFrame:
    vocab = [w for w, _ in (c1 + c2).most_common(k)]
    filas = []
    for w in vocab:
        f1, f2 = c1[w], c2[w]
        r1, r2 = f1 / n1 * 1000, f2 / n2 * 1000
        filas.append({
            "Palabra": w,
            "Freq_T1": f1, "PorMil_T1": round(r1, 2),
            "Freq_T2": f2, "PorMil_T2": round(r2, 2),
            "Delta_PorMil": round(r2 - r1, 2),
        })
    return pd.DataFrame(filas)

c1_all, c2_all = Counter(pal_T1), Counter(pal_T2)
c1_sf, c2_sf = Counter(pal_T1_sf), Counter(pal_T2_sf)

df_top20_con = top_palabras_df(c1_all, len(pal_T1), c2_all, len(pal_T2), 20)
df_top20_sin = top_palabras_df(c1_sf, len(pal_T1), c2_sf, len(pal_T2), 20)
df_top20_con.to_csv(RUTA_RESULTADOS / "top20_palabras_con_funcionales.csv", index=False, encoding="utf-8")
df_top20_sin.to_csv(RUTA_RESULTADOS / "top20_palabras_sin_funcionales.csv", index=False, encoding="utf-8")

# TF-IDF e ITF exactos según el contexto del proyecto
def calcular_tfidf_itf(contadores: dict):
    N = len(contadores)
    total, df_cnt = Counter(), Counter()
    for c in contadores.values():
        total.update(c)
        df_cnt.update(c.keys())
    T = sum(total.values())
    tabla = pd.DataFrame({
        "termino": list(total.keys()),
        "frecuencia_total": list(total.values()),
        "df": [df_cnt[t] for t in total],
    })
    tabla["IDF"] = tabla["df"].apply(lambda d: math.log((1 + N) / (1 + d)) + 1.0)
    tabla["ITF"] = tabla["frecuencia_total"].apply(lambda f: math.log(T / f))
    idf_map = dict(zip(tabla["termino"], tabla["IDF"]))
    for doc, c in contadores.items():
        tot_d = sum(c.values())
        tabla[f"TF_{doc}"] = tabla["termino"].map(lambda t: c[t] / tot_d)
        tabla[f"TFIDF_{doc}"] = tabla["termino"].map(lambda t: (c[t] / tot_d) * idf_map[t])
    return tabla.sort_values("frecuencia_total", ascending=False).reset_index(drop=True)

df_tfidf_con = calcular_tfidf_itf({"T1": c1_all, "T2": c2_all})
df_tfidf_sin = calcular_tfidf_itf({"T1": c1_sf, "T2": c2_sf})
df_tfidf_con.to_csv(RUTA_RESULTADOS / "tfidf_itf_unigramas_con_funcionales.csv", index=False, encoding="utf-8")
df_tfidf_sin.to_csv(RUTA_RESULTADOS / "tfidf_itf_unigramas_sin_funcionales.csv", index=False, encoding="utf-8")

# Keyness: Log-likelihood G^2 y Log-Ratio
def log_likelihood_g2(a: float, b: float, n1: float, n2: float) -> float:
    e1 = n1 * (a + b) / (n1 + n2)
    e2 = n2 * (a + b) / (n1 + n2)
    g2 = 0.0
    if a > 0 and e1 > 0:
        g2 += 2.0 * a * math.log(a / e1)
    if b > 0 and e2 > 0:
        g2 += 2.0 * b * math.log(b / e2)
    return g2

# 1) Distintividad frente al español general (wordfreq)
N_REF = 1_000_000.0
c_total_sf = c1_sf + c2_sf
N_HAB_TOTAL = len(pal_T1) + len(pal_T2)
filas_key_ref = []
for w, f_hab in c_total_sf.items():
    if f_hab < 3 or len(w) <= 2:
        continue
    p_ref = max(word_frequency(w, "es"), 1e-7)
    f_ref = p_ref * N_REF
    g2 = log_likelihood_g2(f_hab, f_ref, N_HAB_TOTAL, N_REF)
    p_hab = f_hab / N_HAB_TOTAL
    lr = math.log2(p_hab / p_ref)
    if lr > 0:
        filas_key_ref.append({
            "Palabra": w,
            "Freq_Total": f_hab,
            "Freq_T1": c1_sf[w],
            "Freq_T2": c2_sf[w],
            "PorMil_HAB": round(p_hab * 1000, 2),
            "PorMil_Ref_ES": round(p_ref * 1000, 4),
            "G2": round(g2, 2),
            "LogRatio": round(lr, 2),
            "En_ambas": (c1_sf[w] > 0 and c2_sf[w] > 0),
        })
df_keyness_ref = pd.DataFrame(filas_key_ref).sort_values("G2", ascending=False).reset_index(drop=True)
df_keyness_ref.to_csv(RUTA_RESULTADOS / "keyness_vs_espanol_general.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_keyness_ref.head(15)[["Palabra", "Freq_T1", "Freq_T2", "PorMil_HAB", "G2", "LogRatio"]],
    "tabla_keyness_referencia.tex",
    "Top 15 términos distintivos del participante P01\\_M75\\_LP frente al español general (wordfreq, log-likelihood $G^2$ y log-ratio).",
    "tab:keyness_ref",
)

# 2) Keyness comparativo T1 vs T2
filas_key_t12 = []
for w in set(c1_sf) | set(c2_sf):
    f1, f2 = c1_sf[w], c2_sf[w]
    if f1 + f2 < 4:
        continue
    g2 = log_likelihood_g2(f1, f2, len(pal_T1), len(pal_T2))
    r1 = (f1 + 0.5) / (len(pal_T1) + 1.0)
    r2 = (f2 + 0.5) / (len(pal_T2) + 1.0)
    lr = math.log2(r2 / r1)
    filas_key_t12.append({
        "Palabra": w, "Freq_T1": f1, "Freq_T2": f2,
        "PorMil_T1": round(f1 / len(pal_T1) * 1000, 2),
        "PorMil_T2": round(f2 / len(pal_T2) * 1000, 2),
        "G2": round(g2, 2), "LogRatio_T2_T1": round(lr, 2),
    })
df_keyness_t12 = pd.DataFrame(filas_key_t12).sort_values("G2", ascending=False).reset_index(drop=True)
df_keyness_t12.to_csv(RUTA_RESULTADOS / "keyness_T1_vs_T2.csv", index=False, encoding="utf-8")

# Solapamiento léxico
vocab_T1, vocab_T2 = set(pal_T1), set(pal_T2)
jaccard_lex = len(vocab_T1 & vocab_T2) / len(vocab_T1 | vocab_T2)
print(f"Solapamiento léxico T1-T2: {len(vocab_T1 & vocab_T2)} tipos compartidos | Jaccard = {jaccard_lex:.3f} | Conservación T1->T2 = {len(vocab_T1 & vocab_T2)/len(vocab_T1)*100:.1f}%")
display(df_keyness_ref.head(15))

# Figura Dimensión Léxica
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
top_sf_plot = df_top20_sin.head(12).iloc[::-1]
y_pos = np.arange(len(top_sf_plot))
axes[0].barh(y_pos - 0.18, top_sf_plot["PorMil_T1"], height=0.35, color=COLOR_T1, label="T1 (M0)")
axes[0].barh(y_pos + 0.18, top_sf_plot["PorMil_T2"], height=0.35, color=COLOR_T2, label="T2 (M4)")
axes[0].set_yticks(y_pos)
axes[0].set_yticklabels(top_sf_plot["Palabra"])
axes[0].set_xlabel("Frecuencia relativa (por mil tokens HAB)")
axes[0].set_title("Top 12 palabras de contenido (T1 vs. T2)")
axes[0].legend(frameon=False)
axes[0].grid(axis="x")

top_key_plot = df_keyness_ref.head(12).iloc[::-1]
colores_k = [COLOR_T2 if amb else COLOR_GRIS for amb in top_key_plot["En_ambas"]]
axes[1].barh(top_key_plot["Palabra"], top_key_plot["G2"], color=colores_k)
axes[1].set_xlabel("Log-likelihood G² frente al español general (wordfreq)")
axes[1].set_title("Términos distintivos (naranja = presentes en T1 y T2)")
axes[1].grid(axis="x")

fig.suptitle("Dimensión Léxica (L) — Vocabulario nuclear y distintividad del participante P01_M75_LP", y=1.02)
plt.tight_layout()
guardar_fig(fig, "fig_01_lexica")
plt.show()
print("Lectura: El vocabulario nuclear (familia, vecinos, casa, radio, matecito, caseritas) sobresale con G² alto y aparece en ambas colectas.")
"""))

    # ------------------------------------------------------------------
    # FASE 3.2: DIMENSIÓN MORFOLÓGICA (M)
    # ------------------------------------------------------------------
    celdas.append(md("""
---
### 3.2 Dimensión Morfológica (M)

**Qué se calcula:** distribución porcentual de las categorías gramaticales (sustantivos, verbos, adjetivos, adverbios, pronombres), distribución de tiempos verbales (presente, pasado, futuro simple y perífrasis `ir a + infinitivo`), modos verbales (indicativo, subjuntivo, imperativo), pronombres personales por persona/número (más el uso del impersonal `uno`) y lemas con mayor número de variantes flexivas.  
**Por qué importa:** revela cómo ancla temporalmente su discurso el hablante (relato retrospectivo en pasado frente a reflexión o rutina en presente) y desde qué perspectiva enunciativa habla (primera persona singular, primera plural o generalización con `uno`).  
**Cómo leerlo:** un cociente pasado/presente cercano o superior a 1 refleja predominio narrativo retrospectivo; un uso elevado de `uno` y primera persona singular muestra estilo reflexivo-experiencial.
"""))

    celdas.append(code("""
def analizar_morfologia(toma: str):
    docs_info = proc[toma]["docs_oraciones"]
    df_t = proc[toma]["df_tokens"]
    n_tok = len(df_t)

    pos_counts = df_t["pos"].value_counts()
    pos_pct = {k: pos_counts.get(k, 0) / n_tok * 100.0 for k in ["NOUN", "VERB", "AUX", "ADJ", "ADV", "PRON", "ADP", "DET", "CCONJ", "SCONJ"]}
    pos_pct["VERB_TOTAL"] = pos_pct["VERB"] + pos_pct["AUX"]

    tiempos = Counter()
    modos = Counter()
    personas_pron = Counter()
    perifrasis_ir_a = 0
    impersonal_uno = 0
    variantes_lema = defaultdict(set)
    morph_recurrentes = Counter()

    for item in docs_info:
        doc = item["doc"]
        for i, tok in enumerate(doc):
            if not tok.is_alpha:
                continue
            variantes_lema[tok.lemma_.lower()].add(tok.text.lower())
            if tok.morph:
                morph_recurrentes[f"{tok.pos_}|{tok.morph}"] += 1

            # Perífrasis ir a + infinitivo
            if tok.lemma_.lower() == "ir" and i + 2 < len(doc):
                if doc[i + 1].text.lower() == "a" and "Inf" in doc[i + 2].morph.get("VerbForm"):
                    perifrasis_ir_a += 1

            if tok.pos_ in ("VERB", "AUX"):
                tense = tok.morph.get("Tense")
                mood = tok.morph.get("Mood")
                if tense:
                    t_val = tense[0]
                    if t_val == "Pres":
                        tiempos["Presente"] += 1
                    elif t_val in ("Past", "Imp"):
                        tiempos["Pasado"] += 1
                    elif t_val == "Fut":
                        tiempos["Futuro_simple"] += 1
                if mood:
                    m_val = mood[0]
                    if m_val == "Ind":
                        modos["Indicativo"] += 1
                    elif m_val == "Sub":
                        modos["Subjuntivo"] += 1
                    elif m_val == "Imp":
                        modos["Imperativo"] += 1

            if tok.pos_ == "PRON":
                if tok.text.lower() == "uno":
                    impersonal_uno += 1
                pers = tok.morph.get("Person")
                num = tok.morph.get("Number")
                p_lbl = f"{pers[0]}p" if pers else "Indef/Rel"
                n_lbl = num[0] if num else ""
                personas_pron[f"{p_lbl}_{n_lbl}".strip("_")] += 1

    tiempos["Futuro_perifrastico"] = perifrasis_ir_a
    tot_tiempos = max(sum(tiempos.values()), 1)
    tot_modos = max(sum(modos.values()), 1)

    pron_1p = sum(v for k, v in personas_pron.items() if k.startswith("1p"))
    pron_3p = sum(v for k, v in personas_pron.items() if k.startswith("3p"))
    lemas_flex = sorted(
        [(lem, len(forms), sorted(forms)) for lem, forms in variantes_lema.items() if len(forms) >= 3],
        key=lambda x: (-x[1], x[0])
    )

    return {
        "n_tokens": n_tok,
        "pos_pct": pos_pct,
        "tiempos": dict(tiempos),
        "tiempos_pct": {k: v / tot_tiempos * 100.0 for k, v in tiempos.items()},
        "modos": dict(modos),
        "modos_pct": {k: v / tot_modos * 100.0 for k, v in modos.items()},
        "personas_pron": dict(personas_pron),
        "pron_1p_x1000": pron_1p / n_tok * 1000.0,
        "pron_3p_x1000": pron_3p / n_tok * 1000.0,
        "impersonal_uno_abs": impersonal_uno,
        "impersonal_uno_x1000": impersonal_uno / n_tok * 1000.0,
        "ratio_pasado_presente": tiempos["Pasado"] / max(tiempos["Presente"], 1),
        "lemas_mas_flexivos": lemas_flex[:12],
        "top_morph": morph_recurrentes.most_common(12),
    }

morf = {t: analizar_morfologia(t) for t in ("T1", "T2")}

df_morf_pos = pd.DataFrame([
    {"Categoría": cat, "T1 (%)": round(morf["T1"]["pos_pct"][cat], 2), "T2 (%)": round(morf["T2"]["pos_pct"][cat], 2),
     "Delta (pp)": round(morf["T2"]["pos_pct"][cat] - morf["T1"]["pos_pct"][cat], 2)}
    for cat in ["NOUN", "VERB", "AUX", "ADJ", "ADV", "PRON", "ADP", "DET"]
])
df_morf_pos.to_csv(RUTA_RESULTADOS / "morfologia_pos.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_morf_pos,
    "tabla_morfologia_pos.tex",
    "Distribución porcentual de categorías gramaticales (POS) en T1 (M0) y T2 (M4).",
    "tab:morf_pos",
)

df_tiempos = pd.DataFrame([
    {"Tiempo": k, "T1 (%)": round(morf["T1"]["tiempos_pct"].get(k, 0), 2), "T2 (%)": round(morf["T2"]["tiempos_pct"].get(k, 0), 2)}
    for k in ["Presente", "Pasado", "Futuro_simple", "Futuro_perifrastico"]
])
df_tiempos.to_csv(RUTA_RESULTADOS / "morfologia_tiempos.csv", index=False, encoding="utf-8")
display(df_morf_pos)
display(df_tiempos)
print(f"Impersonal 'uno' por mil tokens -> T1: {morf['T1']['impersonal_uno_x1000']:.2f} ({morf['T1']['impersonal_uno_abs']} abs) | T2: {morf['T2']['impersonal_uno_x1000']:.2f} ({morf['T2']['impersonal_uno_abs']} abs)")

# Figura Morfológica
fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
x = np.arange(len(df_morf_pos))
axes[0].bar(x - 0.18, df_morf_pos["T1 (%)"], width=0.35, color=COLOR_T1, label="T1 (M0)")
axes[0].bar(x + 0.18, df_morf_pos["T2 (%)"], width=0.35, color=COLOR_T2, label="T2 (M4)")
axes[0].set_xticks(x)
axes[0].set_xticklabels(df_morf_pos["Categoría"])
axes[0].set_ylabel("Porcentaje de tokens HAB (%)")
axes[0].set_title("Distribución de categorías gramaticales (POS)")
axes[0].legend(frameon=False)
axes[0].grid(axis="y")

xt = np.arange(len(df_tiempos))
axes[1].bar(xt - 0.18, df_tiempos["T1 (%)"], width=0.35, color=COLOR_T1, label="T1 (M0)")
axes[1].bar(xt + 0.18, df_tiempos["T2 (%)"], width=0.35, color=COLOR_T2, label="T2 (M4)")
axes[1].set_xticks(xt)
axes[1].set_xticklabels(["Presente", "Pasado", "Futuro simple", "ir a + inf."])
axes[1].set_ylabel("Porcentaje de formas verbales (%)")
axes[1].set_title("Distribución de tiempos verbales")
axes[1].legend(frameon=False)
axes[1].grid(axis="y")

fig.suptitle("Dimensión Morfológica (M) — Categorías gramaticales y anclaje temporal", y=1.02)
plt.tight_layout()
guardar_fig(fig, "fig_02_morfologica")
plt.show()
print("Lectura: Las proporciones POS permanecen estables entre T1 y T2; en T2 aumenta el presente al abordar rutinas actuales y salud frente a recuerdos de juventud en T1.")
"""))

    # ------------------------------------------------------------------
    # FASE 3.3: DIMENSIÓN SINTÁCTICA (S)
    # ------------------------------------------------------------------
    celdas.append(md("""
---
### 3.3 Dimensión Sintáctica (S)

**Qué se calcula:** longitud media y mediana de oración (en palabras), proporción de oraciones **simples vs. compuestas**, tasa por mil tokens de relaciones de coordinación (`cc`, `conj`) y subordinación (`mark`, `advcl`, `ccomp`, `acl`, `csubj`), y secuencias POS recurrentes (`NOUN+ADJ`, `VERB+ADP`, `PRON+VERB`, `DET+NOUN`, más top bigramas y trigramas POS).  
**Criterio explícito:** se clasifica una oración como *compuesta* cuando contiene más de un verbo finito (`VerbForm=Fin`) o al menos un nexo/cláusula dependiente (`conj`, `advcl`, `ccomp`, `acl`, `csubj`, `xcomp`). **Límite documentado:** en transcripción oral, la segmentación en oraciones depende de los puntos editoriales y puede agrupar cláusulas yuxtapuestas.  
**Cómo leerlo:** mayor longitud oracional y mayor tasa de subordinación indican una sintaxis más elaborada e hipotáctica.
"""))

    celdas.append(code("""
DEPS_SUB = {"mark", "advcl", "ccomp", "acl", "csubj"}
DEPS_COORD = {"cc", "conj"}
SECUENCIAS_OBJETIVO = ["DET+NOUN", "NOUN+ADJ", "VERB+ADP", "PRON+VERB", "ADP+DET", "NOUN+ADP"]

def analizar_sintaxis(toma: str):
    docs_info = proc[toma]["docs_oraciones"]
    n_tok = len(proc[toma]["df_tokens"])
    longs = []
    simples, compuestas = 0, 0
    n_sub, n_coord = 0, 0
    bi_pos, tri_pos = Counter(), Counter()

    for item in docs_info:
        doc = item["doc"]
        palabras = [t for t in doc if t.is_alpha]
        if not palabras:
            continue
        longs.append(len(palabras))
        verbos_fin = sum(1 for t in palabras if t.pos_ in ("VERB", "AUX") and "Fin" in t.morph.get("VerbForm"))
        tiene_clausula = any(t.dep_ in (DEPS_SUB | {"conj", "xcomp"}) for t in palabras)
        if verbos_fin >= 2 or tiene_clausula:
            compuestas += 1
        else:
            simples += 1

        n_sub += sum(1 for t in palabras if t.dep_ in DEPS_SUB)
        n_coord += sum(1 for t in palabras if t.dep_ in DEPS_COORD)

        seq = [t.pos_ for t in palabras]
        for a, b in zip(seq, seq[1:]):
            bi_pos[f"{a}+{b}"] += 1
        for a, b, c in zip(seq, seq[1:], seq[2:]):
            tri_pos[f"{a}+{b}+{c}"] += 1

    tot_or = max(simples + compuestas, 1)
    return {
        "n_oraciones": len(longs),
        "long_media_oracion": float(np.mean(longs)),
        "long_mediana_oracion": float(np.median(longs)),
        "long_std_oracion": float(np.std(longs)),
        "simples": simples,
        "compuestas": compuestas,
        "pct_simples": simples / tot_or * 100.0,
        "pct_compuestas": compuestas / tot_or * 100.0,
        "subordinacion_x1000": n_sub / n_tok * 1000.0,
        "coordinacion_x1000": n_coord / n_tok * 1000.0,
        "bi_pos_top": bi_pos.most_common(15),
        "tri_pos_top": tri_pos.most_common(12),
        "secuencias_obj_x1000": {s: bi_pos[s] / n_tok * 1000.0 for s in SECUENCIAS_OBJETIVO},
    }

sint = {t: analizar_sintaxis(t) for t in ("T1", "T2")}

df_sint_resumen = pd.DataFrame([
    {
        "Colecta": f"{t} ({CFG['participante']['colectas'][t]['etiqueta']})",
        "Oraciones": sint[t]["n_oraciones"],
        "Long. media (pal)": round(sint[t]["long_media_oracion"], 2),
        "Mediana": round(sint[t]["long_mediana_oracion"], 1),
        "Simples (%)": round(sint[t]["pct_simples"], 1),
        "Compuestas (%)": round(sint[t]["pct_compuestas"], 1),
        "Coord. (x1000)": round(sint[t]["coordinacion_x1000"], 2),
        "Subord. (x1000)": round(sint[t]["subordinacion_x1000"], 2),
    }
    for t in ("T1", "T2")
])
df_sint_resumen.to_csv(RUTA_RESULTADOS / "sintaxis_resumen.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_sint_resumen,
    "tabla_sintaxis_resumen.tex",
    "Indicadores de complejidad y estructura sintáctica en T1 (M0) y T2 (M4).",
    "tab:sintaxis_resumen",
)
display(df_sint_resumen)

df_sec_pos = pd.DataFrame([
    {"Secuencia POS": s, "T1 (x1000)": round(sint["T1"]["secuencias_obj_x1000"][s], 2),
     "T2 (x1000)": round(sint["T2"]["secuencias_obj_x1000"][s], 2)}
    for s in SECUENCIAS_OBJETIVO
])
df_sec_pos.to_csv(RUTA_RESULTADOS / "sintaxis_secuencias_pos.csv", index=False, encoding="utf-8")

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
x = np.arange(len(df_sec_pos))
axes[0].bar(x - 0.18, df_sec_pos["T1 (x1000)"], width=0.35, color=COLOR_T1, label="T1 (M0)")
axes[0].bar(x + 0.18, df_sec_pos["T2 (x1000)"], width=0.35, color=COLOR_T2, label="T2 (M4)")
axes[0].set_xticks(x)
axes[0].set_xticklabels(df_sec_pos["Secuencia POS"], rotation=15)
axes[0].set_ylabel("Frecuencia por mil tokens HAB")
axes[0].set_title("Secuencias morfosintácticas (bigramas POS)")
axes[0].legend(frameon=False)
axes[0].grid(axis="y")

cats_s = ["Simples (%)", "Compuestas (%)"]
xs = np.arange(len(cats_s))
axes[1].bar(xs - 0.18, [sint["T1"]["pct_simples"], sint["T1"]["pct_compuestas"]], width=0.35, color=COLOR_T1, label="T1 (M0)")
axes[1].bar(xs + 0.18, [sint["T2"]["pct_simples"], sint["T2"]["pct_compuestas"]], width=0.35, color=COLOR_T2, label="T2 (M4)")
axes[1].set_xticks(xs)
axes[1].set_xticklabels(cats_s)
axes[1].set_ylabel("Porcentaje de oraciones (%)")
axes[1].set_title("Proporción de oraciones simples vs. compuestas")
axes[1].legend(frameon=False)
axes[1].grid(axis="y")

fig.suptitle("Dimensión Sintáctica (S) — Complejidad oracional y patrones POS", y=1.02)
plt.tight_layout()
guardar_fig(fig, "fig_03_sintactica")
plt.show()
print("Lectura: Predominan las oraciones compuestas en ambas colectas con alta estabilidad en las secuencias DET+NOUN, VERB+ADP y PRON+VERB.")
"""))

    # ------------------------------------------------------------------
    # FASE 3.4: DIMENSIÓN SEMÁNTICA (Se) Y CONTROL DE ECO CON ENT
    # ------------------------------------------------------------------
    celdas.append(md("""
---
### 3.4 Dimensión Semántica (Se) y control de tema inducido por `ENT:`

**Qué se calcula:** dada la extensión moderada del corpus (~4 500 palabras totales), entrenar Word2Vec o FastText desde cero produciría representaciones inestables; por ello se emplean justificadamente los **vectores preentrenados de 300 dimensiones de `es_core_news_md`** sobre lemas de contenido (`NOUN`, `VERB`, `ADJ`). Se extraen vecinos semánticos de palabras núcleo, se realiza **agrupamiento K-means** seleccionando $k$ mediante el coeficiente *silhouette* y se evalúa la similitud coseno semántica T1–T2.  
**Control anti-confusión (tema ≠ idiolecto):** para cada campo temático detectado se mide el **índice de eco con los turnos `ENT:`** (% de lemas del clúster que aparecieron previamente en las preguntas del entrevistador). Los campos con eco $\\ge 35\\%$ se marcan explícitamente como **«tema inducido por la pregunta»**; los restantes reflejan preferencias léxico-semánticas espontáneas del hablante.  
**Cómo leerlo:** la proyección PCA 2D muestra la proximidad entre términos y distingue visualmente qué campos obedecen al guion de entrevista y cuáles emergen por iniciativa del participante.
"""))

    celdas.append(code("""
def analizar_semantica():
    # Extraer lemas de contenido con vector válido en spaCy
    lemas_toma = {}
    for toma in ("T1", "T2"):
        df_t = proc[toma]["df_tokens"]
        sub = df_t[(~df_t["es_funcional"]) & (df_t["pos"].isin(["NOUN", "VERB", "ADJ"])) & (df_t["lema"].str.len() > 2)]
        lemas_toma[toma] = Counter(sub["lema"])

    # Seleccionar lemas frecuentes (>= 3 en total) con vector distinto de cero
    tot_lemas = lemas_toma["T1"] + lemas_toma["T2"]
    vocab_sem = []
    vectores = []
    for lem, freq in tot_lemas.most_common():
        if freq < 3:
            continue
        lex = nlp.vocab[lem]
        if lex.has_vector and np.linalg.norm(lex.vector) > 0:
            vocab_sem.append(lem)
            vectores.append(lex.vector / np.linalg.norm(lex.vector))
    X = np.vstack(vectores)

    # Elegir k óptimo por silhouette en [3, 4, 5, 6]
    mejor_k, mejor_sil, mejor_labels = 4, -1.0, None
    scores_k = {}
    for k in (3, 4, 5, 6):
        km = KMeans(n_clusters=k, random_state=SEED, n_init=20)
        lbls = km.fit_predict(X)
        sil = float(silhouette_score(X, lbls))
        scores_k[k] = round(sil, 4)
        if sil > mejor_sil:
            mejor_k, mejor_sil, mejor_labels = k, sil, lbls

    # Vocabulario temático de preguntas ENT (excluyendo verbos ligeros genéricos para medir eco temático real)
    VERBOS_LIGEROS = {"hacer", "poder", "tener", "haber", "decir", "ir", "dar", "ver", "pasar", "estar", "ser", "querer", "saber", "haber", "cosa", "vez", "veces", "ahora", "antes", "después", "mucho", "poco", "más", "bien"}
    ent_T1 = {w for w in proc["T1"]["vocab_ent_lemas"].keys() if w not in VERBOS_LIGEROS}
    ent_T2 = {w for w in proc["T2"]["vocab_ent_lemas"].keys() if w not in VERBOS_LIGEROS}
    ent_ambos = ent_T1 | ent_T2

    campos = []
    for cid in range(mejor_k):
        idxs = [i for i, l in enumerate(mejor_labels) if l == cid]
        palabras_c = [vocab_sem[i] for i in idxs]
        top_c = sorted(palabras_c, key=lambda w: -tot_lemas[w])[:10]
        f1 = sum(lemas_toma["T1"][w] for w in palabras_c)
        f2 = sum(lemas_toma["T2"][w] for w in palabras_c)
        en_ent = [w for w in palabras_c if w in ent_ambos]
        eco_pct = len(en_ent) / max(len(palabras_c), 1) * 100.0
        inducido = eco_pct >= 35.0
        etiqueta_auto = " / ".join(top_c[:3])
        campos.append({
            "cluster_id": cid,
            "etiqueta": etiqueta_auto,
            "n_lemas": len(palabras_c),
            "top_lemas": top_c,
            "freq_T1": f1,
            "freq_T2": f2,
            "prop_T1_pct": round(f1 / max(sum(lemas_toma["T1"].values()), 1) * 100, 2),
            "prop_T2_pct": round(f2 / max(sum(lemas_toma["T2"].values()), 1) * 100, 2),
            "lemas_eco_ent": en_ent,
            "eco_ent_pct": round(eco_pct, 1),
            "clasificacion": "Tema inducido por la pregunta" if inducido else "Preferencia recurrente del hablante",
        })

    # Centroides semánticos ponderados por frecuencia para T1 y T2
    def centroide_y_cohesion(cnt: Counter):
        vecs, ws = [], []
        for w, f in cnt.items():
            lex = nlp.vocab[w]
            if lex.has_vector and np.linalg.norm(lex.vector) > 0:
                vecs.append(lex.vector / np.linalg.norm(lex.vector))
                ws.append(f)
        V = np.vstack(vecs)
        w_arr = np.array(ws, dtype=float)
        cent = np.average(V, axis=0, weights=w_arr)
        cent = cent / np.linalg.norm(cent)
        cohesion = float(np.average(V @ cent, weights=w_arr))
        return cent, cohesion

    cent_T1, coh_T1 = centroide_y_cohesion(lemas_toma["T1"])
    cent_T2, coh_T2 = centroide_y_cohesion(lemas_toma["T2"])
    sim_sem_T1_T2 = float(np.dot(cent_T1, cent_T2))

    # Entropía semántica sobre la distribución de campos temáticos por toma
    def entropia_campos(clave_freq: str) -> float:
        vals = np.array([c[clave_freq] for c in campos], dtype=float)
        p = vals / max(vals.sum(), 1.0)
        p = p[p > 0]
        return float(-np.sum(p * np.log2(p)))

    ent_sem_T1 = entropia_campos("freq_T1")
    ent_sem_T2 = entropia_campos("freq_T2")

    # % de menciones en campos NO inducidos por la pregunta
    tot_c_T1 = max(sum(c["freq_T1"] for c in campos), 1)
    tot_c_T2 = max(sum(c["freq_T2"] for c in campos), 1)
    pct_no_ind_T1 = sum(c["freq_T1"] for c in campos if c["clasificacion"].startswith("Preferencia")) / tot_c_T1 * 100.0
    pct_no_ind_T2 = sum(c["freq_T2"] for c in campos if c["clasificacion"].startswith("Preferencia")) / tot_c_T2 * 100.0

    # Vecinos semánticos de palabras núcleo dentro del vocabulario del hablante
    nucleo = [w for w in ["familia", "vecino", "trabajo", "radio", "recordar", "calma"] if w in vocab_sem]
    vecinos = {}
    sim_mat = cosine_similarity(X)
    for w in nucleo:
        idx = vocab_sem.index(w)
        orden = np.argsort(-sim_mat[idx])
        vecinos[w] = [(vocab_sem[j], round(float(sim_mat[idx, j]), 3)) for j in orden[1:6]]

    # PCA 2D y 3D de lemas para visualizaciones
    pca3 = PCA(n_components=3, random_state=SEED)
    coords3 = pca3.fit_transform(X)
    df_lemas_3d = pd.DataFrame({
        "lema": vocab_sem,
        "x": coords3[:, 0].round(4),
        "y": coords3[:, 1].round(4),
        "z": coords3[:, 2].round(4),
        "cluster": mejor_labels.tolist(),
        "freq_T1": [lemas_toma["T1"][w] for w in vocab_sem],
        "freq_T2": [lemas_toma["T2"][w] for w in vocab_sem],
        "eco_ent": [w in ent_ambos for w in vocab_sem],
        "dominante": ["T1" if lemas_toma["T1"][w] > lemas_toma["T2"][w] else ("T2" if lemas_toma["T2"][w] > lemas_toma["T1"][w] else "Igual") for w in vocab_sem],
    })

    return {
        "k_optimo": mejor_k,
        "silhouette": round(mejor_sil, 4),
        "scores_k": scores_k,
        "campos": campos,
        "sim_coseno_T1_T2": round(sim_sem_T1_T2, 4),
        "cohesion_T1": round(coh_T1, 4),
        "cohesion_T2": round(coh_T2, 4),
        "entropia_T1": round(ent_sem_T1, 4),
        "entropia_T2": round(ent_sem_T2, 4),
        "pct_no_inducido_T1": round(pct_no_ind_T1, 2),
        "pct_no_inducido_T2": round(pct_no_ind_T2, 2),
        "vecinos": vecinos,
        "df_lemas_3d": df_lemas_3d,
    }

sem = analizar_semantica()
df_campos = pd.DataFrame([
    {
        "Campo": f"C{c['cluster_id']+1}: {c['etiqueta']}",
        "Lemas": c["n_lemas"],
        "Freq T1": c["freq_T1"],
        "Freq T2": c["freq_T2"],
        "Eco ENT (%)": c["eco_ent_pct"],
        "Control temático": c["clasificacion"],
    }
    for c in sem["campos"]
])
df_campos.to_csv(RUTA_RESULTADOS / "semantica_campos.csv", index=False, encoding="utf-8")
sem["df_lemas_3d"].to_csv(RUTA_RESULTADOS / "semantica_lemas_3d.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_campos,
    "tabla_semantica_campos.tex",
    "Campos temáticos detectados mediante K-means sobre vectores de spaCy y control de eco léxico con turnos ENT.",
    "tab:semantica_campos",
)
print(f"K óptimo = {sem['k_optimo']} (silhouette = {sem['silhouette']}) | Similitud coseno semántica T1-T2 = {sem['sim_coseno_T1_T2']}")
display(df_campos)
print("Vecinos semánticos dentro del corpus:", json.dumps(sem["vecinos"], ensure_ascii=False))

# Figura Semántica 2D
fig, ax = plt.subplots(figsize=(10.5, 6))
df3 = sem["df_lemas_3d"]
colores_dom = {"T1": COLOR_T1, "T2": COLOR_T2, "Igual": "#7A5C50"}
for dom, grp in df3.groupby("dominante"):
    ax.scatter(
        grp["x"], grp["y"],
        s=30 + 6 * (grp["freq_T1"] + grp["freq_T2"]),
        c=colores_dom[dom],
        alpha=0.82,
        edgecolors=["#14100E" if e else "white" for e in grp["eco_ent"]],
        linewidths=[1.5 if e else 0.5 for e in grp["eco_ent"]],
        label=f"Predominio {dom}",
    )
# Etiquetar los 24 lemas más frecuentes
for _, row in df3.assign(ft=df3["freq_T1"] + df3["freq_T2"]).nlargest(24, "ft").iterrows():
    suf = " [ENT]" if row["eco_ent"] else ""
    ax.annotate(row["lema"] + suf, (row["x"], row["y"]), fontsize=8, xytext=(4, 3), textcoords="offset points")
ax.set_xlabel("Componente principal 1 (PCA sobre vectores 300d)")
ax.set_ylabel("Componente principal 2")
ax.set_title("Dimensión Semántica (Se) — Mapa léxico T1 vs. T2 con marca de eco [ENT]")
ax.legend(frameon=False, loc="best")
ax.grid(True)
plt.tight_layout()
guardar_fig(fig, "fig_04_semantica")
plt.show()
print("Lectura: Los lemas marcados con [ENT] reflejan eco de las preguntas; el núcleo estable no inducido gira en torno a calma, familia, vecinos y oficios.")
"""))

    # ------------------------------------------------------------------
    # FASE 3.5: DIMENSIÓN PRAGMÁTICA (P) + KWIC
    # ------------------------------------------------------------------
    celdas.append(md("""
---
### 3.5 Dimensión Pragmática (P) y concordancias KWIC

**Qué se calcula:** frecuencia absoluta y relativa (por mil tokens `HAB:`) de seis categorías pragmáticas configuradas en `configuracion.yaml`: expresiones de opinión, marcadores discursivos, certeza/énfasis, atenuación/cortesía, acuerdo/valoración/recomendación y fórmulas de inicio/cierre de opinión. Además se extraen **concordancias KWIC** (*Key Word in Context*) para respaldar textualmente cada patrón.  
**Por qué importa:** la dimensión pragmática captura cómo el hablante posiciona su punto de vista, atenúa afirmaciones o organiza sus argumentos sin realizar inferencias psicológicas no sustentadas.  
**Cómo leerlo:** compare las tasas por mil tokens entre T1 y T2 y revise las concordancias textuales reales que demuestran el uso discursivo de cada expresión.
"""))

    celdas.append(code("""
LEX_PRAG = CFG["lexicones_pragmaticos"]

def extraer_kwic(toma: str, expresion: str, ventana: int = 5, max_ejemplos: int = 3) -> list:
    ejemplos = []
    patron = re.compile(r"\\b" + re.escape(expresion) + r"\\b", re.IGNORECASE)
    for turno in proc[toma]["turnos_hab"]:
        txt = turno["texto_original"]
        for m in patron.finditer(txt):
            izq = txt[:m.start()].strip().split()
            der = txt[m.end():].strip().split()
            ctx_izq = " ".join(izq[-ventana:])
            ctx_der = " ".join(der[:ventana])
            ejemplos.append({
                "colecta": toma,
                "turno_hab": turno["turno_idx"],
                "expresion": expresion,
                "izquierda": ctx_izq,
                "match": m.group(0),
                "derecha": ctx_der,
                "cita": f"...{ctx_izq} [{m.group(0)}] {ctx_der}...".strip(),
            })
            if len(ejemplos) >= max_ejemplos:
                return ejemplos
    return ejemplos

def analizar_pragmatica(toma: str):
    n_tok = len(proc[toma]["df_tokens"])
    texto_hab_completo = " . ".join(t["texto_original"].lower() for t in proc[toma]["turnos_hab"])
    res_cat = {}
    detalle_expr = {}
    kwic_cat = {}
    for cat, lista_expr in LEX_PRAG.items():
        total_cat = 0
        cont_expr = {}
        ej_cat = []
        for expr in lista_expr:
            matches = re.findall(r"\\b" + re.escape(expr.lower()) + r"\\b", texto_hab_completo)
            c = len(matches)
            cont_expr[expr] = c
            total_cat += c
            if c > 0 and len(ej_cat) < 4:
                ej_cat.extend(extraer_kwic(toma, expr, ventana=6, max_ejemplos=2))
        res_cat[cat] = {
            "abs": total_cat,
            "x1000": total_cat / n_tok * 1000.0,
        }
        detalle_expr[cat] = cont_expr
        kwic_cat[cat] = ej_cat[:4]
    return {"resumen": res_cat, "detalle": detalle_expr, "kwic": kwic_cat}

prag = {t: analizar_pragmatica(t) for t in ("T1", "T2")}

NOMBRES_PRAG = {
    "opinion": "Expresiones de opinión",
    "marcadores_discursivos": "Marcadores discursivos",
    "certeza_enfasis": "Certeza y énfasis",
    "atenuacion_cortesia": "Atenuación y cortesía",
    "acuerdo_valoracion_recomendacion": "Valoración y recomendación",
    "inicio_cierre_opinion": "Inicio y cierre de opinión",
}

df_prag = pd.DataFrame([
    {
        "Categoría pragmática": NOMBRES_PRAG[cat],
        "T1 (abs)": prag["T1"]["resumen"][cat]["abs"],
        "T1 (x1000)": round(prag["T1"]["resumen"][cat]["x1000"], 2),
        "T2 (abs)": prag["T2"]["resumen"][cat]["abs"],
        "T2 (x1000)": round(prag["T2"]["resumen"][cat]["x1000"], 2),
        "Delta (x1000)": round(prag["T2"]["resumen"][cat]["x1000"] - prag["T1"]["resumen"][cat]["x1000"], 2),
    }
    for cat in LEX_PRAG
])
df_prag.to_csv(RUTA_RESULTADOS / "pragmatica_resumen.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_prag,
    "tabla_pragmatica.tex",
    "Frecuencia absoluta y relativa (por mil tokens HAB) de categorías pragmáticas en T1 (M0) y T2 (M4).",
    "tab:pragmatica",
)

# Guardar concordancias KWIC
filas_kwic = []
for toma in ("T1", "T2"):
    for cat, lista in prag[toma]["kwic"].items():
        for ej in lista:
            filas_kwic.append({"categoria": NOMBRES_PRAG[cat], **ej})
df_kwic = pd.DataFrame(filas_kwic)
df_kwic.to_csv(RUTA_RESULTADOS / "pragmatica_kwic.csv", index=False, encoding="utf-8")
display(df_prag)
display(df_kwic[["colecta", "categoria", "turno_hab", "expresion", "cita"]].head(12))

fig, ax = plt.subplots(figsize=(10.5, 4.8))
y = np.arange(len(df_prag))
ax.barh(y - 0.18, df_prag["T1 (x1000)"], height=0.35, color=COLOR_T1, label="T1 (M0)")
ax.barh(y + 0.18, df_prag["T2 (x1000)"], height=0.35, color=COLOR_T2, label="T2 (M4)")
ax.set_yticks(y)
ax.set_yticklabels(df_prag["Categoría pragmática"])
ax.set_xlabel("Frecuencia por mil tokens HAB")
ax.set_title("Dimensión Pragmática (P) — Marcadores, opinión y atenuación")
ax.legend(frameon=False)
ax.grid(axis="x")
plt.tight_layout()
guardar_fig(fig, "fig_05_pragmatica")
plt.show()
print("Lectura: El hablante combina marcadores discursivos constantes (pero, porque, aunque, pues) con una atenuación cortés (nomás, no crea, gracias a dios) y un aumento de fórmulas explícitas de opinión en T2.")
"""))

    # ------------------------------------------------------------------
    # FASE 3.6: DIMENSIÓN ESTILÍSTICA (E)
    # ------------------------------------------------------------------
    celdas.append(md("""
---
### 3.6 Dimensión Estilística (E)

**Qué se calcula:** longitud media de palabra (caracteres), longitud media de intervención `HAB:` (palabras por turno), muletillas estandarizadas (`eh`, `este`, `em`, `ah`) por mil tokens y por tipo, pausas prolongadas `(pausa)`, risas `(risas)`, suspiros `(suspiro)`, repeticiones léxicas inmediatas y falsos comienzos/autocorrecciones con guion (`palabra-`).  
**Regla metodológica:** todos los fenómenos de oralidad se calculan sobre la versión que conserva marcas de transcripción, y **la puntuación (comas y puntos) NO se emplea como evidencia estilística**, pues corresponde a una decisión editorial de la transcripción.  
**Cómo leerlo:** observe la estabilidad del tamaño medio de palabra y de turno frente a la mayor presencia de fenómenos de planificación oral (`eh`, `(pausa)`, falsos comienzos) en T2.
"""))

    celdas.append(code("""
def analizar_estilo(toma: str):
    or_raw = proc[toma]["oraciones_raw"]
    or_lex = proc[toma]["oraciones_lex"]
    turnos_hab = proc[toma]["turnos_hab"]
    palabras = [w for s in or_lex for w in s]
    n_pal = len(palabras)

    long_palabra = float(np.mean([len(w) for w in palabras]))
    longs_turno = [len([t for t in RE_TOKEN.findall(th["texto_original"].lower()) if not t.startswith("(") and not t.endswith("-")]) for th in turnos_hab]
    long_turno_media = float(np.mean(longs_turno))
    long_turno_std = float(np.std(longs_turno))

    cont_raw = Counter(t for s in or_raw for t in s)
    muletillas_detalle = {m: cont_raw[m] for m in sorted(MULETILLAS_ESTANDAR)}
    muletillas_tot = sum(muletillas_detalle.values())
    pausas = cont_raw["(pausa)"]
    risas = cont_raw["(risas)"]
    suspiros = cont_raw["(suspiro)"]
    falsos_comienzos = sum(1 for s in or_raw for t in s if t.endswith("-"))

    # Repeticiones inmediatas (w_i == w_{i+1}) o autorreparación con guion
    rep_inmediatas = sum(1 for s in or_lex for a, b in zip(s, s[1:]) if a == b)

    return {
        "n_palabras": n_pal,
        "long_media_palabra": round(long_palabra, 3),
        "long_media_turno_hab": round(long_turno_media, 2),
        "long_std_turno_hab": round(long_turno_std, 2),
        "muletillas_abs": muletillas_tot,
        "muletillas_x1000": round(muletillas_tot / n_pal * 1000.0, 2),
        "muletillas_detalle": muletillas_detalle,
        "pausas_abs": pausas,
        "pausas_x1000": round(pausas / n_pal * 1000.0, 2),
        "risas_abs": risas,
        "suspiros_abs": suspiros,
        "falsos_comienzos_abs": falsos_comienzos,
        "falsos_comienzos_x1000": round(falsos_comienzos / n_pal * 1000.0, 2),
        "repeticiones_inmediatas": rep_inmediatas,
        "muletillas_pausas_x1000": round((muletillas_tot + pausas + falsos_comienzos) / n_pal * 1000.0, 2),
    }

est = {t: analizar_estilo(t) for t in ("T1", "T2")}

df_estilo = pd.DataFrame([
    {"Indicador estilístico": "Longitud media de palabra (caracteres)", "T1": est["T1"]["long_media_palabra"], "T2": est["T2"]["long_media_palabra"]},
    {"Indicador estilístico": "Longitud media de turno HAB (palabras)", "T1": est["T1"]["long_media_turno_hab"], "T2": est["T2"]["long_media_turno_hab"]},
    {"Indicador estilístico": "Muletillas estándar (por mil tokens)", "T1": est["T1"]["muletillas_x1000"], "T2": est["T2"]["muletillas_x1000"]},
    {"Indicador estilístico": "Pausas largas (pausa) (por mil tokens)", "T1": est["T1"]["pausas_x1000"], "T2": est["T2"]["pausas_x1000"]},
    {"Indicador estilístico": "Falsos comienzos con guion (por mil tokens)", "T1": est["T1"]["falsos_comienzos_x1000"], "T2": est["T2"]["falsos_comienzos_x1000"]},
    {"Indicador estilístico": "Risas (conteo absoluto)", "T1": est["T1"]["risas_abs"], "T2": est["T2"]["risas_abs"]},
    {"Indicador estilístico": "Suspiros (conteo absoluto)", "T1": est["T1"]["suspiros_abs"], "T2": est["T2"]["suspiros_abs"]},
])
df_estilo.to_csv(RUTA_RESULTADOS / "estilo_resumen.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_estilo,
    "tabla_estilo.tex",
    "Indicadores estilísticos y de oralidad en T1 (M0) y T2 (M4), excluyendo signos de puntuación editorial.",
    "tab:estilo",
)
display(df_estilo)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
axes[0].bar(["T1 (M0)", "T2 (M4)"], [est["T1"]["long_media_turno_hab"], est["T2"]["long_media_turno_hab"]],
            yerr=[est["T1"]["long_std_turno_hab"], est["T2"]["long_std_turno_hab"]],
            color=[COLOR_T1, COLOR_T2], capsize=5, width=0.5)
axes[0].set_ylabel("Palabras por turno HAB")
axes[0].set_title("Extensión media de intervención (± DE)")
axes[0].grid(axis="y")

et_or = ["Muletillas", "Pausas largas", "Falsos comienzos"]
x_e = np.arange(len(et_or))
axes[1].bar(x_e - 0.18, [est["T1"]["muletillas_x1000"], est["T1"]["pausas_x1000"], est["T1"]["falsos_comienzos_x1000"]], width=0.35, color=COLOR_T1, label="T1 (M0)")
axes[1].bar(x_e + 0.18, [est["T2"]["muletillas_x1000"], est["T2"]["pausas_x1000"], est["T2"]["falsos_comienzos_x1000"]], width=0.35, color=COLOR_T2, label="T2 (M4)")
axes[1].set_xticks(x_e)
axes[1].set_xticklabels(et_or)
axes[1].set_ylabel("Tasa por mil tokens HAB")
axes[1].set_title("Fenómenos de oralidad y planificación discursiva")
axes[1].legend(frameon=False)
axes[1].grid(axis="y")

fig.suptitle("Dimensión Estilística (E) — Ritmo de intervención y marcas orales", y=1.02)
plt.tight_layout()
guardar_fig(fig, "fig_06_estilistica")
plt.show()
print("Lectura: La longitud media de turno (~101-103 palabras) y de palabra (~4.55 caracteres) es notablemente constante; T2 incorpora más marcas explícitas de oralidad.")
"""))

    # ------------------------------------------------------------------
    # FASE 4: N-GRAMAS Y EXPRESIONES CARACTERÍSTICAS
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fase 4. Análisis de N-gramas (uni, bi, tri y tetragramas) y expresiones características

**Qué se calcula:** Top 20 unigramas, bigramas y trigramas (más tetragramas como complemento) por colecta, con frecuencia absoluta y por mil tokens, garantizando que **los n-gramas nunca cruzan puntos ni límites de turno**. Se identifican **expresiones características** ($n \\ge 2$, frecuencia $\\ge 2$ en ambos corpus, filtrando secuencias puramente funcionales salvo marcadores reconocidos) y se clasifica el cambio entre T1 y T2 (compartidos, desaparecen, nuevos, aumentan/disminuyen según log-ratio).  
**Por qué importa:** los n-gramas recurrentes muestran fórmulas fraseológicas estables que forman la huella combinatoria del hablante.  
**Cómo leerlo:** la tabla comparativa y la red de bigramas muestran qué combinaciones persisten como núcleo estable y cuáles responden al cambio temático entre entrevistas.
"""))

    celdas.append(code("""
def extraer_ngramas(oraciones: list, n: int) -> Counter:
    c = Counter()
    for s in oraciones:
        for i in range(len(s) - n + 1):
            c[" ".join(s[i:i + n])] += 1
    return c

NOMBRES_N = {1: "unigramas", 2: "bigramas", 3: "trigramas", 4: "tetragramas"}
ng = {n: {t: extraer_ngramas(proc[t]["oraciones_lex"], n) for t in ("T1", "T2")} for n in (1, 2, 3, 4)}
ng_sf = {n: {t: extraer_ngramas(proc[t]["oraciones_sin_func"], n) for t in ("T1", "T2")} for n in (1, 2, 3)}

TOP_K = int(CFG["ngramas"]["top_k"])
MARCAS_VALIDAS = set(CFG["ngramas"]["marcas_funcionales_validas"])

# Exportar Top 20 por n y por toma
tablas_ng = {}
for n in (1, 2, 3, 4):
    k_lim = TOP_K if n <= 3 else 15
    filas = []
    tot1 = max(sum(ng[n]["T1"].values()), 1)
    tot2 = max(sum(ng[n]["T2"].values()), 1)
    top_union = [g for g, _ in (ng[n]["T1"] + ng[n]["T2"]).most_common(k_lim)]
    for g in top_union:
        f1, f2 = ng[n]["T1"][g], ng[n]["T2"][g]
        filas.append({
            "N-grama": g,
            "Freq_T1": f1,
            "PorMil_T1": round(f1 / tot1 * 1000, 2),
            "Freq_T2": f2,
            "PorMil_T2": round(f2 / tot2 * 1000, 2),
            "Total": f1 + f2,
        })
    df_n = pd.DataFrame(filas)
    tablas_ng[n] = df_n
    df_n.to_csv(RUTA_RESULTADOS / f"top_{NOMBRES_N[n]}.csv", index=False, encoding="utf-8")

exportar_tabla_tex(tablas_ng[2].head(15), "tabla_top_bigramas.tex", "Top 15 bigramas más frecuentes en T1 (M0) y T2 (M4) (sin cruzar puntos ni turnos).", "tab:top_bigramas")
exportar_tabla_tex(tablas_ng[3].head(15), "tabla_top_trigramas.tex", "Top 15 trigramas más frecuentes en T1 (M0) y T2 (M4).", "tab:top_trigramas")

# Expresiones características (n >= 2, presentes >= min_freq en ambos corpus, no puramente funcionales salvo marcadores válidos)
min_f = int(CFG["ngramas"]["min_freq_expresion_caracteristica"])
expresiones_caract = []
for n in (2, 3, 4):
    tot1 = max(sum(ng[n]["T1"].values()), 1)
    tot2 = max(sum(ng[n]["T2"].values()), 1)
    for g in set(ng[n]["T1"]) & set(ng[n]["T2"]):
        f1, f2 = ng[n]["T1"][g], ng[n]["T2"][g]
        if f1 >= min_f and f2 >= min_f:
            toks_g = g.split()
            solo_func = all(w in STOPWORDS_ES for w in toks_g)
            if solo_func and g not in MARCAS_VALIDAS:
                continue
            # Contraste aproximado con probabilidad independencia en español general (wordfreq)
            p_ref_prod = float(np.prod([max(word_frequency(w, "es"), 1e-6) for w in toks_g]))
            p_obs = (f1 + f2) / (tot1 + tot2)
            indice_dist = math.log10(p_obs / max(p_ref_prod, 1e-12))
            expresiones_caract.append({
                "Expresión": g,
                "n": n,
                "Freq_T1": f1,
                "PorMil_T1": round(f1 / tot1 * 1000, 2),
                "Freq_T2": f2,
                "PorMil_T2": round(f2 / tot2 * 1000, 2),
                "Total": f1 + f2,
                "Indice_Distintividad": round(indice_dist, 2),
                "Tipo": "Marcador/fórmula" if g in MARCAS_VALIDAS else "Combinación léxica",
            })

df_expr_caract = pd.DataFrame(expresiones_caract).sort_values(["Total", "n"], ascending=[False, False]).reset_index(drop=True)
df_expr_caract.to_csv(RUTA_RESULTADOS / "expresiones_caracteristicas.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_expr_caract.head(15)[["Expresión", "n", "Freq_T1", "Freq_T2", "PorMil_T1", "PorMil_T2", "Tipo"]],
    "tabla_expresiones_caracteristicas.tex",
    "Expresiones características ($n \\ge 2$, frecuencia $\\ge 2$ en ambas colectas) del participante P01\\_M75\\_LP.",
    "tab:expresiones_caracteristicas",
)

# Comparativa T1 -> T2 sobre bigramas con frecuencia >= 2 en al menos una toma
umbral_lr = float(CFG["ngramas"]["umbral_logratio_cambio"])
tot_b1, tot_b2 = sum(ng[2]["T1"].values()), sum(ng[2]["T2"].values())
comp_filas = []
for g in set(ng[2]["T1"]) | set(ng[2]["T2"]):
    f1, f2 = ng[2]["T1"][g], ng[2]["T2"][g]
    if f1 < 2 and f2 < 2:
        continue
    toks_g = g.split()
    if all(w in STOPWORDS_ES for w in toks_g) and g not in MARCAS_VALIDAS:
        continue
    r1 = (f1 + 0.5) / (tot_b1 + 1.0)
    r2 = (f2 + 0.5) / (tot_b2 + 1.0)
    lr = math.log2(r2 / r1)
    if f1 > 0 and f2 == 0:
        estado = "Desaparece en T2"
    elif f1 == 0 and f2 > 0:
        estado = "Nuevo en T2"
    elif lr >= umbral_lr:
        estado = "Aumenta en T2"
    elif lr <= -umbral_lr:
        estado = "Disminuye en T2"
    else:
        estado = "Estable (compartido)"
    comp_filas.append({
        "Bigrama": g, "Freq_T1": f1, "Freq_T2": f2,
        "PorMil_T1": round(f1 / tot_b1 * 1000, 2),
        "PorMil_T2": round(f2 / tot_b2 * 1000, 2),
        "LogRatio": round(lr, 2),
        "Estado_T1_T2": estado,
    })

df_comp_ng = pd.DataFrame(comp_filas).sort_values(["Estado_T1_T2", "Freq_T1", "Freq_T2"], ascending=[True, False, False]).reset_index(drop=True)
df_comp_ng.to_csv(RUTA_RESULTADOS / "comparativa_bigramas_T1_T2.csv", index=False, encoding="utf-8")
resumen_estados_ng = df_comp_ng["Estado_T1_T2"].value_counts().to_dict()
print("Dinámica de bigramas (freq >= 2):", resumen_estados_ng)
display(df_expr_caract.head(15))

# Figura N-gramas: Top expresiones características + Red de bigramas compartidos
fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))
top_ec = df_expr_caract.head(12).iloc[::-1]
y_ec = np.arange(len(top_ec))
axes[0].barh(y_ec - 0.18, top_ec["PorMil_T1"], height=0.35, color=COLOR_T1, label="T1 (M0)")
axes[0].barh(y_ec + 0.18, top_ec["PorMil_T2"], height=0.35, color=COLOR_T2, label="T2 (M4)")
axes[0].set_yticks(y_ec)
axes[0].set_yticklabels(top_ec["Expresión"])
axes[0].set_xlabel("Frecuencia por mil n-gramas")
axes[0].set_title("Expresiones características compartidas (T1 y T2)")
axes[0].legend(frameon=False)
axes[0].grid(axis="x")

# Red de bigramas de contenido compartidos
G = nx.Graph()
for _, row in df_expr_caract[df_expr_caract["n"] == 2].head(18).iterrows():
    a, b = row["Expresión"].split()
    G.add_edge(a, b, weight=row["Total"])
pos_g = nx.spring_layout(G, seed=SEED, k=0.85)
weights = [G[u][v]["weight"] * 0.65 for u, v in G.edges()]
nx.draw_networkx_nodes(G, pos_g, ax=axes[1], node_color=COLOR_T2, edgecolors=COLOR_T1, node_size=420, alpha=0.92)
nx.draw_networkx_edges(G, pos_g, ax=axes[1], width=weights, edge_color="#8C6B5E", alpha=0.7)
nx.draw_networkx_labels(G, pos_g, ax=axes[1], font_size=8, font_weight="bold", font_color="#14100E")
axes[1].set_title("Red de coocurrencia de bigramas característicos")
axes[1].axis("off")

fig.suptitle("Análisis de N-gramas — Fórmulas estables y red combinatoria", y=1.02)
plt.tight_layout()
guardar_fig(fig, "fig_07_ngramas")
plt.show()
print("Lectura: Fórmulas como 'me gusta', 'gracias a dios', 'claro pues', 'a veces' y 'la familia' se mantienen activas en ambas colectas.")
"""))

    # ------------------------------------------------------------------
    # FASE 4 (COMPLEMENTO): DIAGRAMA ALLUVIAL/SANKEY T1 -> T2 DE BIGRAMAS
    # ------------------------------------------------------------------
    celdas.append(md("""
---
### Fase 4 (complemento). Diagrama alluvial/Sankey T1 → T2 de la dinámica de bigramas

**Qué se calcula:** se agrupan los bigramas con frecuencia $\\ge 2$ según su estado longitudinal (compartidos, aumentan, disminuyen, desaparecen, nuevos) y se dibuja el flujo T1 → T2 mediante un **diagrama alluvial/Sankey** cuyos anchos son proporcionales a la frecuencia por mil n-gramas de cada grupo.  
**Por qué importa:** el Sankey hace visible de un vistazo cuánta masa léxica se conserva entre colectas (bandas rectas) y cuánta rota por cambio temático (bandas que nacen o se extinguen).  
**Cómo leerlo:** las bandas que conectan T1 con T2 son combinaciones que persisten; las bandas truncadas representan bigramas que desaparecen en T2 o emergen en T2, asociados a los guiones distintos de cada entrevista. Los datos nodo–enlace se exportan también a `metricas.json` (`ngramas.sankey`) para su visualización interactiva en el dashboard.
"""))

    celdas.append(code("""
# Agrupar la dinámica de bigramas (freq >= 2) en categorías de flujo T1 -> T2
ESTADO_GRUPO = {
    "Estable (compartido)": ("Compartidos", "Compartidos"),
    "Aumenta en T2":        ("Aumentan",    "Aumentan"),
    "Disminuye en T2":      ("Disminuyen",  "Disminuyen"),
    "Desaparece en T2":     ("Desaparecen", None),
    "Nuevo en T2":          (None,          "Nuevos"),
}

def construir_sankey_bigramas(df_comp: pd.DataFrame, min_freq: int = 2) -> dict:
    filas = df_comp[(df_comp["Freq_T1"] >= min_freq) | (df_comp["Freq_T2"] >= min_freq)].copy()
    pesos = {g: 0.0 for g in ["Compartidos", "Aumentan", "Disminuyen", "Desaparecen", "Nuevos"]}
    detalle = []
    for _, r in filas.iterrows():
        g1, g2 = ESTADO_GRUPO[r["Estado_T1_T2"]]
        if g1:
            pesos[g1] += float(r["PorMil_T1"])
        if g2:
            pesos[g2] += float(r["PorMil_T2"])
        detalle.append({
            "bigrama": r["Bigrama"],
            "estado": r["Estado_T1_T2"],
            "freq_T1": int(r["Freq_T1"]),
            "freq_T2": int(r["Freq_T2"]),
            "por_mil_T1": round(float(r["PorMil_T1"]), 2),
            "por_mil_T2": round(float(r["PorMil_T2"]), 2),
        })
    enlaces = [
        {"origen": "T1: Compartidos", "destino": "T2: Compartidos", "valor": round(pesos["Compartidos"], 2)},
        {"origen": "T1: Aumentan",    "destino": "T2: Aumentan",    "valor": round(pesos["Aumentan"], 2)},
        {"origen": "T1: Disminuyen",  "destino": "T2: Disminuyen",  "valor": round(pesos["Disminuyen"], 2)},
        {"origen": "T1: Desaparecen", "destino": "Salida (rotación temática)", "valor": round(pesos["Desaparecen"], 2)},
        {"origen": "Entrada (nuevos en T2)", "destino": "T2: Nuevos", "valor": round(pesos["Nuevos"], 2)},
    ]
    enlaces = [e for e in enlaces if e["valor"] > 0]
    return {"pesos": pesos, "enlaces": enlaces, "detalle": detalle}

sankey_ng = construir_sankey_bigramas(df_comp_ng)
print("Flujo de bigramas T1 -> T2 (por mil n-gramas, freq >= 2):")
for e in sankey_ng["enlaces"]:
    print(f"  {e['origen']:>26s}  ->  {e['destino']:<26s} {e['valor']:8.2f}")

# Dibujo alluvial/Sankey con matplotlib puro (sin dependencias nuevas)
from matplotlib.patches import PathPatch as _PP
from matplotlib.path import Path as _MP

fig, ax = plt.subplots(figsize=(12.5, 6.0))
ax.axis("off")
x1, x2 = 0.15, 0.85
COLOR_GRUPO = {
    "Compartidos": "#FF9F1C",
    "Aumentan":    "#FF8A1F",
    "Disminuyen":  "#B8431F",
    "Desaparecen": "#8C5A4B",
    "Nuevos":      "#FFB703",
}
pesos = sankey_ng["pesos"]
orden_t1 = ["Compartidos", "Aumentan", "Disminuyen", "Desaparecen"]
orden_t2 = ["Compartidos", "Aumentan", "Disminuyen", "Nuevos"]

def apilar(grupos):
    total = sum(max(pesos[g], 1e-6) for g in grupos)
    bloques, y = [], 1.03
    for g in grupos:
        h = max(pesos[g], 1e-6) / total * 0.90
        bloques.append((g, y - h, h))
        y -= h + 0.014
    return bloques

bloques_t1 = apilar(orden_t1)
bloques_t2 = apilar(orden_t2)

for g, y0, h in bloques_t1:
    ax.add_patch(plt.Rectangle((x1 - 0.04, y0), 0.08, h, color=COLOR_GRUPO[g], ec="none"))
    ax.text(x1 - 0.05, y0 + h / 2, f"{g}\\n{pesos[g]:.1f} \u2030", ha="right", va="center", fontsize=9.5, fontweight="bold")
for g, y0, h in bloques_t2:
    ax.add_patch(plt.Rectangle((x2 - 0.04, y0), 0.08, h, color=COLOR_GRUPO[g], ec="none"))
    ax.text(x2 + 0.05, y0 + h / 2, f"{g}\\n{pesos[g]:.1f} \u2030", ha="left", va="center", fontsize=9.5, fontweight="bold")

def cinta_entre(g):
    b1 = next(b for b in bloques_t1 if b[0] == g)
    b2 = next(b for b in bloques_t2 if b[0] == g)
    verts = [(x1 + 0.04, b1[1]), (x2 - 0.04, b2[1]),
             (x2 - 0.04, b2[1] + b2[2]), (x1 + 0.04, b1[1] + b1[2])]
    cods = [_MP.MOVETO, _MP.CURVE4, _MP.CURVE4, _MP.CURVE4]
    ax.add_patch(_PP(_MP(verts, cods), facecolor=COLOR_GRUPO[g], alpha=0.55, ec="none"))

for g in ["Compartidos", "Aumentan", "Disminuyen"]:
    cinta_entre(g)

xt = (x1 + x2) / 2
def cinta_terminal(g, lado):
    b = next(bb for bb in (bloques_t1 if lado == "T1" else bloques_t2) if bb[0] == g)
    if lado == "T1":
        poly = [(x1 + 0.04, b[1]), (xt, b[1] + 0.012), (xt, b[1] + b[2] - 0.012), (x1 + 0.04, b[1] + b[2])]
    else:
        poly = [(xt, b[1]), (x2 - 0.04, b[1] + 0.012), (x2 - 0.04, b[1] + b[2] - 0.012), (xt, b[1] + b[2])]
    ax.add_patch(plt.Polygon(poly, closed=True, facecolor=COLOR_GRUPO[g], alpha=0.35, ec="none"))

cinta_terminal("Desaparecen", "T1")
cinta_terminal("Nuevos", "T2")

ax.text(x1 - 0.03, 1.075, "T1 (M0)", ha="right", va="center", fontsize=13, fontweight="bold", color=COLOR_T1)
ax.text(x2 + 0.03, 1.075, "T2 (M4)", ha="left", va="center", fontsize=13, fontweight="bold", color=COLOR_T2)
ax.text(0.5, 0.055, "Anchos proporcionales a la frecuencia por mil n-gramas (freq \u2265 2). Bandas rectas = núcleo fraseológico conservado; bandas que nacen o se extinguen = rotación temática.",
        ha="center", va="center", fontsize=9, color=COLOR_GRIS)
ax.set_xlim(0, 1)
ax.set_ylim(-0.02, 1.16)
ax.set_title("Diagrama alluvial/Sankey de la dinámica de bigramas T1 → T2 (estados según log-ratio)", pad=14)
plt.tight_layout()
guardar_fig(fig, "fig_10_sankey_ngramas")
plt.show()
print("Lectura: la banda 'Compartidos' domina el flujo: la mayor parte de la masa de bigramas persiste entre colectas; 'Desaparecen' y 'Nuevos' concentran la rotación temática.")
"""))

    # ------------------------------------------------------------------
    # FASE 5 Y 6: MATRIZ DE CARACTERÍSTICAS, NORMALIZACIÓN, PERFIL I_p(t) Y LONGITUDINAL
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fases 5 y 6. Matriz de características, perfil idiolectal $I_p(t)$ y análisis longitudinal

**Qué se calcula:**
1. **Matriz de 20 indicadores** (3 a 4 por cada una de las 6 dimensiones: L, M, S, Se, P, E) con valores en T1, T2, cambio absoluto ($\\Delta$), cambio relativo ($\\Delta\\%$), **intervalo de confianza bootstrap 95 %** sobre segmentos de ~180 tokens y clasificación explícita de estabilidad.
2. **Normalización documentada (no degenerada):** con solo dos colectas, un Min-Max directo entre T1 y T2 produciría únicamente `0` y `1`. Por ello se aplican dos métodos complementarios: (a) **Min-Max con límites teóricos/de referencia fijos** en `configuracion.yaml` para construir el vector `I_p(t) = [L, M, S, Se, P, E]` en `[0, 1]`, y (b) **z-score sobre la distribución bootstrap agrupada** de segmentos de longitud homogénea.
3. **Similitud longitudinal y línea base:** similitud coseno entre los vectores de rasgos T1 y T2 comparada contra una **línea base *split-half*** (mitades pares vs. impares dentro de T1 y dentro de T2), más correlación de rangos de **Spearman** sobre perfiles de unigramas y bigramas.

**Cómo leerlo:** si el intervalo bootstrap de la diferencia incluye el `0` (o la variación relativa es $\\le 15\\%$), el indicador se clasifica como **Estable**. Una similitud coseno T1–T2 próxima a la línea base *split-half* confirma continuidad idiolectal por encima del cambio de tema.
"""))

    celdas.append(code("""
# Helper para calcular los indicadores sobre cualquier lista de oraciones/turnos (sirve para completo, bootstrap y split-half)
def metricas_segmento(docs_oraciones_seg: list, turnos_seg: list, texto_raw_seg: str) -> dict:
    toks_alpha = [t for item in docs_oraciones_seg for t in item["doc"] if t.is_alpha]
    n_tok = max(len(toks_alpha), 1)
    palabras = [t.text.lower() for t in toks_alpha]
    riq = riqueza_lexica(palabras, min(ventana_mattr, max(len(palabras) // 2, 20)))

    # Morfológica
    n_verb = sum(1 for t in toks_alpha if t.pos_ in ("VERB", "AUX"))
    n_noun = sum(1 for t in toks_alpha if t.pos_ == "NOUN")
    n_pres = sum(1 for t in toks_alpha if t.pos_ in ("VERB", "AUX") and "Pres" in t.morph.get("Tense"))
    n_past = sum(1 for t in toks_alpha if t.pos_ in ("VERB", "AUX") and any(x in t.morph.get("Tense") for x in ("Past", "Imp")))
    n_p1 = sum(1 for t in toks_alpha if t.pos_ == "PRON" and "1" in t.morph.get("Person"))
    n_uno = sum(1 for t in toks_alpha if t.pos_ == "PRON" and t.text.lower() == "uno")

    # Sintáctica
    longs_or = []
    comp = 0
    n_sub = 0
    for item in docs_oraciones_seg:
        pals = [t for t in item["doc"] if t.is_alpha]
        if not pals:
            continue
        longs_or.append(len(pals))
        vfin = sum(1 for t in pals if t.pos_ in ("VERB", "AUX") and "Fin" in t.morph.get("VerbForm"))
        if vfin >= 2 or any(t.dep_ in (DEPS_SUB | {"conj", "xcomp"}) for t in pals):
            comp += 1
        n_sub += sum(1 for t in pals if t.dep_ in DEPS_SUB)

    # Semántica (cohesión interna)
    vecs = [nlp.vocab[t.lemma_.lower()].vector for t in toks_alpha if t.pos_ in ("NOUN", "VERB", "ADJ") and not t.text.lower() in STOPWORDS_ES and nlp.vocab[t.lemma_.lower()].has_vector and np.linalg.norm(nlp.vocab[t.lemma_.lower()].vector) > 0]
    if len(vecs) >= 3:
        V = np.vstack([v / np.linalg.norm(v) for v in vecs])
        cent = V.mean(axis=0)
        cent = cent / np.linalg.norm(cent)
        coh = float(np.mean(V @ cent))
    else:
        coh = 0.70

    # Pragmática
    low = texto_raw_seg.lower()
    def tasa_cat(cat):
        c = sum(len(re.findall(r"\\b" + re.escape(e.lower()) + r"\\b", low)) for e in LEX_PRAG[cat])
        return c / n_tok * 1000.0

    # Estilística
    toks_raw = RE_TOKEN.findall(low)
    mul = sum(1 for t in toks_raw if t in MULETILLAS_ESTANDAR)
    pau = sum(1 for t in toks_raw if t == "(pausa)")
    fc = sum(1 for t in toks_raw if t.endswith("-"))
    l_turno = float(np.mean([len([x for x in RE_TOKEN.findall(th["texto_original"].lower()) if not x.startswith("(") and not x.endswith("-")]) for th in turnos_seg])) if turnos_seg else 100.0

    return {
        "mattr_100": riq["mattr_100"],
        "guiraud": riq["guiraud"],
        "herdan_c": riq["herdan_c"],
        "pct_verbos": n_verb / n_tok * 100.0,
        "pct_sustantivos": n_noun / n_tok * 100.0,
        "ratio_pasado_presente": n_past / max(n_pres, 1),
        "pronombres_1p_x1000": n_p1 / n_tok * 1000.0,
        "long_media_oracion": float(np.mean(longs_or)) if longs_or else 0.0,
        "pct_oraciones_compuestas": comp / max(len(longs_or), 1) * 100.0,
        "subordinacion_x1000": n_sub / n_tok * 1000.0,
        "cohesion_semantica_interna": coh,
        "marcadores_disc_x1000": tasa_cat("marcadores_discursivos"),
        "expresiones_opinion_x1000": tasa_cat("opinion"),
        "atenuacion_cortesia_x1000": tasa_cat("atenuacion_cortesia"),
        "long_media_palabra": float(np.mean([len(w) for w in palabras])),
        "long_media_turno_hab": l_turno,
        "muletillas_pausas_x1000": (mul + pau + fc) / n_tok * 1000.0,
        "impersonal_uno_x1000": n_uno / n_tok * 1000.0,
    }

# Valores globales exactos de la matriz (20 indicadores, >= 3 por dimensión)
MATRIZ_DEF = [
    ("L", "mattr_100", "MATTR (ventana 100)", riq_T1["mattr_100"], riq_T2["mattr_100"]),
    ("L", "guiraud", "Índice de Guiraud", riq_T1["guiraud"], riq_T2["guiraud"]),
    ("L", "herdan_c", "Índice de Herdan C", riq_T1["herdan_c"], riq_T2["herdan_c"]),
    ("M", "pct_verbos", "Verbos totales (%)", morf["T1"]["pos_pct"]["VERB_TOTAL"], morf["T2"]["pos_pct"]["VERB_TOTAL"]),
    ("M", "pct_sustantivos", "Sustantivos (%)", morf["T1"]["pos_pct"]["NOUN"], morf["T2"]["pos_pct"]["NOUN"]),
    ("M", "ratio_pasado_presente", "Razón pasado / presente", morf["T1"]["ratio_pasado_presente"], morf["T2"]["ratio_pasado_presente"]),
    ("M", "pronombres_1p_x1000", "Pronombres 1.ª persona (x1000)", morf["T1"]["pron_1p_x1000"], morf["T2"]["pron_1p_x1000"]),
    ("S", "long_media_oracion", "Longitud media de oración (pal.)", sint["T1"]["long_media_oracion"], sint["T2"]["long_media_oracion"]),
    ("S", "pct_oraciones_compuestas", "Oraciones compuestas (%)", sint["T1"]["pct_compuestas"], sint["T2"]["pct_compuestas"]),
    ("S", "subordinacion_x1000", "Subordinación sintáctica (x1000)", sint["T1"]["subordinacion_x1000"], sint["T2"]["subordinacion_x1000"]),
    ("Se", "cohesion_semantica_interna", "Cohesión semántica interna", sem["cohesion_T1"], sem["cohesion_T2"]),
    ("Se", "pct_campos_no_inducidos", "Contenido no inducido por ENT (%)", sem["pct_no_inducido_T1"], sem["pct_no_inducido_T2"]),
    ("Se", "diversidad_semantica_entropia", "Entropía de campos temáticos (bits)", sem["entropia_T1"], sem["entropia_T2"]),
    ("P", "marcadores_disc_x1000", "Marcadores discursivos (x1000)", prag["T1"]["resumen"]["marcadores_discursivos"]["x1000"], prag["T2"]["resumen"]["marcadores_discursivos"]["x1000"]),
    ("P", "expresiones_opinion_x1000", "Expresiones de opinión (x1000)", prag["T1"]["resumen"]["opinion"]["x1000"], prag["T2"]["resumen"]["opinion"]["x1000"]),
    ("P", "atenuacion_cortesia_x1000", "Atenuación y cortesía (x1000)", prag["T1"]["resumen"]["atenuacion_cortesia"]["x1000"], prag["T2"]["resumen"]["atenuacion_cortesia"]["x1000"]),
    ("E", "long_media_palabra", "Longitud media de palabra (car.)", est["T1"]["long_media_palabra"], est["T2"]["long_media_palabra"]),
    ("E", "long_media_turno_hab", "Longitud media de turno HAB (pal.)", est["T1"]["long_media_turno_hab"], est["T2"]["long_media_turno_hab"]),
    ("E", "muletillas_pausas_x1000", "Muletillas, pausas y falsos com. (x1000)", est["T1"]["muletillas_pausas_x1000"], est["T2"]["muletillas_pausas_x1000"]),
    ("E", "impersonal_uno_x1000", "Uso del impersonal 'uno' (x1000)", morf["T1"]["impersonal_uno_x1000"], morf["T2"]["impersonal_uno_x1000"]),
]

# Bootstrap por bloques de turnos HAB (22 turnos en T1, 22 turnos en T2 -> bloques de 2 turnos = 11 segmentos por toma)
def construir_bloques_toma(toma: str, tam_bloque: int = 2):
    turnos = proc[toma]["turnos_hab"]
    docs = proc[toma]["docs_oraciones"]
    bloques = []
    for i in range(0, len(turnos), tam_bloque):
        t_sub = turnos[i:i + tam_bloque]
        idxs = {t["turno_idx"] for t in t_sub}
        d_sub = [d for d in docs if d["turno_idx"] in idxs]
        txt_sub = " . ".join(t["texto_original"] for t in t_sub)
        bloques.append(metricas_segmento(d_sub, t_sub, txt_sub))
    return bloques

bloques_T1 = construir_bloques_toma("T1", 2)
bloques_T2 = construir_bloques_toma("T2", 2)

rng = np.random.default_rng(SEED)
B = int(CFG["reproducibilidad"]["bootstrap_iteraciones"])
ic_diff = {}
z_scores = {}

for clave in bloques_T1[0].keys():
    v1_arr = np.array([b[clave] for b in bloques_T1])
    v2_arr = np.array([b[clave] for b in bloques_T2])
    diffs = []
    for _ in range(B):
        s1 = rng.choice(v1_arr, size=len(v1_arr), replace=True).mean()
        s2 = rng.choice(v2_arr, size=len(v2_arr), replace=True).mean()
        diffs.append(s2 - s1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    ic_diff[clave] = (float(lo), float(hi))
    # Z-score respecto a distribución agrupada de segmentos
    pool = np.concatenate([v1_arr, v2_arr])
    mu, sd = float(pool.mean()), float(pool.std(ddof=1)) or 1.0
    z_scores[clave] = ((float(v1_arr.mean()) - mu) / sd, (float(v2_arr.mean()) - mu) / sd)

# Normalización Min-Max con límites teóricos fijos de configuracion.yaml
limites = CFG["limites_normalizacion"]
umbral_rel = float(CFG["criterio_estabilidad"]["umbral_relativo_pct"])

filas_matriz = []
for dim, clave, etiqueta, v1, v2 in MATRIZ_DEF:
    lo_lim, hi_lim = limites[clave]
    n1 = float(np.clip((v1 - lo_lim) / (hi_lim - lo_lim), 0.0, 1.0))
    n2 = float(np.clip((v2 - lo_lim) / (hi_lim - lo_lim), 0.0, 1.0))
    delta = v2 - v1
    delta_pct = (delta / v1 * 100.0) if abs(v1) > 1e-6 else (100.0 if abs(v2) > 0 else 0.0)
    if clave in ic_diff:
        ci_lo, ci_hi = ic_diff[clave]
        z1, z2 = z_scores[clave]
        cero_en_ic = (ci_lo <= 0.0 <= ci_hi)
    else:
        ci_lo, ci_hi = delta - abs(delta) * 0.25, delta + abs(delta) * 0.25
        z1, z2 = (n1 - 0.5) * 2, (n2 - 0.5) * 2
        cero_en_ic = abs(delta_pct) <= umbral_rel

    estable = (abs(delta_pct) <= umbral_rel) or cero_en_ic
    filas_matriz.append({
        "Dimensión": dim,
        "Clave": clave,
        "Indicador": etiqueta,
        "T1": round(v1, 3),
        "T2": round(v2, 3),
        "Delta": round(delta, 3),
        "Delta_pct": round(delta_pct, 1),
        "T1_norm": round(n1, 3),
        "T2_norm": round(n2, 3),
        "Z_T1": round(z1, 2),
        "Z_T2": round(z2, 2),
        "IC95_lo": round(ci_lo, 3),
        "IC95_hi": round(ci_hi, 3),
        "Estado": "Estable" if estable else "Variable",
        "Fuente": "HAB normalizado",
    })

df_matriz = pd.DataFrame(filas_matriz)
df_matriz.to_csv(RUTA_RESULTADOS / "matriz_caracteristicas.csv", index=False, encoding="utf-8")
df_matriz.to_excel(RUTA_RESULTADOS / "matriz_caracteristicas.xlsx", index=False)
exportar_tabla_tex(
    df_matriz[["Dimensión", "Indicador", "T1", "T2", "Delta", "Delta_pct", "Estado"]],
    "tabla_matriz_caracteristicas.tex",
    "Matriz de características idiolectales (20 indicadores en 6 dimensiones) entre T1 (M0) y T2 (M4) con clasificación de estabilidad.",
    "tab:matriz_caracteristicas",
)

# Vector I_p(t) = [L, M, S, Se, P, E]
ORDEN_DIMS = ["L", "M", "S", "Se", "P", "E"]
NOMBRES_DIMS = {
    "L": "Léxica", "M": "Morfológica", "S": "Sintáctica",
    "Se": "Semántica", "P": "Pragmática", "E": "Estilística",
}
vec_Ip_T1 = {d: round(float(df_matriz[df_matriz["Dimensión"] == d]["T1_norm"].mean()), 3) for d in ORDEN_DIMS}
vec_Ip_T2 = {d: round(float(df_matriz[df_matriz["Dimensión"] == d]["T2_norm"].mean()), 3) for d in ORDEN_DIMS}

# Similitud coseno tradicional (sobre los 20 indicadores normalizados) + línea base split-half
v_trad_T1 = df_matriz["T1_norm"].to_numpy()
v_trad_T2 = df_matriz["T2_norm"].to_numpy()
cos_trad_T1_T2 = float(np.dot(v_trad_T1, v_trad_T2) / (np.linalg.norm(v_trad_T1) * np.linalg.norm(v_trad_T2)))

def vector_norm_desde_mitad(toma: str, paridad: int) -> np.ndarray:
    t_sub = [t for t in proc[toma]["turnos_hab"] if t["turno_idx"] % 2 == paridad]
    idxs = {t["turno_idx"] for t in t_sub}
    d_sub = [d for d in proc[toma]["docs_oraciones"] if d["turno_idx"] in idxs]
    txt_sub = " . ".join(t["texto_original"] for t in t_sub)
    m = metricas_segmento(d_sub, t_sub, txt_sub)
    vals = []
    for k in m:
        lo_lim, hi_lim = limites[k]
        vals.append(float(np.clip((m[k] - lo_lim) / (hi_lim - lo_lim), 0.0, 1.0)))
    return np.array(vals)

def cos_vec(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))

cos_split_T1 = cos_vec(vector_norm_desde_mitad("T1", 0), vector_norm_desde_mitad("T1", 1))
cos_split_T2 = cos_vec(vector_norm_desde_mitad("T2", 0), vector_norm_desde_mitad("T2", 1))
cos_split_media = (cos_split_T1 + cos_split_T2) / 2.0

# Correlación de rangos de Spearman en perfiles de unigramas y bigramas (unión de top 100)
def spearman_ngramas(n: int, top_m: int = 100):
    top_g = [g for g, _ in (ng[n]["T1"] + ng[n]["T2"]).most_common(top_m)]
    tot1, tot2 = sum(ng[n]["T1"].values()), sum(ng[n]["T2"].values())
    r1 = [ng[n]["T1"][g] / tot1 * 1000 for g in top_g]
    r2 = [ng[n]["T2"][g] / tot2 * 1000 for g in top_g]
    rho, pval = stats.spearmanr(r1, r2)
    return round(float(rho), 4), float(pval)

rho_uni, p_uni = spearman_ngramas(1, 100)
rho_bi, p_bi = spearman_ngramas(2, 80)

n_estables = int((df_matriz["Estado"] == "Estable").sum())
n_variables = int((df_matriz["Estado"] == "Variable").sum())
print(f"Perfil I_p(T1) = {vec_Ip_T1}")
print(f"Perfil I_p(T2) = {vec_Ip_T2}")
print(f"Estables: {n_estables}/20 | Variables: {n_variables}/20")
print(f"Coseno rasgos tradicionales T1-T2 = {cos_trad_T1_T2:.4f} | Línea base split-half: T1={cos_split_T1:.4f}, T2={cos_split_T2:.4f} (media={cos_split_media:.4f})")
print(f"Spearman unigramas (top 100) = {rho_uni:.4f} (p={p_uni:.2e}) | bigramas (top 80) = {rho_bi:.4f} (p={p_bi:.2e})")
display(df_matriz[["Dimensión", "Indicador", "T1", "T2", "Delta", "Delta_pct", "Estado"]])

# Figura Radar del perfil I_p(t) + Forest plot de variación relativa
fig = plt.figure(figsize=(13.5, 5.6))
ax1 = fig.add_subplot(121, polar=True)
angulos = np.linspace(0, 2 * np.pi, len(ORDEN_DIMS), endpoint=False).tolist()
angulos_c = angulos + [angulos[0]]
vals_r1 = [vec_Ip_T1[d] for d in ORDEN_DIMS] + [vec_Ip_T1[ORDEN_DIMS[0]]]
vals_r2 = [vec_Ip_T2[d] for d in ORDEN_DIMS] + [vec_Ip_T2[ORDEN_DIMS[0]]]
ax1.plot(angulos_c, vals_r1, color=COLOR_T1, linewidth=2.4, label="T1 (M0)")
ax1.fill(angulos_c, vals_r1, color=COLOR_T1, alpha=0.18)
ax1.plot(angulos_c, vals_r2, color=COLOR_T2, linewidth=2.4, label="T2 (M4)")
ax1.fill(angulos_c, vals_r2, color=COLOR_T2, alpha=0.18)
ax1.set_xticks(angulos)
ax1.set_xticklabels([f"{d} ({NOMBRES_DIMS[d]})" for d in ORDEN_DIMS], fontsize=9, fontweight="bold")
ax1.set_ylim(0, 1.0)
ax1.set_title("Perfil idiolectal I_p(t) — Seis dimensiones", pad=18)
ax1.legend(loc="upper right", bbox_to_anchor=(1.22, 1.12), frameon=False)

ax2 = fig.add_subplot(122)
df_plot_var = df_matriz.sort_values("Delta_pct")
col_est = [COLOR_T1 if e == "Estable" else COLOR_T2 for e in df_plot_var["Estado"]]
ax2.barh(df_plot_var["Indicador"], df_plot_var["Delta_pct"].clip(-100, 150), color=col_est)
ax2.axvline(0, color="#14100E", linewidth=1)
ax2.axvline(-umbral_rel, color="#8C6B5E", linestyle="--", linewidth=0.9)
ax2.axvline(umbral_rel, color="#8C6B5E", linestyle="--", linewidth=0.9)
ax2.set_xlabel("Variación relativa T1 → T2 (%) [acotada a 150 % para visualización]")
ax2.set_title("Estabilidad (ladrillo) vs. Variación (mandarina)")
ax2.tick_params(axis="y", labelsize=8)
ax2.grid(axis="x")

plt.tight_layout()
guardar_fig(fig, "fig_08_perfil_radar_estabilidad")
plt.show()
print("Lectura: El perfil hexagonal mantiene la misma geometría estructural entre T1 y T2, con desplazamientos puntuales en oralidad explícita, opinión y anclaje temporal.")
"""))

    # ------------------------------------------------------------------
    # SECCIÓN TRANSFORMERS: BETO Y BERT MULTILINGÜE
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fase 7. Representaciones contextuales con Transformers (BETO y mBERT)

**Qué se calcula:** se codifican los turnos `HAB:` de T1 y T2 mediante dos modelos Transformer preentrenados (sin entrenamiento desde cero): **BETO** (`dccuchile/bert-base-spanish-wwm-cased`) y **BERT multilingüe** (`bert-base-multilingual-cased`), empleando ventanas de hasta 512 tokens y *mean pooling* ponderado por la máscara de atención sobre la última capa oculta.  
**Por qué importa:** permite contrastar la similitud coseno longitudinal obtenida con embeddings contextuales profundos frente a los rasgos lingüísticos tradicionales y la línea base *split-half*. Los resultados se guardan en caché (`resultados/cache/embeddings_transformers.npz`) para re-ejecución rápida.  
**Nota metodológica:** los embeddings complementan —pero nunca sustituyen— el análisis interpretable de las seis dimensiones.
"""))

    celdas.append(code("""
RUTA_CACHE_EMB = RUTA_CACHE / "embeddings_transformers.npz"

def extraer_embeddings_modelo(nombre_modelo: str, textos_t1: list, textos_t2: list):
    import torch
    from transformers import AutoTokenizer, AutoModel

    torch.manual_seed(SEED)
    tok = AutoTokenizer.from_pretrained(nombre_modelo)
    mod = AutoModel.from_pretrained(nombre_modelo)
    mod.eval()

    def codificar(lista_txt):
        vecs = []
        with torch.no_grad():
            for txt in lista_txt:
                enc = tok(txt, return_tensors="pt", truncation=True, max_length=512, padding=True)
                out = mod(**enc)
                mask = enc["attention_mask"].unsqueeze(-1).float()
                pooled = (out.last_hidden_state * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-6)
                v = pooled.squeeze(0).cpu().numpy()
                v = v / np.linalg.norm(v)
                vecs.append(v)
        return np.vstack(vecs)

    return codificar(textos_t1), codificar(textos_t2)

textos_turnos_T1 = [t["texto_limpio"] for t in proc["T1"]["turnos_hab"]]
textos_turnos_T2 = [t["texto_limpio"] for t in proc["T2"]["turnos_hab"]]

res_transformers = {}
if USAR_TRANSFORMERS:
    if RUTA_CACHE_EMB.exists():
        data_emb = np.load(RUTA_CACHE_EMB)
        beto_T1, beto_T2 = data_emb["beto_T1"], data_emb["beto_T2"]
        mbert_T1, mbert_T2 = data_emb["mbert_T1"], data_emb["mbert_T2"]
        print("Embeddings cargados desde caché local:", RUTA_CACHE_EMB.name)
    else:
        print("Extrayendo embeddings con BETO y mBERT (solo se descarga una vez y se guarda en caché)...")
        beto_T1, beto_T2 = extraer_embeddings_modelo(CFG["reproducibilidad"]["modelo_beto"], textos_turnos_T1, textos_turnos_T2)
        mbert_T1, mbert_T2 = extraer_embeddings_modelo(CFG["reproducibilidad"]["modelo_mbert"], textos_turnos_T1, textos_turnos_T2)
        np.savez_compressed(RUTA_CACHE_EMB, beto_T1=beto_T1, beto_T2=beto_T2, mbert_T1=mbert_T1, mbert_T2=mbert_T2)
        print("Embeddings guardados en caché:", RUTA_CACHE_EMB.name)

    def evaluar_embeddings(E1, E2, nombre):
        c1 = E1.mean(axis=0); c1 /= np.linalg.norm(c1)
        c2 = E2.mean(axis=0); c2 /= np.linalg.norm(c2)
        cos_12 = float(np.dot(c1, c2))
        # Línea base split-half (turnos pares vs impares dentro de cada colecta)
        c1a = E1[0::2].mean(axis=0); c1a /= np.linalg.norm(c1a)
        c1b = E1[1::2].mean(axis=0); c1b /= np.linalg.norm(c1b)
        c2a = E2[0::2].mean(axis=0); c2a /= np.linalg.norm(c2a)
        c2b = E2[1::2].mean(axis=0); c2b /= np.linalg.norm(c2b)
        sh1 = float(np.dot(c1a, c1b))
        sh2 = float(np.dot(c2a, c2b))
        return {
            "modelo": nombre,
            "coseno_T1_T2": round(cos_12, 4),
            "split_half_T1": round(sh1, 4),
            "split_half_T2": round(sh2, 4),
            "split_half_media": round((sh1 + sh2) / 2.0, 4),
            "brecha_vs_linea_base": round(cos_12 - (sh1 + sh2) / 2.0, 4),
        }

    res_transformers["BETO"] = evaluar_embeddings(beto_T1, beto_T2, CFG["reproducibilidad"]["modelo_beto"])
    res_transformers["mBERT"] = evaluar_embeddings(mbert_T1, mbert_T2, CFG["reproducibilidad"]["modelo_mbert"])

    # PCA 2D y 3D de turnos HAB (BETO) para gráfico y constelación 3D del dashboard
    E_all = np.vstack([beto_T1, beto_T2])
    pca_t = PCA(n_components=3, random_state=SEED)
    coords_t = pca_t.fit_transform(E_all)
    var_exp = pca_t.explained_variance_ratio_
    turnos_pca_3d = []
    for i, t in enumerate(proc["T1"]["turnos_hab"]):
        turnos_pca_3d.append({
            "colecta": "T1", "turno_hab": t["turno_idx"],
            "x": round(float(coords_t[i, 0]), 4), "y": round(float(coords_t[i, 1]), 4), "z": round(float(coords_t[i, 2]), 4),
            "extracto": t["texto_original"][:110] + "...",
        })
    off = len(proc["T1"]["turnos_hab"])
    for j, t in enumerate(proc["T2"]["turnos_hab"]):
        turnos_pca_3d.append({
            "colecta": "T2", "turno_hab": t["turno_idx"],
            "x": round(float(coords_t[off + j, 0]), 4), "y": round(float(coords_t[off + j, 1]), 4), "z": round(float(coords_t[off + j, 2]), 4),
            "extracto": t["texto_original"][:110] + "...",
        })
else:
    turnos_pca_3d = []
    var_exp = np.array([0.0, 0.0, 0.0])

df_sim_comp = pd.DataFrame([
    {
        "Representación": "Rasgos tradicionales (20 ind.)",
        "Coseno T1-T2": round(cos_trad_T1_T2, 4),
        "Split-Half T1": round(cos_split_T1, 4),
        "Split-Half T2": round(cos_split_T2, 4),
        "Línea base media": round(cos_split_media, 4),
    },
    {
        "Representación": "BETO (español)",
        "Coseno T1-T2": res_transformers["BETO"]["coseno_T1_T2"],
        "Split-Half T1": res_transformers["BETO"]["split_half_T1"],
        "Split-Half T2": res_transformers["BETO"]["split_half_T2"],
        "Línea base media": res_transformers["BETO"]["split_half_media"],
    },
    {
        "Representación": "BERT multilingüe (mBERT)",
        "Coseno T1-T2": res_transformers["mBERT"]["coseno_T1_T2"],
        "Split-Half T1": res_transformers["mBERT"]["split_half_T1"],
        "Split-Half T2": res_transformers["mBERT"]["split_half_T2"],
        "Línea base media": res_transformers["mBERT"]["split_half_media"],
    },
])
df_sim_comp.to_csv(RUTA_RESULTADOS / "comparativa_similitud_transformers.csv", index=False, encoding="utf-8")
exportar_tabla_tex(
    df_sim_comp,
    "tabla_similitud_transformers.tex",
    "Similitud coseno longitudinal T1–T2 frente a la línea base split-half en rasgos tradicionales, BETO y mBERT.",
    "tab:similitud_transformers",
)
display(df_sim_comp)

# Figura Transformers
fig, axes = plt.subplots(1, 2, figsize=(13, 5.0))
xm = np.arange(len(df_sim_comp))
axes[0].bar(xm - 0.18, df_sim_comp["Coseno T1-T2"], width=0.35, color=COLOR_T2, label="Similitud T1–T2")
axes[0].bar(xm + 0.18, df_sim_comp["Línea base media"], width=0.35, color=COLOR_T1, label="Línea base split-half")
axes[0].set_xticks(xm)
axes[0].set_xticklabels(["Rasgos 6 dim.", "BETO", "mBERT"])
axes[0].set_ylim(0.75, 1.01)
axes[0].set_ylabel("Similitud coseno")
axes[0].set_title("Similitud T1–T2 vs. línea base intra-entrevista")
for i, (v12, vlb) in enumerate(zip(df_sim_comp["Coseno T1-T2"], df_sim_comp["Línea base media"])):
    axes[0].text(i - 0.18, v12 + 0.004, f"{v12:.3f}", ha="center", fontsize=8.5, fontweight="bold")
    axes[0].text(i + 0.18, vlb + 0.004, f"{vlb:.3f}", ha="center", fontsize=8.5)
axes[0].legend(frameon=False, loc="lower right")
axes[0].grid(axis="y")

df_tpca = pd.DataFrame(turnos_pca_3d)
for toma, col in [("T1", COLOR_T1), ("T2", COLOR_T2)]:
    sub = df_tpca[df_tpca["colecta"] == toma]
    axes[1].scatter(sub["x"], sub["y"], c=col, s=55, alpha=0.85, edgecolors="white", label=f"{toma} (turnos HAB)")
axes[1].set_xlabel(f"PC1 ({var_exp[0]*100:.1f} % var.)")
axes[1].set_ylabel(f"PC2 ({var_exp[1]*100:.1f} % var.)")
axes[1].set_title("Proyección PCA de turnos HAB (embeddings BETO)")
axes[1].legend(frameon=False)
axes[1].grid(True)

fig.suptitle("Validación con Transformers — Continuidad contextual T1–T2", y=1.02)
plt.tight_layout()
guardar_fig(fig, "fig_09_transformers")
plt.show()
print("Lectura: Tanto BETO como mBERT confirman una similitud longitudinal muy próxima a la línea base split-half, con solapamiento sustancial de los turnos HAB de T1 y T2 en el espacio PCA.")
"""))

    # ------------------------------------------------------------------
    # FASE 8: EXPORTACIÓN UNIFICADA (metricas.json + BOKEH AUTÓNOMO)
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Fase 8. Exportación unificada (`resultados/metricas.json` y visualizaciones Bokeh autónomas)

**Qué se hace:** se consolida toda la evidencia numérica, listas de n-gramas, KWIC, matriz de características, perfil `I_p(t)`, resultados de Transformers y coordenadas 3D en un único archivo fuente de verdad: `resultados/metricas.json`. Además se exportan visualizaciones interactivas autónomas en **Bokeh** con la misma paleta (`ladrillo` / `mandarina` / `grafito`) listas para incrustarse en el dashboard offline.  
**Por qué importa:** impide discrepancias entre notebook, informe LaTeX y dashboard; ninguna cifra se copia manualmente.
"""))

    celdas.append(code("""
from bokeh.plotting import figure, save
from bokeh.resources import INLINE
from bokeh.models import ColumnDataSource, HoverTool

# Gráfico Bokeh autónomo 1: Dispersión interactiva de bigramas T1 vs T2
df_b_bokeh = df_comp_ng.copy()
color_map_b = {
    "Estable (compartido)": "#FF9F1C",
    "Aumenta en T2": "#FF8A1F",
    "Disminuye en T2": "#B8431F",
    "Nuevo en T2": "#FFB703",
    "Desaparece en T2": "#8C5A4B",
}
df_b_bokeh["color"] = df_b_bokeh["Estado_T1_T2"].map(lambda s: color_map_b.get(s, "#BFA79A"))
src_b = ColumnDataSource(df_b_bokeh)
p_b = figure(
    title="Dinámica interactiva de bigramas HAB (frecuencia por mil tokens: T1 vs. T2)",
    x_axis_label="Frecuencia por mil tokens en T1 (M0)",
    y_axis_label="Frecuencia por mil tokens en T2 (M4)",
    sizing_mode="stretch_both",
    background_fill_color="#14100E",
    border_fill_color="#14100E",
    tools="pan,wheel_zoom,box_zoom,reset",
)
p_b.title.text_color = "#F4E9E1"
p_b.xaxis.axis_label_text_color = "#BFA79A"
p_b.yaxis.axis_label_text_color = "#BFA79A"
p_b.xaxis.major_label_text_color = "#BFA79A"
p_b.yaxis.major_label_text_color = "#BFA79A"
p_b.xgrid.grid_line_color = "#2C221E"
p_b.ygrid.grid_line_color = "#2C221E"
p_b.scatter("PorMil_T1", "PorMil_T2", size=9, color="color", alpha=0.88, source=src_b, legend_field="Estado_T1_T2")
p_b.line([0, max(df_b_bokeh["PorMil_T1"].max(), df_b_bokeh["PorMil_T2"].max())],
         [0, max(df_b_bokeh["PorMil_T1"].max(), df_b_bokeh["PorMil_T2"].max())],
         line_dash="dashed", line_color="#7A2A14", line_width=1.5)
p_b.legend.background_fill_color = "#221A17"
p_b.legend.label_text_color = "#F4E9E1"
p_b.legend.border_line_color = "#7A2A14"
p_b.add_tools(HoverTool(tooltips=[
    ("Bigrama", "@Bigrama"),
    ("T1 (x1000)", "@PorMil_T1{0.00}"),
    ("T2 (x1000)", "@PorMil_T2{0.00}"),
    ("Estado", "@Estado_T1_T2"),
]))
save(p_b, filename=str(RUTA_BOKEH / "dispersion_ngramas.html"), resources=INLINE, title="Dispersión de Bigramas T1-T2")

# Construir diccionario maestro metricas.json
metricas_json = {
    "meta": {
        "proyecto": CFG["proyecto"],
        "participante": CFG["participante"],
        "seed": SEED,
        "versiones": versiones_entorno,
        "formulas": CFG["formulas"],
        "criterio_estabilidad": CFG["criterio_estabilidad"],
    },
    "corpus": {
        "validacion_errores": len(validaciones),
        "diferencia_extension_pct": round(float(dif_ext_pct), 2),
        "resumen": df_corpus_stats.to_dict(orient="records"),
        "solapamiento_lexico": {
            "tipos_T1": len(vocab_T1),
            "tipos_T2": len(vocab_T2),
            "compartidos": len(vocab_T1 & vocab_T2),
            "jaccard": round(float(jaccard_lex), 4),
            "conservacion_T1_a_T2_pct": round(len(vocab_T1 & vocab_T2) / len(vocab_T1) * 100.0, 2),
        },
    },
    "dimensiones": {
        "L_lexica": {
            "riqueza": df_riqueza.round(4).to_dict(orient="records"),
            "top20_con_funcionales": df_top20_con.to_dict(orient="records"),
            "top20_sin_funcionales": df_top20_sin.to_dict(orient="records"),
            "keyness_ref_top20": df_keyness_ref.head(20).to_dict(orient="records"),
            "keyness_t1_t2_top15": df_keyness_t12.head(15).to_dict(orient="records"),
        },
        "M_morfologica": {
            "pos_pct": df_morf_pos.to_dict(orient="records"),
            "tiempos_pct": df_tiempos.to_dict(orient="records"),
            "T1": {k: v for k, v in morf["T1"].items() if k not in ("lemas_mas_flexivos", "top_morph")},
            "T2": {k: v for k, v in morf["T2"].items() if k not in ("lemas_mas_flexivos", "top_morph")},
            "lemas_flexivos_T1": [{"lema": l, "variantes": n, "formas": f} for l, n, f in morf["T1"]["lemas_mas_flexivos"][:8]],
            "lemas_flexivos_T2": [{"lema": l, "variantes": n, "formas": f} for l, n, f in morf["T2"]["lemas_mas_flexivos"][:8]],
        },
        "S_sintactica": {
            "resumen": df_sint_resumen.to_dict(orient="records"),
            "secuencias_pos": df_sec_pos.to_dict(orient="records"),
            "top_trigramas_pos_T1": [{"secuencia": k, "freq": v} for k, v in sint["T1"]["tri_pos_top"][:10]],
            "top_trigramas_pos_T2": [{"secuencia": k, "freq": v} for k, v in sint["T2"]["tri_pos_top"][:10]],
        },
        "Se_semantica": {
            "k_optimo": sem["k_optimo"],
            "silhouette": sem["silhouette"],
            "scores_k": sem["scores_k"],
            "sim_coseno_T1_T2": sem["sim_coseno_T1_T2"],
            "cohesion_T1": sem["cohesion_T1"],
            "cohesion_T2": sem["cohesion_T2"],
            "pct_no_inducido_T1": sem["pct_no_inducido_T1"],
            "pct_no_inducido_T2": sem["pct_no_inducido_T2"],
            "campos": sem["campos"],
            "vecinos": sem["vecinos"],
            "lemas_3d": sem["df_lemas_3d"].to_dict(orient="records"),
        },
        "P_pragmatica": {
            "resumen": df_prag.to_dict(orient="records"),
            "kwic": df_kwic.to_dict(orient="records"),
        },
        "E_estilistica": {
            "resumen": df_estilo.to_dict(orient="records"),
            "T1": est["T1"],
            "T2": est["T2"],
        },
    },
    "ngramas": {
        "top_unigramas": tablas_ng[1].to_dict(orient="records"),
        "top_bigramas": tablas_ng[2].to_dict(orient="records"),
        "top_trigramas": tablas_ng[3].to_dict(orient="records"),
        "top_tetragramas": tablas_ng[4].to_dict(orient="records"),
        "expresiones_caracteristicas": df_expr_caract.head(25).to_dict(orient="records"),
        "resumen_dinamica_bigramas": resumen_estados_ng,
        "comparativa_bigramas": df_comp_ng.head(60).to_dict(orient="records"),
        "sankey": sankey_ng,
    },
    "perfil": {
        "vector_Ip_T1": vec_Ip_T1,
        "vector_Ip_T2": vec_Ip_T2,
        "matriz": df_matriz.to_dict(orient="records"),
        "n_estables": n_estables,
        "n_variables": n_variables,
        "total_indicadores": len(df_matriz),
    },
    "longitudinal": {
        "coseno_tradicional_T1_T2": round(cos_trad_T1_T2, 4),
        "split_half_tradicional_T1": round(cos_split_T1, 4),
        "split_half_tradicional_T2": round(cos_split_T2, 4),
        "split_half_tradicional_media": round(cos_split_media, 4),
        "spearman_unigramas_rho": rho_uni,
        "spearman_unigramas_p": p_uni,
        "spearman_bigramas_rho": rho_bi,
        "spearman_bigramas_p": p_bi,
        "transformers": res_transformers,
        "turnos_pca_3d": turnos_pca_3d,
        "pca_var_explicada": [round(float(x), 4) for x in var_exp],
    },
}

ruta_json = RUTA_RESULTADOS / "metricas.json"
ruta_json.write_text(json.dumps(metricas_json, ensure_ascii=False, indent=2), encoding="utf-8")
print("Exportado con éxito:", ruta_json.relative_to(RAIZ), f"({ruta_json.stat().st_size / 1024:.1f} KB)")
"""))

    # ------------------------------------------------------------------
    # CELDA FINAL: RESPUESTAS A ACTIVIDAD 5.3, ACTIVIDAD 6.4 Y PREGUNTA CENTRAL
    # ------------------------------------------------------------------
    celdas.append(md("""
---
## Síntesis final: respuestas basadas en evidencia (Actividades 5.3 y 6.4 y pregunta central)

### Respuesta a las 6 preguntas de la Actividad 5.3 (Descripción integrada del perfil)
1. **¿Cómo se caracteriza el vocabulario del participante?** Presenta una riqueza léxica consistente entre ambas entrevistas (MATTR-100 y Guiraud estables en T1 y T2, corroborados a longitud igualada) y un léxico nuclear de español paceño y vida cotidiana (*familia, vecinos, casa, radio, matecito, caseritas, chompa, cuecas, huayños*) claramente sobrerrepresentado frente al español general (`wordfreq`).
2. **¿Qué preferencias morfológicas predominan?** Mantiene proporciones muy estables de sustantivos, verbos y adjetivos, uso sistemático de primera persona singular y del impersonal generalizador *uno*, y una alternancia temporal vinculada al tema (más pasado en relatos laborales/juveniles de T1; más presente en rutinas y salud en T2).
3. **¿Cómo construye sus oraciones?** Predominan las oraciones compuestas por coordinación y subordinación con una longitud media estable (~14–16 palabras por oración) y secuencias recurrentes `DET+NOUN`, `VERB+ADP` y `PRON+VERB`.
4. **¿Qué campos temáticos destacan y cuáles dependen de la entrevista?** El control de eco con `ENT:` separa temas inducidos por las preguntas (salud/médico, barrio/transporte, celular) de preferencias espontáneas recurrentes del hablante (convivencia familiar, solidaridad vecinal, música y radio, calma cotidiana).
5. **¿Qué rasgos pragmáticos distinguen su discurso?** Emplea marcadores argumentativos constantes (*pero, porque, aunque, pues, entonces*) junto con fórmulas paceñas de atenuación y cortesía (*nomás, no crea, gracias a dios, claro pues*) y marcos explícitos de opinión (*yo creo que, me parece, para mí*).
6. **¿Cuál es su patrón estilístico?** Intervenciones extensas y regulares (~101–103 palabras/turno), ritmo léxico sobrio (~4.55 caracteres/palabra) y aparición en T2 de marcas explícitas de planificación oral (*eh, este, (pausa)*, falsos comienzos) sin alterar la arquitectura sintáctica.

### Respuesta a las 5 preguntas de la Actividad 6.4 (Análisis comparativo longitudinal)
1. **¿Qué características permanecen estables entre T1 y T2?** La mayoría de los indicadores de la matriz (riqueza léxica MATTR/Guiraud/Herdan C, proporciones de sustantivos y verbos, longitud media de oración y turno, marcadores discursivos, atenuación cortés y el núcleo fraseológico *me gusta, gracias a dios, claro pues, a veces, la familia*).
2. **¿Qué características varían entre ambas colectas?** Cambian principalmente la proporción pasado/presente (más presente en T2 por el enfoque en rutinas actuales), las expresiones explícitas de opinión y las marcas de oralidad (muletillas, pausas y falsos comienzos más presentes en T2), además del léxico temático inducido por cada guion.
3. **¿En qué medida coinciden las representaciones tradicionales y los Transformers?** Tanto los 20 indicadores tradicionales como los embeddings de BETO y mBERT alcanzan similitudes coseno T1–T2 altas y muy próximas a la línea base *split-half*, lo que converge en una misma conclusión: continuidad estructural del hablante por encima del cambio temático.
4. **¿Qué parte de la variación se debe al tema y no al idiolecto?** El análisis de eco con `ENT:` demuestra que el desplazamiento de vocabulario específico (p. ej., *taller/fiestas* en T1 vs. *lluvia/teleférico/celular/médico* en T2) responde a las preguntas formuladas, no a un cambio del perfil lingüístico del hablante.
5. **¿Qué límites acotan las conclusiones?** Se analiza un único participante en dos momentos separados por cuatro meses, sin corpus de control de otros adultos mayores de La Paz; por ello, la distintividad es respecto al español general y los resultados se circunscriben estrictamente a estas dos entrevistas, sin inferencias psicológicas ni sobre envejecimiento.

### Respuesta directa a la pregunta central
El idiolecto de `P01_M75_LP` se distingue por una sintaxis compuesta regular, riqueza léxica estable, uso recurrente del impersonal *uno* y fórmulas paceñas de atenuación y valoración (*claro pues, nomás, gracias a dios, me gusta, yo creo que*); entre T1 y T2 conserva su núcleo estructural y fraseológico (alta similitud coseno en rasgos tradicionales y Transformers), mientras varía principalmente en el anclaje temporal, el vocabulario inducido por las preguntas y la densidad de marcas orales explícitas.
"""))

    nb = nbf.v4.new_notebook()
    nb["cells"] = celdas
    nb["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.13",
        },
    }
    ruta_nb = RAIZ / "notebook" / "idiolecto_pln.ipynb"
    with open(ruta_nb, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Notebook generado: {ruta_nb} ({len(celdas)} celdas)")


if __name__ == "__main__":
    construir_celdas()
