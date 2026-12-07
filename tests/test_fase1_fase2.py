"""
Suite de pruebas automatizadas para las Fases 0, 1 y 2:
    - Regresión estricta de la Primera Entrega (entrada_G3_mochila_20_nodos.json).
    - Validación de modelos e I/O para DAGs e importancia de categorías de riesgo.
    - Ruta crítica CPM en Theta(n + m) contrastada contra enumeración exhaustiva de caminos.
    - Caso particular de cadena en serie (equivalencia exacta DP Mochila == DAG).
    - Aceleración exacta Branch & Bound contrastada contra enumeración exhaustiva 2^n.
    - Comportamiento en ramas críticas paralelas y poda reversa del algoritmo voraz.
"""

import json
import random
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Set

from src.models.etapa import Etapa
from src.models.interaccion import Interaccion
from src.models.arista_flujo import AristaFlujo
from src.models.categoria_riesgo import CategoriaRiesgo
from src.models.grafo_flujo import GrafoFlujo
from src.algorithms.aceleracion_dp import construir_tabla_dp, calcular_aceleracion_optima_dp
from src.algorithms.auditoria_voraz import seleccionar_cobertura_voraz
from src.algorithms.auditoria_ponderada import seleccionar_cobertura_ponderada
from src.algorithms.auditoria_importancia import seleccionar_cobertura_por_importancia
from src.algorithms.ruta_critica_dag import calcular_ruta_critica
from src.algorithms.aceleracion_dag import (
    acelerar_dag,
    acelerar_dag_exacto,
    acelerar_dag_voraz,
    acelerar_dag_voraz_ruta_critica,
)
from src.utils.io_handler import cargar_caso_prueba


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CASO_OFICIAL = RAIZ_PROYECTO / "data" / "casos" / "entrada_G3_mochila_20_nodos.json"
CASO_PARALELO = RAIZ_PROYECTO / "data" / "casos" / "entrada_G3_dag_paralelo.json"
CASO_CONTROL_B4 = RAIZ_PROYECTO / "data" / "casos" / "control_G3_paralelo_B4.json"
CASO_PIEZA_3 = RAIZ_PROYECTO / "data" / "casos" / "control_pieza3_paralelo_sin_cruce.json"
DIR_INVALIDOS = RAIZ_PROYECTO / "data" / "casos" / "invalidos"


def _generar_dag_aleatorio(rng: random.Random, n: int, prob_arista: float) -> GrafoFlujo:
    etapas: List[Etapa] = []
    for i in range(n):
        t_i = rng.randint(0, 25)
        d_i = rng.randint(0, t_i)
        c_i = rng.randint(0, 15)
        etapas.append(
            Etapa(
                id=f"E{i+1:02d}",
                nombre=f"Etapa_{i+1}",
                duracion_original=t_i,
                costo_aceleracion=c_i,
                reduccion_tiempo=d_i,
            )
        )
    aristas: List[AristaFlujo] = []
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < prob_arista:
                aristas.append(AristaFlujo(origen=f"E{i+1:02d}", destino=f"E{j+1:02d}"))
    return GrafoFlujo(etapas=etapas, aristas=aristas, flujo_inferido=False)


def _makespan_fuerza_bruta_caminos(grafo: GrafoFlujo, aceleradas: Set[str]) -> int:
    """Enumera explícitamente todos los caminos maximales fuente->sumidero del DAG."""
    if grafo.n == 0:
        return 0
    tau = {
        eid: (
            grafo.indice[eid].duracion_original - grafo.indice[eid].reduccion_tiempo
            if eid in aceleradas
            else grafo.indice[eid].duracion_original
        )
        for eid in grafo.ids_etapas
    }
    mejor = 0

    def _dfs_camino(u: str, acum: int) -> None:
        nonlocal mejor
        hijos = grafo.sucesores[u]
        if not hijos:
            if acum > mejor:
                mejor = acum
            return
        for v in hijos:
            _dfs_camino(v, acum + tau[v])

    for fuente in grafo.fuentes:
        _dfs_camino(fuente, tau[fuente])
    return mejor


