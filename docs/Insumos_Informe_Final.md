# Insumos Formales y Experimentales para Actualizar `docs/Informe_Tecnico.pdf`
**Proyecto Semestral ADAG — Grupo 3 (Ruta) | Entrega Final**

Este documento consolida las correcciones a observaciones de la Primera Entrega y el material matemático, algorítmico, tabular y gráfico ya integrado y compilado en `docs/Informe_Tecnico.tex` y `docs/Informe_Tecnico.pdf`.

---

## 0. Correcciones Puntuales a las Secciones de la Primera Entrega (Feedback del Evaluador)
1. **Dominio de parámetros de etapa (Sección 2.1):** Ampliar la restricción de $t_i > d_i > 0$ a $t_i \ge 0,\; c_i \ge 0,\; 0 \le d_i \le t_i$ (aplicado en `src/models/etapa.py` y en `docs/Informe_Tecnico.tex`), admitiendo etapas no acelerables ($d_i = 0$), anulables ($d_i = t_i$) o gratuitas ($c_i = 0$). Separar explícitamente el tamaño en bits: $\text{bits}(n) = \lfloor \log_2 \max(1, n) \rfloor + 1 = \Theta(\log n)$, $\sum_{i=1}^n (\text{bits}(t_i) + \text{bits}(c_i) + \text{bits}(d_i))$ con $\text{bits}(x) = \lfloor \log_2 \max(1, x) \rfloor + 1$, y $k = \text{bits}(B) = \lfloor \log_2 \max(1, B) \rfloor + 1$.
2. **Caso borde en la reducción Mochila 0/1 $\le_p$ ACP-D (Sección 2.2):** Calcular $V_{\text{tot}} = \sum_{j=1}^m v_j$ en $\Theta(m)$; si $V^* > V_{\text{tot}}$, ningún subconjunto puede alcanzar $V^*$ (instancia **NO**), por lo que la reducción emite en $\mathcal{O}(1)$ adicional la instancia fija **NO** de ACP-D $((t_1=2, c_1=1, d_1=1), B=0, K=1)$ con $K = 1 \in \mathbb{Z}^+$, garantizando $K \ge m \ge 1$ en el régimen general $V^* \le V_{\text{tot}}$.
3. **Comprobación global previa de factibilidad y precisión terminológica:** Verificar $\bigcup_j S_j = U$ antes del bucle en los tres módulos voraces, incluir los estados DP y la tabla completa de 20 pasos de reconstrucción del caso docente, y sustituir *"costo mínimo logrado ($26$)"* por *"costo heurístico obtenido ($26.00$), frente al óptimo exacto certificado $OPT_{\text{costo}} = 24.00$ (razón $1.083 \le H_{12} = 3.103$)"*.

---

## 1. Variante 1 — Cobertura Ponderada por Importancia y Adaptación de $H_r$

### 1.1 Formulación y Criterio Voraz
Cada categoría $R_k \in U$ ($|U| = r$) tiene importancia $p_k > 0$, con importancia total $P = \sum_{k=1}^r p_k$, mínimo $p_{\min} = \min_k p_k$ y media $\bar{p} = P / r$. En el paso $t$, con universo descubierto $U_t$ e importancia remanente $W_t = \sum_{R_k \in U_t} p_k$, el algoritmo elige:
$$j_t^* = \arg\min_{\substack{j \in \mathcal{I}_{\text{disp}} \\ \Delta P_t(S_j) > 0}} \frac{w_j}{\Delta P_t(S_j)}, \qquad \Delta P_t(S_j) = \sum_{R_k \in S_j \cap U_t} p_k$$
- **Complejidad:** $T(n_{\text{aud}}, r) = \mathcal{O}(n_{\text{aud}} \cdot r^2)$ (a lo sumo $r$ iteraciones; cada una recorre $\le n_{\text{aud}}$ candidatas sumando sobre $\le r$ riesgos).

### 1.2 Teorema — Adaptación de la Cota Armónica $H_r$
**Teorema:** Sea $OPT = \sum_{j \in \mathcal{C}^*} w_j$ el costo mínimo de cubrir todo $U$. El algoritmo voraz ponderado por importancia satisface:
$$\text{Costo}(\text{Voraz}_{\text{imp}}) \le \left(1 + \ln\frac{P}{p_{\min}}\right) OPT = \left(1 + \ln r + \ln\frac{\bar{p}}{p_{\min}}\right) OPT$$
y, cuando las importancias son enteras positivas ($p_k \in \mathbb{Z}^+$), además $\text{Costo}(\text{Voraz}_{\text{imp}}) \le H_P \cdot OPT$.

