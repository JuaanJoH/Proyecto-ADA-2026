"""
Solucionador exacto de Cobertura de Conjuntos (Set Cover) por Branch & Bound.

Sirve para (a) certificar el costo mínimo de auditoría dentro de la optimización conjunta
exacta y (b) obtener OPT para verificar empíricamente las cotas armónicas del voraz.

Objetivos (comparación lexicográfica):
    "costo":        minimizar (sum w_j, |Y|)
    "cardinalidad": minimizar (|Y|, sum w_j)

Técnicas:
    1. Dominancia: S_a <= S_b con (prim_b, sec_b) <= (prim_a, sec_a) => descartar a.
    2. Ramificación sobre el riesgo pendiente con menos interacciones que lo cubren
       (alguna debe elegirse: la búsqueda es completa).
    3. Cota inferior admisible por empaquetamiento: riesgos pendientes cuyos conjuntos de
       interacciones cubridoras son disjuntos exigen interacciones distintas, luego toda
       cobertura paga al menos la suma de sus costos mínimos individuales.
    4. Poda por tope_costo (presupuesto) con la misma cota.

Complejidad: O(n_aud^r) en el peor caso (problema NP-completo); se reporta
es_optimo_certificado = False si se agota limite_nodos.
"""

from typing import Any, Dict, List, Optional, Sequence

from src.models.interaccion import Interaccion
from src.models.resultado_auditoria_exacta import ResultadoAuditoriaExacta

EPS = 1e-9


