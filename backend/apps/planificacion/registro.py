from decimal import Decimal

from .fsrs_adaptador import PlanificadorFSRS
from .puerto import PlanificadorDeRepaso
from .sm2 import PlanificadorSM2


def crear_planificador(
    nombre: str,
    retencion_deseada: Decimal | float = 0.90,
) -> PlanificadorDeRepaso:
    if nombre == "sm2":
        return PlanificadorSM2()
    if nombre == "fsrs":
        return PlanificadorFSRS(retencion_deseada=retencion_deseada)
    raise ValueError(f"Planificador desconocido: {nombre}")
