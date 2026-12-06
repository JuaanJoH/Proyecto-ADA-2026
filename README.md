# Proyecto — Grupo 3 (Ruta)
## Entrega Final: Ruta Crítica en DAG, Aceleración bajo Presupuesto, Auditoría Ponderada y Optimización Conjunta

**Integrantes:**
* Juan José Hernández Velásquez
* Víctor Manuel Valencia Álvarez

---

### Descripción del Proyecto
Este repositorio contiene la solución algorítmica formal, reproducible y verificada experimentalmente para la **Entrega Final** del proyecto de **Análisis y Diseño de Algoritmos**. El sistema modela y optimiza flujos de trabajo (tanto en cadena en serie como en grafos acíclicos dirigidos generales con etapas en paralelo) junto con la cobertura normativa de riesgos de auditoría:

1. **Parte 1 — Aceleración Óptima de Cadena en Serie:** Minimiza la duración total de una cadena de $n$ etapas bajo presupuesto entero $B$ mediante **Programación Dinámica (Mochila 0/1)** en tiempo exacto pseudo-polinomial $\Theta(n \cdot B)$.
2. **Parte 2 — Cobertura de Auditoría (Set Cover):** Cubre el $100\%$ de las $r$ categorías de riesgo mediante **Algoritmo Voraz Estándar** ($\mathcal{O}(n_{\text{aud}} \cdot r^2)$, cota $H_r \le \ln r + 1$), **Voraz Ponderado por Costo** (Chvátal, 1979) y un **solucionador exacto Branch & Bound** para certificar $OPT$ y contrastar empíricamente la cota armónica desde `main.py` (`--metodo-auditoria`). Todos los solvers respetan la **exclusión mutua por etapa** cuando una etapa define múltiples `variaciones_auditoria` (con soporte de *upgrade* incremental `parcial -> completa` en los voraces).
3. **Variante 1 — Importancia de Categorías de Riesgo:** Incorpora pesos heterogéneos $p_k > 0$ por categoría minimizando el ratio costo / importancia marginal ($\mathcal{O}(n_{\text{aud}} \cdot r^2)$) con la cota armónica adaptada $1 + \ln(P / p_{\min})$.
4. **Variante 2 — Optimización Conjunta:** Decide simultáneamente qué etapas acelerar y qué interacciones auditar bajo un presupuesto único $B_{\text{conj}}$ (modo exacto certificado y modo heurístico polinomial/pseudo-polinomial, tanto en serie como en DAG).
5. **Variante 3 — Flujo General en DAG y Ruta Crítica:** Valida aciclicidad y calcula la ruta más larga mediante ordenamiento topológico (Kahn) + programación dinámica en tiempo $\Theta(n + m)$, seguido de aceleración en DAG (delegación exacta a DP en cadenas, heurística voraz con conteo de rutas críticas en $\mathcal{O}(n^2(n+m))$ y Branch & Bound exacto).
6. **Validación Experimental:** Generador sintético reproducible (`seed`), batería de medición en $\ge 5$ tamaños crecientes de $n$, contraste $T_{\text{observado}}$ vs. $T_{\text{teórico}}$ con 5 figuras PNG y verificación empírica de $H_r$ frente al óptimo exacto $OPT$.

---

### Requisitos e Instalación

* **Python 3.10 o superior.**
* Los algoritmos principales (`main.py`) y la suite de pruebas (`unittest`) solo usan la biblioteca estándar.
* Para ejecutar los experimentos y generar las gráficas PNG (`experimentos.py`), instalar dependencias:

```powershell
pip install -r requirements.txt
```

---

### Ejecución Rápida

```powershell
# 1. Ejecutar todos los casos en data/casos/ (oficial de 20 nodos + DAG paralelo de 10 nodos)
python main.py --input data/casos

# 2. Ejecutar el caso oficial con traza detallada paso a paso
python main.py --input data/casos/entrada_G3_mochila_20_nodos.json --verbose

# 3. Ejecutar el caso paralelo comparando Voraz vs. Exacto B&B en DAG
python main.py --input data/casos/entrada_G3_dag_paralelo.json --metodo-dag todos --verbose

# 4. Ejecutar la validación experimental completa (genera JSON, tablas MD y 5 gráficas PNG)
python experimentos.py

# 5. Ejecutar la suite completa de pruebas automatizadas (19 tests)
python -m unittest discover -s tests -v
```

---

### Resultados Clave Verificados

| Caso de Prueba | Ruta Crítica Inicial | Aceleración Individual ($B$) | Optimización Conjunta ($B_{\text{conj}}$) |
| :--- | :---: | :---: | :---: |
| `entrada_G3_mochila_20_nodos` ($n=20$, serie) | $501$ u | $501 \to 446$ u ($B = 72$, exacto DP) | **$501 \to 443$ u** ($24$ aud. $+ 76$ acel. $= 100$, exacto) |
| `entrada_G3_dag_paralelo` ($n=10, m=13$, DAG) | $76$ u (serie: $170$) | $76 \to 66$ u ($B = 19$, exacto B&B; voraz: $67$) | **$76 \to 66$ u** ($14$ aud. $+ 19$ acel. $= 33 \le 35$, exacto) |

* **Validación experimental:** ajustes $R^2 \in [0.924, 0.9999]$ frente a las funciones teóricas ($\Theta(n \cdot B)$ con $R^2 = 0.9999$, $\Theta(n \cdot 2^k)$ con $R^2 = 0.9966$, $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ con $R^2 = 0.9943$, $\Theta(n + m)$, $\mathcal{O}(k \cdot n(n+m))$) y **0 violaciones** a las cotas $H_r$ y $1 + \ln(P / p_{\min})$ sobre **159 instancias** contrastadas contra $OPT$ exacto.

---

### Documentación y Artefactos del Repositorio
* 📘 **Manual Técnico:** [`docs/Manual_Tecnico.md`](docs/Manual_Tecnico.md) (arquitectura, algoritmos, esquemas JSON, CLI y resultados).
* 🧮 **Insumos para el Informe Técnico:** [`docs/Insumos_Informe_Final.md`](docs/Insumos_Informe_Final.md) (demostraciones, recurrencias, tablas y pie de figuras listos para integrar al PDF).
* 📄 **Informe Técnico (PDF y fuente LaTeX):** [`docs/Informe_Tecnico.pdf`](docs/Informe_Tecnico.pdf) y [`docs/Informe_Tecnico.tex`](docs/Informe_Tecnico.tex).
* 📊 **Figuras Experimentales:** [`docs/figuras/`](docs/figuras/) (`fig1` a `fig5`).
* 📁 **Resultados Estructurados:** [`data/resultados/`](data/resultados/) (salidas JSON de casos y resumen de experimentos).
