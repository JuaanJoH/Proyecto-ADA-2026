from typing import List, Set, Dict, Any, Union, Optional
from src.models.interaccion import Interaccion
from src.models.paso_traza_ponderada import PasoTrazaPonderada
from src.models.resultado_auditoria import ResultadoAuditoria

def _armonico(k: int) -> float:
    return sum(1.0 / i for i in range(1, k + 1))


def seleccionar_cobertura_ponderada(
    universo_riesgos: Union[Set[str], List[str]],
    interacciones: List[Interaccion],
) -> ResultadoAuditoria:
    """
    Selecciona vorazmente un subconjunto de interacciones buscando aproximar
    el costo monetario mínimo necesario para cubrir todos los riesgos de auditoría.

    Garantía teórica (Chvátal, 1979):
        Costo(Voraz) <= H(d) * OPT <= H_r * OPT,
        donde d = max_j |S_j ∩ U| es el máximo número de riesgos cubiertos por una
        interacción candidata y H(d) = sum_{k=1}^{d} 1/k.

    Criterio voraz:
        En cada paso, selecciona la interacción j que minimiza el ratio:
        ratio = costo_j / |S_j ∩ U_restante|
        para todos los candidatos con |S_j ∩ U_restante| > 0.

    Complejidad Temporal: O(n_aud * r^2) en el peor caso.
    """
    universo_set = set(str(r) for r in universo_riesgos)
    d_max = max((len(it.riesgos_cubiertos & universo_set) for it in interacciones), default=0)
    cota_hd = round(_armonico(d_max), 6)
    cota_hr = round(_armonico(len(universo_set)), 6)

    # Comprobación global de factibilidad ANTES del bucle principal: union_j S_j == U
    alcanzables: Set[str] = set()
    for it in interacciones:
        alcanzables.update(it.riesgos_cubiertos)
    huerfanos_globales = sorted(universo_set - alcanzables)
    if huerfanos_globales:
        return ResultadoAuditoria(
            metodo="voraz_ponderado",
            cardinalidad_cobertura=0,
            costo_total=0.0,
            interacciones_seleccionadas=[],
            detalle_interacciones=[],
            universo_objetivo=sorted(list(universo_set)),
            riesgos_cubiertos_totales=[],
            es_cobertura_completa=False,
            riesgos_huerfanos_no_cubiertos=huerfanos_globales,
            traza_paso_a_paso=[],
            tamano_max_conjunto_d=d_max,
            cota_armonica_Hd=cota_hd,
            cota_armonica_Hr=cota_hr,
        )

    riesgos_pendientes = set(universo_set)
    riesgos_cubiertos_acumulados: Set[str] = set()

    interacciones_disponibles = list(interacciones)
    interacciones_seleccionadas: List[Interaccion] = []
    elegida_por_etapa: Dict[str, Interaccion] = {}
    traza_pasos: List[Dict[str, Any]] = []

    iteracion = 1

    while riesgos_pendientes and interacciones_disponibles:
        mejor_interaccion: Optional[Interaccion] = None
        mejor_ratio: float = float("inf")
        mejor_cantidad_nuevos: int = 0
        mejor_costo_marginal: float = 0.0
        mejores_riesgos_nuevos: Set[str] = set()

        evaluacion_candidatos: List[Dict[str, Any]] = []

        for candidata in interacciones_disponibles:
            prev = (
                elegida_por_etapa.get(candidata.etapa_id)
                if candidata.etapa_id is not None
                else None
            )
            if prev is not None:
                if not prev.riesgos_cubiertos.issubset(candidata.riesgos_cubiertos):
                    continue
                costo_marginal = max(0.0, candidata.costo - prev.costo)
            else:
                costo_marginal = candidata.costo

            nuevos = candidata.riesgos_cubiertos.intersection(riesgos_pendientes)
            cantidad_nuevos = len(nuevos)

            if cantidad_nuevos > 0:
                ratio = costo_marginal / cantidad_nuevos
            else:
                ratio = float("inf")

            evaluacion_candidatos.append({
                "id": candidata.id,
                "costo": costo_marginal,
                "nuevos_riesgos_posibles": sorted(list(nuevos)),
                "cantidad_nuevos": cantidad_nuevos,
                "ratio_costo_efectividad": round(ratio, 4) if ratio != float("inf") else None,
            })

            # Criterio: minimizar ratio; desempate simétrico por mayor cantidad de nuevos, luego ID
            if cantidad_nuevos > 0:
                if abs(ratio - mejor_ratio) <= 1e-9:
                    if cantidad_nuevos > mejor_cantidad_nuevos:
                        mejor_ratio = ratio
                        mejor_cantidad_nuevos = cantidad_nuevos
                        mejor_costo_marginal = costo_marginal
                        mejor_interaccion = candidata
                        mejores_riesgos_nuevos = nuevos
                    elif cantidad_nuevos == mejor_cantidad_nuevos and mejor_interaccion is not None:
                        if str(candidata.id) < str(mejor_interaccion.id):
                            mejor_ratio = ratio
                            mejor_cantidad_nuevos = cantidad_nuevos
                            mejor_costo_marginal = costo_marginal
                            mejor_interaccion = candidata
                            mejores_riesgos_nuevos = nuevos
                elif ratio < mejor_ratio:
                    mejor_ratio = ratio
                    mejor_cantidad_nuevos = cantidad_nuevos
                    mejor_costo_marginal = costo_marginal
                    mejor_interaccion = candidata
                    mejores_riesgos_nuevos = nuevos

        # Si no hay interacción que aporte nuevos riesgos, finalizar
        if mejor_interaccion is None or mejor_cantidad_nuevos <= 0:
            break

        if mejor_interaccion.etapa_id is not None and mejor_interaccion.etapa_id in elegida_por_etapa:
            prev_sel = elegida_por_etapa[mejor_interaccion.etapa_id]
            idx_prev = interacciones_seleccionadas.index(prev_sel)
            interacciones_seleccionadas[idx_prev] = mejor_interaccion
            elegida_por_etapa[mejor_interaccion.etapa_id] = mejor_interaccion
        else:
            interacciones_seleccionadas.append(mejor_interaccion)
            if mejor_interaccion.etapa_id is not None:
                elegida_por_etapa[mejor_interaccion.etapa_id] = mejor_interaccion
        interacciones_disponibles.remove(mejor_interaccion)
        riesgos_pendientes.difference_update(mejores_riesgos_nuevos)
        riesgos_cubiertos_acumulados.update(mejores_riesgos_nuevos)

        traza_pasos.append(
            PasoTrazaPonderada(
                iteracion=iteracion,
                interaccion_elegida=mejor_interaccion.id,
                descripcion=mejor_interaccion.descripcion,
                costo_interaccion=mejor_costo_marginal,
                riesgos_nuevos_cubiertos=sorted(list(mejores_riesgos_nuevos)),
                total_riesgos_nuevos=len(mejores_riesgos_nuevos),
                ratio_costo_efectividad=round(mejor_ratio, 6),
                riesgos_restantes_por_cubrir=sorted(list(riesgos_pendientes)),
                candidatos_evaluados=sorted(
                    evaluacion_candidatos,
                    key=lambda x: (
                        x["ratio_costo_efectividad"]
                        if x["ratio_costo_efectividad"] is not None
                        else float("inf"),
                        -x["cantidad_nuevos"],
                        str(x["id"]),
                    ),
                ),
            ).a_diccionario()
        )

        iteracion += 1

    es_completa = len(riesgos_pendientes) == 0
    costo_total = sum(it.costo for it in interacciones_seleccionadas)

    detalle_interacciones = [
        {
            "id": it.id,
            "descripcion": it.descripcion,
            "riesgos_cubiertos": sorted(list(it.riesgos_cubiertos)),
            "costo": it.costo,
        }
        for it in interacciones_seleccionadas
    ]

    return ResultadoAuditoria(
        metodo = "voraz_ponderado",
        cardinalidad_cobertura = len(interacciones_seleccionadas),
        costo_total = round(costo_total, 4),
        interacciones_seleccionadas = [it.id for it in interacciones_seleccionadas],
        detalle_interacciones = detalle_interacciones,
        universo_objetivo = sorted(list(universo_set)),
        riesgos_cubiertos_totales = sorted(list(riesgos_cubiertos_acumulados)),
        es_cobertura_completa = es_completa,
        riesgos_huerfanos_no_cubiertos = sorted(list(riesgos_pendientes)),
        traza_paso_a_paso = traza_pasos,
        tamano_max_conjunto_d = d_max,
        cota_armonica_Hd = cota_hd,
        cota_armonica_Hr = cota_hr,
    )