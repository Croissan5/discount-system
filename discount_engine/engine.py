from typing import List
from .context import DiscountContext
from .models import Order, PricingResult, money
from .discounts.base import Discount, Stage, Target

class PricingEngine:
    """Знает только абстракцию Discount и DiscountContext."""
    def __init__(self, discounts: List[Discount]):
        self._discounts = list(discounts)

    def calculate(self, order: Order) -> PricingResult:
        ctx = DiscountContext.for_order(order)
        base_total = money(ctx.items_total + ctx.delivery_cost)
        for stage in Stage:
            for d in self._select(stage, ctx):
                res = d.calculate(ctx)
                if res is None or res.amount <= 0:
                    continue
                (ctx.reduce_delivery if d.target == Target.DELIVERY else ctx.reduce_items)(res.amount)
                ctx.applied.append(res)
                d.on_applied(ctx)
        return PricingResult(base_total, list(ctx.applied), money(ctx.items_total + ctx.delivery_cost))

    def _select(self, stage, ctx) -> List[Discount]:
        cands = [d for d in self._discounts if d.stage == stage]
        losers = set()
        groups = {}
        for i, d in enumerate(cands):
            if d.conflict_group is not None:
                groups.setdefault(d.conflict_group, []).append(i)
        for idxs in groups.values():
            if len(idxs) < 2:
                continue
            # выгода всех участников считается на одной и той же текущей сумме
            best = max(idxs, key=lambda i: (cands[i].benefit(ctx), cands[i].tie_priority, -i))
            losers.update(i for i in idxs if i != best)
        return [d for i, d in enumerate(cands) if i not in losers]
