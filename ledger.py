"""Persistent, atomic reservation ledger; no provider calls or credentials.

A reservation is charged locally before dispatch; ambiguous failures retain
the reservation. This is a local guard, not a provider-side billing cap.
"""
import sqlite3
from pathlib import Path
from budget import BudgetExceeded


class Ledger:
    def __init__(self, path: Path, *, cap: int, calls: int):
        if type(cap) is not int or type(calls) is not int or min(cap,calls)<0:
            raise ValueError("invalid cap")
        self.path = str(path)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS limits (id INTEGER PRIMARY KEY CHECK(id=1), cap INTEGER NOT NULL, calls INTEGER NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, cost INTEGER NOT NULL CHECK(cost>0))")
            db.execute("INSERT OR IGNORE INTO limits VALUES (1,?,?)",(cap,calls))
            if db.execute("SELECT cap,calls FROM limits").fetchone() != (cap,calls):
                raise ValueError("existing ledger cap cannot be silently changed")

    def reserve(self, request_id: str, cost: int):
        if not isinstance(request_id,str) or not request_id.strip() or type(cost) is not int or cost<=0:
            raise ValueError("invalid reservation")
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM reservations WHERE id=?",(request_id,)).fetchone():
                raise BudgetExceeded("duplicate request id")
            cap,calls=db.execute("SELECT cap,calls FROM limits").fetchone()
            used,count=db.execute("SELECT COALESCE(SUM(cost),0),COUNT(*) FROM reservations").fetchone()
            if cost>cap-used or count>=calls:
                raise BudgetExceeded("persistent cap exceeded before dispatch")
            db.execute("INSERT INTO reservations VALUES (?,?)",(request_id,cost))

    def status(self):
        with sqlite3.connect(self.path) as db:
            cap,calls=db.execute("SELECT cap,calls FROM limits").fetchone()
            used,count=db.execute("SELECT COALESCE(SUM(cost),0),COUNT(*) FROM reservations").fetchone()
            return {"remaining":cap-used,"calls_left":calls-count}
