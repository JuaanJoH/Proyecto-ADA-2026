"""
Motor de validación experimental, ajuste de curvas teóricas y verificación empírica
de cotas de aproximación para todos los algoritmos del Proyecto Ruta.

Todas las mediciones emplean src.utils.timer.ejecutar_con_tiempo (time.perf_counter),
con ejecución previa de calentamiento (warm-up), recolección de basura controlada y
múltiples repeticiones independientes para estimar media, mediana, mínimo y
desviación estándar muestral.
"""

import gc
import math
import random
import statistics
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.algorithms.aceleracion_dag import acelerar_dag_voraz
from src.algorithms.aceleracion_dp import calcular_aceleracion_optima_dp
from src.algorithms.auditoria_exacta import seleccionar_cobertura_exacta
from src.algorithms.auditoria_importancia import (
    numero_armonico,
    seleccionar_cobertura_por_importancia,
)
from src.algorithms.auditoria_ponderada import seleccionar_cobertura_ponderada
from src.algorithms.auditoria_voraz import seleccionar_cobertura_voraz
from src.algorithms.optimizacion_conjunta import optimizar_flujo_y_auditoria_conjunta
from src.algorithms.ruta_critica_dag import calcular_ruta_critica
from src.models.grafo_flujo import GrafoFlujo
from src.utils.generador_sintetico import (
    generar_aristas_dag_sintetico,
    generar_auditoria_sintetica,
    generar_caso_sintetico,
    generar_etapas_sinteticas,
    generar_instancia_extrema_armonica,
    generar_instancia_extrema_cardinal,
)
from src.utils.timer import ejecutar_con_tiempo


def ajustar_constante_proporcionalidad(
    esfuerzo_teorico: Sequence[float],
    tiempos_observados: Sequence[float],
) -> Dict[str, Any]:
    """
    Ajusta por mínimos cuadrados sin intercepto el modelo T_hat(x) = c * f(x),
    donde f(x) es la función de complejidad teórica evaluada en cada punto:
        c* = (sum_i f_i * T_i) / (sum_i f_i^2)

    Calcula además el coeficiente de determinación R^2 y las razones T_i / f_i
    para verificar convergencia asintótica a una constante acotada.
    """
    if len(esfuerzo_teorico) != len(tiempos_observados) or not esfuerzo_teorico:
        raise ValueError("Las series teórica y observada deben tener igual longitud no vacía.")

    num = sum(f * t for f, t in zip(esfuerzo_teorico, tiempos_observados))
    den = sum(f * f for f in esfuerzo_teorico)
    c_est = (num / den) if den > 0 else 0.0

    predichos = [c_est * f for f in esfuerzo_teorico]
    media_t = sum(tiempos_observados) / len(tiempos_observados)
    ss_res = sum((t - p) ** 2 for t, p in zip(tiempos_observados, predichos))
    ss_tot = sum((t - media_t) ** 2 for t in tiempos_observados)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-18 else 1.0

    razones = [(t / f) if f > 0 else 0.0 for f, t in zip(esfuerzo_teorico, tiempos_observados)]
    return {
        "constante_c": c_est,
        "r2": round(r2, 6),
        "tiempos_predichos_segundos": predichos,
        "razones_t_sobre_f": razones,
    }


