# Proyecto — Grupo 3 (Ruta) | Segunda Entrega ADAG 2026-B
## Ruta Crítica en Paralelo sin Cruce, Auditoría Ponderada por Costo y Presupuesto Único

**Equipo:** Grupo 3 (Ruta) — **2 integrantes**
* Juan José Hernández Velásquez
* Víctor Manuel Valencia Álvarez

---

### Descripción del Proyecto
Este repositorio contiene la solución algorítmica completa, reproducible y verificada experimentalmente para la **Segunda Entrega** de **Análisis y Diseño de Algoritmos (ADAG 2026-B)**. Conserva intacta la solución base de la Primera Entrega (Mochila 0/1 en cadena y Set Cover voraz cardinal) e implementa las **tres piezas obligatorias asignadas a G3 (2 integrantes)** sobre **conjuntos de datos propios inventados y documentados** (sin utilizar tablas de `Segunda_Entrega_2026B.pdf`):

1. **Base — Primera Entrega (conservada intacta):**
   * **Parte 1 (`aceleracion_dp.py`):** Aceleración óptima de una cadena en serie bajo presupuesto entero $B$ mediante Programación Dinámica exacta en $\Theta(n \cdot B)$ ($\Theta(n \cdot 2^k)$ en $k = \text{bits}(B)$).
   * **Parte 2 (`auditoria_voraz.py`):** Cobertura voraz cardinal estándar en $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ con verificación global previa $\bigcup_j S_j = U$.
2. **Pieza 1 — Auditoría Ponderada por Costo (`auditoria_ponderada.py`, `auditoria_exacta.py`):**
   * Cubre todos los riesgos aproximando el menor costo monetario ($\min w_j / |S_j \cap U_t|$) en $\mathcal{O}(n_{\text{aud}} \cdot r^2)$, guarda la traza completa de cada elección, reporta la cota armónica **$H(d) = \sum_{k=1}^{d} \frac{1}{k}$** con $d = \max_j |S_j \cap U|$ (Chvátal, 1979) y contrasta contra el óptimo exacto $OPT$ certificado por *Branch & Bound*.
3. **Pieza 2 — Un Solo Presupuesto $B$ para Auditar y Acelerar (`optimizacion_conjunta.py`):**
   * Halla la cobertura de costo mínimo $Y^*$ dejando el remanente máximo $b^* = \lfloor B - C_{\text{aud}}(Y^*) \rfloor$ para la mochila, construye **una única tabla DP** y consulta su **última fila (`DP[n][0..b*]`)** en $\Theta(1)$ para reportar exactamente **cuánta reducción de tiempo se pierde si la cobertura la hace el voraz** ($\text{DP}[n][b^*] - \text{DP}[n][b_{\text{voraz}}]$).
4. **Pieza 3 — Paralelo sin Cruce (`orden_topologico.py`, `ruta_critica_dag.py`, `aceleracion_dag.py`):**
   * Calcula la duración como la ruta más larga en un DAG mediante Kahn + DP en $\Theta(n + m) \subseteq \mathcal{O}(n + m)$, tomando la **ruta crítica lexicográficamente menor** en caso de empate.
   * Implementa la heurística con regla oficial de desempate (**mayor razón $d_i/c_i$; si empatan, mayor $d_i$ y luego menor índice**) en $\mathcal{O}(n \log n + n + m)$, junto con el solucionador exacto (*Branch & Bound* y delegación directa a DP sobre cadenas, coincidiendo exactamente con la mochila de la Primera Entrega).

---

### Dependencias e Instalación

* **Python 3.10 o superior.**
* La ejecución de todos los casos de control (`main.py`) y la suite de pruebas (`unittest`) utilizan **exclusivamente la biblioteca estándar de Python**.
* Para ejecutar `experimentos.py` y regenerar las figuras PNG (`matplotlib>=3.8.0`), instalar dependencias:

```powershell
pip install -r requirements.txt
```

---

### Comandos Exactos de Cada Caso de Control (sin modificar el código, semilla fija `seed=2026`)

```powershell
# 0. Solución base de la Primera Entrega (20 etapas en serie, B=72, B_conj=100)
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json --seed 2026 --verbose

# 1. Pieza 1 — Caso de control propio de Auditoría Ponderada por Costo (cota H(d) y traza paso a paso)
python main.py --input data/casos/control_pieza1_auditoria_costo.json --seed 2026 --verbose

# 2. Pieza 2 — Caso de control propio de Presupuesto Único B=28 (cobertura mínima + pérdida en última fila DP)
python main.py --input data/casos/control_pieza2_presupuesto_unico.json --seed 2026 --verbose

# 3a. Pieza 3 — Caso de Control Guía con datos propios (A->B, A->C, B->D, C->D, B=4: heurística {B}->35 vs óptimo {C}->28)
python main.py --input data/casos/control_G3_paralelo_B4.json --metodo-dag todos --seed 2026 --verbose

# 3b. Pieza 3 — Caso de control propio Paralelo sin Cruce (9 etapas, 3 ramas independientes, B=16)
python main.py --input data/casos/control_pieza3_paralelo_sin_cruce.json --metodo-dag todos --seed 2026 --verbose

# 3c. Caso demostrativo integral en DAG con presupuesto conjunto (10 etapas, B=19, B_conj=35)
python main.py --input data/casos/entrada_G3_dag_paralelo.json --metodo-dag todos --seed 2026 --verbose

# 4. Ejecutar todos los casos del directorio data/casos/ en un solo lote con semilla fija
python main.py --input data/casos --metodo-dag todos --seed 2026

# 5. Ejecutar la batería experimental con semilla fija (seed=2026, >= 6 tamaños por pieza y 5 PNGs)
python experimentos.py --seed 2026

# 6. Ejecutar las 19 pruebas automatizadas de regresión, invariantes y controles
python -m unittest discover -s tests -v
```