def seleccionar_cobertura_exacta(
    universo_riesgos: Sequence[str],
    interacciones: Sequence[Interaccion],
    objetivo: str = "costo",
    tope_costo: Optional[float] = None,
    limite_nodos: int = 2_000_000,
) -> ResultadoAuditoriaExacta:
    if objetivo not in ("costo", "cardinalidad"):
        raise ValueError("El objetivo debe ser 'costo' o 'cardinalidad'.")
    if limite_nodos <= 0:
        raise ValueError("limite_nodos debe ser un entero positivo.")

    universo = list(dict.fromkeys(str(r) for r in universo_riesgos))
    r_total = len(universo)
    bit = {rid: 1 << i for i, rid in enumerate(universo)}
    lleno = (1 << r_total) - 1
    inter = list(interacciones)
    n = len(inter)

    mascaras = [sum(bit[x] for x in it.riesgos_cubiertos if x in bit) for it in inter]
    costos = [it.costo for it in inter]
    prim = costos if objetivo == "costo" else [1.0] * n
    sec = [1.0] * n if objetivo == "costo" else costos

    def _resultado(
        factible: bool, certificado: bool, elegidas: List[int], nodos: int, descartadas: int,
        huerfanos: List[str], motivo: str,
    ) -> ResultadoAuditoriaExacta:
        sel = [inter[j] for j in elegidas]
        cubiertos = sorted({x for it in sel for x in it.riesgos_cubiertos if x in bit})
        return ResultadoAuditoriaExacta(
            metodo=f"exacto_{objetivo}",
            objetivo=objetivo,
            es_factible=factible,
            es_optimo_certificado=certificado,
            nodos_explorados=nodos,
            interacciones_descartadas_por_dominancia=descartadas,
            cardinalidad_cobertura=len(sel),
            costo_total=round(sum(it.costo for it in sel), 6),
            interacciones_seleccionadas=[it.id for it in sel],
            detalle_interacciones=[it.a_diccionario() for it in sel],
            universo_objetivo=sorted(universo),
            riesgos_cubiertos_totales=cubiertos,
            es_cobertura_completa=factible,
            riesgos_huerfanos_no_cubiertos=huerfanos,
            motivo=motivo,
        )

    if r_total == 0:
        return _resultado(True, True, [], 1, 0, [], "Universo vacío: cobertura trivial.")

    # 1. Dominancia (respetando exclusión mutua por etapa_id cuando una etapa tiene >1 variación)
    conteo_etapas: Dict[str, int] = {}
    for it in inter:
        if it.etapa_id is not None:
            conteo_etapas[it.etapa_id] = conteo_etapas.get(it.etapa_id, 0) + 1
    etapas_multiples = {eid for eid, cnt in conteo_etapas.items() if cnt > 1}

    vivas: List[int] = []
    for a in range(n):
        dominada = mascaras[a] == 0
        if not dominada:
            for b in range(n):
                if b == a or mascaras[a] & ~mascaras[b]:
                    continue
                # Si b pertenece a una etapa con múltiples variaciones distintas a la de a,
                # elegir b podría bloquear otras variaciones necesarias de esa etapa: no domina a 'a'.
                etapa_b = inter[b].etapa_id
                if etapa_b in etapas_multiples and etapa_b != inter[a].etapa_id:
                    continue
                if prim[b] <= prim[a] + EPS and sec[b] <= sec[a] + EPS:
                    identica = (
                        mascaras[a] == mascaras[b]
                        and abs(prim[a] - prim[b]) <= EPS
                        and abs(sec[a] - sec[b]) <= EPS
                    )
                    if not identica or b < a:
                        dominada = True
                        break
        if not dominada:
            vivas.append(a)
    descartadas = n - len(vivas)

    # Bitmask de exclusión mutua solo para etapas con >1 variación sobreviviente
    conteo_vivas: Dict[str, int] = {}
    for j in vivas:
        eid = inter[j].etapa_id
        if eid is not None:
            conteo_vivas[eid] = conteo_vivas.get(eid, 0) + 1
    etapas_conflicto = sorted(eid for eid, cnt in conteo_vivas.items() if cnt > 1)
    bit_por_etapa = {eid: 1 << idx for idx, eid in enumerate(etapas_conflicto)}
    etapa_bit = [
        bit_por_etapa.get(inter[j].etapa_id, 0) if inter[j].etapa_id is not None else 0
        for j in range(n)
    ]

    opciones: List[List[int]] = []
    mask_opc: List[int] = []
    for k in range(r_total):
        lst = [j for j in vivas if (mascaras[j] >> k) & 1]
        opciones.append(lst)
        mask_opc.append(sum(1 << j for j in lst))
    sin_opcion = [universo[k] for k in range(r_total) if not opciones[k]]
    if sin_opcion:
        return _resultado(
            False, True, [], 1, descartadas, sin_opcion,
            "Existen riesgos que ninguna interacción cubre: la cobertura es infactible.",
        )
    min_prim = [min(prim[j] for j in opciones[k]) for k in range(r_total)]
    min_costo = [min(costos[j] for j in opciones[k]) for k in range(r_total)]
    orden_estatico = sorted(range(r_total), key=lambda k: (len(opciones[k]), k))

    mejor: Dict[str, Any] = {"prim": None, "sec": None, "sel": None}
    estado = {"nodos": 0, "agotado": False}

    def dfs(
        cubierto: int,
        p_ac: float,
        s_ac: float,
        c_ac: float,
        elegidas: List[int],
        etapas_mask: int,
    ) -> None:
        estado["nodos"] += 1
        if estado["nodos"] > limite_nodos:
            estado["agotado"] = True
            return
        if cubierto == lleno:
            if mejor["prim"] is None or p_ac < mejor["prim"] - EPS or (
                abs(p_ac - mejor["prim"]) <= EPS and s_ac < mejor["sec"] - EPS
            ):
                mejor["prim"], mejor["sec"], mejor["sel"] = p_ac, s_ac, list(elegidas)
            return

        usados = 0
        lb_p = 0.0
        lb_c = 0.0
        for k in orden_estatico:
            if (cubierto >> k) & 1:
                continue
            if mask_opc[k] & usados == 0:
                usados |= mask_opc[k]
                lb_p += min_prim[k]
                lb_c += min_costo[k]
        if tope_costo is not None and c_ac + lb_c > tope_costo + EPS:
            return
        if mejor["prim"] is not None:
            total = p_ac + lb_p
            if total > mejor["prim"] + EPS:
                return
            if abs(total - mejor["prim"]) <= EPS and s_ac >= mejor["sec"] - EPS:
                return

        k_ram = -1
        opc_ram: List[int] = []
        mejor_len = n + 1
        for k in range(r_total):
            if (cubierto >> k) & 1:
                continue
            if etapas_mask:
                disp = [j for j in opciones[k] if not (etapa_bit[j] & etapas_mask)]
            else:
                disp = opciones[k]
            if not disp:
                return
            if len(disp) < mejor_len:
                mejor_len = len(disp)
                k_ram = k
                opc_ram = disp

        candidatas = sorted(
            opc_ram,
            key=lambda j: (prim[j] / bin(mascaras[j] & ~cubierto).count("1"), j),
        )
        for j in candidatas:
            if tope_costo is not None and c_ac + costos[j] > tope_costo + EPS:
                continue
            elegidas.append(j)
            dfs(
                cubierto | mascaras[j],
                p_ac + prim[j],
                s_ac + sec[j],
                c_ac + costos[j],
                elegidas,
                etapas_mask | etapa_bit[j],
            )
            elegidas.pop()
            if estado["agotado"]:
                return

    dfs(0, 0.0, 0.0, 0.0, [], 0)
    certificado = not estado["agotado"]

    if mejor["sel"] is None:
        motivo = (
            "Sin cobertura dentro del tope de costo (infactibilidad demostrada)."
            if certificado
            else "Límite de nodos alcanzado sin hallar cobertura factible (no concluyente)."
        )
        return _resultado(False, certificado, [], estado["nodos"], descartadas, list(universo), motivo)

    motivo = (
        "Óptimo global certificado por Branch & Bound."
        if certificado
        else "Mejor cobertura hallada; límite de nodos alcanzado (optimalidad NO certificada)."
    )
    return _resultado(True, certificado, mejor["sel"], estado["nodos"], descartadas, [], motivo)
