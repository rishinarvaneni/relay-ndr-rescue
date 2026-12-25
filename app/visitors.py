"""Bounded per-browser workspaces for the public synthetic demo only."""

from collections import OrderedDict
from contextvars import ContextVar
from secrets import token_urlsafe
from time import monotonic
from .store import Store


class MemoryDesk(Store):
    def __init__(self):
        self.cases = {}
        self.index = {}
        self.suppressed = set()
        self.rules = {}

    def save(self, c):
        self.cache(c)

    def policy(self, brand, rules):
        self.rules[brand] = rules


class Workspaces:
    def __init__(self, base):
        self.base = base
        self.context = ContextVar("desk", default=base)
        self.sessions = OrderedDict()

    def __getattr__(self, name):
        return getattr(self.context.get(), name)

    async def visit(self, token):
        from .demo import seed

        now = monotonic()
        while self.sessions and next(iter(self.sessions.values()))[0] < now - 7200:
            self.sessions.popitem(last=False)
        if token in self.sessions:
            _, desk = self.sessions.pop(token)
        else:
            token = token_urlsafe(32)
            desk = MemoryDesk()
            await seed(desk)
            if len(self.sessions) >= 32:
                self.sessions.popitem(last=False)
        self.sessions[token] = (now, desk)
        return token, desk
