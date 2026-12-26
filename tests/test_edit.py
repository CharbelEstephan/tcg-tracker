"""Editing a logged pull: prefilled form, saved corrections, never a tweet."""
import json
import re

import pytest

from tests.helpers import flashes, pull


@pytest.fixture
def logged(client, db, posted):
    client.post("/pulls", data=pull(location="TCG Dojo", notes="first", lines=[{
        "set_name": "Origins", "quantity": "3", "hit_alt_art": "1",
        "card_hit_alt_art": "Jinx, Loose Cannon"}]))
    assert len(db.openings) == 1 and len(posted) == 1
    return db.openings[0]["id"]


def edit_pull_json(html):
    m = re.search(r"const EDIT_PULL = (.*?);\n", html)
    return json.loads(m.group(1))


def test_edit_page_prefills(client, logged):
    html = client.get(f"/riftbound?edit_pull={logged}").get_data(as_text=True)
    assert "Editing the Origins pull from 2026-12-20" in html
    assert f'action="/pulls/{logged}/edit"' in html
    assert 'id="add-line"' not in html
    assert 'value="2026-12-20"' in html and 'value="TCG Dojo"' in html
    assert ">first</textarea>" in html and '<option value="Single Pack" selected>' in html
    assert "data-keep" in html
    ep = edit_pull_json(html)
    assert (ep["set_name"], ep["quantity"], ep["hit_alt_art"]) == ("Origins", 3, 1)
    assert ep["cards"] == {"hit_alt_art": ["Jinx, Loose Cannon"]}
    assert 'class="editing"' in html


def test_save_updates_in_place_without_tweeting(client, db, posted, logged):
    r = client.post(f"/pulls/{logged}/edit", data=pull(location="TCG Dojo", notes="fixed", lines=[{
        "set_name": "Spiritforged", "quantity": "3", "hit_epic": "1", "hit_alt_art": "2",
        "card_hit_alt_art": ["Jinx, Loose Cannon", "Viktor, Herald"]}]))
    assert r.status_code == 302
    row = db.opening(logged)
    assert len(db.openings) == 1
    assert (row["set_name"], row["hit_alt_art"], row["hit_epic"], row["notes"]) == ("Spiritforged", 2, 1, "fixed")
    assert db.cards_for(logged) == [("Alt Art", "Jinx, Loose Cannon"), ("Alt Art", "Viktor, Herald")]
    assert len(posted) == 1
    assert ("ok", "Pull updated. No tweet was sent.") in flashes(client)


def test_removing_a_named_hit_clears_its_card(client, db, logged):
    client.post(f"/pulls/{logged}/edit", data=pull(lines=[{"set_name": "Spiritforged", "quantity": "3"}]))
    assert db.cards_for(logged) == [] and db.opening(logged)["hit_alt_art"] == 0


def test_invalid_edit_changes_nothing(client, db, logged):
    before = dict(db.opening(logged))
    r = client.post(f"/pulls/{logged}/edit", data=pull(lines=[{"set_name": "", "quantity": "3"}]))
    assert db.opening(logged) == before
    assert f"edit_pull={logged}" in r.headers["Location"]


def test_missing_pull_falls_back_to_new_form(client, db):
    html = client.get("/riftbound?edit_pull=999").get_data(as_text=True)
    assert "That pull no longer exists." in html and 'action="/pulls"' in html
