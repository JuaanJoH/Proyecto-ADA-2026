# Auditoría de Brechas y Plan de Cierre — Entrega Final
**Proyecto Semestral ADAG — Grupo 3 (Ruta)**  
**Documento de referencia:** [`Proyecto_ADAG3.md`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md)  
**Estado actual revisado:** Primera Entrega ([`README.md`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/README.md), [`Manual_Tecnico.md`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Manual_Tecnico.md), [`Informe_Tecnico.pdf`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Informe_Tecnico.pdf) y código en `src/`).

---

## 1. Resumen Ejecutivo: ¿Dónde está el proyecto hoy?

La base implementada actualmente en el repositorio corresponde a la **Primera Entrega** y resuelve correctamente de manera individual el escenario base en serie y la auditoría por costo de interacción:

| Componente del proyecto | Referencia en `Proyecto_ADAG3.md` | Estado actual | Observación principal |
| :--- | :--- | :---: | :--- |
| **Parte 1:** Mochila 0/1 DP (cadena en serie) | [Sección 4.2](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L40-L50) | **Completo** | Implementado en [`aceleracion_dp.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/algorithms/aceleracion_dp.py), formalizado en [`Informe_Tecnico.pdf`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Informe_Tecnico.pdf) (Sección 2, págs. 3–8). |
| **Parte 2:** Cobertura mínima de auditoría (Voraz) | [Sección 4.3](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L52-L59) | **Parcial** | Implementado en [`auditoria_voraz.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/algorithms/auditoria_voraz.py) y formalizado (Sección 3 del informe), pero **falta verificar empíricamente la cota $H_r$**. |
| **Variante 1:** Cobertura ponderada por importancia | [Sección 4.4 (1)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L62) | **Parcial / Desfasado** | [`auditoria_ponderada.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/algorithms/auditoria_ponderada.py) pondera por **costo de interacción**, mientras [`io_handler.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/utils/io_handler.py#L70-L74) descarta el campo `importancia` de cada riesgo. |
| **Variante 2:** Optimización conjunta bajo presupuesto | [Sección 4.4 (2)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L63) | **Incompleto** | [`main.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/main.py#L94-L102) solo verifica la suma posterior; no optimiza de forma simultánea. |
| **Variante 3:** Flujo paralelo en DAG ($\mathcal{O}(n+m)$) | [Sección 4.4 (3)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L64) | **Falta por completo** | El campo `"flujo"` del JSON se ignora y todo asume cadena estricta en serie. |
| **Validación experimental:** Instancias crecientes + gráficas | [Secciones 2 y 5](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L21-L23) | **Falta por completo** | Solo existe un único caso (`n = 20`), sin generador sintético ni gráficas $T_{\text{medido}}$ vs. $T_{\text{teórico}}$. |
| **Documentación final y repositorio** | [Sección 5](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L68-L73) | **Pendiente actualización** | Todos los docs dicen *"Primera Entrega"* y falta `requirements.txt`. |

---

## 2. Detalle de Brechas y Qué Falta por Hacer

### 2.1. Variante Obligatoria 3: Etapas en Paralelo sobre DAG General
* **Requisito en [`Proyecto_ADAG3.md` (Sección 4.4, ítem 3)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L64):**
  > *"Etapas en paralelo dentro del flujo (un grafo acíclico dirigido general en lugar de una cadena): la ruta crítica ya no es la suma de todas las etapas, y se exige primero un algoritmo de ruta más larga en un grafo acíclico dirigido (programación dinámica sobre el orden topológico, $T(n, m) = O(n + m)$ con $m$ aristas) antes de decidir qué acelerar."*
* **Estado en el código actual:**
  * [`entrada_G3_mochila_20_nodos.json`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/data/casos/entrada_G3_mochila_20_nodos.json#L8-L85) ya contiene el arreglo `"flujo"` con aristas `{"origen": ..., "destino": ...}`.
  * Sin embargo, [`cargar_caso_prueba`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/utils/io_handler.py#L41-L120) no lee `"flujo"`, [`CasoPruebaEntrada`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/models/caso_prueba_entrada.py#L7-L14) no almacena el grafo, y [`calcular_aceleracion_optima_dp`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/algorithms/aceleracion_dp.py#L139-L140) calcula la duración como `sum(e.duracion_original for e in etapas) - ahorro_optimo`.
  * Esta limitación está reconocida explícitamente en [`Manual_Tecnico.md` (Sección 7, numeral 3)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Manual_Tecnico.md#L240).
* **Qué falta implementar y documentar:**
  1. **Modelo de grafo DAG:** Representar vértices (etapas) y aristas dirigidas (`flujo`) en `src/models/`, validando aciclicidad y leyendo `"flujo"` desde `io_handler.py`.
  2. **Algoritmo de ruta más larga en DAG ($\mathcal{O}(n + m)$):**
     * Implementar ordenamiento topológico (Kahn o DFS) + programación dinámica sobre el orden topológico para calcular los tiempos de inicio/fin más tempranos y la **duración de la ruta crítica** (makespan) junto con la reconstrucción de los nodos críticos.
     * Incluir la deducción formal paso a paso de $T(n, m) = \mathcal{O}(n + m)$ en el informe.
  3. **Aceleración bajo presupuesto $B$ en un DAG:**
     * A diferencia de una cadena en serie, acelerar una etapa fuera de la ruta crítica no reduce el tiempo total del proyecto, y acelerar mucho una etapa crítica puede transferir el cuello de botella a una rama paralela.
     * Diseñar e implementar la estrategia de optimización sobre el DAG (por ejemplo: algoritmo exacto —búsqueda/Branch & Bound/DP sobre estados o subconjuntos factibles— y/o algoritmo heurístico/aproximado que acelere iterativamente etapas sobre la ruta crítica recalculando el camino crítico en $\mathcal{O}(n + m)$), deduciendo su función de eficiencia $T(n, m, B)$.
     * Demostrar en el informe que la cadena en serie es un caso particular del DAG (donde $m = n - 1$ y toda etapa pertenece a la ruta crítica).

---

### 2.2. Variante Obligatoria 2: Optimización Conjunta Bajo Presupuesto Único
* **Requisito en [`Proyecto_ADAG3.md` (Sección 4.4, ítem 2)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L63):**
  > *"Combinar las dos partes: decidir simultáneamente cómo acelerar el flujo y qué auditar, bajo un presupuesto conjunto."*
* **Estado en el código actual:**
  * [`main.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/main.py#L35-L102) ejecuta primero la aceleración con el presupuesto fijo `B = 72`, luego ejecuta la auditoría de manera independiente y, al final, solo suma `presupuesto_usado + costo_total` para verificar si cabe en `presupuesto_conjunto = 100`.
  * En [`Informe_Tecnico.pdf` (Sección 4.4, pág. 15)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Informe_Tecnico.pdf), el propio resultado evidencia que con voraz estándar la suma da `72 + 29 = 101 > 100` (**EXCEDE**), sin que exista un algoritmo que reajuste o decida conjuntamente la asignación de capital entre acelerar y auditar.
* **Qué falta implementar y documentar:**
  1. **Algoritmo de decisión conjunta:**
     * Dado un presupuesto conjunto global $B_{\text{conj}}$, decidir simultáneamente $(X, Y)$ —qué etapas acelerar y qué interacciones auditar— tal que:
       $$\sum_{i=1}^{n} c_i x_i + \sum_{j=1}^{m_{\text{aud}}} w_j y_j \le B_{\text{conj}}$$
       garantizando la cobertura completa del universo de riesgos $U$ y minimizando la duración final del flujo (tanto en serie como en DAG).
     * Por ejemplo: plantear la descomposición/búsqueda sobre el reparto presupuestal $(b_{\text{acel}}, b_{\text{aud}})$ con $b_{\text{acel}} = B_{\text{conj}} - \text{costo}(Y)$ o formulando la optimización integrada (aprovechando la tabla DP ya calculada hasta $B_{\text{conj}}$ para consultar el ahorro óptimo para el presupuesto remanente $B_{\text{conj}} - \text{costo}_{\text{auditoría}}$ en $\mathcal{O}(1)$).
  2. **Análisis teórico en el informe:** Formalizar el problema acoplado (entradas, salidas, función objetivo, restricciones conjuntas) y deducir su función de eficiencia $T(\cdot)$.

---

### 2.3. Variante Obligatoria 1: Ponderación por Importancia de Categorías de Riesgo y Adaptación de $H_r$
* **Requisito en [`Proyecto_ADAG3.md` (Sección 4.4, ítem 1)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L62):**
  > *"Categorías de riesgo con distinta importancia (cobertura ponderada), que cambia ligeramente la cota $H_r$ y exige adaptarla."*
* **Estado en el código actual:**
  * [`entrada_G3_mochila_20_nodos.json`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/data/casos/entrada_G3_mochila_20_nodos.json#L86-L120) define explícitamente el atributo `"importancia"` para cada categoría (`R01: 4`, `R02: 5`, `R03: 2`, etc.).
  * Sin embargo, [`io_handler.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/utils/io_handler.py#L70-L74) extrae únicamente `str(r["id"])` e ignora `"importancia"`.
  * El algoritmo en [`auditoria_ponderada.py`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/src/algorithms/auditoria_ponderada.py#L42-L44) implementa el *Weighted Set Cover* clásico de Chvátal ponderado por el **costo $w_j$ de la interacción** ($\text{ratio} = w_j / |S_j \cap U_{\text{restante}}|$), pero no considera la **importancia heterogénea de las categorías de riesgo**.
* **Qué falta implementar y documentar:**
  1. **Soporte de `importancia` en modelos e I/O:** Guardar el peso/importancia $p_k > 0$ de cada categoría $R_k \in U$ en `CasoPruebaEntrada` (sin romper los casos sin importancia, usando `1.0` por defecto).
  2. **Criterio voraz adaptado a importancia de riesgos:**
     * Modelar cómo interviene la importancia $p_k$ de cada riesgo (por ejemplo: cobertura ponderada donde el beneficio marginal de una interacción es $\sum_{R_k \in S_j \cap U_{\text{rest}}} p_k$, minimizando el ratio $\frac{w_j}{\sum_{R_k \in S_j \cap U_{\text{rest}}} p_k}$ o maximizando importancia mitigada bajo presupuesto / priorizando riesgos críticos).
  3. **Adaptación formal de la cota $H_r$ en el informe:**
     * Ajustar la demostración del Teorema 5 ([`Informe_Tecnico.pdf`, pág. 13](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Informe_Tecnico.pdf)) para derivar cómo cambia la cota armónica cuando los elementos del universo tienen pesos/importancias $p_k$ distintas (explicando explícitamente el efecto sobre el factor armónico $H$).

---

### 2.4. Validación Experimental, Generación Sintética y Gráficas (Muy Crítico)
* **Requisitos en [`Proyecto_ADAG3.md` (Sección 2, Sección 4.3, Sección 5 y Sección 8)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L14-L23):**
  * **Sección 2 (cuarto punto):** *"una validación experimental, esto implica medir el tiempo real de ejecución para valores crecientes de $n$, graficar los resultados, y contrastar el crecimiento observado contra el crecimiento que predice la función $T(n)$ deducida teóricamente, como lo hemos hecho en clase."*
  * **Sección 2 (advertencia explícita):** *"Un informe que solo reporte '......tardó X segundos' sin la formalidad requerida, no cumple el nivel del curso, sin importar qué tan bien funcione el código."*
  * **Sección 4.3:** *"citando y verificando empíricamente su cota clásica de aproximación"* ($H_r \approx \ln(r) + 1$).
  * **Sección 5 (Implementación):** *"código reproducible con generación de instancias sintéticas de tamaño creciente (al menos 5 tamaños distintos de $n$, en un rango suficiente para observar el crecimiento asintótico), medición de tiempos, y gráfica de tiempo contra $n$."*
  * **Sección 7 (Evaluación):** La validación experimental vale el **10%** directo de la nota final (más su impacto en la sustentación, que vale el **45%**).
* **Estado actual:**
  * Solo se ha probado **una única instancia** ([`entrada_G3_mochila_20_nodos.json`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/data/casos/entrada_G3_mochila_20_nodos.json) con $n=20, B=72, r=12$), reportada en la Sección 4 de [`Informe_Tecnico.pdf`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Informe_Tecnico.pdf) (págs. 13–15) con tiempos inferiores a 1 ms.
* **Qué falta implementar y documentar:**
  1. **Generador reproducible de instancias sintéticas:**
     * Crear un módulo (p. ej. `src/utils/generador_sintetico.py`) con semilla aleatoria (`seed`) fija y parámetros configurables $(n, m, B, r, n_{\text{audit}}, B_{\text{conj}})$.
     * Garantizar factibilidad en las instancias generadas (DAG acíclico válido, $t_i > d_i > 0$, y $\bigcup S_j = U$).
  2. **Batería de experimentos con $\ge 5$ tamaños crecientes de $n$:**
     * Definir escalas donde el crecimiento asintótico sea medible y no quede oculto por ruido del sistema operativo (por ejemplo, $n \in \{50, 200, 500, 1000, 2500, 5000\}$ o rangos adaptados a cada algoritmo, ejecutando múltiples repeticiones por punto para obtener media y desviación estándar):
       * **DP Mochila 0/1:** Variar $n$ con $B$ fijo, y también variar $B$ con $n$ fijo (para evidenciar empíricamente $\Theta(n \cdot B)$ y el crecimiento exponencial respecto a la longitud en bits $k$ de $B$).
       * **Voraz Estándar y Ponderado:** Variar $n$ y $r$ (para contrastar $\mathcal{O}(n \cdot r^2)$).
       * **Ruta más larga en DAG:** Variar $n$ y $m$ (para contrastar $\mathcal{O}(n + m)$).
       * **Aceleración en DAG y Algoritmo Conjunto:** Medir sus tiempos frente a sus parámetros de crecimiento.
  3. **Gráficas y contraste teórico-experimental:**
     * Generar gráficas (con `matplotlib`) guardadas en `docs/figuras/` o `data/graficas/`:
       * Tiempo observado vs. tamaño $n$ (comparado con la curva teórica $c \cdot T_{\text{teórico}}(n)$ o razón $T_{\text{observado}} / T_{\text{teórico}}$ para demostrar convergencia constante/acotada).
  4. **Verificación empírica de la cota $H_r$:**
     * Implementar un solucionador exacto pequeño (fuerza bruta / backtracking) para Set Cover en instancias pequeñas/medianas ($r \le 15, n \le 25$) con el fin de obtener el verdadero $OPT$, comparar la razón empírica $SOL_{\text{voraz}} / OPT$ frente a la cota teórica $H_r = \sum_{k=1}^r \frac{1}{k}$, y graficar o tabular los resultados.

---

### 2.5. Actualización del Informe Técnico, Documentación y Higiene del Repositorio

1. **Actualizar [`Informe_Tecnico.pdf`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Informe_Tecnico.pdf):**
   * Cambiar el alcance de *"Primera Entrega"* a **Entrega Final**.
   * Añadir las secciones formales completas para:
     * **Variante 1:** Cobertura ponderada por importancia de riesgos y adaptación de la cota $H_r$.
     * **Variante 2:** Optimización conjunta bajo presupuesto único y deducción de su $T(\cdot)$.
     * **Variante 3:** Flujo en DAG general, algoritmo de ordenamiento topológico + ruta más larga ($\mathcal{O}(n + m)$) y aceleración en DAG.
     * **Validación Experimental:** Diseño del experimento sintético, tablas multi-tamaño, gráficas $T_{\text{medido}}$ vs. $T_{\text{teórico}}$, verificación empírica del carácter pseudo-polinomial de DP y verificación empírica de la cota $H_r$.
   * **Revisión puntual de la reducción de Parte 2:** En [la Sección 4.3 de `Proyecto_ADAG3.md`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L57) se pide *"presentar la reducción formal desde 3-Cobertura de Conjuntos o la reducción estándar del curso"*. El informe actual (Sección 3.2, págs. 8–11) presenta la reducción clásica desde *Vertex Cover* (que es completamente válida para demostrar NP-completitud de *Set Cover*); conviene confirmar con la docente si *Vertex Cover* corresponde a la reducción estándar vista en clase o agregar brevemente la equivalencia/reducción desde 3-Set Cover / 3-SAT si ella la exige explícitamente.
2. **Higiene del repositorio:**
   * Crear `requirements.txt` en la raíz de `Proyecto-ADA-2026/` (referenciado en [`Manual_Tecnico.md` línea 25](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Manual_Tecnico.md#L25), pero actualmente ausente en disco), incluyendo las librerías usadas para benchmarking y gráficas (p. ej., `matplotlib`, `numpy` si aplica).
   * Actualizar [`README.md`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/README.md) y [`Manual_Tecnico.md`](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto-ADA-Final/Proyecto-ADA-2026/docs/Manual_Tecnico.md) con los nuevos módulos, esquemas JSON (`flujo`, `importancia`, resultados de DAG y optimización conjunta) e instrucciones para reproducir experimentos y gráficas.
   * Verificar que `data/resultados/` contenga las salidas reproducibles de ejecución o quede documentado cómo regenerarlas.

---

### 2.6. Preparación para las Sustentaciones (45% de la Nota)
* **Referencia:** [`Proyecto_ADAG3.md` (Secciones 5 y 7)](file:///c:/Users/lina/Desktop/2026-2/ADA/Proyecto_ADAG3.md#L72-L73).
* **Sustentación grupal (15–20 minutos):**
  * Explicar y defender **sin ayuda de notas**:
    1. La reducción formal de NP-dureza de ambas partes (desde Mochila 0/1 para aceleración y desde Vertex Cover / Set Cover para auditoría).
    2. La deducción paso a paso de la función de eficiencia $T(n, B) = \Theta(n \cdot B)$ (y por qué es pseudo-polinomial), $T(n, r) = \mathcal{O}(n \cdot r^2)$, $T(n, m) = \mathcal{O}(n + m)$ en DAG, y la cota armónica $H_r$.
    3. El contraste entre las curvas experimentales medidas y las curvas teóricas.
* **Sustentación individual:**
  * Cada integrante debe estar en capacidad de explicar, trazar o modificar en vivo cualquier algoritmo, modelo o script de experimentación del repositorio.

---

## 3. Lista de Verificación Accionable (Checklist de Cierre)

- [ ] **Código — DAG y Ruta Crítica:** Leer `"flujo"` en `io_handler.py`, modelar DAG, implementar ruta más larga sobre orden topológico en $\mathcal{O}(n+m)$ y aceleración bajo presupuesto $B$ en DAG.
- [ ] **Código — Variante 1 (Importancia):** Leer `"importancia"` de cada riesgo en `io_handler.py` y adaptar `auditoria_ponderada.py` para contemplar importancia de categorías de riesgo.
- [ ] **Código — Variante 2 (Conjunto):** Implementar algoritmo de optimización simultánea de aceleración + auditoría bajo `presupuesto_conjunto`.
- [ ] **Código — Experimentación:** Crear generador de instancias sintéticas ($\ge 5$ tamaños de $n$), script de benchmarks con repeticiones, solucionador exacto pequeño para verificar $H_r$ y generación automática de gráficas comparativas contra $T(n)$.
- [ ] **Repositorio:** Añadir `requirements.txt` y actualizar `README.md` y `docs/Manual_Tecnico.md`.
- [ ] **Informe Técnico:** Incorporar las 3 variantes completas, la adaptación de la cota $H_r$, las gráficas experimentales y el análisis teórico-práctico en `docs/Informe_Tecnico.pdf`.
- [ ] **Sustentación:** Ensayar exposición grupal (15–20 min sin notas) y dominio individual completo del código y demostraciones.