class TestFase1Fase2(unittest.TestCase):
    def test_01_regresion_primera_entrega(self) -> None:
        caso = cargar_caso_prueba(CASO_OFICIAL)
        self.assertEqual(len(caso.etapas), 20)
        self.assertEqual(caso.presupuesto_aceleracion, 72)
        self.assertEqual(caso.presupuesto_conjunto, 100)
        self.assertEqual(len(caso.universo_riesgos), 12)
        self.assertEqual(len(caso.interacciones), 35)

        res_dp = calcular_aceleracion_optima_dp(caso.etapas, caso.presupuesto_aceleracion)
        self.assertEqual(res_dp.duracion_original_total, 501)
        self.assertEqual(res_dp.ahorro_optimo, 55)
        self.assertEqual(res_dp.duracion_final_total, 446)
        self.assertEqual(res_dp.presupuesto_usado, 72)
        self.assertEqual(
            [e["id"] for e in res_dp.etapas_aceleradas],
            ["E02", "E03", "E04", "E06", "E08", "E12"],
        )

        res_voraz = seleccionar_cobertura_voraz(caso.universo_riesgos, caso.interacciones)
        self.assertTrue(res_voraz.es_cobertura_completa)
        self.assertEqual(res_voraz.cardinalidad_cobertura, 4)
        self.assertAlmostEqual(res_voraz.costo_total, 29.0)
        self.assertEqual(
            res_voraz.interacciones_seleccionadas,
            ["E01_completa", "E16_completa", "E06_completa", "E03_completa"],
        )

        res_pond = seleccionar_cobertura_ponderada(caso.universo_riesgos, caso.interacciones)
        self.assertTrue(res_pond.es_cobertura_completa)
        self.assertEqual(res_pond.cardinalidad_cobertura, 4)
        self.assertAlmostEqual(res_pond.costo_total, 26.0)
        self.assertEqual(
            res_pond.interacciones_seleccionadas,
            ["E01_completa", "E16_completa", "E06_completa", "E03_parcial"],
        )

    def test_02_invariantes_relajadas_y_modelos_io(self) -> None:
        # Etapa admite d_i == 0, d_i == t_i, c_i == 0 y t_i == 0
        e_cero = Etapa(id="E0", nombre="Nula", duracion_original=0, costo_aceleracion=0, reduccion_tiempo=0)
        e_total = Etapa(id="E1", nombre="Total", duracion_original=10, costo_aceleracion=5, reduccion_tiempo=10)
        self.assertEqual(e_cero.a_diccionario()["duracion_original"], 0)
        self.assertEqual(e_total.a_diccionario()["reduccion_tiempo"], 10)

        with self.assertRaises(ValueError):
            Etapa(id="Ex", nombre="Invalida", duracion_original=5, costo_aceleracion=1, reduccion_tiempo=6)
        with self.assertRaises(ValueError):
            CategoriaRiesgo(id="R1", importancia=-1.0)
        with self.assertRaises(ValueError):
            AristaFlujo(origen="E1", destino="E1")

        # Verificar casos inválidos en disco
        for nombre in ("ciclo_en_flujo.json", "nodo_inexistente.json", "importancia_invalida.json"):
            with self.assertRaises(ValueError, msg=f"Debió fallar el caso inválido {nombre}"):
                cargar_caso_prueba(DIR_INVALIDOS / nombre)

        # Verificar cadena inferida vs flujo vacío [] (paralelo puro)
        base_json: Dict[str, object] = {
            "id_caso": "prueba_modos_flujo",
            "presupuesto_aceleracion": 5,
            "etapas": [
                {"id": "A", "duracion_original": 10, "costo_aceleracion": 3, "reduccion_tiempo": 2},
                {"id": "B", "duracion_original": 15, "costo_aceleracion": 4, "reduccion_tiempo": 5},
            ],
            "universo_riesgos": ["R1"],
            "interacciones": [{"id": "I1", "riesgos_cubiertos": ["R1"], "costo": 1}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p_sin_flujo = Path(tmp) / "sin_flujo.json"
            p_sin_flujo.write_text(json.dumps(base_json), encoding="utf-8")
            c_cadena = cargar_caso_prueba(p_sin_flujo)
            self.assertTrue(c_cadena.grafo.flujo_inferido)
            self.assertTrue(c_cadena.grafo.es_cadena_en_serie)
            self.assertEqual(calcular_ruta_critica(c_cadena.grafo).duracion_critica, 25)
            self.assertEqual(c_cadena.importancias["R1"], 1.0)

            base_json["flujo"] = []
            p_paralelo = Path(tmp) / "flujo_vacio.json"
            p_paralelo.write_text(json.dumps(base_json), encoding="utf-8")
            c_par = cargar_caso_prueba(p_paralelo)
            self.assertFalse(c_par.grafo.flujo_inferido)
            self.assertFalse(c_par.grafo.es_cadena_en_serie)
            self.assertEqual(calcular_ruta_critica(c_par.grafo).duracion_critica, 15)

    def test_03_cpm_contra_fuerza_bruta_200_dags(self) -> None:
        rng = random.Random(202602)
        for _ in range(200):
            n = rng.randint(1, 11)
            prob = rng.uniform(0.0, 0.55)
            grafo = _generar_dag_aleatorio(rng, n, prob)
            acel = {eid for eid in grafo.ids_etapas if rng.random() < 0.35}

            res_cpm = calcular_ruta_critica(grafo, etapas_aceleradas=acel)
            esperado = _makespan_fuerza_bruta_caminos(grafo, acel)
            self.assertEqual(res_cpm.duracion_critica, esperado)

            # El camino crítico devuelto debe ser un camino válido y sumar exactamente M
            mapa_tiempos = {t.etapa_id: t for t in res_cpm.tiempos_por_etapa}
            suma_camino = sum(mapa_tiempos[vid].duracion_efectiva for vid in res_cpm.camino_critico)
            self.assertEqual(suma_camino, res_cpm.duracion_critica)
            for k in range(len(res_cpm.camino_critico) - 1):
                u = res_cpm.camino_critico[k]
                v = res_cpm.camino_critico[k + 1]
                self.assertIn(v, grafo.sucesores[u])
            for t in res_cpm.tiempos_por_etapa:
                self.assertGreaterEqual(t.holgura, 0)
            for vid in res_cpm.camino_critico:
                self.assertEqual(mapa_tiempos[vid].holgura, 0)

            # Métricas exactas Theta(n + m)
            self.assertEqual(res_cpm.metricas["vertices_procesados"], grafo.n)
            self.assertEqual(res_cpm.metricas["aristas_evaluadas_adelante"], grafo.m)
            self.assertEqual(res_cpm.metricas["aristas_evaluadas_atras"], grafo.m)

    def test_04_cadena_como_caso_particular_del_dag(self) -> None:
        caso = cargar_caso_prueba(CASO_OFICIAL)
        self.assertTrue(caso.grafo.es_cadena_en_serie)

        res_auto = acelerar_dag(caso.grafo, caso.presupuesto_aceleracion, metodo="auto")
        res_bb = acelerar_dag(caso.grafo, caso.presupuesto_aceleracion, metodo="bb")
        self.assertEqual(res_auto.metodo, "dp_mochila_cadena")
        self.assertEqual(res_bb.metodo, "branch_and_bound")
        self.assertTrue(res_auto.es_optimo_certificado)
        self.assertTrue(res_bb.es_optimo_certificado)
        self.assertEqual(res_auto.duracion_critica_original, 501)
        self.assertEqual(res_auto.duracion_critica_final, 446)
        self.assertEqual(res_bb.duracion_critica_final, 446)

    def test_05_branch_and_bound_contra_enumeracion_2_a_la_n(self) -> None:
        rng = random.Random(314159)
        for _ in range(100):
            n = rng.randint(1, 10)
            grafo = _generar_dag_aleatorio(rng, n, rng.uniform(0.15, 0.5))
            costo_total = sum(e.costo_aceleracion for e in grafo.etapas)
            presupuesto = rng.randint(0, max(1, costo_total // 2))

            # Óptimo por fuerza bruta sobre los 2^n subconjuntos (desempate por menor costo)
            opt_makespan = 10**9
            opt_costo = 10**9
            for mask in range(1 << n):
                costo_sub = 0
                acel_sub: Set[str] = set()
                for bit in range(n):
                    if (mask >> bit) & 1:
                        costo_sub += grafo.etapas[bit].costo_aceleracion
                        acel_sub.add(grafo.ids_etapas[bit])
                if costo_sub > presupuesto:
                    continue
                m_sub = calcular_ruta_critica(grafo, acel_sub, incluir_traza=False).duracion_critica
                if m_sub < opt_makespan or (m_sub == opt_makespan and costo_sub < opt_costo):
                    opt_makespan = m_sub
                    opt_costo = costo_sub

            res_bb = acelerar_dag_exacto(grafo, presupuesto)
            res_voraz = acelerar_dag_voraz(grafo, presupuesto)

            self.assertTrue(res_bb.es_optimo_certificado)
            self.assertEqual(res_bb.duracion_critica_final, opt_makespan)
            self.assertEqual(res_bb.presupuesto_usado, opt_costo)
            self.assertLessEqual(res_bb.presupuesto_usado, presupuesto)
            self.assertLessEqual(res_voraz.presupuesto_usado, presupuesto)
            self.assertGreaterEqual(res_voraz.duracion_critica_final, opt_makespan)

    def test_06_controles_guia_desempates_y_casos_paralelos(self) -> None:
        # 1. Caso de control obligatorio G3 (Paralelo sin cruce: A->B, A->C, B->D, C->D, B=4)
        #    Heurística devuelve ['B'] con duración 35; Óptimo devuelve ['C'] con duración 28.
        ctrl = cargar_caso_prueba(CASO_CONTROL_B4)
        self.assertEqual(ctrl.presupuesto_aceleracion, 4)
        voraz_ctrl = acelerar_dag_voraz(ctrl.grafo, ctrl.presupuesto_aceleracion)
        exacto_ctrl = acelerar_dag_exacto(ctrl.grafo, ctrl.presupuesto_aceleracion)
        self.assertEqual(voraz_ctrl.etapas_aceleradas, ["B"])
        self.assertEqual(voraz_ctrl.duracion_critica_final, 35)
        self.assertEqual(exacto_ctrl.etapas_aceleradas, ["C"])
        self.assertEqual(exacto_ctrl.duracion_critica_final, 28)
        self.assertTrue(exacto_ctrl.es_optimo_certificado)
        # Con {C} acelerada empatan A->B->D (28) y A->C->D (28): debe elegirse A->B->D (lex-menor)
        self.assertEqual(exacto_ctrl.camino_critico_final, ["A", "B", "D"])

        # 2. Contraejemplo de ruta crítica lexicográficamente menor de principio a fin:
        #    A -> B -> Z -> F (dur 30) vs A -> C -> D -> F (dur 30).
        #    La lexicográficamente menor desde el origen es A -> B -> Z -> F ("B" < "C").
        etapas_lex = [
            Etapa("A", "A", 5, 1, 0),
            Etapa("B", "B", 10, 1, 0),
            Etapa("C", "C", 10, 1, 0),
            Etapa("D", "D", 10, 1, 0),
            Etapa("Z", "Z", 10, 1, 0),
            Etapa("F", "F", 5, 1, 0),
        ]
        aristas_lex = [
            AristaFlujo("A", "B"),
            AristaFlujo("B", "Z"),
            AristaFlujo("Z", "F"),
            AristaFlujo("A", "C"),
            AristaFlujo("C", "D"),
            AristaFlujo("D", "F"),
        ]
        grafo_lex = GrafoFlujo(etapas_lex, aristas_lex)
        cpm_lex = calcular_ruta_critica(grafo_lex)
        self.assertEqual(cpm_lex.duracion_critica, 30)
        self.assertEqual(cpm_lex.camino_critico, ["A", "B", "Z", "F"])

        # 3. Verificación explícita de desempates de la heurística:
        #    mayor d_i/c_i -> mayor d_i -> menor índice de etapa
        etapas_emp = [
            Etapa("X3", "Idx0", 10, 2, 4),  # ratio 2.0, d=4, idx=0
            Etapa("X1", "Idx1", 10, 3, 6),  # ratio 2.0, d=6, idx=1 (gana por mayor d_i)
            Etapa("X0", "Idx2", 10, 2, 4),  # ratio 2.0, d=4, idx=2 (pierde ante idx=0)
        ]
        grafo_emp = GrafoFlujo(etapas_emp, [])
        res_emp_1 = acelerar_dag_voraz(grafo_emp, presupuesto=3)
        self.assertEqual(res_emp_1.etapas_aceleradas, ["X1"])
        res_emp_2 = acelerar_dag_voraz(grafo_emp, presupuesto=2)
        self.assertEqual(res_emp_2.etapas_aceleradas, ["X3"])  # idx=0 gana sobre idx=2 aunque "X0"<"X3"

        # 4. Caso de control propio inventado para Pieza 3 (Paralelo sin cruce, n=9, B=16)
        v3 = cargar_caso_prueba(CASO_PIEZA_3)
        cpm_v3 = calcular_ruta_critica(v3.grafo)
        vor_v3 = acelerar_dag_voraz(v3.grafo, v3.presupuesto_aceleracion)
        ex_v3 = acelerar_dag_exacto(v3.grafo, v3.presupuesto_aceleracion)
        vc_v3 = acelerar_dag_voraz_ruta_critica(v3.grafo, v3.presupuesto_aceleracion)
        self.assertEqual(cpm_v3.duracion_critica, 54)
        self.assertTrue(ex_v3.es_optimo_certificado)
        self.assertEqual(vor_v3.duracion_critica_final, 54)
        self.assertEqual(vc_v3.duracion_critica_final, 47)
        self.assertEqual(ex_v3.duracion_critica_final, 43)
        self.assertEqual(ex_v3.etapas_aceleradas, ["E02", "E06", "E09"])

        # 5. Caso paralelo de 10 etapas adicional y truncamiento limpio de B&B
        caso_par = cargar_caso_prueba(CASO_PARALELO)
        exacto_par = acelerar_dag_exacto(caso_par.grafo, caso_par.presupuesto_aceleracion)
        self.assertEqual(exacto_par.duracion_critica_final, 66)
        self.assertTrue(exacto_par.es_optimo_certificado)
        self.assertEqual(exacto_par.etapas_aceleradas, ["E08", "E09", "E10"])

        truncado = acelerar_dag_exacto(caso_par.grafo, caso_par.presupuesto_aceleracion, limite_nodos=1)
        self.assertFalse(truncado.es_optimo_certificado)

    def test_07_factibilidad_global_previa_y_casos_borde_dp(self) -> None:
        # 1. Comprobación global de factibilidad ANTES del bucle en los 3 algoritmos voraces
        universo_inf = ["R1", "R2", "R3"]
        interacciones_inf = [
            Interaccion(id="I1", descripcion="Cubre R1", riesgos_cubiertos={"R1"}, costo=10.0),
            Interaccion(id="I2", descripcion="Cubre R2", riesgos_cubiertos={"R2"}, costo=20.0),
        ]
        res_v = seleccionar_cobertura_voraz(universo_inf, interacciones_inf)
        res_p = seleccionar_cobertura_ponderada(universo_inf, interacciones_inf)
        res_i = seleccionar_cobertura_por_importancia(
            universo_inf, interacciones_inf, {"R1": 2.0, "R2": 3.0, "R3": 5.0}
        )
        for res in (res_v, res_p, res_i):
            self.assertFalse(res.es_cobertura_completa)
            self.assertEqual(res.cardinalidad_cobertura, 0)
            self.assertEqual(res.costo_total, 0.0)
            self.assertEqual(res.interacciones_seleccionadas, [])
            self.assertEqual(res.traza_paso_a_paso, [])
            self.assertEqual(res.riesgos_huerfanos_no_cubiertos, ["R3"])

        # 2. Casos borde en DP: d_i = 0, d_i = t_i, c_i = 0 con B = 0 y rechazo de B < 0
        etapas_borde = [
            Etapa("E1", "SinReduccion", duracion_original=12, costo_aceleracion=4, reduccion_tiempo=0),
            Etapa("E2", "ReduccionTotal", duracion_original=15, costo_aceleracion=6, reduccion_tiempo=15),
            Etapa("E3", "Gratis", duracion_original=8, costo_aceleracion=0, reduccion_tiempo=5),
            Etapa("E4", "DuracionCero", duracion_original=0, costo_aceleracion=0, reduccion_tiempo=0),
        ]
        dp_b0 = calcular_aceleracion_optima_dp(etapas_borde, presupuesto=0)
        self.assertEqual(dp_b0.ahorro_optimo, 5)
        self.assertEqual(dp_b0.duracion_final_total, 30)
        self.assertEqual([e["id"] for e in dp_b0.etapas_aceleradas], ["E3"])

        dp_b6 = calcular_aceleracion_optima_dp(etapas_borde, presupuesto=6)
        self.assertEqual(dp_b6.ahorro_optimo, 20)
        self.assertEqual(dp_b6.duracion_final_total, 15)
        self.assertEqual([e["id"] for e in dp_b6.etapas_aceleradas], ["E2", "E3"])

        for b_invalido in (-1, -10, True):
            with self.assertRaises(ValueError):
                calcular_aceleracion_optima_dp(etapas_borde, presupuesto=b_invalido)  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                construir_tabla_dp(etapas_borde, presupuesto=b_invalido)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
