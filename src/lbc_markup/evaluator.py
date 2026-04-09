from __future__ import annotations

from dataclasses import asdict

from .models import Decision
from .parser import LegoParser
from .scoring import calculate_score


class OpportunityEvaluator:
    def __init__(self, parser: LegoParser) -> None:
        self.parser = parser

    def evaluate(
        self,
        title: str,
        description: str,
        ask_price: float,
        quick_sale_price: float,
        estimated_net_margin_eur: float,
        discount_pct: float,
        recent_sales_count: int,
    ) -> dict:
        parsed = self.parser.parse(title, description)

        score = calculate_score(
            discount_pct=discount_pct,
            estimated_net_margin_eur=estimated_net_margin_eur,
            quick_sale_price=quick_sale_price,
            confidence_score=parsed["confidence"],
            set_number=parsed["set_number"],
            recent_sales_count=recent_sales_count,
        )

        decision = self._decision(parsed, score.final_score)
        explain = self._explainability(parsed, score.final_score, ask_price, quick_sale_price)

        return {
            "decision": decision.value,
            "listing": parsed,
            "score": asdict(score),
            **explain,
            "thresholds": {
                "confidence_min_buy": 0.7,
                "confidence_min_review": 0.5,
                "final_score_min_buy": 0.2,
            },
        }

    def _decision(self, parsed: dict, final_score: float) -> Decision:
        confidence = parsed["confidence"]
        rejection_reasons = parsed["rejection_reasons"]

        if confidence >= 0.7 and not rejection_reasons and final_score >= 0.2:
            return Decision.BUY

        if 0.5 <= confidence < 0.7 and "missing_set_number" not in rejection_reasons:
            return Decision.REVIEW

        return Decision.IGNORE

    def _explainability(
        self,
        parsed: dict,
        final_score: float,
        ask_price: float,
        quick_sale_price: float,
    ) -> dict:
        why_good: list[str] = []
        risks: list[str] = []

        if parsed["positive_signals"]:
            why_good.append("positive_condition_signals_detected")
        if parsed["set_number"]:
            why_good.append("set_number_identified")
        if final_score > 0.2:
            why_good.append("score_above_buy_threshold")
        if ask_price < quick_sale_price:
            why_good.append("ask_below_quick_sale_reference")

        if parsed["negative_signals"]:
            risks.append("negative_listing_signals")
        if parsed["confidence"] < 0.7:
            risks.append("low_confidence")
        if parsed["rejection_reasons"]:
            risks.extend(parsed["rejection_reasons"])
        if final_score <= 0.2:
            risks.append("final_score_below_buy_threshold")

        return {
            "why_good": sorted(set(why_good)),
            "risks": sorted(set(risks)),
            "signals": {
                "positive": parsed["positive_signals"],
                "negative": parsed["negative_signals"],
                "condition": parsed["condition"],
                "confidence": parsed["confidence"],
            },
        }
