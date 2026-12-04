from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Union


@dataclass
class ResultadoAuditoriaExacta:
    """Resultado del Branch & Bound exacto de Set Cover (cardinalidad o costo mínimo)."""

    metodo: str
    objetivo: str
    es_factible: bool
    es_optimo_certificado: bool
    nodos_explorados: int
    interacciones_descartadas_por_dominancia: int
    cardinalidad_cobertura: int
    costo_total: float
    interacciones_seleccionadas: List[Union[int, str]]
    detalle_interacciones: List[Dict[str, Any]]
    universo_objetivo: List[str]
    riesgos_cubiertos_totales: List[str]
    es_cobertura_completa: bool
    riesgos_huerfanos_no_cubiertos: List[str]
    motivo: str

    def a_diccionario(self) -> Dict[str, Any]:
        return asdict(self)
