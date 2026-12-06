# Manual Técnico: Sistema de Optimización de Flujo en Serie/DAG y Auditoría
## Proyecto — Grupo 3 (Ruta) | Entrega Final
**Integrantes:** Juan José Hernández Velásquez, Víctor Manuel Valencia Álvarez  
**Repositorio:** `Proyecto-ADA-2026`

---

## 1. Resumen Ejecutivo y Alcance

Este sistema implementa la solución integral, reproducible y validada experimentalmente para la **Entrega Final** del proyecto de **Análisis y Diseño de Algoritmos**. Su alcance cubre el problema base y las tres variantes obligatorias:

1. **Parte 1 — Aceleración Óptima de Cadena en Serie:** Maximiza la reducción temporal bajo presupuesto entero $B$ mediante **Programación Dinámica (Mochila 0/1)** en tiempo exacto pseudo-polinomial $\Theta(n \cdot B)$.
2. **Parte 2 — Cobertura de Auditoría (Set Cover):** Aproxima la cobertura mínima del universo de $r$ categorías de riesgo mediante **Voraz Estándar** y **Voraz Ponderado por Costo (Chvátal, 1979)** en $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ con garantía armónica $H_r \le \ln r + 1$, complementados con un solucionador **exacto Branch & Bound** para certificar $OPT$.
3. **Variante 1 — Importancia Heterogénea de Categorías de Riesgo:** Pondera cada categoría $R_k \in U$ por su importancia $p_k > 0$ (por defecto $1.0$), eligiendo interacciones por mínimo ratio costo / importancia marginal en $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ y adaptando la cota armónica a $1 + \ln(P / p_{\min})$.
4. **Variante 2 — Optimización Conjunta Bajo Presupuesto Global:** Decide simultáneamente $(X, Y)$ —qué etapas acelerar y qué interacciones auditar— sujeto a $\sum c_i x_i + \sum w_j y_j \le B_{\text{conj}}$ y cobertura total $\bigcup_{j \in Y} S_j = U$, tanto en cadena en serie como en DAG general (modo exacto certificado y modo heurístico).
5. **Variante 3 — Flujo General en DAG y Ruta Crítica:** Modela dependencias de precedencia como un DAG $G = (V, E)$, valida aciclicidad y calcula la ruta más larga (CPM) por ordenamiento topológico (Kahn) + programación dinámica en $\Theta(n + m)$, seguido de aceleración en DAG (delegación exacta a DP en cadenas, heurística voraz con conteo de rutas críticas en $\mathcal{O}(n^2(n+m))$ y Branch & Bound exacto).
6. **Validación Experimental:** Generador sintético reproducible (`seed`), cronometraje con múltiples repeticiones sobre $\ge 5$ tamaños crecientes, ajuste teórico por mínimos cuadrados ($R^2$), 5 gráficas PNG y verificación empírica de $H_r$ frente al óptimo exacto.

---

## 2. Arquitectura de Software y Principios de Diseño

El repositorio mantiene una separación estricta de responsabilidades (SoC), tipado estático explícito (`typing`), validación de invariantes en `__post_init__` y funciones algorítmicas puras sin efectos colaterales de consola o disco:

```text
Proyecto-ADA-2026/
├── main.py                                    # CLI principal: ejecuta casos, cronometra y exporta JSON
├── experimentos.py                            # CLI de validación experimental, benchmarks y gráficas
├── requirements.txt                           # Dependencias (matplotlib para figuras; núcleo en stdlib)
├── data/
│   ├── casos/
│   │   ├── entrada_G3_mochila_20_nodos.json   # Caso oficial de la profesora (cadena 20 etapas)
│   │   ├── entrada_G3_dag_paralelo.json       # Caso DAG paralelo de 10 etapas con ramas simultáneas
│   │   └── invalidos/                         # Casos negativos de control (ciclo, nodo inexistente, p <= 0)
│   ├── casos_sinteticos/                      # Lote reproducible de 5 instancias DAG sintéticas crecientes
│   └── resultados/                            # Salidas JSON estructuradas y resumen_experimentos.md
├── src/
│   ├── models/
│   │   ├── etapa.py                           # Etapa (0 <= d_i <= t_i, c_i >= 0, t_i >= 0)
│   │   ├── interaccion.py                     # Interacción de auditoría (w_j > 0, riesgos S_j)
│   │   ├── categoria_riesgo.py                # Categoría de riesgo con importancia p_k > 0
│   │   ├── arista_flujo.py                    # Arista dirigida origen -> destino (sin bucles)
│   │   ├── grafo_flujo.py                     # DAG G = (V, E) con validación Kahn en __post_init__
│   │   ├── caso_prueba_entrada.py             # Caso de prueba unificado (retrocompatible con Entrega 1)
│   │   ├── paso_decision_dp.py                # Traza de reconstrucción DP
│   │   ├── paso_traza_voraz.py                # Traza de Voraz estándar
│   │   ├── paso_traza_ponderada.py            # Traza de Voraz ponderado Chvátal
│   │   ├── resultado_aceleracion.py           # Resultado DP Mochila 0/1
│   │   ├── resultado_auditoria.py             # Resultado auditoría voraz (cardinal y costo)
│   │   ├── resultado_auditoria_importancia.py # Resultado Variante 1 con cotas H_r y adaptada
│   │   ├── resultado_auditoria_exacta.py      # Resultado Set Cover exacto Branch & Bound
│   │   ├── resultado_ruta_critica.py          # Resultado CPM (tiempos ES/EF/LS/LF, holgura, traza)
│   │   ├── resultado_aceleracion_dag.py       # Resultado aceleración en DAG y traza de iteraciones
│   │   ├── resultado_optimizacion_conjunta.py # Resultado Variante 2 y tabla de repartos
│   │   └── resultado_ejecucion_caso.py        # Contenedor integral serializable a JSON
│   ├── algorithms/
│   │   ├── aceleracion_dp.py                  # Mochila 0/1 DP exacta Theta(n * B) + backtracking
│   │   ├── auditoria_voraz.py                 # Set Cover voraz cardinal O(n_aud * r^2)
│   │   ├── auditoria_ponderada.py             # Set Cover voraz por costo Chvátal O(n_aud * r^2)
│   │   ├── auditoria_importancia.py           # Variante 1: voraz por importancia + poda redundante
│   │   ├── auditoria_exacta.py                # Set Cover exacto Branch & Bound (costo y cardinalidad)
│   │   ├── orden_topologico.py                # Algoritmo de Kahn Theta(n + m) y extractor de ciclos
│   │   ├── ruta_critica_dag.py                # Variante 3a: CPM en DAG por orden topológico Theta(n + m)
│   │   ├── aceleracion_dag.py                 # Variante 3b: DP cadena, voraz DAG y B&B exacto
│   │   └── optimizacion_conjunta.py           # Variante 2: optimizador simultáneo exacto y heurístico
│   └── utils/
│       ├── io_handler.py                      # Carga dual retrocompatible (serie/DAG, importancia)
│       ├── timer.py                           # Cronometraje de alta resolución (time.perf_counter)
│       ├── generador_sintetico.py             # Generador reproducible (seed) + instancias extremas H_r
│       ├── analisis_experimental.py           # Benchmarks con repeticiones y ajuste por mínimos cuadrados
│       └── graficador_experimental.py         # Exportación headless de 5 figuras PNG (matplotlib)
├── tests/
│   ├── test_fase1_fase2.py                    # Regresión Entrega 1, factibilidad global, I/O DAG, CPM, B&B
│   ├── test_fase3.py                          # Importancia, exacto vs 2^n_aud, conjunto vs 2^n x 2^n_aud
│   └── test_fase4.py                          # Reproducibilidad, extremas H_r, regresión y pipeline rápido
└── docs/
    ├── Manual_Tecnico.md                      # Este documento
    ├── Informe_Tecnico.tex                    # Fuente LaTeX reproducible del Informe Técnico Final
    ├── Informe_Tecnico.pdf                    # Informe técnico formal compilado (Entrega Final)
    ├── Insumos_Informe_Final.md               # Síntesis de formulaciones, demostraciones y tablas
    ├── Pendientes_Entrega_Final.md            # Registro de cierre de brechas de auditoría
    └── figuras/                               # Figuras fig1..fig5 en PNG (200 DPI)
```

---

## 3. Especificación Técnica de los Algoritmos

### 3.1. Aceleración Óptima de Cadena en Serie (`aceleracion_dp.py`)
* **Recurrencia:** $\text{DP}[i][b] = \max(\text{DP}[i-1][b],\; \text{DP}[i-1][b-c_i] + d_i)$ si $c_i \le b$, y $\text{DP}[i-1][b]$ en otro caso.
* **Invariantes admitidas:** $t_i \ge 0$, $c_i \ge 0$, $0 \le d_i \le t_i$ (enteros).
* **Complejidad:** Temporal $\Theta(n \cdot B)$ (pseudo-polinomial; exponencial $\Theta(n \cdot 2^k)$ en el número de bits $k = \lfloor \log_2 B \rfloor + 1$ de $B$) y espacial $\Theta(n \cdot B)$.

