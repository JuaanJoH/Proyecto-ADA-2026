"""
CLI de Validación Experimental, Generación Sintética y Gráficas (Fase 4).

Uso estándar (batería completa + gráficas en docs/figuras/ + JSON en data/resultados/):
    python experimentos.py

Modo rápido de humo / CI:
    python experimentos.py --rapido

Exportando además un lote de instancias sintéticas JSON en data/casos_sinteticos/:
    python experimentos.py --exportar-sinteticos data/casos_sinteticos
"""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from src.utils.analisis_experimental import ejecutar_bateria_completa
from src.utils.generador_sintetico import exportar_lote_casos_sinteticos
from src.utils.graficador_experimental import generar_todas_las_graficas
from src.utils.io_handler import guardar_resultado
from src.utils.timer import medir_tiempo


def _formatear_resumen_markdown(datos: Dict[str, Any], rutas_figuras: list[Path]) -> str:
    exp1 = datos["experimento_1_dp_mochila"]
    exp2 = datos["experimento_2_auditoria_voraz"]
    exp3 = datos["experimento_3_cpm_dag"]
    exp4 = datos["experimento_4_dag_y_conjunta"]
    exp5 = datos["experimento_5_verificacion_Hr"]

    lineas = [
        "# Resumen Cuantitativo de Validación Experimental — Entrega Final",
        "",
        f"- **Fecha UTC:** `{datos['timestamp_utc']}`",
        f"- **Semilla maestra (`seed`):** `{datos['parametros_globales']['seed_maestra']}`",
        f"- **Repeticiones por punto:** `{datos['parametros_globales']['repeticiones_base']}`",
        "",
        "## 1. Bondad de Ajuste Teórico ($T_{\\text{observado}} \\approx c \\cdot T_{\\text{teórico}}$)",
        "",
        "| Experimento / Algoritmo | Complejidad Teórica | $R^2$ del Ajuste | Constante $c$ (s/op) |",
        "| :--- | :--- | :---: | :---: |",
        f"| DP Mochila 0/1 vs. $n$ ($B$ fijo) | $\\Theta(n \\cdot B)$ | **{exp1['serie_vs_n']['ajuste_teorico']['r2']:.4f}** | `{exp1['serie_vs_n']['ajuste_teorico']['constante_c']:.3e}` |",
        f"| DP Mochila 0/1 vs. $B = 2^k$ ($n$ fijo) | $\\Theta(n \\cdot 2^k)$ | **{exp1['serie_pseudo_polinomial_B']['ajuste_teorico']['r2']:.4f}** | `{exp1['serie_pseudo_polinomial_B']['ajuste_teorico']['constante_c']:.3e}` |",
        f"| Auditoría Voraz Estándar (peor caso vs. $r$) | $\\mathcal{{O}}(n_{{aud}} \\cdot r^2)$ | **{exp2['serie_peor_caso_vs_r']['ajuste_voraz_estandar']['r2']:.4f}** | `{(exp2['serie_peor_caso_vs_r']['ajuste_voraz_estandar']['coef_nr2'] or exp2['serie_peor_caso_vs_r']['ajuste_voraz_estandar']['coef_nr']):.3e}` |",
        f"| Pieza 1 — Auditoría Ponderada Chvátal (vs. $r$) | $\\mathcal{{O}}(n_{{aud}} \\cdot r^2)$ | **{exp2['serie_peor_caso_vs_r']['ajuste_voraz_ponderado']['r2']:.4f}** | `{(exp2['serie_peor_caso_vs_r']['ajuste_voraz_ponderado']['coef_nr2'] or exp2['serie_peor_caso_vs_r']['ajuste_voraz_ponderado']['coef_nr']):.3e}` |",
        f"| Auditoría por Importancia (vs. $r$) | $\\mathcal{{O}}(n_{{aud}} \\cdot r^2)$ | **{exp2['serie_peor_caso_vs_r']['ajuste_voraz_importancia']['r2']:.4f}** | `{(exp2['serie_peor_caso_vs_r']['ajuste_voraz_importancia']['coef_nr2'] or exp2['serie_peor_caso_vs_r']['ajuste_voraz_importancia']['coef_nr']):.3e}` |",
        f"| Pieza 3a — Ruta Crítica CPM en DAG vs. $(n + m)$ | $\\Theta(n + m)$ | **{exp3['ajuste_teorico']['r2']:.4f}** | `{exp3['ajuste_teorico']['constante_c']:.3e}` |",
        f"| Pieza 3b — Heurística Voraz en DAG | $\\mathcal{{O}}(n \\log n + n + m)$ | **{exp4['aceleracion_dag_voraz']['ajuste_teorico']['r2']:.4f}** | `{exp4['aceleracion_dag_voraz']['ajuste_teorico']['constante_c']:.3e}` |",
        f"| Pieza 2 — Presupuesto Único (Cobertura Mín. + DP) | $\\mathcal{{O}}(T_{{aud}} + n B)$ | **{exp4['optimizacion_conjunta_exacta']['ajuste_teorico']['r2']:.4f}** | `{exp4['optimizacion_conjunta_exacta']['ajuste_teorico']['coef_nr2']:.3e}` |",
        f"| Optimización Conjunta Heurística | $\\mathcal{{O}}(n_{{aud}} r^2 + n B_{{conj}})$ | **{exp4['optimizacion_conjunta_heuristica']['ajuste_teorico']['r2']:.4f}** | `{exp4['optimizacion_conjunta_heuristica']['ajuste_teorico']['constante_c']:.3e}` |",
        "",
        "## 2. Verificación Empírica de Cotas Armónicas frente al Óptimo Exacto ($OPT$)",
        "",
        f"- **Total de instancias verificadas contra Branch & Bound exacto:** `{exp5['total_instancias_verificadas']}`",
        f"- **Violaciones a $|Voraz| \\le H_r \\cdot OPT_{{card}}$:** `{exp5['violaciones_cota_cardinal']}`",
        f"- **Violaciones a $Costo(Chvátal) \\le H(d) \\cdot OPT_{{costo}}$:** `{exp5['violaciones_cota_Hd']}`",
        f"- **Violaciones a $Costo(Chvátal) \\le H_r \\cdot OPT_{{costo}}$:** `{exp5['violaciones_cota_chvatal']}`",
        f"- **Violaciones a $Costo(Voraz_{{imp}}) \\le (1 + \\ln(P/p_{{\\min}})) \\cdot OPT_{{costo}}$:** `{exp5['violaciones_cota_importancia']}`",
        "",
        "| $r$ | $H_r$ | $1 + \\ln(P/p_{\\min})$ media | Media $|Voraz|/OPT$ | Máx. Aleat. Chvátal | Extremo Canónico Chvátal | Máx. Aleat. Importancia |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for fila in exp5["resumen_por_r"]:
        lineas.append(
            f"| {fila['r']} | {fila['cota_Hr']:.4f} | {fila['cota_importancia_media']:.4f} | "
            f"{fila['ratio_card_medio']:.4f} | {fila['ratio_chvatal_max_aleatorio']:.4f} | "
            f"**{fila['ratio_chvatal_extremo_canonico']:.4f}** | {fila['ratio_importancia_max_aleatorio']:.4f} |"
        )

    lineas.extend(["", "## 3. Figuras Generadas", ""])
    for rf in rutas_figuras:
        lineas.append(f"- `{rf.as_posix()}`")
    lineas.append("")
    return "\n".join(lineas)


def main() -> None:
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        description="Batería reproducible de validación experimental y gráficas (Entrega Final del Proyecto)."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
        help="Semilla maestra reproducible (default: 2026).",
    )
    parser.add_argument(
        "--repeticiones",
        type=int,
        default=None,
        help="Número de repeticiones cronometradas por punto (default: 5 normal, 2 rápido).",
    )
    parser.add_argument(
        "--output-json",
        type=str,
        default="data/resultados/experimentos_entrega_final.json",
        help="Ruta del archivo JSON consolidado de métricas experimentales.",
    )
    parser.add_argument(
        "--output-md",
        type=str,
        default="data/resultados/resumen_experimentos.md",
        help="Ruta del resumen tabular en Markdown listo para el informe.",
    )
    parser.add_argument(
        "--figuras-dir",
        type=str,
        default="docs/figuras",
        help="Directorio donde se exportan las figuras PNG (default: docs/figuras).",
    )
    parser.add_argument(
        "--exportar-sinteticos",
        type=str,
        default="data/casos_sinteticos",
        help="Directorio para exportar un lote de >=5 instancias sintéticas JSON (vacío para omitir).",
    )
    parser.add_argument(
        "--rapido",
        action="store_true",
        help="Ejecuta escalas reducidas rápidas (>=5 tamaños de n) para pruebas de humo.",
    )

    args = parser.parse_args()

    print(f"\n{'='*78}")
    print(" INICIANDO VALIDACIÓN EXPERIMENTAL REPRODUCIBLE — PROYECTO RUTA (GRUPO 3)")
    print(f"{'='*78}")
    print(f" • Semilla maestra: {args.seed} | Modo rápido: {'SÍ' if args.rapido else 'NO'}")

    if args.exportar_sinteticos:
        rutas_sint = exportar_lote_casos_sinteticos(
            directorio_destino=args.exportar_sinteticos,
            tamanos_n=(25, 50, 100, 200, 400),
            seed_base=args.seed,
        )
        print(f" • Exportadas {len(rutas_sint)} instancias sintéticas en: {args.exportar_sinteticos}")

    with medir_tiempo() as cron_total:
        resultados = ejecutar_bateria_completa(
            rapido=args.rapido,
            repeticiones=args.repeticiones,
            seed=args.seed,
        )
    resultados["timestamp_utc"] = datetime.now(timezone.utc).isoformat()
    resultados["duracion_total_bateria_segundos"] = round(cron_total["segundos"], 4)

    ruta_json = guardar_resultado(resultados, args.output_json)
    rutas_figs = generar_todas_las_graficas(resultados, args.figuras_dir)

    resumen_md = _formatear_resumen_markdown(resultados, rutas_figs)
    ruta_md = Path(args.output_md)
    ruta_md.parent.mkdir(parents=True, exist_ok=True)
    ruta_md.write_text(resumen_md, encoding="utf-8")

    exp5 = resultados["experimento_5_verificacion_Hr"]
    print("\n [RESUMEN DE AJUSTES TEÓRICOS R^2]")
    print(f"   - DP Mochila vs n (Theta(n*B)):              R^2 = {resultados['experimento_1_dp_mochila']['serie_vs_n']['ajuste_teorico']['r2']:.4f}")
    print(f"   - DP Mochila vs B=2^k (Pseudo-polinomial):   R^2 = {resultados['experimento_1_dp_mochila']['serie_pseudo_polinomial_B']['ajuste_teorico']['r2']:.4f}")
    print(f"   - Voraz Estándar peor caso (O(n*r^2)):       R^2 = {resultados['experimento_2_auditoria_voraz']['serie_peor_caso_vs_r']['ajuste_voraz_estandar']['r2']:.4f}")
    print(f"   - Pieza 1 — Ponderada Chvátal (O(n*r^2)):    R^2 = {resultados['experimento_2_auditoria_voraz']['serie_peor_caso_vs_r']['ajuste_voraz_ponderado']['r2']:.4f}")
    print(f"   - Pieza 3a — Ruta Crítica CPM (Theta(n+m)):  R^2 = {resultados['experimento_3_cpm_dag']['ajuste_teorico']['r2']:.4f}")
    print(f"   - Pieza 3b — Heurística Voraz en DAG:        R^2 = {resultados['experimento_4_dag_y_conjunta']['aceleracion_dag_voraz']['ajuste_teorico']['r2']:.4f}")
    print(f"   - Pieza 2 — Presupuesto Único (Exacto+DP):   R^2 = {resultados['experimento_4_dag_y_conjunta']['optimizacion_conjunta_exacta']['ajuste_teorico']['r2']:.4f}")
    print(f"   - Optimización Conjunta Heurística:          R^2 = {resultados['experimento_4_dag_y_conjunta']['optimizacion_conjunta_heuristica']['ajuste_teorico']['r2']:.4f}")

    print("\n [VERIFICACIÓN EMPÍRICA DE COTAS ARMÓNICAS H(d) Y H_r FRENTE A OPT]")
    print(f"   - Instancias contrastadas con Branch & Bound exacto: {exp5['total_instancias_verificadas']}")
    print(
        f"   - Violaciones observadas: cardinal={exp5['violaciones_cota_cardinal']}, "
        f"H(d)={exp5['violaciones_cota_Hd']}, Chvátal_Hr={exp5['violaciones_cota_chvatal']}, "
        f"importancia={exp5['violaciones_cota_importancia']}"
    )

    print(f"\n [ARTEFACTOS GENERADOS EN {cron_total['segundos']:.2f} s]")
    print(f"   - Datos JSON:   {ruta_json}")
    print(f"   - Resumen MD:   {ruta_md}")
    for rf in rutas_figs:
        print(f"   - Figura PNG:   {rf}")
    print(f"{'='*78}\n")


if __name__ == "__main__":
    main()
