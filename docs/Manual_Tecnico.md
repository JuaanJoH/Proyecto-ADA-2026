# Manual Técnico: Sistema de Optimización de Flujo y Auditoría
## Proyecto Semestral ADAG — Grupo 3 (Ruta) | Segunda Entrega (Actualización Incremental)
**Integrantes:** Juan José Hernández Velásquez, Víctor Manuel Valencia Álvarez  
**Repositorio:** `Proyecto-ADA`

---

## 1. Resumen Ejecutivo y Alcance

Este sistema implementa la solución completa, formal y reproducible para el proyecto semestral de **Análisis y Diseño de Algoritmos (ADAG)**. Conserva íntegramente los módulos de la **Primera Entrega** y extiende el sistema con los formatos y módulos nuevos de la **Segunda Entrega (Grupo 3 — 2 integrantes)**:
1. **Maximizar la aceleración temporal** de una cadena de $n$ etapas dispuestas en serie bajo una restricción de presupuesto financiero $B$, empleando **Programación Dinámica (Mochila 0/1)** con tiempo de ejecución pseudo-polinomial exacto $\Theta(n \cdot B)$.
2. **Minimizar la cardinalidad** de las interacciones necesarias para auditar la totalidad de riesgos normativos del sistema mediante un **Algoritmo Voraz Estándar (Set Cover)** con verificación global previa de factibilidad y cota armónica $H_r \le \ln(r) + 1$.
3. **Pieza 1 — Minimizar el costo monetario global de auditoría** mediante la **Auditoría Ponderada por Costo (Chvátal, 1979)** con traza completa de cada elección, cálculo explícito de la cota **$H(d) = \sum_{k=1}^{d} \frac{1}{k}$** ($d = \max_j |S_j \cap U|$) y contraste frente al solucionador exacto *Branch & Bound* (`auditoria_exacta.py`).
4. **Pieza 2 — Optimizar bajo un solo presupuesto $B$ para auditar y acelerar (`optimizacion_conjunta.py`):** La cobertura de costo mínimo deja el remanente $b^* = \lfloor B - C_{\text{aud}}(Y^*) \rfloor$ para la mochila y, consultando la **última fila de la programación dinámica (`DP[n][0..b*]`)**, reporta cuánta reducción de tiempo se pierde si la cobertura la hace el voraz.
5. **Pieza 3 — Paralelo sin cruce y flujos generales en DAG (`orden_topologico.py`, `ruta_critica_dag.py`, `aceleracion_dag.py`):** Calcula la duración como la ruta más larga en $\Theta(n + m)$ (tomando la ruta crítica lexicográficamente menor si hay empate), implementa la heurística voraz con desempate por mayor $d_i/c_i$, mayor $d_i$ y menor índice, y certifica el óptimo exacto (coincidiendo sobre cadenas con la mochila de la Primera Entrega).

---

## 2. Arquitectura de Software y Principios de Diseño

La estructura del repositorio conserva intactos los módulos originales de la Primera Entrega e incorpora únicamente los modelos, algoritmos, pruebas y utilidades experimentales nuevos:

