from dataclasses import dataclass
from typing import Dict, Any


@dataclass(frozen=True)
class AristaFlujo:
    """
    Representa una dependencia de precedencia dirigida (origen -> destino)
    entre dos etapas del flujo de trabajo.
    """

    origen: str
    destino: str

    def __post_init__(self) -> None:
        orig = str(self.origen).strip()
        dest = str(self.destino).strip()
        if not orig or not dest:
            raise ValueError("Los extremos 'origen' y 'destino' de una arista no pueden ser vacíos.")
        if orig == dest:
            raise ValueError(
                f"No se permiten bucles (auto-ciclos) en el flujo: '{orig} -> {dest}'."
            )
        object.__setattr__(self, "origen", orig)
        object.__setattr__(self, "destino", dest)

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "origen": self.origen,
            "destino": self.destino,
        }
