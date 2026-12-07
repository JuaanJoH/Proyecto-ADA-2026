import argparse
import random
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional

from src.models.caso_prueba_entrada import CasoPruebaEntrada
from src.models.resultado_ejecucion_caso import ResultadoEjecucionCaso
from src.algorithms.aceleracion_dp import calcular_aceleracion_optima_dp
from src.algorithms.auditoria_voraz import seleccionar_cobertura_voraz
from src.algorithms.auditoria_ponderada import seleccionar_cobertura_ponderada
from src.algorithms.auditoria_exacta import seleccionar_cobertura_exacta
from src.algorithms.ruta_critica_dag import calcular_ruta_critica
from src.algorithms.aceleracion_dag import (
    acelerar_dag,
    acelerar_dag_voraz,
    acelerar_dag_voraz_ruta_critica,
    acelerar_dag_exacto,
)
from src.algorithms.auditoria_importancia import seleccionar_cobertura_por_importancia
from src.algorithms.optimizacion_conjunta import optimizar_flujo_y_auditoria_conjunta
from src.utils.io_handler import cargar_caso_prueba, guardar_resultado
from src.utils.timer import medir_tiempo

"""
Uso básico:
    python main.py --input data/casos/entrada_G3_mochila_20_nodos.json

Con traza paso a paso y comparación de métodos en DAG:
    python main.py --input data/casos/entrada_G3_dag_paralelo.json --metodo-dag todos --verbose
"""


