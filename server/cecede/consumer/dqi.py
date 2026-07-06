"""Consumer DQI v1 heuristic (build brief Section 9).

This is CECEde's own product design, not a bureau formula — bureaus keep
their real DQI proprietary. Weights are a starting point, expected to be
tuned against real data.

Interpretation notes (the brief's wording, made precise):

* The "core-richness set" is the four TL When-Available fields named in the
  brief (income, occupation code, rate of interest, payment frequency); each
  one absent costs 2 points, capped at 10 in total so the set can grow
  without richness dominating the score.
* No double penalties: a field that was dropped by a hard FIELD failure is
  not additionally counted as "absent", and DQI only scores records that
  passed hard validation (rejected records appear in the tier counts only).
* Scores clamp at 0.
"""

from __future__ import annotations

from cecede.consumer.assemble import ValidatedRecord
from cecede.core.dqi import BatchQuality, DQIScorer
from cecede.core.severity import Severity

STRONG_ID_TYPES = frozenset({"01", "02", "06"})  # PAN, passport, UID
NO_STRONG_ID_PENALTY = 15

# Case-insensitive, compared after stripping surrounding whitespace.
JUNK_ADDRESS_PLACEHOLDERS = frozenset({"SAME AS ABOVE", "N/A", "NA", "-", ".", "NIL", "NONE"})
JUNK_ADDRESS_PENALTY = 10

# TL tag -> attribute of the core-richness set
CORE_RICHNESS_FIELDS = {
    "47": "income",
    "46": "occupation_code",
    "38": "rate_of_interest",
    "44": "payment_frequency",
}
RICHNESS_PENALTY_EACH = 2
RICHNESS_PENALTY_CAP = 10

TIER_CLEAN = "clean"
TIER_FIELD = "field_issues"
TIER_SEGMENT = "segment_issues"
TIER_REJECTED = "rejected"


class ConsumerDQIScorer(DQIScorer):
    def score_record(self, validated: ValidatedRecord) -> int:
        record = validated.record
        score = 100

        if not any(i.id_type in STRONG_ID_TYPES for i in record.ids):
            score -= NO_STRONG_ID_PENALTY

        for address in record.addresses:
            for line in (address.line1, address.line2, address.line3,
                         address.line4, address.line5):
                if line and line.strip().upper() in JUNK_ADDRESS_PLACEHOLDERS:
                    score -= JUNK_ADDRESS_PENALTY

        # already-failed fields were penalized by hard validation; skip them here
        failed_tags = {i.field_tag for i in validated.issues if i.segment == "TL"}
        richness_penalty = 0
        for tag, attr in CORE_RICHNESS_FIELDS.items():
            if getattr(record.account, attr) is None and tag not in failed_tags:
                richness_penalty += RICHNESS_PENALTY_EACH
        score -= min(richness_penalty, RICHNESS_PENALTY_CAP)

        return max(score, 0)

    def score_batch(self, validated_records: list[ValidatedRecord]) -> BatchQuality:
        tier_counts = {TIER_CLEAN: 0, TIER_FIELD: 0, TIER_SEGMENT: 0, TIER_REJECTED: 0}
        scores: list[int] = []
        for validated in validated_records:
            tier_counts[_tier(validated)] += 1
            if not validated.rejected:
                scores.append(self.score_record(validated))
        return BatchQuality(
            batch_dqi=round(sum(scores) / len(scores), 1) if scores else None,
            record_count=len(validated_records),
            tier_counts=tier_counts,
        )


def _tier(validated: ValidatedRecord) -> str:
    """A record's tier is its most severe issue."""
    if validated.rejected:
        return TIER_REJECTED
    if validated.issues_at(Severity.SEGMENT):
        return TIER_SEGMENT
    if validated.issues_at(Severity.FIELD):
        return TIER_FIELD
    return TIER_CLEAN
