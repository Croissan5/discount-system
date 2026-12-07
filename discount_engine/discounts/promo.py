from datetime import date
from decimal import Decimal
from ..models import AppliedDiscount, money
from .base import Discount, Stage
from .percent import percent_of

def normalize_code(code):
    return None if code is None else code.strip().casefold()

class PromoCodeDiscount(Discount):
    """Промокод: сравнение без учёта регистра и крайних пробелов; срок включителен."""
    tie_priority = 1
    def __init__(self, name, code, kind, value, expires_at: date = None, active=True):
        super().__init__(name)
        if kind not in ("percent", "fixed"):
            raise ValueError("promo kind must be 'percent' or 'fixed'")
        self.code, self.kind, self.value = normalize_code(code), kind, Decimal(str(value))
        self.expires_at, self.active = expires_at, active
        self.stage = Stage.PERCENT if kind == "percent" else Stage.FIXED
        self.conflict_group = "main_percent" if kind == "percent" else None

    def calculate(self, ctx):
        if not self.active or ctx.applied_promo_code is not None:
            return None
        if normalize_code(ctx.entered_promo_code) != self.code:
            return None
        if self.expires_at is not None and ctx.order.created_at > self.expires_at:
            return None
        amt = percent_of(ctx, self.value) if self.kind == "percent" else min(ctx.items_total, money(self.value))
        if amt <= 0:
            return None
        what = f"{self.value}%" if self.kind == "percent" else f"{money(self.value)} руб."
        return AppliedDiscount(self.name, amt, f"Промокод {self.code.upper()}: {what}")

    def on_applied(self, ctx):
        ctx.applied_promo_code = self.code
