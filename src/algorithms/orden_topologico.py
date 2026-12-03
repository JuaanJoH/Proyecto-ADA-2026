"""
Ordenamiento topológico mediante el algoritmo de Kahn en tiempo lineal.

Módulo algorítmico puro sin dependencias de modelos ni efectos de E/S,
reutilizable tanto para validar aciclicidad en GrafoFlujo como para la
programación dinámica de ruta crítica sobre DAGs.
"""

from collections import deque
from typing import Dict, List, Mapping, Sequence, Tuple


def ordenar_topologicamente(
    ids: Sequence[str],
    sucesores: Mapping[str, Sequence[str]],
) -> Tuple[List[str], List[str]]:
    """
    Calcula un ordenamiento topológico determinista mediante el algoritmo de Kahn.

    Conteo de operaciones elementales (n = |V|, m = |E|):
        1. Inicialización de grados de entrada en 0 para los n vértices: Theta(n).
        2. Recorrido de listas de adyacencia para acumular grados de entrada: Theta(n + m).
        3. Encolado inicial de vértices fuente (grado_entrada == 0): Theta(n).
        4. Bucle principal: cada vértice se desencola a lo sumo una vez (O(n)) y cada
           arista saliente se examina y decrementa a lo sumo una vez (O(m)).
        Total exacto en grafos acíclicos: T(n, m) = Theta(n + m).

    Retorna:
        Tupla (orden_topologico, nodos_no_ordenados). Si el grafo es un DAG válido,
        nodos_no_ordenados es vacío y len(orden_topologico) == len(ids). Si existe al
        menos un ciclo dirigido, nodos_no_ordenados contiene los vértices involucrados
        en ciclos o alcanzables desde ellos.
    """
    grado_entrada: Dict[str, int] = {vid: 0 for vid in ids}
    for u in ids:
        for v in sucesores.get(u, ()):
            grado_entrada[v] = grado_entrada.get(v, 0) + 1

    cola: deque[str] = deque(vid for vid in ids if grado_entrada[vid] == 0)
    orden: List[str] = []

    while cola:
        u = cola.popleft()
        orden.append(u)
        for v in sucesores.get(u, ()):
            grado_entrada[v] -= 1
            if grado_entrada[v] == 0:
                cola.append(v)

    if len(orden) == len(ids):
        return orden, []

    ordenados_set = set(orden)
    nodos_no_ordenados = [vid for vid in ids if vid not in ordenados_set]
    return orden, nodos_no_ordenados


def extraer_ciclo_dirigido(
    nodos_candidatos: Sequence[str],
    sucesores: Mapping[str, Sequence[str]],
) -> List[str]:
    """
    Extrae un ciclo dirigido concreto dentro del subgrafo inducido por nodos_candidatos
    mediante búsqueda en profundidad con tres colores en tiempo O(n + m).

    Retorna la secuencia cerrada [v_0, v_1, ..., v_k, v_0] si halla un ciclo,
    o lista vacía en caso contrario.
    """
    en_subgrafo = set(nodos_candidatos)
    estado: Dict[str, int] = {u: 0 for u in nodos_candidatos}  # 0: no visitado, 1: en pila, 2: cerrado
    padre: Dict[str, str] = {}

    for inicio in nodos_candidatos:
        if estado[inicio] != 0:
            continue

        pila: List[Tuple[str, int]] = [(inicio, 0)]
        estado[inicio] = 1

        while pila:
            u, idx_vecino = pila[-1]
            vecinos = [w for w in sucesores.get(u, ()) if w in en_subgrafo]
            if idx_vecino < len(vecinos):
                pila[-1] = (u, idx_vecino + 1)
                v = vecinos[idx_vecino]
                if estado[v] == 0:
                    padre[v] = u
                    estado[v] = 1
                    pila.append((v, 0))
                elif estado[v] == 1:
                    ciclo = [v]
                    actual = u
                    while actual != v:
                        ciclo.append(actual)
                        actual = padre[actual]
                    ciclo.append(v)
                    ciclo.reverse()
                    return ciclo
            else:
                estado[u] = 2
                pila.pop()

    return []
