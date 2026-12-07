from typing import Callable, Dict
from .discounts.base import Discount

class ConfigError(ValueError):
    pass

class DiscountRegistry:
    """Singleton: хранит только отображение type -> создатель, без состояния заказов."""
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._creators = {}
        return cls._instance
    def register(self, type_name: str, creator: Callable[[dict], Discount]):
        self._creators[type_name] = creator
    def get(self, type_name: str):
        try:
            return self._creators[type_name]
        except KeyError:
            raise ConfigError(f"Unknown discount type: {type_name!r}")
    def types(self):
        return sorted(self._creators)
