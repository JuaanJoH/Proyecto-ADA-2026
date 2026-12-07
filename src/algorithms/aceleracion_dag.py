"""
Aceleración bajo presupuesto B sobre un Grafo Acíclico Dirigido (DAG) general
(Variante Obligatoria 3 — Proyecto Ruta).

Problema formal:
    Dado un DAG G = (V, E), duraciones t_v >= 0, costos c_v >= 0, reducciones
    0 <= d_v <= t_v y presupuesto entero B >= 0, hallar un subconjunto X <= V
    tal que sum_{v in X} c_v <= B minimizando la duración de la ruta crítica M(X).

Dificultad computacional:
    Cuando G es una cadena en serie (m = n - 1), toda etapa pertenece siempre al
    único camino crítico y M(X) = sum_{v in V} t_v - sum_{v in X} d_v, reduciéndose
    exactamente a la Mochila 0/1 (NP-difícil). En un DAG general con ramas paralelas
    corresponde a la versión presupuestada del Discrete Time-Cost Tradeoff Problem
    con dos modos por actividad (De, Dunne, Ghosh & Wells, 1997), donde acelerar una
    etapa fuera de alguna ruta crítica no reduce M(X) y varias rutas críticas
    simultáneas pueden requerir aceleración coordinada.

Estrategias implementadas:
    1. Delegación exacta a Programación Dinámica Theta(n * B) cuando G es cadena en serie
       (coincidiendo exactamente con la Mochila 0/1 de la Primera Entrega).
    2. Heurística voraz con regla de desempate oficial (acelerar_dag_voraz):
       mayor razón d_i / c_i; si empatan, mayor d_i y luego menor índice; y al evaluar la
       ruta más larga en O(n + m), si hay varias rutas críticas se toma la lexicográficamente
       menor. Complejidad T(n, m) = O(n log n + n + m).
    3. Variante voraz iterativa sobre ruta crítica (acelerar_dag_voraz_ruta_critica):
       restringe en cada paso los candidatos al camino crítico lexicográficamente menor en
       T(n, m) = O(k * (n + m)) <= O(n * (n + m)).
    4. Algoritmo exacto Branch & Bound con reducción de dominio exacta y doble cota
       inferior admisible: T(n, m) = O(2^{n'} * (n + m)) en el peor caso.
"""

from functools import cmp_to_key
from typing import Any, Dict, List, Mapping, Optional, Set, Tuple

from src.models.grafo_flujo import GrafoFlujo
from src.models.resultado_aceleracion_dag import (
    PasoAceleracionDAG,
    ResultadoAceleracionDAG,
)
from src.algorithms.aceleracion_dp import calcular_aceleracion_optima_dp
from src.algorithms.ruta_critica_dag import (
    calcular_duracion_critica,
    calcular_ruta_critica,
)


def _construir_resultado_final(
    grafo: GrafoFlujo,
    presupuesto: int,
    metodo: str,
    conjunto_aceleradas: Set[str],
    cpm_inicial_duracion: int,
    cpm_inicial_camino: List[str],
    traza: List[PasoAceleracionDAG],
    es_optimo_certificado: bool,
    nodos_explorados: int,
    metricas_extra: Dict[str, Any],
) -> ResultadoAceleracionDAG:
    """Empaqueta el resultado enriquecido evaluando el CPM final con las etapas elegidas."""
    cpm_final = calcular_ruta_critica(
        grafo=grafo,
        etapas_aceleradas=conjunto_aceleradas,
        incluir_traza=False,
    )
    vector_binario = [1 if eid in conjunto_aceleradas else 0 for eid in grafo.ids_etapas]
    etapas_ordenadas = [eid for eid in grafo.ids_etapas if eid in conjunto_aceleradas]
    presupuesto_usado = sum(grafo.indice[eid].costo_aceleracion for eid in etapas_ordenadas)

    detalle_aceleradas = [
        {
            "id": eid,
            "nombre": grafo.indice[eid].nombre,
            "duracion_original": grafo.indice[eid].duracion_original,
            "costo": grafo.indice[eid].costo_aceleracion,
            "reduccion": grafo.indice[eid].reduccion_tiempo,
            "duracion_final": (
                grafo.indice[eid].duracion_original - grafo.indice[eid].reduccion_tiempo
            ),
        }
        for eid in etapas_ordenadas
    ]

    return ResultadoAceleracionDAG(
        metodo=metodo,
        duracion_critica_original=cpm_inicial_duracion,
        duracion_critica_final=cpm_final.duracion_critica,
        ahorro_logrado=cpm_inicial_duracion - cpm_final.duracion_critica,
        presupuesto_total=presupuesto,
        presupuesto_usado=presupuesto_usado,
        presupuesto_remanente=presupuesto - presupuesto_usado,
        etapas_aceleradas=etapas_ordenadas,
        detalle_etapas_aceleradas=detalle_aceleradas,
        vector_decision_binario=vector_binario,
        camino_critico_inicial=list(cpm_inicial_camino),
        camino_critico_final=cpm_final.camino_critico,
        tiempos_por_etapa_final=[t.a_diccionario() for t in cpm_final.tiempos_por_etapa],
        traza_iteraciones=traza,
        es_optimo_certificado=es_optimo_certificado,
        nodos_explorados=nodos_explorados,
        metricas={
            "n_etapas": grafo.n,
            "m_aristas": grafo.m,
            "es_cadena_en_serie": grafo.es_cadena_en_serie,
            **metricas_extra,
        },
    )


