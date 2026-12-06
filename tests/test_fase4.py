"""
Pruebas automatizadas de la Fase 4:
    - Reproducibilidad determinista por semilla e invariantes del generador sintético.
    - Instancias extremas canónicas de Johnson/Chvátal cercanas a la cota H_r.
    - Regresión por mínimos cuadrados sin intercepto (c * T_teórico y R^2).
    - Ejecución integral rápida de los 5 experimentos (>= 5 tamaños de n) y creación de figuras PNG.
"""

import tempfile
import unittest
from pathlib import Path

from src.algorithms.auditoria_exacta import seleccionar_cobertura_exacta
from src.algorithms.auditoria_importancia import numero_armonico
from src.algorithms.auditoria_ponderada import seleccionar_cobertura_ponderada
from src.algorithms.auditoria_voraz import seleccionar_cobertura_voraz
from src.utils.analisis_experimental import (
    ajustar_constante_proporcionalidad,
    ejecutar_bateria_completa,
)
from src.utils.generador_sintetico import (
    exportar_lote_casos_sinteticos,
    generar_caso_sintetico,
    generar_instancia_extrema_armonica,
    generar_instancia_extrema_cardinal,
)
from src.utils.graficador_experimental import generar_todas_las_graficas
from src.utils.io_handler import cargar_caso_prueba


class TestFase4(unittest.TestCase):
    def test_01_reproducibilidad_e_invariantes_sinteticas(self) -> None:
        c1 = generar_caso_sintetico("s1", n_etapas=30, es_dag=True, m_aristas=75, seed=12345)
        c2 = generar_caso_sintetico("s1", n_etapas=30, es_dag=True, m_aristas=75, seed=12345)
        c3 = generar_caso_sintetico("s1", n_etapas=30, es_dag=True, m_aristas=75, seed=99999)

        self.assertEqual(c1.a_diccionario(), c2.a_diccionario())
        self.assertNotEqual(c1.a_diccionario()["etapas"], c3.a_diccionario()["etapas"])
        self.assertEqual(c1.grafo.n, 30)
        self.assertEqual(c1.grafo.m, 75)
        self.assertFalse(c1.grafo.es_cadena_en_serie)

        # Factibilidad global de auditoría garantizada
        union_riesgos = set().union(*(it.riesgos_cubiertos for it in c1.interacciones))
        self.assertEqual(union_riesgos, set(c1.universo_riesgos))

        # Exportación y recarga por io_handler de >= 5 tamaños crecientes
        with tempfile.TemporaryDirectory() as tmp:
            rutas = exportar_lote_casos_sinteticos(tmp, tamanos_n=(10, 20, 30, 40, 50), seed_base=77)
            self.assertEqual(len(rutas), 5)
            for idx, r_json in enumerate(rutas):
                recargado = cargar_caso_prueba(r_json)
                self.assertEqual(recargado.grafo.n, (idx + 1) * 10)

    def test_02_instancias_extremas_armonicas(self) -> None:
        for r_val in (4, 8, 12):
            u, _, inters = generar_instancia_extrema_armonica(r=r_val, importancias_heterogeneas=False)
            opt = seleccionar_cobertura_exacta(u, inters, objetivo="costo")
            chv = seleccionar_cobertura_ponderada(u, inters)
            hr = numero_armonico(r_val)
            ratio = chv.costo_total / opt.costo_total
            # Debe aproximarse apretadamente a H_r sin violarla
            self.assertLessEqual(ratio, hr + 1e-7)
            self.assertGreater(ratio, 0.99 * hr)

        u_c, inters_c = generar_instancia_extrema_cardinal(k_potencia=3)
        opt_c = seleccionar_cobertura_exacta(u_c, inters_c, objetivo="cardinalidad")
        vor_c = seleccionar_cobertura_voraz(u_c, inters_c)
        self.assertEqual(opt_c.cardinalidad_cobertura, 2)
        self.assertEqual(vor_c.cardinalidad_cobertura, 4)
        self.assertLessEqual(
            vor_c.cardinalidad_cobertura / opt_c.cardinalidad_cobertura,
            numero_armonico(len(u_c)) + 1e-9,
        )

    def test_03_ajuste_minimos_cuadrados(self) -> None:
        f_teorico = [10.0, 20.0, 40.0, 80.0, 160.0]
        t_obs = [2.5e-4 * x for x in f_teorico]
        aj = ajustar_constante_proporcionalidad(f_teorico, t_obs)
        self.assertAlmostEqual(aj["constante_c"], 2.5e-4, places=10)
        self.assertAlmostEqual(aj["r2"], 1.0, places=6)

    def test_04_pipeline_experimental_rapido_y_graficas(self) -> None:
        datos = ejecutar_bateria_completa(rapido=True, repeticiones=1, seed=2026)

        self.assertGreaterEqual(len(datos["experimento_1_dp_mochila"]["serie_vs_n"]["puntos"]), 5)
        self.assertGreaterEqual(len(datos["experimento_2_auditoria_voraz"]["serie_vs_n_interacciones"]["puntos"]), 5)
        self.assertGreaterEqual(len(datos["experimento_3_cpm_dag"]["puntos"]), 5)
        self.assertGreaterEqual(len(datos["experimento_4_dag_y_conjunta"]["aceleracion_dag_voraz"]["puntos"]), 5)

        exp5 = datos["experimento_5_verificacion_Hr"]
        self.assertEqual(exp5["violaciones_cota_cardinal"], 0)
        self.assertEqual(exp5["violaciones_cota_Hd"], 0)
        self.assertEqual(exp5["violaciones_cota_chvatal"], 0)
        self.assertEqual(exp5["violaciones_cota_importancia"], 0)

        with tempfile.TemporaryDirectory() as tmp_figs:
            figuras = generar_todas_las_graficas(datos, tmp_figs)
            self.assertEqual(len(figuras), 5)
            for fig_path in figuras:
                self.assertTrue(Path(fig_path).is_file())
                self.assertGreater(Path(fig_path).stat().st_size, 5_000)


if __name__ == "__main__":
    unittest.main()
