from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN
from typing import List, Optional

CENT = Decimal("0.01")

def money(v) -> Decimal:
    """Единственная точка округления: до копеек, round half to even."""
    return Decimal(str(v)).quantize(CENT, rounding=ROUND_HALF_EVEN)

@dataclass(frozen=True)
class Product:
    id: str
    name: str
    base_price: Decimal
    category: str
    def __post_init__(self):
        if Decimal(str(self.base_price)) < 0:
            raise ValueError("basePrice must be >= 0")

@dataclass(frozen=True)
class CartItem:
    product: Product
    quantity: int
    def __post_init__(self):
        if not isinstance(self.quantity, int) or self.quantity <= 0:
            raise ValueError("quantity must be an int > 0")

@dataclass(frozen=True)
class Customer:
    id: str
    last_purchase_date: Optional[date] = None
    is_first_order: bool = False

@dataclass(frozen=True)
class Order:
    id: str
    customer: Customer
    items: List[CartItem]
    created_at: date
    delivery_cost: Decimal = Decimal("0")
    promo_code: Optional[str] = None
    def __post_init__(self):
        if Decimal(str(self.delivery_cost)) < 0:
            raise ValueError("deliveryCost must be >= 0")
    def items_total(self) -> Decimal:
        return money(sum((Decimal(str(i.product.base_price)) * i.quantity for i in self.items), Decimal(0)))

@dataclass(frozen=True)
class AppliedDiscount:
    name: str
    amount: Decimal
    reason: str

@dataclass(frozen=True)
class PricingResult:
    base_total: Decimal
    applied_discounts: List[AppliedDiscount]
    final_total: Decimal
    def to_dict(self):
        return {"baseTotal": float(self.base_total),
                "appliedDiscounts": [{"name": d.name, "amount": float(d.amount), "reason": d.reason}
                                     for d in self.applied_discounts],
                "finalTotal": float(self.final_total)}
