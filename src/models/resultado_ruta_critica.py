from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any


@dataclass
class TiemposEtapaCPM:
    """Tiempos tempranos, tardíos y holgura de una etapa en el método de la ruta crítica."""

    etapa_id: str
    nombre_etapa: str
    duracion_original: int
    duracion_efectiva: int
    acelerada: bool
    inicio_temprano: int
    fin_temprano: int
    inicio_tardio: int
    fin_tardio: int
    holgura: int
    es_critica: bool
    predecesor_critico: Optional[str]

    def a_diccionario(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PasoTrazaCPM:
    """Registro de una transición de programación dinámica sobre el orden topológico."""

    paso: int
    etapa_id: str
    duracion_efectiva: int
    predecesores_evaluados: List[Dict[str, Any]]
    predecesor_elegido: Optional[str]
    inicio_temprano: int
    fin_temprano: int

    def a_diccionario(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ResultadoRutaCritica:
    """Resultado integral del algoritmo de ruta más larga (camino crítico) en un DAG."""

    duracion_critica: int
    camino_critico: List[str]
    etapas_criticas: List[str]
    orden_topologico: List[str]
    tiempos_por_etapa: List[TiemposEtapaCPM]
    traza_dp: List[PasoTrazaCPM]
    metricas: Dict[str, int]

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "duracion_critica": self.duracion_critica,
            "camino_critico": list(self.camino_critico),
            "etapas_criticas": list(self.etapas_criticas),
            "orden_topologico": list(self.orden_topologico),
            "tiempos_por_etapa": [t.a_diccionario() for t in self.tiempos_por_etapa],
            "traza_dp": [p.a_diccionario() for p in self.traza_dp],
            "metricas": dict(self.metricas),
        }