def _acelerar_cadena_por_dp(
    grafo: GrafoFlujo,
    presupuesto: int,
) -> ResultadoAceleracionDAG:
    """
    Resuelve de forma exacta el caso particular en que el DAG es una cadena en serie
    delegando en la programación dinámica de Mochila 0/1 en Theta(n * B).
    """
    cpm_inicial = calcular_ruta_critica(grafo, incluir_traza=False)
    res_dp = calcular_aceleracion_optima_dp(etapas=grafo.etapas, presupuesto=presupuesto)
    elegidas = {
        grafo.ids_etapas[idx]
        for idx, bit in enumerate(res_dp.vector_decision_binario)
        if bit == 1
    }

    traza = [
        PasoAceleracionDAG(
            iteracion=1,
            criterio="delegacion_dp_cadena",
            duracion_critica_antes=cpm_inicial.duracion_critica,
            camino_critico_antes=cpm_inicial.camino_critico,
            etapas_criticas=cpm_inicial.etapas_criticas,
            candidatos_evaluados=res_dp.traza_decisiones,
            etapa_elegida=",".join(sorted(elegidas)) if elegidas else None,
            duracion_critica_despues=res_dp.duracion_final_total,
            presupuesto_restante=res_dp.presupuesto_remanente,
            motivo=(
                "El DAG es una cadena en serie (m = n - 1); toda etapa pertenece siempre "
                "al único camino crítico y la Mochila 0/1 DP certifica el óptimo exacto."
            ),
        )
    ]

    return _construir_resultado_final(
        grafo=grafo,
        presupuesto=presupuesto,
        metodo="dp_mochila_cadena",
        conjunto_aceleradas=elegidas,
        cpm_inicial_duracion=cpm_inicial.duracion_critica,
        cpm_inicial_camino=cpm_inicial.camino_critico,
        traza=traza,
        es_optimo_certificado=True,
        nodos_explorados=grafo.n * (presupuesto + 1),
        metricas_extra={"dimensiones_tabla_dp": res_dp.dimensiones_tabla_dp},
    )


def _comparar_candidato_heuristica(
    a: Tuple[int, int, int, str],
    b: Tuple[int, int, int, str],
) -> int:
    """
    Regla oficial de ordenamiento y desempate de la heurística para tuplas (idx, d_i, c_i, id):
        1. Mayor razón d_i / c_i exacta (aritmética entera d_a * c_b vs d_b * c_a; c_i == 0 con d_i > 0 va primero).
        2. Mayor reducción d_i.
        3. Menor índice de etapa (posición 0..n-1 en la entrada).
    """
    if a[2] == 0 and b[2] == 0:
        pass
    elif a[2] == 0:
        return -1
    elif b[2] == 0:
        return 1
    else:
        izq = a[1] * b[2]
        der = b[1] * a[2]
        if izq != der:
            return -1 if izq > der else 1

    if a[1] != b[1]:
        return -1 if a[1] > b[1] else 1

    return a[0] - b[0]