```text
Proyecto-ADA/
├── main.py                                    # Punto de entrada CLI: orquesta, mide y exporta
├── experimentos.py                            # [NUEVO] CLI experimental reproducible (seed=2026) y gráficas
├── requirements.txt                           # Dependencias de entorno (matplotlib>=3.8.0 para gráficas)
├── data/
│   ├── casos/                                 # Casos JSON (base 20 nodos, variante_1..4, control B=4, invalidos/)
│   ├── casos_sinteticos/                      # [NUEVO] 5 instancias DAG sintéticas reproducibles (n=25..400)
│   └── resultados/                            # JSONs exportados con métricas, tiempos, trazas y experimentos
├── src/
│   ├── models/
│   │   ├── etapa.py                           # Dataclass de etapa (duración, costo aceleración, reducción)
│   │   ├── interaccion.py                     # Dataclass de interacción de auditoría (costo, riesgos, etapa_id)
│   │   ├── caso_prueba_entrada.py             # Estructura agregada de entrada (retrocompatible + DAG)
│   │   ├── paso_decision_dp.py                # Modelo de trazabilidad para reconstrucción DP
│   │   ├── paso_traza_voraz.py                # Modelo de trazabilidad para Voraz estándar
│   │   ├── paso_traza_ponderada.py            # Modelo de trazabilidad para Voraz con ratios Chvátal
│   │   ├── resultado_aceleracion.py           # Resultado DP Mochila 0/1
│   │   ├── resultado_auditoria.py             # Resultado auditoría (actualizado con d y cota H(d))
│   │   ├── resultado_ejecucion_caso.py        # Contenedor integral de salida JSON
│   │   ├── arista_flujo.py                    # [NUEVO] Arista dirigida origen -> destino sin auto-bucles
│   │   ├── grafo_flujo.py                     # [NUEVO] DAG G=(V,E) validado con Kahn en __post_init__
│   │   ├── categoria_riesgo.py                # [NUEVO] Categoría de riesgo con importancia p_k > 0
│   │   ├── resultado_auditoria_exacta.py      # [NUEVO] Salida del Set Cover exacto Branch & Bound
│   │   ├── resultado_auditoria_importancia.py # [NUEVO] Salida de auditoría ponderada por importancia
│   │   ├── resultado_optimizacion_conjunta.py # [NUEVO] Salida de presupuesto único y última fila DP
│   │   ├── resultado_ruta_critica.py          # [NUEVO] Salida de ruta más larga (ES/EF/LS/LF, holgura)
│   │   └── resultado_aceleracion_dag.py       # [NUEVO] Salida y traza de aceleración en DAG
│   ├── algorithms/
│   │   ├── aceleracion_dp.py                  # Solución exacta DP Mochila 0/1 y Backtracking
│   │   ├── auditoria_voraz.py                 # Heurística voraz cardinal estándar
│   │   ├── auditoria_ponderada.py             # Pieza 1: Voraz ponderada por costo (Chvátal 1979, cota H(d))
│   │   ├── auditoria_exacta.py                # [NUEVO] Set Cover exacto Branch & Bound (costo y cardinalidad)
│   │   ├── auditoria_importancia.py           # [NUEVO] Extensión por importancia heterogénea de riesgos
│   │   ├── optimizacion_conjunta.py           # [NUEVO] Pieza 2: Cobertura mínima + mochila con última fila DP
│   │   ├── orden_topologico.py                # [NUEVO] Algoritmo de Kahn Theta(n+m) y extractor de ciclos
│   │   ├── ruta_critica_dag.py                # [NUEVO] Pieza 3a: Ruta más larga en DAG Theta(n+m) lex-menor
│   │   └── aceleracion_dag.py                 # [NUEVO] Pieza 3b: Heurística d_i/c_i, delegación DP y B&B
│   └── utils/
│       ├── io_handler.py                      # Serialización/deserialización dual JSON (actualizado para DAG)
│       ├── timer.py                           # Medición con time.perf_counter() de alta resolución
│       ├── generador_sintetico.py             # [NUEVO] Generador sintético por semilla e instancias extremas
│       ├── analisis_experimental.py           # [NUEVO] Motor estadístico y regresión por mínimos cuadrados
│       └── graficador_experimental.py         # [NUEVO] Exportación headless de las 5 figuras PNG
├── tests/                                     # [NUEVO] Suite automatizada unittest (19 pruebas en 3 módulos)
└── docs/
    ├── Informe_Tecnico.tex                    # Fuente LaTeX reproducible del Informe Técnico
    ├── Informe_Tecnico.pdf                    # Documento PDF compilado final
    ├── Manual_Tecnico.md                      # Este manual técnico
    └── figuras/                               # [NUEVO] Gráficas experimentales fig1..fig5.png
```

### 2.1. Separación Estricta de Responsabilidades (SoC)
* **Capa de Entrada/Salida (`src/utils/io_handler.py`):** Encargada exclusiva de deserializar archivos JSON, validar formatos duales (soporta tanto el formato nativo simplificado como el esquema enriquecido oficial con `"id_caso"` o `"caso"`, `"flujo"` y `variaciones_auditoria`), y serializar los resultados con indentación y tipado seguro.
* **Capa de Dominio (`src/models/`):** Modelos de datos desacoplados definidos con `@dataclass`, asegurando validación e invariantes en cada entidad (incluyendo validación estricta de aciclicidad en `GrafoFlujo`).
* **Capa Algorítmica Pura (`src/algorithms/`):** Funciones sin efectos colaterales de terminal o disco (`pure functions`), que operan sobre modelos inmutables/listas y retornan objetos de resultado enriquecidos con su traza.
* **Capa de Orquestación (`main.py` y `experimentos.py`):** CLIs construidas con `argparse` que administran parámetros de entrada, cronometran mediante `time.perf_counter()` y exportan resúmenes reproducibles.

