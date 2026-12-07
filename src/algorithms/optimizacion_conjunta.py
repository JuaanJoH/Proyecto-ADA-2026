"""
Variante 2: un solo presupuesto B para auditar y acelerar (optimización conjunta).

Problema:
    min_{X ⊆ V, Y ⊆ I} M(X)   s.a.   ∪_{j in Y} S_j = U   y   sum_{i in X} c_i + sum_{j in Y} w_j <= B
    (opcional: sum_{i in X} c_i <= tope_aceleracion).

Propiedad clave (monotonía): M*(b), la duración crítica mínima con presupuesto de aceleración b,
es no creciente en b. Dada una cobertura Y, el presupuesto restante para acelerar es
b(Y) = floor(B - w(Y)). Por tanto la cobertura de COSTO MÍNIMO Y* maximiza b* = floor(B - w(Y*))
y alcanza el óptimo global conjunto.

Con la última fila de la programación dinámica (DP[n][0..b*]), se consulta en O(1) la reducción
de tiempo lograda tanto con b* como con el remanente b_voraz que deja la cobertura voraz,
reportando exactamente cuánta reducción de tiempo se pierde si la cobertura la hace el voraz:
    Delta_reduccion = DP[n][b*] - DP[n][b_voraz].
"""

import math
from typing import Any, Dict, List, Optional, Tuple

from src.models.caso_prueba_entrada import CasoPruebaEntrada
from src.models.interaccion import Interaccion
from src.models.resultado_optimizacion_conjunta import (
    EvaluacionRepartoConjunto,
    ResultadoOptimizacionConjunta,
)
from src.algorithms.aceleracion_dag import acelerar_dag, acelerar_dag_voraz
from src.algorithms.aceleracion_dp import construir_tabla_dp, reconstruir_solucion_optima
from src.algorithms.auditoria_exacta import seleccionar_cobertura_exacta
from src.algorithms.auditoria_importancia import seleccionar_cobertura_por_importancia
from src.algorithms.auditoria_ponderada import seleccionar_cobertura_ponderada
from src.algorithms.auditoria_voraz import seleccionar_cobertura_voraz
from src.algorithms.ruta_critica_dag import calcular_ruta_critica

EPS = 1e-9
UMBRAL_R_EXACTO = 18


def _piso(valor: float) -> int:
    return int(math.floor(valor + EPS))


