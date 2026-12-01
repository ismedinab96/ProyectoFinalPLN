# Perfil idiolectal mediante técnicas de PLN (UMSA)

Proyecto individual de la asignatura **Procesamiento del Lenguaje Natural** (Carrera de Informática, Universidad Mayor de San Andrés, La Paz, Bolivia). Construye y compara longitudinalmente el perfil idiolectal del participante anonimizado `P01_M75_LP` a partir de dos entrevistas semiestructuradas (`M0 / T1` y `M4 / T2`).

## Entregables principales

1. **Notebook reproducible:** `notebook/idiolecto_pln.ipynb` (Fases 0 a 6 + Transformers BETO/mBERT + exportación unificada a `resultados/metricas.json`).
2. **Informe técnico académico en LaTeX (Overleaf):** `informe/main.tex` (compilado en `informe/main.pdf`, compilador **pdfLaTeX** + **biber**, y empaquetado listo para subir en `informe.zip`).
3. **Dashboard interactivo tipo slides (100 % offline):** `dashboard/index.html` (se abre directamente con doble clic sin servidor ni conexión a internet).

## Cómo reproducir todo en 5 pasos

1. **Instalar dependencias y modelo de español:**
   ```bash
   pip install -r requirements.txt
   python -m spacy download es_core_news_md
   ```
2. **Validar y normalizar/anonimizar el corpus (`M0/T1` y `M4/T2`):**
   ```bash
   python scripts/normalizar_corpus.py
   ```
3. **Ejecutar el cuaderno de punta a punta (genera `resultados/metricas.json`, CSV, XLSX, figuras PNG/PDF, tablas `.tex` y Bokeh):**
   ```bash
   jupyter nbconvert --to notebook --execute --inplace notebook/idiolecto_pln.ipynb
   ```
4. **Exportar datos y fragmento sincronizado al dashboard (y, si se dispone de audio local, recortarlo con `ffmpeg`):**
   ```bash
   python scripts/extraer_fragmento.py
   python scripts/exportar_dashboard.py
   ```
   *(Opcional con audio en `audio/`: `python scripts/extraer_fragmento.py --audio audio/P01_M75_LP_M0_audio.wav --inicio 210 --duracion 32` y alineación palabra por palabra con `python scripts/transcribir.py --audio audio/P01_M75_LP_M0_audio.wav`.)*
5. **Sincronizar el informe LaTeX, compilar el PDF y ejecutar la verificación QA:**
   ```bash
   python scripts/sincronizar_informe.py
   cd informe && latexmk -pdf -interaction=nonstopmode main.tex
   cd .. && python scripts/verificar_proyecto.py
   ```

## Atajos del dashboard (`dashboard/index.html`)

- `←` / `→` (o deslizar en táctil): navegar entre las 17 diapositivas.
- `O`: vista general en mosaico.
- `N`: notas del presentador con guion de defensa (12–15 min).
- `T`: temporizador regresivo (14 min).
- `M`: alternar modo oscuro (proyector) y modo claro (marfil/ladrillo).
- `F`: pantalla completa.
- `Espacio`: reproducir/pausar el fragmento sincronizado en la diapositiva 5.
