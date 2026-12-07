from decimal import Decimal
from ..models import AppliedDiscount, money
from .base import Discount, Stage

def percent_of(ctx, percent):
    return min(ctx.items_total, money(ctx.items_total * Decimal(str(percent)) / 100))

class PercentDiscount(Discount):
    stage = Stage.PERCENT
    conflict_group = "main_percent"
    def __init__(self, name, percent):
        super().__init__(name)
        self.percent = Decimal(str(percent))
    def calculate(self, ctx):
        amt = percent_of(ctx, self.percent)
        if amt <= 0:
            return None
        return AppliedDiscount(self.name, amt, f"{self.percent}% от суммы товаров {ctx.items_total}")

class LoyaltyDiscount(Discount):
    stage = Stage.PERCENT
    def __init__(self, name, percent=5, days=30):
        super().__init__(name)
        self.percent, self.days = Decimal(str(percent)), int(days)
    def calculate(self, ctx):
        last = ctx.order.customer.last_purchase_date
        if last is None:
            return None
        ago = (ctx.order.created_at - last).days
        if ago < 0 or ago > self.days:
            return None
        amt = percent_of(ctx, self.percent)
        if amt <= 0:
            return None
        return AppliedDiscount(self.name, amt, f"Последняя покупка была {ago} дней назад")

class FirstOrderDiscount(Discount):
    stage = Stage.PERCENT
    def __init__(self, name, percent=10):
        super().__init__(name)
        self.percent = Decimal(str(percent))
    def calculate(self, ctx):
        if not ctx.order.customer.is_first_order:
            return None
        amt = percent_of(ctx, self.percent)
        if amt <= 0:
            return None
        return AppliedDiscount(self.name, amt, f"Первый заказ: {self.percent}%")
