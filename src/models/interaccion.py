from dataclasses import dataclass
from typing import Set, Union, Dict, Any, Optional


@dataclass
class Interaccion:
    """
    Representa una interacción candidata de auditoría normativa.

    Invariantes del dominio:
        - costo (w_j): número real estrictamente positivo (> 0).
        - riesgos_cubiertos (S_j): conjunto de identificadores de riesgo (str).
        - etapa_id: identificador opcional de la etapa a la que pertenece la variación
          de auditoría. Si dos interacciones comparten el mismo etapa_id, son
          mutuamente excluyentes (a lo sumo una variación por etapa).
    """

    id: Union[int, str]
    descripcion: str
    riesgos_cubiertos: Set[str]
    costo: float = 1.0
    etapa_id: Optional[str] = None

    def __post_init__(self) -> None:
        self.riesgos_cubiertos = set(str(r) for r in self.riesgos_cubiertos)
        if isinstance(self.costo, bool) or not isinstance(self.costo, (int, float)) or self.costo <= 0:
            raise ValueError(
                f"El costo de la interacción {self.id} debe ser estrictamente positivo (> 0)."
            )
        self.costo = float(self.costo)
        if self.etapa_id is not None:
            self.etapa_id = str(self.etapa_id)

    def a_diccionario(self) -> Dict[str, Any]:
        datos: Dict[str, Any] = {
            "id": self.id,
            "descripcion": self.descripcion,
            "riesgos_cubiertos": sorted(list(self.riesgos_cubiertos)),
            "costo": self.costo,
        }
        if self.etapa_id is not None:
            datos["etapa_id"] = self.etapa_id
        return datos
