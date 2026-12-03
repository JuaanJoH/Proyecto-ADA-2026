from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional


@dataclass
class PasoAceleracionDAG:
    """Registro trazable de una decisión en la aceleración de un DAG."""

    iteracion: int
    criterio: str
    duracion_critica_antes: int
    camino_critico_antes: List[str]
    etapas_criticas: List[str]
    candidatos_evaluados: List[Dict[str, Any]]
    etapa_elegida: Optional[str]
    duracion_critica_despues: int
    presupuesto_restante: int
    motivo: str = ""

    def a_diccionario(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ResultadoAceleracionDAG:
    """Resultado consolidado de la aceleración bajo presupuesto sobre un DAG general."""

    metodo: str
    duracion_critica_original: int
    duracion_critica_final: int
    ahorro_logrado: int
    presupuesto_total: int
    presupuesto_usado: int
    presupuesto_remanente: int
    etapas_aceleradas: List[str]
    detalle_etapas_aceleradas: List[Dict[str, Any]]
    vector_decision_binario: List[int]
    camino_critico_inicial: List[str]
    camino_critico_final: List[str]
    tiempos_por_etapa_final: List[Dict[str, Any]]
    traza_iteraciones: List[PasoAceleracionDAG]
    es_optimo_certificado: bool
    nodos_explorados: int
    metricas: Dict[str, Any]

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "metodo": self.metodo,
            "duracion_critica_original": self.duracion_critica_original,
            "duracion_critica_final": self.duracion_critica_final,
            "ahorro_logrado": self.ahorro_logrado,
            "presupuesto_total": self.presupuesto_total,
            "presupuesto_usado": self.presupuesto_usado,
            "presupuesto_remanente": self.presupuesto_remanente,
            "etapas_aceleradas": list(self.etapas_aceleradas),
            "detalle_etapas_aceleradas": list(self.detalle_etapas_aceleradas),
            "vector_decision_binario": list(self.vector_decision_binario),
            "camino_critico_inicial": list(self.camino_critico_inicial),
            "camino_critico_final": list(self.camino_critico_final),
            "tiempos_por_etapa_final": list(self.tiempos_por_etapa_final),
            "traza_iteraciones": [p.a_diccionario() for p in self.traza_iteraciones],
            "es_optimo_certificado": self.es_optimo_certificado,
            "nodos_explorados": self.nodos_explorados,
            "metricas": dict(self.metricas),
        }
