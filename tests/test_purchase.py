"""purchase_id links the rows of one submit; Recent and the editor show it."""
import json
import re

from tests.helpers import pull

BUNDLE = [("Origins", 3), ("Spiritforged", 3), ("Unleashed", 3), ("Vendetta", 3), ("Radiance", 4)]


def log_bundle(client):
    client.post("/pulls", data=pull(product="Bundle Box", location="Distro", price="110",
                                    lines=[{"set_name": s, "quantity": str(q)} for s, q in BUNDLE]))


def test_rows_from_one_submit_share_the_first_id(client, db):
    log_bundle(client)
    first = db.openings[0]["id"]
    assert [o["purchase_id"] for o in db.openings] == [first] * 5


def test_single_set_points_at_itself(client, db):
    client.post("/pulls", data=pull(lines=[{"set_name": "Origins", "quantity": "1"}]))
    assert db.openings[0]["purchase_id"] == db.openings[0]["id"]


def test_recent_shows_sets_chip_and_total(client, db):
    log_bundle(client)
    client.post("/pulls", data=pull(acquired_on="2026-12-21", price="5",
                                    lines=[{"set_name": "Origins", "quantity": "1"}]))
    html = client.get("/riftbound").get_data(as_text=True)
    assert html.count('class="bundle-chip"') == 5 and ">1 sets<" not in html
    assert "This set's share of $110.00 total" in html


def test_editor_names_the_purchase(client, db):
    log_bundle(client)
    html = client.get(f"/riftbound?edit_pull={db.openings[4]['id']}").get_data(as_text=True)
    assert "1 of 5 sets from one purchase ($110.00 total)" in html
    ep = json.loads(re.search(r"const EDIT_PULL = (.*?);\n", html).group(1))
    assert ep["purchase_sets"] == 5 and ep["purchase_price"] == "110.00"


def test_editing_keeps_the_link(client, db):
    log_bundle(client)
    first, rid = db.openings[0]["id"], db.openings[1]["id"]
    client.post(f"/pulls/{rid}/edit", data=pull(product="Bundle Box", price="20.63",
                                                lines=[{"set_name": "Spiritforged", "quantity": "3"}]))
    assert db.opening(rid)["purchase_id"] == first


def test_row_without_purchase_id_is_its_own_purchase(client, db):
    client.post("/pulls", data=pull(lines=[{"set_name": "Origins", "quantity": "1"}]))
    db.openings[0]["purchase_id"] = None     # logged before the migration
    html = client.get(f"/riftbound?edit_pull={db.openings[0]['id']}").get_data(as_text=True)
    assert "Editing the Origins pull" in html and "from one purchase" not in html
