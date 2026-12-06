"""
Variante 1: cobertura de auditoría ponderada por la importancia p_k > 0 de cada
categoría de riesgo, con adaptación formal de la cota armónica.

Criterio voraz (generalización de Chvátal 1979):
    Con U_t = riesgos aún sin cubrir y W_t = sum_{k in U_t} p_k, el beneficio marginal
    de la interacción j es  dP_t(S_j) = sum_{k in S_j ∩ U_t} p_k  y se elige
        j* = argmin_{dP_t(S_j) > 0}  w_j / dP_t(S_j).
    Con p_k = 1 se obtiene exactamente Chvátal (auditoria_ponderada.py).

Cota de aproximación adaptada (no se afirma optimalidad del voraz):
    Lema: existe j en una cobertura óptima C* con w_j / dP_t(S_j) <= OPT / W_t, luego el
    paso t cuesta a lo sumo dP_t * OPT / W_t. Como dP_t / W_t = 1 - W_{t+1}/W_t
    <= ln(W_t / W_{t+1}), telescopando y pagando a lo sumo OPT en el último paso
    (W_T >= p_min):   Costo(voraz) <= (1 + ln(P / p_min)) * OPT,   P = sum_k p_k.
    Si todas las p_k son enteras, descomponer cada riesgo en p_k unidades da además
    Costo(voraz) <= H_P * OPT.  Con p_k uniformes, P / p_min = r y se recupera 1 + ln r.

Complejidad: a lo sumo r iteraciones; cada una evalúa n_aud candidatas sumando sobre
    a lo sumo r riesgos:  T(n_aud, r) = O(n_aud * r^2).
"""

import math
from collections import Counter
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

from src.models.interaccion import Interaccion
from src.models.resultado_auditoria_importancia import ResultadoAuditoriaImportancia

EPS = 1e-9


def numero_armonico(k: int) -> float:
    """H_k = sum_{i=1}^{k} 1/i  (H_0 = 0)."""
    return sum(1.0 / i for i in range(1, k + 1))


def calcular_cotas_armonicas(importancias: Sequence[float]) -> Dict[str, Optional[float]]:
    """Cotas multiplicativas sobre OPT: H_r, 1 + ln(P/p_min) y, si p_k son enteras, H_P."""
    r = len(importancias)
    if r == 0:
        return {"H_r": 0.0, "continua": 0.0, "discreta": 0.0}
    total = float(sum(importancias))
    p_min = float(min(importancias))
    todas_enteras = all(abs(p - round(p)) < EPS for p in importancias)
    return {
        "H_r": numero_armonico(r),
        "continua": 1.0 + math.log(total / p_min),
        "discreta": numero_armonico(int(round(total))) if todas_enteras else None,
    }


def podar_cobertura_redundante(
    universo_riesgos: Sequence[str],
    seleccionadas: Sequence[Interaccion],
) -> List[Interaccion]:
    """
    Elimina interacciones redundantes (cuya remoción no reduce la cobertura lograda),
    probando primero las más costosas. Mantiene el orden original. T = O(k * r).
    """
    universo = {str(r) for r in universo_riesgos}
    conteo: Counter = Counter()
    for it in seleccionadas:
        conteo.update(it.riesgos_cubiertos & universo)

    orden_prueba = sorted(range(len(seleccionadas)), key=lambda i: (-seleccionadas[i].costo, -i))
    eliminadas: Set[int] = set()
    for i in orden_prueba:
        cubiertos = seleccionadas[i].riesgos_cubiertos & universo
        if all(conteo[r] > 1 for r in cubiertos):
            eliminadas.add(i)
            conteo.subtract(cubiertos)
    return [it for i, it in enumerate(seleccionadas) if i not in eliminadas]


