# Движок скидок «Штучки-Дрючки» (Python 3.9+, без зависимостей)

## Запуск
- Тесты: `python -m unittest discover -s discount_engine/tests -t .`
- Демо: `python demo.py`

## Схема классов
```
PricingEngine ──> Discount (ABC: name, stage, target, conflict_group, calculate(ctx), on_applied)
     │                 ├ PercentDiscount, LoyaltyDiscount, FirstOrderDiscount  (stage PERCENT)
     │                 ├ ThreeForTwoDiscount (QUANTITY)   ├ FixedDiscount (FIXED)
     │                 ├ PromoCodeDiscount (PERCENT или FIXED)   └ FreeDeliveryDiscount (DELIVERY)
     └─ DiscountContext (единственный изменяемый объект расчёта)
DiscountFactory.create(type, config) ──> DiscountRegistry (Singleton: type -> creator)
LoggingDiscount — Decorator над любой стратегией
```
Движок не содержит `if type == ...` и не знает конкретных классов: порядок задают `Stage`, конфликты - `conflict_group`, ничья - `tie_priority`.
Новая скидка = новый класс + `DiscountRegistry().register("type", creator)` (см. тест расширения).

## Порядок
QUANTITY (3 по цене 2) → PERCENT → FIXED → DELIVERY. Внутри стадии порядок конфигурации; каждая скидка считается от уже уменьшенной суммы.
Обычная процентная и процентный промокод - одна `conflict_group`: выгода обоих считается на одной текущей сумме в начале стадии, побеждает большая, при равенстве - промокод. Лояльность и «первый заказ» в группе не состоят и сочетаются с победителем. Фиксированный промокод применяется на стадии FIXED.

## Решения
- Округление: каждая денежная сумма скидки сразу округляется до копеек `ROUND_HALF_EVEN` (`models.money`); Decimal везде. Скидка ограничена текущей суммой части заказа, итог не меньше 0.
- «3 по цене 2»: единицы категории сортируются по убыванию цены, делятся на подряд идущие полные тройки, бесплатна самая дешёвая в каждой (floor(n/3) штук).
- Промокод: сравнение без учёта регистра и без крайних пробелов; срок включителен (`createdAt.date <= expires_at`); неактивный/неизвестный/просроченный не применяется; за расчёт применяется не более одного промокода.
- Лояльность: `0 <= (createdAt - lastPurchase).days <= days`; будущая дата скидки не даёт. Бесплатная доставка: сумма товаров строго больше порога и доставка > 0.
- Некорректный ввод: отрицательная цена/доставка, quantity <= 0 → `ValueError` при создании модели; плохая конфигурация (неизвестный type, нет обязательных ключей, неверные числа/kind) → `ConfigError`.
- Конфигурация: `{"type":"promo","code":"SALE15","kind":"percent|fixed","value":15,"expires_at":date,"active":true}`; также `firstOrder`.
- Синглтон хранит только реестр создателей, не состояние заказов.
