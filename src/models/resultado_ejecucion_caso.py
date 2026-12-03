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

    def a_diccionario(self) -> Dict[str, Any]:
        datos = asdict(self)
        if self.ruta_critica_dag is None:
            datos.pop("ruta_critica_dag", None)
        if self.aceleracion_dag is None:
            datos.pop("aceleracion_dag", None)
        return datos