def ajustar_polinomio_dos_terminos(
    termino_1: Sequence[float],
    termino_2: Sequence[float],
    tiempos_observados: Sequence[float],
) -> Dict[str, Any]:
    """
    Ajusta por mínimos cuadrados no negativos T_hat = a * f_1(x) + b * f_2(x),
    útil para separar el costo lineal de gestión por iteración O(n * r) del término
    cuadrático de intersección de conjuntos O(n * r^2) en implementaciones con tablas hash.
    """
    s11 = sum(x * x for x in termino_1)
    s22 = sum(y * y for y in termino_2)
    s12 = sum(x * y for x, y in zip(termino_1, termino_2))
    sy1 = sum(x * t for x, t in zip(termino_1, tiempos_observados))
    sy2 = sum(y * t for y, t in zip(termino_2, tiempos_observados))
    det = s11 * s22 - s12 * s12

    if abs(det) > 1e-18:
        a = max(0.0, (sy1 * s22 - sy2 * s12) / det)
        b = max(0.0, (s11 * sy2 - s12 * sy1) / det)
    else:
        a = 0.0
        b = (sy2 / s22) if s22 > 0 else 0.0

    predichos = [a * x + b * y for x, y in zip(termino_1, termino_2)]
    media_t = sum(tiempos_observados) / len(tiempos_observados)
    ss_res = sum((t - p) ** 2 for t, p in zip(tiempos_observados, predichos))
    ss_tot = sum((t - media_t) ** 2 for t in tiempos_observados)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-18 else 1.0

    return {
        "coef_nr": a,
        "coef_nr2": b,
        "r2": round(r2, 6),
        "tiempos_predichos_segundos": predichos,
    }


def medir_funcion_repetida(
    func: Callable[..., Any],
    *args: Any,
    repeticiones: int = 5,
    calentamiento: bool = True,
    **kwargs: Any,
) -> Tuple[Any, Dict[str, float]]:
    """
    Ejecuta 'func(*args, **kwargs)' múltiples veces desactivando temporalmente el GC
    durante cada cronometraje para reducir picos espurios y retorna el último resultado
    junto con estadísticos en segundos y milisegundos.
    """
    if repeticiones < 1:
        raise ValueError("El número de repeticiones debe ser >= 1.")

    ultimo_res: Any = None
    if calentamiento:
        ultimo_res, _ = ejecutar_con_tiempo(func, *args, **kwargs)

    muestras: List[float] = []
    for _ in range(repeticiones):
        gc.collect()
        gc_estaba_activo = gc.isenabled()
        gc.disable()
        try:
            ultimo_res, duracion_s = ejecutar_con_tiempo(func, *args, **kwargs)
        finally:
            if gc_estaba_activo:
                gc.enable()
        muestras.append(duracion_s)

    media_s = statistics.mean(muestras)
    mediana_s = statistics.median(muestras)
    min_s = min(muestras)
    std_s = statistics.stdev(muestras) if len(muestras) >= 2 else 0.0

    return ultimo_res, {
        "media_segundos": media_s,
        "mediana_segundos": mediana_s,
        "min_segundos": min_s,
        "std_segundos": std_s,
        "media_ms": media_s * 1000.0,
        "mediana_ms": mediana_s * 1000.0,
        "std_ms": std_s * 1000.0,
    }


def experimento_dp_mochila(
    tamanos_n: Sequence[int] = (100, 250, 500, 1000, 2000, 3500),
    presupuesto_fijo: int = 400,
    presupuestos_B: Sequence[int] = (64, 128, 256, 512, 1024, 2048, 4096),
    n_fijo_bits: int = 250,
    repeticiones: int = 5,
    seed: int = 202601,
) -> Dict[str, Any]:
    """
    Experimento 1:
        1A. Crecimiento respecto a n con B fijo -> contraste contra Theta(n * B).
        1B. Naturaleza pseudo-polinomial variando B = 2^k con n fijo -> lineal en el
            valor numérico B, pero exponencial Theta(n * 2^k) respecto a k = bits(B).
    """
    puntos_n: List[Dict[str, Any]] = []
    for idx, n_val in enumerate(tamanos_n):
        rng = random.Random(seed + idx)
        etapas = generar_etapas_sinteticas(n=n_val, rng=rng)
        res, stats = medir_funcion_repetida(
            calcular_aceleracion_optima_dp,
            etapas,
            presupuesto_fijo,
            repeticiones=repeticiones,
        )
        ops = float(n_val * presupuesto_fijo)
        puntos_n.append(
            {
                "n": n_val,
                "B": presupuesto_fijo,
                "operaciones_n_por_B": ops,
                "ahorro_optimo": res.ahorro_optimo,
                **stats,
            }
        )

    ajuste_n = ajustar_constante_proporcionalidad(
        [p["operaciones_n_por_B"] for p in puntos_n],
        [p["mediana_segundos"] for p in puntos_n],
    )

    puntos_B: List[Dict[str, Any]] = []
    rng_b = random.Random(seed + 999)
    etapas_fijas = generar_etapas_sinteticas(n=n_fijo_bits, rng=rng_b)
    for b_val in presupuestos_B:
        bits_b = b_val.bit_length()
        res_b, stats_b = medir_funcion_repetida(
            calcular_aceleracion_optima_dp,
            etapas_fijas,
            b_val,
            repeticiones=repeticiones,
        )
        puntos_B.append(
            {
                "n": n_fijo_bits,
                "B": b_val,
                "bits_B": bits_b,
                "operaciones_n_por_B": float(n_fijo_bits * b_val),
                "ahorro_optimo": res_b.ahorro_optimo,
                **stats_b,
            }
        )

    ajuste_B = ajustar_constante_proporcionalidad(
        [p["operaciones_n_por_B"] for p in puntos_B],
        [p["mediana_segundos"] for p in puntos_B],
    )

    return {
        "serie_vs_n": {"puntos": puntos_n, "ajuste_teorico": ajuste_n},
        "serie_pseudo_polinomial_B": {"puntos": puntos_B, "ajuste_teorico": ajuste_B},
    }


