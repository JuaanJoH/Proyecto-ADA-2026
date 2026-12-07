from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional


@dataclass
class ResultadoEjecucionCaso:
    id_caso: str
    timestamp_utc: str
    tiempos_ejecucion_segundos: Dict[str, float]
    aceleracion_dp: Dict[str, Any]
    auditoria_voraz: Dict[str, Any]
    auditoria_ponderada: Dict[str, Any]
    ruta_critica_dag: Optional[Dict[str, Any]] = None
    aceleracion_dag: Optional[Dict[str, Any]] = None
    auditoria_importancia: Optional[Dict[str, Any]] = None
    auditoria_exacta: Optional[Dict[str, Any]] = None
    optimizacion_conjunta: Optional[Dict[str, Any]] = None
    seed: int = 2026

    def a_diccionario(self) -> Dict[str, Any]:
        datos = asdict(self)
        for clave in (
            "ruta_critica_dag",
            "aceleracion_dag",
            "auditoria_importancia",
            "auditoria_exacta",
            "optimizacion_conjunta",
        ):
            if datos.get(clave) is None:
                datos.pop(clave, None)
        return datos