**Demostración (5 pasos):**
1. Como $\mathcal{C}^*$ cubre $U_t$, se cumple $\sum_{j \in \mathcal{C}^*} \Delta P_t(S_j) \ge W_t$.
2. Por argumento del promedio existe $j \in \mathcal{C}^*$ con $\frac{w_j}{\Delta P_t(S_j)} \le \frac{OPT}{W_t}$; al minimizar dicho cociente, el voraz cumple $w_{j_t^*} \le \Delta P_t(S_{j_t^*}) \cdot \frac{OPT}{W_t}$.
3. En el último paso $T$, $W_T \ge p_{\min}$ y $\Delta P_T = W_T$, luego $w_{j_T^*} \le W_T \cdot \frac{OPT}{W_T} = OPT$.
4. Para cada paso $t \in \{1, \dots, T-1\}$, $W_{t+1} = W_t - \Delta P_t \ge W_T \ge p_{\min}$ y $\frac{\Delta P_t}{W_t} = \int_{W_{t+1}}^{W_t} \frac{dx}{W_t} \le \int_{W_{t+1}}^{W_t} \frac{dx}{x} = \ln\left(\frac{W_t}{W_{t+1}}\right)$.
5. Sumando telescópicamente desde $t=1$ ($W_1 = P$) hasta $T-1$ y añadiendo el paso $T$:
   $$\sum_{t=1}^{T} w_{j_t^*} \le \left(1 + \ln\frac{P}{W_T}\right) OPT \le \left(1 + \ln\frac{P}{p_{\min}}\right) OPT \qquad \square$$
*Observación:* Si $p_k$ es uniforme ($\bar{p} = p_{\min}$), $\ln(\bar{p}/p_{\min}) = 0$ y se recupera exactamente $1 + \ln r$. En el caso oficial ($r=12, P=42, p_{\min}=2$), $H_{12} = 3.1032$, $1 + \ln(42/2) = 4.0445$, y el costo obtenido es $28.00$ ($28/24 = 1.167 \ll 4.0445$).

---

## 2. Variante 2 — Optimización Conjunta Bajo Presupuesto Global

### 2.1 Formulación Acoplada y Propiedad de Monotonía
$$\min_{X \subseteq V,\; Y \subseteq \mathcal{I}} M(X) \quad \text{s.a.} \quad \bigcup_{j \in Y} S_j = U \;\;\land\;\; \sum_{i \in X} c_i + \sum_{j \in Y} w_j \le B_{\text{conj}}$$
**Proposición (Descomposición Exacta por Monotonía):** Sea $M^*(b)$ la duración crítica mínima alcanzable con presupuesto de aceleración $b$. Como todo $X$ factible para $b_1$ lo es para $b_2 \ge b_1$, $M^*(b)$ es monótona no creciente. Por tanto, si $Y^*$ minimiza $C_{\text{aud}}(Y) = \sum_{j\in Y} w_j$ sujeto a $\bigcup_{j\in Y} S_j = U$, entonces $b^* = \lfloor B_{\text{conj}} - C_{\text{aud}}(Y^*) \rfloor$ maximiza el presupuesto remanente para acelerar y $(X^*(b^*), Y^*)$ es **óptimo global conjunto**.

- **Complejidad modo heurístico:** $\mathcal{O}(n_{\text{aud}} \cdot r^2 + n \cdot B_{\text{conj}})$ en cadena (una única tabla DP consultada en $\mathcal{O}(1)$ por reparto) y $\mathcal{O}(n_{\text{aud}} \cdot r^2 + n^2(n+m))$ en DAG.
- **Resultado en el caso oficial ($B_{\text{conj}} = 100$):** Mientras la ejecución independiente con voraz estándar excedía el presupuesto ($72 + 29 = 101 > 100$), el optimizador conjunto reasigna capital y el modo exacto encuentra auditoría de costo $24.00$ + aceleración de costo $76$ reduciendo la duración de **$501 \to 443$** (mejorando incluso los $446$ de $B=72$).

---

## 3. Variante 3 — Flujo General en DAG, Ruta Crítica $\Theta(n+m)$ y Aceleración

