from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

from src.models.etapa import Etapa
from src.models.interaccion import Interaccion
from src.models.arista_flujo import AristaFlujo
from src.models.categoria_riesgo import CategoriaRiesgo
from src.models.grafo_flujo import GrafoFlujo


@dataclass
class CasoPruebaEntrada:
    """
    Estructura agregada de entrada para un caso de prueba completo.
    Mantiene retrocompatibilidad total con la Primera Entrega (cuando 'flujo'
    y 'categorias_riesgo' se omiten) y soporta flujos en DAG general e
    importancias heterogéneas por categoría de riesgo.
    """

    id_caso: str
    descripcion: str
    presupuesto_aceleracion: int
    etapas: List[Etapa]
    universo_riesgos: List[str]
    interacciones: List[Interaccion]
    presupuesto_conjunto: Optional[int] = None
    flujo: Optional[List[AristaFlujo]] = None
    categorias_riesgo: List[CategoriaRiesgo] = field(default_factory=list)
    grafo: GrafoFlujo = field(init=False)

    def __post_init__(self) -> None:
        if isinstance(self.presupuesto_aceleracion, bool) or not isinstance(
            self.presupuesto_aceleracion, int
        ):
            raise ValueError("El presupuesto de aceleración B debe ser un entero.")
        if self.presupuesto_aceleracion < 0:
            raise ValueError(
                f"El presupuesto de aceleración no puede ser negativo: {self.presupuesto_aceleracion}."
            )

        if self.presupuesto_conjunto is not None:
            if isinstance(self.presupuesto_conjunto, bool) or not isinstance(
                self.presupuesto_conjunto, int
            ):
                raise ValueError("El presupuesto conjunto debe ser un entero.")
            if self.presupuesto_conjunto < 0:
                raise ValueError(
                    f"El presupuesto conjunto no puede ser negativo: {self.presupuesto_conjunto}."
                )

        self.universo_riesgos = [str(r).strip() for r in self.universo_riesgos]
        if len(set(self.universo_riesgos)) != len(self.universo_riesgos):
            raise ValueError("El universo de riesgos contiene identificadores duplicados.")

        if not self.categorias_riesgo:
            self.categorias_riesgo = [
                CategoriaRiesgo(id=rid, categoria="", importancia=1.0)
                for rid in self.universo_riesgos
            ]
        else:
            ids_cat = [c.id for c in self.categorias_riesgo]
            if len(set(ids_cat)) != len(ids_cat):
                raise ValueError("La lista 'categorias_riesgo' contiene identificadores duplicados.")
            if not self.universo_riesgos:
                self.universo_riesgos = list(ids_cat)
            elif set(ids_cat) != set(self.universo_riesgos):
                raise ValueError(
                    "Los identificadores de 'categorias_riesgo' no coinciden con 'universo_riesgos'."
                )

        if self.flujo is None:
            self.grafo = GrafoFlujo.desde_cadena(self.etapas)
        else:
            self.grafo = GrafoFlujo(
                etapas=self.etapas,
                aristas=list(self.flujo),
                flujo_inferido=False,
            )

    @property
    def importancias(self) -> Dict[str, float]:
        return {c.id: c.importancia for c in self.categorias_riesgo}

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "id_caso": self.id_caso,
            "descripcion": self.descripcion,
            "presupuesto_aceleracion": self.presupuesto_aceleracion,
            "presupuesto_conjunto": self.presupuesto_conjunto,
            "etapas": [e.a_diccionario() for e in self.etapas],
            "flujo": [a.a_diccionario() for a in self.grafo.aristas],
            "flujo_inferido": self.grafo.flujo_inferido,
            "universo_riesgos": list(self.universo_riesgos),
            "categorias_riesgo": [c.a_diccionario() for c in self.categorias_riesgo],
            "interacciones": [it.a_diccionario() for it in self.interacciones],
        }
