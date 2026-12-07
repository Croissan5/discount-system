from decimal import Decimal
from ..models import AppliedDiscount, money
from .base import Discount, Stage

class FixedDiscount(Discount):
    stage = Stage.FIXED
    def __init__(self, name, value, threshold=0):
        super().__init__(name)
        self.value, self.threshold = money(value), money(threshold)
    def calculate(self, ctx):
        if ctx.items_total < self.threshold:
            return None
        amt = min(self.value, ctx.items_total)
        if amt <= 0:
            return None
        return AppliedDiscount(self.name, amt, f"Сумма товаров {ctx.items_total} не меньше порога {self.threshold}")