def procesar_caso(
    caso: CasoPruebaEntrada,
    directorio_salida: Path,
    verbose: bool = False,
    metodo_dag: str = "auto",
    limite_bb: int = 2_000_000,
    metodo_conjunto: str = "auto",
    tope_aceleracion: Optional[int] = None,
    metodo_auditoria: str = "auto",
    seed: int = 2026,
) -> Path:
    random.seed(seed)
    tipo_flujo = (
        "Cadena en serie (inferida)"
        if caso.grafo.flujo_inferido
        else ("Cadena en serie (explícita)" if caso.grafo.es_cadena_en_serie else "DAG general con ramas paralelas")
    )
    print(f"\n{'='*75}")
    print(f" EJECUTANDO CASO: {caso.id_caso} - {caso.descripcion}")
    print(f"{'='*75}")
    print(
        f" • Etapas (n): {caso.grafo.n} | Aristas (m): {caso.grafo.m} ({tipo_flujo}) "
        f"| Presupuesto B: {caso.presupuesto_aceleracion} | Semilla fija: {seed}"
    )
    print(
        f" • Universo de Riesgos (r): {len(caso.universo_riesgos)} "
        f"| Interacciones candidatas: {len(caso.interacciones)}"
    )

    # 1. PARTE 1: Aceleración Óptima de Cadena en Serie (DP Mochila 0/1)
    with medir_tiempo() as timer_dp:
        resultado_dp = calcular_aceleracion_optima_dp(
            etapas=caso.etapas,
            presupuesto=caso.presupuesto_aceleracion,
        )
    tiempo_dp = timer_dp["segundos"]

    # 2. PARTE 2: Cobertura Mínima de Auditoría (Voraz Estándar)
    with medir_tiempo() as timer_voraz:
        resultado_voraz = seleccionar_cobertura_voraz(
            universo_riesgos=caso.universo_riesgos,
            interacciones=caso.interacciones,
        )
    tiempo_voraz = timer_voraz["segundos"]

    # 3. VARIANTE 1 (Costo): Cobertura de Auditoría Ponderada por Costo (Chvátal 1979)
    with medir_tiempo() as timer_ponderada:
        resultado_ponderada = seleccionar_cobertura_ponderada(
            universo_riesgos=caso.universo_riesgos,
            interacciones=caso.interacciones,
        )
    tiempo_ponderada = timer_ponderada["segundos"]

    # 4. VARIANTE 3a: Ruta Crítica Inicial sobre el DAG en Theta(n + m)
    with medir_tiempo() as timer_cpm:
        resultado_cpm = calcular_ruta_critica(caso.grafo, incluir_traza=True)
    tiempo_cpm = timer_cpm["segundos"]

    # 5. VARIANTE 3b: Aceleración Bajo Presupuesto B sobre el DAG
    comparativa_dag: Dict[str, Any] = {}
    if metodo_dag == "todos":
        with medir_tiempo() as timer_dag_voraz:
            res_dag_voraz = acelerar_dag_voraz(caso.grafo, caso.presupuesto_aceleracion)
        with medir_tiempo() as timer_dag_vcrit:
            res_dag_vcrit = acelerar_dag_voraz_ruta_critica(
                caso.grafo, caso.presupuesto_aceleracion
            )
        with medir_tiempo() as timer_dag_exacto:
            res_dag_exacto = acelerar_dag(
                caso.grafo,
                caso.presupuesto_aceleracion,
                metodo="exacto",
                limite_nodos_bb=limite_bb,
            )
        tiempo_acel_dag = (
            timer_dag_voraz["segundos"]
            + timer_dag_vcrit["segundos"]
            + timer_dag_exacto["segundos"]
        )
        resultado_acel_dag = res_dag_exacto if res_dag_exacto.es_optimo_certificado else res_dag_voraz
        comparativa_dag = {
            "voraz": res_dag_voraz.a_diccionario(),
            "voraz_ruta_critica": res_dag_vcrit.a_diccionario(),
            "exacto": res_dag_exacto.a_diccionario(),
            "tiempo_voraz_segundos": round(timer_dag_voraz["segundos"], 8),
            "tiempo_voraz_ruta_critica_segundos": round(timer_dag_vcrit["segundos"], 8),
            "tiempo_exacto_segundos": round(timer_dag_exacto["segundos"], 8),
        }
    else:
        with medir_tiempo() as timer_dag:
            resultado_acel_dag = acelerar_dag(
                grafo=caso.grafo,
                presupuesto=caso.presupuesto_aceleracion,
                metodo=metodo_dag,
                limite_nodos_bb=limite_bb,
            )
        tiempo_acel_dag = timer_dag["segundos"]

    # 6. VARIANTE 1: Cobertura ponderada por IMPORTANCIA de categorías de riesgo
    with medir_tiempo() as timer_imp:
        resultado_imp = seleccionar_cobertura_por_importancia(
            universo_riesgos=caso.universo_riesgos,
            interacciones=caso.interacciones,
            importancias=caso.importancias,
        )
    tiempo_imp = timer_imp["segundos"]

    # 6b. AUDITORÍA EXACTA EN COSTO (Branch & Bound) para certificar OPT y cotas armónicas
    resultado_aud_exacta = None
    payload_aud_exacta: Optional[Dict[str, Any]] = None
    tiempo_aud_exacta = 0.0
    ejecutar_exacta = metodo_auditoria == "exacto" or (
        metodo_auditoria == "auto" and len(caso.universo_riesgos) <= 18
    )
    if ejecutar_exacta:
        with medir_tiempo() as timer_aud_exacta:
            resultado_aud_exacta = seleccionar_cobertura_exacta(
                universo_riesgos=caso.universo_riesgos,
                interacciones=caso.interacciones,
                objetivo="costo",
                limite_nodos=limite_bb,
            )
        tiempo_aud_exacta = timer_aud_exacta["segundos"]
        payload_aud_exacta = resultado_aud_exacta.a_diccionario()
        if resultado_aud_exacta.es_factible and resultado_aud_exacta.costo_total > 0:
            opt_c = resultado_aud_exacta.costo_total
            ratio_pond = (
                round(resultado_ponderada.costo_total / opt_c, 6)
                if resultado_ponderada.es_cobertura_completa
                else None
            )
            ratio_imp = (
                round(resultado_imp.costo_total / opt_c, 6)
                if resultado_imp.es_cobertura_completa
                else None
            )
            cota_hd = resultado_ponderada.cota_armonica_Hd
            cota_hr = resultado_imp.cota_armonica_clasica_Hr
            cota_imp = resultado_imp.cota_armonica_importancia_continua
            payload_aud_exacta["comparativa_cotas"] = {
                "opt_costo": opt_c,
                "ratio_ponderada_vs_opt": ratio_pond,
                "exceso_ponderada": (
                    round(resultado_ponderada.costo_total - opt_c, 6)
                    if resultado_ponderada.es_cobertura_completa
                    else None
                ),
                "tamano_max_conjunto_d": resultado_ponderada.tamano_max_conjunto_d,
                "cota_Hd": round(cota_hd, 6),
                "cumple_cota_Hd": (
                    bool(ratio_pond <= cota_hd + 1e-9) if ratio_pond is not None else None
                ),
                "cota_Hr": round(cota_hr, 6),
                "cumple_cota_Hr": (
                    bool(ratio_pond <= cota_hr + 1e-9) if ratio_pond is not None else None
                ),
                "ratio_importancia_vs_opt": ratio_imp,
                "cota_importancia_continua": round(cota_imp, 6),
                "cumple_cota_importancia": (
                    bool(ratio_imp <= cota_imp + 1e-9) if ratio_imp is not None else None
                ),
            }

    # 7. VARIANTE 2: Optimización conjunta (solo si el caso define presupuesto conjunto)
    resultado_conjunto = None
    tiempo_conjunto = 0.0
    if caso.presupuesto_conjunto is not None:
        with medir_tiempo() as timer_conj:
            resultado_conjunto = optimizar_flujo_y_auditoria_conjunta(
                caso,
                metodo=metodo_conjunto,
                tope_aceleracion=tope_aceleracion,
                limite_nodos_bb=limite_bb,
            )
        tiempo_conjunto = timer_conj["segundos"]

    tiempo_total = (
        tiempo_dp + tiempo_voraz + tiempo_ponderada + tiempo_cpm + tiempo_acel_dag
        + tiempo_imp + tiempo_aud_exacta + tiempo_conjunto
    )

    tiempos = {
        "aceleracion_dp_segundos": round(tiempo_dp, 8),
        "auditoria_voraz_segundos": round(tiempo_voraz, 8),
        "auditoria_ponderada_segundos": round(tiempo_ponderada, 8),
        "ruta_critica_dag_segundos": round(tiempo_cpm, 8),
        "aceleracion_dag_segundos": round(tiempo_acel_dag, 8),
        "auditoria_importancia_segundos": round(tiempo_imp, 8),
        "auditoria_exacta_segundos": round(tiempo_aud_exacta, 8),
        "optimizacion_conjunta_segundos": round(tiempo_conjunto, 8),
        "total_ejecucion_segundos": round(tiempo_total, 8),
    }

    payload_acel_dag = resultado_acel_dag.a_diccionario()
    if comparativa_dag:
        payload_acel_dag["comparativa_metodos"] = comparativa_dag

    resultado_integral = ResultadoEjecucionCaso(
        id_caso=caso.id_caso,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        tiempos_ejecucion_segundos=tiempos,
        aceleracion_dp=resultado_dp.a_diccionario(),
        auditoria_voraz=resultado_voraz.a_diccionario(),
        auditoria_ponderada=resultado_ponderada.a_diccionario(),
        ruta_critica_dag=resultado_cpm.a_diccionario(),
        aceleracion_dag=payload_acel_dag,
        auditoria_importancia=resultado_imp.a_diccionario(),
        auditoria_exacta=payload_aud_exacta,
        optimizacion_conjunta=resultado_conjunto.a_diccionario() if resultado_conjunto else None,
        seed=seed,
    )

    nombre_archivo_salida = f"{caso.id_caso}_resultado.json"
    ruta_salida = directorio_salida / nombre_archivo_salida
    guardar_resultado(resultado_integral, ruta_salida)

    # Imprimir resumen en consola
    nota_serie = "" if caso.grafo.es_cadena_en_serie else " [Nota: suma en serie; ver [5]-[6] para el DAG real]"
    print(f"\n [1] RESULTADOS ACELERACIÓN EN SERIE (DP MOCHILA 0/1){nota_serie}:")
    print(f"     - Duración Original (suma en serie): {resultado_dp.duracion_original_total} unidades")
    print(f"     - Ahorro Óptimo Máximo: {resultado_dp.ahorro_optimo} unidades")
    print(f"     - Duración Final Reducida: {resultado_dp.duracion_final_total} unidades")
    print(f"     - Presupuesto Invertido: {resultado_dp.presupuesto_usado} / {resultado_dp.presupuesto_total}")
    ids_aceleradas = [e["id"] for e in resultado_dp.etapas_aceleradas]
    print(f"     - Etapas Aceleradas ({len(ids_aceleradas)}): {ids_aceleradas}")
    print(f"     - Tiempo de cómputo DP: {tiempo_dp*1000:.4f} ms")

    print("\n [2] RESULTADOS AUDITORÍA VORAZ ESTÁNDAR (SET COVER):")
    print(f"     - Interacciones Seleccionadas ({resultado_voraz.cardinalidad_cobertura}): {resultado_voraz.interacciones_seleccionadas}")
    print(f"     - Costo Total Resultante: {resultado_voraz.costo_total:.2f}")
    print(f"     - Cobertura Completa del Universo: {'SÍ' if resultado_voraz.es_cobertura_completa else 'NO'}")
    print(f"     - Tiempo de cómputo Voraz: {tiempo_voraz*1000:.4f} ms")

    print("\n [3] RESULTADOS AUDITORÍA VORAZ PONDERADA POR COSTO (CHVÁTAL 1979 — PIEZA 1):")
    print(f"     - Interacciones Seleccionadas ({resultado_ponderada.cardinalidad_cobertura}): {resultado_ponderada.interacciones_seleccionadas}")
    print(f"     - Costo Total Resultante (heurístico): {resultado_ponderada.costo_total:.2f}")
    print(
        f"     - Cota armónica H(d) con d = {resultado_ponderada.tamano_max_conjunto_d}: "
        f"H({resultado_ponderada.tamano_max_conjunto_d}) = {resultado_ponderada.cota_armonica_Hd:.4f} "
        f"(H_r = {resultado_ponderada.cota_armonica_Hr:.4f})"
    )
    print(f"     - Cobertura Completa del Universo: {'SÍ' if resultado_ponderada.es_cobertura_completa else 'NO'}")
    print(f"     - Tiempo de cómputo Ponderada: {tiempo_ponderada*1000:.4f} ms")

    if caso.presupuesto_conjunto is not None:
        costo_acel_ref = resultado_acel_dag.presupuesto_usado
        costo_combinado_estandar = costo_acel_ref + resultado_voraz.costo_total
        costo_combinado_ponderado = costo_acel_ref + resultado_ponderada.costo_total
        print("\n [4] VERIFICACIÓN DE PRESUPUESTO CONJUNTO (ACELERACIÓN + AUDITORÍA):")
        print(f"     - Presupuesto Conjunto Disponible: {caso.presupuesto_conjunto}")
        print(
            f"     - Con Voraz Estándar: {costo_acel_ref} + {resultado_voraz.costo_total:.2f} = {costo_combinado_estandar:.2f} "
            f"[{'CUMPLE' if costo_combinado_estandar <= caso.presupuesto_conjunto else 'EXCEDE'}]"
        )
        print(
            f"     - Con Voraz Ponderada: {costo_acel_ref} + {resultado_ponderada.costo_total:.2f} = {costo_combinado_ponderado:.2f} "
            f"[{'CUMPLE' if costo_combinado_ponderado <= caso.presupuesto_conjunto else 'EXCEDE'}]"
        )

    print("\n [5] RUTA CRÍTICA INICIAL EN DAG (ORDEN TOPOLÓGICO + DP O(n + m)):")
    print(f"     - Duración Crítica (Makespan): {resultado_cpm.duracion_critica} unidades")
    print(f"     - Camino Crítico ({len(resultado_cpm.camino_critico)} etapas): {' -> '.join(resultado_cpm.camino_critico)}")
    print(f"     - Total Etapas con Holgura 0: {len(resultado_cpm.etapas_criticas)} / {caso.grafo.n}")
    print(f"     - Tiempo de cómputo CPM: {tiempo_cpm*1000:.4f} ms")

    print(f"\n [6] ACELERACIÓN BAJO PRESUPUESTO EN DAG (VARIANTE 3 — método: {resultado_acel_dag.metodo}):")
    print(
        f"     - Duración Crítica: {resultado_acel_dag.duracion_critica_original} -> "
        f"{resultado_acel_dag.duracion_critica_final} unidades (ahorro: {resultado_acel_dag.ahorro_logrado})"
    )
    print(
        f"     - Presupuesto Invertido: {resultado_acel_dag.presupuesto_usado} / "
        f"{resultado_acel_dag.presupuesto_total} (Óptimo certificado: {'SÍ' if resultado_acel_dag.es_optimo_certificado else 'NO'})"
    )
    print(f"     - Etapas Aceleradas ({len(resultado_acel_dag.etapas_aceleradas)}): {resultado_acel_dag.etapas_aceleradas}")
    print(f"     - Camino Crítico Final: {' -> '.join(resultado_acel_dag.camino_critico_final)}")
    if comparativa_dag:
        v_sel = comparativa_dag["voraz"]["etapas_aceleradas"]
        v_fin = comparativa_dag["voraz"]["duracion_critica_final"]
        v_cost = comparativa_dag["voraz"]["presupuesto_usado"]
        vc_sel = comparativa_dag["voraz_ruta_critica"]["etapas_aceleradas"]
        vc_fin = comparativa_dag["voraz_ruta_critica"]["duracion_critica_final"]
        vc_cost = comparativa_dag["voraz_ruta_critica"]["presupuesto_usado"]
        e_sel = comparativa_dag["exacto"]["etapas_aceleradas"]
        e_fin = comparativa_dag["exacto"]["duracion_critica_final"]
        e_cost = comparativa_dag["exacto"]["presupuesto_usado"]
        print(f"     - Heurística Voraz (d_i/c_i): {v_sel} -> duración {v_fin} u (costo {v_cost})")
        print(f"     - Voraz sobre Ruta Crítica:   {vc_sel} -> duración {vc_fin} u (costo {vc_cost})")
        print(f"     - Óptimo Exacto:              {e_sel} -> duración {e_fin} u (costo {e_cost})")
    print(f"     - Tiempo de cómputo Aceleración DAG: {tiempo_acel_dag*1000:.4f} ms")

    print("\n [7] AUDITORÍA PONDERADA POR IMPORTANCIA DE RIESGOS (VARIANTE 1):")
    print(f"     - Interacciones Seleccionadas ({resultado_imp.cardinalidad_cobertura}): {resultado_imp.interacciones_seleccionadas}")
    print(f"     - Costo Total: {resultado_imp.costo_total:.2f} | Importancia cubierta: {resultado_imp.importancia_cubierta}/{resultado_imp.importancia_total_universo}")
    print(
        f"     - Cotas sobre OPT: H_r = {resultado_imp.cota_armonica_clasica_Hr:.3f} | "
        f"1 + ln(P/p_min) = {resultado_imp.cota_armonica_importancia_continua:.3f} | "
        f"H_P (p enteras) = {resultado_imp.cota_armonica_importancia_discreta}"
    )
    print(f"     - Tiempo de cómputo Importancia: {tiempo_imp*1000:.4f} ms")

    if resultado_aud_exacta is not None:
        rae = resultado_aud_exacta
        print("\n [7b] AUDITORÍA EXACTA EN COSTO (BRANCH & BOUND — CERTIFICACIÓN OPT):")
        print(
            f"     - Interacciones Óptimas ({rae.cardinalidad_cobertura}): {rae.interacciones_seleccionadas} "
            f"| Óptimo certificado: {'SÍ' if rae.es_optimo_certificado else 'NO'} (nodos: {rae.nodos_explorados})"
        )
        print(f"     - Costo Mínimo Exacto (OPT): {rae.costo_total:.2f}")
        comp = payload_aud_exacta.get("comparativa_cotas") if payload_aud_exacta else None
        if comp and comp.get("ratio_ponderada_vs_opt") is not None:
            print(
                f"     - Voraz Ponderada vs. OPT: {resultado_ponderada.costo_total:.2f} / {rae.costo_total:.2f} "
                f"= {comp['ratio_ponderada_vs_opt']:.4f} <= H(d={comp['tamano_max_conjunto_d']}) = {comp['cota_Hd']:.4f} "
                f"[{'CUMPLE' if comp['cumple_cota_Hd'] else 'EXCEDE'}]"
            )
        print(f"     - Tiempo de cómputo Auditoría Exacta: {tiempo_aud_exacta*1000:.4f} ms")

    if resultado_conjunto is not None:
        rc = resultado_conjunto
        print(f"\n [8] OPTIMIZACIÓN CONJUNTA BAJO PRESUPUESTO GLOBAL (VARIANTE 2 — método: {rc.metodo}):")
        print(f"     - Presupuesto Conjunto: {rc.presupuesto_conjunto_disponible} | Factible: {'SÍ' if rc.es_factible else 'NO'} | Óptimo certificado: {'SÍ' if rc.es_optimo_certificado else 'NO'}")
        if rc.es_factible:
            print(f"     - Auditoría: costo {rc.costo_auditoria:.2f} -> {rc.interacciones_auditadas}")
            print(f"     - Aceleración: costo {rc.costo_aceleracion} -> {rc.etapas_aceleradas}")
            print(f"     - Gasto total: {rc.costo_conjunto_usado:.2f} / {rc.presupuesto_conjunto_disponible} (remanente {rc.presupuesto_conjunto_remanente:.2f})")
            print(f"     - Duración crítica: {rc.duracion_original} -> {rc.duracion_final} (reducción lograda: {rc.ahorro_tiempo})")
            if rc.perdida_reduccion_voraz_ponderado is not None:
                etiqueta_origen = "última fila DP" if rc.ultima_fila_dp is not None else "sobre DAG"
                print(
                    f"     - Pérdida de reducción si audita el voraz ({etiqueta_origen}): "
                    f"{rc.perdida_reduccion_voraz_ponderado} u (voraz ponderado) | "
                    f"{rc.perdida_reduccion_voraz_estandar} u (voraz estándar)"
                )
        print(f"     - Decisión: {rc.motivo_decision}")
        for rep in rc.comparativa_repartos:
            perd_txt = (
                f" pérdida_red={rep.perdida_reduccion_tiempo_vs_optimo:>2}"
                if rep.perdida_reduccion_tiempo_vs_optimo is not None
                else ""
            )
            print(
                f"       · {rep.estrategia_auditoria:<26} audit={rep.costo_auditoria:>6.2f} "
                f"b_acel={rep.presupuesto_aceleracion_disponible:>3} red={rep.ahorro_tiempo:>3} "
                f"M={rep.duracion_critica_final:>4}{perd_txt} "
                f"[{'factible' if rep.factible else 'infactible'}]"
            )
        print(f"     - Tiempo de cómputo Conjunta: {tiempo_conjunto*1000:.4f} ms")

    if verbose:
        print("\n [TRAZA DETALLADA: AUDITORÍA POR IMPORTANCIA]")
        for paso in resultado_imp.traza_paso_a_paso:
            print(
                f"   Paso {paso['iteracion']}: Elegida {paso['interaccion_elegida']} "
                f"(costo {paso.get('costo_interaccion')}, dP {paso.get('importancia_marginal')}, "
                f"ratio {paso.get('ratio_costo_importancia')}) -> Cubre {paso.get('riesgos_nuevos_cubiertos')}"
            )
        print("\n [TRAZA DETALLADA: ACELERACIÓN DP EN SERIE]")
        for paso in resultado_dp.traza_decisiones:
            estado = "ACELERADA" if paso["acelerada"] else "NORMAL"
            print(f"   Etapa {paso['etapa_id']} ({paso['nombre_etapa']}): [{estado}] - {paso['motivo_decision']}")

        print("\n [TRAZA DETALLADA: RUTA CRÍTICA CPM]")
        for p_cpm in resultado_cpm.traza_dp:
            print(
                f"   Paso {p_cpm.paso:02d}: {p_cpm.etapa_id} (tau={p_cpm.duracion_efectiva}) "
                f"pred={p_cpm.predecesor_elegido} -> ES={p_cpm.inicio_temprano}, EF={p_cpm.fin_temprano}"
            )

        if comparativa_dag:
            print("\n [TRAZA DETALLADA: HEURÍSTICA VORAZ EN DAG (d_i / c_i)]")
            traza_voraz_dag = comparativa_dag["voraz"].get("traza_iteraciones", [])
            if not traza_voraz_dag:
                print("   (Sin etapas acelerables dentro del presupuesto B)")
            for p_v in traza_voraz_dag:
                print(
                    f"   Iter {p_v['iteracion']} [{p_v['criterio']}]: elegida={p_v['etapa_elegida']} "
                    f"| M: {p_v['duracion_critica_antes']} -> {p_v['duracion_critica_despues']} "
                    f"| B_rest={p_v['presupuesto_restante']} | {p_v['motivo']}"
                )

        print("\n [TRAZA DETALLADA: ACELERACIÓN EN DAG]")
        for p_dag in resultado_acel_dag.traza_iteraciones:
            print(
                f"   Iter {p_dag.iteracion} [{p_dag.criterio}]: elegida={p_dag.etapa_elegida} "
                f"| M: {p_dag.duracion_critica_antes} -> {p_dag.duracion_critica_despues} "
                f"| B_rest={p_dag.presupuesto_restante} | {p_dag.motivo}"
            )

        print("\n [TRAZA DETALLADA: AUDITORÍA VORAZ ESTÁNDAR]")
        for paso in resultado_voraz.traza_paso_a_paso:
            print(
                f"   Paso {paso['iteracion']}: Elegida {paso['interaccion_elegida']} -> "
                f"Cubre {paso['riesgos_nuevos_cubiertos']} | Quedan: {len(paso['riesgos_restantes_por_cubrir'])} riesgos"
            )

        print("\n [TRAZA DETALLADA: AUDITORÍA VORAZ PONDERADA]")
        for paso in resultado_ponderada.traza_paso_a_paso:
            print(
                f"   Paso {paso['iteracion']}: Elegida {paso['interaccion_elegida']} "
                f"(costo {paso['costo_interaccion']}, ratio {paso['ratio_costo_efectividad']}) -> "
                f"Cubre {paso['riesgos_nuevos_cubiertos']}"
            )

    print(f"\n [OK] Resultado guardado exitosamente en: {ruta_salida}")
    return ruta_salida


