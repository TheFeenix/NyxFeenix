from datetime import datetime, timezone
from decimal import Decimal

from fsrs import Card, Rating, Scheduler

_CALIFICACIONES = {
    1: Rating.Again,
    2: Rating.Hard,
    3: Rating.Good,
    4: Rating.Easy,
}


class PlanificadorFSRS:
    nombre = "fsrs"

    def __init__(self, retencion_deseada: Decimal | float = 0.90):
        self._scheduler = Scheduler(
            desired_retention=float(retencion_deseada),
            enable_fuzzing=False,
        )

    def estado_inicial(self, momento: datetime) -> dict:
        momento_utc = momento.astimezone(timezone.utc)
        return Card(card_id=0, due=momento_utc).to_dict()

    def revisar(self, estado: dict, resultado: int, momento: datetime) -> dict:
        if resultado not in _CALIFICACIONES:
            raise ValueError(f"Resultado invalido: {resultado}")
        tarjeta = Card.from_dict(estado)
        momento_utc = momento.astimezone(timezone.utc)
        actualizada, _ = self._scheduler.review_card(
            tarjeta,
            _CALIFICACIONES[resultado],
            review_datetime=momento_utc,
        )
        return actualizada.to_dict()

    def proximo_repaso(self, estado: dict) -> datetime:
        return Card.from_dict(estado).due
