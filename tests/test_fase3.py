"""
Pruebas de la Fase 3: auditoría por importancia, Set Cover exacto y optimización conjunta.
"""

import math
import random
import unittest
from pathlib import Path
from typing import List, Set

from src.models.arista_flujo import AristaFlujo
from src.models.caso_prueba_entrada import CasoPruebaEntrada
from src.models.categoria_riesgo import CategoriaRiesgo
from src.models.etapa import Etapa
from src.models.interaccion import Interaccion
from src.algorithms.auditoria_exacta import seleccionar_cobertura_exacta
from src.algorithms.auditoria_importancia import (
    numero_armonico,
    seleccionar_cobertura_por_importancia,
)
from src.algorithms.auditoria_ponderada import seleccionar_cobertura_ponderada
from src.algorithms.auditoria_voraz import seleccionar_cobertura_voraz
from src.algorithms.optimizacion_conjunta import optimizar_flujo_y_auditoria_conjunta
from src.algorithms.ruta_critica_dag import calcular_ruta_critica
from src.utils.io_handler import cargar_caso_prueba

RAIZ = Path(__file__).resolve().parent.parent
CASO_OFICIAL = RAIZ / "data" / "casos" / "entrada_G3_mochila_20_nodos.json"
CASO_PARALELO = RAIZ / "data" / "casos" / "entrada_G3_dag_paralelo.json"
CASO_PIEZA_1 = RAIZ / "data" / "casos" / "control_pieza1_auditoria_costo.json"
CASO_PIEZA_2 = RAIZ / "data" / "casos" / "control_pieza2_presupuesto_unico.json"


def _instancia_cobertura(rng: random.Random, r: int, n: int):
    universo = [f"R{i+1}" for i in range(r)]
    inters: List[Interaccion] = []
    for j in range(n):
        k = rng.randint(1, max(1, min(r, 4)))
        inters.append(
            Interaccion(id=f"I{j+1:02d}", descripcion="", riesgos_cubiertos=set(rng.sample(universo, k)),
                        costo=float(rng.randint(1, 9)))
        )
    cubiertos = set().union(*(it.riesgos_cubiertos for it in inters))
    faltantes = [u for u in universo if u not in cubiertos]
    if faltantes:
        inters.append(Interaccion(id="Ifix", descripcion="", riesgos_cubiertos=set(faltantes),
                                  costo=float(rng.randint(1, 9))))
    return universo, inters


def _opt_fuerza_bruta(universo, inters, objetivo):
    mejor = None
    for mask in range(1 << len(inters)):
        sel = [inters[i] for i in range(len(inters)) if (mask >> i) & 1]
        if set().union(*(it.riesgos_cubiertos for it in sel)) if sel else set():
            pass
        cub = set().union(*(it.riesgos_cubiertos for it in sel)) if sel else set()
        if not set(universo) <= cub:
            continue
        val = sum(it.costo for it in sel) if objetivo == "costo" else len(sel)
        if mejor is None or val < mejor:
            mejor = val
    return mejor