def acelerar_dag_voraz(
    grafo: GrafoFlujo,
    presupuesto: int,
    incluir_traza: bool = True,
) -> ResultadoAceleracionDAG:
    """
    Heurística voraz para aceleración en DAG bajo presupuesto B con la regla exacta de la guía:
        - Ordena las etapas con d_i > 0 por mayor razón d_i / c_i; si empatan, mayor d_i
          y luego menor índice.
        - Selecciona vorazmente cada etapa cuyo costo c_i quepa en el presupuesto restante.
        - Calcula la duración final como la ruta más larga en Theta(n + m), tomando la
          ruta crítica lexicográficamente menor si hay empate.

    Complejidad temporal (con incluir_traza=False):
        1. CPM inicial: Theta(n + m).
        2. Ordenamiento de <= n etapas por razón exacta: O(n log n).
        3. Barrido voraz lineal: O(n).
        4. CPM final con ruta crítica lexicográficamente menor: Theta(n + m).
        Total: T(n, m) = O(n log n + n + m).
    """
    if presupuesto < 0:
        raise ValueError(f"El presupuesto no puede ser negativo: {presupuesto}.")

    cpm_inicial = calcular_ruta_critica(grafo, incluir_traza=False)
    if grafo.n == 0 or (presupuesto == 0 and all(e.costo_aceleracion > 0 for e in grafo.etapas)):
        return _construir_resultado_final(
            grafo=grafo,
            presupuesto=presupuesto,
            metodo="voraz_razon_dc",
            conjunto_aceleradas=set(),
            cpm_inicial_duracion=cpm_inicial.duracion_critica,
            cpm_inicial_camino=cpm_inicial.camino_critico,
            traza=[],
            es_optimo_certificado=False,
            nodos_explorados=1,
            metricas_extra={"iteraciones_voraces": 0, "evaluaciones_cpm": 2},
        )

    candidatas_tuplas: List[Tuple[int, int, int, str]] = []
    for idx, eid in enumerate(grafo.ids_etapas):
        et = grafo.indice[eid]
        if et.reduccion_tiempo > 0:
            candidatas_tuplas.append((idx, et.reduccion_tiempo, et.costo_aceleracion, eid))

    candidatas_tuplas.sort(key=cmp_to_key(_comparar_candidato_heuristica))

    elegidas_set: Set[str] = set()
    presupuesto_restante = presupuesto
    traza: List[PasoAceleracionDAG] = []
    evaluaciones_cpm = 1
    iteracion = 0

    candidatos_ordenados_info = [
        {
            "indice": idx,
            "id": eid,
            "costo": c_v,
            "reduccion": d_v,
            "razon_d_sobre_c": round(d_v / c_v, 6) if c_v > 0 else "inf",
        }
        for idx, d_v, c_v, eid in candidatas_tuplas
    ]

    for idx, d_v, c_v, vid in candidatas_tuplas:
        if c_v > presupuesto_restante:
            continue

        if incluir_traza:
            cpm_antes = calcular_ruta_critica(grafo, etapas_aceleradas=elegidas_set, incluir_traza=False)
            evaluaciones_cpm += 1

        elegidas_set.add(vid)
        presupuesto_restante -= c_v
        iteracion += 1

        if incluir_traza:
            cpm_despues = calcular_ruta_critica(grafo, etapas_aceleradas=elegidas_set, incluir_traza=False)
            evaluaciones_cpm += 1
            razon_txt = f"{d_v / c_v:.4f}" if c_v > 0 else "inf"
            traza.append(
                PasoAceleracionDAG(
                    iteracion=iteracion,
                    criterio="razon_d_sobre_c",
                    duracion_critica_antes=cpm_antes.duracion_critica,
                    camino_critico_antes=cpm_antes.camino_critico,
                    etapas_criticas=cpm_antes.etapas_criticas,
                    candidatos_evaluados=candidatos_ordenados_info if iteracion == 1 else [],
                    etapa_elegida=vid,
                    duracion_critica_despues=cpm_despues.duracion_critica,
                    presupuesto_restante=presupuesto_restante,
                    motivo=(
                        f"Elegida '{vid}' (índice {idx}) con d_i/c_i = {d_v}/{c_v} = {razon_txt}, "
                        f"d_i = {d_v}, costo = {c_v} <= presupuesto disponible."
                    ),
                )
            )

    evaluaciones_cpm += 1  # CPM final en _construir_resultado_final
    return _construir_resultado_final(
        grafo=grafo,
        presupuesto=presupuesto,
        metodo="voraz_razon_dc",
        conjunto_aceleradas=elegidas_set,
        cpm_inicial_duracion=cpm_inicial.duracion_critica,
        cpm_inicial_camino=cpm_inicial.camino_critico,
        traza=traza,
        es_optimo_certificado=False,
        nodos_explorados=evaluaciones_cpm,
        metricas_extra={
            "iteraciones_voraces": iteracion,
            "evaluaciones_cpm": evaluaciones_cpm,
        },
    )


