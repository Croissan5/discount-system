from decimal import Decimal
from ..models import AppliedDiscount, money
from .base import Discount, Stage

class ThreeForTwoDiscount(Discount):
    stage = Stage.QUANTITY
    def __init__(self, name, category):
        super().__init__(name)
        self.category = category
    def calculate(self, ctx):
        units = sorted((Decimal(str(i.product.base_price))
                        for i in ctx.order.items if i.product.category == self.category
                        for _ in range(i.quantity)), reverse=True)
        free = len(units) // 3
        if free == 0:
            return None
        # единицы сортируются по убыванию цены, тройки идут подряд, бесплатна самая дешёвая в тройке
        amt = min(ctx.items_total, money(sum(units[2::3][:free], Decimal(0))))
        if amt <= 0:
            return None
        return AppliedDiscount(self.name, amt,
                               f"Категория {self.category}: {len(units)} единиц, {free} бесплатно")
