"""Tweet wording. Pure functions, no app or database."""
import pytest

import options
import tweets

HIT_COLS = [c for c, _ in options.HIT_TYPES]


def row(id=1, set_name="Origins", product="Single Pack", quantity=1, location="TCG Dojo", **hits):
    return {"id": id, "set_name": set_name, "product": product, "quantity": quantity,
            "location": location, **{c: hits.get(c, 0) for c in HIT_COLS}}


def test_container_reads_as_packs_from_it():
    text = tweets.compose_pull_tweet([row(product="Vault", quantity=6, set_name="Radiance")], [])
    assert text.startswith("Radiance pulls! Opened a Vault and ripped 6 packs from TCG Dojo.")


def test_plain_product_is_pluralized():
    text = tweets.compose_pull_tweet([row(quantity=2)], [])
    assert text.startswith("Origins pulls! Ripped 2 Single Packs from TCG Dojo.")


def test_drought_line_counts_packs_since_last_hit():
    rows = [row(id=1, quantity=2, hit_epic=1), row(id=2, quantity=3), row(id=3, quantity=2)]
    assert "It's been 5 pulls since our last hit." in tweets.compose_pull_tweet(rows, [])


def test_big_hit_names_the_card():
    rows = [row(id=1, quantity=4), row(id=2, quantity=2, hit_overnumber=1)]
    text = tweets.compose_pull_tweet(rows, [("Overnumber", "Kayn - Unleashed")])
    assert "BIG HIT!! We pulled Kayn - Unleashed, our first Overnumber ever!" in text


def test_big_hit_without_a_name_uses_the_right_article():
    text = tweets.compose_pull_tweet([row(hit_ultimate=1)], [])
    assert "BIG HIT!! An Ultimate, our first Ultimate ever!" in text


def test_batch_tweet_merges_sets_and_headlines_the_best_hit():
    batch = [row(id=1, quantity=3), row(id=2, set_name="Spiritforged", quantity=2, hit_alt_art=1, hit_epic=1),
             row(id=3, quantity=1)]
    text = tweets.compose_batch_tweet(batch, {2: [("Alt Art", "Jinx, Loose Cannon")]})
    assert text.startswith("Pack pulls! Ripped 4 Origins and 2 Spiritforged packs from TCG Dojo.")
    assert "Pulled: 1 Alt Art, 1 Epic.\nBest hit: Jinx, Loose Cannon, a Spiritforged Alt Art." in text


def test_batch_tweet_for_a_container():
    batch = [row(id=1, product="Bundle Box", quantity=3), row(id=2, product="Bundle Box", set_name="Unleashed", quantity=3)]
    text = tweets.compose_batch_tweet(batch, {})
    assert text.startswith("Pack pulls! Opened a Bundle Box and ripped 3 Origins and 3 Unleashed packs")
    assert text.endswith("No notable hits this time.")


def test_long_tweets_are_capped():
    big = {c: 9 for c in tweets.NOTABLE_COLS}
    text = tweets.compose_pull_tweet([row(location="A" * 200, **big)], [])
    assert len(text) <= tweets.TWEET_LIMIT


@pytest.mark.parametrize("text", [
    tweets.compose_pull_tweet([row(product="Vault", quantity=6, hit_signature=1, hit_leader=1)], [("Signature", "X")]),
    tweets.compose_pull_tweet([row(id=1, hit_epic=1), row(id=2, quantity=2)], []),
    tweets.compose_batch_tweet([row(id=1, hit_nn_chase=1, hit_epic=2), row(id=2, set_name="Vendetta")], {}),
])
def test_no_dashes_in_tweets(text):
    # House style: never an em or en dash in tweet wording.
    assert "\u2014" not in text and "\u2013" not in text and " - " not in text
