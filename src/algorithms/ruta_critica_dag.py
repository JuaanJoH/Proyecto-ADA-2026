"""
Ruta más larga (Camino Crítico / CPM) sobre un Grafo Acíclico Dirigido (DAG)
mediante ordenamiento topológico de Kahn y programación dinámica.
"""

from typing import AbstractSet, Any, Dict, List, Mapping, Optional, Tuple

from src.models.grafo_flujo import GrafoFlujo
from src.models.resultado_ruta_critica import (
    PasoTrazaCPM,
    ResultadoRutaCritica,
    TiemposEtapaCPM,
)
from src.algorithms.orden_topologico import ordenar_topologicamente


def calcular_duracion_critica(
    grafo: GrafoFlujo,
    duraciones: Mapping[str, int],
) -> int:
    """
    Evalúa únicamente la duración de la ruta crítica (makespan) usando el orden
    topológico del grafo y un mapa de duraciones efectivas tau_v >= 0, sin
    construir objetos de traza. Diseñada para invocaciones repetidas dentro de
    algoritmos de optimización sobre el mismo DAG.

    Complejidad Temporal: Theta(n + m), pues recorre cada vértice una vez y cada
    arista entrante exactamente una vez: sum_{v in V} indeg(v) = m.
    Complejidad Espacial: Theta(n).
    """
    if grafo.n == 0:
        return 0

    fin_temprano: Dict[str, int] = {}
    makespan = 0
    predecesores = grafo.predecesores

    for v in grafo.orden_topologico:
        es_v = 0
        for u in predecesores[v]:
            ef_u = fin_temprano[u]
            if ef_u > es_v:
                es_v = ef_u
        ef_v = es_v + duraciones[v]
        fin_temprano[v] = ef_v
        if ef_v > makespan:
            makespan = ef_v

    return makespan


def calcular_cpm_ligero(
    grafo: GrafoFlujo,
    duraciones: Mapping[str, int],
) -> Tuple[int, Dict[str, int], Dict[str, int], List[str]]:
    """
    Calcula (makespan, fin_temprano, inicio_tardio, etapas_criticas) en Theta(n + m)
    sin construir estructuras de traza para uso interno en algoritmos sobre DAGs.
    """
    if grafo.n == 0:
        return 0, {}, {}, []

    es: Dict[str, int] = {}
    ef: Dict[str, int] = {}
    makespan = 0
    predecesores = grafo.predecesores
    sucesores = grafo.sucesores

    for v in grafo.orden_topologico:
        es_v = 0
        for u in predecesores[v]:
            ef_u = ef[u]
            if ef_u > es_v:
                es_v = ef_u
        ef_v = es_v + duraciones[v]
        es[v] = es_v
        ef[v] = ef_v
        if ef_v > makespan:
            makespan = ef_v

    ls: Dict[str, int] = {}
    for v in reversed(grafo.orden_topologico):
        hijos = sucesores[v]
        if not hijos:
            lf_v = makespan
        else:
            lf_v = min(ls[w] for w in hijos)
        ls[v] = lf_v - duraciones[v]

    criticas = [v for v in grafo.orden_topologico if ls[v] - es[v] == 0]
    return makespan, ef, ls, criticas


