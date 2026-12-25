"""Optional encrypted recovery across web instance replacement, never a primary DB."""

import json
import logging
import os
import time
import zlib
from cryptography.fernet import InvalidToken
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

log = logging.getLogger(__name__)


class Recovery:
    def __init__(self, cipher):
        if not os.environ.get("DATA_KEY"):
            raise RuntimeError("Recovery requires a stable DATA_KEY")
        self.cipher = cipher
        self.client = Redis.from_url(
            os.environ["RECOVERY_URL"],
            socket_connect_timeout=1,
            socket_timeout=1,
            retry=Retry(NoBackoff(), 0),
            max_connections=3,
        )
        self.retry_after = 0

    def execute(self, func):
        if time.monotonic() < self.retry_after:
            return None
        try:
            return func()
        except (RedisError, OSError):
            self.retry_after = time.monotonic() + 20
            log.warning("Recovery cache unavailable. Using local state.")
            return None

    def put(self, key, data, ttl):
        def write():
            raw = json.dumps([key, data], ensure_ascii=False).encode()
            blob = self.cipher.encrypt(zlib.compress(raw, 2))
            return self.client.set(key, blob, ex=ttl)

        return self.execute(write)

    def get(self, key):
        blob = self.execute(lambda: self.client.get(key))
        if not blob:
            return None
        try:
            name, data = json.loads(zlib.decompress(self.cipher.decrypt(blob)))
            if name == key:
                return data
        except (InvalidToken, ValueError, zlib.error):
            log.warning("Ignoring an unreadable recovery snapshot.")
        return None

    def restore(self, store):
        keys = self.execute(
            lambda: list(self.client.scan_iter("relay:v1:eval:*", count=200))
        )
        for key in keys or []:
            case = self.get(key.decode())
            if case and case["source"] == "Eval" and case["id"] not in store.cases:
                store.save(case)
