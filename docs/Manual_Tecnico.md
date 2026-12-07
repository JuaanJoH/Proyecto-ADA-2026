# Manual Técnico: Sistema de Optimización de Flujo y Auditoría
## Proyecto Semestral ADAG — Grupo 3 (Ruta) | Segunda Entrega (Actualización Incremental sobre Primera Entrega)
**Integrantes:** Juan José Hernández Velásquez, Víctor Manuel Valencia Álvarez  
**Repositorio:** `Proyecto-ADA`

---

## 1. Resumen Ejecutivo y Alcance

Este sistema implementa la solución completa, formal y reproducible para el proyecto semestral de **Análisis y Diseño de Algoritmos (ADAG)**. Conserva íntegramente el alcance de la **Primera Entrega** e incorpora únicamente los formatos y módulos nuevos requeridos en la **Segunda Entrega (Grupo 3 — 2 integrantes)**:
1. **Maximizar la aceleración temporal** de una cadena de $n$ etapas dispuestas en serie bajo una restricción de presupuesto financiero $B$, empleando **Programación Dinámica (Mochila 0/1)** con tiempo de ejecución pseudo-polinomial exacto $\Theta(n \cdot B)$.
2. **Minimizar la cardinalidad** de las interacciones necesarias para auditar la totalidad de riesgos normativos del sistema mediante un **Algoritmo Voraz Estándar (Set Cover)** con cota armónica de aproximación $H_r \le \ln(r) + 1$.
3. **Pieza 1 — Minimizar el costo monetario global de auditoría (`auditoria_ponderada.py`, `auditoria_exacta.py`):** considerando costos heterogéneos y variaciones de auditoría anidadas (parcial vs. completa) mediante la **Auditoría Ponderada por Costo (Chvátal 1979)**, guardando la traza completa de cada elección, reportando la cota refinada **$H(d) = \sum_{k=1}^{d} \frac{1}{k}$** ($d = \max_j |S_j \cap U|$) y contrastando contra el óptimo exacto *Branch & Bound*.
4. **Pieza 2 — Optimizar bajo un solo presupuesto $B$ para auditar y acelerar (`optimizacion_conjunta.py`):** la cobertura de costo mínimo deja el remanente máximo $b^* = \lfloor B - C_{\text{aud}}(Y^*) \rfloor$ para la mochila y, construyendo **una única tabla DP**, consulta su **última fila (`DP[n][0..b*]`)** en $\Theta(1)$ para reportar exactamente cuánta reducción de tiempo se pierde si la cobertura la hace el voraz.
5. **Pieza 3 — Paralelo sin cruce y flujos en DAG (`orden_topologico.py`, `ruta_critica_dag.py`, `aceleracion_dag.py`):** calcula la duración como la ruta más larga en $\Theta(n + m)$ (eligiendo la ruta crítica lexicográficamente menor en caso de empate), implementa la heurística con regla exacta de desempate (mayor $d_i/c_i$, mayor $d_i$ y menor índice) en $\mathcal{O}(n \log n + n + m)$ y certifica el óptimo exacto (delegando sobre cadenas en `aceleracion_dp.py` para coincidir exactamente con la mochila de la Primera Entrega).

---

## 2. Arquitectura de Software y Principios de Diseño

La estructura del repositorio conserva todos los componentes de la Primera Entrega y añade los modelos, algoritmos, pruebas y utilidades experimentales nuevos marcados con `[NUEVO]`:

```text
Proyecto-ADA/
├── main.py                                    # Punto de entrada CLI: orquesta, fija semilla, mide y exporta
├── experimentos.py                            # [NUEVO] CLI experimental reproducible (seed=2026) y gráficas
├── requirements.txt                           # Dependencias de entorno (matplotlib>=3.8.0 para gráficas)
├── data/
│   ├── casos/                                 # Casos JSON propios (base 20 nodos, controles P1..P3, invalidos/)
│   ├── casos_sinteticos/                      # [NUEVO] 5 instancias DAG sintéticas reproducibles (n=25..400)
│   └── resultados/                            # JSONs exportados con métricas, tiempos, trazas, semilla fija y resumen_experimentos.md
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
│   │   ├── resultado_ejecucion_caso.py        # Contenedor integral de salida JSON (actualizado con seed)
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
│   │   ├── optimizacion_conjunta.py           # [NUEVO] Pieza 2: Cobertura mínima + única tabla DP (última fila)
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
    ├── Informe_Tecnico.tex                    # Fuente LaTeX compilable del Informe Técnico único
    ├── Informe_Tecnico.pdf                    # Documento PDF compilado final
    ├── Manual_Tecnico.md                      # Este manual técnico
    └── figuras/                               # [NUEVO] Gráficas experimentales fig1..fig5.png
```