def experimento_auditoria_voraz(
    tamanos_n_interacciones: Sequence[int] = (100, 250, 500, 1000, 2000, 3500),
    r_fijo: int = 50,
    tamanos_r: Sequence[int] = (40, 80, 140, 220, 320, 440),
    n_interacciones_fijo: int = 500,
    repeticiones: int = 5,
    seed: int = 202602,
) -> Dict[str, Any]:
    """
    Experimento 2:
        2A. Crecimiento respecto al número de interacciones candidatas n_aud (con r fijo).
        2B. Crecimiento respecto a r en instancia de peor caso cuadrático Theta(n_aud * r^2)
            para Voraz Estándar, Voraz por Costo (Chvátal) y Voraz por Importancia.
    """
    puntos_n: List[Dict[str, Any]] = []
    for idx, n_aud in enumerate(tamanos_n_interacciones):
        rng = random.Random(seed + idx)
        univ, cats, inters = generar_auditoria_sintetica(
            r=r_fijo,
            n_interacciones=n_aud,
            rng=rng,
            importancias_heterogeneas=True,
            peor_caso_unitario=False,
        )
        imps = {c.id: c.importancia for c in cats}

        _, st_vor = medir_funcion_repetida(
            seleccionar_cobertura_voraz, univ, inters, repeticiones=repeticiones
        )
        _, st_pond = medir_funcion_repetida(
            seleccionar_cobertura_ponderada, univ, inters, repeticiones=repeticiones
        )
        _, st_imp = medir_funcion_repetida(
            seleccionar_cobertura_por_importancia, univ, inters, imps, repeticiones=repeticiones
        )

        puntos_n.append(
            {
                "n_interacciones": n_aud,
                "r": r_fijo,
                "esfuerzo_n_r2": float(n_aud * (r_fijo**2)),
                "voraz_estandar_mediana_ms": st_vor["mediana_ms"],
                "voraz_estandar_std_ms": st_vor["std_ms"],
                "voraz_ponderado_mediana_ms": st_pond["mediana_ms"],
                "voraz_ponderado_std_ms": st_pond["std_ms"],
                "voraz_importancia_mediana_ms": st_imp["mediana_ms"],
                "voraz_importancia_std_ms": st_imp["std_ms"],
                "voraz_estandar_mediana_s": st_vor["mediana_segundos"],
                "voraz_ponderado_mediana_s": st_pond["mediana_segundos"],
                "voraz_importancia_mediana_s": st_imp["mediana_segundos"],
            }
        )

    puntos_r: List[Dict[str, Any]] = []
    for idx, r_val in enumerate(tamanos_r):
        rng = random.Random(seed + 500 + idx)
        n_aud_eff = max(n_interacciones_fijo, r_val + 20)
        univ, cats, inters = generar_auditoria_sintetica(
            r=r_val,
            n_interacciones=n_aud_eff,
            rng=rng,
            importancias_heterogeneas=True,
            peor_caso_unitario=True,
        )
        imps = {c.id: c.importancia for c in cats}

        res_v, st_vor = medir_funcion_repetida(
            seleccionar_cobertura_voraz, univ, inters, repeticiones=repeticiones
        )
        _, st_pond = medir_funcion_repetida(
            seleccionar_cobertura_ponderada, univ, inters, repeticiones=repeticiones
        )
        _, st_imp = medir_funcion_repetida(
            seleccionar_cobertura_por_importancia, univ, inters, imps, repeticiones=repeticiones
        )

        puntos_r.append(
            {
                "r": r_val,
                "n_interacciones": n_aud_eff,
                "iteraciones_reales": res_v.cardinalidad_cobertura,
                "esfuerzo_n_r2": float(n_aud_eff * (r_val**2)),
                "voraz_estandar_mediana_ms": st_vor["mediana_ms"],
                "voraz_estandar_std_ms": st_vor["std_ms"],
                "voraz_ponderado_mediana_ms": st_pond["mediana_ms"],
                "voraz_importancia_mediana_ms": st_imp["mediana_ms"],
                "voraz_estandar_mediana_s": st_vor["mediana_segundos"],
                "voraz_ponderado_mediana_s": st_pond["mediana_segundos"],
                "voraz_importancia_mediana_s": st_imp["mediana_segundos"],
            }
        )

    ajuste_r_voraz = ajustar_polinomio_dos_terminos(
        [float(p["n_interacciones"] * p["r"]) for p in puntos_r],
        [p["esfuerzo_n_r2"] for p in puntos_r],
        [p["voraz_estandar_mediana_s"] for p in puntos_r],
    )
    ajuste_r_pond = ajustar_polinomio_dos_terminos(
        [float(p["n_interacciones"] * p["r"]) for p in puntos_r],
        [p["esfuerzo_n_r2"] for p in puntos_r],
        [p["voraz_ponderado_mediana_s"] for p in puntos_r],
    )
    ajuste_r_imp = ajustar_polinomio_dos_terminos(
        [float(p["n_interacciones"] * p["r"]) for p in puntos_r],
        [p["esfuerzo_n_r2"] for p in puntos_r],
        [p["voraz_importancia_mediana_s"] for p in puntos_r],
    )
    cota_pura_r2 = ajustar_constante_proporcionalidad(
        [p["esfuerzo_n_r2"] for p in puntos_r],
        [p["voraz_estandar_mediana_s"] for p in puntos_r],
    )

    return {
        "serie_vs_n_interacciones": {"puntos": puntos_n},
        "serie_peor_caso_vs_r": {
            "puntos": puntos_r,
            "ajuste_voraz_estandar": ajuste_r_voraz,
            "ajuste_voraz_ponderado": ajuste_r_pond,
            "ajuste_voraz_importancia": ajuste_r_imp,
            "cota_monomio_nr2": cota_pura_r2,
        },
    }


