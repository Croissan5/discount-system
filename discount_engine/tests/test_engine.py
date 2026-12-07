import unittest
from datetime import date, timedelta
from decimal import Decimal as D
from discount_engine import *
from discount_engine.discounts.base import Discount, Stage
from discount_engine.discounts.logging_decorator import LoggingDiscount

TODAY = date(2026, 12, 4)

def P(price, cat="Дом", id="p"): return Product(id, "t", D(str(price)), cat)
def order(items, delivery="0", promo=None, last=None, first=False, created=TODAY):
    return Order("o", Customer("c", last, first), [CartItem(p, q) for p, q in items], created, D(delivery), promo)
def run(cfg, o): return PricingEngine(DiscountFactory.create_all(cfg)).calculate(o)
def names(r): return [d.name for d in r.applied_discounts]
def amounts(r): return [d.amount for d in r.applied_discounts]

class StrategyTests(unittest.TestCase):
    def test_percent(self):
        r = run([{"type": "percent", "value": 10, "name": "P"}], order([(P(1000), 1)], "100"))
        self.assertEqual((r.base_total, r.final_total), (D("1100"), D("1000.00")))
        self.assertEqual(names(r), ["P"]); self.assertEqual(amounts(r), [D("100.00")])
    def test_percent_zero_not_applied(self):
        r = run([{"type": "percent", "value": 0, "name": "P"}], order([(P(1000), 1)]))
        self.assertEqual(r.applied_discounts, [])
    def test_fixed(self):
        r = run([{"type": "fixed", "value": 500, "threshold": 3000, "name": "F"}], order([(P(3000), 1)]))
        self.assertEqual(r.final_total, D("2500.00")); self.assertEqual(amounts(r), [D("500.00")])
    def test_fixed_below_threshold(self):
        r = run([{"type": "fixed", "value": 500, "threshold": 3000, "name": "F"}], order([(P("2999.99"), 1)]))
        self.assertEqual(r.applied_discounts, []); self.assertEqual(r.final_total, D("2999.99"))
    def test_three_for_two(self):
        r = run([{"type": "threeForTwo", "category": "Книги", "name": "T"}], order([(P(1000, "Книги"), 3)]))
        self.assertEqual(r.final_total, D("2000.00"))
        self.assertEqual(r.applied_discounts[0].reason, "Категория Книги: 3 единиц, 1 бесплатно")
    def test_three_for_two_not_applied(self):
        r = run([{"type": "threeForTwo", "category": "Книги", "name": "T"}],
                order([(P(1000, "Книги"), 2), (P(500, "Дом"), 5)]))
        self.assertEqual(r.applied_discounts, [])
    def test_three_for_two_mixed_prices_cheapest_in_triple(self):
        o = order([(P(100, "К", "a"), 1), (P(200, "К", "b"), 1), (P(300, "К", "c"), 1)])
        r = run([{"type": "threeForTwo", "category": "К", "name": "T"}], o)
        self.assertEqual(amounts(r), [D("100.00")])
    def test_three_for_two_two_triples(self):
        o = order([(P(100, "К"), 3), (P(10, "К", "b"), 3)])
        r = run([{"type": "threeForTwo", "category": "К", "name": "T"}], o)
        self.assertEqual(amounts(r), [D("110.00")])
    def test_promo_percent_and_not_applied(self):
        cfg = [{"type": "promo", "code": "X", "kind": "percent", "value": 20, "name": "Promo"}]
        r = run(cfg, order([(P(1000), 1)], promo=" x "))
        self.assertEqual(amounts(r), [D("200.00")])
        self.assertEqual(run(cfg, order([(P(1000), 1)], promo="zzz")).applied_discounts, [])
        self.assertEqual(run(cfg, order([(P(1000), 1)])).applied_discounts, [])
    def test_promo_inactive(self):
        cfg = [{"type": "promo", "code": "X", "kind": "fixed", "value": 20, "active": False}]
        self.assertEqual(run(cfg, order([(P(1000), 1)], promo="X")).applied_discounts, [])
    def test_promo_expiry_inclusive(self):
        cfg = [{"type": "promo", "code": "X", "kind": "fixed", "value": 50, "name": "P", "expires_at": TODAY}]
        self.assertEqual(amounts(run(cfg, order([(P(1000), 1)], promo="X"))), [D("50.00")])
        cfg[0]["expires_at"] = TODAY - timedelta(days=1)
        self.assertEqual(run(cfg, order([(P(1000), 1)], promo="X")).applied_discounts, [])
    def test_promo_used_once(self):
        cfg = [{"type": "promo", "code": "X", "kind": "fixed", "value": 50, "name": "A"},
               {"type": "promo", "code": "X", "kind": "fixed", "value": 70, "name": "B"}]
        r = run(cfg, order([(P(1000), 1)], promo="X"))
        self.assertEqual(names(r), ["A"])
    def test_loyalty(self):
        cfg = [{"type": "loyalty", "percent": 5, "days": 30, "name": "L"}]
        r = run(cfg, order([(P(1000), 1)], last=TODAY - timedelta(days=12)))
        self.assertEqual(amounts(r), [D("50.00")]); self.assertEqual(r.applied_discounts[0].reason, "Последняя покупка была 12 дней назад")
    def test_loyalty_boundaries(self):
        cfg = [{"type": "loyalty", "percent": 5, "days": 30, "name": "L"}]
        o = lambda d: order([(P(1000), 1)], last=TODAY - timedelta(days=d))
        self.assertEqual(len(run(cfg, o(30)).applied_discounts), 1)
        self.assertEqual(run(cfg, o(31)).applied_discounts, [])
        self.assertEqual(run(cfg, o(-1)).applied_discounts, [])
        self.assertEqual(run(cfg, order([(P(1000), 1)])).applied_discounts, [])
    def test_free_delivery(self):
        cfg = [{"type": "freeDelivery", "threshold": 5000, "name": "D"}]
        r = run(cfg, order([(P("5000.01"), 1)], "300"))
        self.assertEqual(amounts(r), [D("300.00")]); self.assertEqual(r.final_total, D("5000.01"))
    def test_free_delivery_strict(self):
        cfg = [{"type": "freeDelivery", "threshold": 5000, "name": "D"}]
        r = run(cfg, order([(P(5000), 1)], "300"))
        self.assertEqual(r.applied_discounts, []); self.assertEqual(r.final_total, D("5300.00"))
    def test_first_order(self):
        cfg = [{"type": "firstOrder", "percent": 10, "name": "F"}]
        self.assertEqual(amounts(run(cfg, order([(P(1000), 1)], first=True))), [D("100.00")])
        self.assertEqual(run(cfg, order([(P(1000), 1)])).applied_discounts, [])

