"""In-memory stand-in for the openings / opening_cards tables.

Understands exactly the SQL the pull code sends: insert, update and delete of
openings, the card-table insert/delete, purchase linking, and the lookups the
edit form uses. Anything else raises, so a new or changed query fails loudly
here until this file learns it.
"""
import re


class FakeDB:
    def __init__(self):
        self.openings = []
        self.cards = []
        self._next = {"openings": 1, "opening_cards": 1}

    def conn(self):
        return _Conn(self)

    def opening(self, oid):
        return next((o for o in self.openings if o["id"] == oid), None)

    def cards_for(self, oid):
        return [(c["rarity"], c["card_name"]) for c in self.cards if c["opening_id"] == oid]


class _Conn:
    def __init__(self, db): self.db = db
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def cursor(self, **kw): return _Cursor(self.db)


class _Cursor:
    def __init__(self, db):
        self.db = db
        self._result = []

    def __enter__(self): return self
    def __exit__(self, *a): return False

    def execute(self, sql, params=()):
        s = " ".join(sql.split())
        db = self.db
        m = re.match(r"INSERT INTO openings \(([^)]*)\) VALUES .* RETURNING id$", s)
        if m:
            row = dict(zip([c.strip() for c in m.group(1).split(",")], params))
            row["id"] = db._next["openings"]
            db._next["openings"] += 1
            db.openings.append(row)
            self._result = [(row["id"],)]
            return
        if s == "UPDATE openings SET purchase_id = %s WHERE id = ANY(%s)":
            for o in db.openings:
                if o["id"] in params[1]:
                    o["purchase_id"] = params[0]
            return
        if s == "SELECT COUNT(*), SUM(price) FROM openings WHERE COALESCE(purchase_id, id) = %s":
            rows = [o for o in db.openings if (o.get("purchase_id") or o["id"]) == params[0]]
            prices = [o["price"] for o in rows if o.get("price") is not None]
            self._result = [(len(rows), sum(prices) if prices else None)]
            return
        m = re.match(r"UPDATE openings SET (.*) WHERE id = %s$", s)
        if m:
            cols = [c.split("=")[0].strip() for c in m.group(1).split(",")]
            row = db.opening(params[-1])
            if row is not None:
                row.update(zip(cols, params[:-1]))
            return
        if s == "DELETE FROM opening_cards WHERE opening_id = %s":
            db.cards = [c for c in db.cards if c["opening_id"] != params[0]]
            return
        if s == "DELETE FROM openings WHERE id = %s":
            db.openings = [o for o in db.openings if o["id"] != params[0]]
            db.cards = [c for c in db.cards if c["opening_id"] != params[0]]
            return
        if s == "SELECT * FROM openings WHERE id = %s":
            row = db.opening(params[0])
            self._result = [dict(row)] if row else []
            return
        if s.startswith("SELECT rarity, card_name FROM opening_cards WHERE opening_id = %s"):
            rows = sorted((c for c in db.cards if c["opening_id"] == params[0]), key=lambda c: c["id"])
            self._result = [(c["rarity"], c["card_name"]) for c in rows]
            return
        raise AssertionError(f"FakeDB doesn't understand: {s}")

    def executemany(self, sql, rows):
        s = " ".join(sql.split())
        assert s.startswith("INSERT INTO opening_cards (opening_id, rarity, card_name)"), s
        for oid, rarity, name in rows:
            self.db.cards.append({"id": self.db._next["opening_cards"], "opening_id": oid,
                                  "rarity": rarity, "card_name": name})
            self.db._next["opening_cards"] += 1

    def fetchone(self):
        return self._result[0] if self._result else None

    def fetchall(self):
        return list(self._result)
