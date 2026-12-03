from dataclasses import dataclass, field
from typing import Dict, List, Any, Set, Tuple

from src.models.etapa import Etapa
from src.models.arista_flujo import AristaFlujo
from src.algorithms.orden_topologico import ordenar_topologicamente, extraer_ciclo_dirigido


@dataclass
class GrafoFlujo:
    """
    Representa el flujo de trabajo como un Grafo Acíclico Dirigido (DAG) G = (V, E),
    donde V corresponde a las etapas y E a las relaciones de precedencia directa.

    Valida en construcción:
        1. Unicidad de identificadores de etapa (normalizados a str).
        2. Existencia de ambos extremos para toda arista dirigida.
        3. Ausencia de aristas paralelas duplicadas.
        4. Aciclicidad estricta mediante el algoritmo de Kahn en Theta(n + m).
    """

    etapas: List[Etapa]
    aristas: List[AristaFlujo]
    flujo_inferido: bool = False

    ids_etapas: List[str] = field(init=False)
    indice: Dict[str, Etapa] = field(init=False)
    posicion_etapa: Dict[str, int] = field(init=False)
    sucesores: Dict[str, List[str]] = field(init=False)
    predecesores: Dict[str, List[str]] = field(init=False)
    orden_topologico: List[str] = field(init=False)

    def __post_init__(self) -> None:
        self.ids_etapas = []
        self.indice = {}
        self.posicion_etapa = {}

        for pos, etapa in enumerate(self.etapas):
            eid = str(etapa.id).strip()
            if not eid:
                raise ValueError("Toda etapa debe poseer un identificador no vacío.")
            if eid in self.indice:
                raise ValueError(f"Identificador de etapa duplicado en el flujo: '{eid}'.")
            self.ids_etapas.append(eid)
            self.indice[eid] = etapa
            self.posicion_etapa[eid] = pos

        self.sucesores = {eid: [] for eid in self.ids_etapas}
        self.predecesores = {eid: [] for eid in self.ids_etapas}
        aristas_vistas: Set[Tuple[str, str]] = set()

        for arista in self.aristas:
            u = arista.origen
            v = arista.destino
            if u not in self.indice:
                raise ValueError(
                    f"La arista '{u} -> {v}' referencia un nodo origen inexistente: '{u}'."
                )
            if v not in self.indice:
                raise ValueError(
                    f"La arista '{u} -> {v}' referencia un nodo destino inexistente: '{v}'."
                )
            par = (u, v)
            if par in aristas_vistas:
                raise ValueError(f"Arista dirigida duplicada en el flujo: '{u} -> {v}'.")
            aristas_vistas.add(par)
            self.sucesores[u].append(v)
            self.predecesores[v].append(u)

        orden, no_ordenados = ordenar_topologicamente(self.ids_etapas, self.sucesores)
        if no_ordenados:
            ciclo = extraer_ciclo_dirigido(no_ordenados, self.sucesores)
            detalle_ciclo = " -> ".join(ciclo) if ciclo else ", ".join(no_ordenados)
            raise ValueError(
                f"El flujo contiene al menos un ciclo dirigido (no es un DAG): {detalle_ciclo}."
            )
        self.orden_topologico = orden

    @property
    def n(self) -> int:
        return len(self.etapas)

    @property
    def m(self) -> int:
        return len(self.aristas)

    @property
    def fuentes(self) -> List[str]:
        return [eid for eid in self.ids_etapas if len(self.predecesores[eid]) == 0]

    @property
    def sumideros(self) -> List[str]:
        return [eid for eid in self.ids_etapas if len(self.sucesores[eid]) == 0]

    @property
    def es_cadena_en_serie(self) -> bool:
        """
        Determina en O(n) si el DAG es una única cadena dirigida en serie:
        para n <= 1 equivale a m == 0; para n >= 2 equivale exactamente a
        m == n - 1 con grado de entrada <= 1 y grado de salida <= 1 en todo vértice
        (en un DAG acíclico esto garantiza unicidad de fuente y camino hamiltoniano único).
        """
        if self.n <= 1:
            return self.m == 0
        if self.m != self.n - 1:
            return False
        return all(
            len(self.predecesores[eid]) <= 1 and len(self.sucesores[eid]) <= 1
            for eid in self.ids_etapas
        )

    @classmethod
    def desde_cadena(cls, etapas: List[Etapa]) -> "GrafoFlujo":
        aristas = [
            AristaFlujo(origen=str(etapas[i].id), destino=str(etapas[i + 1].id))
            for i in range(len(etapas) - 1)
        ]
        return cls(etapas=list(etapas), aristas=aristas, flujo_inferido=True)

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "n_etapas": self.n,
            "m_aristas": self.m,
            "flujo_inferido": self.flujo_inferido,
            "es_cadena_en_serie": self.es_cadena_en_serie,
            "fuentes": self.fuentes,
            "sumideros": self.sumideros,
            "orden_topologico": self.orden_topologico,
            "aristas": [a.a_diccionario() for a in self.aristas],
        }