### 3.2. Cobertura de Auditoría: Voraz Estándar, Chvátal, Importancia y Exacto
* **Voraz Estándar (`auditoria_voraz.py`) y Chvátal (`auditoria_ponderada.py`):** Verifican primero la condición global de factibilidad $\bigcup_{j=1}^{n_{\text{aud}}} S_j = U$ en $\mathcal{O}(n_{\text{aud}} \cdot r)$ antes de iterar, y luego ejecutan a lo sumo $r$ iteraciones sobre $n_{\text{aud}}$ candidatas en $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ con garantía armónica $H_r = \sum_{k=1}^r \frac{1}{k} \le \ln r + 1$ respecto al óptimo exacto (sin afirmar optimalidad del voraz).
* **Variante 1 — Por Importancia (`auditoria_importancia.py`):** Con importancias $p_k > 0$ por riesgo, elige en cada paso $j^* = \arg\min_{\Delta P_t(S_j) > 0} \frac{w_j}{\sum_{R_k \in S_j \cap U_t} p_k}$ en $\mathcal{O}(n_{\text{aud}} \cdot r^2)$. Cuando $p_k$ es uniforme coincide con Chvátal. Su cota de aproximación adaptada es:
  $$\text{Costo}(\text{Voraz}_{\text{imp}}) \le \left(1 + \ln\frac{P}{p_{\min}}\right) OPT, \quad P = \sum_{k=1}^r p_k$$
  (y además $\le H_P \cdot OPT$ cuando las importancias son enteras positivas). Incluye poda opcional de interacciones redundantes en $\mathcal{O}(k \cdot r)$.
* **Set Cover Exacto (`auditoria_exacta.py`):** Branch & Bound por máscaras de bits con eliminación por dominancia (preservando variaciones en conflicto entre etapas distintas), ramificación sobre el riesgo más restringido y cota inferior admisible por empaquetamiento de riesgos disjuntos. Soporta objetivos `"costo"` y `"cardinalidad"` y un `tope_costo` opcional; solo marca `es_optimo_certificado = True` si finaliza sin agotar `limite_nodos`.
* **Exclusión mutua por etapa (`etapa_id`):** Cuando una etapa define múltiples `variaciones_auditoria` (p. ej. `parcial` y `completa`), los cuatro solucionadores garantizan seleccionar **a lo sumo una variación por etapa**. Los algoritmos voraces soportan además *upgrade* incremental (`parcial → completa` con costo marginal $\Delta w = \max(0, w_{\text{nueva}} - w_{\text{prev}})$ cuando $S_{\text{prev}} \subseteq S_{\text{nueva}}$).

### 3.3. Variante 3 — Ruta Crítica en DAG y Aceleración bajo Presupuesto
* **Ordenamiento Topológico y CPM (`orden_topologico.py`, `ruta_critica_dag.py`):**
  * Kahn con cola FIFO en $\Theta(n + m)$ detecta cualquier ciclo dirigido (rechazándolo en `GrafoFlujo.__post_init__`).
  * Pasada hacia adelante en orden topológico: $ES(v) = \max_{(u,v)\in E} EF(u)$, $EF(v) = ES(v) + \tau_v$, $M = \max_v EF(v)$.
  * Pasada hacia atrás en orden inverso: $LF(v) = \min_{(v,w)\in E} LS(w)$ ($M$ en sumideros), $LS(v) = LF(v) - \tau_v$, holgura $H(v) = LS(v) - ES(v)$.
  * **Complejidad exacta:** $T(n, m) = \Theta(n + m)$ (verificado con contadores internos de vértices y aristas).
