"""
Generador reproducible de instancias sintéticas válidas para validación experimental.

Permite construir instancias controladas (con semilla fija 'seed') variando de forma
independiente los parámetros de tamaño del problema:
    - n: número de etapas del flujo (en cadena en serie o en DAG general acíclico).
    - m: número de aristas dirigidas cuando el flujo es un DAG general.
    - B: presupuesto de aceleración individual.
    - r: cardinalidad del universo de categorías de riesgo |U|.
    - n_interacciones: cantidad de interacciones candidatas de auditoría.
    - presupuesto_conjunto: techo presupuestal acoplado (Variante 2).

Incluye además un generador de instancias extremas canónicas de Johnson (1974) /
Chvátal (1979) para contrastar el peor caso teórico de la cota armónica H_r.
"""

import random
from pathlib import Path
from typing import List, Optional, Sequence, Set, Tuple, Union

from src.models.arista_flujo import AristaFlujo
from src.models.caso_prueba_entrada import CasoPruebaEntrada
from src.models.categoria_riesgo import CategoriaRiesgo
from src.models.etapa import Etapa
from src.models.interaccion import Interaccion
from src.utils.io_handler import guardar_resultado


def generar_etapas_sinteticas(
    n: int,
    rng: random.Random,
    duracion_rango: Tuple[int, int] = (15, 60),
    costo_rango: Tuple[int, int] = (4, 25),
    fraccion_reduccion_max: float = 0.45,
) -> List[Etapa]:
    """Genera n etapas válidas respetando 1 <= d_i <= floor(fraccion * t_i) < t_i."""
    if n < 0:
        raise ValueError("El número de etapas n no puede ser negativo.")

    etapas: List[Etapa] = []
    ancho = max(2, len(str(max(1, n))))
    for idx in range(1, n + 1):
        t_i = rng.randint(duracion_rango[0], duracion_rango[1])
        c_i = rng.randint(costo_rango[0], costo_rango[1])
        max_d = max(1, min(t_i, int(t_i * fraccion_reduccion_max)))
        d_i = rng.randint(1, max_d)
        etapas.append(
            Etapa(
                id=f"E{idx:0{ancho}d}",
                nombre=f"Etapa_Sintetica_{idx}",
                duracion_original=t_i,
                costo_aceleracion=c_i,
                reduccion_tiempo=d_i,
            )
        )
    return etapas


