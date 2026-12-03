from dataclasses import dataclass
from typing import Set, Union, Dict, Any


@dataclass
class Interaccion:
    """
    Representa una interacción candidata de auditoría normativa.

    Invariantes del dominio:
        - costo (w_j): número real estrictamente positivo (> 0).
        - riesgos_cubiertos (S_j): conjunto de identificadores de riesgo (str).
    """

    id: Union[int, str]
    descripcion: str
    riesgos_cubiertos: Set[str]
    costo: float = 1.0

    def __post_init__(self) -> None:
        self.riesgos_cubiertos = set(str(r) for r in self.riesgos_cubiertos)
        if isinstance(self.costo, bool) or not isinstance(self.costo, (int, float)) or self.costo <= 0:
            raise ValueError(
                f"El costo de la interacción {self.id} debe ser estrictamente positivo (> 0)."
            )
        self.costo = float(self.costo)

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "descripcion": self.descripcion,
            "riesgos_cubiertos": sorted(list(self.riesgos_cubiertos)),
            "costo": self.costo,
        }