class TestFase3(unittest.TestCase):
    def test_01_importancia_uniforme_equivale_a_chvatal(self) -> None:
        caso = cargar_caso_prueba(CASO_OFICIAL)
        unif = seleccionar_cobertura_por_importancia(caso.universo_riesgos, caso.interacciones, None)
        chv = seleccionar_cobertura_ponderada(caso.universo_riesgos, caso.interacciones)
        self.assertEqual(unif.interacciones_seleccionadas, chv.interacciones_seleccionadas)
        rng = random.Random(7)
        for _ in range(60):
            u, it = _instancia_cobertura(rng, rng.randint(2, 8), rng.randint(2, 9))
            a = seleccionar_cobertura_por_importancia(u, it, None)
            b = seleccionar_cobertura_ponderada(u, it)
            self.assertEqual(a.interacciones_seleccionadas, b.interacciones_seleccionadas)

    def test_02_sensibilidad_a_importancia_y_cotas(self) -> None:
        universo = ["R1", "R2", "R3"]
        A = Interaccion("A", "", {"R1", "R2"}, 2.0)
        B = Interaccion("B", "", {"R3"}, 2.0)
        sin = seleccionar_cobertura_ponderada(universo, [A, B])
        self.assertEqual(sin.interacciones_seleccionadas[0], "A")
        con = seleccionar_cobertura_por_importancia(universo, [A, B], {"R1": 1, "R2": 1, "R3": 10})
        self.assertEqual(con.interacciones_seleccionadas[0], "B")
        self.assertTrue(con.es_cobertura_completa)
        self.assertAlmostEqual(con.cota_armonica_clasica_Hr, numero_armonico(3))
        self.assertAlmostEqual(con.cota_armonica_importancia_continua, 1 + math.log(12 / 1))
        self.assertAlmostEqual(con.cota_armonica_importancia_discreta, numero_armonico(12))
        # Caso oficial: la importancia se lee del JSON (R02 = 5) y la cobertura es completa
        caso = cargar_caso_prueba(CASO_OFICIAL)
        res = seleccionar_cobertura_por_importancia(caso.universo_riesgos, caso.interacciones, caso.importancias)
        self.assertTrue(res.es_cobertura_completa)
        self.assertEqual(res.importancia_total_universo, 42.0)
        with self.assertRaises(ValueError):
            seleccionar_cobertura_por_importancia(universo, [A, B], {"R1": -1})

    def test_03_exacto_y_cotas_teoricas_en_100_instancias(self) -> None:
        rng = random.Random(1979)
        for _ in range(100):
            r = rng.randint(2, 7)
            u, inters = _instancia_cobertura(rng, r, rng.randint(2, 9))
            opt_c = _opt_fuerza_bruta(u, inters, "costo")
            opt_k = _opt_fuerza_bruta(u, inters, "cardinalidad")
            ec = seleccionar_cobertura_exacta(u, inters, "costo")
            ek = seleccionar_cobertura_exacta(u, inters, "cardinalidad")
            self.assertTrue(ec.es_optimo_certificado and ek.es_optimo_certificado)
            self.assertAlmostEqual(ec.costo_total, opt_c)
            self.assertEqual(ek.cardinalidad_cobertura, opt_k)

            hr = numero_armonico(r)
            vor = seleccionar_cobertura_voraz(u, inters)
            self.assertLessEqual(vor.cardinalidad_cobertura, hr * opt_k + 1e-9)
            chv = seleccionar_cobertura_ponderada(u, inters)
            self.assertLessEqual(chv.costo_total, chv.cota_armonica_Hd * opt_c + 1e-9)
            self.assertLessEqual(chv.costo_total, hr * opt_c + 1e-9)

            imps = {x: rng.choice([1, 2, 3, 5, 8]) / 2 for x in u}
            imp = seleccionar_cobertura_por_importancia(u, inters, imps)
            self.assertLessEqual(imp.costo_total, imp.cota_armonica_importancia_continua * opt_c + 1e-9)

    def test_04_exacto_infactible_y_tope(self) -> None:
        a = Interaccion("A", "", {"R1"}, 3.0)
        b = Interaccion("B", "", {"R2"}, 4.0)
        ok = seleccionar_cobertura_exacta(["R1", "R2"], [a, b], "costo", tope_costo=7.0)
        self.assertTrue(ok.es_factible)
        no = seleccionar_cobertura_exacta(["R1", "R2"], [a, b], "costo", tope_costo=6.5)
        self.assertFalse(no.es_factible)
        self.assertTrue(no.es_optimo_certificado)
        huerf = seleccionar_cobertura_exacta(["R1", "R3"], [a, b])
        self.assertFalse(huerf.es_factible)
        self.assertEqual(huerf.riesgos_huerfanos_no_cubiertos, ["R3"])

    def test_05_conjunto_exacto_vs_fuerza_bruta_acoplada(self) -> None:
        rng = random.Random(2026)
        for modo_dag in (False, True):
            for _ in range(40):
                n = rng.randint(1, 5)
                etapas = []
                for i in range(n):
                    t = rng.randint(1, 15)
                    etapas.append(Etapa(f"E{i+1}", f"E{i+1}", t, rng.randint(0, 8), rng.randint(0, t)))
                flujo = None
                if modo_dag:
                    flujo = [AristaFlujo(f"E{i+1}", f"E{j+1}") for i in range(n)
                             for j in range(i + 1, n) if rng.random() < 0.4]
                u, inters = _instancia_cobertura(rng, rng.randint(2, 4), rng.randint(2, 5))
                b_conj = rng.randint(0, 30)
                caso = CasoPruebaEntrada("t", "t", 0, etapas, u, inters, b_conj, flujo)
                res = optimizar_flujo_y_auditoria_conjunta(caso, metodo="exacto")

                # Óptimo acoplado por enumeración 2^n x 2^n_aud
                mx = {}
                for mask in range(1 << n):
                    ids = {caso.grafo.ids_etapas[i] for i in range(n) if (mask >> i) & 1}
                    costo = sum(etapas[i].costo_aceleracion for i in range(n) if (mask >> i) & 1)
                    mx[mask] = (costo, calcular_ruta_critica(caso.grafo, ids, False).duracion_critica)
                mejor = None
                for ymask in range(1 << len(inters)):
                    sel = [inters[i] for i in range(len(inters)) if (ymask >> i) & 1]
                    cub = set().union(*(it.riesgos_cubiertos for it in sel)) if sel else set()
                    if not set(u) <= cub:
                        continue
                    cy = sum(it.costo for it in sel)
                    for cx, m in mx.values():
                        if cx + cy <= b_conj + 1e-9 and (mejor is None or m < mejor):
                            mejor = m
                if mejor is None:
                    self.assertFalse(res.es_factible)
                else:
                    self.assertTrue(res.es_factible)
                    self.assertTrue(res.es_optimo_certificado)
                    self.assertEqual(res.duracion_final, mejor)
                    self.assertLessEqual(res.costo_conjunto_usado, b_conj + 1e-9)
                    heur = optimizar_flujo_y_auditoria_conjunta(caso, metodo="heuristico")
                    if heur.es_factible:
                        self.assertGreaterEqual(heur.duracion_final, mejor)
                        self.assertLessEqual(heur.costo_conjunto_usado, b_conj + 1e-9)

    def test_06_casos_oficial_y_paralelo(self) -> None:
        oficial = cargar_caso_prueba(CASO_OFICIAL)
        r = optimizar_flujo_y_auditoria_conjunta(oficial, metodo="exacto")
        self.assertTrue(r.es_factible and r.es_optimo_certificado)
        self.assertLessEqual(r.costo_conjunto_usado, 100)
        self.assertLessEqual(r.duracion_final, 446)  # B_conj=100 libera más presupuesto que B=72
        self.assertAlmostEqual(r.costo_auditoria, 24.0)
        self.assertEqual(r.duracion_final, 443)
        self.assertEqual(r.perdida_reduccion_voraz_ponderado, 2)
        self.assertEqual(r.perdida_reduccion_voraz_estandar, 4)
        self.assertIsNotNone(r.ultima_fila_dp)
        self.assertEqual(r.ultima_fila_dp[76], 58)
        self.assertEqual(r.ultima_fila_dp[74], 56)
        self.assertEqual(r.ultima_fila_dp[71], 54)

        # Casos propios inventados: control_pieza1 (Pieza 1) y control_pieza2 (Pieza 2)
        v1 = cargar_caso_prueba(CASO_PIEZA_1)
        chv_v1 = seleccionar_cobertura_ponderada(v1.universo_riesgos, v1.interacciones)
        ex_v1 = seleccionar_cobertura_exacta(v1.universo_riesgos, v1.interacciones, objetivo="costo")
        self.assertEqual(chv_v1.tamano_max_conjunto_d, 3)
        self.assertAlmostEqual(chv_v1.cota_armonica_Hd, 11.0 / 6.0, places=5)
        self.assertAlmostEqual(chv_v1.costo_total, 13.0)
        self.assertAlmostEqual(ex_v1.costo_total, 11.0)
        self.assertEqual(
            chv_v1.interacciones_seleccionadas,
            ["E01_completa", "E03_completa", "E07_completa", "E02_completa"],
        )
        self.assertEqual(
            set(ex_v1.interacciones_seleccionadas),
            {"E02_completa", "E05_completa", "E07_completa"},
        )
        self.assertLessEqual(chv_v1.costo_total, chv_v1.cota_armonica_Hd * ex_v1.costo_total + 1e-9)

        v2 = cargar_caso_prueba(CASO_PIEZA_2)
        r_v2 = optimizar_flujo_y_auditoria_conjunta(v2, metodo="exacto")
        self.assertTrue(r_v2.es_factible and r_v2.es_optimo_certificado)
        self.assertAlmostEqual(r_v2.costo_auditoria, 8.0)
        self.assertEqual(r_v2.ahorro_tiempo, 31)
        self.assertEqual(r_v2.duracion_final, 94)
        self.assertEqual(r_v2.perdida_reduccion_voraz_ponderado, 5)
        self.assertEqual(r_v2.perdida_reduccion_voraz_estandar, 8)
        self.assertIsNotNone(r_v2.ultima_fila_dp)
        self.assertEqual(r_v2.ultima_fila_dp[20] - r_v2.ultima_fila_dp[17], 5)
        self.assertEqual(r_v2.ultima_fila_dp[20] - r_v2.ultima_fila_dp[15], 8)
        h = optimizar_flujo_y_auditoria_conjunta(oficial, metodo="heuristico")
        self.assertTrue(h.es_factible)
        self.assertGreaterEqual(h.duracion_final, r.duracion_final)
        # Con tope de aceleración = B (72) se recupera el resultado separado de la Primera Entrega
        t = optimizar_flujo_y_auditoria_conjunta(oficial, metodo="exacto", tope_aceleracion=72)
        self.assertEqual(t.duracion_final, 446)

        par = cargar_caso_prueba(CASO_PARALELO)
        rp = optimizar_flujo_y_auditoria_conjunta(par, metodo="exacto")
        self.assertTrue(rp.es_factible and rp.es_optimo_certificado)
        self.assertLessEqual(rp.costo_conjunto_usado, 35)
        self.assertEqual(rp.duracion_final, 66)
        # Presupuesto insuficiente: infactible con diagnóstico
        mal = optimizar_flujo_y_auditoria_conjunta(par, presupuesto_conjunto=5, metodo="exacto")
        self.assertFalse(mal.es_factible)
        self.assertIn("Costo mínimo", mal.motivo_decision)

    def test_07_exclusion_mutua_y_upgrade_por_etapa(self) -> None:
        # Caso A: upgrade parcial -> completa en la misma etapa E01
        universo = ["R1", "R2", "R3"]
        inters_upgrade = [
            Interaccion("E01_parcial", "Parcial E01", {"R1", "R2"}, 2.0, etapa_id="E01"),
            Interaccion("E01_completa", "Completa E01", {"R1", "R2", "R3"}, 5.0, etapa_id="E01"),
            Interaccion("E02_completa", "Completa E02", {"R3"}, 4.0, etapa_id="E02"),
        ]
        res_pond = seleccionar_cobertura_ponderada(universo, inters_upgrade)
        self.assertTrue(res_pond.es_cobertura_completa)
        self.assertEqual(res_pond.interacciones_seleccionadas, ["E01_completa"])
        self.assertAlmostEqual(res_pond.costo_total, 5.0, places=6)

        res_imp = seleccionar_cobertura_por_importancia(universo, inters_upgrade)
        self.assertTrue(res_imp.es_cobertura_completa)
        self.assertEqual(res_imp.interacciones_seleccionadas, ["E01_completa"])
        self.assertAlmostEqual(res_imp.costo_total, 5.0, places=6)

        res_voraz = seleccionar_cobertura_voraz(universo, inters_upgrade)
        self.assertTrue(res_voraz.es_cobertura_completa)
        self.assertEqual(res_voraz.interacciones_seleccionadas, ["E01_completa"])

        res_exacto = seleccionar_cobertura_exacta(universo, inters_upgrade, objetivo="costo")
        self.assertTrue(res_exacto.es_optimo_certificado)
        self.assertEqual(res_exacto.interacciones_seleccionadas, ["E01_completa"])
        self.assertAlmostEqual(res_exacto.costo_total, 5.0, places=6)

        # Caso B: variaciones incomparables en la misma etapa E01 (no debe dominar a E02)
        inters_incomp = [
            Interaccion("E01_v1", "Var 1 E01", {"R1"}, 2.0, etapa_id="E01"),
            Interaccion("E01_v2", "Var 2 E01", {"R2"}, 2.0, etapa_id="E01"),
            Interaccion("E02_v1", "Var 1 E02", {"R1"}, 3.0, etapa_id="E02"),
        ]
        ex_incomp = seleccionar_cobertura_exacta(["R1", "R2"], inters_incomp, objetivo="costo")
        self.assertTrue(ex_incomp.es_factible)
        self.assertTrue(ex_incomp.es_optimo_certificado)
        self.assertEqual(set(ex_incomp.interacciones_seleccionadas), {"E01_v2", "E02_v1"})
        self.assertAlmostEqual(ex_incomp.costo_total, 5.0, places=6)

    def test_08_exacta_en_main_procesar_caso(self) -> None:
        import json
        import tempfile
        from main import procesar_caso

        caso = cargar_caso_prueba(CASO_OFICIAL)
        with tempfile.TemporaryDirectory() as tmp:
            ruta_auto = procesar_caso(caso, Path(tmp), metodo_auditoria="auto")
            datos_auto = json.loads(ruta_auto.read_text(encoding="utf-8"))
            self.assertIn("auditoria_exacta", datos_auto)
            self.assertTrue(datos_auto["auditoria_exacta"]["es_optimo_certificado"])
            self.assertTrue(datos_auto["auditoria_exacta"]["comparativa_cotas"]["cumple_cota_Hr"])

            ruta_voraz = procesar_caso(caso, Path(tmp), metodo_auditoria="voraz")
            datos_voraz = json.loads(ruta_voraz.read_text(encoding="utf-8"))
            self.assertNotIn("auditoria_exacta", datos_voraz)


if __name__ == "__main__":
    unittest.main()
