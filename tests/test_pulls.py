"""Logging pulls: multi-set, single-set, empty submits, and the iPhone API."""
from tests.helpers import pull


def test_multi_set_writes_one_row_per_set(client, db, posted):
    # Lines 0 and 2: the middle line was removed in the form.
    client.post("/pulls", data={
        **pull(location="TCG Dojo", notes="store run"),
        "lines-0-set_name": "Origins", "lines-0-quantity": "3",
        "lines-2-set_name": "Spiritforged", "lines-2-quantity": "2", "lines-2-is_pity": "on",
        "lines-2-hit_alt_art": "1", "lines-2-hit_overnumber": "1",
        "lines-2-card_hit_alt_art": "Jinx, Loose Cannon",
        "lines-2-card_hit_overnumber": "Ahri, Nine-Tailed Fox"})
    o = db.openings
    assert [(r["set_name"], r["quantity"]) for r in o] == [("Origins", 3), ("Spiritforged", 2)]
    assert all(r["location"] == "TCG Dojo" and r["notes"] == "store run" for r in o)
    assert [r["is_pity"] for r in o] == [False, True]
    assert o[0]["hit_overnumber"] == 0 and o[1]["hit_overnumber"] == 1
    assert db.cards_for(o[1]["id"]) == [("Alt Art", "Jinx, Loose Cannon"),
                                        ("Overnumber", "Ahri, Nine-Tailed Fox")]
    assert len(posted) == 1
    assert posted[0].startswith("Pack pulls! Ripped 3 Origins and 2 Spiritforged packs from TCG Dojo.")


def test_single_set_uses_single_set_tweet(client, db, posted):
    client.post("/pulls", data=pull(product="Vault", location="Microcenter",
                                    lines=[{"set_name": "Radiance", "quantity": "6"}]))
    assert len(posted) == 1
    assert posted[0].startswith("Radiance pulls! Opened a Vault")


def test_no_set_picked_writes_nothing(client, db, posted):
    client.post("/pulls", data=pull(lines=[{"set_name": "", "quantity": "1"}]))
    assert db.openings == [] and posted == []


def test_api_pull_saves_card_tweets_and_is_its_own_purchase(api_client, db, posted):
    r = api_client.post("/api/riftbound/pulls", headers={"Authorization": f"Bearer {api_client.token}"}, json={
        "client_id": "abc", "acquired_on": "2026-12-01", "product": "Vault", "quantity": 6,
        "set_name": "Radiance", "hits": {"hit_overnumber": 1},
        "cards": [{"type": "hit_overnumber", "name": "Kayn - Unleashed"}]})
    assert r.status_code == 201, r.get_json()
    row = db.openings[0]
    assert row["hit_overnumber"] == 1
    assert db.cards_for(row["id"]) == [("Overnumber", "Kayn - Unleashed")]
    assert len(posted) == 1
    assert row["purchase_id"] == row["id"]