def experimento_cpm_dag(
    tamanos_n: Sequence[int] = (300, 600, 1200, 2500, 5000, 9000),
    factor_aristas: int = 4,
    repeticiones: int = 7,
    seed: int = 202603,
) -> Dict[str, Any]:
    """
    Experimento 3:
        Ruta más larga en DAG (Kahn + DP hacia adelante y hacia atrás) con incluir_traza=False,
        verificando empíricamente T(n, m) = Theta(n + m) sobre al menos 6 escalas crecientes.
    """
    puntos: List[Dict[str, Any]] = []
    for idx, n_val in enumerate(tamanos_n):
        rng = random.Random(seed + idx)
        etapas = generar_etapas_sinteticas(n=n_val, rng=rng)
        ids = [str(e.id) for e in etapas]
        m_obj = factor_aristas * n_val
        aristas = generar_aristas_dag_sintetico(ids_etapas=ids, m_objetivo=m_obj, rng=rng)
        grafo = GrafoFlujo(etapas=etapas, aristas=aristas, flujo_inferido=False)

        res, stats = medir_funcion_repetida(
            calcular_ruta_critica,
            grafo,
            frozenset(),
            False,
            repeticiones=repeticiones,
        )
        n_mas_m = float(grafo.n + grafo.m)
        puntos.append(
            {
                "n": grafo.n,
                "m": grafo.m,
                "n_mas_m": n_mas_m,
                "duracion_critica": res.duracion_critica,
                "tiempo_por_operacion_ns": (stats["mediana_segundos"] * 1e9) / n_mas_m,
                **stats,
            }
        )

    ajuste = ajustar_constante_proporcionalidad(
        [p["n_mas_m"] for p in puntos],
        [p["mediana_segundos"] for p in puntos],
    )
    return {"puntos": puntos, "ajuste_teorico": ajuste}