class CombinationTests(unittest.TestCase):
    def test_three_for_two_then_percent(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"}, {"type": "threeForTwo", "category": "Книги", "name": "T"}]
        r = run(cfg, order([(P(1000, "Книги"), 3)]))
        self.assertEqual(names(r), ["T", "P"]); self.assertEqual(amounts(r), [D("1000.00"), D("200.00")])
        self.assertEqual(r.final_total, D("1800.00"))
    def test_promo_beats_percent(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"},
               {"type": "promo", "code": "X", "kind": "percent", "value": 15, "name": "Promo"}]
        r = run(cfg, order([(P(1000), 1)], promo="X"))
        self.assertEqual(names(r), ["Promo"]); self.assertEqual(r.final_total, D("850.00"))
    def test_percent_beats_promo(self):
        cfg = [{"type": "promo", "code": "X", "kind": "percent", "value": 5, "name": "Promo"},
               {"type": "percent", "value": 10, "name": "P"}]
        self.assertEqual(names(run(cfg, order([(P(1000), 1)], promo="X"))), ["P"])
    def test_tie_prefers_promo(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"},
               {"type": "promo", "code": "X", "kind": "percent", "value": 10, "name": "Promo"}]
        self.assertEqual(names(run(cfg, order([(P(1000), 1)], promo="X"))), ["Promo"])
    def test_fixed_promo_combines_with_percent(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"},
               {"type": "promo", "code": "X", "kind": "fixed", "value": 100, "name": "Promo"}]
        r = run(cfg, order([(P(1000), 1)], promo="X"))
        self.assertEqual(names(r), ["P", "Promo"]); self.assertEqual(r.final_total, D("800.00"))
    def test_loyalty_and_first_combine_with_winner(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"},
               {"type": "loyalty", "name": "L"}, {"type": "firstOrder", "name": "F"}]
        r = run(cfg, order([(P(1000), 1)], last=TODAY, first=True))
        self.assertEqual(amounts(r), [D("100.00"), D("45.00"), D("85.50")])
        self.assertEqual(r.final_total, D("769.50"))
    def test_floor_zero(self):
        cfg = [{"type": "fixed", "value": 5000, "name": "F"}, {"type": "freeDelivery", "threshold": 0, "name": "D"}]
        r = run(cfg, order([(P(100), 1)], "50"))
        self.assertEqual(amounts(r), [D("100.00")]); self.assertEqual(r.final_total, D("50.00"))
    def test_half_even_rounding(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"}]
        self.assertEqual(amounts(run(cfg, order([(P("1.05"), 1)]))), [D("0.10")])   # 0.105 -> 0.10
        self.assertEqual(amounts(run(cfg, order([(P("1.15"), 1)]))), [D("0.12")])   # 0.115 -> 0.12
    def test_empty_cart(self):
        cfg = [{"type": "percent", "value": 10, "name": "P"}, {"type": "freeDelivery", "threshold": 0, "name": "D"}]
        r = run(cfg, order([], "100"))
        self.assertEqual((r.base_total, r.final_total, r.applied_discounts), (D("100.00"), D("100.00"), []))
    def test_full_scenario_breakdown(self):
        cfg = [{"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"},
               {"type": "percent", "value": 10, "name": "Распродажа"},
               {"type": "loyalty", "name": "Лояльность"},
               {"type": "fixed", "value": 500, "threshold": 1000, "name": "Фикс"},
               {"type": "freeDelivery", "threshold": 1000, "name": "Доставка"}]
        r = run(cfg, order([(P(1000, "Книги"), 3), (P(2000), 1)], "300", last=TODAY - timedelta(days=10)))
        self.assertEqual(r.base_total, D("5300.00"))
        self.assertEqual(names(r), ["3 по цене 2", "Распродажа", "Лояльность", "Фикс", "Доставка"])
        self.assertEqual(amounts(r), [D("1000.00"), D("400.00"), D("180.00"), D("500.00"), D("300.00")])
        self.assertEqual(r.final_total, D("2920.00"))

class ArchitectureTests(unittest.TestCase):
    def test_bad_config(self):
        for bad in [{"type": "nope"}, {"type": "percent"}, {"type": "fixed", "value": "abc"},
                    {"type": "promo", "code": "X", "kind": "weird", "value": 1}, {"value": 1}]:
            with self.assertRaises(ConfigError): DiscountFactory.create_all([bad])
    def test_invalid_input(self):
        with self.assertRaises(ValueError): CartItem(P(1), 0)
        with self.assertRaises(ValueError): P(-1)
    def test_singleton(self):
        self.assertIs(DiscountRegistry(), DiscountRegistry())
    def test_extension_new_class_and_registration(self):
        class Flat(Discount):
            stage = Stage.FIXED
            def calculate(self, ctx):
                return AppliedDiscount(self.name, min(D("1"), ctx.items_total), "flat") if ctx.items_total > 0 else None
        DiscountRegistry().register("flat", lambda c: Flat(c.get("name", "Flat")))
        r = run([{"type": "flat", "name": "F1"}], order([(P(10), 1)]))
        self.assertEqual((names(r), r.final_total), (["F1"], D("9.00")))
    def test_decorator(self):
        d = LoggingDiscount(DiscountFactory.create("percent", {"value": 10, "name": "P"}))
        with self.assertLogs("discounts", "INFO"):
            r = PricingEngine([d]).calculate(order([(P(100), 1)]))
        self.assertEqual(r.final_total, D("90.00"))

if __name__ == "__main__":
    unittest.main()
