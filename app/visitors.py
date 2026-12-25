"""Bounded per-browser workspaces for the public synthetic demo only."""

from collections import OrderedDict
from contextvars import ContextVar
from secrets import token_urlsafe
from time import monotonic
from .store import Store
from .tms import digest


class MemoryDesk(Store):
    def __init__(self, recovery, token):
        self.recovery = recovery
        self.cache_key = "relay:v1:desk:" + digest(token)
        self.dirty = False
        self.last_saved = 0
        self.last_seen = monotonic()
        self.cases = {}
        self.index = {}
        self.suppressed = set()
        self.rules = {}

    def save(self, c):
        self.cache(c)
        self.dirty = True

    def policy(self, brand, rules):
        self.rules[brand] = rules
        self.dirty = True

    def restore(self):
        if not self.recovery:
            return False
        data = self.recovery.get(self.cache_key)
        if not data:
            return False
        self.rules = data["rules"]
        for case in data["cases"]:
            self.cache(case)
        self.last_saved = monotonic()
        return True

    def snapshot(self):
        if not self.recovery or (
            not self.dirty and self.last_seen - self.last_saved < 300
        ):
            return
        ttl = int(7200 - (monotonic() - self.last_seen))
        if ttl > 0 and self.recovery.put(
            self.cache_key,
            {"cases": list(self.cases.values()), "rules": self.rules},
            ttl,
        ):
            self.dirty = False
            self.last_saved = monotonic()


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
            desk = (
                MemoryDesk(self.base.recovery, token)
                if token and len(token) == 43
                else None
            )
            if not desk or not desk.restore():
                token = token_urlsafe(32)
                desk = MemoryDesk(self.base.recovery, token)
                await seed(desk)
            if len(self.sessions) >= 32:
                self.sessions.popitem(last=False)
        desk.last_seen = now
        self.sessions[token] = (now, desk)
        return token, desk
