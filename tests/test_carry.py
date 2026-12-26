"""The pull form keeps date, product, store and opener after a submit."""
import re
from datetime import date
from urllib.parse import parse_qs, urlsplit

from tests.helpers import pull

SHARED = dict(acquired_on="2026-12-20", product="Bundle Box", location="TCG Dojo",
              opened_by="Sam", notes="gift of the rift")


def date_input(html):
    return re.search(r'<input type="date" id="acquired_on"[^>]*>', html, re.S).group(0)


def test_submit_carries_purchase_fields_not_notes(client):
    r = client.post("/pulls", data=pull(**SHARED, lines=[{"set_name": "Origins", "quantity": "3"}]))
    loc = r.headers["Location"]
    assert {k: v[0] for k, v in parse_qs(urlsplit(loc).query).items()} == {
        "pull_date": "2026-12-20", "pull_product": "Bundle Box",
        "pull_location": "TCG Dojo", "pull_opened_by": "Sam"}
    assert loc.endswith("#tab-pulls")

    html = client.get(loc).get_data(as_text=True)
    d = date_input(html)
    assert 'value="2026-12-20"' in d and "data-keep" in d
    assert '<option value="Bundle Box" selected>' in html
    assert 'value="TCG Dojo"' in html and 'value="Sam"' in html
    assert 'placeholder="Applies to every set line"></textarea>' in html
    assert 'action="/pulls"' in html and 'class="edit-banner"' not in html and 'id="add-line"' in html


def test_failed_submit_still_carries(client):
    r = client.post("/pulls", data=pull(**SHARED, lines=[{"set_name": "", "quantity": "1"}]))
    assert "pull_location=TCG+Dojo" in r.headers["Location"]


def test_blank_fields_are_not_carried(client):
    r = client.post("/pulls", data=pull(location="", opened_by="",
                                        lines=[{"set_name": "Origins", "quantity": "1"}]))
    assert "pull_location" not in r.headers["Location"]
    assert "pull_opened_by" not in r.headers["Location"]


def test_fresh_visit_has_nothing_carried(client):
    html = client.get("/riftbound").get_data(as_text=True)
    d = date_input(html)
    assert f'value="{date.today().isoformat()}"' in d and "data-keep" not in d
    assert " selected>" not in html.split('id="product"')[1].split("</select>")[0]


def test_game_form_carry_does_not_fill_pull_location(client):
    html = client.get("/riftbound?location=Game+Store").get_data(as_text=True)
    m = re.search(r'id="pull_location" name="location"\s*value="([^"]*)"', html)
    assert m and m.group(1) == ""


def test_unknown_carried_product_is_added_and_selected(client):
    html = client.get("/riftbound?pull_product=Holiday+Tin").get_data(as_text=True)
    assert '<option value="Holiday Tin" selected>' in html