def generar_aristas_dag_sintetico(
    ids_etapas: Sequence[str],
    m_objetivo: int,
    rng: random.Random,
) -> List[AristaFlujo]:
    """
    Construye un DAG acíclico con exactamente m_objetivo aristas dirigidas (acotado por
    n*(n-1)/2) orientando toda arista de índice menor a índice mayor (i < j), lo cual
    garantiza aciclicidad topológica estricta sin rechazos ni reintentos.

    Cuando m_objetivo >= n - 1, siembra primero un esqueleto conexo por capas para
    asegurar caminos largos realistas con ramificaciones paralelas y convergencias,
    y completa las aristas restantes en tiempo O(n + m) esperado.
    """
    n = len(ids_etapas)
    if n <= 1 or m_objetivo <= 0:
        return []

    max_aristas = (n * (n - 1)) // 2
    m_final = min(m_objetivo, max_aristas)
    pares_usados: Set[Tuple[int, int]] = set()
    aristas: List[AristaFlujo] = []

    def _agregar(u_idx: int, v_idx: int) -> bool:
        if u_idx >= v_idx or (u_idx, v_idx) in pares_usados:
            return False
        pares_usados.add((u_idx, v_idx))
        aristas.append(AristaFlujo(origen=ids_etapas[u_idx], destino=ids_etapas[v_idx]))
        return True

    # 1. Esqueleto conexo con ramificación y convergencia hacia el sumidero final
    if m_final >= n - 1:
        ancho_capa = max(2, min(5, int(n**0.5)))
        for v_idx in range(1, n):
            min_u = max(0, v_idx - ancho_capa)
            u_idx = rng.randint(min_u, v_idx - 1)
            _agregar(u_idx, v_idx)

    # 2. Completar hasta m_final aristas sin ciclos (i < j)
    if len(aristas) < m_final:
        # Si el grafo pedido es muy denso (> 35% del completo), muestrear del conjunto restante
        if m_final > int(0.35 * max_aristas) and n <= 1500:
            candidatos = [
                (i, j)
                for i in range(n)
                for j in range(i + 1, n)
                if (i, j) not in pares_usados
            ]
            faltan = m_final - len(aristas)
            for u_idx, v_idx in rng.sample(candidatos, faltan):
                _agregar(u_idx, v_idx)
        else:
            ventana = max(3, min(n - 1, max(8, n // 4)))
            while len(aristas) < m_final:
                u_idx = rng.randint(0, n - 2)
                if rng.random() < 0.75:
                    v_idx = rng.randint(u_idx + 1, min(n - 1, u_idx + ventana))
                else:
                    v_idx = rng.randint(u_idx + 1, n - 1)
                _agregar(u_idx, v_idx)

    return aristas


def generar_auditoria_sintetica(
    r: int,
    n_interacciones: int,
    rng: random.Random,
    importancias_heterogeneas: bool = True,
    max_riesgos_por_interaccion: Optional[int] = None,
    peor_caso_unitario: bool = False,
) -> Tuple[List[str], List[CategoriaRiesgo], List[Interaccion]]:
    """
    Genera un universo de r riesgos con importancias p_k >= 1 y n_interacciones
    candidatas garantizando cobertura global factible (union S_j == U).

    Si peor_caso_unitario=True, incluye interacciones de tamaño pequeño que fuerzan
    O(r) iteraciones del bucle voraz para evaluar empíricamente el régimen O(n * r^2).
    """
    if r <= 0:
        raise ValueError("El número de categorías de riesgo r debe ser >= 1.")
    if n_interacciones <= 0:
        raise ValueError("El número de interacciones candidatas debe ser >= 1.")

    ancho_r = max(2, len(str(r)))
    ancho_i = max(2, len(str(n_interacciones)))
    etiquetas_dominio = (
        "sesgo",
        "privacidad",
        "formato",
        "seguridad",
        "trazabilidad",
        "equidad",
        "robustez",
        "cumplimiento",
    )

    universo: List[str] = []
    categorias: List[CategoriaRiesgo] = []
    for k in range(1, r + 1):
        rid = f"R{k:0{ancho_r}d}"
        imp = float(rng.randint(1, 6)) if importancias_heterogeneas else 1.0
        universo.append(rid)
        categorias.append(
            CategoriaRiesgo(
                id=rid,
                categoria=etiquetas_dominio[(k - 1) % len(etiquetas_dominio)],
                importancia=imp,
            )
        )

    interacciones: List[Interaccion] = []
    if peor_caso_unitario:
        # Construcción exacta de peor caso cuadrático Theta(n_interacciones * r^2):
        # U = A U B con |A| = r // 2 y |B| = r - |A|. Una interacción base cubre A en
        # el paso 1; las restantes contienen todo A más un único riesgo de B, obligando
        # a |B| + 1 = Theta(r) iteraciones donde min(|S_j|, |U_rest|) = Theta(r).
        mitad_a = r // 2
        bloque_a = set(universo[:mitad_a])
        bloque_b = universo[mitad_a:]

        interacciones.append(
            Interaccion(
                id=f"INT-{1:0{ancho_i}d}",
                descripcion="Cobertura inicial del bloque compartido A",
                riesgos_cubiertos=set(bloque_a) if bloque_a else {universo[0]},
                costo=1.0,
            )
        )
        for j in range(2, n_interacciones + 1):
            r_unitario = bloque_b[(j - 2) % len(bloque_b)]
            conjunto = set(bloque_a) | {r_unitario}
            costo = float(2 + ((j - 2) % 5))
            interacciones.append(
                Interaccion(
                    id=f"INT-{j:0{ancho_i}d}",
                    descripcion=f"Interacción cuadrática sintética {j}",
                    riesgos_cubiertos=conjunto,
                    costo=costo,
                )
            )
    else:
        tope_tam = (
            max_riesgos_por_interaccion
            if max_riesgos_por_interaccion is not None
            else max(2, min(8, (r // 3) + 2))
        )
        tope_tam = min(r, max(1, tope_tam))

        for j in range(1, n_interacciones + 1):
            tam = rng.randint(1, tope_tam)
            elegidos = set(rng.sample(universo, tam))
            # Costo correlacionado parcialmente con cardinalidad + ruido aleatorio
            costo = float(max(1, tam * rng.randint(1, 3) + rng.randint(0, 5)))
            interacciones.append(
                Interaccion(
                    id=f"INT-{j:0{ancho_i}d}",
                    descripcion=f"Interacción sintética {j}",
                    riesgos_cubiertos=elegidos,
                    costo=costo,
                )
            )

    # Garantizar factibilidad global: repartir cualquier riesgo huérfano entre interacciones existentes
    cubiertos_totales: Set[str] = set()
    for it in interacciones:
        cubiertos_totales |= it.riesgos_cubiertos

    faltantes = [rid for rid in universo if rid not in cubiertos_totales]
    for idx_f, rid in enumerate(faltantes):
        destino = interacciones[idx_f % len(interacciones)]
        destino.riesgos_cubiertos.add(rid)

    return universo, categorias, interacciones


def generar_instancia_extrema_armonica(
    r: int,
    importancias_heterogeneas: bool = False,
) -> Tuple[List[str], List[CategoriaRiesgo], List[Interaccion]]:
    """
    Construye la familia canónica de peor caso de Johnson (1974) / Chvátal (1979)
    sobre un universo de r riesgos U = {R_1, ..., R_r}:
        - Una única interacción óptima global 'OPT_GLOBAL' cubre todo U con costo 1 + eps
          (o dos interacciones disjuntas de costo 1 en la variante cardinal pura, OPT = 2).
        - r interacciones 'TRAMPA_k' cubren {R_k} con costo 1 / (r - k + 1) para k = 1..r.

    En la versión ponderada por costo:
        - OPT_GLOBAL cubre todo U con costo 1.0001 => OPT_costo = 1.0001.
        - En el paso k quedan m = r - k + 1 elementos; TRAMPA_k tiene ratio (1/m)/1 = 1/m,
          estrictamente menor que el ratio de OPT_GLOBAL (1.0001 / m). El algoritmo voraz
          elige todas las r trampas pagando exactamente H_r = 1 + 1/2 + ... + 1/r!

    En la versión cardinal (para r >= 2):
        - Particiona U en dos mitades disjuntas OPT_A y OPT_B (OPT_card = 2), y añade
          conjuntos transversales de tamaños decrecientes floor(r / 2^t) que inducen al
          voraz cardinal a emplear ~ log_2(r) conjuntos.
    """
    if r < 2:
        raise ValueError("La instancia extrema armónica requiere r >= 2.")

    ancho_r = max(2, len(str(r)))
    universo = [f"R{k:0{ancho_r}d}" for k in range(1, r + 1)]
    categorias = [
        CategoriaRiesgo(
            id=rid,
            categoria="critica",
            importancia=float((idx % 4) + 1) if importancias_heterogeneas else 1.0,
        )
        for idx, rid in enumerate(universo)
    ]

    interacciones: List[Interaccion] = [
        Interaccion(
            id="Z_OPT_GLOBAL",
            descripcion="Cobertura unitaria global óptima",
            riesgos_cubiertos=set(universo),
            costo=1.0001,
        )
    ]
    for k in range(1, r + 1):
        m_restantes = r - k + 1
        rid = universo[k - 1]
        p_k = categorias[k - 1].importancia
        # Ajustar costo proporcional a p_k / sum_{j>=k} p_j para activar también el peor caso con importancia
        peso_cola = sum(c.importancia for c in categorias[k - 1 :])
        costo_trampa = (p_k / peso_cola) if importancias_heterogeneas else (1.0 / m_restantes)
        interacciones.append(
            Interaccion(
                id=f"A_TRAMPA_{k:0{ancho_r}d}",
                descripcion=f"Trampa armónica paso {k}",
                riesgos_cubiertos={rid},
                costo=round(max(1e-5, costo_trampa), 8),
            )
        )

    return universo, categorias, interacciones


def generar_instancia_extrema_cardinal(
    k_potencia: int,
) -> Tuple[List[str], List[Interaccion]]:
    """
    Construye la instancia canónica sin pesos donde OPT_card = 2 y el voraz cardinal
    selecciona exactamente k_potencia + 1 interacciones sobre r = 2^(k_potencia + 1) riesgos:
        - Dos conjuntos óptimos disjuntos Z_OPT_1 y Z_OPT_2 de tamaño m = 2^k cada uno (OPT = 2).
        - Para t = k-1, k-2, ..., 0: un conjunto transversal A_TRANSV de tamaño 2^(t+1)
          (2^t de Z_OPT_1 y 2^t de Z_OPT_2), que empata con el tamaño restante de cada mitad
          y gana el desempate determinista, más un transversal final para los últimos 2 elementos.
        Resultado exacto: OPT = 2, Voraz = k_potencia + 1 (razón (k + 1) / 2 <= H_r).
    """
    if k_potencia < 1:
        raise ValueError("k_potencia debe ser >= 1.")

    mitad = 1 << k_potencia
    r = 2 * mitad
    ancho = max(2, len(str(r)))
    izquierda = [f"R{i:0{ancho}d}" for i in range(1, mitad + 1)]
    derecha = [f"R{mitad + i:0{ancho}d}" for i in range(1, mitad + 1)]
    universo = izquierda + derecha

    interacciones: List[Interaccion] = [
        Interaccion(id="Z_OPT_1", descripcion="Mitad óptima izquierda", riesgos_cubiertos=set(izquierda), costo=1.0),
        Interaccion(id="Z_OPT_2", descripcion="Mitad óptima derecha", riesgos_cubiertos=set(derecha), costo=1.0),
    ]

    cursor = 0
    paso = 1
    for t in range(k_potencia - 1, -1, -1):
        bloque = 1 << t
        transversal = set(izquierda[cursor : cursor + bloque] + derecha[cursor : cursor + bloque])
        interacciones.append(
            Interaccion(
                id=f"A_TRANSV_{paso:02d}",
                descripcion=f"Transversal voraz tamaño {2 * bloque}",
                riesgos_cubiertos=transversal,
                costo=1.0,
            )
        )
        cursor += bloque
        paso += 1

    # Últimos dos elementos remanentes (uno de cada mitad)
    interacciones.append(
        Interaccion(
            id=f"A_TRANSV_{paso:02d}",
            descripcion="Transversal final tamaño 2",
            riesgos_cubiertos={izquierda[-1], derecha[-1]},
            costo=1.0,
        )
    )

    return universo, interacciones


def generar_caso_sintetico(
    id_caso: str,
    n_etapas: int,
    presupuesto_B: Optional[int] = None,
    r_riesgos: int = 12,
    n_interacciones: int = 25,
    es_dag: bool = False,
    m_aristas: Optional[int] = None,
    importancias_heterogeneas: bool = True,
    incluir_presupuesto_conjunto: bool = True,
    peor_caso_auditoria: bool = False,
    seed: int = 42,
) -> CasoPruebaEntrada:
    """
    Construye un CasoPruebaEntrada sintético completo, reproducible a partir de 'seed'.
    """
    rng = random.Random(seed)
    etapas = generar_etapas_sinteticas(n=n_etapas, rng=rng)
    ids_etapas = [str(e.id) for e in etapas]

    costo_total_etapas = sum(e.costo_aceleracion for e in etapas)
    b_acel = (
        presupuesto_B
        if presupuesto_B is not None
        else max(1, int(0.35 * costo_total_etapas))
    )

    if es_dag:
        m_obj = m_aristas if m_aristas is not None else max(n_etapas - 1, 3 * n_etapas)
        flujo: Optional[List[AristaFlujo]] = generar_aristas_dag_sintetico(
            ids_etapas=ids_etapas,
            m_objetivo=m_obj,
            rng=rng,
        )
    else:
        flujo = None

    universo, categorias, interacciones = generar_auditoria_sintetica(
        r=r_riesgos,
        n_interacciones=n_interacciones,
        rng=rng,
        importancias_heterogeneas=importancias_heterogeneas,
        peor_caso_unitario=peor_caso_auditoria,
    )

    b_conj: Optional[int] = None
    if incluir_presupuesto_conjunto:
        costo_aud_aprox = max(8, int(sum(it.costo for it in interacciones) * 0.22))
        b_conj = b_acel + costo_aud_aprox

    tipo_txt = f"DAG (m={len(flujo) if flujo is not None else 0})" if es_dag else "Cadena en serie"
    return CasoPruebaEntrada(
        id_caso=id_caso,
        descripcion=(
            f"Instancia sintética reproducible (seed={seed}): {tipo_txt}, "
            f"n={n_etapas}, B={b_acel}, r={r_riesgos}, n_aud={n_interacciones}"
        ),
        presupuesto_aceleracion=b_acel,
        etapas=etapas,
        universo_riesgos=universo,
        interacciones=interacciones,
        presupuesto_conjunto=b_conj,
        flujo=flujo,
        categorias_riesgo=categorias,
    )


def exportar_lote_casos_sinteticos(
    directorio_destino: Union[str, Path],
    tamanos_n: Sequence[int] = (25, 50, 100, 200, 400),
    seed_base: int = 2026,
) -> List[Path]:
    """
    Exporta a disco un lote reproducible de al menos 5 instancias sintéticas JSON
    de tamaño creciente en n para inspección directa o ejecución por CLI.
    """
    destino = Path(directorio_destino)
    destino.mkdir(parents=True, exist_ok=True)
    rutas: List[Path] = []

    for idx, n_val in enumerate(tamanos_n):
        caso = generar_caso_sintetico(
            id_caso=f"sintetico_dag_n{n_val:04d}",
            n_etapas=n_val,
            r_riesgos=max(10, min(25, 8 + idx * 3)),
            n_interacciones=max(20, n_val // 2),
            es_dag=True,
            m_aristas=3 * n_val,
            seed=seed_base + idx * 17,
        )
        ruta = guardar_resultado(caso.a_diccionario(), destino / f"{caso.id_caso}.json")
        rutas.append(ruta)

    return rutas