* **Aceleración en DAG (`aceleracion_dag.py`):**
  * **Cadena en serie (`es_cadena_en_serie`):** Delega directamente en `aceleracion_dp.py` ($\Theta(n \cdot B)$ exacto).
  * **Voraz de ruta crítica (`acelerar_dag_voraz`):** En cada paso evalúa la ganancia inmediata $g_v = M(X) - M(X \cup \{v\})$ de las etapas críticas; si existen múltiples rutas críticas paralelas ($g_v = 0\;\forall v$), cuenta en $\Theta(n + m)$ el número $N(v) = \text{rutas\_hasta}(v)\cdot\text{rutas\_desde}(v)$ de rutas críticas que pasan por $v$ y prioriza $N(v) / c_v$. Finaliza con una poda reversa que revierte aceleraciones innecesarias. Complejidad fuertemente polinomial: $\mathcal{O}(k \cdot n(n+m)) \subseteq \mathcal{O}(n^2(n+m))$.
  * **Branch & Bound exacto (`acelerar_dag_exacto`):** Aplica reducción exacta de dominio (descartando etapas cuya ruta máxima sin acelerar satisface $M_{\text{normal}} - H_{\text{normal}}(v) \le M_{\text{todo}}$) y doble cota inferior admisible (paralela + mochila fraccionaria en aritmética entera exacta sobre el camino crítico actual). Peor caso $\mathcal{O}(2^{n'}(n+m))$.

### 3.4. Variante 2 — Optimización Conjunta (`optimizacion_conjunta.py`)
* **Propiedad de Monotonía:** Como la duración crítica mínima $M^*(b)$ es monótona no creciente en el presupuesto disponible para acelerar $b = \lfloor B_{\text{conj}} - C_{\text{aud}}(Y) \rfloor$, bajo cobertura obligatoria ($\bigcup_{j\in Y} S_j = U$) la cobertura de menor costo monetario $Y^*$ maximiza el remanente $b^*$ y produce el óptimo global conjunto $(X^*, Y^*)$.
* **Modo Exacto (`metodo="exacto"`):** Halla $Y^*$ con `seleccionar_cobertura_exacta(..., tope_costo=B_conj)` y resuelve $X^*$ con $b^* = \lfloor B_{\text{conj}} - C_{\text{aud}}^* \rfloor$ (DP en cadena o B&B en DAG). Certifica optimalidad global o infactibilidad presupuestal.
* **Modo Heurístico (`metodo="heuristico"`):** Evalúa las coberturas de los tres algoritmos voraces con poda de redundancia y construye una sola tabla DP hasta el mayor remanente (o ejecuta `acelerar_dag_voraz` en DAG). Complejidad $\mathcal{O}(n_{\text{aud}} r^2 + n \cdot B_{\text{conj}})$ en cadena y $\mathcal{O}(n_{\text{aud}} r^2 + n^2(n+m))$ en DAG.
* Soporta `--tope-aceleracion` opcional para acotar adicionalmente $\sum c_i x_i \le B$.

---

## 4. Esquemas JSON de Entrada y Salida

### 4.1. Entrada Retrocompatible (`io_handler.py`)
* Si `"flujo"` se omite, `CasoPruebaEntrada` infiere automáticamente la cadena secuencial (`flujo_inferido = True`), preservando 100% de retrocompatibilidad con la Primera Entrega.
* Si `"flujo": [...]` está presente, se construye y valida el DAG (aristas `{"origen", "destino"}`); `"flujo": []` representa etapas completamente en paralelo.
* En `"categorias_riesgo"`, el campo `"importancia"` es opcional y toma `1.0` por defecto; se exige valor finito $> 0$.

### 4.2. Salida Enriquecida (`data/resultados/*_resultado.json`)
Conserva todas las claves de la Primera Entrega (`aceleracion_dp`, `auditoria_voraz`, `auditoria_ponderada`, `tiempos_ejecucion_segundos`) y agrega:
* `ruta_critica_dag`: `duracion_critica`, `camino_critico`, `etapas_criticas`, `orden_topologico`, `tiempos_por_etapa`, `traza_dp`, `metricas`.
* `aceleracion_dag`: `metodo`, `duracion_critica_original`, `duracion_critica_final`, `etapas_aceleradas`, `es_optimo_certificado`, `traza_iteraciones`.
* `auditoria_importancia`: `costo_total`, `importancia_cubierta`, `cota_armonica_clasica_Hr`, `cota_armonica_importancia_continua`, `cota_armonica_importancia_discreta`, `traza_paso_a_paso`.
* `auditoria_exacta`: (en `--metodo-auditoria auto` con $r \le 18$, o `exacto`) `costo_total` ($OPT$), `interacciones_seleccionadas`, `es_optimo_certificado`, `nodos_explorados` y `comparativa_cotas` (`ratio_ponderada_vs_opt`, `exceso_ponderada`, `cumple_cota_Hr`, `cumple_cota_importancia`).
* `optimizacion_conjunta`: `es_factible`, `es_optimo_certificado`, `costo_auditoria`, `costo_aceleracion`, `duracion_final`, `etapas_aceleradas`, `interacciones_auditadas`, `comparativa_repartos`.

---

## 5. Instrucciones de Uso (CLI)

```powershell
# Procesar un caso específico o el directorio completo data/casos/
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json
python main.py --input data/casos --metodo-dag todos --metodo-conjunto auto

# Imponer tope individual de aceleración en optimización conjunta
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json --tope-aceleracion 72

# Controlar certificación exacta de auditoría en consola y JSON (auto | exacto | voraz)
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json --metodo-auditoria exacto

# Ejecutar batería experimental completa (genera JSON, tabla MD y 5 PNGs en docs/figuras/)
python experimentos.py
python experimentos.py --rapido

# Ejecutar las 19 pruebas automatizadas (Fases 1 a 4)
python -m unittest discover -s tests -v
```

---

## 6. Resultados Verificados

### 6.1. Casos Oficial y Paralelo

| Caso | Ruta Crítica Inicial | Aceleración Individual | Auditoría (Estándar / Chvátal / Importancia / Exacta) | Optimización Conjunta Exacta |
| :--- | :---: | :---: | :---: | :---: |
| `entrada_G3_mochila_20_nodos` ($n=20, B=72, B_{\text{conj}}=100$) | $501$ u | $446$ u (DP, costo $72$) | $29.0$ / $26.0$ / $27.0$ / **$24.0$** | **$443$ u** ($24 + 76 = 100$) |
| `entrada_G3_dag_paralelo` ($n=10, m=13, B=19, B_{\text{conj}}=35$) | $76$ u (serie: $170$) | $66$ u (B&B, costo $19$; voraz: $67$) | $14.0$ / $16.0$ / $15.0$ / **$14.0$** | **$66$ u** ($14 + 19 = 33 \le 35$) |

### 6.2. Resumen de Validación Experimental (`seed = 2026`, 5 repeticiones)

| Experimento | Modelo Teórico | $R^2$ | Figura |
| :--- | :--- | :---: | :--- |
| DP Mochila 0/1 vs. $n$ ($B=400$) | $\Theta(n \cdot B)$ | **0.9999** | `docs/figuras/fig1_dp_mochila_complejidad.png` |
| DP Mochila 0/1 vs. $B = 2^k$ ($k=7\dots 13$) | $\Theta(n \cdot 2^k)$ | **0.9966** | `docs/figuras/fig1_dp_mochila_complejidad.png` |
| Auditoría Voraz Estándar (peor caso vs. $r$, $n_{\text{aud}}=500$) | $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ | **0.9943** | `docs/figuras/fig2_auditoria_voraz_complejidad.png` |
| Auditoría por Importancia (peor caso vs. $r$, $n_{\text{aud}}=500$) | $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ | **0.9777** | `docs/figuras/fig2_auditoria_voraz_complejidad.png` |
| Ruta Crítica CPM en DAG | $\Theta(n + m)$ | **0.9236** | `docs/figuras/fig3_cpm_dag_complejidad.png` |
| Aceleración Voraz en DAG | $\mathcal{O}(k \cdot n(n+m))$ | **0.9783** | `docs/figuras/fig4_aceleracion_dag_y_conjunta.png` |
| Optimización Conjunta Heurística | $\mathcal{O}(n_{\text{aud}} r^2 + n B_{\text{conj}})$ | **0.9536** | `docs/figuras/fig4_aceleracion_dag_y_conjunta.png` |

* **Verificación de cotas $H_r$ frente a $OPT$:** 159 instancias contrastadas con `auditoria_exacta.py` $\implies$ **0 violaciones** (cardinal, Chvátal e importancia); en instancias extremas canónicas de Chvátal la razón empírica roza la cota ($3.2513$ vs. $H_{14} = 3.2516$, ver `docs/figuras/fig5_verificacion_empirica_cota_Hr.png`).

---

## 7. Supuestos de Modelado y Limitaciones Declaradas

1. **Optimalidad certificada vs. soluciones heurísticas:** Solo se reporta `es_optimo_certificado = True` cuando el algoritmo exacto (DP en cadena o Branch & Bound sin agotar `limite_nodos`) concluye completamente. Los resultados voraces se etiquetan explícitamente como aproximaciones heurísticas.
2. **Escalabilidad de los solucionadores exactos en DAG y Set Cover:** Al tratarse de problemas NP-difíciles (y fuertemente NP-difícil en DAG general según De, Dunne, Ghosh & Wells, 1997), los módulos Branch & Bound están orientados a instancias pequeñas/medianas ($n' \le 25$, $r \le 18$) y certificación experimental; para escalas mayores el modo `"auto"` conmuta a las estrategias polinomiales.
3. **Naturaleza pseudo-polinomial de la DP:** Verificada empíricamente en `fig1` ($R^2 = 0.9966$ frente a $2^k$); si $B$ crece exponencialmente en bits ($B \ge 10^7$), la tabla $(n+1)\times(B+1)$ excede memoria física y deben aplicarse técnicas de escalamiento o FPTAS.
