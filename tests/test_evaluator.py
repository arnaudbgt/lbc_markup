from lbc_markup.evaluator import OpportunityEvaluator
from lbc_markup.parser import LegoParser
from lbc_markup.scoring import ambiguity_penalty, calculate_score

KNOWN_SETS = {
    "75192": "Millennium Falcon",
    "10307": "Tour Eiffel",
    "10280": "Flower Bouquet",
}


def test_ambiguity_penalty_increases_when_confidence_drops() -> None:
    assert ambiguity_penalty(0.9) < ambiguity_penalty(0.6) < ambiguity_penalty(0.3)


def test_score_includes_risk_buffer_floor() -> None:
    score = calculate_score(
        discount_pct=0.2,
        estimated_net_margin_eur=3,
        quick_sale_price=30,
        confidence_score=0.9,
        set_number="30635",
        recent_sales_count=100,
    )

    assert score.risk_buffer_eur == 5.0


def test_score_liquidity_affects_final_score() -> None:
    low_liquidity = calculate_score(0.25, 25, 90, 0.85, "10280", recent_sales_count=1)
    high_liquidity = calculate_score(0.25, 25, 90, 0.85, "10280", recent_sales_count=80)

    assert high_liquidity.final_score > low_liquidity.final_score
    assert high_liquidity.liquidity_score > low_liquidity.liquidity_score


def test_decision_buy_with_strong_confidence_and_no_rejections() -> None:
    evaluator = OpportunityEvaluator(parser=LegoParser(known_sets=KNOWN_SETS))

    result = evaluator.evaluate(
        title="LEGO 10307 neuf scellé",
        description="Avec notice, new sealed",
        ask_price=350,
        quick_sale_price=500,
        estimated_net_margin_eur=140,
        discount_pct=0.3,
        recent_sales_count=88,
    )

    assert result["decision"] == "BUY"
    assert result["signals"]["confidence"] >= 0.7
    assert result["why_good"]


def test_decision_review_for_mid_confidence() -> None:
    evaluator = OpportunityEvaluator(parser=LegoParser(known_sets=KNOWN_SETS))

    result = evaluator.evaluate(
        title="LEGO 10280",
        description="Boite ouverte, bon état général",
        ask_price=35,
        quick_sale_price=55,
        estimated_net_margin_eur=8,
        discount_pct=0.12,
        recent_sales_count=10,
    )

    assert 0.5 <= result["listing"]["confidence"] < 0.7
    assert result["decision"] == "REVIEW"


def test_decision_ignore_for_false_positive_signals() -> None:
    evaluator = OpportunityEvaluator(parser=LegoParser(known_sets=KNOWN_SETS))

    result = evaluator.evaluate(
        title="LEGO 10307 complet type lego",
        description="compatible moc pour pièces vendu en l'état",
        ask_price=180,
        quick_sale_price=500,
        estimated_net_margin_eur=100,
        discount_pct=0.5,
        recent_sales_count=3,
    )

    assert result["decision"] == "IGNORE"
    assert result["listing"]["rejection_reasons"]
    assert "negative_listing_signals" in result["risks"]