def acelerar_dag_voraz_ruta_critica(
    grafo: GrafoFlujo,
    presupuesto: int,
    incluir_traza: bool = True,
) -> ResultadoAceleracionDAG:
    if presupuesto < 0:
        raise ValueError(f"El presupuesto no puede ser negativo: {presupuesto}.")

    cpm_inicial = calcular_ruta_critica(grafo, incluir_traza=False)
    if grafo.n == 0 or (presupuesto == 0 and all(e.costo_aceleracion > 0 for e in grafo.etapas)):
        return _construir_resultado_final(
            grafo=grafo,
            presupuesto=presupuesto,
            metodo="voraz_ruta_critica",
            conjunto_aceleradas=set(),
            cpm_inicial_duracion=cpm_inicial.duracion_critica,
            cpm_inicial_camino=cpm_inicial.camino_critico,
            traza=[],
            es_optimo_certificado=False,
            nodos_explorados=1,
            metricas_extra={"iteraciones_voraces": 0, "evaluaciones_cpm": 2},
        )

    cantidad_mitades = 2
    cantidad_planes = 2
    pos_etapa = {eid: idx for idx, eid in enumerate(grafo.ids_etapas)}
    punto_corte = grafo.n // cantidad_mitades
    mitades_etapas = [
        set(grafo.ids_etapas[:punto_corte]),
        set(grafo.ids_etapas[punto_corte:]),
    ]

    resultados_mitades: List[Tuple[int, int, Set[str]]] = []
    evaluaciones_cpm = 1
    iteraciones_totales = 0

    for etapas_mitad in mitades_etapas:
        planes_activos: List[Set[str]] = [set()]

        while True:
            planes_siguientes: List[Set[str]] = []
            hubo_avance = False

            for plan_actual in planes_activos:
                gasto_actual = sum(grafo.indice[eid].costo_aceleracion for eid in plan_actual)
                presupuesto_restante = presupuesto - gasto_actual
                cpm_actual = calcular_ruta_critica(
                    grafo=grafo,
                    etapas_aceleradas=plan_actual,
                    incluir_traza=False,
                )
                evaluaciones_cpm += 1

                candidatas = [
                    (
                        pos_etapa[vid],
                        grafo.indice[vid].reduccion_tiempo,
                        grafo.indice[vid].costo_aceleracion,
                        vid,
                    )
                    for vid in cpm_actual.camino_critico
                    if vid in etapas_mitad
                    and vid not in plan_actual
                    and grafo.indice[vid].reduccion_tiempo > 0
                    and grafo.indice[vid].costo_aceleracion <= presupuesto_restante
                ]

                if not candidatas:
                    if plan_actual not in planes_siguientes:
                        planes_siguientes.append(plan_actual)
                    continue

                hubo_avance = True
                candidatas.sort(key=cmp_to_key(_comparar_candidato_heuristica))
                for _, _, _, vid_elegida in candidatas[:cantidad_planes]:
                    nuevo_plan = plan_actual | {vid_elegida}
                    if nuevo_plan not in planes_siguientes:
                        planes_siguientes.append(nuevo_plan)

            if not hubo_avance:
                break

            iteraciones_totales += 1
            planes_evaluados = []
            for plan_candidato in planes_siguientes:
                cpm_candidato = calcular_ruta_critica(
                    grafo=grafo,
                    etapas_aceleradas=plan_candidato,
                    incluir_traza=False,
                )
                evaluaciones_cpm += 1
                reduccion_acumulada = sum(
                    grafo.indice[eid].reduccion_tiempo for eid in plan_candidato
                )
                gasto_candidato = sum(
                    grafo.indice[eid].costo_aceleracion for eid in plan_candidato
                )
                planes_evaluados.append(
                    (
                        cpm_candidato.duracion_critica,
                        -reduccion_acumulada,
                        gasto_candidato,
                        plan_candidato,
                    )
                )

            planes_evaluados.sort(key=lambda item: (item[0], item[1], item[2]))
            planes_activos = [item[3] for item in planes_evaluados[:cantidad_planes]]

        plan_mitad = set(planes_activos[0])
        cpm_mitad = calcular_ruta_critica(
            grafo=grafo,
            etapas_aceleradas=plan_mitad,
            incluir_traza=False,
        )
        evaluaciones_cpm += 1
        duracion_mitad = cpm_mitad.duracion_critica
        gasto_mitad = sum(grafo.indice[eid].costo_aceleracion for eid in plan_mitad)

        for etapa_quitada in sorted(plan_mitad):
            gasto_sin_etapa = gasto_mitad - grafo.indice[etapa_quitada].costo_aceleracion
            for etapa_nueva in list(cpm_mitad.camino_critico):
                if etapa_nueva not in etapas_mitad or etapa_nueva in plan_mitad:
                    continue
                if grafo.indice[etapa_nueva].reduccion_tiempo <= 0:
                    continue
                nuevo_gasto = gasto_sin_etapa + grafo.indice[etapa_nueva].costo_aceleracion
                if nuevo_gasto > presupuesto:
                    continue

                plan_intercambio = (plan_mitad - {etapa_quitada}) | {etapa_nueva}
                cpm_intercambio = calcular_ruta_critica(
                    grafo=grafo,
                    etapas_aceleradas=plan_intercambio,
                    incluir_traza=False,
                )
                evaluaciones_cpm += 1
                if cpm_intercambio.duracion_critica < duracion_mitad:
                    plan_mitad = plan_intercambio
                    cpm_mitad = cpm_intercambio
                    duracion_mitad = cpm_intercambio.duracion_critica
                    gasto_mitad = nuevo_gasto
                    break

        resultados_mitades.append((duracion_mitad, gasto_mitad, plan_mitad))

    resultados_mitades.sort(key=lambda item: (item[0], item[1]))
    mejor_duracion_global, mejor_gasto_global, mejor_plan_global = resultados_mitades[0]

    traza: List[PasoAceleracionDAG] = []
    if incluir_traza and mejor_plan_global:
        etapas_ordenadas = [eid for eid in grafo.ids_etapas if eid in mejor_plan_global]
        traza.append(
            PasoAceleracionDAG(
                iteracion=iteraciones_totales,
                criterio="ruta_critica_razon_dc",
                duracion_critica_antes=cpm_inicial.duracion_critica,
                camino_critico_antes=cpm_inicial.camino_critico,
                etapas_criticas=cpm_inicial.etapas_criticas,
                candidatos_evaluados=[],
                etapa_elegida=",".join(etapas_ordenadas),
                duracion_critica_despues=mejor_duracion_global,
                presupuesto_restante=presupuesto - mejor_gasto_global,
                motivo=(
                    f"Elegidas {etapas_ordenadas} tras evaluar dos mitades, "
                    f"dos planes por razón d_i/c_i e intercambio en ruta crítica."
                ),
            )
        )

    evaluaciones_cpm += 1
    return _construir_resultado_final(
        grafo=grafo,
        presupuesto=presupuesto,
        metodo="voraz_ruta_critica",
        conjunto_aceleradas=mejor_plan_global,
        cpm_inicial_duracion=cpm_inicial.duracion_critica,
        cpm_inicial_camino=cpm_inicial.camino_critico,
        traza=traza,
        es_optimo_certificado=False,
        nodos_explorados=evaluaciones_cpm,
        metricas_extra={
            "iteraciones_voraces": iteraciones_totales,
            "evaluaciones_cpm": evaluaciones_cpm,
        },
    )