def seleccionar_cobertura_por_importancia(
    universo_riesgos: Sequence[str],
    interacciones: Sequence[Interaccion],
    importancias: Optional[Mapping[str, float]] = None,
    podar_redundantes: bool = False,
) -> ResultadoAuditoriaImportancia:
    """Voraz por costo / importancia marginal (ver docstring del módulo)."""
    universo = list(dict.fromkeys(str(r) for r in universo_riesgos))
    pesos: Dict[str, float] = {}
    for rid in universo:
        valor = 1.0 if importancias is None else float(importancias.get(rid, 1.0))
        if not math.isfinite(valor) or valor <= 0:
            raise ValueError(f"La importancia del riesgo '{rid}' debe ser finita y > 0.")
        pesos[rid] = valor

    total_universo = sum(pesos.values())
    cotas = calcular_cotas_armonicas([pesos[r] for r in universo])

    pendientes: Set[str] = set(universo)
    disponibles = list(interacciones)
    seleccionadas: List[Interaccion] = []
    elegida_por_etapa: Dict[str, Interaccion] = {}
    traza: List[Dict[str, Any]] = []
    iteracion = 1

    # Verificación global de factibilidad previa al bucle: union_j S_j >= U
    alcanzables: Set[str] = set()
    for it in interacciones:
        alcanzables |= it.riesgos_cubiertos
    sin_cobertura_posible = sorted(pendientes - alcanzables)
    if sin_cobertura_posible:
        return ResultadoAuditoriaImportancia(
            metodo="voraz_importancia",
            cardinalidad_cobertura=0,
            costo_total=0.0,
            importancia_total_universo=round(total_universo, 6),
            importancia_cubierta=0.0,
            es_cobertura_completa=False,
            interacciones_seleccionadas=[],
            detalle_interacciones=[],
            universo_objetivo=sorted(universo),
            riesgos_huerfanos_no_cubiertos=sin_cobertura_posible,
            cota_armonica_clasica_Hr=cotas["H_r"] or 0.0,
            cota_armonica_importancia_continua=cotas["continua"] or 0.0,
            cota_armonica_importancia_discreta=cotas["discreta"],
            traza_paso_a_paso=[],
        )

    while pendientes and disponibles:
        mejor: Optional[Interaccion] = None
        mejor_ratio = float("inf")
        mejor_dp = 0.0
        mejor_costo_marginal = 0.0
        mejores_nuevos: Set[str] = set()
        pendiente_antes = sum(pesos[r] for r in pendientes)
        evaluacion: List[Dict[str, Any]] = []

        for cand in disponibles:
            prev = (
                elegida_por_etapa.get(cand.etapa_id)
                if cand.etapa_id is not None
                else None
            )
            if prev is not None:
                if not prev.riesgos_cubiertos.issubset(cand.riesgos_cubiertos):
                    continue
                costo_marginal = max(0.0, cand.costo - prev.costo)
            else:
                costo_marginal = cand.costo

            nuevos = cand.riesgos_cubiertos & pendientes
            dp = sum(pesos[r] for r in nuevos)
            ratio = costo_marginal / dp if dp > 0 else float("inf")
            evaluacion.append(
                {
                    "id": cand.id,
                    "costo": costo_marginal,
                    "nuevos_riesgos_posibles": sorted(nuevos),
                    "importancia_marginal": round(dp, 6),
                    "ratio_costo_importancia": round(ratio, 6) if dp > 0 else None,
                }
            )
            if dp <= 0:
                continue
            if abs(ratio - mejor_ratio) <= EPS:
                if dp > mejor_dp + EPS or (
                    abs(dp - mejor_dp) <= EPS and mejor is not None and str(cand.id) < str(mejor.id)
                ):
                    mejor, mejor_ratio, mejor_dp, mejor_costo_marginal, mejores_nuevos = (
                        cand, ratio, dp, costo_marginal, nuevos
                    )
            elif ratio < mejor_ratio:
                mejor, mejor_ratio, mejor_dp, mejor_costo_marginal, mejores_nuevos = (
                    cand, ratio, dp, costo_marginal, nuevos
                )

        if mejor is None:
            break

        if mejor.etapa_id is not None and mejor.etapa_id in elegida_por_etapa:
            prev_sel = elegida_por_etapa[mejor.etapa_id]
            idx_prev = seleccionadas.index(prev_sel)
            seleccionadas[idx_prev] = mejor
            elegida_por_etapa[mejor.etapa_id] = mejor
        else:
            seleccionadas.append(mejor)
            if mejor.etapa_id is not None:
                elegida_por_etapa[mejor.etapa_id] = mejor
        disponibles.remove(mejor)
        pendientes -= mejores_nuevos
        traza.append(
            {
                "iteracion": iteracion,
                "interaccion_elegida": mejor.id,
                "descripcion": mejor.descripcion,
                "costo_interaccion": mejor_costo_marginal,
                "riesgos_nuevos_cubiertos": sorted(mejores_nuevos),
                "importancia_marginal": round(mejor_dp, 6),
                "ratio_costo_importancia": round(mejor_ratio, 6),
                "importancia_pendiente_antes": round(pendiente_antes, 6),
                "riesgos_restantes_por_cubrir": sorted(pendientes),
                "candidatos_evaluados": sorted(
                    evaluacion,
                    key=lambda x: (
                        x["ratio_costo_importancia"]
                        if x["ratio_costo_importancia"] is not None
                        else float("inf"),
                        -x["importancia_marginal"],
                        str(x["id"]),
                    ),
                ),
            }
        )
        iteracion += 1

    metodo = "voraz_importancia"
    if podar_redundantes and not pendientes:
        podadas = podar_cobertura_redundante(universo, seleccionadas)
        if len(podadas) != len(seleccionadas):
            traza.append(
                {
                    "iteracion": iteracion,
                    "interaccion_elegida": None,
                    "descripcion": "Poda de redundancia",
                    "interacciones_removidas": [
                        it.id for it in seleccionadas if it not in podadas
                    ],
                }
            )
        seleccionadas = podadas
        metodo = "voraz_importancia_podado"

    cubiertos: Set[str] = set()
    for it in seleccionadas:
        cubiertos |= it.riesgos_cubiertos & set(universo)
    huerfanos = sorted(set(universo) - cubiertos)
    costo_total = round(sum(it.costo for it in seleccionadas), 6)

    return ResultadoAuditoriaImportancia(
        metodo=metodo,
        cardinalidad_cobertura=len(seleccionadas),
        costo_total=costo_total,
        importancia_total_universo=round(total_universo, 6),
        importancia_cubierta=round(sum(pesos[r] for r in cubiertos), 6),
        es_cobertura_completa=len(huerfanos) == 0,
        interacciones_seleccionadas=[it.id for it in seleccionadas],
        detalle_interacciones=[it.a_diccionario() for it in seleccionadas],
        universo_objetivo=sorted(universo),
        riesgos_huerfanos_no_cubiertos=huerfanos if huerfanos else sin_cobertura_posible,
        cota_armonica_clasica_Hr=cotas["H_r"] or 0.0,
        cota_armonica_importancia_continua=cotas["continua"] or 0.0,
        cota_armonica_importancia_discreta=cotas["discreta"],
        traza_paso_a_paso=traza,
    )