### 2.2. Clean Code y Tipado Estático
* **Tipado Explícito:** Cobertura de anotaciones con `typing` (`List`, `Dict`, `Set`, `Union`, `Optional`, `Any`, `Sequence`, `Mapping`).
* **Cero Hardcoding:** Toda la ejecución y los desempates dependen estrictamente de las reglas matemáticas generales y de los archivos JSON provistos.
* **Nombres Autodocumentados:** Métodos expresivos como `construir_tabla_dp`, `reconstruir_solucion_optima`, `seleccionar_cobertura_voraz`, `seleccionar_cobertura_ponderada`, `seleccionar_cobertura_exacta`, `optimizar_flujo_y_auditoria_conjunta`, `calcular_ruta_critica` y `acelerar_dag`.

---

## 3. Especificación Técnica de los Algoritmos

### 3.1. Aceleración Óptima de la Cadena (`aceleracion_dp.py`) — *Base Primera Entrega*
* **Problema Equivalente:** Mochila 0/1 entera clásica sobre $t_i \ge 0, c_i \ge 0, 0 \le d_i \le t_i$.
* **Ecuación de Recurrencia (Bellman):**
  $$\text{DP}[i][b] = \begin{cases} 
  0 & \text{si } i=0 \\
  \text{DP}[i-1][b] & \text{si } c_i > b \\
  \max\big(\text{DP}[i-1][b], \; \text{DP}[i-1][b - c_i] + d_i\big) & \text{si } c_i \le b
  \end{cases}$$
* **Complejidad:** Temporal $\Theta(n \cdot B)$ (pseudo-polinomial $\Theta(n \cdot 2^k)$ en $k = \lfloor \log_2 B \rfloor + 1$) y espacial $\Theta(n \cdot B)$.

### 3.2. Cobertura Mínima de Auditoría - Voraz Estándar (`auditoria_voraz.py`) — *Base Primera Entrega*
* **Objetivo:** Minimizar $|\mathcal{C}|$ sujeto a $\bigcup_{S_j \in \mathcal{C}} S_j = U$, previa verificación global $\bigcup_{j=1}^{n_{\text{aud}}} S_j = U$ en $\mathcal{O}(n_{\text{aud}} \cdot r)$.
* **Criterio de Selección:** $S^* = \arg\max_{S_j} |S_j \cap U_{\text{restante}}|$ (desempate por menor ID).
* **Complejidad Temporal:** $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ en el peor caso ($r = |U|$).

### 3.3. Pieza 1: Cobertura Ponderada por Costo (`auditoria_ponderada.py`, `auditoria_exacta.py`)
* **Problema Equivalente:** *Weighted Set Cover* (Chvátal, 1979).
* **Criterio de Selección:** En cada iteración $t$, selecciona la interacción que minimiza el costo marginal por nuevo riesgo cubierto:
  $$j_t^* = \arg\min_{\substack{j \\ |S_j \cap U_t| > 0}} \frac{w_j}{|S_j \cap U_t|}$$
  (desempate simétrico: mayor $|S_j \cap U_t|$ y luego menor ID; soporta exclusión mutua y *upgrade* por `etapa_id`).
* **Garantía Teórica Citada:** Sea $d = \max_{1 \le j \le n_{\text{aud}}} |S_j \cap U|$. El costo entregado cumple:
  $$\text{Costo}(\text{Voraz}) \le H(d) \cdot OPT \le H_r \cdot OPT, \qquad H(d) = \sum_{k=1}^{d} \frac{1}{k}.$$
* **Certificación de $OPT$ (`auditoria_exacta.py` — Módulo Nuevo):** *Branch & Bound* con máscaras de bits, eliminación por dominancia y cota inferior admisible por empaquetamiento de riesgos disjuntos (peor caso $\mathcal{O}(n_{\text{aud}}^r)$).
* **Complejidad Temporal del Voraz:** $\mathcal{O}(n_{\text{aud}} \cdot r^2)$.

### 3.4. Pieza 2: Presupuesto Único $B$ para Auditar y Acelerar (`optimizacion_conjunta.py`) — *Módulo Nuevo*
* **Descomposición Exacta:** Dado un presupuesto único $B$, como la reducción máxima en la mochila $\text{DP}[n][b]$ es monótona no decreciente en $b$, la cobertura de auditoría de costo mínimo $Y^*$ deja el máximo presupuesto restante $b^* = \lfloor B - C_{\text{aud}}(Y^*) \rfloor$ y alcanza el óptimo global.
* **Pérdida del Voraz con la Última Fila de la DP:** Se construye una única tabla `tabla_dp = construir_tabla_dp(etapas, b*)` en $\Theta(n \cdot b^*) \subseteq \mathcal{O}(n \cdot B)$ y se lee su última fila `ultima_fila = tabla_dp[n]` en $\mathcal{O}(1)$ para reportar exactamente cuánta reducción se pierde si audita el voraz (sin poda artificial):
  $$\Delta_{\text{pérdida}} = \text{DP}[n][b^*] - \text{DP}[n]\big[\lfloor B - C_{\text{aud}}(Y_{\text{voraz}}) \rfloor\big].$$

