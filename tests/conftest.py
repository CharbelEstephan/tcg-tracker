"""Shared fixtures: the real Flask app over an in-memory FakeDB.

Nothing here touches Neon or X. The environment is set before app.py is
imported (load_dotenv never overrides a variable that's already set, so a
local .env can't leak the real database or keys in), and tweets are captured
in a list instead of posted.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = "postgresql://fake"
os.environ["APP_PASSWORD"] = "test"
os.environ["SECRET_KEY"] = "test"

import pytest  # noqa: E402

import api_util  # noqa: E402
import app as appmod  # noqa: E402
import options  # noqa: E402
import tweets  # noqa: E402
from tests.fakedb import FakeDB  # noqa: E402


def recent_from(db):
    """What get_recent_openings returns, built from the fake rows: newest
    first, with total_hits and the purchase each row belongs to."""
    def recent(limit=15):
        out = []
        for o in sorted(db.openings, key=lambda o: (o["acquired_on"], o["id"]), reverse=True)[:limit]:
            pid = o.get("purchase_id") or o["id"]
            group = [x for x in db.openings if (x.get("purchase_id") or x["id"]) == pid]
            prices = [x["price"] for x in group if x.get("price") is not None]
            out.append(dict({"price": None}, **o,
                            total_hits=sum(o[c] for c, _ in options.TOTAL_HIT_TYPES),
                            purchase_sets=len(group),
                            purchase_price=sum(prices) if prices else None))
        return out
    return recent


@pytest.fixture
def db(monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr(appmod, "get_conn", fake.conn)
    monkeypatch.setattr(appmod, "_openings_ordered_for_tweet", lambda: list(fake.openings))
    monkeypatch.setattr(appmod, "_cards_for_opening", fake.cards_for)
    monkeypatch.setattr(appmod, "get_recent_openings", recent_from(fake))
    # The rest of the Riftbound page (games, boxes, dropdowns) isn't under
    # test here; give it empty data so the page renders.
    for name, value in {
        "get_record": lambda: (0, 0), "get_distinct": lambda col: [],
        "get_legend_domains": lambda: {}, "get_recent": lambda limit=15: [],
        "get_next_series_id": lambda: 1, "get_distinct_openings": lambda col: [],
        "get_distinct_boxes": lambda col: [], "get_recent_boxes": lambda limit=15: [],
    }.items():
        monkeypatch.setattr(appmod, name, value)
    return fake


@pytest.fixture
def posted(monkeypatch):
    """Tweets the app tried to post, in order. Tweeting counts as enabled."""
    sent = []
    monkeypatch.setattr(tweets, "post_tweet", lambda text: (sent.append(text) or (True, "fake")))
    monkeypatch.setattr(tweets, "tweet_enabled", lambda: True)
    return sent


@pytest.fixture
def client(db, posted):
    c = appmod.app.test_client()
    with c.session_transaction() as s:
        s["authed"] = True
    return c


@pytest.fixture
def api_client(client, monkeypatch):
    """The test client plus a bearer token for the JSON API, with the
    duplicate-submission guard stubbed to always see a new client_id."""
    monkeypatch.setattr(api_util, "claim_submission", lambda cur, cid, kind: (True, None))
    monkeypatch.setattr(api_util, "record_submission", lambda cur, cid, rid: None)
    tok = client.post("/api/login", json={"password": "test"}).get_json()
    client.token = tok.get("token") or tok.get("access_token")
    return client

