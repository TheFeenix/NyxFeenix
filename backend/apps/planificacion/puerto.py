from datetime import datetime
from typing import Protocol


class PlanificadorDeRepaso(Protocol):
    nombre: str

    def estado_inicial(self, momento: datetime) -> dict: ...

    def revisar(self, estado: dict, resultado: int, momento: datetime) -> dict: ...

    def proximo_repaso(self, estado: dict) -> datetime: ...
