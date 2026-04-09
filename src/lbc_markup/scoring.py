from __future__ import annotations

from .models import OpportunityScore

SIZE_BY_SET_NUMBER = {
    "small": {"30635", "31145", "75344"},
    "medium": {"42128", "71785", "10280"},
    "large": {"75192", "10307", "10294", "71043"},
}


def estimate_size_category(set_number: str | None) -> str:
    if not set_number:
        return "LARGE"

    if set_number in SIZE_BY_SET_NUMBER["small"]:
        return "SMALL"
    if set_number in SIZE_BY_SET_NUMBER["medium"]:
        return "MEDIUM"
    if set_number in SIZE_BY_SET_NUMBER["large"]:
        return "LARGE"

    heuristic = int(set_number)
    if heuristic < 40000:
        return "SMALL"
    if heuristic < 80000:
        return "MEDIUM"
    return "LARGE"


def logistics_penalty_for_category(category: str) -> float:
    if category == "SMALL":
        return 0.0
    if category == "MEDIUM":
        return 0.08
    return 0.2


def ambiguity_penalty(confidence_score: float) -> float:
    return max(0.0, min(1.0, (1 - confidence_score) ** 1.4))


def normalize_liquidity(recent_sales_count: int) -> float:
    if recent_sales_count <= 0:
        return 0.0
    if recent_sales_count < 5:
        return 0.2
    if recent_sales_count < 20:
        return 0.5
    if recent_sales_count < 60:
        return 0.75
    return 1.0


def calculate_score(
    discount_pct: float,
    estimated_net_margin_eur: float,
    quick_sale_price: float,
    confidence_score: float,
    set_number: str | None,
    recent_sales_count: int,
) -> OpportunityScore:
    risk_buffer_eur = max(5.0, quick_sale_price * 0.1)
    size_category = estimate_size_category(set_number)
    logistics_penalty = logistics_penalty_for_category(size_category)
    ambiguity = ambiguity_penalty(confidence_score)
    liquidity_score = normalize_liquidity(recent_sales_count)

    margin_component = 0.0 if quick_sale_price <= 0 else (estimated_net_margin_eur / quick_sale_price)

    final_score = (
        discount_pct
        + margin_component
        - ambiguity
        - logistics_penalty
        - (1 - liquidity_score)
    )

    return OpportunityScore(
        discount_pct=discount_pct,
        estimated_net_margin_eur=estimated_net_margin_eur,
        quick_sale_price=quick_sale_price,
        ambiguity_penalty=ambiguity,
        logistics_penalty=logistics_penalty,
        liquidity_score=liquidity_score,
        final_score=final_score,
        risk_buffer_eur=risk_buffer_eur,
    )