### 2.1. Separación Estricta de Responsabilidades (SoC)
* **Capa de Entrada/Salida (`src/utils/io_handler.py`):** Encargada exclusiva de deserializar archivos JSON, validar formatos duales (soporta tanto el formato nativo simplificado de la Primera Entrega como el esquema extendido con `"id_caso"` / `"caso"`, `"flujo"` y `variaciones_auditoria`), y serializar los resultados con indentación y tipado seguro.
* **Capa de Dominio (`src/models/`):** Modelos de datos desacoplados definidos con `@dataclass`, asegurando validación e invariantes en cada entidad (incluyendo aciclicidad estricta en `GrafoFlujo`).
* **Capa Algorítmica Pura (`src/algorithms/`):** Funciones sin efectos colaterales de terminal o disco (`pure functions`), que operan sobre listas o grafos y retornan objetos de resultado enriquecidos con su traza.
* **Capa de Orquestación (`main.py` y `experimentos.py`):** CLIs construidas con `argparse` que administran parámetros de entrada, semilla fija (`--seed`), cronometraje mediante context managers y exportación de resúmenes.

### 2.2. Clean Code y Tipado Estático
* **Tipado Explícito:** Cobertura de anotaciones con `typing` (`List`, `Dict`, `Set`, `Union`, `Optional`, `Any`, `Sequence`, `Mapping`).
* **Cero Hardcoding:** Toda la ejecución y las reglas de desempate dependen estrictamente de formulaciones matemáticas generales y de las especificaciones del archivo JSON provisto.
* **Nombres Autodocumentados:** Métodos expresivos como `construir_tabla_dp`, `reconstruir_solucion_optima`, `seleccionar_cobertura_voraz`, `seleccionar_cobertura_ponderada`, `seleccionar_cobertura_exacta`, `optimizar_flujo_y_auditoria_conjunta`, `calcular_ruta_critica` y `acelerar_dag`.

---

## 3. Especificación Técnica de los Algoritmos

### 3.1. Aceleración Óptima de la Cadena (`aceleracion_dp.py`) — *Base Primera Entrega*
* **Problema Equivalente:** Mochila 0/1 entera clásica.
* **Entradas:** Lista de $n$ etapas $(t_i, c_i, d_i)$ ($0 \le d_i \le t_i$, $c_i \ge 0$) y presupuesto entero $B \ge 0$.
* **Ecuación de Recurrencia (Bellman):**
  $$\text{DP}[i][b] = \begin{cases} 
  0 & \text{si } i=0 \\
  \text{DP}[i-1][b] & \text{si } c_i > b \\
  \max\big(\text{DP}[i-1][b], \; \text{DP}[i-1][b - c_i] + d_i\big) & \text{si } c_i \le b
  \end{cases}$$
* **Fase 1 (Llenado):** Construye una matriz de dimensiones $(n+1) \times (B+1)$ en $\Theta(n \cdot B)$ operaciones elementales.
* **Fase 2 (Backtracking):** Desciende desde $(n, B)$ hasta la fila $0$ determinando si cada etapa $i$ fue elegida ($x_i = 1$) o descartada ($x_i = 0$), documentando el motivo exacto de la decisión.
* **Complejidad:** Temporal $\Theta(n \cdot B)$ ($\Theta(n \cdot 2^k)$ pseudo-polinomial) y espacial $\Theta(n \cdot B)$.

