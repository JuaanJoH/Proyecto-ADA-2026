from dataclasses import dataclass, asdict
from typing import Dict, Any, Union


@dataclass
class Etapa:
    """
    Representa una etapa del flujo de trabajo.

    Invariantes del dominio:
        - duracion_original (t_i): entero >= 0
        - costo_aceleracion (c_i): entero >= 0
        - reduccion_tiempo (d_i): entero tal que 0 <= d_i <= t_i
    """

    id: Union[int, str]
    nombre: str
    duracion_original: int
    costo_aceleracion: int
    reduccion_tiempo: int

    def __post_init__(self) -> None:
        for campo, valor in (
            ("duracion_original", self.duracion_original),
            ("costo_aceleracion", self.costo_aceleracion),
            ("reduccion_tiempo", self.reduccion_tiempo),
        ):
            if isinstance(valor, bool) or not isinstance(valor, int):
                raise ValueError(
                    f"El atributo '{campo}' de la etapa {self.id} debe ser un entero (int)."
                )

        if self.duracion_original < 0:
            raise ValueError(f"La duración original de la etapa {self.id} debe ser >= 0.")
        if self.costo_aceleracion < 0:
            raise ValueError(f"El costo de aceleración de la etapa {self.id} debe ser >= 0.")
        if self.reduccion_tiempo < 0:
            raise ValueError(f"La reducción de tiempo de la etapa {self.id} debe ser >= 0.")
        if self.reduccion_tiempo > self.duracion_original:
            raise ValueError(
                f"La reducción de tiempo ({self.reduccion_tiempo}) no puede ser mayor "
                f"a la duración original ({self.duracion_original}) en la etapa {self.id}."
            )

    def a_diccionario(self) -> Dict[str, Any]:
        return asdict(self)