---

### Resumen de Controles Verificados (Datos Propios Inventados, `seed = 2026`)

| Caso (`data/casos/`) | Parámetros | Resultado Heurístico / Voraz | Resultado Óptimo Exacto | Métrica de Control Clave |
| :--- | :---: | :---: | :---: | :--- |
| `entrada_G3_mochila_20_nodos` (Base 1.ª Ent. + P1 + P2) | $n=20, B=72, B_{\text{conj}}=100$ | Cadena: coincide exacto; Aud. pond.: **$26.00$** | Cadena ($B=72$): **$446$ u** (`E02,E03,E04,E06,E08,E12`); Conjunta: **$443$ u** ($24 + 76$) | $H(4)=2.0833$; pérdida voraz en `DP[20]`: **$2$ u** (pond.) / **$4$ u** (est.) |
| `control_pieza1_auditoria_costo` (Pieza 1 — Propio) | $n_{\text{aud}}=8, r=7, d=3$ | `['E01_completa','E03_completa','E07_completa','E02_completa']` $\to$ **$13.00$** | `['E02_completa','E05_completa','E07_completa']` $\to$ **$11.00$** | $13/11 = 1.1818 \le H(3) = 1.8333$ |
| `control_pieza2_presupuesto_unico` (Pieza 2 — Propio) | $n=8, r=6, B=28$ | Aud. pond.: $11.0 \implies b=17 \implies \text{DP}[8][17]=26$ ($M=99$) | Aud. mín.: $8.0 \implies b^*=20 \implies \text{DP}[8][20]=31$ (**$M=94$**) | Pérdida leída en `DP[8]`: **$5$ u** (pond.) / **$8$ u** (est., $b=15 \to 23$) |
| `control_G3_paralelo_B4` (Pieza 3 — Control Guía Propio) | $A\to B, A\to C, B\to D, C\to D$, $B=4$ | **`['B']` con duración `35`** | **`['C']` con duración `28`** (ruta lex-menor `A -> B -> D`) | Reproduce exacto el control de la guía sin tocar desempates |
| `control_pieza3_paralelo_sin_cruce` (Pieza 3 — Propio) | $n=9, m=10, B=16$ | `['E04','E05','E06','E07']` $\to$ duración **$54$ u** | `['E02','E06','E09']` $\to$ duración **$43$ u** (costo $14$) | Ruta inicial $54$ u (`E01->E02->E03->E09`), 3 ramas sin cruce |
| `entrada_G3_dag_paralelo` (Integral DAG — Propio) | $n=10, m=13, B=19, B_{\text{conj}}=35$ | Heur. DAG: `['E02','E06','E08']` $\to$ **$76$ u**; Aud. pond.: **$16.00$** | DAG y Conjunta: `['E08','E09','E10']` $\to$ **$66$ u** (gasto $33/35$) | Convergencia triple con ramas críticas simultáneas |

* **Validación experimental (`seed = 2026`):** ajustes $R^2 \in [0.9505, 0.9998]$ sobre $\ge 6$ tamaños por pieza ($\Theta(n\cdot B)$ con $R^2=0.9975$, $\Theta(n\cdot 2^k)$ con $R^2=0.9996$, Chvátal $\mathcal{O}(n_{\text{aud}} r^2)$ con $R^2=0.9846$, Presupuesto Único exacto+DP con $R^2=0.9998$, Ruta Crítica $\Theta(n+m)$ con $R^2=0.9949$, Heurística DAG $\mathcal{O}(n\log n + n + m)$ con $R^2=0.9998$) y **0 violaciones** a $H(d)$, $H_r$ e importancia en **159 instancias** contrastadas contra $OPT$.

---

### Documentación y Evidencias del Repositorio
* 📄 **Informe Técnico (un solo documento PDF y fuente LaTeX):** [`docs/Informe_Tecnico.pdf`](docs/Informe_Tecnico.pdf) y [`docs/Informe_Tecnico.tex`](docs/Informe_Tecnico.tex).
* 📘 **Manual Técnico:** [`docs/Manual_Tecnico.md`](docs/Manual_Tecnico.md) (conserva el manual de la Primera Entrega, actualizado solo en los formatos y módulos nuevos).
* 📊 **Figuras Experimentales:** [`docs/figuras/`](docs/figuras/) (`fig1` a `fig5`).
* 📁 **Evidencias JSON y Tablas Reproducibles:** [`data/resultados/`](data/resultados/) (`*_resultado.json` con resultado, tiempo, traza y semilla fija, `experimentos_entrega_final.json` y `resumen_experimentos.md`).
