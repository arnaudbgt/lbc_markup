from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class NormalizedCondition(str, Enum):
    NEW_SEALED = "NEW_SEALED"
    USED_COMPLETE = "USED_COMPLETE"
    REJECT = "REJECT"


class Decision(str, Enum):
    BUY = "BUY"
    REVIEW = "REVIEW"
    IGNORE = "IGNORE"


@dataclass(slots=True)
class ListingAnalysis:
    set_number: str | None
    condition: NormalizedCondition
    confidence: float
    positive_signals: list[str] = field(default_factory=list)
    negative_signals: list[str] = field(default_factory=list)
    rejection_reasons: list[str] = field(default_factory=list)


@dataclass(slots=True)
class OpportunityScore:
    discount_pct: float
    estimated_net_margin_eur: float
    quick_sale_price: float
    ambiguity_penalty: float
    logistics_penalty: float
    liquidity_score: float
    final_score: float
    risk_buffer_eur: float
