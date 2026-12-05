from dataclasses import dataclass
from typing import List, Union, Dict, Any


@dataclass
class PasoTrazaVoraz:
    iteracion: int
    interaccion_elegida: Union[int, str]
    descripcion: str
    riesgos_nuevos_cubiertos: List[str]
    total_riesgos_nuevos: int
    riesgos_restantes_por_cubrir: List[str]
    candidatos_evaluados: List[Dict[str, Any]]

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "iteracion": self.iteracion,
            "interaccion_elegida": self.interaccion_elegida,
            "descripcion": self.descripcion,
            "riesgos_nuevos_cubiertos": self.riesgos_nuevos_cubiertos,
            "total_riesgos_nuevos": self.total_riesgos_nuevos,
            "riesgos_restantes_por_cubrir": self.riesgos_restantes_por_cubrir,
            "candidatos_evaluados": self.candidatos_evaluados,
        }
