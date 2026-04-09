from __future__ import annotations

import re
from dataclasses import asdict
from difflib import SequenceMatcher

from .models import ListingAnalysis, NormalizedCondition


class LegoParser:
    POSITIVE_SIGNALS = [
        "neuf scellé",
        "new sealed",
        "complet",
        "complete",
        "avec notice",
        "with instructions",
    ]

    NEGATIVE_SIGNALS = [
        "lot",
        "vrac",
        "incomplet",
        "il manque",
        "missing",
        "compatible",
        "type lego",
        "moc",
        "pour pièces",
        "vendu en l'état",
        "à vérifier",
    ]

    def __init__(self, known_sets: dict[str, str] | None = None) -> None:
        self.known_sets = known_sets or {}

    def parse(self, title: str, description: str) -> dict:
        text = f"{title} {description}".lower()
        set_number = self._extract_set_number(text)

        positive = [signal for signal in self.POSITIVE_SIGNALS if signal in text]
        negative = [signal for signal in self.NEGATIVE_SIGNALS if signal in text]

        rejection_reasons: list[str] = []
        if not set_number:
            rejection_reasons.append("missing_set_number")

        if negative:
            rejection_reasons.append("negative_listing_signals")

        confidence = self._compute_confidence(set_number, positive, negative)
        condition = self._classify_condition(positive, negative, confidence, rejection_reasons)

        analysis = ListingAnalysis(
            set_number=set_number,
            condition=condition,
            confidence=confidence,
            positive_signals=positive,
            negative_signals=negative,
            rejection_reasons=rejection_reasons,
        )
        return asdict(analysis)

    def _extract_set_number(self, text: str) -> str | None:
        regex_match = re.search(r"\b\d{5}\b", text)
        if regex_match:
            return regex_match.group(0)

        return self._fuzzy_set_name_match(text)

    def _fuzzy_set_name_match(self, text: str) -> str | None:
        best_number: str | None = None
        best_ratio = 0.0
        for set_number, set_name in self.known_sets.items():
            set_name_l = set_name.lower()
            if set_name_l in text:
                return set_number

            ratio = SequenceMatcher(None, set_name_l, text).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_number = set_number

        if best_ratio >= 0.28:
            return best_number
        return None

    def _compute_confidence(self, set_number: str | None, positive: list[str], negative: list[str]) -> float:
        score = 0.25
        if set_number:
            score += 0.35

        score += min(0.3, 0.1 * len(positive))
        score -= min(0.7, 0.15 * len(negative))

        if positive and negative:
            score -= 0.25

        return max(0.0, min(1.0, score))

    def _classify_condition(
        self,
        positive: list[str],
        negative: list[str],
        confidence: float,
        rejection_reasons: list[str],
    ) -> NormalizedCondition:
        if rejection_reasons or confidence < 0.5:
            return NormalizedCondition.REJECT

        sealed_markers = {"neuf scellé", "new sealed"}
        if any(marker in positive for marker in sealed_markers):
            return NormalizedCondition.NEW_SEALED

        completeness_markers = {"complet", "complete", "avec notice", "with instructions"}
        if any(marker in positive for marker in completeness_markers) and not negative:
            return NormalizedCondition.USED_COMPLETE

        if negative:
            return NormalizedCondition.REJECT

        return NormalizedCondition.USED_COMPLETE
