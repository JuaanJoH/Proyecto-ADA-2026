from dataclasses import dataclass, asdict
from typing import Union, Dict, Any


@dataclass
class PasoDecisionDP:
    etapa_id: Union[int, str]
    nombre_etapa: str
    costo: int
    reduccion: int
    acelerada: bool
    presupuesto_disponible: int
    presupuesto_restante: int
    motivo: str

    def a_diccionario(self) -> Dict[str, Any]:
        return asdict(self)
