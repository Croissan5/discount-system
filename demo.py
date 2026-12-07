import json
from datetime import date
from decimal import Decimal as D
from discount_engine import *

cfg = [
    {"type": "threeForTwo", "category": "Книги", "name": "3 по цене 2"},
    {"type": "percent", "value": 10, "name": "Осенняя распродажа"},
    {"type": "promo", "code": "SALE15", "kind": "percent", "value": 15, "name": "Промокод SALE15",
     "expires_at": date(2026, 12, 31), "active": True},
    {"type": "loyalty", "percent": 5, "days": 30, "name": "Лояльность"},
    {"type": "fixed", "value": 500, "threshold": 3000, "name": "500 рублей от 3000"},
    {"type": "freeDelivery", "threshold": 5000, "name": "Бесплатная доставка"},
]
book = Product("1", "Книга", D("1000"), "Книги")
lamp = Product("2", "Лампа", D("2000"), "Дом")
order = Order("A-1", Customer("c1", date(2026, 11, 22), False), [CartItem(book, 3), CartItem(lamp, 1)],
              date(2026, 12, 4), D("300"), "sale15")
res = PricingEngine(DiscountFactory.create_all(cfg)).calculate(order)
print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
