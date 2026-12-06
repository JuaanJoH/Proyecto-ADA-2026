"""
Generador de gráficas comparativas T_observado vs. T_teórico y verificación
empírica de la cota armónica H_r (empleando matplotlib en modo headless 'Agg').
"""

import math
from pathlib import Path
from typing import Any, Dict, List, Union

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def _configurar_estilo() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 160,
            "savefig.dpi": 200,
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "legend.fontsize": 8.5,
            "axes.grid": True,
            "grid.alpha": 0.3,
            "grid.linestyle": "--",
        }
    )


def generar_todas_las_graficas(
    datos_experimentos: Dict[str, Any],
    directorio_figuras: Union[str, Path],
) -> List[Path]:
    """
    Genera las 5 figuras analíticas de validación experimental en formato PNG
    dentro de 'directorio_figuras' y retorna la lista de rutas creadas.
    """
    _configurar_estilo()
    out_dir = Path(directorio_figuras)
    out_dir.mkdir(parents=True, exist_ok=True)
    rutas: List[Path] = []

    # -------------------------------------------------------------------------
    # FIGURA 1: DP Mochila 0/1 — Crecimiento vs. n y Naturaleza Pseudo-Polinomial
    # -------------------------------------------------------------------------
    exp1 = datos_experimentos["experimento_1_dp_mochila"]
    pts_n = exp1["serie_vs_n"]["puntos"]
    aj_n = exp1["serie_vs_n"]["ajuste_teorico"]
    pts_b = exp1["serie_pseudo_polinomial_B"]["puntos"]
    aj_b = exp1["serie_pseudo_polinomial_B"]["ajuste_teorico"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    xs_n = [p["n"] for p in pts_n]
    ys_n_ms = [p["mediana_ms"] for p in pts_n]
    err_n_ms = [p["std_ms"] for p in pts_n]
    pred_n_ms = [s * 1000.0 for s in aj_n["tiempos_predichos_segundos"]]
    b_fijo = pts_n[0]["B"]

    ax1.errorbar(
        xs_n,
        ys_n_ms,
        yerr=err_n_ms,
        fmt="o",
        color="#1d4ed8",
        capsize=4,
        label=f"$T_{{obs}}$ medido ($B={b_fijo}$ fijo)",
    )
    ax1.plot(
        xs_n,
        pred_n_ms,
        "--",
        color="#dc2626",
        linewidth=2.0,
        label=f"Ajuste teórico $c \\cdot (n \\cdot B)$ ($R^2 = {aj_n['r2']:.4f}$)",
    )
    ax1.set_title("Aceleración DP Mochila 0/1: $T(n, B)$ vs. $n$")
    ax1.set_xlabel("Número de etapas $n$")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend()

    bits_b = [p["bits_B"] for p in pts_b]
    ys_b_ms = [p["mediana_ms"] for p in pts_b]
    pred_b_ms = [s * 1000.0 for s in aj_b["tiempos_predichos_segundos"]]
    n_fijo_b = pts_b[0]["n"]

    ax2.plot(
        bits_b,
        ys_b_ms,
        "s-",
        color="#7c3aed",
        linewidth=1.8,
        label=f"$T_{{obs}}$ vs. longitud en bits ($n={n_fijo_b}$)",
    )
    ax2.plot(
        bits_b,
        pred_b_ms,
        ":",
        color="#ea580c",
        linewidth=2.0,
        label=f"Modelo exponencial $c \\cdot n \\cdot 2^{{k}}$ ($R^2 = {aj_b['r2']:.4f}$)",
    )
    for p in pts_b:
        ax2.annotate(
            f"B={p['B']}",
            (p["bits_B"], p["mediana_ms"]),
            textcoords="offset points",
            xytext=(0, 7),
            ha="center",
            fontsize=7.5,
        )
    ax2.set_title("Carácter Pseudo-Polinomial: Exponencial en $k = \\mathrm{bits}(B)$")
    ax2.set_xlabel("Tamaño en bits del presupuesto $k = \\lfloor \\log_2 B \\rfloor + 1$")
    ax2.set_ylabel("Tiempo de ejecución (ms)")
    ax2.legend()

    fig.tight_layout()
    ruta_f1 = out_dir / "fig1_dp_mochila_complejidad.png"
    fig.savefig(ruta_f1)
    plt.close(fig)
    rutas.append(ruta_f1)

    # -------------------------------------------------------------------------
    # FIGURA 2: Auditoría Voraz — Crecimiento en n_interacciones y en r (O(n*r^2))
    # -------------------------------------------------------------------------
    exp2 = datos_experimentos["experimento_2_auditoria_voraz"]
    pts_na = exp2["serie_vs_n_interacciones"]["puntos"]
    pts_r = exp2["serie_peor_caso_vs_r"]["puntos"]
    aj_rv = exp2["serie_peor_caso_vs_r"]["ajuste_voraz_estandar"]
    aj_rp = exp2["serie_peor_caso_vs_r"]["ajuste_voraz_ponderado"]
    aj_ri = exp2["serie_peor_caso_vs_r"]["ajuste_voraz_importancia"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    xs_na = [p["n_interacciones"] for p in pts_na]
    ax1.plot(
        xs_na,
        [p["voraz_estandar_mediana_ms"] for p in pts_na],
        "o-",
        color="#0284c7",
        label="Voraz Estándar (cardinal)",
    )
    ax1.plot(
        xs_na,
        [p["voraz_ponderado_mediana_ms"] for p in pts_na],
        "^-",
        color="#16a34a",
        label="Voraz Ponderado (Chvátal)",
    )
    ax1.plot(
        xs_na,
        [p["voraz_importancia_mediana_ms"] for p in pts_na],
        "s-",
        color="#d97706",
        label="Voraz por Importancia (Variante 1)",
    )
    ax1.set_title(f"Auditoría Voraz vs. $n_{{aud}}$ ($r={pts_na[0]['r']}$ fijo)")
    ax1.set_xlabel("Interacciones candidatas $n_{aud}$")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend()

    xs_r = [p["r"] for p in pts_r]
    n_fijo_r = pts_r[0]["n_interacciones"]
    ax2.plot(
        xs_r,
        [p["voraz_estandar_mediana_ms"] for p in pts_r],
        "o",
        color="#0284c7",
        label="Voraz Estándar observado",
    )
    ax2.plot(
        xs_r,
        [s * 1000.0 for s in aj_rv["tiempos_predichos_segundos"]],
        "--",
        color="#0369a1",
        label=f"Modelo $\\mathcal{{O}}(n_{{aud}} r^2)$ ($R^2={aj_rv['r2']:.4f}$)",
    )
    ax2.plot(
        xs_r,
        [p["voraz_ponderado_mediana_ms"] for p in pts_r],
        "^",
        color="#16a34a",
        label="Voraz Ponderado (Chvátal) obs.",
    )
    ax2.plot(
        xs_r,
        [s * 1000.0 for s in aj_rp["tiempos_predichos_segundos"]],
        "-.",
        color="#15803d",
        linewidth=1.9,
        label=f"Modelo Ponderado $\\mathcal{{O}}(n_{{aud}} r^2)$ ($R^2={aj_rp['r2']:.4f}$)",
    )
    ax2.plot(
        xs_r,
        [p["voraz_importancia_mediana_ms"] for p in pts_r],
        "s",
        color="#d97706",
        label="Voraz Importancia obs.",
    )
    ax2.plot(
        xs_r,
        [s * 1000.0 for s in aj_ri["tiempos_predichos_segundos"]],
        ":",
        color="#b45309",
        linewidth=2.0,
        label=f"Modelo Importancia $\\mathcal{{O}}(n_{{aud}} r^2)$ ($R^2={aj_ri['r2']:.4f}$)",
    )
    ax2.set_title(
        f"Peor Caso Voraz vs. $r$ ($n_{{aud}}={n_fijo_r}$ fijo): $\\mathcal{{O}}(n_{{aud}} \\cdot r^2)$"
    )
    ax2.set_xlabel("Categorías de riesgo en el universo $r = |U|$")
    ax2.set_ylabel("Tiempo de ejecución (ms)")
    ax2.legend()

    fig.tight_layout()
    ruta_f2 = out_dir / "fig2_auditoria_voraz_complejidad.png"
    fig.savefig(ruta_f2)
    plt.close(fig)
    rutas.append(ruta_f2)

    # -------------------------------------------------------------------------
    # FIGURA 3: Ruta Crítica CPM en DAG — Complejidad Lineal Theta(n + m)
    # -------------------------------------------------------------------------
    exp3 = datos_experimentos["experimento_3_cpm_dag"]
    pts_cpm = exp3["puntos"]
    aj_cpm = exp3["ajuste_teorico"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    xs_nm = [p["n_mas_m"] for p in pts_cpm]
    ys_cpm_ms = [p["mediana_ms"] for p in pts_cpm]
    err_cpm_ms = [p["std_ms"] for p in pts_cpm]
    pred_cpm_ms = [s * 1000.0 for s in aj_cpm["tiempos_predichos_segundos"]]

    ax1.errorbar(
        xs_nm,
        ys_cpm_ms,
        yerr=err_cpm_ms,
        fmt="o",
        color="#0f766e",
        capsize=4,
        label="$T_{obs}$ medido (Kahn + DP en DAG)",
    )
    ax1.plot(
        xs_nm,
        pred_cpm_ms,
        "--",
        color="#dc2626",
        linewidth=2.0,
        label=f"Ajuste lineal $c \\cdot (n + m)$ ($R^2 = {aj_cpm['r2']:.4f}$)",
    )
    ax1.set_title("Ruta Más Larga en DAG: $T(n, m)$ vs. $(n + m)$")
    ax1.set_xlabel("Tamaño total del grafo $n + m$")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend()

    ns_por_op = [p["tiempo_por_operacion_ns"] for p in pts_cpm]
    c_ns = aj_cpm["constante_c"] * 1e9
    ax2.plot(
        xs_nm,
        ns_por_op,
        "D-",
        color="#0f766e",
        label="Razón empírica $T_{obs} / (n + m)$",
    )
    ax2.axhline(
        c_ns,
        color="#dc2626",
        linestyle="--",
        linewidth=1.8,
        label=f"Constante asintótica $c \\approx {c_ns:.1f}$ ns/op",
    )
    ax2.set_ylim(0, max(ns_por_op) * 1.45)
    ax2.set_title("Convergencia Asintótica $T_{obs} / (n + m) \\to c$")
    ax2.set_xlabel("Tamaño total del grafo $n + m$")
    ax2.set_ylabel("Nanosegundos por unidad $(n + m)$")
    ax2.legend()

    fig.tight_layout()
    ruta_f3 = out_dir / "fig3_cpm_dag_complejidad.png"
    fig.savefig(ruta_f3)
    plt.close(fig)
    rutas.append(ruta_f3)

    # -------------------------------------------------------------------------
    # FIGURA 4: Aceleración en DAG (Variante 3) y Optimización Conjunta (Variante 2)
    # -------------------------------------------------------------------------
    exp4 = datos_experimentos["experimento_4_dag_y_conjunta"]
    pts_dag = exp4["aceleracion_dag_voraz"]["puntos"]
    aj_dag = exp4["aceleracion_dag_voraz"]["ajuste_teorico"]
    pts_conj = exp4["optimizacion_conjunta_exacta"]["puntos"]
    aj_conj = exp4["optimizacion_conjunta_exacta"]["ajuste_teorico"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    xs_dn = [p["n"] for p in pts_dag]
    ax1.errorbar(
        xs_dn,
        [p["mediana_ms"] for p in pts_dag],
        yerr=[p["std_ms"] for p in pts_dag],
        fmt="o",
        color="#4338ca",
        capsize=4,
        label="$T_{obs}$ Heurística Voraz en DAG ($m=3n$)",
    )
    ax1.plot(
        xs_dn,
        [s * 1000.0 for s in aj_dag["tiempos_predichos_segundos"]],
        "--",
        color="#dc2626",
        linewidth=2.0,
        label=f"Modelo $c \\cdot (n \\log_2 n + n + m)$ ($R^2 = {aj_dag['r2']:.4f}$)",
    )
    ax1.set_title("Pieza 3 — Heurística en DAG: $\\mathcal{O}(n \\log n + n + m)$")
    ax1.set_xlabel("Número de etapas del DAG $n$")
    ax1.set_ylabel("Tiempo de ejecución (ms)")
    ax1.legend()

    xs_cn = [p["n"] for p in pts_conj]
    ax2.errorbar(
        xs_cn,
        [p["mediana_ms"] for p in pts_conj],
        yerr=[p["std_ms"] for p in pts_conj],
        fmt="s",
        color="#be123c",
        capsize=4,
        label="$T_{obs}$ Cobertura Mínima + Mochila DP",
    )
    ax2.plot(
        xs_cn,
        [s * 1000.0 for s in aj_conj["tiempos_predichos_segundos"]],
        "--",
        color="#1e293b",
        linewidth=2.0,
        label=f"Ajuste $T_{{aud}} + c \\cdot (n \\cdot B)$ ($R^2 = {aj_conj['r2']:.4f}$)",
    )
    ax2.set_title("Pieza 2 — Presupuesto Único (Cobertura Mínima + DP)")
    ax2.set_xlabel("Número de etapas $n$ ($B=360, r=10$)")
    ax2.set_ylabel("Tiempo de ejecución (ms)")
    ax2.legend()

    fig.tight_layout()
    ruta_f4 = out_dir / "fig4_aceleracion_dag_y_conjunta.png"
    fig.savefig(ruta_f4)
    plt.close(fig)
    rutas.append(ruta_f4)

    # -------------------------------------------------------------------------
    # FIGURA 5: Verificación Empírica de la Cota Armónica H_r y Variante 1
    # -------------------------------------------------------------------------
    exp5 = datos_experimentos["experimento_5_verificacion_Hr"]
    res_r = exp5["resumen_por_r"]
    ext_card = exp5["instancias_extremas_cardinales"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9))

    rs = [fila["r"] for fila in res_r]
    hrs = [fila["cota_Hr"] for fila in res_r]
    max_r_card = max(rs + ([e["r"] for e in ext_card] if ext_card else []))
    rs_card_curva = sorted(
        set(range(min(rs), max_r_card + 1, 2))
        | set(rs)
        | ({e["r"] for e in ext_card} if ext_card else set())
    )
    hrs_card = [sum(1.0 / i for i in range(1, r_v + 1)) for r_v in rs_card_curva]
    ln_rs_card = [math.log(r_v) + 1.0 for r_v in rs_card_curva]

    ax1.plot(
        rs_card_curva, ln_rs_card, ":", color="#64748b", linewidth=1.8, label="Cota analítica $\\ln(r) + 1$"
    )
    ax1.plot(
        rs_card_curva, hrs_card, "--", color="#dc2626", linewidth=2.2, label="Cota armónica exacta $H_r$"
    )
    ax1.plot(
        rs,
        [fila["ratio_card_max_aleatorio"] for fila in res_r],
        "^--",
        color="#2563eb",
        label="Máximo empírico aleatorio $|Voraz|/OPT$",
    )
    ax1.plot(
        rs,
        [fila["ratio_card_medio"] for fila in res_r],
        "o-",
        color="#0284c7",
        label="Media empírica aleatoria $|Voraz|/OPT$",
    )
    if ext_card:
        ax1.scatter(
            [e["r"] for e in ext_card],
            [e["ratio_observado"] for e in ext_card],
            marker="*",
            s=115,
            color="#7c2d12",
            zorder=5,
            label="Instancias extremas canónicas ($OPT=2$)",
        )
    ax1.axhline(1.0, color="#94a3b8", linewidth=1.0)
    ax1.set_title("Verificación Empírica de $H_r$: Cobertura Cardinal")
    ax1.set_xlabel("Categorías de riesgo $r = |U|$")
    ax1.set_ylabel("Razón de aproximación $|SOL| / OPT_{card}$")
    ax1.legend(loc="upper left")

    ax2.plot(
        rs,
        [fila["cota_importancia_media"] for fila in res_r],
        "-.",
        color="#b45309",
        linewidth=2.0,
        label="Cota adaptada $1 + \\ln(P / p_{\\min})$ (Variante 1)",
    )
    ax2.plot(rs, hrs, "--", color="#dc2626", linewidth=2.2, label="Cota armónica $H_r$ (Chvátal)")
    ax2.plot(
        rs,
        [fila["ratio_chvatal_extremo_canonico"] for fila in res_r],
        "D-",
        color="#991b1b",
        linewidth=1.6,
        label="Peor caso canónico Chvátal ($\\approx H_r$)",
    )
    ax2.plot(
        rs,
        [fila["ratio_importancia_max_aleatorio"] for fila in res_r],
        "s--",
        color="#d97706",
        label="Máximo aleatorio Voraz Importancia / $OPT$",
    )
    ax2.plot(
        rs,
        [fila["ratio_chvatal_medio"] for fila in res_r],
        "o-",
        color="#16a34a",
        label="Media aleatoria Chvátal / $OPT$",
    )
    ax2.axhline(1.0, color="#94a3b8", linewidth=1.0)
    ax2.set_title("Verificación Empírica: Costo (Chvátal) e Importancia")
    ax2.set_xlabel("Categorías de riesgo $r = |U|$")
    ax2.set_ylabel("Razón de costo $Costo(SOL) / OPT_{costo}$")
    ax2.legend(loc="upper left")

    fig.tight_layout()
    ruta_f5 = out_dir / "fig5_verificacion_empirica_cota_Hr.png"
    fig.savefig(ruta_f5)
    plt.close(fig)
    rutas.append(ruta_f5)

    return rutas
