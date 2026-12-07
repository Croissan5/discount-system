from datetime import date
from typing import Iterable, List
from .registry import DiscountRegistry, ConfigError
from .discounts.base import Discount
from .discounts.percent import PercentDiscount, LoyaltyDiscount, FirstOrderDiscount
from .discounts.fixed import FixedDiscount
from .discounts.three_for_two import ThreeForTwoDiscount
from .discounts.promo import PromoCodeDiscount
from .discounts.free_delivery import FreeDeliveryDiscount

def _req(cfg, *keys):
    missing = [k for k in keys if k not in cfg]
    if missing:
        raise ConfigError(f"Missing config keys {missing} in {cfg}")

def _name(cfg, default): return cfg.get("name", default)

def _percent(c):
    _req(c, "value"); return PercentDiscount(_name(c, "Скидка"), c["value"])
def _fixed(c):
    _req(c, "value"); return FixedDiscount(_name(c, "Фиксированная скидка"), c["value"], c.get("threshold", 0))
def _t42(c):
    _req(c, "category"); return ThreeForTwoDiscount(_name(c, "3 по цене 2"), c["category"])
def _loyalty(c):
    return LoyaltyDiscount(_name(c, "Лояльность"), c.get("percent", 5), c.get("days", 30))
def _first(c):
    return FirstOrderDiscount(_name(c, "Первый заказ"), c.get("percent", 10))
def _delivery(c):
    _req(c, "threshold"); return FreeDeliveryDiscount(_name(c, "Бесплатная доставка"), c["threshold"])
def _promo(c):
    _req(c, "code", "kind", "value")
    return PromoCodeDiscount(_name(c, "Промокод"), c["code"], c["kind"], c["value"],
                             c.get("expires_at"), c.get("active", True))

_registry = DiscountRegistry()
for _t, _f in [("percent", _percent), ("fixed", _fixed), ("threeForTwo", _t42), ("loyalty", _loyalty),
               ("firstOrder", _first), ("freeDelivery", _delivery), ("promo", _promo)]:
    _registry.register(_t, _f)

class DiscountFactory:
    @staticmethod
    def create(type_name: str, config: dict) -> Discount:
        try:
            return DiscountRegistry().get(type_name)(config)
        except (ValueError, TypeError, ArithmeticError) as e:
            if isinstance(e, ConfigError):
                raise
            raise ConfigError(f"Invalid config for {type_name!r}: {e}") from e

    @staticmethod
    def create_all(configs: Iterable[dict]) -> List[Discount]:
        out = []
        for c in configs:
            if "type" not in c:
                raise ConfigError(f"Config without 'type': {c}")
            out.append(DiscountFactory.create(c["type"], c))
        return out
