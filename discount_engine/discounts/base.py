from __future__ import annotations
from abc import ABC, abstractmethod
from decimal import Decimal
from enum import IntEnum
from typing import Optional
from ..context import DiscountContext
from ..models import AppliedDiscount

class Stage(IntEnum):
    QUANTITY = 1
    PERCENT = 2
    FIXED = 3
    DELIVERY = 4

class Target:
    ITEMS = "items"
    DELIVERY = "delivery"

class Discount(ABC):
    """Единый контракт скидки (Strategy)."""
    stage: Stage = Stage.PERCENT
    target: str = Target.ITEMS
    # Скидки с одинаковым не-None conflict_group взаимоисключающие: выигрывает большая выгода.
    conflict_group: Optional[str] = None
    # При равной выгоде побеждает больший tie_priority (промокод).
    tie_priority: int = 0

    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @abstractmethod
    def calculate(self, ctx: DiscountContext) -> Optional[AppliedDiscount]:
        """Чистый расчёт без изменения ctx. None - скидка не применилась."""

    def on_applied(self, ctx: DiscountContext) -> None:
        """Хук после применения (например, пометить промокод использованным)."""

    def benefit(self, ctx: DiscountContext) -> Decimal:
        r = self.calculate(ctx)
        return r.amount if r else Decimal("0.00")
