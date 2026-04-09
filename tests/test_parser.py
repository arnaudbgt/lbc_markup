import json
from pathlib import Path

from lbc_markup.parser import LegoParser

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "listings.json"

KNOWN_SETS = {
    "75192": "Millennium Falcon",
    "10307": "Tour Eiffel",
    "10280": "Flower Bouquet",
}


def load_fixtures() -> dict:
    return json.loads(FIXTURE_PATH.read_text())


def test_extracts_set_number_with_primary_regex() -> None:
    parser = LegoParser(known_sets=KNOWN_SETS)
    result = parser.parse("LEGO 10307 neuf scellé", "avec notice")

    assert result["set_number"] == "10307"
    assert result["condition"] == "NEW_SEALED"
    assert result["confidence"] >= 0.7


def test_fuzzy_fallback_matches_known_set_name() -> None:
    parser = LegoParser(known_sets=KNOWN_SETS)
    result = parser.parse("Star Wars Millennium Falcon", "Set complet with instructions")

    assert result["set_number"] == "75192"
    assert result["condition"] == "USED_COMPLETE"


def test_ambiguous_signals_reduce_confidence_heavily() -> None:
    parser = LegoParser(known_sets=KNOWN_SETS)
    result = parser.parse("LEGO 71785 complet", "vendu en l'état, à vérifier")

    assert "negative_listing_signals" in result["rejection_reasons"]
    assert result["confidence"] < 0.7
    assert result["condition"] == "REJECT"


def test_missing_set_number_is_rejected() -> None:
    parser = LegoParser(known_sets=KNOWN_SETS)
    result = parser.parse("Lot vrac lego", "incomplet, pour pièces")

    assert "missing_set_number" in result["rejection_reasons"]
    assert result["condition"] == "REJECT"


def test_fixture_groups_cover_good_ambiguous_bad() -> None:
    parser = LegoParser(known_sets=KNOWN_SETS)
    fixtures = load_fixtures()

    good_results = [parser.parse(item["title"], item["description"]) for item in fixtures["good"]]
    ambiguous_results = [parser.parse(item["title"], item["description"]) for item in fixtures["ambiguous"]]
    bad_results = [parser.parse(item["title"], item["description"]) for item in fixtures["bad"]]

    assert all(r["confidence"] >= 0.6 for r in good_results)
    assert any(0.5 <= r["confidence"] < 0.7 or r["rejection_reasons"] for r in ambiguous_results)
    assert all(r["condition"] == "REJECT" for r in bad_results)