### 3.2. Cobertura Mínima de Auditoría - Voraz Estándar (`auditoria_voraz.py`) — *Base Primera Entrega*
* **Problema Equivalente:** Cobertura de Conjuntos (Set Cover cardinal).
* **Objetivo:** Minimizar la cantidad total de interacciones seleccionadas ($\min |Y|$) sujetas a $\bigcup_{S_j \in Y} S_j = U$, previa verificación global $\bigcup_{j=1}^{n_{\text{aud}}} S_j = U$ en $\mathcal{O}(n_{\text{aud}}\cdot r)$.
* **Criterio de Selección:** $S^* = \arg\max_{S_j} |S_j \cap U_{\text{restante}}|$ (desempate por menor ID lexicográfico).
* **Complejidad Temporal:** $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ en el peor caso ($r = |U|$).

### 3.3. Pieza 1: Cobertura Ponderada por Costo (`auditoria_ponderada.py`, `auditoria_exacta.py`)
* **Problema Equivalente:** Weighted Set Cover (Chvátal 1979).
* **Objetivo:** Minimizar el costo económico total de la auditoría ($\min \sum_{j} w_j y_j$) guardando la traza completa de cada elección.
* **Criterio de Selección:** En cada iteración $k$, selecciona la interacción que minimice el ratio de costo marginal por nuevo riesgo mitigado:
  $$S^* = \arg\min_{\substack{S_j \\ |S_j \cap U_{\text{restante}}| > 0}} \frac{w_j}{|S_j \cap U_{\text{restante}}|}$$
* **Garantía Teórica de Aproximación Citada:** Con $d = \max_j |S_j \cap U|$, cumple la cota armónica refinada $H(d) \cdot OPT \le H_r \cdot OPT$, donde $H(d) = \sum_{k=1}^d \frac{1}{k}$ (contrastada frente al módulo nuevo `auditoria_exacta.py` por *Branch & Bound* en $\mathcal{O}(n_{\text{aud}}^r)$).
* **Complejidad Temporal del Voraz:** $\mathcal{O}(n_{\text{aud}} \cdot r^2)$.

### 3.4. Pieza 2: Un Solo Presupuesto $B$ para Auditar y Acelerar (`optimizacion_conjunta.py`) — *[NUEVO]*
* **Descomposición por Monotonía:** La cobertura de auditoría de costo mínimo $Y^*$ deja el máximo remanente entero $b^* = \lfloor B - C_{\text{aud}}(Y^*) \rfloor$ para la mochila.
* **Consulta en la Última Fila de una Única Tabla DP:** Sobre cadenas se invoca una sola vez `construir_tabla_dp(etapas, max(b*, b_voraz))` y se lee en $\Theta(1)$ su última fila `DP[n]` tanto para reconstruir el óptimo como para reportar cuánta reducción de tiempo se pierde si la cobertura la realiza el voraz: $\Delta = \text{DP}[n][b^*] - \text{DP}[n][b_{\text{voraz}}]$.

