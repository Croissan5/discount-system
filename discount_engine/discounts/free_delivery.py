from decimal import Decimal
from ..models import AppliedDiscount, money
from .base import Discount, Stage, Target

class FreeDeliveryDiscount(Discount):
    stage = Stage.DELIVERY
    target = Target.DELIVERY
    def __init__(self, name, threshold):
        super().__init__(name)
        self.threshold = money(threshold)
    def calculate(self, ctx):
        if ctx.items_total > self.threshold and ctx.delivery_cost > 0:
            return AppliedDiscount(self.name, ctx.delivery_cost,
                                   f"Сумма товаров {ctx.items_total} больше {self.threshold}")
        return None