def _comparar_densidad_racional(a: Tuple[int, int, int], b: Tuple[int, int, int]) -> int:
    """
    Ordena tuplas (idx, d, c) con c > 0 en orden decreciente exacto de d / c
    usando aritmética entera pura (d_a * c_b vs d_b * c_a) sin error de punto flotante.
    """
    izq = a[1] * b[2]
    der = b[1] * a[2]
    if izq > der:
        return -1
    if izq < der:
        return 1
    return a[0] - b[0]


def acelerar_dag_exacto(
    grafo: GrafoFlujo,
    presupuesto: int,
    limite_nodos: int = 2_000_000,
    cota_inicial: Optional[ResultadoAceleracionDAG] = None,
) -> ResultadoAceleracionDAG:
    """
    Algoritmo exacto Branch & Bound para minimizar la duración crítica M(X) (y, en caso
    de empate en M(X), minimizar el costo invertido) sujeto a sum_{v in X} c_v <= B.

    Componentes formales:
        1. Reducción exacta de dominio en Theta(n + m):
           Sea M_todo el makespan acelerando simultáneamente todas las etapas con c_v <= B.
           Para toda asignación factible X se cumple M(X) >= M_todo. Además, la ruta más
           larga sin acelerar que pasa por v mide L_max(v) = M_normal - H_normal(v).
           Si d_v == 0, c_v > B, o L_max(v) <= M_todo, fijar x_v = 0 preserva al menos una
           solución óptima de mínimo costo; quedan n' <= n etapas relevantes.
        2. Cota superior inicial (incumbente): solución de acelerar_dag_voraz.
        3. Doble cota inferior admisible en cada nodo parcial (nivel k, presupuesto restante R):
           - Cota paralela M_opt: makespan cuando toda etapa no decidida con c_j <= R se
             acelera simultáneamente (ignora la restricción de suma de costos).
           - Cota de presupuesto en camino crítico: sea P el camino crítico bajo las
             decisiones actuales (sin acelerar las no decididas), de duración M_act.
             Cualquier extensión factible Y <= no_decididas cumple sum_{u in Y cap P} c_u <= R,
             por lo que el ahorro sobre P no supera floor(MochilaFraccionaria(P, R)) calculado
             con aritmética entera exacta. Luego M(X U Y) >= M_act - ahorro_frac_entero.
           Se poda la rama cuando cota_inf > mejor_M o (cota_inf == mejor_M y costo >= mejor_costo).

    Complejidad Temporal: O(2^{n'} * (n + m)) en el peor caso; retorna
    es_optimo_certificado = True ssi la búsqueda concluye sin agotar limite_nodos.
    """
    if presupuesto < 0:
        raise ValueError(f"El presupuesto no puede ser negativo: {presupuesto}.")
    if limite_nodos <= 0:
        raise ValueError("El parámetro 'limite_nodos' debe ser un entero positivo.")

    cpm_normal = calcular_ruta_critica(grafo, incluir_traza=False)
    if grafo.n == 0:
        return _construir_resultado_final(
            grafo=grafo,
            presupuesto=presupuesto,
            metodo="branch_and_bound",
            conjunto_aceleradas=set(),
            cpm_inicial_duracion=0,
            cpm_inicial_camino=[],
            traza=[],
            es_optimo_certificado=True,
            nodos_explorados=1,
            metricas_extra={"etapas_relevantes": 0, "limite_nodos": limite_nodos},
        )

    # Pre-indexación entera en orden topológico para evaluación CPM en arreglos planos
    n = grafo.n
    orden_topo = grafo.orden_topologico
    pos_topo = {vid: idx for idx, vid in enumerate(orden_topo)}

    t_arr = [grafo.indice[vid].duracion_original for vid in orden_topo]
    d_arr = [grafo.indice[vid].reduccion_tiempo for vid in orden_topo]
    c_arr = [grafo.indice[vid].costo_aceleracion for vid in orden_topo]
    preds_idx: List[List[int]] = [
        [pos_topo[u] for u in grafo.predecesores[vid]] for vid in orden_topo
    ]

    # Evaluación de M_todo (todas las etapas individualmente pagables aceleradas)
    asequibles_ids = {
        vid for vid in orden_topo if grafo.indice[vid].costo_aceleracion <= presupuesto
    }
    cpm_todo = calcular_ruta_critica(grafo, etapas_aceleradas=asequibles_ids, incluir_traza=False)
    m_todo = cpm_todo.duracion_critica
    m_normal = cpm_normal.duracion_critica
    holgura_normal = {t.etapa_id: t.holgura for t in cpm_normal.tiempos_por_etapa}

    # Etapas relevantes tras reducción de dominio exacta
    relevantes: List[int] = []
    fijas_gratis: List[int] = []
    for idx_t, vid in enumerate(orden_topo):
        if d_arr[idx_t] == 0 or c_arr[idx_t] > presupuesto:
            continue
        l_max_v = m_normal - holgura_normal[vid]
        if l_max_v <= m_todo:
            continue
        if c_arr[idx_t] == 0:
            # Costo 0 y reducción > 0: acelerar no incrementa el costo ni el makespan
            fijas_gratis.append(idx_t)
        else:
            relevantes.append(idx_t)

    # Ordenar variables de decisión por mayor reducción potencial (favorece hallar buenas cotas pronto)
    relevantes.sort(key=lambda idx_t: (-d_arr[idx_t], d_arr[idx_t] / c_arr[idx_t], orden_topo[idx_t]))
    num_rel = len(relevantes)

    # Posición en 'relevantes' para saber en O(1) si un vértice topológico aún no fue decidido
    pos_en_rel = [-1] * n
    for pos_r, idx_t in enumerate(relevantes):
        pos_en_rel[idx_t] = pos_r

    # Incumbente inicial a partir del algoritmo voraz
    voraz_base = cota_inicial if cota_inicial is not None else acelerar_dag_voraz(grafo, presupuesto)
    mejor_makespan = voraz_base.duracion_critica_final
    mejor_costo = voraz_base.presupuesto_usado
    mejor_conjunto: Set[int] = {pos_topo[vid] for vid in voraz_base.etapas_aceleradas}

    # También evaluar el estado base con solo las etapas gratuitas relevantes activadas
    tau_actual = list(t_arr)
    seleccion_actual: Set[int] = set(fijas_gratis)
    for idx_t in fijas_gratis:
        tau_actual[idx_t] = t_arr[idx_t] - d_arr[idx_t]

    def _evaluar_cpm_plano(pesos: List[int]) -> Tuple[int, List[int]]:
        """Retorna (makespan, indices_topo_de_un_camino_critico) en Theta(n + m)."""
        ef = [0] * n
        pred_c = [-1] * n
        m_val = -1
        fin_v = 0
        for v in range(n):
            mejor_ef = 0
            mejor_u = -1
            for u in preds_idx[v]:
                ef_u = ef[u]
                if ef_u > mejor_ef or (mejor_u == -1 and ef_u == 0):
                    mejor_ef = ef_u
                    mejor_u = u
            ef_v = mejor_ef + pesos[v]
            ef[v] = ef_v
            pred_c[v] = mejor_u
            if ef_v > m_val:
                m_val = ef_v
                fin_v = v
        camino: List[int] = []
        cur = fin_v
        while cur != -1:
            camino.append(cur)
            cur = pred_c[cur]
        return m_val, camino

    def _solo_makespan_plano(pesos: List[int]) -> int:
        ef = [0] * n
        m_val = 0
        for v in range(n):
            mejor_ef = 0
            for u in preds_idx[v]:
                ef_u = ef[u]
                if ef_u > mejor_ef:
                    mejor_ef = ef_u
            ef_v = mejor_ef + pesos[v]
            ef[v] = ef_v
            if ef_v > m_val:
                m_val = ef_v
        return m_val

    m_base_gratis, _ = _evaluar_cpm_plano(tau_actual)
    if m_base_gratis < mejor_makespan or (
        m_base_gratis == mejor_makespan and 0 < mejor_costo
    ):
        mejor_makespan = m_base_gratis
        mejor_costo = 0
        mejor_conjunto = set(seleccion_actual)

    nodos_explorados = 0
    agotado = False
    tau_opt_buffer = [0] * n

    # Pre-orden por densidad racional exacta para la cota de mochila fraccionaria
    orden_densidad = sorted(
        [(idx_t, d_arr[idx_t], c_arr[idx_t]) for idx_t in relevantes],
        key=cmp_to_key(_comparar_densidad_racional),
    )
    pos_densidad_por_topo = {tupla[0]: pos_d for pos_d, tupla in enumerate(orden_densidad)}

    def _cota_inferior(nivel: int, pres_restante: int) -> Tuple[int, int]:
        """
        Retorna (m_actual_sin_mas_aceleraciones, cota_inferior_admisible) para el subárbol.
        """
        m_act, camino_crit = _evaluar_cpm_plano(tau_actual)
        if pres_restante <= 0 or nivel >= num_rel:
            return m_act, m_act

        # 1. Cota paralela: acelerar toda etapa no decidida con c_j <= pres_restante
        for v in range(n):
            pr = pos_en_rel[v]
            if pr >= nivel and c_arr[v] <= pres_restante:
                tau_opt_buffer[v] = t_arr[v] - d_arr[v]
            else:
                tau_opt_buffer[v] = tau_actual[v]
        cota_paralela = _solo_makespan_plano(tau_opt_buffer)

        # 2. Cota presupuestal sobre el camino crítico actual (mochila fraccionaria entera exacta)
        candidatos_camino: List[Tuple[int, int, int]] = []
        for v in camino_crit:
            pr = pos_en_rel[v]
            if pr >= nivel and c_arr[v] <= pres_restante:
                candidatos_camino.append((pos_densidad_por_topo[v], d_arr[v], c_arr[v]))

        if not candidatos_camino:
            cota_camino = m_act
        else:
            candidatos_camino.sort(key=lambda x: x[0])
            rem = pres_restante
            ahorro_max_entero = 0
            for _, d_v, c_v in candidatos_camino:
                if c_v <= rem:
                    ahorro_max_entero += d_v
                    rem -= c_v
                    if rem == 0:
                        break
                else:
                    ahorro_max_entero += (rem * d_v) // c_v
                    break
            cota_camino = m_act - ahorro_max_entero

        return m_act, (cota_paralela if cota_paralela > cota_camino else cota_camino)

    def _dfs(nivel: int, costo_acum: int) -> None:
        nonlocal mejor_makespan, mejor_costo, mejor_conjunto, nodos_explorados, agotado
        if agotado:
            return
        nodos_explorados += 1
        if nodos_explorados > limite_nodos:
            agotado = True
            return

        pres_rest = presupuesto - costo_acum
        m_act, cota_inf = _cota_inferior(nivel, pres_rest)

        # Actualizar incumbente con la solución factible actual (asumiendo x_j = 0 para j >= nivel)
        if m_act < mejor_makespan or (m_act == mejor_makespan and costo_acum < mejor_costo):
            mejor_makespan = m_act
            mejor_costo = costo_acum
            mejor_conjunto = set(seleccion_actual)

        # Poda por optimalidad (respetando desempate por menor costo)
        if cota_inf > mejor_makespan or (
            cota_inf == mejor_makespan and costo_acum >= mejor_costo
        ):
            return

        if nivel >= num_rel:
            return

        v_topo = relevantes[nivel]
        c_v = c_arr[v_topo]

        # Rama 1: acelerar v_topo (si cabe en el presupuesto restante)
        if c_v <= pres_rest:
            tau_actual[v_topo] = t_arr[v_topo] - d_arr[v_topo]
            seleccion_actual.add(v_topo)
            _dfs(nivel + 1, costo_acum + c_v)
            seleccion_actual.remove(v_topo)
            tau_actual[v_topo] = t_arr[v_topo]
            if agotado:
                return

        # Rama 2: no acelerar v_topo
        _dfs(nivel + 1, costo_acum)

    _dfs(0, 0)

    # Limpieza final de etapas gratuitas que no contribuyan a mejor_makespan
    for idx_t in list(mejor_conjunto):
        if c_arr[idx_t] == 0:
            pesos_prueba = [
                (t_arr[v] - d_arr[v]) if (v in mejor_conjunto and v != idx_t) else t_arr[v]
                for v in range(n)
            ]
            if _solo_makespan_plano(pesos_prueba) == mejor_makespan:
                mejor_conjunto.remove(idx_t)

    elegidas_finales = {orden_topo[idx_t] for idx_t in mejor_conjunto}
    es_certificado = not agotado

    traza = [
        PasoAceleracionDAG(
            iteracion=1,
            criterio="branch_and_bound",
            duracion_critica_antes=cpm_normal.duracion_critica,
            camino_critico_antes=cpm_normal.camino_critico,
            etapas_criticas=cpm_normal.etapas_criticas,
            candidatos_evaluados=[
                {
                    "etapas_totales": n,
                    "etapas_relevantes_tras_reduccion": num_rel,
                    "cota_inicial_voraz": voraz_base.duracion_critica_final,
                    "cota_inferior_global_m_todo": m_todo,
                    "nodos_explorados": nodos_explorados,
                }
            ],
            etapa_elegida=",".join(sorted(elegidas_finales)) if elegidas_finales else None,
            duracion_critica_despues=mejor_makespan,
            presupuesto_restante=presupuesto - mejor_costo,
            motivo=(
                f"Búsqueda Branch & Bound {'certificó optimalidad global' if es_certificado else 'alcanzó el límite de nodos sin certificar optimalidad'} "
                f"explorando {nodos_explorados} nodo(s) sobre {num_rel} etapa(s) relevante(s)."
            ),
        )
    ]

    return _construir_resultado_final(
        grafo=grafo,
        presupuesto=presupuesto,
        metodo="branch_and_bound",
        conjunto_aceleradas=elegidas_finales,
        cpm_inicial_duracion=cpm_normal.duracion_critica,
        cpm_inicial_camino=cpm_normal.camino_critico,
        traza=traza,
        es_optimo_certificado=es_certificado,
        nodos_explorados=nodos_explorados,
        metricas_extra={
            "etapas_relevantes": num_rel,
            "cota_inicial_voraz": voraz_base.duracion_critica_final,
            "m_todo_asequible": m_todo,
            "limite_nodos": limite_nodos,
        },
    )


