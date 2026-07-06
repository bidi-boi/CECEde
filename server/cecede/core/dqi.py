"""Data-quality-index scoring interface.

Protocol/ABC only — no scoring logic lives here. Each format implements its
own scorer (``ConsumerDQIScorer`` today, a future ``CommercialDQIScorer``)
because credit-risk quality signals do not transfer between formats.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class BatchQuality:
    """Batch-level quality summary: the blended score plus the per-tier split
    (the split is the actionable part for an ops team).

    ``batch_dqi`` averages only records that passed hard validation; hard
    rejections are reported in the tier counts, never folded into the score.
    """

    batch_dqi: float | None            # None when no record survived validation
    record_count: int
    tier_counts: Mapping[str, int] = field(default_factory=dict)  # tier -> count

    def tier_percentages(self) -> dict[str, float]:
        if not self.record_count:
            return {tier: 0.0 for tier in self.tier_counts}
        return {
            tier: round(100.0 * count / self.record_count, 1)
            for tier, count in self.tier_counts.items()
        }


class DQIScorer(ABC):
    """Scores validated records of one specific UCRF format."""

    @abstractmethod
    def score_record(self, validated: Any) -> int:
        """Quality score (0-100) for one record that passed hard validation."""

    @abstractmethod
    def score_batch(self, validated_records: list[Any]) -> BatchQuality:
        """Batch average plus per-severity-tier record counts."""