def experimento_dag_aceleracion_y_conjunta(
    tamanos_dag_n: Sequence[int] = (250, 500, 1000, 2000, 4000, 7000),
    tamanos_conjunta_serie_n: Sequence[int] = (50, 100, 250, 500, 1000, 1800),
    repeticiones: int = 5,
    seed: int = 202604,
) -> Dict[str, Any]:
    """
    Experimento 4:
        4A. Escalabilidad de acelerar_dag_voraz (incluir_traza=False) frente a su cota
            T(n, m) = O(n log n + n + m).
        4B. Escalabilidad de optimizar_flujo_y_auditoria_conjunta (cobertura de costo mínimo +
            mochila DP y modo heurístico) variando n en >= 5 tamaños.
    """
    puntos_dag: List[Dict[str, Any]] = []
    for idx, n_val in enumerate(tamanos_dag_n):
        rng = random.Random(seed + idx)
        etapas = generar_etapas_sinteticas(n=n_val, rng=rng)
        ids = [str(e.id) for e in etapas]
        aristas = generar_aristas_dag_sintetico(ids_etapas=ids, m_objetivo=3 * n_val, rng=rng)
        grafo = GrafoFlujo(etapas=etapas, aristas=aristas, flujo_inferido=False)
        presupuesto = max(15, int(0.25 * sum(e.costo_aceleracion for e in etapas)))

        res, stats = medir_funcion_repetida(
            acelerar_dag_voraz,
            grafo,
            presupuesto,
            False,
            repeticiones=repeticiones,
        )
        k_iter = max(1, int(res.metricas.get("iteraciones_voraces", 1)))
        esfuerzo_nlogn_nm = float(n_val * math.log2(max(2, n_val)) + grafo.n + grafo.m)

        puntos_dag.append(
            {
                "n": grafo.n,
                "m": grafo.m,
                "presupuesto": presupuesto,
                "iteraciones_k": k_iter,
                "esfuerzo_nlogn_mas_nm": esfuerzo_nlogn_nm,
                "ahorro_logrado": res.ahorro_logrado,
                **stats,
            }
        )

    ajuste_dag = ajustar_constante_proporcionalidad(
        [p["esfuerzo_nlogn_mas_nm"] for p in puntos_dag],
        [p["mediana_segundos"] for p in puntos_dag],
    )

    puntos_conj: List[Dict[str, Any]] = []
    puntos_conj_exacta: List[Dict[str, Any]] = []
    # Auditoría fija para serie exacta de Pieza 2 (r=10, n_aud=24 constante al escalar n de la mochila)
    rng_aud_fija = random.Random(seed + 777)
    univ_fija, cats_fijas, inters_fijas = generar_auditoria_sintetica(
        r=10, n_interacciones=24, rng=rng_aud_fija, importancias_heterogeneas=False
    )

    for idx, n_val in enumerate(tamanos_conjunta_serie_n):
        caso = generar_caso_sintetico(
            id_caso=f"bench_conj_{n_val}",
            n_etapas=n_val,
            presupuesto_B=300,
            r_riesgos=30,
            n_interacciones=120,
            es_dag=False,
            seed=seed + 300 + idx,
        )
        caso.presupuesto_conjunto = 360
        res_c, stats_c = medir_funcion_repetida(
            optimizar_flujo_y_auditoria_conjunta,
            caso,
            360,
            "heuristico",
            repeticiones=repeticiones,
        )
        esfuerzo_conj = float(120 * (30**2) + n_val * 360)
        puntos_conj.append(
            {
                "n": n_val,
                "presupuesto_conjunto": 360,
                "esfuerzo_teorico": esfuerzo_conj,
                "duracion_final": res_c.duracion_final,
                "ahorro_tiempo": res_c.ahorro_tiempo,
                **stats_c,
            }
        )

        # Serie Pieza 2 Exacta (cobertura de costo mínimo + mochila DP con última fila)
        caso_ex = generar_caso_sintetico(
            id_caso=f"bench_conj_ex_{n_val}",
            n_etapas=n_val,
            presupuesto_B=300,
            r_riesgos=10,
            n_interacciones=24,
            es_dag=False,
            seed=seed + 600 + idx,
        )
        caso_ex.universo_riesgos = list(univ_fija)
        caso_ex.categorias_riesgo = list(cats_fijas)
        caso_ex.interacciones = list(inters_fijas)
        caso_ex.presupuesto_conjunto = 360
        res_ex, stats_ex = medir_funcion_repetida(
            optimizar_flujo_y_auditoria_conjunta,
            caso_ex,
            360,
            "exacto",
            repeticiones=repeticiones,
        )
        puntos_conj_exacta.append(
            {
                "n": n_val,
                "presupuesto_conjunto": 360,
                "b_opt_mochila": res_ex.comparativa_repartos[0].presupuesto_aceleracion_disponible,
                "perdida_voraz_ponderado": res_ex.perdida_reduccion_voraz_ponderado,
                "esfuerzo_dp_nB": float(n_val * 360),
                **stats_ex,
            }
        )

    ajuste_conj = ajustar_constante_proporcionalidad(
        [p["esfuerzo_teorico"] for p in puntos_conj],
        [p["mediana_segundos"] for p in puntos_conj],
    )
    ajuste_conj_ex = ajustar_polinomio_dos_terminos(
        [1.0 for _ in puntos_conj_exacta],
        [p["esfuerzo_dp_nB"] for p in puntos_conj_exacta],
        [p["mediana_segundos"] for p in puntos_conj_exacta],
    )

    return {
        "aceleracion_dag_voraz": {"puntos": puntos_dag, "ajuste_teorico": ajuste_dag},
        "optimizacion_conjunta_heuristica": {"puntos": puntos_conj, "ajuste_teorico": ajuste_conj},
        "optimizacion_conjunta_exacta": {
            "puntos": puntos_conj_exacta,
            "ajuste_teorico": ajuste_conj_ex,
        },
    }


