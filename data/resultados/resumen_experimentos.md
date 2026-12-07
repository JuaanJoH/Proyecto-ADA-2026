# Resumen Cuantitativo de Validación Experimental — Entrega Final

- **Fecha UTC:** `2026-12-07T00:51:49.559962+00:00`
- **Semilla maestra (`seed`):** `2026`
- **Repeticiones por punto:** `5`

## 1. Bondad de Ajuste Teórico ($T_{\text{observado}} \approx c \cdot T_{\text{teórico}}$)

| Experimento / Algoritmo | Complejidad Teórica | $R^2$ del Ajuste | Constante $c$ (s/op) |
| :--- | :--- | :---: | :---: |
| DP Mochila 0/1 vs. $n$ ($B$ fijo) | $\Theta(n \cdot B)$ | **0.9975** | `2.525e-07` |
| DP Mochila 0/1 vs. $B = 2^k$ ($n$ fijo) | $\Theta(n \cdot 2^k)$ | **0.9996** | `2.168e-07` |
| Auditoría Voraz Estándar (peor caso vs. $r$) | $\mathcal{O}(n_{aud} \cdot r^2)$ | **0.9882** | `3.129e-09` |
| Pieza 1 — Auditoría Ponderada Chvátal (vs. $r$) | $\mathcal{O}(n_{aud} \cdot r^2)$ | **0.9846** | `2.027e-09` |
| Auditoría por Importancia (vs. $r$) | $\mathcal{O}(n_{aud} \cdot r^2)$ | **0.9659** | `5.366e-09` |
| Pieza 3a — Ruta Crítica CPM en DAG vs. $(n + m)$ | $\Theta(n + m)$ | **0.9949** | `1.735e-06` |
| Pieza 3b — Heurística Voraz en DAG | $\mathcal{O}(n \log n + n + m)$ | **0.9998** | `1.765e-06` |
| Pieza 2 — Presupuesto Único (Cobertura Mín. + DP) | $\mathcal{O}(T_{aud} + n B)$ | **0.9998** | `2.562e-07` |
| Optimización Conjunta Heurística | $\mathcal{O}(n_{aud} r^2 + n B_{conj})$ | **0.9505** | `3.892e-07` |

## 2. Verificación Empírica de Cotas Armónicas frente al Óptimo Exacto ($OPT$)

- **Total de instancias verificadas contra Branch & Bound exacto:** `159`
- **Violaciones a $|Voraz| \le H_r \cdot OPT_{card}$:** `0`
- **Violaciones a $Costo(Chvátal) \le H(d) \cdot OPT_{costo}$:** `0`
- **Violaciones a $Costo(Chvátal) \le H_r \cdot OPT_{costo}$:** `0`
- **Violaciones a $Costo(Voraz_{imp}) \le (1 + \ln(P/p_{\min})) \cdot OPT_{costo}$:** `0`

| $r$ | $H_r$ | $1 + \ln(P/p_{\min})$ media | Media $|Voraz|/OPT$ | Máx. Aleat. Chvátal | Extremo Canónico Chvátal | Máx. Aleat. Importancia |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 4 | 2.0833 | 3.1343 | 1.1200 | 1.2727 | **2.0831** | 1.2727 |
| 6 | 2.4500 | 3.7760 | 1.1667 | 1.2500 | **2.4498** | 1.6429 |
| 8 | 2.7179 | 4.1279 | 1.0467 | 1.3333 | **2.7176** | 1.8500 |
| 10 | 2.9290 | 4.4195 | 1.0267 | 1.3889 | **2.9287** | 1.5000 |
| 12 | 3.1032 | 4.6908 | 1.0533 | 1.3103 | **3.1029** | 1.3462 |
| 14 | 3.2516 | 4.8579 | 1.1480 | 1.3333 | **3.2513** | 1.4643 |

## 3. Figuras Generadas

- `docs/figuras/fig1_dp_mochila_complejidad.png`
- `docs/figuras/fig2_auditoria_voraz_complejidad.png`
- `docs/figuras/fig3_cpm_dag_complejidad.png`
- `docs/figuras/fig4_aceleracion_dag_y_conjunta.png`
- `docs/figuras/fig5_verificacion_empirica_cota_Hr.png`
