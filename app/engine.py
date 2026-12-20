"""Scoring engine: combine rule hits across normalized variants into a verdict."""
from dataclasses import dataclass, field

from .ml import ml_score
from .normalize import normalize
from .rules import RULES

BLOCK_THRESHOLD = 0.7
FLAG_THRESHOLD = 0.4


@dataclass
class Match:
    rule_id: str
    category: str
    weight: float
    description: str
    variant: str  # cleaned | native | deleet | decoded


@dataclass
class Verdict:
    action: str  # allow | flag | block
    score: float
    matches: list[Match] = field(default_factory=list)
    ml_score: float | None = None


def scan(text: str, untrusted_source: bool = False, mode: str = "both") -> Verdict:
    """Scan text.

    mode: "rules" (rules only), "ml" (classifier only) or "both" (default).
    Content from untrusted sources (web, docs, email) is scored stricter.
    """
    matches: list[Match] = []
    rule_score = 0.0
    if mode in ("rules", "both"):
        seen = set()
        for label, variant in normalize(text):
            for rule in RULES:
                if rule.id in seen:
                    continue
                if rule.pattern.search(variant):
                    seen.add(rule.id)
                    matches.append(Match(rule.id, rule.category, rule.weight, rule.description, label))
        # noisy-or: independent signals compound instead of just taking the max
        miss = 1.0
        for m in matches:
            miss *= 1 - m.weight
        rule_score = 1 - miss
        if any(m.variant == "decoded" for m in matches):  # hidden in an encoded payload
            rule_score = min(1.0, rule_score + 0.15)
        if untrusted_source and matches:
            rule_score = min(1.0, rule_score + 0.15)

    ml = ml_score(text) if mode in ("ml", "both") else None
    # combine the two layers: either one being confident is enough to raise the score
    score = 1 - (1 - rule_score) * (1 - (ml or 0.0))

    action = "block" if score >= BLOCK_THRESHOLD else "flag" if score >= FLAG_THRESHOLD else "allow"
    return Verdict(action, round(score, 3), matches, None if ml is None else round(ml, 3))