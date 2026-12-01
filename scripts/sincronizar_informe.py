"""
scripts/sincronizar_informe.py
Sincroniza los resultados del notebook hacia informe/ (figuras PDF/PNG, tablas .tex,
macros numéricas desde resultados/metricas.json, anexos anonimizados y extracto de código)
y empaqueta informe.zip listo para subir a Overleaf.
"""

from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def escapar_tex(s: str) -> str:
    rep = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    out = str(s)
    for k, v in rep.items():
        out = out.replace(k, v)
    return out


def generar_macros_tex(m: dict) -> str:
    c_t1 = m["corpus"]["resumen"][0]
    c_t2 = m["corpus"]["resumen"][1]
    sol = m["corpus"]["solapamiento_lexico"]
    riq = {r["Colecta"]: r for r in m["dimensiones"]["L_lexica"]["riqueza"]}
    r1 = m["dimensiones"]["L_lexica"]["riqueza"][0]
    r2 = m["dimensiones"]["L_lexica"]["riqueza"][1]
    r1_eq = m["dimensiones"]["L_lexica"]["riqueza"][2]
    r2_eq = m["dimensiones"]["L_lexica"]["riqueza"][3]
    m1 = m["dimensiones"]["M_morfologica"]["T1"]
    m2 = m["dimensiones"]["M_morfologica"]["T2"]
    s1 = m["dimensiones"]["S_sintactica"]["resumen"][0]
    s2 = m["dimensiones"]["S_sintactica"]["resumen"][1]
    se = m["dimensiones"]["Se_semantica"]
    p_map = {row["Categoría pragmática"]: row for row in m["dimensiones"]["P_pragmatica"]["resumen"]}
    e1 = m["dimensiones"]["E_estilistica"]["T1"]
    e2 = m["dimensiones"]["E_estilistica"]["T2"]
    ip1 = m["perfil"]["vector_Ip_T1"]
    ip2 = m["perfil"]["vector_Ip_T2"]
    lon = m["longitudinal"]
    beto = lon["transformers"]["BETO"]
    mbert = lon["transformers"]["mBERT"]
    din = m["ngramas"]["resumen_dinamica_bigramas"]

    macros = {
        "ValCodigoParticipante": escapar_tex(m["meta"]["participante"]["codigo"]),
        "ValSeed": str(m["meta"]["seed"]),
        "ValTurnosHabTOne": str(c_t1["Turnos HAB"]),
        "ValTurnosHabTTwo": str(c_t2["Turnos HAB"]),
        "ValOracionesTOne": str(c_t1["Oraciones HAB"]),
        "ValOracionesTTwo": str(c_t2["Oraciones HAB"]),
        "ValPalTOne": str(c_t1["Palabras HAB"]),
        "ValPalTTwo": str(c_t2["Palabras HAB"]),
        "ValTiposTOne": str(c_t1["Tipos léxicos HAB"]),
        "ValTiposTTwo": str(c_t2["Tipos léxicos HAB"]),
        "ValDifExtPct": f"{m['corpus']['diferencia_extension_pct']:.2f}",
        "ValTiposCompartidos": str(sol["compartidos"]),
        "ValJaccardLex": f"{sol['jaccard']:.3f}",
        "ValConservLexPct": f"{sol['conservacion_T1_a_T2_pct']:.1f}",
        "ValTtrTOne": f"{r1['ttr']:.3f}",
        "ValTtrTTwo": f"{r2['ttr']:.3f}",
        "ValMattrTOne": f"{r1['mattr_100']:.3f}",
        "ValMattrTTwo": f"{r2['mattr_100']:.3f}",
        "ValMattrEqTOne": f"{r1_eq['mattr_100']:.3f}",
        "ValMattrEqTTwo": f"{r2_eq['mattr_100']:.3f}",
        "ValGuiraudTOne": f"{r1['guiraud']:.2f}",
        "ValGuiraudTTwo": f"{r2['guiraud']:.2f}",
        "ValHerdanTOne": f"{r1['herdan_c']:.3f}",
        "ValHerdanTTwo": f"{r2['herdan_c']:.3f}",
        "ValPosNounTOne": f"{m1['pos_pct']['NOUN']:.2f}",
        "ValPosNounTTwo": f"{m2['pos_pct']['NOUN']:.2f}",
        "ValPosVerbTOne": f"{m1['pos_pct']['VERB_TOTAL']:.2f}",
        "ValPosVerbTTwo": f"{m2['pos_pct']['VERB_TOTAL']:.2f}",
        "ValPasadoPctTOne": f"{m1['tiempos_pct'].get('Pasado', 0):.1f}",
        "ValPasadoPctTTwo": f"{m2['tiempos_pct'].get('Pasado', 0):.1f}",
        "ValPresentePctTOne": f"{m1['tiempos_pct'].get('Presente', 0):.1f}",
        "ValPresentePctTTwo": f"{m2['tiempos_pct'].get('Presente', 0):.1f}",
        "ValRatioPasPresTOne": f"{m1['ratio_pasado_presente']:.2f}",
        "ValRatioPasPresTTwo": f"{m2['ratio_pasado_presente']:.2f}",
        "ValPronUnoTOne": f"{m1['impersonal_uno_x1000']:.2f}",
        "ValPronUnoTTwo": f"{m2['impersonal_uno_x1000']:.2f}",
        "ValPronUnoAbsTOne": str(m1["impersonal_uno_abs"]),
        "ValPronUnoAbsTTwo": str(m2["impersonal_uno_abs"]),
        "ValLongOrTOne": f"{s1['Long. media (pal)']:.2f}",
        "ValLongOrTTwo": f"{s2['Long. media (pal)']:.2f}",
        "ValCompPctTOne": f"{s1['Compuestas (%)']:.1f}",
        "ValCompPctTTwo": f"{s2['Compuestas (%)']:.1f}",
        "ValSubordTOne": f"{s1['Subord. (x1000)']:.2f}",
        "ValSubordTTwo": f"{s2['Subord. (x1000)']:.2f}",
        "ValCoordTOne": f"{s1['Coord. (x1000)']:.2f}",
        "ValCoordTTwo": f"{s2['Coord. (x1000)']:.2f}",
        "ValKOptimo": str(se["k_optimo"]),
        "ValSilhouette": f"{se['silhouette']:.3f}",
        "ValSimSem": f"{se['sim_coseno_T1_T2']:.3f}",
        "ValCohSemTOne": f"{se['cohesion_T1']:.3f}",
        "ValCohSemTTwo": f"{se['cohesion_T2']:.3f}",
        "ValNoIndTOne": f"{se['pct_no_inducido_T1']:.1f}",
        "ValNoIndTTwo": f"{se['pct_no_inducido_T2']:.1f}",
        "ValMarcDiscTOne": f"{p_map['Marcadores discursivos']['T1 (x1000)']:.2f}",
        "ValMarcDiscTTwo": f"{p_map['Marcadores discursivos']['T2 (x1000)']:.2f}",
        "ValOpinionTOne": f"{p_map['Expresiones de opinión']['T1 (x1000)']:.2f}",
        "ValOpinionTTwo": f"{p_map['Expresiones de opinión']['T2 (x1000)']:.2f}",
        "ValAtenTOne": f"{p_map['Atenuación y cortesía']['T1 (x1000)']:.2f}",
        "ValAtenTTwo": f"{p_map['Atenuación y cortesía']['T2 (x1000)']:.2f}",
        "ValLongPalTOne": f"{e1['long_media_palabra']:.2f}",
        "ValLongPalTTwo": f"{e2['long_media_palabra']:.2f}",
        "ValLongTurnoTOne": f"{e1['long_media_turno_hab']:.1f}",
        "ValLongTurnoTTwo": f"{e2['long_media_turno_hab']:.1f}",
        "ValMulTOne": f"{e1['muletillas_x1000']:.2f}",
        "ValMulTTwo": f"{e2['muletillas_x1000']:.2f}",
        "ValPausasTOne": f"{e1['pausas_x1000']:.2f}",
        "ValPausasTTwo": f"{e2['pausas_x1000']:.2f}",
        "ValFalsosComTOne": f"{e1['falsos_comienzos_x1000']:.2f}",
        "ValFalsosComTTwo": f"{e2['falsos_comienzos_x1000']:.2f}",
        "ValNExprCaract": str(len(m["ngramas"]["expresiones_caracteristicas"])),
        "ValBiEstables": str(din.get("Estable (compartido)", 0)),
        "ValBiNuevos": str(din.get("Nuevo en T2", 0)),
        "ValBiDesaparecen": str(din.get("Desaparece en T2", 0)),
        "ValIpLOne": f"{ip1['L']:.3f}", "ValIpLTwo": f"{ip2['L']:.3f}",
        "ValIpMOne": f"{ip1['M']:.3f}", "ValIpMTwo": f"{ip2['M']:.3f}",
        "ValIpSOne": f"{ip1['S']:.3f}", "ValIpSTwo": f"{ip2['S']:.3f}",
        "ValIpSeOne": f"{ip1['Se']:.3f}", "ValIpSeTwo": f"{ip2['Se']:.3f}",
        "ValIpPOne": f"{ip1['P']:.3f}", "ValIpPTwo": f"{ip2['P']:.3f}",
        "ValIpEOne": f"{ip1['E']:.3f}", "ValIpETwo": f"{ip2['E']:.3f}",
        "ValEstablesN": str(m["perfil"]["n_estables"]),
        "ValVariablesN": str(m["perfil"]["n_variables"]),
        "ValTotalInd": str(m["perfil"]["total_indicadores"]),
        "ValCosTrad": f"{lon['coseno_tradicional_T1_T2']:.3f}",
        "ValCosSplitTrad": f"{lon['split_half_tradicional_media']:.3f}",
        "ValCosBETO": f"{beto['coseno_T1_T2']:.3f}",
        "ValCosSplitBETO": f"{beto['split_half_media']:.3f}",
        "ValCosMBERT": f"{mbert['coseno_T1_T2']:.3f}",
        "ValCosSplitMBERT": f"{mbert['split_half_media']:.3f}",
        "ValSpearmanUni": f"{lon['spearman_unigramas_rho']:.3f}",
        "ValSpearmanBi": f"{lon['spearman_bigramas_rho']:.3f}",
        "ValPyVer": escapar_tex(m["meta"]["versiones"]["python"]),
        "ValSpacyVer": escapar_tex(m["meta"]["versiones"]["spacy"]),
        "ValNltkVer": escapar_tex(m["meta"]["versiones"]["nltk"]),
        "ValPandasVer": escapar_tex(m["meta"]["versiones"]["pandas"]),
    }

    lineas = ["% Archivo generado automáticamente desde resultados/metricas.json. No editar manualmente."]
    for k, v in macros.items():
        lineas.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    return "\n".join(lineas) + "\n"