def acelerar_dag(
    grafo: GrafoFlujo,
    presupuesto: int,
    metodo: str = "auto",
    limite_nodos_bb: int = 2_000_000,
    umbral_exacto_relevantes: int = 25,
) -> ResultadoAceleracionDAG:
    """
    Punto de entrada unificado para la aceleración bajo presupuesto B sobre un DAG.

    Modos soportados en 'metodo':
        - 'auto': si el DAG es una cadena en serie, usa DP Mochila 0/1 exacta Theta(n * B);
                  en otro caso cuenta etapas relevantes y usa Branch & Bound exacto si
                  n' <= umbral_exacto_relevantes (respaldándose en el voraz si supera
                  limite_nodos_bb), o voraz iterativo para instancias mayores.
        - 'voraz': ejecuta acelerar_dag_voraz directamente en O(n log n + n + m).
        - 'voraz_critico': ejecuta acelerar_dag_voraz_ruta_critica en O(n * (n + m)).
        - 'exacto': ejecuta acelerar_dag_exacto (o DP Mochila si es cadena en serie).
        - 'bb': fuerza acelerar_dag_exacto incluso sobre cadenas (útil para validación cruzada).
    """
    modo = metodo.strip().lower()
    if modo not in {"auto", "voraz", "voraz_critico", "exacto", "bb"}:
        raise ValueError(
            f"Método de aceleración en DAG no reconocido: '{metodo}'. "
            "Use 'auto', 'voraz', 'voraz_critico', 'exacto' o 'bb'."
        )

    if modo == "voraz":
        return acelerar_dag_voraz(grafo, presupuesto)

    if modo == "voraz_critico":
        return acelerar_dag_voraz_ruta_critica(grafo, presupuesto)

    if modo == "bb":
        return acelerar_dag_exacto(grafo, presupuesto, limite_nodos=limite_nodos_bb)

    if grafo.es_cadena_en_serie:
        return _acelerar_cadena_por_dp(grafo, presupuesto)

    if modo == "exacto":
        return acelerar_dag_exacto(grafo, presupuesto, limite_nodos=limite_nodos_bb)

    # Modo 'auto' sobre DAG con ramificaciones paralelas
    candidatas_potenciales = sum(
        1
        for e in grafo.etapas
        if e.reduccion_tiempo > 0 and 0 < e.costo_aceleracion <= presupuesto
    )
    if candidatas_potenciales <= umbral_exacto_relevantes:
        cota_voraz = acelerar_dag_voraz(grafo, presupuesto)
        res_bb = acelerar_dag_exacto(
            grafo,
            presupuesto,
            limite_nodos=limite_nodos_bb,
            cota_inicial=cota_voraz,
        )
        return res_bb

    return acelerar_dag_voraz(grafo, presupuesto)
