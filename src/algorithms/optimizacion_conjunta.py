"""
Variante 2: optimización conjunta de aceleración y auditoría bajo un presupuesto único.

Problema:
    min_{X ⊆ V, Y ⊆ I} M(X)   s.a.   ∪_{j in Y} S_j = U   y   sum_{i in X} c_i + sum_{j in Y} w_j <= B_conj
    (opcional: sum_{i in X} c_i <= tope_aceleracion).

Propiedad clave (monotonía): M*(b), la duración crítica mínima con presupuesto de aceleración b,
es no creciente en b. Dada una cobertura Y, lo mejor es gastar b(Y) = floor(B_conj - w(Y))
(recortado por el tope). Por tanto la cobertura de MÍNIMO COSTO maximiza b y es óptima:
el problema conjunto se reduce a  Y* = Set Cover de costo mínimo (con tope B_conj)  +
X* = aceleración óptima con b* = floor(B_conj - w(Y*)).

Modos:
    exacto:     Y* por Branch & Bound; X* por DP Θ(n·b) si el flujo es cadena, o Branch & Bound en DAG.
                Certifica el óptimo global si ambos subproblemas terminan sin agotar límites.
    heuristico: tres voraces (cardinal, Chvátal, importancia) con poda de redundancia; en cadena una única
                tabla DP hasta el mayor remanente da el ahorro de cada reparto en O(1):
                T = O(n_aud·r² + n·B_conj); en DAG usa el voraz de ruta crítica:
                T = O(n_aud·r² + n²(n+m)).
    auto:       exacto si r <= 18, heurístico en otro caso.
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
from src.algorithms.auditoria_importancia import (
    podar_cobertura_redundante,
    seleccionar_cobertura_por_importancia,
)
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

    # ---------- Candidatos de auditoría por voraces (heurístico y comparativa) ----------
    def candidatos_voraces() -> List[Tuple[str, List[Interaccion], bool]]:
        salidas: List[Tuple[str, List[Interaccion], bool]] = []
        r1 = seleccionar_cobertura_voraz(universo, caso.interacciones)
        r2 = seleccionar_cobertura_ponderada(universo, caso.interacciones)
        r3 = seleccionar_cobertura_por_importancia(universo, caso.interacciones, caso.importancias)
        for nombre, res in (
            ("voraz_estandar", r1),
            ("voraz_costo_chvatal", r2),
            ("voraz_importancia", r3),
        ):
            objs = [por_id[i] for i in res.interacciones_seleccionadas]
            completa = res.es_cobertura_completa
            if completa:
                objs = podar_cobertura_redundante(universo, objs)
            salidas.append((nombre + "+poda", objs, completa))
        return salidas

    def evaluar_aceleracion_heuristica(
        b: int, tabla: Optional[List[List[int]]]
    ) -> Tuple[int, int, Optional[Any]]:
        """(duracion_final, presupuesto_usado, resultado_o_None) para un remanente b."""
        if es_cadena and tabla is not None:
            vector, _, usado = reconstruir_solucion_optima(grafo.etapas, b, tabla)
            return duracion_original - tabla[grafo.n][b], usado, None
        res = acelerar_dag_voraz(grafo, b)
        return res.duracion_critica_final, res.presupuesto_usado, res

    def evaluar_candidatos() -> List[Dict[str, Any]]:
        cands = candidatos_voraces()
        info: List[Dict[str, Any]] = []
        for nombre, objs, completa in cands:
            costo_aud = round(sum(it.costo for it in objs), 6)
            factible = completa and costo_aud <= b_conj + EPS
            info.append(
                {
                    "nombre": nombre, "objs": objs, "costo_aud": costo_aud,
                    "factible": factible, "b": remanente(costo_aud) if factible else 0,
                }
            )
        tabla = None
        if es_cadena:
            cap = max([c["b"] for c in info if c["factible"]], default=0)
            tabla = construir_tabla_dp(grafo.etapas, cap)  # una sola tabla, consultas O(1)
        for c in info:
            if c["factible"]:
                dur, usado, res = evaluar_aceleracion_heuristica(c["b"], tabla)
            else:
                dur, usado, res = duracion_original, 0, None
            c.update(duracion=dur, usado=usado, res=res)
        return info

    def a_reparto(c: Dict[str, Any]) -> EvaluacionRepartoConjunto:
        return EvaluacionRepartoConjunto(
            estrategia_auditoria=c["nombre"],
            costo_auditoria=c["costo_aud"],
            presupuesto_aceleracion_disponible=c["b"],
            presupuesto_aceleracion_usado=c["usado"],
            costo_conjunto_total=round(c["costo_aud"] + c["usado"], 6),
            duracion_critica_final=c["duracion"],
            ahorro_tiempo=duracion_original - c["duracion"],
            factible=c["factible"],
        )

    def infactible(motivo: str, comparativa: List[EvaluacionRepartoConjunto],
                   detalle_aud: Dict[str, Any], certificado: bool) -> ResultadoOptimizacionConjunta:
        return ResultadoOptimizacionConjunta(
            metodo=f"conjunto_{modo}", es_factible=False, es_optimo_certificado=certificado,
            presupuesto_conjunto_disponible=b_conj, tope_aceleracion=tope_aceleracion,
            costo_auditoria=0.0, costo_aceleracion=0, costo_conjunto_usado=0.0,
            presupuesto_conjunto_remanente=float(b_conj), duracion_original=duracion_original,
            duracion_final=duracion_original, ahorro_tiempo=0, etapas_aceleradas=[],
            interacciones_auditadas=[], es_cobertura_completa=False,
            comparativa_repartos=comparativa, detalle_aceleracion={}, detalle_auditoria=detalle_aud,
            motivo_decision=motivo,
        )

    # =============================== MODO EXACTO ===============================
    if modo == "exacto":
        cobertura = seleccionar_cobertura_exacta(
            universo, caso.interacciones, objetivo="costo", tope_costo=float(b_conj),
            limite_nodos=limite_nodos_bb,
        )
        comparativa: List[EvaluacionRepartoConjunto] = []
        info_h = evaluar_candidatos() if incluir_comparativa else []

        if not cobertura.es_factible:
            motivo = "No existe cobertura completa con costo <= presupuesto conjunto. " + cobertura.motivo
            if cobertura.es_optimo_certificado:
                sin_tope = seleccionar_cobertura_exacta(
                    universo, caso.interacciones, "costo", None, limite_nodos_bb
                )
                if sin_tope.es_factible:
                    motivo += f" Costo mínimo de cobertura = {sin_tope.costo_total} > {b_conj}."
            comparativa = [a_reparto(c) for c in info_h]
            return infactible(motivo, comparativa, cobertura.a_diccionario(),
                              cobertura.es_optimo_certificado)

        costo_aud = cobertura.costo_total
        b = remanente(costo_aud)
        res_acel = acelerar_dag(grafo, b, metodo="exacto", limite_nodos_bb=limite_nodos_bb)
        certificado = cobertura.es_optimo_certificado and res_acel.es_optimo_certificado
        comparativa.append(
            EvaluacionRepartoConjunto(
                estrategia_auditoria="exacto_costo_minimo",
                costo_auditoria=costo_aud, presupuesto_aceleracion_disponible=b,
                presupuesto_aceleracion_usado=res_acel.presupuesto_usado,
                costo_conjunto_total=round(costo_aud + res_acel.presupuesto_usado, 6),
                duracion_critica_final=res_acel.duracion_critica_final,
                ahorro_tiempo=duracion_original - res_acel.duracion_critica_final, factible=True,
            )
        )
        comparativa += [a_reparto(c) for c in info_h]
        usado_total = round(costo_aud + res_acel.presupuesto_usado, 6)
        return ResultadoOptimizacionConjunta(
            metodo="conjunto_exacto", es_factible=True, es_optimo_certificado=certificado,
            presupuesto_conjunto_disponible=b_conj, tope_aceleracion=tope_aceleracion,
            costo_auditoria=costo_aud, costo_aceleracion=res_acel.presupuesto_usado,
            costo_conjunto_usado=usado_total,
            presupuesto_conjunto_remanente=round(b_conj - usado_total, 6),
            duracion_original=duracion_original, duracion_final=res_acel.duracion_critica_final,
            ahorro_tiempo=duracion_original - res_acel.duracion_critica_final,
            etapas_aceleradas=list(res_acel.etapas_aceleradas),
            interacciones_auditadas=list(cobertura.interacciones_seleccionadas),
            es_cobertura_completa=True, comparativa_repartos=comparativa,
            detalle_aceleracion=res_acel.a_diccionario(), detalle_auditoria=cobertura.a_diccionario(),
            motivo_decision=(
                f"Cobertura de costo mínimo {costo_aud} deja b = {b} para acelerar "
                f"(M*(b) es monótona no creciente). Aceleración: {res_acel.metodo}."
                + ("" if certificado else " Optimalidad NO certificada (límite de nodos).")
            ),
        )

    # ============================== MODO HEURÍSTICO ==============================
    info = evaluar_candidatos()
    comparativa = [a_reparto(c) for c in info]
    factibles = [c for c in info if c["factible"]]
    if not factibles:
        return infactible(
            "Ningún voraz produjo una cobertura completa dentro del presupuesto conjunto "
            "(no implica infactibilidad real; use metodo='exacto' para decidirlo).",
            comparativa, {}, False,
        )
    mejor = min(factibles, key=lambda c: (c["duracion"], c["costo_aud"] + c["usado"], c["nombre"]))
    res_acel = mejor["res"]
    if res_acel is None:
        res_acel = acelerar_dag(grafo, mejor["b"], metodo="auto")
    usado_total = round(mejor["costo_aud"] + res_acel.presupuesto_usado, 6)
    objs = mejor["objs"]
    return ResultadoOptimizacionConjunta(
        metodo="conjunto_heuristico", es_factible=True, es_optimo_certificado=False,
        presupuesto_conjunto_disponible=b_conj, tope_aceleracion=tope_aceleracion,
        costo_auditoria=mejor["costo_aud"], costo_aceleracion=res_acel.presupuesto_usado,
        costo_conjunto_usado=usado_total,
        presupuesto_conjunto_remanente=round(b_conj - usado_total, 6),
        duracion_original=duracion_original, duracion_final=res_acel.duracion_critica_final,
        ahorro_tiempo=duracion_original - res_acel.duracion_critica_final,
        etapas_aceleradas=list(res_acel.etapas_aceleradas),
        interacciones_auditadas=[it.id for it in objs], es_cobertura_completa=True,
        comparativa_repartos=comparativa, detalle_aceleracion=res_acel.a_diccionario(),
        detalle_auditoria={
            "metodo": mejor["nombre"], "costo_total": mejor["costo_aud"],
            "interacciones_seleccionadas": [it.id for it in objs],
            "detalle_interacciones": [it.a_diccionario() for it in objs],
        },
        motivo_decision=(
            f"Mejor reparto entre {len(factibles)} cobertura(s) factible(s): '{mejor['nombre']}' "
            f"(costo {mejor['costo_aud']}, remanente de aceleración {mejor['b']}). Sin garantía de óptimo."
        ),
    )
