# Registro de Cierre de Brechas — Entrega Final
**Proyecto Semestral ADAG — Grupo 3 (Ruta)**  
**Estado actual:** **CERRADO Y VERIFICADO (100% de cumplimiento)**  
**Artefactos principales:** [`README.md`](../README.md), [`Manual_Tecnico.md`](Manual_Tecnico.md), [`Informe_Tecnico.tex`](Informe_Tecnico.tex), [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf) y suite en [`tests/`](../tests/).

---

## 1. Matriz de Cierre de Requerimientos y Observaciones de Evaluación

| Componente / Observación | Estado | Evidencia verificada en el repositorio |
| :--- | :---: | :--- |
| **Corrección F1.1:** Dominio $0 \le d_i \le t_i, c_i \ge 0$ y bits $\Theta(\log n)$ separados | **Cerrado** | [`src/models/etapa.py`](../src/models/etapa.py) y Secciones 2.1, 2.3.1 y 2.4 de [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf). |
| **Corrección F1.2:** Caso borde $V^* > \sum v_j$ en Mochila 0/1 $\le_P$ ACP-D | **Cerrado** | Normalización explícita en $\Theta(m)$ a instancia NO fija con $K=1 \in \mathbb{Z}^+$ en Teorema 1 de [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf). |
| **Corrección F1.3:** Verificación global previa $\bigcup_j S_j = U$ y rigor terminológico | **Cerrado** | Aplicado antes del bucle en [`auditoria_voraz.py`](../src/algorithms/auditoria_voraz.py), [`auditoria_ponderada.py`](../src/algorithms/auditoria_ponderada.py) y [`auditoria_importancia.py`](../src/algorithms/auditoria_importancia.py); cubierto en `test_07_factibilidad_global_previa_y_casos_borde_dp`. |
| **Corrección F1.4:** Evidencias `data/resultados/` y traza completa de reconstrucción DP | **Cerrado** | Tablas 2 y 3 (estados DP y 20 pasos de retroceso) en [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf) y salidas JSON en [`data/resultados/`](../data/resultados/). |
| **Variante 1:** Cobertura ponderada por importancia $p_k > 0$ y cota adaptada | **Cerrado** | [`auditoria_importancia.py`](../src/algorithms/auditoria_importancia.py) y demostración de $(1 + \ln(P/p_{\min}))OPT$ y $H_P\cdot OPT$ en Sección 3.4 de [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf). |
| **Variante 2:** Optimización conjunta bajo presupuesto único $B_{\text{conj}}$ | **Cerrado** | [`optimizacion_conjunta.py`](../src/algorithms/optimizacion_conjunta.py) ($501 \to 443$ exacto en caso oficial) y Proposición 1 en Sección 5 de [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf). |
| **Variante 3:** Flujo paralelo en DAG y ruta crítica $\Theta(n+m)$ | **Cerrado** | [`orden_topologico.py`](../src/algorithms/orden_topologico.py), [`ruta_critica_dag.py`](../src/algorithms/ruta_critica_dag.py), [`aceleracion_dag.py`](../src/algorithms/aceleracion_dag.py) y Sección 4 de [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf). |
| **Validación Experimental:** $\ge 6$ escalas crecientes, 5 figuras PNG y verificación de $H_r$ | **Cerrado** | [`experimentos.py`](../experimentos.py), [`docs/figuras/`](figuras/) ($R^2 \in [0.9236, 0.9999]$, 0 violaciones en 159 instancias) y Sección 7 de [`Informe_Tecnico.pdf`](Informe_Tecnico.pdf). |

---

## 2. Lista de Verificación Final

- [x] **Código — DAG y Ruta Crítica:** Lectura de `"flujo"` en `io_handler.py`, validación de aciclicidad por Kahn, ruta más larga sobre orden topológico en $\Theta(n+m)$ y aceleración voraz y exacta (Branch & Bound) en DAG.
- [x] **Código — Variante 1 (Importancia):** Lectura de `"importancia"` por categoría de riesgo y criterio voraz con cotas armónicas adaptadas.
- [x] **Código — Variante 2 (Conjunto):** Optimización simultánea exacta y heurística bajo `presupuesto_conjunto` (serie y DAG).
- [x] **Código — Factibilidad Global y Casos Borde:** Comprobación previa $\bigcup_j S_j = U$ antes de iterar en todos los módulos voraces y validación de invariantes en DP ($0 \le d_i \le t_i, c_i \ge 0, B \ge 0$).
- [x] **Código — Experimentación:** Generador reproducible (`seed=2026`), benchmarks multi-tamaño, verificación empírica frente a `auditoria_exacta.py` y generación automática de `fig1` a `fig5`.
- [x] **Documentación e Informe Técnico:** `requirements.txt`, `README.md`, `docs/Manual_Tecnico.md`, `docs/Informe_Tecnico.tex` y `docs/Informe_Tecnico.pdf` completamente sincronizados.
- [x] **Pruebas Automatizadas:** 17/17 pruebas en `unittest` aprobadas sin errores.
