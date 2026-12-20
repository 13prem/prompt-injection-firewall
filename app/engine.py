"""Scoring engine: combine rule hits across normalized variants into a verdict."""
from dataclasses import dataclass, field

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


def scan(text: str, untrusted_source: bool = False) -> Verdict:
    """Scan text. Content from untrusted sources (web, docs, email) is scored stricter."""
    matches: list[Match] = []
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
    score = 1 - miss
    if any(m.variant == "decoded" for m in matches):  # hidden in encoded payload: extra suspicious
        score = min(1.0, score + 0.15)
    if untrusted_source and matches:
        score = min(1.0, score + 0.15)

    action = "block" if score >= BLOCK_THRESHOLD else "flag" if score >= FLAG_THRESHOLD else "allow"
    return Verdict(action, round(score, 3), matches)