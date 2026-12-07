import logging
from .base import Discount

class LoggingDiscount(Discount):
    """Decorator: логирует вызов стратегии, не меняя её класс."""
    def __init__(self, inner: Discount, logger=None):
        self._inner = inner
        self._log = logger or logging.getLogger("discounts")
    name = property(lambda s: s._inner.name)
    stage = property(lambda s: s._inner.stage)
    target = property(lambda s: s._inner.target)
    conflict_group = property(lambda s: s._inner.conflict_group)
    tie_priority = property(lambda s: s._inner.tie_priority)
    def calculate(self, ctx):
        r = self._inner.calculate(ctx)
        self._log.info("%s -> %s", self.name, r)
        return r
    def on_applied(self, ctx):
        self._inner.on_applied(ctx)