### 3.5. Pieza 3: Paralelo sin Cruce y Ruta Crítica en DAG (`orden_topologico.py`, `ruta_critica_dag.py`, `aceleracion_dag.py`) — *[NUEVOS]*
* **Ruta Más Larga Lexicográficamente Menor (`ruta_critica_dag.py`):** Ordenamiento topológico de Kahn + DP hacia adelante ($ES, EF$) y hacia atrás ($LS, LF, H$) en $\Theta(n + m)$, eligiendo ante empates el sucesor crítico tenso ($EF(u) = LS(w)$) de menor ID desde la fuente crítica menor.
* **Heurística y Desempate Oficial (`acelerar_dag_voraz`):** Ordena las etapas con $d_i > 0$ mediante producto cruzado entero por **mayor $d_i/c_i$; si empatan, mayor $d_i$ y luego menor índice posicional** ($0 \dots n-1$), incorpora cada etapa pagable sin poda posterior y evalúa la ruta más larga en $\mathcal{O}(n \log n + n + m)$.
* **Coincidencia en Cadena y Solucionador Exacto:** Si `grafo.es_cadena_en_serie` es verdadero, delega en `aceleracion_dp.py` garantizando resultado idéntico al de la Primera Entrega; en DAGs con ramas paralelas ejecuta *Branch & Bound* con reducción de dominio en $\mathcal{O}(2^{n'}(n+m))$.

---

## 4. Esquemas JSON de Entrada y Salida

### 4.1. Formato de Entrada (`data/casos/*.json`)
Conserva intacto el esquema de la Primera Entrega y soporta aristas arbitrarias de un DAG acíclico en `"flujo"` (si `"flujo"` se omite, infiere cadena en serie; si es `[]`, etapas paralelas independientes) y `"variante"` en `"parametros"`:
```json
{
  "id_caso": "control_G3_paralelo_B4",
  "descripcion": "Datos propios inventados para el control G3 de la Guia (B=4)",
  "parametros": {
    "variante": "paralelo_sin_cruce",
    "numero_etapas": 4,
    "presupuesto_aceleracion_B": 4,
    "numero_categorias_riesgo": 1
  },
  "flujo": [
    { "origen": "A", "destino": "B" },
    { "origen": "A", "destino": "C" },
    { "origen": "B", "destino": "D" },
    { "origen": "C", "destino": "D" }
  ],
  "categorias_riesgo": [
    { "id": "R1", "categoria": "cumplimiento", "importancia": 1 }
  ],
  "etapas": [
    {
      "id": "A",
      "nombre": "Ingesta_Solicitudes",
      "duracion_normal": 5,
      "costo_aceleracion": 4,
      "reduccion_tiempo_si_acelera": 4,
      "variaciones_auditoria": [
        { "id": "completa", "costo": 1, "riesgos_cubiertos": ["R1"] }
      ]
    }
  ]
}
```

### 4.2. Formato de Salida Exportado (`data/resultados/*_resultado.json`)
Conserva todas las llaves originales de la Primera Entrega (`id_caso`, `timestamp_utc`, `tiempos_ejecucion_segundos`, `aceleracion_dp`, `auditoria_voraz`, `auditoria_ponderada`) y añade los bloques y campos nuevos:
```json
{
  "id_caso": "entrada_G3_mochila_20_nodos",
  "timestamp_utc": "2026-12-07T01:28:33.566040+00:00",
  "seed": 2026,
  "tiempos_ejecucion_segundos": {
    "aceleracion_dp_segundos": 0.0001481,
    "auditoria_voraz_segundos": 0.0001453,
    "auditoria_ponderada_segundos": 0.000202,
    "ruta_critica_dag_segundos": 0.0000851,
    "aceleracion_dag_segundos": 0.0031895,
    "auditoria_importancia_segundos": 0.0003871,
    "auditoria_exacta_segundos": 0.001752,
    "optimizacion_conjunta_segundos": 0.002429,
    "total_ejecucion_segundos": 0.0083381
  },
  "aceleracion_dp": {
    "ahorro_optimo": 55,
    "duracion_original_total": 501,
    "duracion_final_total": 446,
    "presupuesto_total": 72,
    "presupuesto_usado": 72,
    "presupuesto_remanente": 0,
    "etapas_aceleradas": [ ... ],
    "vector_decision_binario": [0, 1, 1, 1, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0],
    "traza_decisiones": [ ... ]
  },
  "auditoria_voraz": { ... },
  "auditoria_ponderada": {
    "metodo": "voraz_ponderado",
    "cardinalidad_cobertura": 4,
    "costo_total": 26.0,
    "interacciones_seleccionadas": ["E01_completa", "E16_completa", "E06_completa", "E03_parcial"],
    "es_cobertura_completa": true,
    "tamano_max_conjunto_d": 4,
    "cota_armonica_Hd": 2.083333,
    "cota_armonica_Hr": 3.103211,
    "traza_paso_a_paso": [ ... ]
  },
  "ruta_critica_dag": { "duracion_critica": 501, "camino_critico": [ ... ], "tiempos_por_etapa": [ ... ] },
  "aceleracion_dag": { "metodo": "dp_mochila_cadena", "duracion_critica_final": 446, "comparativa_metodos": { ... } },
  "auditoria_exacta": { "costo_total": 24.0, "es_optimo_certificado": true, "comparativa_cotas": { ... } },
  "optimizacion_conjunta": {
    "metodo": "conjunto_exacto",
    "costo_auditoria": 24.0,
    "costo_aceleracion": 76,
    "duracion_final": 443,
    "ahorro_tiempo": 58,
    "ultima_fila_dp": [0, 0, "...", 58],
    "perdida_reduccion_voraz_ponderado": 2,
    "perdida_reduccion_voraz_estandar": 4,
    "comparativa_repartos": [ ... ]
  }
}
```

---

## 5. Instrucciones de Uso y Comandos CLI

```powershell
# 1. Ejecutar caso base de la Primera Entrega con traza detallada y semilla fija
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json --seed 2026 --verbose

# 2. Ejecutar los controles inventados de Pieza 1, Pieza 2 y Pieza 3
python main.py --input data/casos/control_pieza1_auditoria_costo.json --seed 2026 --verbose
python main.py --input data/casos/control_pieza2_presupuesto_unico.json --seed 2026 --verbose
python main.py --input data/casos/control_G3_paralelo_B4.json --metodo-dag todos --seed 2026 --verbose
python main.py --input data/casos/control_pieza3_paralelo_sin_cruce.json --metodo-dag todos --seed 2026 --verbose

# 3. Procesar todos los casos de data/casos en lote
python main.py --input data/casos --metodo-dag todos --seed 2026

# 4. Ejecutar batería experimental (>= 6 tamaños por pieza) y suite de 19 pruebas unitarias
python experimentos.py --seed 2026
python -m unittest discover -s tests -v
```

---

## 6. Resultados de Verificación sobre los Casos Propios y el Caso Base

| Caso | Ruta Inicial | Heurística / Voraz | Óptimo Certificado | Verificación de Control |
| :--- | :---: | :---: | :---: | :--- |
| `entrada_G3_mochila_20_nodos` | $501$ u | Aud. pond.: $26.00$ | Serie: **$446$ u**; Conjunta: **$443$ u** | $H(4)=2.0833$; pérdida `DP[20]`: **$2$ u** / **$4$ u** |
| `control_pieza1_auditoria_costo` | $80$ u | `E01,E03,E07,E02` $\to$ **$13.00$** | `E02,E05,E07` $\to$ **$11.00$** | $13/11 = 1.1818 \le H(3) = 1.8333$ |
| `control_pieza2_presupuesto_unico` | $125$ u | Pond.: $11.0 \to b=17 \to M=99$ | Mín.: $8.0 \to b^*=20 \to$ **$M=94$** | Pérdida `DP[8]`: **$5$ u** (pond.) / **$8$ u** (est.) |
| `control_G3_paralelo_B4` ($B=4$) | $35$ u | **`['B']` $\to 35$ u** | **`['C']` $\to 28$ u** (`A->B->D`) | Control exacto Guía Segunda Entrega |
| `control_pieza3_paralelo_sin_cruce` | $54$ u | `E04,E05,E06,E07` $\to$ **$54$ u** | `E02,E06,E09` $\to$ **$43$ u** ($14/16$) | 3 ramas paralelas sin cruce |
| `entrada_G3_dag_paralelo` | $76$ u | Heur. DAG: **$76$ u**; Aud.: $16.00$ | DAG y Conjunta: **$66$ u** ($33/35$) | Convergencia triple simultánea |

---

## 7. Limitaciones del Sistema y Escalabilidad

1. **Naturaleza Pseudo-Polinomial de DP:** La tabla de memoria utiliza $(n+1) \times (B+1)$ celdas ($\Theta(n\cdot 2^k)$, verificado empíricamente con $R^2 = 0.9996$). Para magnitudes astronómicas ($B \ge 10^7$), se requerirían esquemas de aproximación FPTAS o discretización de escala.
2. **Heurística Voraz vs. Certificación Exacta:** Aunque Set Cover es NP-difícil y el voraz no siempre alcanza el óptimo global, la cota armónica $H(d) \le H_r$ garantiza la mejor aproximación polinomial en orden asintótico salvo $\mathrm{P} = \mathrm{NP}$ (Feige, 1998). Los solucionadores *Branch & Bound* (`auditoria_exacta.py` y `aceleracion_dag.py`) certifican optimalidad exacta (`es_optimo_certificado = True`) siempre que concluyan dentro de `limite_nodos`.
