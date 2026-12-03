import math
from dataclasses import dataclass
from typing import Dict, Any


@dataclass(frozen=True)
class CategoriaRiesgo:
    """
    Representa una categoría de riesgo normativo dentro del universo U,
    con un peso o importancia relativa p_k > 0 (Variante 1).
    """

    id: str
    categoria: str = ""
    importancia: float = 1.0

    def __post_init__(self) -> None:
        id_limpio = str(self.id).strip()
        if not id_limpio:
            raise ValueError("El identificador 'id' de CategoriaRiesgo no puede ser vacío.")
        object.__setattr__(self, "id", id_limpio)
        object.__setattr__(self, "categoria", str(self.categoria))

        if isinstance(self.importancia, bool) or not isinstance(self.importancia, (int, float)):
            raise ValueError(
                f"La importancia de la categoría '{id_limpio}' debe ser numérica."
            )
        valor_imp = float(self.importancia)
        if not math.isfinite(valor_imp) or valor_imp <= 0.0:
            raise ValueError(
                f"La importancia de la categoría '{id_limpio}' debe ser finita y > 0 (recibido: {self.importancia})."
            )
        object.__setattr__(self, "importancia", valor_imp)

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "categoria": self.categoria,
            "importancia": self.importancia,
        }
