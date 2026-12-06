from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class EvaluacionRepartoConjunto:
    """Un reparto presupuestal (auditoría, aceleración) evaluado dentro del presupuesto global."""

    estrategia_auditoria: str
    costo_auditoria: float
    presupuesto_aceleracion_disponible: int
    presupuesto_aceleracion_usado: int
    costo_conjunto_total: float
    duracion_critica_final: int
    ahorro_tiempo: int
    factible: bool
    perdida_reduccion_tiempo_vs_optimo: Optional[int] = None
    interacciones_seleccionadas: List[str] = field(default_factory=list)
    etapas_aceleradas: List[str] = field(default_factory=list)

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "estrategia_auditoria": self.estrategia_auditoria,
            "costo_auditoria": self.costo_auditoria,
            "presupuesto_aceleracion_disponible": self.presupuesto_aceleracion_disponible,
            "presupuesto_aceleracion_usado": self.presupuesto_aceleracion_usado,
            "costo_conjunto_total": self.costo_conjunto_total,
            "duracion_critica_final": self.duracion_critica_final,
            "ahorro_tiempo": self.ahorro_tiempo,
            "perdida_reduccion_tiempo_vs_optimo": self.perdida_reduccion_tiempo_vs_optimo,
            "interacciones_seleccionadas": list(self.interacciones_seleccionadas),
            "etapas_aceleradas": list(self.etapas_aceleradas),
            "factible": self.factible,
        }


@dataclass
class ResultadoOptimizacionConjunta:
    """Decisión simultánea (X, Y): etapas a acelerar e interacciones a auditar (Variante 2)."""

    metodo: str
    es_factible: bool
    es_optimo_certificado: bool
    presupuesto_conjunto_disponible: int
    tope_aceleracion: Optional[int]
    costo_auditoria: float
    costo_aceleracion: int
    costo_conjunto_usado: float
    presupuesto_conjunto_remanente: float
    duracion_original: int
    duracion_final: int
    ahorro_tiempo: int
    etapas_aceleradas: List[str]
    interacciones_auditadas: List[Any]
    es_cobertura_completa: bool
    comparativa_repartos: List[EvaluacionRepartoConjunto]
    detalle_aceleracion: Dict[str, Any]
    detalle_auditoria: Dict[str, Any]
    motivo_decision: str
    ultima_fila_dp: Optional[List[int]] = None
    perdida_reduccion_voraz_ponderado: Optional[int] = None
    perdida_reduccion_voraz_estandar: Optional[int] = None

    def a_diccionario(self) -> Dict[str, Any]:
        return {
            "metodo": self.metodo,
            "es_factible": self.es_factible,
            "es_optimo_certificado": self.es_optimo_certificado,
            "presupuesto_conjunto_disponible": self.presupuesto_conjunto_disponible,
            "tope_aceleracion": self.tope_aceleracion,
            "costo_auditoria": self.costo_auditoria,
            "costo_aceleracion": self.costo_aceleracion,
            "costo_conjunto_usado": self.costo_conjunto_usado,
            "presupuesto_conjunto_remanente": self.presupuesto_conjunto_remanente,
            "duracion_original": self.duracion_original,
            "duracion_final": self.duracion_final,
            "ahorro_tiempo": self.ahorro_tiempo,
            "perdida_reduccion_voraz_ponderado": self.perdida_reduccion_voraz_ponderado,
            "perdida_reduccion_voraz_estandar": self.perdida_reduccion_voraz_estandar,
            "ultima_fila_dp": list(self.ultima_fila_dp) if self.ultima_fila_dp is not None else None,
            "etapas_aceleradas": list(self.etapas_aceleradas),
            "interacciones_auditadas": list(self.interacciones_auditadas),
            "es_cobertura_completa": self.es_cobertura_completa,
            "comparativa_repartos": [c.a_diccionario() for c in self.comparativa_repartos],
            "detalle_aceleracion": self.detalle_aceleracion,
            "detalle_auditoria": self.detalle_auditoria,
            "motivo_decision": self.motivo_decision,
        }
