from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from typing import List, Optional
from .models import Order, AppliedDiscount, money

@dataclass
class DiscountContext:
    """Единственный изменяемый объект одного расчёта."""
    order: Order
    items_total: Decimal
    delivery_cost: Decimal
    applied: List[AppliedDiscount] = field(default_factory=list)
    entered_promo_code: Optional[str] = None
    applied_promo_code: Optional[str] = None

    @classmethod
    def for_order(cls, order: Order) -> "DiscountContext":
        return cls(order, order.items_total(), money(order.delivery_cost),
                   entered_promo_code=order.promo_code)

    def reduce_items(self, amount: Decimal):
        self.items_total = max(Decimal("0.00"), money(self.items_total - amount))

    def reduce_delivery(self, amount: Decimal):
        self.delivery_cost = max(Decimal("0.00"), money(self.delivery_cost - amount))