### 3.5. Pieza 3: Paralelo sin Cruce y Ruta Crítica en DAG (`orden_topologico.py`, `ruta_critica_dag.py`, `aceleracion_dag.py`) — *Módulos Nuevos*
* **Duración por Ruta Más Larga en $\Theta(n + m)$:** Ordenamiento topológico de Kahn ($\Theta(n+m)$, rechazando ciclos) seguido de DP hacia adelante ($ES, EF$) y hacia atrás ($LS, LF$, holgura $H = LS - ES$). Si hay varias rutas críticas de duración $M$, elige en $\Theta(n+m)$ la **lexicográficamente menor** desde el origen seleccionando en reversa el sucesor crítico tenso ($EF(u) = LS(w)$) de menor ID.
* **Heurística y Regla de Desempate (`acelerar_dag_voraz`):** Ordena las etapas con $d_i > 0$ mediante aritmética entera exacta por **mayor razón $d_i / c_i$; si empatan, mayor $d_i$ y luego menor índice de etapa** ($0 \dots n-1$), incorporando aquellas con $c_i \le B_{\text{rest}}$ en $\mathcal{O}(n \log n + n + m)$ (también disponible la variante iterativa sobre la ruta crítica actual en `--metodo-dag voraz_critico`, $\mathcal{O}(n(n+m))$).
* **Óptimo Exacto y Equivalencia con Cadena:** Si `grafo.es_cadena_en_serie` es verdadero, delega directamente en `aceleracion_dp.py` ($\Theta(n\cdot B)$), garantizando coincidencia exacta con la mochila de la Primera Entrega; en DAGs con ramas paralelas ejecuta *Branch & Bound* con reducción exacta de dominio y doble cota inferior en $\mathcal{O}(2^{n'}(n+m))$.

---

## 4. Esquemas JSON de Entrada y Salida (Formatos Actualizados)

### 4.1. Formato de Entrada (`data/casos/*.json`)
Conserva el esquema de la Primera Entrega y añade soporte para `"caso"` (alias de `"id_caso"`), `"flujo"` como lista de aristas arbitrarias de un DAG acíclico (si se omite, infiere cadena en serie; si es `[]`, etapas totalmente paralelas) y `"variante"` en `"parametros"`:
```json
{
  "caso": "variante_3",
  "parametros": {
    "variante": "paralelo_sin_cruce",
    "numero_etapas": 10,
    "presupuesto_aceleracion_B": 20,
    "numero_categorias_riesgo": 1
  },
  "flujo": [
    { "origen": "E01", "destino": "E02" },
    { "origen": "E01", "destino": "E05" }
  ],
  "categorias_riesgo": [
    { "id": "R1", "categoria": "r1", "importancia": 1 }
  ],
  "etapas": [
    {
      "id": "E01",
      "duracion_normal": 10,
      "costo_aceleracion": 4,
      "reduccion_tiempo_si_acelera": 3,
      "variaciones_auditoria": [
        { "id": "completa", "costo": 1, "riesgos_cubiertos": ["R1"] }
      ]
    }
  ]
}
```

### 4.2. Formato de Salida Exportado (`data/resultados/*_resultado.json`)
Conserva intactas todas las llaves de la Primera Entrega (`aceleracion_dp`, `auditoria_voraz`, `auditoria_ponderada`, `tiempos_ejecucion_segundos`) e incorpora los campos nuevos:
* En `auditoria_ponderada` y `auditoria_voraz`: `tamano_max_conjunto_d`, `cota_armonica_Hd`, `cota_armonica_Hr`.
* `auditoria_exacta`: `costo_total` ($OPT$), `interacciones_seleccionadas`, `es_optimo_certificado`, `nodos_explorados` y `comparativa_cotas` (`cota_Hd`, `cumple_cota_Hd`).
* `optimizacion_conjunta`: `costo_auditoria`, `costo_aceleracion`, `duracion_final`, `ahorro_tiempo`, `ultima_fila_dp`, `perdida_reduccion_voraz_ponderado`, `perdida_reduccion_voraz_estandar` y `comparativa_repartos`.
* `ruta_critica_dag` y `aceleracion_dag`: `duracion_critica`, `camino_critico` (lex-menor), `tiempos_por_etapa`, `traza_iteraciones` y `comparativa_metodos` (cuando se invoca `--metodo-dag todos`).

---

## 5. Instrucciones de Uso y Comandos CLI

```powershell
# Caso base de la Primera Entrega (20 etapas en serie)
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json --verbose

# Pieza 1: Auditoría ponderada por costo (variante_1.json)
python main.py --input data/casos/variante_1.json --verbose

# Pieza 2: Un solo presupuesto B para auditar y acelerar (variante_2.json)
python main.py --input data/casos/variante_2.json --verbose

# Pieza 3: Caso de control guía B=4 ({B}->35 vs {C}->28) y caso paralelo sin cruce B=20
python main.py --input data/casos/control_G3_paralelo_B4.json --metodo-dag todos --verbose
python main.py --input data/casos/variante_3.json --metodo-dag todos --verbose

# Validación experimental reproducible (seed=2026) y pruebas unitarias (19 tests)
python experimentos.py --seed 2026
python -m unittest discover -s tests -v
```

---

## 6. Resultados Verificados sobre Casos Oficiales y Experimentos

| Caso | Ruta Crítica Inicial | Heurística / Voraz | Óptimo Certificado | Métrica Clave |
| :--- | :---: | :---: | :---: | :--- |
| `entrada_G3_mochila_20_nodos` | $501$ u | Aud. pond.: $26.00$ | Serie: **$446$ u**; Conjunta: **$443$ u** | $H(4)=2.0833$; pérdida `DP[20]`: **$2$ u** (pond.) / **$4$ u** (est.) |
| `variante_1` (Pieza 1) | $90$ u | `E03,E01,E10,E09` $\to$ **$16.00$** | `E01,E05,E06` $\to$ **$13.00$** | $16/13 = 1.2308 \le H(3) = 1.8333$ |
| `variante_2` (Pieza 2, $B=30$) | $120$ u | Pond.: $10.0 \to b=20 \to M=93$ | Mín.: $7.0 \to b^*=23 \to$ **$M=89$** | Pérdida en `DP[10]`: **$4$ u** (pond.) / **$7$ u** (est.) |
| `control_G3_paralelo_B4` ($B=4$) | $35$ u | **`['B']` $\to 35$ u** | **`['C']` $\to 28$ u** (`A->B->D`) | Control exacto Guía Segunda Entrega |
| `variante_3` (Pieza 3, $B=20$) | $69$ u | `E02,E03,E06,E07,E09` $\to$ **$57$ u** | `E01,E02,E07,E10` $\to$ **$48$ u** | Costo óptimo $19/20$ |

* **Ajustes teóricos (`seed = 2026`, `data/resultados/resumen_experimentos.md`):** DP vs. $n$ ($R^2 = 0.9997$), DP vs. $2^k$ ($R^2 = 1.0000$), Voraz Estándar ($R^2 = 0.9586$), Pieza 1 Chvátal ($R^2 = 0.9746$), Pieza 2 Exacto+DP ($R^2 = 0.9956$), Pieza 3a Ruta Crítica $\Theta(n+m)$ ($R^2 = 0.9966$), Pieza 3b Heurística DAG ($R^2 = 0.9398$), y **0 violaciones** a $H(d)$, $H_r$ e importancia sobre **159 instancias**.

---

## 7. Limitaciones del Sistema y Escalabilidad

1. **Naturaleza Pseudo-Polinomial de DP:** La matriz $(n+1) \times (B+1)$ crece exponencialmente con el número de bits $k$ de $B$ ($\Theta(n \cdot 2^k)$, verificado con $R^2 = 1.0000$ en `fig1`). Para magnitudes astronómicas ($B \ge 10^7$) se requerirían esquemas FPTAS.
2. **Aproximación Voraz vs. Certificación Exacta:** El voraz ponderado garantiza la cota armónica $H(d) \le H_r$, óptima en orden asintótico salvo $\mathrm{P}=\mathrm{NP}$ (Feige, 1998). Los módulos *Branch & Bound* (`auditoria_exacta.py` y `aceleracion_dag.py`) certifican optimalidad (`es_optimo_certificado = True`) únicamente cuando concluyen sin agotar `limite_nodos`.