### 3.1 Ruta Más Larga en DAG (Kahn + DP sobre Orden Topológico)
Con duraciones efectivas $\tau_v = t_v - d_v x_v \ge 0$:
$$ES(v) = \max_{(u,v)\in E} EF(u) \;\;(0\text{ si fuente}), \quad EF(v) = ES(v) + \tau_v, \quad M = \max_{v \in V} EF(v)$$
$$LF(v) = \min_{(v,w)\in E} LS(w) \;\;(M\text{ si sumidero}), \quad LS(v) = LF(v) - \tau_v, \quad H(v) = LS(v) - ES(v)$$
- **Deducción exacta de $T(n, m)$:** Kahn procesa cada vértice una vez ($\Theta(n)$) y decrementa cada arista saliente una vez ($\Theta(m)$); la pasada hacia adelante evalúa $\sum_{v} \text{indeg}(v) = m$ aristas y $n$ vértices; la pasada hacia atrás evalúa $\sum_{v} \text{outdeg}(v) = m$ aristas y $n$ vértices. Total: $T(n, m) = \Theta(n + m)$.
- **Cadena como caso particular:** Cuando $m = n - 1$ con grados $\le 1$, toda etapa tiene $H(v) = 0$ y $M(X) = \sum_{v\in V} \tau_v$, recuperando exactamente la Mochila 0/1.

### 3.2 Aceleración en DAG bajo Presupuesto $B$
- **Dificultad:** Contiene la cadena en serie (NP-difícil) y en redes generales corresponde al *Discrete Time-Cost Tradeoff Problem* (De, Dunne, Ghosh & Wells, 1997, *Operations Research* 45(2)).
- **Algoritmo voraz de ruta crítica (`acelerar_dag_voraz`):** $T(n, m) = \mathcal{O}(k \cdot n(n+m)) \subseteq \mathcal{O}(n^2(n+m))$ (fuertemente polinomial), combinando ganancia inmediata, conteo DP de rutas críticas paralelas en $\Theta(n+m)$ y poda reversa.
- **Algoritmo exacto (`acelerar_dag_exacto`):** Branch & Bound en $\mathcal{O}(2^{n'}(n+m))$ con reducción exacta de dominio ($M_{\text{normal}} - H_{\text{normal}}(v) \le M_{\text{todo}} \implies x_v = 0$) y doble cota inferior admisible (paralela + mochila fraccionaria entera sobre el camino crítico actual).
- **Caso demostrativo (`entrada_G3_dag_paralelo.json`, $n=10, m=13, B=19$):** Suma en serie $= 170$ u; ruta crítica real $= 76$ u; voraz $= 67$ u (costo $16$); óptimo certificado B&B $= 66$ u (costo $19$, acelerando las ramas paralelas `E08`, `E09` y el sumidero `E10`).

---

## 4. Tablas y Pies de Figura de la Validación Experimental (`seed = 2026`)

| Experimento | Función Teórica | $R^2$ | Archivo de Figura |
| :--- | :--- | :---: | :--- |
| DP Mochila 0/1 vs. $n$ ($B=400$) | $\Theta(n \cdot B)$ | **0.9999** | `docs/figuras/fig1_dp_mochila_complejidad.png` |
| DP Mochila 0/1 vs. $B = 2^k$ ($k=7\dots 13$ bits) | $\Theta(n \cdot 2^k)$ | **0.9966** | `docs/figuras/fig1_dp_mochila_complejidad.png` |
| Auditoría Voraz Estándar (peor caso vs. $r$, $n_{\text{aud}}=500$) | $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ | **0.9943** | `docs/figuras/fig2_auditoria_voraz_complejidad.png` |
| Auditoría por Importancia (peor caso vs. $r$, $n_{\text{aud}}=500$) | $\mathcal{O}(n_{\text{aud}} \cdot r^2)$ | **0.9777** | `docs/figuras/fig2_auditoria_voraz_complejidad.png` |
| Ruta Crítica CPM en DAG ($n+m \le 45\,000$) | $\Theta(n + m)$ | **0.9236** | `docs/figuras/fig3_cpm_dag_complejidad.png` |
| Aceleración Voraz en DAG ($m=3n$) | $\mathcal{O}(k \cdot n(n+m))$ | **0.9783** | `docs/figuras/fig4_aceleracion_dag_y_conjunta.png` |
| Optimización Conjunta Heurística | $\mathcal{O}(n_{\text{aud}} r^2 + n B_{\text{conj}})$ | **0.9536** | `docs/figuras/fig4_aceleracion_dag_y_conjunta.png` |

- **Verificación empírica de $H_r$ (`fig5_verificacion_empirica_cota_Hr.png`):** 159 instancias contrastadas contra $OPT$ exacto (Branch & Bound), con **0 violaciones** a $H_r$ (cardinal y Chvátal) y **0 violaciones** a $1 + \ln(P / p_{\min})$ (Variante 1). En las instancias extremas canónicas de Chvátal, la razón observada replica la curva armónica hasta la tercera cifra decimal ($2.0831 \le H_4 = 2.0833$ hasta $3.2513 \le H_{14} = 3.2516$).
