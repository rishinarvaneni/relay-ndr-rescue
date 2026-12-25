import os, json, sqlite3
from pathlib import Path
from cryptography.fernet import Fernet
from .tms import digest


class Store:
    """Single-process snapshot cache backed by atomic, encrypted SQLite rows."""

    def __init__(self, path):
        self.recovery = None
        path = Path(path)
        path.mkdir(exist_ok=True, parents=True, mode=0o700)
        secret = path / "key"
        if not secret.exists() and not os.getenv("DATA_KEY"):
            with secret.open("xb") as f:
                f.write(Fernet.generate_key())
            secret.chmod(0o600)
        self.cipher = Fernet(os.getenv("DATA_KEY") or secret.read_bytes())
        self.db = sqlite3.connect(path / "state.db", check_same_thread=False)
        self.db.execute("pragma journal_mode=WAL")
        self.db.execute(
            "create table if not exists snapshots(id text primary key,blob blob)"
        )
        self.db.execute(
            "create table if not exists policies(brand text primary key,data text)"
        )
        self.cases = {}
        self.index = {}
        self.suppressed = set()
        self.rules = {
            b: json.loads(s) for b, s in self.db.execute("select * from policies")
        }
        for _, blob in self.db.execute("select * from snapshots"):
            self.cache(json.loads(self.cipher.decrypt(blob)))

    def cache(self, c):
        self.cases[c["id"]] = c
        self.index[digest(c["key"], c["event"]["ndr_id"])] = c["id"]
        if c["blocked"]:
            self.suppressed.add(c["contact"])

    def save(self, c):
        blob = self.cipher.encrypt(json.dumps(c, ensure_ascii=False).encode())
        with self.db:
            self.db.execute(
                "insert or replace into snapshots values(?,?)", (c["id"], blob)
            )
        self.cache(c)
        if self.recovery and c["source"] == "Eval":
            self.recovery.put("relay:v1:eval:" + c["id"], c, 86400)

    def policy(self, brand, rules):
        with self.db:
            self.db.execute(
                "insert or replace into policies values(?,?)",
                (brand, json.dumps(rules)),
            )
        self.rules[brand] = rules