def main() -> None:
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(
        description="Proyecto - Grupo 3 (Ruta): Optimización de Flujo en Serie/DAG y Auditoría."
    )
    parser.add_argument(
        "--input",
        "-i",
        type=str,
        required=True,
        help="Ruta al archivo JSON de entrada o a un directorio con casos de prueba.",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=str,
        default="data/resultados",
        help="Directorio donde se exportarán los archivos de resultados JSON (default: data/resultados).",
    )
    parser.add_argument(
        "--metodo-dag",
        type=str,
        choices=["auto", "voraz", "voraz_critico", "exacto", "bb", "todos"],
        default="auto",
        help="Estrategia para acelerar el flujo en DAG: auto, voraz, voraz_critico, exacto, bb o todos (default: auto).",
    )
    parser.add_argument(
        "--limite-bb",
        type=int,
        default=2_000_000,
        help="Límite máximo de nodos explorados en Branch & Bound (default: 2000000).",
    )
    parser.add_argument(
        "--metodo-conjunto",
        type=str,
        choices=["auto", "exacto", "heuristico"],
        default="auto",
        help="Estrategia de la optimización conjunta (default: auto).",
    )
    parser.add_argument(
        "--tope-aceleracion",
        type=int,
        default=None,
        help="Tope opcional de gasto en aceleración dentro del presupuesto conjunto (default: sin tope).",
    )
    parser.add_argument(
        "--metodo-auditoria",
        type=str,
        choices=["auto", "voraz", "exacto"],
        default="auto",
        help="Ejecución del solucionador exacto de auditoría para certificar OPT: auto (si r<=18), exacto o voraz (default: auto).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=2026,
        help="Semilla fija para reproducibilidad de cada caso de control (default: 2026).",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Imprime las trazas de decisiones paso a paso en consola.",
    )

    args = parser.parse_args()
    random.seed(args.seed)
    input_path = Path(args.input)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    archivos_json: List[Path] = []
    if input_path.is_file():
        archivos_json.append(input_path)
    elif input_path.is_dir():
        # Solo toma *.json del nivel raíz del directorio (ignora subcarpetas como invalidos/)
        archivos_json = sorted(list(input_path.glob("*.json")))
        if not archivos_json:
            print(
                f"Error: No se encontraron archivos .json en el directorio: {input_path}",
                file=sys.stderr,
            )
            sys.exit(1)
    else:
        print(f"Error: La ruta especificada no existe: {input_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Se encontraron {len(archivos_json)} caso(s) para procesar.")
    for archivo in archivos_json:
        try:
            caso = cargar_caso_prueba(archivo)
            procesar_caso(
                caso,
                output_dir,
                verbose=args.verbose,
                metodo_dag=args.metodo_dag,
                limite_bb=args.limite_bb,
                metodo_conjunto=args.metodo_conjunto,
                tope_aceleracion=args.tope_aceleracion,
                metodo_auditoria=args.metodo_auditoria,
                seed=args.seed,
            )
        except Exception as e:
            print(f"Error procesando {archivo.name}: {e}", file=sys.stderr)
            sys.exit(1)

    print(f"\n{'='*75}")
    print(" EJECUCIÓN FINALIZADA SATISFACTORIAMENTE PARA TODOS LOS CASOS.")
    print(f"{'='*75}")


if __name__ == "__main__":
    main()