def experimento_verificacion_cota_Hr(
    valores_r: Sequence[int] = (4, 6, 8, 10, 12, 14),
    instancias_por_r: int = 25,
    seed: int = 202605,
) -> Dict[str, Any]:
    """
    Experimento 5:
        Verifica empíricamente frente al óptimo exacto certificado (Branch & Bound) las
        garantías teóricas de aproximación:
            1. |Voraz_estandar| / OPT_card <= H_r <= ln(r) + 1
            2. Costo(Chvátal) / OPT_costo <= H_r <= ln(r) + 1
            3. Costo(Voraz_importancia) / OPT_costo <= 1 + ln(P / p_min)

        Evalúa tanto familias aleatorias (instancias_por_r por cada r) como las instancias
        canónicas extremas de Johnson/Chvátal donde la razón empírica se aproxima a H_r.
    """
    resumen_por_r: List[Dict[str, Any]] = []
    violaciones_card = 0
    violaciones_chvatal = 0
    violaciones_chvatal_Hd = 0
    violaciones_importancia = 0
    total_evaluadas = 0

    for idx_r, r_val in enumerate(valores_r):
        hr = numero_armonico(r_val)
        ln_r_mas_1 = math.log(r_val) + 1.0
        ratios_card: List[float] = []
        ratios_chv: List[float] = []
        ratios_imp: List[float] = []
        cotas_imp_cont: List[float] = []

        for rep in range(instancias_por_r):
            rng = random.Random(seed + idx_r * 1000 + rep)
            n_aud = rng.randint(r_val + 4, r_val * 2 + 8)
            univ, cats, inters = generar_auditoria_sintetica(
                r=r_val,
                n_interacciones=n_aud,
                rng=rng,
                importancias_heterogeneas=True,
                max_riesgos_por_interaccion=max(2, r_val // 2),
            )
            imps = {c.id: c.importancia for c in cats}

            opt_card_res = seleccionar_cobertura_exacta(univ, inters, objetivo="cardinalidad")
            opt_cost_res = seleccionar_cobertura_exacta(univ, inters, objetivo="costo")
            vor_res = seleccionar_cobertura_voraz(univ, inters)
            chv_res = seleccionar_cobertura_ponderada(univ, inters)
            imp_res = seleccionar_cobertura_por_importancia(univ, inters, imps)

            r_card = vor_res.cardinalidad_cobertura / opt_card_res.cardinalidad_cobertura
            r_chv = chv_res.costo_total / opt_cost_res.costo_total
            r_imp = imp_res.costo_total / opt_cost_res.costo_total

            if r_card > hr + 1e-9:
                violaciones_card += 1
            if r_chv > hr + 1e-9:
                violaciones_chvatal += 1
            if r_chv > chv_res.cota_armonica_Hd + 1e-9:
                violaciones_chvatal_Hd += 1
            if r_imp > imp_res.cota_armonica_importancia_continua + 1e-9:
                violaciones_importancia += 1

            ratios_card.append(r_card)
            ratios_chv.append(r_chv)
            ratios_imp.append(r_imp)
            cotas_imp_cont.append(imp_res.cota_armonica_importancia_continua)
            total_evaluadas += 1

        # Instancia extrema ponderada canónica de Chvátal para este valor de r
        u_ext, _, inters_ext = generar_instancia_extrema_armonica(
            r=r_val, importancias_heterogeneas=False
        )
        opt_ext = seleccionar_cobertura_exacta(u_ext, inters_ext, objetivo="costo")
        chv_ext = seleccionar_cobertura_ponderada(u_ext, inters_ext)
        ratio_extremo_chvatal = chv_ext.costo_total / opt_ext.costo_total
        if ratio_extremo_chvatal > hr + 1e-9:
            violaciones_chvatal += 1
        if ratio_extremo_chvatal > chv_ext.cota_armonica_Hd + 1e-9:
            violaciones_chvatal_Hd += 1
        total_evaluadas += 1

        resumen_por_r.append(
            {
                "r": r_val,
                "instancias_aleatorias": instancias_por_r,
                "cota_Hr": round(hr, 6),
                "cota_ln_r_mas_1": round(ln_r_mas_1, 6),
                "cota_importancia_media": round(statistics.mean(cotas_imp_cont), 6),
                "ratio_card_medio": round(statistics.mean(ratios_card), 6),
                "ratio_card_max_aleatorio": round(max(ratios_card), 6),
                "ratio_chvatal_medio": round(statistics.mean(ratios_chv), 6),
                "ratio_chvatal_max_aleatorio": round(max(ratios_chv), 6),
                "ratio_chvatal_extremo_canonico": round(ratio_extremo_chvatal, 6),
                "ratio_importancia_medio": round(statistics.mean(ratios_imp), 6),
                "ratio_importancia_max_aleatorio": round(max(ratios_imp), 6),
            }
        )

    # Serie extrema cardinal pura (r = 2^(k+1) para k = 1, 2, 3)
    extremos_cardinales: List[Dict[str, Any]] = []
    for k_pot in (1, 2, 3):
        u_c, inters_c = generar_instancia_extrema_cardinal(k_pot)
        r_c = len(u_c)
        opt_c = seleccionar_cobertura_exacta(u_c, inters_c, objetivo="cardinalidad")
        vor_c = seleccionar_cobertura_voraz(u_c, inters_c)
        ratio_c = vor_c.cardinalidad_cobertura / opt_c.cardinalidad_cobertura
        hr_c = numero_armonico(r_c)
        if ratio_c > hr_c + 1e-9:
            violaciones_card += 1
        extremos_cardinales.append(
            {
                "k": k_pot,
                "r": r_c,
                "opt_cardinalidad": opt_c.cardinalidad_cobertura,
                "voraz_cardinalidad": vor_c.cardinalidad_cobertura,
                "ratio_observado": round(ratio_c, 6),
                "cota_Hr": round(hr_c, 6),
            }
        )

    return {
        "total_instancias_verificadas": total_evaluadas + len(extremos_cardinales),
        "violaciones_cota_cardinal": violaciones_card,
        "violaciones_cota_chvatal": violaciones_chvatal,
        "violaciones_cota_Hd": violaciones_chvatal_Hd,
        "violaciones_cota_importancia": violaciones_importancia,
        "resumen_por_r": resumen_por_r,
        "instancias_extremas_cardinales": extremos_cardinales,
    }


def ejecutar_bateria_completa(
    rapido: bool = False,
    repeticiones: Optional[int] = None,
    seed: int = 2026,
) -> Dict[str, Any]:
    """
    Orquesta los 5 bloques experimentales. En modo 'rapido=True' utiliza escalas
    compactas (siempre con >= 5 tamaños crecientes de n) ideales para pruebas CI.
    """
    reps = repeticiones if repeticiones is not None else (2 if rapido else 5)

    if rapido:
        exp1 = experimento_dp_mochila(
            tamanos_n=(50, 100, 200, 400, 800),
            presupuesto_fijo=120,
            presupuestos_B=(32, 64, 128, 256, 512),
            n_fijo_bits=80,
            repeticiones=reps,
            seed=seed + 10,
        )
        exp2 = experimento_auditoria_voraz(
            tamanos_n_interacciones=(50, 100, 200, 400, 800),
            r_fijo=25,
            tamanos_r=(12, 20, 32, 48, 64),
            n_interacciones_fijo=90,
            repeticiones=reps,
            seed=seed + 20,
        )
        exp3 = experimento_cpm_dag(
            tamanos_n=(100, 250, 500, 1000, 2000),
            factor_aristas=3,
            repeticiones=reps,
            seed=seed + 30,
        )
        exp4 = experimento_dag_aceleracion_y_conjunta(
            tamanos_dag_n=(80, 160, 320, 640, 1280),
            tamanos_conjunta_serie_n=(40, 80, 160, 320, 640),
            repeticiones=reps,
            seed=seed + 40,
        )
        exp5 = experimento_verificacion_cota_Hr(
            valores_r=(4, 6, 8, 10, 12),
            instancias_por_r=6,
            seed=seed + 50,
        )
    else:
        exp1 = experimento_dp_mochila(repeticiones=reps, seed=seed + 10)
        exp2 = experimento_auditoria_voraz(repeticiones=max(reps, 7), seed=seed + 20)
        exp3 = experimento_cpm_dag(repeticiones=max(reps, 7), seed=seed + 30)
        exp4 = experimento_dag_aceleracion_y_conjunta(repeticiones=reps, seed=seed + 40)
        exp5 = experimento_verificacion_cota_Hr(seed=seed + 50)

    return {
        "parametros_globales": {
            "modo_rapido": rapido,
            "repeticiones_base": reps,
            "seed_maestra": seed,
        },
        "experimento_1_dp_mochila": exp1,
        "experimento_2_auditoria_voraz": exp2,
        "experimento_3_cpm_dag": exp3,
        "experimento_4_dag_y_conjunta": exp4,
        "experimento_5_verificacion_Hr": exp5,
    }