def calcular_ruta_critica(
    grafo: GrafoFlujo,
    etapas_aceleradas: AbstractSet[str] = frozenset(),
    incluir_traza: bool = True,
) -> ResultadoRutaCritica:
    """
    Calcula la ruta más larga (camino crítico), los tiempos tempranos/tardíos y las
    holguras de todas las etapas en un DAG mediante ordenamiento topológico + DP.

    Ecuaciones de recurrencia (con duración efectiva tau_v = t_v - d_v * x_v):
        Pasada hacia adelante (en orden topológico):
            ES(v) = 0                                   si pred(v) = vacio
            ES(v) = max_{(u, v) in E} EF(u)             en otro caso
            EF(v) = ES(v) + tau_v
            M     = max_{v in V} EF(v)

        Pasada hacia atrás (en orden topológico inverso):
            LF(v) = M                                   si suc(v) = vacio
            LF(v) = min_{(v, w) in E} LS(w)             en otro caso
            LS(v) = LF(v) - tau_v
            H(v)  = LS(v) - ES(v)                       (crítica <=> H(v) == 0)

    Deducción de complejidad temporal T(n, m) con n = |V| y m = |E|:
        1. Ordenamiento topológico (Kahn): Theta(n + m).
        2. Pasada DP hacia adelante: evalúa sum_{v in V} (1 + indeg(v)) = n + m pasos -> Theta(n + m).
        3. Pasada DP hacia atrás: evalúa sum_{v in V} (1 + outdeg(v)) = n + m pasos -> Theta(n + m).
        4. Reconstrucción del camino crítico: a lo sumo n vértices -> O(n).
        Total: T(n, m) = Theta(n + m) (con incluir_traza=False; si incluir_traza=True se
        construyen además los registros descriptivos por arista, manteniendo O(n + m)).
    """
    if grafo.n == 0:
        return ResultadoRutaCritica(
            duracion_critica=0,
            camino_critico=[],
            etapas_criticas=[],
            orden_topologico=[],
            tiempos_por_etapa=[],
            traza_dp=[],
            metricas={
                "n_etapas": 0,
                "m_aristas": 0,
                "vertices_procesados": 0,
                "aristas_evaluadas_adelante": 0,
                "aristas_evaluadas_atras": 0,
            },
        )

    # 1. Ordenamiento topológico explícito en Theta(n + m)
    orden_topo, no_ordenados = ordenar_topologicamente(grafo.ids_etapas, grafo.sucesores)
    if no_ordenados:
        raise ValueError("El grafo recibido contiene ciclos y no admite ruta crítica por DP.")

    aceleradas_norm = {str(eid) for eid in etapas_aceleradas}
    tau: Dict[str, int] = {}
    for eid in grafo.ids_etapas:
        etapa = grafo.indice[eid]
        tau[eid] = (
            etapa.duracion_original - etapa.reduccion_tiempo
            if eid in aceleradas_norm
            else etapa.duracion_original
        )

    # 2. Pasada hacia adelante sobre el orden topológico: ES(v), EF(v) y punteros
    es: Dict[str, int] = {}
    ef: Dict[str, int] = {}
    pred_critico: Dict[str, Optional[str]] = {}
    traza_dp: List[PasoTrazaCPM] = []

    aristas_adelante = 0
    makespan = -1
    fin_camino: Optional[str] = None

    for idx_paso, v in enumerate(orden_topo, start=1):
        preds = grafo.predecesores[v]
        mejor_ef = -1
        mejor_u: Optional[str] = None
        evaluados: List[Dict[str, Any]] = []

        for u in preds:
            aristas_adelante += 1
            ef_u = ef[u]
            if incluir_traza:
                evaluados.append({"id": u, "fin_temprano": ef_u})
            if ef_u > mejor_ef or (ef_u == mejor_ef and (mejor_u is None or u < mejor_u)):
                mejor_ef = ef_u
                mejor_u = u

        es_v = 0 if mejor_u is None else mejor_ef
        ef_v = es_v + tau[v]
        es[v] = es_v
        ef[v] = ef_v
        pred_critico[v] = mejor_u

        if ef_v > makespan or (ef_v == makespan and (fin_camino is None or v < fin_camino)):
            makespan = ef_v
            fin_camino = v

        if incluir_traza:
            traza_dp.append(
                PasoTrazaCPM(
                    paso=idx_paso,
                    etapa_id=v,
                    duracion_efectiva=tau[v],
                    predecesores_evaluados=evaluados,
                    predecesor_elegido=mejor_u,
                    inicio_temprano=es_v,
                    fin_temprano=ef_v,
                )
            )

    # 3. Pasada hacia atrás sobre el orden topológico inverso: LF(v), LS(v) y holgura
    ls: Dict[str, int] = {}
    lf: Dict[str, int] = {}
    aristas_atras = 0

    for v in reversed(orden_topo):
        hijos = grafo.sucesores[v]
        if not hijos:
            lf_v = makespan
        else:
            aristas_atras += len(hijos)
            lf_v = min(ls[w] for w in hijos)
        lf[v] = lf_v
        ls[v] = lf_v - tau[v]

    # 4. Reconstrucción en Theta(n + m) de la ruta crítica lexicográficamente menor
    #    Si hay varias rutas críticas (de duración igual a makespan), en cada vértice
    #    crítico u se elige el sucesor crítico tenso w (EF(u) == LS(w)) con menor ID,
    #    iniciando desde la fuente crítica (indeg(s) == 0 y LS(s) == 0) con menor ID.
    criticas_set = {v for v in orden_topo if (ls[v] - es[v]) == 0}
    sig_critico: Dict[str, Optional[str]] = {v: None for v in criticas_set}
    for u in reversed(orden_topo):
        if u not in criticas_set:
            continue
        hijos_tensos = [
            w for w in grafo.sucesores[u] if w in criticas_set and ef[u] == ls[w]
        ]
        if hijos_tensos:
            sig_critico[u] = min(hijos_tensos, key=str)

    fuentes_criticas = [
        v for v in criticas_set if not grafo.predecesores[v] and ls[v] == 0
    ]
    camino_critico: List[str] = []
    if fuentes_criticas:
        cursor: Optional[str] = min(fuentes_criticas, key=str)
        while cursor is not None:
            camino_critico.append(cursor)
            cursor = sig_critico[cursor]
    for k in range(1, len(camino_critico)):
        pred_critico[camino_critico[k]] = camino_critico[k - 1]
    if camino_critico:
        pred_critico[camino_critico[0]] = None

    # 5. Consolidar tiempos por etapa respetando el orden de declaración de grafo.etapas
    tiempos_por_etapa: List[TiemposEtapaCPM] = []
    for eid in grafo.ids_etapas:
        etapa = grafo.indice[eid]
        holgura_v = ls[eid] - es[eid]
        tiempos_por_etapa.append(
            TiemposEtapaCPM(
                etapa_id=eid,
                nombre_etapa=etapa.nombre,
                duracion_original=etapa.duracion_original,
                duracion_efectiva=tau[eid],
                acelerada=eid in aceleradas_norm,
                inicio_temprano=es[eid],
                fin_temprano=ef[eid],
                inicio_tardio=ls[eid],
                fin_tardio=lf[eid],
                holgura=holgura_v,
                es_critica=(holgura_v == 0),
                predecesor_critico=pred_critico[eid],
            )
        )

    etapas_criticas = [v for v in orden_topo if (ls[v] - es[v]) == 0]

    return ResultadoRutaCritica(
        duracion_critica=makespan,
        camino_critico=camino_critico,
        etapas_criticas=etapas_criticas,
        orden_topologico=orden_topo,
        tiempos_por_etapa=tiempos_por_etapa,
        traza_dp=traza_dp,
        metricas={
            "n_etapas": grafo.n,
            "m_aristas": grafo.m,
            "vertices_procesados": len(orden_topo),
            "aristas_evaluadas_adelante": aristas_adelante,
            "aristas_evaluadas_atras": aristas_atras,
        },
    )
