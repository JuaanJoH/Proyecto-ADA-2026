from dataclasses import dataclass
from typing import Union, Dict, Any


@dataclass
class PasoDecisionDP:
    etapa_id: Union[int, str]
    nombre_etapa: str
    duracion_original: int
    costo: int
    reduccion: int
    acelerada: bool
    presupuesto_disponible_previo: int
    presupuesto_restante: int
    motivo_decision: str

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "etapa_id": self.etapa_id,
            "nombre_etapa": self.nombre_etapa,
            "duracion_original": self.duracion_original,
            "costo": self.costo,
            "reduccion": self.reduccion,
            "acelerada": self.acelerada,
            "presupuesto_disponible_previo": self.presupuesto_disponible_previo,
            "presupuesto_restante": self.presupuesto_restante,
            "motivo_decision": self.motivo_decision,
        }