def main() -> None:
    ruta_metricas = RAIZ / "resultados" / "metricas.json"
    if not ruta_metricas.exists():
        raise SystemExit("Falta resultados/metricas.json. Ejecute primero el notebook.")

    m = json.loads(ruta_metricas.read_text(encoding="utf-8"))
    dir_inf = RAIZ / "informe"
    (dir_inf / "figuras").mkdir(parents=True, exist_ok=True)
    (dir_inf / "tablas").mkdir(parents=True, exist_ok=True)
    (dir_inf / "anexos").mkdir(parents=True, exist_ok=True)

    # 1. Copiar figuras
    for f in (RAIZ / "resultados" / "figuras").glob("*"):
        if f.suffix.lower() in (".pdf", ".png"):
            shutil.copy2(f, dir_inf / "figuras" / f.name)

    # 2. Copiar tablas .tex generadas por el notebook (ajustando ancho automáticamente para evitar overfull hbox)
    for f in (RAIZ / "resultados" / "tablas").glob("*.tex"):
        txt = f.read_text(encoding="utf-8")
        if "\\resizebox" not in txt and "\\begin{tabular}" in txt and "\\end{tabular}" in txt:
            txt = txt.replace("\\begin{tabular}", "\\resizebox{\\linewidth}{!}{\\begin{tabular}", 1)
            txt = txt.replace("\\end{tabular}", "\\end{tabular}}", 1)
        (dir_inf / "tablas" / f.name).write_text(txt, encoding="utf-8")

    # 3. Generar macros numéricas
    (dir_inf / "tablas" / "valores_metricas.tex").write_text(generar_macros_tex(m), encoding="utf-8")

    # 4. Copiar anexos (transcripciones anonimizadas normalizadas y configuración)
    for t in ("T1", "T2"):
        src_txt = RAIZ / m["meta"]["participante"]["colectas"][t]["archivo_normalizado"]
        shutil.copy2(src_txt, dir_inf / "anexos" / src_txt.name)
    shutil.copy2(RAIZ / "configuracion.yaml", dir_inf / "anexos" / "configuracion.yaml")

    # 5. Generar informe.zip listo para Overleaf
    ruta_zip = RAIZ / "informe.zip"
    exclusiones = {".aux", ".bbl", ".bcf", ".blg", ".fdb_latexmk", ".fls", ".log", ".out", ".run.xml", ".toc", ".lof", ".lot", ".pdf"}
    with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for archivo in sorted(dir_inf.rglob("*")):
            if archivo.is_dir():
                continue
            # Conservar PDFs dentro de figuras/, excluir main.pdf y temporales en la raíz de informe/
            if archivo.parent == dir_inf and archivo.suffix.lower() in exclusiones:
                continue
            if archivo.suffix.lower() in {".aux", ".log", ".out", ".toc", ".lof", ".lot", ".bbl", ".blg", ".bcf", ".fls", ".fdb_latexmk", ".run.xml"}:
                continue
            zf.write(archivo, arcname=archivo.relative_to(dir_inf))

    print(f"Informe sincronizado y empaquetado en {ruta_zip} ({ruta_zip.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