def optimizar_flujo_y_auditoria_conjunta(
    caso: CasoPruebaEntrada,
    presupuesto_conjunto: Optional[int] = None,
    metodo: str = "auto",
    tope_aceleracion: Optional[int] = None,
    limite_nodos_bb: int = 2_000_000,
    incluir_comparativa: bool = True,
) -> ResultadoOptimizacionConjunta:
    b_conj = presupuesto_conjunto if presupuesto_conjunto is not None else caso.presupuesto_conjunto
    if b_conj is None:
        raise ValueError("No hay presupuesto conjunto: indíquelo en el caso o como parámetro.")
    if b_conj < 0:
        raise ValueError("El presupuesto conjunto no puede ser negativo.")
    if tope_aceleracion is not None and tope_aceleracion < 0:
        raise ValueError("tope_aceleracion no puede ser negativo.")
    modo = metodo.strip().lower()
    if modo not in ("auto", "exacto", "heuristico"):
        raise ValueError("metodo debe ser 'auto', 'exacto' o 'heuristico'.")
    if modo == "auto":
        modo = "exacto" if len(caso.universo_riesgos) <= UMBRAL_R_EXACTO else "heuristico"

    grafo = caso.grafo
    es_cadena = grafo.es_cadena_en_serie
    duracion_original = calcular_ruta_critica(grafo, incluir_traza=False).duracion_critica
    por_id = {it.id: it for it in caso.interacciones}
    universo = caso.universo_riesgos

    def remanente(costo_aud: float) -> int:
        b = _piso(b_conj - costo_aud)
        if tope_aceleracion is not None:
            b = min(b, tope_aceleracion)
        return max(b, 0)

    # ---------- Coberturas voraces puras (sin poda artificial) ----------
    def candidatos_voraces() -> List[Tuple[str, List[Interaccion], bool]]:
        salidas: List[Tuple[str, List[Interaccion], bool]] = []
        r_pond = seleccionar_cobertura_ponderada(universo, caso.interacciones)
        r_est = seleccionar_cobertura_voraz(universo, caso.interacciones)
        r_imp = seleccionar_cobertura_por_importancia(
            universo, caso.interacciones, caso.importancias
        )
        for nombre, res in (
            ("voraz_ponderado_costo", r_pond),
            ("voraz_estandar_cardinal", r_est),
            ("voraz_importancia", r_imp),
        ):
            objs = [por_id[i] for i in res.interacciones_seleccionadas]
            salidas.append((nombre, objs, res.es_cobertura_completa))
        return salidas

    def evaluar_con_tabla(
        cands_raw: List[Tuple[str, List[Interaccion], bool]],
        tabla_compartida: Optional[List[List[int]]] = None,
        usar_exacto_dag: bool = False,
    ) -> Tuple[List[Dict[str, Any]], Optional[List[List[int]]]]:
        info: List[Dict[str, Any]] = []
        for nombre, objs, completa in cands_raw:
            costo_aud = round(sum(it.costo for it in objs), 6)
            factible = completa and costo_aud <= b_conj + EPS
            info.append(
                {
                    "nombre": nombre,
                    "objs": objs,
                    "costo_aud": costo_aud,
                    "factible": factible,
                    "b": remanente(costo_aud) if factible else 0,
                }
            )

        tabla = tabla_compartida
        if es_cadena and tabla is None:
            cap = max([c["b"] for c in info if c["factible"]], default=0)
            tabla = construir_tabla_dp(grafo.etapas, cap)

        for c in info:
            if not c["factible"]:
                c.update(duracion=duracion_original, ahorro=0, usado=0, etapas=[], res=None)
                continue
            b_disp = c["b"]
            if es_cadena and tabla is not None:
                ahorro = tabla[grafo.n][b_disp]  # Lectura O(1) en la última fila de la DP
                vec, _, usado = reconstruir_solucion_optima(grafo.etapas, b_disp, tabla)
                etapas_sel = [grafo.ids_etapas[idx] for idx, bit in enumerate(vec) if bit == 1]
                c.update(
                    duracion=duracion_original - ahorro,
                    ahorro=ahorro,
                    usado=usado,
                    etapas=etapas_sel,
                    res=None,
                )
            else:
                res_dag = (
                    acelerar_dag(grafo, b_disp, metodo="exacto", limite_nodos_bb=limite_nodos_bb)
                    if usar_exacto_dag
                    else acelerar_dag_voraz(grafo, b_disp)
                )
                c.update(
                    duracion=res_dag.duracion_critica_final,
                    ahorro=duracion_original - res_dag.duracion_critica_final,
                    usado=res_dag.presupuesto_usado,
                    etapas=list(res_dag.etapas_aceleradas),
                    res=res_dag,
                )
        return info, tabla

    def a_reparto(c: Dict[str, Any], ahorro_ref: Optional[int] = None) -> EvaluacionRepartoConjunto:
        perdida = (ahorro_ref - c["ahorro"]) if ahorro_ref is not None else None
        return EvaluacionRepartoConjunto(
            estrategia_auditoria=c["nombre"],
            costo_auditoria=c["costo_aud"],
            presupuesto_aceleracion_disponible=c["b"],
            presupuesto_aceleracion_usado=c["usado"],
            costo_conjunto_total=round(c["costo_aud"] + c["usado"], 6),
            duracion_critica_final=c["duracion"],
            ahorro_tiempo=c["ahorro"],
            factible=c["factible"],
            perdida_reduccion_tiempo_vs_optimo=perdida,
            interacciones_seleccionadas=[it.id for it in c["objs"]],
            etapas_aceleradas=list(c["etapas"]),
        )

    def infactible(
        motivo: str,
        comparativa: List[EvaluacionRepartoConjunto],
        detalle_aud: Dict[str, Any],
        certificado: bool,
    ) -> ResultadoOptimizacionConjunta:
        return ResultadoOptimizacionConjunta(
            metodo=f"conjunto_{modo}",
            es_factible=False,
            es_optimo_certificado=certificado,
            presupuesto_conjunto_disponible=b_conj,
            tope_aceleracion=tope_aceleracion,
            costo_auditoria=0.0,
            costo_aceleracion=0,
            costo_conjunto_usado=0.0,
            presupuesto_conjunto_remanente=float(b_conj),
            duracion_original=duracion_original,
            duracion_final=duracion_original,
            ahorro_tiempo=0,
            etapas_aceleradas=[],
            interacciones_auditadas=[],
            es_cobertura_completa=False,
            comparativa_repartos=comparativa,
            detalle_aceleracion={},
            detalle_auditoria=detalle_aud,
            motivo_decision=motivo,
        )

    # =============================== MODO EXACTO ===============================
    if modo == "exacto":
        cobertura = seleccionar_cobertura_exacta(
            universo,
            caso.interacciones,
            objetivo="costo",
            tope_costo=float(b_conj),
            limite_nodos=limite_nodos_bb,
        )

        if not cobertura.es_factible:
            motivo = "No existe cobertura completa con costo <= presupuesto conjunto. " + cobertura.motivo
            if cobertura.es_optimo_certificado:
                sin_tope = seleccionar_cobertura_exacta(
                    universo, caso.interacciones, "costo", None, limite_nodos_bb
                )
                if sin_tope.es_factible:
                    motivo += f" Costo mínimo de cobertura = {sin_tope.costo_total} > {b_conj}."
            info_h, _ = evaluar_con_tabla(candidatos_voraces()) if incluir_comparativa else ([], None)
            comparativa_inf = [a_reparto(c) for c in info_h]
            return infactible(
                motivo, comparativa_inf, cobertura.a_diccionario(), cobertura.es_optimo_certificado
            )

        costo_aud = cobertura.costo_total
        b_opt = remanente(costo_aud)
        cands_h = candidatos_voraces() if incluir_comparativa else []
        max_b_voraz = max(
            (
                remanente(round(sum(it.costo for it in objs), 6))
                for _, objs, comp in cands_h
                if comp and sum(it.costo for it in objs) <= b_conj + EPS
            ),
            default=0,
        )
        cap_dp = max(b_opt, max_b_voraz)

        # Una única tabla DP en cadena hasta cap_dp = max(b_opt, b_voraces) para leer la última fila
        tabla_unica: Optional[List[List[int]]] = None
        ultima_fila: Optional[List[int]] = None
        if es_cadena:
            tabla_unica = construir_tabla_dp(grafo.etapas, cap_dp)
            ultima_fila = list(tabla_unica[grafo.n][: b_opt + 1])
            ahorro_opt = tabla_unica[grafo.n][b_opt]
            vec_opt, traza_opt, usado_acel = reconstruir_solucion_optima(
                grafo.etapas, b_opt, tabla_unica
            )
            etapas_acel_opt = [
                grafo.ids_etapas[idx] for idx, bit in enumerate(vec_opt) if bit == 1
            ]
            duracion_final_opt = duracion_original - ahorro_opt
            certificado_acel = True
            detalle_acel = {
                "metodo": "dp_mochila_cadena",
                "duracion_critica_original": duracion_original,
                "duracion_critica_final": duracion_final_opt,
                "ahorro_logrado": ahorro_opt,
                "presupuesto_total": b_opt,
                "presupuesto_usado": usado_acel,
                "presupuesto_remanente": b_opt - usado_acel,
                "etapas_aceleradas": etapas_acel_opt,
                "vector_decision_binario": vec_opt,
                "dimensiones_tabla_dp": {
                    "filas": grafo.n + 1,
                    "columnas": cap_dp + 1,
                },
                "traza_decisiones": traza_opt,
                "es_optimo_certificado": True,
            }
        else:
            res_acel = acelerar_dag(grafo, b_opt, metodo="exacto", limite_nodos_bb=limite_nodos_bb)
            ahorro_opt = duracion_original - res_acel.duracion_critica_final
            usado_acel = res_acel.presupuesto_usado
            etapas_acel_opt = list(res_acel.etapas_aceleradas)
            duracion_final_opt = res_acel.duracion_critica_final
            certificado_acel = res_acel.es_optimo_certificado
            detalle_acel = res_acel.a_diccionario()

        certificado = cobertura.es_optimo_certificado and certificado_acel

        comparativa: List[EvaluacionRepartoConjunto] = [
            EvaluacionRepartoConjunto(
                estrategia_auditoria="exacto_costo_minimo",
                costo_auditoria=costo_aud,
                presupuesto_aceleracion_disponible=b_opt,
                presupuesto_aceleracion_usado=usado_acel,
                costo_conjunto_total=round(costo_aud + usado_acel, 6),
                duracion_critica_final=duracion_final_opt,
                ahorro_tiempo=ahorro_opt,
                factible=True,
                perdida_reduccion_tiempo_vs_optimo=0,
                interacciones_seleccionadas=list(cobertura.interacciones_seleccionadas),
                etapas_aceleradas=etapas_acel_opt,
            )
        ]

        perdida_pond: Optional[int] = None
        perdida_est: Optional[int] = None
        if incluir_comparativa:
            info_h, _ = evaluar_con_tabla(
                cands_h,
                tabla_compartida=tabla_unica,
                usar_exacto_dag=True,
            )
            for c in info_h:
                rep = a_reparto(c, ahorro_ref=ahorro_opt)
                comparativa.append(rep)
                if c["nombre"] == "voraz_ponderado_costo":
                    perdida_pond = rep.perdida_reduccion_tiempo_vs_optimo
                elif c["nombre"] == "voraz_estandar_cardinal":
                    perdida_est = rep.perdida_reduccion_tiempo_vs_optimo

        usado_total = round(costo_aud + usado_acel, 6)
        nota_perdida = ""
        if perdida_pond is not None:
            origen_lectura = "leída en última fila DP" if es_cadena else "evaluada sobre el DAG"
            nota_perdida = (
                f" Pérdida de reducción de tiempo si audita el voraz ({origen_lectura}): "
                f"{perdida_pond} u (voraz ponderado) / {perdida_est} u (voraz estándar)."
            )
        return ResultadoOptimizacionConjunta(
            metodo="conjunto_exacto",
            es_factible=True,
            es_optimo_certificado=certificado,
            presupuesto_conjunto_disponible=b_conj,
            tope_aceleracion=tope_aceleracion,
            costo_auditoria=costo_aud,
            costo_aceleracion=usado_acel,
            costo_conjunto_usado=usado_total,
            presupuesto_conjunto_remanente=round(b_conj - usado_total, 6),
            duracion_original=duracion_original,
            duracion_final=duracion_final_opt,
            ahorro_tiempo=ahorro_opt,
            etapas_aceleradas=etapas_acel_opt,
            interacciones_auditadas=list(cobertura.interacciones_seleccionadas),
            es_cobertura_completa=True,
            comparativa_repartos=comparativa,
            detalle_aceleracion=detalle_acel,
            detalle_auditoria=cobertura.a_diccionario(),
            motivo_decision=(
                f"Cobertura de costo mínimo {costo_aud} deja b* = {b_opt} para la mochila "
                f"(ahorro óptimo = {ahorro_opt}).{nota_perdida}"
                + ("" if certificado else " Optimalidad NO certificada (límite de nodos).")
            ),
            ultima_fila_dp=ultima_fila,
            perdida_reduccion_voraz_ponderado=perdida_pond,
            perdida_reduccion_voraz_estandar=perdida_est,
        )

    # ============================== MODO HEURÍSTICO ==============================
    info, tabla_h = evaluar_con_tabla(candidatos_voraces())
    factibles = [c for c in info if c["factible"]]
    if not factibles:
        comparativa_h = [a_reparto(c) for c in info]
        return infactible(
            "Ningún voraz produjo una cobertura completa dentro del presupuesto conjunto "
            "(no implica infactibilidad real; use metodo='exacto' para decidirlo).",
            comparativa_h,
            {},
            False,
        )
    mejor = min(factibles, key=lambda c: (c["duracion"], c["costo_aud"] + c["usado"], c["nombre"]))
    res_acel = mejor["res"]
    if res_acel is None:
        res_acel = acelerar_dag(grafo, mejor["b"], metodo="auto")

    objs = list(mejor["objs"])
    costo_auditoria = mejor["costo_aud"]
    presupuesto_aceleracion = mejor["b"]
    etapas_elegidas = list(res_acel.etapas_aceleradas)
    costo_aceleracion = res_acel.presupuesto_usado
    duracion_actual = res_acel.duracion_critica_final
    detalle_aceleracion = res_acel.a_diccionario()
    universo_objetivo = set(universo)

    for pos in range(len(objs)):
        for candidata in caso.interacciones:
            if any(it.id == candidata.id for it in objs):
                continue
            etapas_ocupadas = {
                it.etapa_id for idx, it in enumerate(objs) if idx != pos and it.etapa_id is not None
            }
            if candidata.etapa_id in etapas_ocupadas:
                continue
            nuevas_interacciones = list(objs)
            nuevas_interacciones[pos] = candidata
            nuevo_costo_aud = sum(it.costo for it in nuevas_interacciones)
            if nuevo_costo_aud >= costo_auditoria:
                continue
            riesgos_cubiertos = set().union(*(it.riesgos_cubiertos for it in nuevas_interacciones))
            if not universo_objetivo.issubset(riesgos_cubiertos):
                continue
            nuevo_presupuesto_acel = remanente(nuevo_costo_aud)
            metodo_acel = "auto" if es_cadena else "voraz"
            nueva_acel = acelerar_dag(grafo, nuevo_presupuesto_acel, metodo=metodo_acel)
            if nueva_acel.duracion_critica_final < duracion_actual:
                objs = nuevas_interacciones
                costo_auditoria = nuevo_costo_aud
                presupuesto_aceleracion = nuevo_presupuesto_acel
                etapas_elegidas = list(nueva_acel.etapas_aceleradas)
                costo_aceleracion = nueva_acel.presupuesto_usado
                duracion_actual = nueva_acel.duracion_critica_final
                detalle_aceleracion = nueva_acel.a_diccionario()

    for pos in range(len(etapas_elegidas)):
        for etapa_entrante in grafo.ids_etapas:
            if etapa_entrante in etapas_elegidas:
                continue
            etapa_saliente = etapas_elegidas[pos]
            nuevo_costo_acel = (
                costo_aceleracion
                - grafo.indice[etapa_saliente].costo_aceleracion
                + grafo.indice[etapa_entrante].costo_aceleracion
            )
            if nuevo_costo_acel > presupuesto_aceleracion:
                continue
            nuevas_etapas = list(etapas_elegidas)
            nuevas_etapas[pos] = etapa_entrante
            nueva_duracion = calcular_ruta_critica(
                grafo, set(nuevas_etapas), incluir_traza=False
            ).duracion_critica
            if nueva_duracion < duracion_actual:
                etapas_elegidas = nuevas_etapas
                costo_aceleracion = nuevo_costo_acel
                duracion_actual = nueva_duracion

    etapas_elegidas = [eid for eid in grafo.ids_etapas if eid in set(etapas_elegidas)]
    mejor_ahorro = duracion_original - duracion_actual
    mejor.update(
        objs=objs,
        costo_aud=costo_auditoria,
        b=presupuesto_aceleracion,
        duracion=duracion_actual,
        ahorro=mejor_ahorro,
        usado=costo_aceleracion,
        etapas=etapas_elegidas,
    )
    comparativa_h = [a_reparto(c, ahorro_ref=mejor_ahorro) for c in info]
    usado_total = round(mejor["costo_aud"] + costo_aceleracion, 6)
    ultima_fila_h = list(tabla_h[grafo.n]) if (es_cadena and tabla_h is not None) else None
    return ResultadoOptimizacionConjunta(
        metodo="conjunto_heuristico",
        es_factible=True,
        es_optimo_certificado=False,
        presupuesto_conjunto_disponible=b_conj,
        tope_aceleracion=tope_aceleracion,
        costo_auditoria=mejor["costo_aud"],
        costo_aceleracion=costo_aceleracion,
        costo_conjunto_usado=usado_total,
        presupuesto_conjunto_remanente=round(b_conj - usado_total, 6),
        duracion_original=duracion_original,
        duracion_final=duracion_actual,
        ahorro_tiempo=mejor_ahorro,
        etapas_aceleradas=etapas_elegidas,
        interacciones_auditadas=[it.id for it in objs],
        es_cobertura_completa=True,
        comparativa_repartos=comparativa_h,
        detalle_aceleracion=detalle_aceleracion,
        detalle_auditoria={
            "metodo": mejor["nombre"],
            "costo_total": mejor["costo_aud"],
            "interacciones_seleccionadas": [it.id for it in objs],
            "detalle_interacciones": [it.a_diccionario() for it in objs],
        },
        motivo_decision=(
            f"Mejor reparto heurístico entre {len(factibles)} cobertura(s) factible(s): '{mejor['nombre']}' "
            f"(costo {mejor['costo_aud']}, remanente {mejor['b']}). Sin garantía de óptimo."
        ),
        ultima_fila_dp=ultima_fila_h,
    )
