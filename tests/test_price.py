"""Price paid: parsing, the cent-exact split across set lines, edit, display."""
import json
import re
from decimal import Decimal as D

import pytest

import app as appmod
from tests.helpers import flashes, pull

GIFT_OF_THE_RIFT = [("Origins", 3), ("Spiritforged", 3), ("Unleashed", 3), ("Vendetta", 3), ("Radiance", 4)]
GIFT_SHARES = [D("20.63"), D("20.63"), D("20.62"), D("20.62"), D("27.50")]


@pytest.mark.parametrize("total, quantities, shares", [
    (D("110.00"), [3, 3, 3, 3, 4], GIFT_SHARES),
    (D("10.00"), [1, 1, 1], [D("3.34"), D("3.33"), D("3.33")]),   # leftover cent goes first
    (D("4.99"), [6], [D("4.99")]),
    (None, [3, 2], [None, None]),
    (D("5"), [], []),
    (D("0"), [2, 1], [D("0"), D("0")]),
])
def test_split_price(total, quantities, shares):
    assert appmod.split_price(total, quantities) == shares
    if total is not None and quantities:
        assert sum(shares) == total


@pytest.mark.parametrize("raw, want", [
    ("$1,099.5", D("1099.50")), ("  12 ", D("12.00")), ("", None), ("4.999", D("5.00"))])
def test_parse_price(raw, want):
    assert appmod.parse_price(raw) == want


@pytest.mark.parametrize("raw", ["abc", "-1", "1000000", "nan", "inf"])
def test_parse_price_rejects(raw):
    with pytest.raises(appmod.PullFormError):
        appmod.parse_price(raw)


def log_gift(client, price="$110"):
    client.post("/pulls", data=pull(product="Bundle Box", location="TCG Dojo", price=price,
                                    lines=[{"set_name": s, "quantity": str(q)} for s, q in GIFT_OF_THE_RIFT]))


def test_bundle_rows_get_their_share(client, db):
    log_gift(client)
    assert [o["price"] for o in db.openings] == GIFT_SHARES


def test_no_price_is_stored_as_null(client, db):
    client.post("/pulls", data=pull(lines=[{"set_name": "Origins", "quantity": "1"}]))
    assert db.openings[-1]["price"] is None


def test_bad_price_writes_nothing_and_keeps_fields(client, db):
    r = client.post("/pulls", data=pull(location="TCG Dojo", price="ten bucks",
                                        lines=[{"set_name": "Origins", "quantity": "1"}]))
    assert db.openings == []
    assert ("error", "Price paid isn't a number: ten bucks") in flashes(client)
    assert "pull_location=TCG+Dojo" in r.headers["Location"]


def test_recent_shows_paid_column(client, db):
    log_gift(client)
    client.post("/pulls", data=pull(lines=[{"set_name": "Origins", "quantity": "1"}]))
    html = client.get("/riftbound").get_data(as_text=True)
    assert "<th>Paid</th>" in html and ">$27.50</td>" in html and "<td>&mdash;</td>" in html


def test_edit_prefills_saves_and_clears_price(client, db):
    log_gift(client)
    rid = db.openings[4]["id"]
    html = client.get(f"/riftbound?edit_pull={rid}").get_data(as_text=True)
    ep = json.loads(re.search(r"const EDIT_PULL = (.*?);\n", html).group(1))
    assert ep["price"] == "27.50"
    assert 'value="27.50"' in html and "Price for this set" in html

    edit = lambda price: client.post(f"/pulls/{rid}/edit", data=pull(
        product="Bundle Box", price=price, lines=[{"set_name": "Radiance", "quantity": "4"}]))
    edit("30")
    assert db.opening(rid)["price"] == D("30.00")
    edit("")
    assert db.opening(rid)["price"] is None
    r = edit("-5")
    assert f"edit_pull={rid}" in r.headers["Location"] and db.opening(rid)["price"] is None
