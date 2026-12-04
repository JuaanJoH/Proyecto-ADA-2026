from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union


@dataclass
class ResultadoAuditoriaImportancia:
    """Resultado del voraz ponderado por importancia de categorías de riesgo (Variante 1)."""

    metodo: str
    cardinalidad_cobertura: int
    costo_total: float
    importancia_total_universo: float
    importancia_cubierta: float
    es_cobertura_completa: bool
    interacciones_seleccionadas: List[Union[int, str]]
    detalle_interacciones: List[Dict[str, Any]]
    universo_objetivo: List[str]
    riesgos_huerfanos_no_cubiertos: List[str]
    cota_armonica_clasica_Hr: float
    cota_armonica_importancia_continua: float
    cota_armonica_importancia_discreta: Optional[float]
    traza_paso_a_paso: List[Dict[str, Any]]

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "metodo": self.metodo,
            "cardinalidad_cobertura": self.cardinalidad_cobertura,
            "costo_total": self.costo_total,
            "importancia_total_universo": self.importancia_total_universo,
            "importancia_cubierta": self.importancia_cubierta,
            "es_cobertura_completa": self.es_cobertura_completa,
            "interacciones_seleccionadas": list(self.interacciones_seleccionadas),
            "detalle_interacciones": list(self.detalle_interacciones),
            "universo_objetivo": list(self.universo_objetivo),
            "riesgos_huerfanos_no_cubiertos": list(self.riesgos_huerfanos_no_cubiertos),
            "cota_armonica_clasica_Hr": self.cota_armonica_clasica_Hr,
            "cota_armonica_importancia_continua": self.cota_armonica_importancia_continua,
            "cota_armonica_importancia_discreta": self.cota_armonica_importancia_discreta,
            "traza_paso_a_paso": list(self.traza_paso_a_paso),
        }
